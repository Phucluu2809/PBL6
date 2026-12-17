"""Measure stage-by-stage separation on frozen one-shot episodes without decision gates."""

import argparse
from collections import Counter, defaultdict
import csv
from itertools import combinations
import json
from pathlib import Path

import numpy as np
from scipy.spatial.distance import cdist
from sklearn.metrics import roc_auc_score
import torch

from models_v3.identity import filter_exposure
from models_v4.identity import load as load_v4
from models_v5.benchmark_head_features import features
from robonose_s3.ensemble import tied
from scripts.audit_cross_session_signal import domain, file_manifest
from scripts.benchmark_baseline_v5 import DISPERSION_FLOOR, apply_alignment, baseline_levels, read_trace, response
from scripts.benchmark_learned_ensemble import FRONTS
from scripts.benchmark_one_shot_open_set import OUTPUT, episodes
from scripts.benchmark_open_set_next import Benchmark, write_csv, write_json


DESTINATION = OUTPUT / "signal_pipeline_audit"


def distance(tensor, scale=1):
    values = (np.asarray(tensor) / scale).reshape(len(tensor), -1)
    return -cdist(values, values) / np.sqrt(values.shape[1])


def archive_scale(tensor, train, axis, floor):
    low, high = np.quantile(tensor[train], [.25, .75], axis=axis)
    return np.maximum((high - low) / 1.349, floor)


def guarded_adjustment(x, corrected):
    """Apply V5's published limiter to the existing correction, with weights fixed."""
    adjustment = corrected - x
    mad = (x - x.median(dim=-1, keepdim=True).values).abs().median(dim=-1, keepdim=True).values
    budget = (2 * mad).clamp(.02, .5)
    peak = adjustment.abs().amax(dim=-1, keepdim=True)
    return x + adjustment * (budget / peak.clamp_min(1e-6)).clamp_max(1)


@torch.inference_mode()
def build_scores(bench, raw, baseline, traces):
    inputs, matrices = bench.inputs, bench.matrix[0]
    states = bench.bundles["fixed_bme"]["fronts"]
    encoder = inputs.encoder
    cnn = encoder.model.eval()
    v4, _, _ = load_v4(encoder)
    v3_filter = inputs.v3.version.removeprefix("v3-smoothed-")
    raw_domain = domain(raw)
    scale = archive_scale(raw_domain, inputs.train, (0, 2), DISPERSION_FLOOR.ravel())[:, None]
    result = {"raw_log_gas": distance(raw_domain, scale)}
    levels = baseline_levels(baseline, traces)
    guard_stats = {}
    baseline_std = domain(baseline).std(axis=-1)
    pre_delta = (domain(levels["pre30"])[..., 0] - domain(levels["median30"])[..., 0])

    def cosine(x):
        z = cnn.encode(x)
        return (z @ z.T).clamp(-1, 1).numpy()

    def branch(name, x, smoothed, mlp):
        corrected = mlp(inputs.context, x)
        filtered = mlp(inputs.context, smoothed)
        guarded = guarded_adjustment(smoothed, filtered)
        guard_stats[name] = float(((guarded - filtered).abs().amax(dim=-1) > 1e-6).float().mean())
        for key, y in (("direct", x), ("smooth_only", smoothed), ("mlp_only", corrected),
                       ("smooth_mlp", filtered), ("smooth_mlp_guard", guarded)):
            if key != "direct":
                result[f"{name}_{key}_trace"] = distance(y)
            result[f"{name}_{key}_cnn"] = cosine(y)

    for i, (name, (anchor, method), state) in enumerate(zip(("v3", "v4", "f36"), FRONTS, states, strict=True)):
        sub = response(raw, baseline, levels[anchor], "mixed")
        front = response(raw, baseline, levels[anchor], method)
        # Mixed subtraction and raw share physical channel scales. The actual
        # front changes units, so inspect its equal-coordinate RMS separately.
        result[f"{name}_baseline_subtraction"] = distance(sub, scale)
        result[f"{name}_front_transform"] = distance(front)
        aligned = apply_alignment(front, tuple(np.asarray(v) for v in state["alignment"]))
        result[f"{name}_archive_bridge"] = distance(aligned, scale)
        x = torch.from_numpy(((aligned - encoder.center) / encoder.scale).astype("float32"))
        result[f"{name}_encoder_scaler"] = distance(x)
        if i == 0:
            smooth = torch.stack([filter_exposure(y, v3_filter) for y in x])
            branch("v3", x, smooth, inputs.v3)
            result["v3_frozen"] = result["v3_mlp_only_cnn"]
        elif i == 1:
            smooth = torch.stack([filter_exposure(y, v4["smoothing"]) for y in x])
            branch("v4_filtered", x, smooth, inputs.v4b)
            corrected = inputs.v4a(inputs.context, x)
            result["v4_corrected_trace"] = distance(corrected)
            result["v4_corrected_cnn"] = cosine(corrected)
            direct = result["v4_filtered_direct_cnn"]
            result["v4_frozen"] = (np.stack([direct, result["v4_corrected_cnn"],
                                             result["v4_filtered_mlp_only_cnn"]], -1) @ inputs.weights)
            result["v4_fusion_with_smooth"] = (np.stack([direct, result["v4_corrected_cnn"],
                                                        result["v4_filtered_smooth_mlp_cnn"]], -1) @ inputs.weights)
        else:
            f36 = features(x)
            result["f36_extractor"] = -torch.cdist(f36, f36).numpy()
            scaled = (f36 - torch.tensor(state["center"])) / torch.tensor(state["scale"])
            result["f36_frozen"] = -torch.cdist(scaled, scaled).numpy()
    # Also replay the native web front, whose stage ordering differs.
    x = torch.from_numpy(((inputs.native - encoder.center) / encoder.scale).astype("float32"))
    v3_smoothed = torch.stack([filter_exposure(y, v3_filter) for y in x])
    result["v3_web"] = cosine(inputs.v3(inputs.context, v3_smoothed))
    v4_smoothed = torch.stack([filter_exposure(y, v4["smoothing"]) for y in x])
    result["v4_web"] = np.stack([cosine(x), cosine(inputs.v4a(inputs.context, x)),
                               cosine(inputs.v4b(inputs.context, v4_smoothed))], -1) @ inputs.weights
    for i, name in enumerate(("v3", "v4", "f36")):
        if not np.allclose(result[f"{name}_frozen"], matrices[:, :, i], atol=2e-5, rtol=0):
            raise ValueError(f"{name} endpoint differs from frozen one-shot benchmark")
    return result, {"v3_filter": v3_filter, "v4_filter": v4["smoothing"], "v4_weights": inputs.weights.tolist(),
                    "guard_channel_trial_fraction": guard_stats,
                    "corrector_versions": {"v3": inputs.v3.version, "v4a": v4["corrected"].get("options"),
                                           "v4b": v4["filtered"].get("options")},
                    "pre30_valid_trials": int(inputs.near_valid.sum()), "n_trials": len(raw),
                    "std_base_on_floor_by_channel": (baseline_std <= DISPERSION_FLOOR.ravel()).sum(axis=0).tolist(),
                    "absolute_pre30_minus_baseline30_q50_q90": np.quantile(np.abs(pre_delta), [.5, .9], axis=0).tolist()}


def quantiles(values):
    return np.quantile(values, [.1, .5, .9]).tolist() if len(values) else None


def score_stats(matrix, cases, trials):
    pairs, gaps, query_auc, trace = {}, [], [], []
    for case, enrolled in cases:
        q, g = case.query, case.gallery
        scores = matrix[q, list(g)]
        same = np.array([trials[q].label == trials[r].label for r in g])
        if len(g) != 3 or enrolled != bool(same.any()):
            raise ValueError("Expected unchanged three-way cohorts")
        pairs.update({(q, r): (bool(k), float(s)) for r, k, s in zip(g, same, scores, strict=True)})
        order = np.argsort(scores)
        winner = None if tied(*scores[order[-2:]]) else trials[g[order[-1]]].label
        gap = None
        if enrolled:
            genuine, wrong = scores[same][0], scores[~same]
            gap = float(genuine - wrong.max())
            gaps.append(gap)
            ties = np.array([tied(genuine, other) for other in wrong])
            query_auc.append(float(np.mean((genuine > wrong) * ~ties + .5 * ties)))
        trace.append({"query": trials[q].id, "refs": [trials[r].id for r in g],
                      "enrolled": enrolled, "winner": winner, "true": trials[q].label,
                      "gap": gap, "scores": scores.tolist()})
    labels, scores = zip(*pairs.values(), strict=True)
    known = [s for k, s in pairs.values() if k]
    wrong = [s for k, s in pairs.values() if not k]
    return {"known_queries": len(gaps), "unique_queries": len({r["query"] for r in trace}),
            "unique_genuine_pairs": len(known), "unique_impostor_pairs": len(wrong),
            "top1": sum(r["enrolled"] and r["winner"] == r["true"] for r in trace),
            "pair_auc": float(roc_auc_score(labels, scores)) if known and wrong else None,
            "within_gallery_auc": float(np.mean(query_auc)) if query_auc else None,
            "genuine_q10_q50_q90": quantiles(known), "impostor_q10_q50_q90": quantiles(wrong),
            "separation_q10_q50_q90": quantiles(gaps)}, trace


def repeatability(matrix, trials, indices):
    groups = defaultdict(lambda: defaultdict(list))
    for i, j in combinations(indices, 2):
        a, b = trials[i], trials[j]
        kind = ("genuine" if a.label == b.label else "impostor") + ("_same" if a.session == b.session else "_cross")
        unit = tuple(sorted(((a.label, a.session), (b.label, b.session))))
        groups[kind][unit].append(float(matrix[i, j]))
    return {k: {"group_count": len(buckets), "q10_q50_q90": quantiles([np.median(v) for v in buckets.values()])}
            for k, buckets in groups.items()}


def gain_analysis(x, train, trials, cohorts):
    # The fit is a diagnostic on signed vectors, with no decision threshold.
    scale = archive_scale(x, train, 0, DISPERSION_FLOOR.ravel()[:, None])
    values = x / scale
    groups = defaultdict(dict)
    for group, cases in cohorts.items():
        for case, _ in cases:
            q = case.query
            for r in case.gallery:
                a, b = values[q], values[r]
                na, nb = np.linalg.norm(a), np.linalg.norm(b)
                if min(na, nb) <= 1e-12:
                    continue
                cosine = float(np.clip(np.sum(a * b) / (na * nb), -1, 1))
                positive_gain = max(0., float(np.sum(a * b) / np.sum(b * b)))
                same = trials[q].label == trials[r].label
                kind = f"{'genuine' if same else 'impostor'}_{'same' if trials[q].session == trials[r].session else 'cross'}"
                groups[group, kind][q, r] = {
                    "q": trials[q].id, "r": trials[r].id, "gain": positive_gain, "norm_ratio": float(na / nb),
                    "residual_fraction": float(np.sqrt(1 - max(0, cosine)**2)),
                    "sign_changes": int(np.sum(np.sign(a) != np.sign(b))),
                    "sign_inversions_above_floor": int(np.sum(
                        (x[q] * x[r] < 0) & (np.minimum(np.abs(x[q]), np.abs(x[r])) >= DISPERSION_FLOOR.ravel()[:, None]))),
                    "early_late_norm_ratios": [float(np.linalg.norm(a[:, w]) / np.linalg.norm(b[:, w]))
                                               if np.linalg.norm(b[:, w]) > 1e-12 else None for w in range(2)],
                    "relative_share_l1": float(np.abs(np.abs(a)/np.abs(a).sum() - np.abs(b)/np.abs(b).sum()).sum()),
                    "raw_amplitude_query": x[q].tolist(), "raw_amplitude_ref": x[r].tolist()}
    return [{"cohort": g, "kind": k, "n": len(rows),
             **{key: quantiles([r[key] for r in rows.values()]) for key in
                ("gain", "norm_ratio", "residual_fraction", "sign_changes", "sign_inversions_above_floor", "relative_share_l1")},
             "pairs": list(rows.values())} for (g, k), rows in groups.items()]


def acquisition(trials, paths):
    out, sessions, events = [], {}, {}
    for trial in trials:
        path, meta = paths[trial.id]
        with (path.parent / "raw.csv").open(encoding="utf-8-sig", newline="") as handle:
            rows = list(csv.DictReader(handle))
        by_phase = defaultdict(list)
        for row in rows:
            by_phase[row["phase"]].append(row)
        intervals = defaultdict(list)
        bounds = {}
        for span in meta["intervals"]:
            if span["end_mono_s"] is not None:
                intervals[span["phase"]].append(span["end_mono_s"] - span["start_mono_s"])
                bounds[span["phase"], str(span["segment_id"])] = span["end_mono_s"]
        phase_info = {}
        for phase in ("BASELINE", "WAIT_EXPOSURE", "EXPOSURE", "WAIT_RECOVERY", "RECOVERY"):
            selected = by_phase[phase]
            times = np.array([float(row["mono_s"]) for row in selected])
            ends = [(float(row["cycle_end_mono_s"]), bounds.get((phase, row["segment_id"])))
                    for row in selected if row["cycle_end_mono_s"]]
            phase_info[phase] = {"rows": len(selected), "durations_s": intervals[phase],
                                 "routes": sorted({row["air_path_commanded"] for row in selected}),
                                 "pwm": sorted({row["pump_pwm_pct"] for row in selected}),
                                 "cadence_s": quantiles(np.diff(times)),
                                 "straddled": sum(row["context_straddled"].lower() == "true" for row in selected),
                                 "scan_end_boundary_comparable": sum(boundary is not None for _, boundary in ends),
                                 "scan_end_after_effective_boundary": sum(end > boundary + .001
                                                                          for end, boundary in ends if boundary is not None),
                                 "skipped": sum(int(row["skipped_cycles"] or 0) for row in selected)}
        path_session = path.parents[2] / "session" / "raw.csv"
        if trial.session not in sessions:
            start = first = None
            if path_session.is_file():
                with path_session.open(encoding="utf-8-sig", newline="") as handle:
                    for row in csv.DictReader(handle):
                        if row["phase"] == "MONITOR" and row["pump_pwm_pct"] == "80" and start is None:
                            start = float(row["mono_s"])
                        if row["phase"] == "BASELINE":
                            first = float(row["mono_s"])
                            break
            sessions[trial.session] = first - start if first is not None and start is not None else None
            event_path = path_session.with_name("events.jsonl")
            if event_path.is_file():
                with event_path.open(encoding="utf-8-sig") as handle:
                    emitted = [json.loads(line) for line in handle if line.strip()]
                matching = [r for r in emitted if r.get("event") == "baseline_started_without_stability"]
                events[trial.session] = {"baseline_without_stability": matching,
                                         "phase_change_count": sum(r.get("event") == "phase_change" for r in emitted)}
        out.append({"uuid": trial.id, "day": trial.day, "session": trial.session,
                    "profile": sorted({row["profile_id"] for row in rows}), "phases": phase_info,
                    "context_straddled_raw_values": dict(Counter(row["context_straddled"] for row in rows))})
    return {"trial_audit": out, "first_monitor_sample_to_first_baseline_s": sessions, "session_events": events}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data", type=Path, default=Path("data"))
    parser.add_argument("--output", type=Path, default=DESTINATION)
    args = parser.parse_args()
    torch.set_num_threads(1)
    data = args.data.resolve(strict=True)
    bench = Benchmark(data)
    inputs = bench.inputs
    paths, _, controls = file_manifest(data)
    metadata = {t.id: paths[t.id][1] for t in inputs.trials}
    traces = [read_trace(paths[t.id][0].parent) for t in inputs.trials]
    baseline, raw = (np.stack([trace[i] for trace in traces]) for i in (0, 1))
    cohorts = defaultdict(list)
    for group, _, pairs in episodes(inputs.trials, metadata):
        cohorts[group].extend(pairs)
    scores, architecture = build_scores(bench, raw, baseline, traces)
    summary, detail, repeat = [], {}, {}
    held = sorted({i for g in cohorts if g != "calibration" for case, _ in cohorts[g] for i in (case.query, *case.gallery)})
    for name, matrix in scores.items():
        detail[name] = {}
        for cohort, cases in cohorts.items():
            metrics, detail[name][cohort] = score_stats(matrix, cases, inputs.trials)
            summary.append({"stage": name, "cohort": cohort, **metrics})
        repeat[name] = {"archive": repeatability(matrix, inputs.trials, inputs.train),
                        "evaluation_trials": repeatability(matrix, inputs.trials, held)}
    response_domain = domain(raw) - np.median(domain(baseline)[:, :, -30:], axis=-1)[..., None]
    amplitude = np.median(response_domain.reshape(-1, 6, 4, 30), axis=-1)[..., [0, 3]]
    args.output.mkdir(parents=True, exist_ok=True)
    write_csv(args.output / "stage_metrics.csv", summary)
    write_json(args.output / "pair_traces.json", detail)
    write_json(args.output / "repeatability.json", repeat)
    write_json(args.output / "gain_diagnostics.json", gain_analysis(amplitude, inputs.train, inputs.trials, cohorts))
    write_json(args.output / "architecture.json", {**architecture, "hashes": inputs.hashes})
    write_json(args.output / "acquisition.json", {**acquisition(inputs.trials, paths), "marked_controls": len(controls)})
    print(f"Audited {len(scores)} stages across {len(cohorts)} cohorts and {len(inputs.trials)} raw trials.")


if __name__ == "__main__":
    main()
