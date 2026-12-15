"""Compare original fronts and archive-fit MAD correction on identical open-set folds."""

from collections import Counter, defaultdict
from copy import copy, deepcopy
import json
from pathlib import Path

import numpy as np
import torch

from models_v5.benchmark_head_features import features
from scripts.audit_cross_session_signal import HARD, KEYS, OUTPUT, association, mad_front, write_audit
from scripts.benchmark_baseline_v5 import alignment_parameters, apply_alignment, baseline_levels, response
from scripts.benchmark_learned_ensemble import CALIBRATION_END, FRONTS
from scripts.benchmark_open_set_amev import Experiment
from scripts.benchmark_open_set_metric import base_record, measure
from scripts.benchmark_open_set_next import (
    OUTPUT as PRIOR, RULES, Benchmark, add_rates, decide_row, fit_channel_radius, legacy_cutoffs, score_vector,
    write_csv, write_json,
)
from scripts.benchmark_robust_ensemble import channel_distances
from scripts.benchmark_selective_verification import Policy, make_record, outcomes
from scripts.benchmark_three_model_ensemble import calibration
from scripts.benchmark_unknown_membership import native_cases
from scripts.benchmark_unknown_softmin import TARGETS, SoftminEvidence, decision_records, end_to_end_cutoff, folds


METHODS = {"B0": ("v4", "capped"), "B1": ("fixed_bme", "radius"), "B2": ("fixed_bme", "radius")}


def load(name):
    return json.loads((PRIOR / (name + ".json")).read_text(encoding="utf8"))


def corrected(bench, traces, *, refit, front_indices):
    """Change only the two std-normalized response fronts, with an archive-fit bridge."""
    b = copy(bench)
    b.inputs = copy(bench.inputs)
    b.inputs.fronts = list(bench.inputs.fronts)
    archive = b.inputs.train
    early = [i for i in archive if b.inputs.trials[i].day <= CALIBRATION_END]
    base, exposure = (np.stack([trace[i] for trace in traces]) for i in (0, 1))
    levels = baseline_levels(base, traces)
    states = deepcopy(bench.matrix[-1])
    with torch.inference_mode():
        for i, (anchor, mode) in enumerate(FRONTS):
            if mode != "std_base" or i not in front_indices:
                continue
            front = mad_front(exposure, base, levels[anchor])
            b.inputs.fronts[i] = front
            bridge = alignment_parameters(front, b.inputs.native, early)
            states[i]["alignment"] = [v.tolist() for v in bridge]
            if refit:
                encoder = b.inputs.encoder
                aligned = apply_alignment(front[archive], bridge)
                standard = torch.from_numpy(((aligned - encoder.center) / encoder.scale).astype("float32"))
                q = features(standard).quantile(torch.tensor([.25, .5, .75]), dim=0)
                states[i]["center"] = q[1].tolist()
                states[i]["scale"] = ((q[2] - q[0]) / 1.349).clamp_min(.05).tolist()
    b.matrix = b.inputs.matrices(states=states)
    b.bundles = deepcopy(bench.bundles)
    if refit:
        fixed = [v.tolist() for v in calibration(b.matrix[0], b.inputs.trials, archive)["fixed_zscore"]]
        for bundle in b.bundles.values():
            bundle["fixed"] = fixed
    b.legacy = Experiment(b.inputs, b.matrix, b.bundles["fixed_bme"])
    f36 = b.matrix[4]
    b.squared = channel_distances(f36[:, None], f36[None])
    b.residuals = np.sqrt(b.squared)
    b.global_radius, b.radii, b.caps, b.counts = fit_channel_radius(b.inputs.trials, b.residuals, archive)
    if not refit:
        b.legacy.radius = bench.legacy.radius
        b.legacy.caps = bench.legacy.caps
        b.legacy.static["capped"] = -np.sqrt(np.minimum(b.squared, b.legacy.caps).sum(-1))
    return b, {"fronts": states, "corrected_front_indices": list(front_indices),
               "fixed_z": b.bundles["fixed_bme"]["fixed"], "caps": b.legacy.caps,
               "global_radius": b.legacy.radius, "bridge_fit_trial_ids": [b.inputs.trials[i].id for i in early],
               "archive_fit_trial_ids": [b.inputs.trials[i].id for i in archive]}


def score_batch(bench, ev, pairs):
    return [(base_record(bench.inputs, case, known), ev.item(case, known)) for case, known in pairs]


def evaluate(bench, ey, fold_cases, *, reference=None, targets=TARGETS):
    pooled, all_rows = defaultdict(Counter), []
    for day, fit_cases, cohorts, _ in fold_cases:
        calibration_batch = score_batch(bench, ey, fit_cases)
        test = {key: score_batch(bench, ey, pairs) for key, pairs in cohorts.items()}
        for target in targets:
            for method, (selector, rule) in METHODS.items():
                key = day, target, method
                cal_items = [item for _, item in calibration_batch]
                if reference is None:
                    cuts = legacy_cutoffs([r for r, *_ in cal_items], selector, rule, target)
                    soft = end_to_end_cutoff(list(decision_records(cal_items, "softmin_b3", cuts)), target) if method == "B2" and cuts else None
                else:
                    cuts, soft = reference[key]

                def decisions(batch):
                    result = []
                    for meta, (row, scores, diagnostic) in batch:
                        candidate = next(iter(row.candidates[selector]), None)
                        state, name = decide_row(row, selector, RULES[rule], cuts)
                        _, oracle = decide_row(row, selector, RULES[rule], cuts, oracle=True) if row.enrolled else (None, None)
                        soft_scores = scores["softmin_b3"] if method == "B2" else {}
                        member = soft_scores.get(candidate)
                        reason = "verifier_" + state.lower()
                        if method == "B2" and name is not None and (soft is None or member is None or member < soft):
                            reason = "membership_unavailable" if soft is None else "membership_below_cutoff"
                            state, name = ("UNCALIBRATED" if soft is None else "UNCERTAIN"), None
                        if method == "B2" and oracle is not None and (soft is None or soft_scores.get(oracle, -np.inf) < soft):
                            oracle = None
                        result.append({**meta, "candidate": candidate, "name": name, "status": state,
                                       "reason": "accepted" if name is not None else reason, "membership": member,
                                       "oracle_confirmed": oracle,
                                       "bme_promoted": row.boosted.get(selector, False),
                                       "raw_by_reference": diagnostic["raw"],
                                       "verifier_evidence": list(score_vector(row, RULES[rule], candidate) or ())
                                       if candidate else None})
                    return result

                cal = decisions(calibration_batch)
                for cohort, batch in test.items():
                    queries = decisions(batch)
                    counts = measure(queries)
                    counts["oracle_correct"] = sum(q["enrolled"] and q["oracle_confirmed"] == q["true"] for q in queries)
                    counts["abstain"] = counts["no_name"]
                    pooled[cohort, target, method].update(counts)
                    all_rows.append({"day": day, "cohort": cohort, "target": target, "method": method, "cutoffs": cuts,
                                     "softmin_cutoff": soft, "calibration": add_rates(dict(measure(cal))),
                                     "metrics": add_rates(dict(counts)), "queries": queries})
    aggregate = [{"cohort": c, "target": t, "method": m, **add_rates(dict(counts))}
                 for (c, t, m), counts in pooled.items()]
    return all_rows, aggregate


def replay(bench, ev, folds_source, rows):
    soft = load("softmin_results")
    prev = {"B0": "v4_capped", "B1": "fixed_radius", "B2": "softmin_b3"}
    saved = {(f["day"], f["target"], f["cohort"], f["method"]): f for f in soft["folds"] if f["scenario"] == "original"}
    checked = Counter()
    for f in rows:
        prior = saved[f["day"], f["target"], f["cohort"], prev[f["method"]]]
        assert list(f["cutoffs"]) == prior["verifier_thresholds"] and f["softmin_cutoff"] == prior["membership_cutoff"]
        for q, expected in zip(f["queries"], prior["queries"], strict=True):
            assert (q["uuid"], q["enrolled"], q["candidate"], q["name"] is not None, q["membership"]) == (
                expected["uuid"], expected["enrolled"], expected["candidate"], expected["state"] == "KNOWN", expected["score"])
            assert q["verifier_evidence"] == expected["verifier_score_margin"]
            checked[f["method"]] += 1

    next_rows = {(f["day"], "cross" if f["cohort"] == "test" else f["cohort"], f["selector"], f["method"]): f
                 for f in load("next_verification")["folds"] if f["target"] == .25}
    metric_rows = {(f["day"], f["cohort"]): f for f in load("metric_learning_results")["folds"]
                   if (f["target"], f["scenario"], f["method"]) == (.25, "original", "V4 capped")}
    for f in rows:
        if f["target"] != .25 or f["method"] not in ("B0", "B1"):
            continue
        keys = [("metric", metric_rows[f["day"], f["cohort"]])] if f["method"] == "B0" else []
        if f["cohort"] != "unknown_only":
            keys.append(("next", next_rows[f["day"], f["cohort"], *METHODS[f["method"]]]))
        for source, old in keys:
            prior = {(r["uuid"], r["enrolled"]): r for r in old["queries"]}
            for q in f["queries"]:
                expected = prior[q["uuid"], q["enrolled"]]
                assert (q["candidate"], q["name"], q["status"]) == (expected["candidate"],
                    expected.get("name", expected.get("confirmed")), expected["status"] if "status" in expected else expected["state"])
                checked[source] += 1
    m = {(q["day"], q["cohort"], q["uuid"], q["enrolled"]): q for q in load("membership_multirep")["traces"]
         if q["scenario"] == "original" and q["target"] == .25}
    sel = {(f["day"], f["cohort"]): f for f in load("selective_results")["folds"]
           if (f["scenario"], f["target"], f["method"]) == ("original", .25, "S5")}
    tr = {(f["day"], f["cohort"]): f for f in load("selective_diagnostics")["fold_tests"]
          if (f["scenario"], f["target"], f["method"]) == ("original", .25, "S5")}
    trials = {t.id: t for t in bench.inputs.trials}
    for day, _, cohorts, _ in folds_source:
        for cohort, pairs in cohorts.items():
            cfg = sel[day, cohort]
            policy = Policy(cfg["routing"]["low"], cfg["routing"]["high"])
            records = []
            for _, item in score_batch(bench, ev, pairs):
                rec = make_record(item, cfg["radius_cutoffs"], cfg["softmin_cutoff"], bench.bundles["fixed_bme"], trials)
                assert item[1]["multimin_detector_calibration"] == m[day, cohort, rec["uuid"], rec["enrolled"]]["scores"]["multi_min"]
                checked["multi_min"] += 1
                records.append(rec)
            for q, old in zip(outcomes(records, "G1", cfg["fit"], policy), tr[day, cohort]["queries"], strict=True):
                keys = ("uuid", "enrolled", "name", "candidate", "confidence", "route", "status")
                assert tuple(q[k] for k in keys) == tuple(old[k] for k in keys)
                checked["B3"] += 1
    return dict(checked)


def bridge_output(bench):
    return apply_alignment(bench.inputs.fronts[2], np.asarray(bench.matrix[-1][2]["alignment"]))


def signal_stages(bench, traces):
    base, exposure = (np.stack([trace[i] for trace in traces]) for i in (0, 1))
    levels = baseline_levels(base, traces)
    raw = response(exposure, base, levels["pre30"], "mixed")
    q25, q75 = np.quantile(raw[bench.inputs.train], [.25, .75], axis=(0, 2))
    return {"raw_response_iqr_scaled_for_distance": raw / np.maximum(q75[None,:,None] - q25[None,:,None], 1e-9),
            "pre30_after_scale": bench.inputs.fronts[2], "pre30_after_bridge": bridge_output(bench),
            "features36": bench.matrix[4], "v3": 1 - bench.matrix[0][...,0], "v4": 1 - bench.matrix[0][...,1]}


def stage_distance(values, *, precomputed=False):
    if precomputed:
        return np.maximum(values, 0.)
    flattened = values.reshape(len(values), -1)
    return torch.cdist(torch.from_numpy(flattened.astype("float64")), torch.from_numpy(flattened.astype("float64"))).numpy()


def separation(bench, stages, protocol, variant):
    trials = bench.inputs.trials
    groups = defaultdict(list)
    for layer, values in stages.items():
        matrix = stage_distance(values, precomputed=layer in ("v3", "v4"))
        for day, _, cohorts, _ in protocol:
            for cohort in ("cross", "same_session"):
                for c, known in cohorts.get(cohort, ()):
                    if not known:
                        continue
                    tr = trials[c.query]
                    same = [j for j in c.gallery if trials[j].label == tr.label]
                    other = [j for j in c.gallery if trials[j].label != tr.label]
                    if same and other:
                        genuine, impostor = min(matrix[c.query, j] for j in same), min(matrix[c.query, j] for j in other)
                        for scope in (day, "pooled"):
                            groups[layer, scope, cohort].append((tr.label, tr.session, genuine, impostor))
    summary = []
    for (layer, day, cohort), samples in groups.items():
        session = defaultdict(list)
        for who, sess, gen, imp in samples:
            session[who, sess].append((gen, imp))
        # First collapse repeated queries from the same identity/session.
        xy = np.array([np.median(v, axis=0) for v in session.values()])
        gen, imp = xy.T
        gap = imp - gen
        summary.append({"variant": variant, "stage": layer, "day": day, "cohort": cohort, "queries": len(samples),
                        "identity_session_groups": len(xy), "genuine_p25": float(np.quantile(gen,.25)),
                        "genuine_median": float(np.median(gen)), "genuine_p75": float(np.quantile(gen,.75)),
                        "impostor_p25": float(np.quantile(imp,.25)), "impostor_median": float(np.median(imp)),
                        "impostor_p75": float(np.quantile(imp,.75)), "gap_p25": float(np.quantile(gap,.25)),
                        "gap_median": float(np.median(gap)), "gap_p75": float(np.quantile(gap,.75)),
                        "rho": float(np.median(gen) / max(np.median(imp), 1e-12)),
                        "gap_positive_query": int(sum(imp > gen for _, _, gen, imp in samples))})
    return summary


def hard_plots(output, bench, after, before_rows):
    import matplotlib
    matplotlib.use("Agg")
    from matplotlib import pyplot as plt

    folder = output / "plots"
    folder.mkdir(exist_ok=True)
    trials = bench.inputs.trials
    idx = {t.id: i for i, t in enumerate(trials)}
    records = [q for f in before_rows if (f["cohort"], f["method"], f["target"]) == ("cross", "B2", .25)
               for q in f["queries"]]
    refs = {}
    for prefix in HARD:
        q = next(r for r in records if r["uuid"].startswith(prefix) and r["enrolled"])
        i = idx[q["uuid"]]
        g = [idx[uid] for uid in q["gallery"]]
        near = lambda known: max((j for j in g if (trials[j].label == q["true"]) == known),
                                  key=lambda j: bench.matrix[0][i, j, 2])
        same, other = near(True), near(False)
        pseudo = next(r for r in records if r["uuid"] == q["uuid"] and not r["enrolled"])
        refs[prefix] = {"query": q["uuid"], "genuine_reference": trials[same].id, "impostor_reference": trials[other].id,
                        "known_candidate": q["candidate"], "pseudo_unknown_candidate": pseudo["candidate"],
                        "reference_metric": "C0 Features36 nearest reference in fixed known gallery"}
        fig, axes = plt.subplots(6, 2, figsize=(10, 11), sharex=True, layout="constrained")
        for col, (name, b) in enumerate((("C0 std", bench), ("C1 MAD", after))):
            aligned = bridge_output(b)
            for c, key in enumerate(KEYS):
                ax = axes[c, col]
                if c == 0:
                    ax.set_title(name)
                for j, label in ((i, prefix), (same, "Genuine " + trials[same].id[:8]),
                                 (other, "Impostor " + trials[other].id[:8])):
                    ax.plot(aligned[j,c], linewidth=1, label=label)
                if col == 0:
                    ax.set_ylabel(key.replace("_voltage_v", "").replace("_resistance_ohm", ""))
                if c == 5:
                    ax.set_xlabel("Exposure sample")
        axes[0,0].legend(fontsize=7)
        fig.suptitle(f"{prefix}: exposure after affine bridge · same three raw trials")
        fig.savefig(folder / f"{prefix}.png", dpi=120)
        plt.close(fig)
    return refs


def summarize_archive_audit(bench, audit):
    archive = {bench.inputs.trials[i].id for i in bench.inputs.train}
    decisions = {}
    for key in KEYS:
        rows = [r for r in audit if r["uuid"] in archive and r["channel"] == key]
        decisions[key] = {"n": len(rows), "std_floor": sum(r["std_on_floor"] for r in rows),
                          "mad_floor": sum(r["mad_on_floor"] for r in rows),
                          "std_over_mad_at_least_2": sum(r["std_over_mad"] >= 2 for r in rows)}
    return decisions


def main():
    torch.set_num_threads(1)
    torch.manual_seed(42)
    OUTPUT.mkdir(parents=True, exist_ok=True)
    data = Path("data").resolve(strict=True)
    bench = Benchmark(data)
    protocol = list(folds(bench))
    ev = SoftminEvidence(bench)
    c0_rows, c0 = evaluate(bench, ev, protocol)
    checks = replay(bench, ev, protocol, c0_rows)
    print(f"C0 replay {checks}", flush=True)
    traces, audit, availability = write_audit(OUTPUT, bench, data)
    assessment = summarize_archive_audit(bench, audit)
    control = signal_stages(bench, traces)
    assoc = association(bench, audit, -bench.matrix[0][...,2], native_cases(bench))
    rows, aggregate, sep = {"C0": c0_rows}, {"C0": c0}, separation(bench, control, protocol, "C0")
    artifacts = {"C0": {"fronts": bench.matrix[-1], "fixed_z": bench.parameters["fixed_z"]}}
    c1 = any(r["std_floor"] >= .2 * r["n"] or r["std_over_mad_at_least_2"] >= .1 * r["n"]
             for r in assessment.values() if r["n"])
    hard_trace = {}
    if c1:
        frozen = {(f["day"],f["target"],f["method"]): (f["cutoffs"],f["softmin_cutoff"]) for f in c0_rows}
        for name, refit, indices in (("C1_frozen", False, (1, 2)), ("C1_refit", True, (1, 2)),
                                     ("C1_v4_only", True, (1,)), ("C1_f36_only", True, (2,))):
            changed, artifact = corrected(bench, traces, refit=refit, front_indices=indices)
            for i in set(range(3)) - set(indices):
                np.testing.assert_array_equal(changed.matrix[0][..., i], bench.matrix[0][..., i])
            changed_ev = SoftminEvidence(changed)
            if not refit:
                changed_ev.base.scales = ev.base.scales
            artifact["membership_scales"] = changed_ev.base.scales
            artifacts[name] = artifact
            rows[name], aggregate[name] = evaluate(changed, changed_ev, protocol, reference=None if refit else frozen)
            sep.extend(separation(changed, signal_stages(changed, traces), protocol, name))
            if name == "C1_refit":
                hard_trace = hard_plots(OUTPUT, bench, changed, c0_rows)
            print(f"Completed {name}", flush=True)
    states = {"C1": "RUN" if c1 else "NOT_RUN_NO_NOISE_SCALE_SIGNAL",
              "C2": "NOT_RUN_NO_INDEPENDENT_BASELINE_SLOPE_TO_EXPOSURE_VALIDATION",
              "C3": "UNAVAILABLE_NO_VERIFIED_NONZERO_STANDARD", "C4": "NOT_RUN_C2_C3_UNAVAILABLE",
              "P5": "NOT_RUN_NO_INDEPENDENT_IMPROVEMENT", "independent_test": "UNAVAILABLE"}
    write_json(OUTPUT / "correction_artifact.json", {"seed": 42, "checkpoint_parameters": bench.parameters,
               "variants": artifacts, "status": states, "audit_archive_qualification": assessment})
    write_csv(OUTPUT / "separation_by_fold.csv", sep)
    write_json(OUTPUT / "preprocessing_results.json", {"replay": checks, "status": states, "results": aggregate,
               "folds": rows, "excluded": [{"day": day, **excluded} for day, _, _, excluded in protocol]})
    write_csv(OUTPUT / "preprocessing_results.csv", [{"variant": k, **row} for k, values in aggregate.items() for row in values])
    write_json(OUTPUT / "diagnostics.json", {"archive_scale_audit": assessment, "archive_spearman": assoc,
               "pairing_method": "nearest genuine and hardest other on the same gallery; median by identity/session",
               "hard_case_references": hard_trace, "availability": availability,
               "protocol": [{"day": day, "calibration": [base_record(bench.inputs, c, k) for c, k in cal],
                             "test": {name: [base_record(bench.inputs, c, k) for c, k in cases]
                                      for name, cases in cohorts.items()}} for day, cal, cohorts, _ in protocol]})


if __name__ == "__main__":
    main()
