"""Direct Sensor Response Matching on frozen three-way open-set episodes."""

import argparse
from collections import Counter, defaultdict
import csv
from hashlib import sha256
import json
from pathlib import Path
from time import perf_counter

import numpy as np
from scipy.spatial.distance import cdist
from sklearn.metrics import roc_auc_score, roc_curve
import torch

from models_v5.benchmark_head_features import features
from robonose_s3.ensemble import tied
from scripts.audit_cross_session_signal import domain, file_manifest
from scripts.audit_one_shot_signal_pipeline import archive_scale, quantiles, repeatability
from scripts.benchmark_baseline_v5 import DISPERSION_FLOOR, apply_alignment
from scripts.benchmark_one_shot_open_set import OUTPUT, episodes
from scripts.benchmark_open_set_next import Benchmark, write_csv, write_json


ROOT = OUTPUT / "dsrm"
ANCHORS = ("M30", "M60", "P30")
FLOOR = DISPERSION_FLOOR.ravel()
COHORTS = ("development", "demo_huy_retrospective", "cross_session")


def load(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def replay_check(root):
    reference = OUTPUT / "signal_pipeline_audit"
    replay = root / "baseline_replay"
    with (reference / "stage_metrics.csv").open(encoding="utf-8-sig") as old:
        expected = list(csv.DictReader(old))
    with (replay / "stage_metrics.csv").open(encoding="utf-8-sig") as new:
        actual = list(csv.DictReader(new))
    if not expected or expected != actual:
        raise ValueError("Historic stage metrics did not reproduce")
    old, new = (load(p / "pair_traces.json") for p in (reference, replay))
    if old != new:
        raise ValueError("Historic pair traces did not reproduce")
    return {"stage_rows": len(actual), "pair_traces_identical": True,
            "cohort_identity_and_order_checked": True}


def phase_data(path, trial):
    """Use the admitted raw export, checking hash, phase cadence and commanded path."""
    raw = path.parent / "raw.csv"
    if sha256(raw.read_bytes()).hexdigest() != trial.raw_hash:
        raise ValueError(f"Raw hash mismatch for {trial.id}")
    with raw.open(encoding="utf-8-sig", newline="") as handle:
        rows = list(csv.DictReader(handle))
    from robonose_s3.rescnn64 import _phase_values, _values

    baseline, bt = _phase_values(rows, "BASELINE", 60)
    exposure, et = _phase_values(rows, "EXPOSURE", 120)
    if bt[-1] >= et[0] or {x["air_path_commanded"] for x in baseline + exposure} != {"SAMPLE"}:
        raise ValueError(f"Baseline/exposure order or path mismatch for {trial.id}")
    pre = [r for r in rows if r["phase"] in ("BASELINE", "WAIT_EXPOSURE")
           and et[0] - 30.000001 <= float(r["mono_s"]) < et[0]][-30:]
    times = np.array([float(row["mono_s"]) for row in pre])
    pre_values, reason = None, None
    if len(pre) != 30 or not np.all(np.abs(np.diff(times) - 1) <= .1) or abs(et[0] - times[-1] - 1) > .1:
        reason = "coverage_or_cadence"
    elif {row["air_path_commanded"] for row in pre} != {"SAMPLE"}:
        reason = "commanded_route"
    else:
        try:
            pre_values = _values(pre, "PRE_EXPOSURE")
        except ValueError as error:
            reason = str(error)
    return domain(_values(baseline, "BASELINE")), domain(_values(exposure, "EXPOSURE")), (
        domain(pre_values) if pre_values is not None else None), {
        "uuid": trial.id, "raw_sha256": trial.raw_hash, "session": trial.session, "day": trial.day,
        "baseline_end_mcu_s": float(bt[-1]), "exposure_start_mcu_s": float(et[0]),
        "exposure_end_mcu_s": float(et[-1]), "gap_baseline_to_exposure_s": float(et[0] - bt[-1]),
        "pre_count": len(pre), "pre_range_mcu_s": [float(times[0]), float(times[-1])] if len(times) else [],
        "pre_routes": sorted({r["air_path_commanded"] for r in pre}), "P30_fallback_reason": reason,
        "pre_phase_counts": {phase: sum(r["phase"] == phase for r in pre) for phase in ("BASELINE", "WAIT_EXPOSURE")},
        "straddled_baseline_exposure": sum(r["context_straddled"].lower() == "true" for r in baseline + exposure)}


def response_levels(baseline, pre):
    last = baseline[:, -30:]
    return (last.mean(axis=-1), np.median(baseline, axis=-1),
            np.median(pre if pre is not None else last, axis=-1))


def rms_matrix(x):
    flat = np.asarray(x).reshape(len(x), -1)
    if not np.isfinite(flat).all():
        raise ValueError("DSRM features must be finite")
    return -cdist(flat, flat) / np.sqrt(flat.shape[-1])


def gallery_evidence(scores, labels):
    values = np.asarray(scores, dtype=float)
    if values.shape != (3,) or len(labels) != 3 or len(set(labels)) != 3 or not np.isfinite(values).all():
        return None
    order = np.argsort(values)
    maximum, runner_up = values[order[-1]], values[order[-2]]
    return {"candidate": None if tied(maximum, runner_up) else labels[order[-1]],
            "maximum": float(maximum), "margin": float(maximum - runner_up)}


def oscr(rows, *, raw_balanced=False):
    """Equal-score batches move together. Missing evidence never accepts."""
    counts = Counter(r["query"] for r in rows) if raw_balanced else {}
    weights = [1 / counts[r["query"]] if raw_balanced else 1 for r in rows]
    known = sum(w for r, w in zip(rows, weights, strict=True) if r["enrolled"])
    unknown = sum(w for r, w in zip(rows, weights, strict=True) if not r["enrolled"])
    if not known or not unknown:
        return None, []
    batches = defaultdict(lambda: [0, 0])
    for row, w in zip(rows, weights, strict=True):
        if row["maximum"] is not None:
            batches[row["maximum"]][0] += w * row["correct"]
            batches[row["maximum"]][1] += w * (not row["enrolled"])
    curve = [{"fpir": 0., "ccr": 0., "false_accept": 0, "correct": 0}]
    correct = false = 0
    for _, (tp, fp) in sorted(batches.items(), reverse=True):
        correct += tp
        false += fp
        curve.append({"fpir": false / unknown, "ccr": correct / known, "false_accept": false, "correct": correct})
    # Curves stop at the observed accepts; unavailable unknowns never become evidence.
    area = sum((r["fpir"] - l["fpir"]) * (r["ccr"] + l["ccr"]) / 2 for l, r in zip(curve, curve[1:]))
    return area, curve


def auc(rows, labels, scores):
    y = [labels(r) for r in rows]
    return float(roc_auc_score(y, [scores(r) for r in rows])) if set(y) == {False, True} else None


def evaluate(rows):
    available = [r for r in rows if r["maximum"] is not None]
    known = [r for r in rows if r["enrolled"]]
    unknown = [r for r in available if not r["enrolled"]]
    rejected_dominance = []
    for k in known:
        if not k["correct"]:
            continue
        dominators = [u["query"] for u in unknown if u["gallery_hash"] == k["gallery_hash"]
                      and u["maximum"] >= k["maximum"] and u["margin"] >= k["margin"]]
        rejected_dominance.append({"query": k["query"], "gallery_hash": k["gallery_hash"],
                                    "unknown_at_least_as_strong": sorted(set(dominators))})
    binary_pairs = {(r["query"], ref): (r["true"] == label, score)
                    for r in available for ref, label, score in zip(r["refs"], r["labels"], r["scores"], strict=True)}
    pair_values = list(binary_pairs.values())
    auc_oscr, curve = oscr(rows)
    conditional_area, _ = oscr(available)
    macro_area, _ = oscr(rows, raw_balanced=True)
    gallery_auc = auc(available, lambda r: r["enrolled"], lambda r: r["maximum"])
    gallery_macro = None
    roc = []
    if gallery_auc is not None:
        fpr, tpr, _ = roc_curve([r["enrolled"] for r in available], [r["maximum"] for r in available],
                                drop_intermediate=False)
        roc = [{"fpir": float(x), "known_tpr": float(y)} for x, y in zip(fpr, tpr, strict=True)]
        counts = Counter(r["query"] for r in available)
        gallery_macro = float(roc_auc_score([r["enrolled"] for r in available], [r["maximum"] for r in available],
                                            sample_weight=[1 / counts[r["query"]] for r in available]))
    # Repeated query IDs count once in the macro summary, retaining their gallery variation.
    raw_groups = defaultdict(list)
    for row in known:
        raw_groups[row["query"]].append(row["correct"])
    low_fpir = {str(cap): max((point for point in curve if point["fpir"] <= cap),
                              key=lambda point: (point["correct"], -point["false_accept"]), default=None)
                for cap in (0., .05, .10)}
    hard_max = max((r["maximum"] for r in unknown), default=None)
    return {"known": len(known), "unknown": len(rows) - len(known), "available": len(available),
            "unique_queries": len({r["query"] for r in rows}), "query_sessions": len({r["session"] for r in rows}),
            "known_query_ids": len(raw_groups), "unknown_query_ids": len({r["query"] for r in rows if not r["enrolled"]}),
            "top1": sum(r["correct"] for r in known),
            "top1_macro_query": float(np.mean([np.mean(x) for x in raw_groups.values()])) if raw_groups else None,
            "pair_genuine": sum(r[0] for r in pair_values), "pair_impostor": sum(not r[0] for r in pair_values),
            "pair_auc": auc(pair_values, lambda p: p[0], lambda p: p[1]),
            "gallery_auc": gallery_auc, "gallery_auc_raw_balanced": gallery_macro,
            "oscr_auc": auc_oscr, "oscr_auc_conditional": conditional_area, "oscr_auc_raw_balanced": macro_area,
            "ccr_at_fpir": low_fpir,
            "genuine_separation": quantiles([r["separation"] for r in known if r["separation"] is not None]),
            "genuine_scores": quantiles([r["true_score"] for r in known if r["true_score"] is not None]),
            "unknown_max_scores": quantiles([r["maximum"] for r in unknown]),
            "worst_unknown_max": hard_max,
            "true_scores_not_above_worst_unknown": sum(r["true_score"] is not None and hard_max is not None
                                                       and r["true_score"] <= hard_max for r in known),
            "correct_not_dominated_in_same_gallery": sum(not r["unknown_at_least_as_strong"] for r in rejected_dominance)}, curve, roc, rejected_dominance


def frozen_controls(matrices, trials):
    # The existing result file carries native score vectors, before all legacy gates.
    old = load(OUTPUT / "signal_repeatability" / "results.json")["queries"]
    recovered = {}
    for group, variants in old.items():
        for row in variants["verify_fixed_raw"]:
            key = (row["uuid"], tuple(row["gallery"]))
            recovered[key] = {k: row["scores"][k] for k in ("fixed_raw", "capped", "softmin_b3", "signal_amplitude")}
    return {k: (lambda q, r, key=k: recovered[trials[q].id, tuple(trials[j].id for j in r)][key])
            for k in ("fixed_raw", "capped", "softmin_b3", "signal_amplitude")} | {
        k: (lambda q, r, col=i: matrices[q, list(r), col].tolist()) for i, k in enumerate(("v3", "v4", "f36"))}


def plot(root, curves, rows):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    fig, axes = plt.subplots(2, 3, figsize=(14, 8))
    for i, cohort in enumerate(COHORTS[1:]):
        for name in ("D1", "D2", "D3", "D4", "D5", "D6", "fixed_raw"):
            curve = curves[name, cohort]
            axes[i, 0].plot([r["fpir"] for r in curve], [r["ccr"] for r in curve], label=name)
        axes[i, 0].set(xlabel="FPIR", ylabel="CCR",
                       title=("Demo + retrospective Huy" if i == 0 else "Cross-session"))
        axes[i, 0].legend(fontsize=8)
        example = "D1" if i == 0 else "D3"
        demo = rows[example, cohort]
        true_scores = [r["true_score"] for r in demo if r["true_score"] is not None]
        bins = np.histogram_bin_edges([r["maximum"] for r in demo if r["maximum"] is not None] + true_scores, bins=12)
        for enrolled in (True, False):
            sample = [r["maximum"] for r in demo if r["enrolled"] == enrolled and r["maximum"] is not None]
            axes[i, 1].hist(sample, bins=bins, alpha=.5, label="Known" if enrolled else "Outside gallery")
        axes[i, 1].hist(true_scores, bins=bins, histtype="step", linestyle="--", linewidth=1.5, label="True match")
        axes[i, 1].set(title=f"{example} scores (query-gallery situations)", xlabel="Negative RMS")
        axes[i, 1].legend(fontsize=8)
        x = [r["separation"] for r in demo if r["separation"] is not None]
        axes[i, 2].hist(x, bins=12)
        axes[i, 2].axvline(0, color="gray")
        axes[i, 2].set(title=f"{example} genuine separation", xlabel="True score minus best rival")
    fig.tight_layout()
    fig.savefig(root / "open_set_audit.png", dpi=140)
    plt.close(fig)


def anchor_replay_deltas(root, trace):
    old = load(root / "baseline_replay" / "pair_traces.json")
    groups = {COHORTS[0]: ("calibration",), COHORTS[1]: ("demo_after_enrollment", "demo_earlier_outsiders"),
              COHORTS[2]: ("cross_session",)}
    result = {}
    for name, stage in zip(("D1", "D2", "D3"), ("v3_baseline_subtraction", "v4_baseline_subtraction",
                                                "f36_baseline_subtraction"), strict=True):
        differences = []
        for group, subgroups in groups.items():
            expected = [row for sub in subgroups for row in old[stage][sub]]
            for a, b in zip(expected, trace[name, group], strict=True):
                if (a["query"], a["refs"]) != (b["query"], b["refs"]):
                    raise ValueError("Anchor replay query or references differ")
                differences.extend(np.abs(np.asarray(a["scores"]) - b["scores"]))
        result[name] = float(max(differences))
    return result


def run(data, root):
    replay = replay_check(root)
    bench = Benchmark(data)
    inputs = bench.inputs
    trials = inputs.trials
    paths, _, controls = file_manifest(data)
    meta = {t.id: paths[t.id][1] for t in trials}
    started = perf_counter()
    b, e, pre, quality = zip(*(phase_data(paths[t.id][0], t) for t in trials), strict=True)
    baseline, exposure = np.stack(b), np.stack(e)
    anchors = np.asarray([response_levels(x, y) for x, y in zip(b, pre, strict=True)])
    scale = archive_scale(exposure, inputs.train, (0, 2), FLOOR)
    raw_responses = exposure[:, None] - anchors[..., None]
    signals = raw_responses / scale[None, None, :, None]
    vectors = {"raw": exposure / scale[:, None]}
    for i in range(3):
        vectors[f"D{i+1}"] = signals[:, i]
        vectors[f"D{i+4}"] = features(torch.from_numpy(signals[:, i])).numpy().reshape(len(trials), 6, 6)
    # Isolate per-trial denominator and post-extractor scaler, both with M60.
    vectors["D2_trial_std"] = raw_responses[:, 1] / np.maximum(baseline.std(axis=-1), FLOOR)[..., None]
    scale36 = archive_scale(vectors["D5"], inputs.train, 0, .05)
    vectors["D5_scaler36"] = vectors["D5"] / scale36
    features_done = perf_counter()
    matrices = {k: rms_matrix(x) for k, x in vectors.items()}
    rms_done = perf_counter()
    state = bench.bundles["fixed_bme"]["fronts"][1]
    tensor = (apply_alignment(inputs.fronts[1], tuple(np.asarray(x) for x in state["alignment"]))
              - inputs.encoder.center) / inputs.encoder.scale
    matrices["v4_tensor_rms"] = rms_matrix(tensor)
    flat = tensor.reshape(len(trials), -1)
    norm = np.linalg.norm(flat, axis=1)
    if np.any(norm == 0):
        raise ValueError("Zero tensor norm in cosine diagnostic")
    unit = flat / norm[:, None]
    matrices["v4_tensor_cosine"] = np.clip(unit @ unit.T, -1, 1)
    points = {k: (lambda q, r, m=m: m[q, list(r)].tolist()) for k, m in matrices.items()}
    points.update(frozen_controls(bench.matrix[0], trials))

    expected_manifest = load(OUTPUT / "signal_repeatability" / "episode_manifest.json")
    cohorts = defaultdict(list)
    manifest = []
    for episode, (group, gallery, cases) in zip(expected_manifest, episodes(trials, meta), strict=True):
        refs = [trials[i] for i in gallery]
        if (episode["group"] != group or [r["uuid"] for r in episode["references"].values()] != [t.id for t in refs]
                or [r["raw_hash"] for r in episode["references"].values()] != [t.raw_hash for t in refs]
                or episode["queries"] != [{"uuid": trials[c.query].id, "enrolled": k} for c, k in cases]):
            raise ValueError("One-shot episode manifest changed")
        manifest.append(episode)
        for case, enrolled in cases:
            label = {"calibration": COHORTS[0], "cross_session": COHORTS[2]}.get(group, COHORTS[1])
            cohorts[label].append((case, enrolled, episode))
    fit_ids = {trials[i].id for i in inputs.train}
    split_ids = {group: {trials[i].id for case, _, _ in entries for i in (case.query, *case.gallery)}
                 for group, entries in cohorts.items()}
    if any(fit_ids & ids for ids in split_ids.values()) or split_ids[COHORTS[0]] & (split_ids[COHORTS[1]] | split_ids[COHORTS[2]]):
        raise ValueError("Archive, development and evaluation reuse a raw trial")
    held = sorted({i for group in COHORTS[1:] for case, _, _ in cohorts[group] for i in (case.query, *case.gallery)})
    results, curves, roc_curves, trace, dominance = [], {}, {}, {}, []
    for method, callback in points.items():
        for group, entries in cohorts.items():
            rows = []
            for case, enrolled, episode in entries:
                q, g = case.query, case.gallery
                labels = [trials[j].label for j in g]
                scores = callback(q, g)
                evidence = gallery_evidence(scores, labels)
                truth = trials[q].label
                t = scores[labels.index(truth)] if enrolled and evidence else None
                sep = t - max(s for s, name in zip(scores, labels, strict=True) if name != truth) if t is not None else None
                record = {"query": trials[q].id, "session": trials[q].session, "true": truth,
                          "refs": [trials[r].id for r in g], "labels": labels, "scores": scores, "enrolled": enrolled,
                          "episode_id": episode["episode_id"], "gallery_hash": episode["gallery_hash"],
                          "true_score": t, "separation": sep,
                          **(evidence or dict.fromkeys(("candidate", "maximum", "margin")))}
                record["correct"] = enrolled and record["candidate"] == truth
                if method.startswith("D"):
                    x = vectors[method]
                    error = (x[q] - x[list(g)]) ** 2
                    record["channel_mse"] = error.mean(axis=-1).tolist()
                    if x.shape[-1] == 6:
                        record["coordinate_squared_error"] = error.tolist()
                rows.append(record)
            metrics, curve, roc, dominated = evaluate(rows)
            results.append({"method": method, "cohort": group, **metrics})
            trace[method, group] = rows
            curves[method, group] = curve
            roc_curves[method, group] = roc
            dominance.extend({"method": method, "cohort": group, **x} for x in dominated)
    root.mkdir(parents=True, exist_ok=True)
    write_json(root / "episode_manifest.json", manifest)
    write_json(root / "manifest.json", {"archive_fit": inputs.archive_manifest, "quality": list(quality), "hashes": inputs.hashes,
                "split_membership": {k: sorted(v) for k, v in split_ids.items()}, "marked_controls": len(controls),
                "reference_condition": "One raw trial per person; demo Huy measured before enrollment locked",
                "replay": replay, "loader_exclusions": inputs.excluded})
    write_json(root / "feature_artifacts.json", {"scale_fixed": scale.tolist(), "scale_D5_extractor": scale36.tolist(),
               "scale_source": "Audit raw-domain archive IQR / 1.349, same fixed scale for all anchors",
               "anchor_domain": "log BME only", "fitted_on": sorted(fit_ids),
               "anchor_replay_max_score_delta": anchor_replay_deltas(root, trace),
               "offline_load_and_features_s": features_done - started,
               "offline_rms_matrix_scoring_s": rms_done - features_done})
    write_json(root / "open_set_metrics.json", results)
    write_json(root / "pair_traces.json", [{"method": k, "cohort": g, "queries": rows} for (k, g), rows in trace.items()])
    write_csv(root / "open_set_curves.csv", [{"method": k, "cohort": g, **r} for (k, g), rows in curves.items() for r in rows])
    write_csv(root / "gallery_roc.csv", [{"method": k, "cohort": g, **r} for (k, g), rows in roc_curves.items() for r in rows])
    write_csv(root / "dominance_audit.csv", dominance)
    repeat_matrices = {**matrices, **{k: bench.matrix[0][:, :, i] for i, k in enumerate(("v3", "v4", "f36"))}}
    write_json(root / "repeatability.json", {k: {"archive": repeatability(m, trials, inputs.train),
               "evaluation_trials": repeatability(m, trials, held)} for k, m in repeat_matrices.items()})
    write_csv(root / "stage_metrics.csv", [{k: v for k, v in r.items() if k != "ccr_at_fpir"} for r in results])
    plot(root, curves, trace)
    print(f"Replayed {replay['stage_rows']} stage rows; evaluated {len(points)} methods on {len(manifest)} frozen episodes.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data", type=Path, default=Path("data"))
    parser.add_argument("--output", type=Path, default=ROOT)
    args = parser.parse_args()
    torch.set_num_threads(1)
    run(args.data.resolve(strict=True), args.output)


if __name__ == "__main__":
    main()
