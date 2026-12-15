"""Evaluate candidate Soft-min with a frozen Radius + Margin verifier."""

from collections import Counter, defaultdict
import json

import numpy as np

from models_v5.december import TEST_DAYS
from scripts.benchmark_open_set_next import (
    OUTPUT, RULES, add_rates, decide_row, gallery_scenarios, legacy_cutoffs, score_vector, setup,
    write_csv, write_json,
)
from scripts.benchmark_unknown_membership import grid, novel_cases
from scripts.benchmark_unknown_membership_multirep import Evidence, detector_threshold, restrict_gallery


TARGETS = (0., .10, .25, .50)
BASE = ("v4_capped", "fixed_radius", "multimin_detector_calibration")
METHODS = (*BASE, "multimin_end_to_end", "mean_end_to_end", "softmin_b1", "softmin_b3",
           *(f"same_ref_b{beta}_a{alpha}" for beta in (1, 3) for alpha in (0, 50)))


def softmin(cnn, f36, beta, weight=.5):
    """Stable weighted soft minimum, exact mean when beta is zero."""
    if beta < 0 or not 0 < weight < 1:
        raise ValueError("Require nonnegative beta and two positive weights.")
    cnn, f36 = np.asarray(cnn, dtype=float), np.asarray(f36, dtype=float)
    if beta == 0:
        return weight * cnn + (1 - weight) * f36
    # Shift by the smaller term so neither exponent can overflow.
    lower = np.minimum(cnn, f36)
    return lower - np.logaddexp(np.log(weight) - beta * (cnn - lower),
                               np.log1p(-weight) - beta * (f36 - lower)) / beta


def session_fusion(labels, sessions, scores, alpha):
    grouped = defaultdict(dict)
    for p, s, value in zip(labels, sessions, scores, strict=True):
        grouped[p][s] = max(grouped[p].get(s, -np.inf), float(value))
    return {p: (1 - alpha) * max(values.values()) + alpha * float(np.mean(list(values.values())))
            for p, values in grouped.items()}


def end_to_end_cutoff(records, target):
    if {r["enrolled"] for r in records} != {True, False}:
        return None
    eligible = [r["score"] for r in records if r["score"] is not None]
    if not eligible:
        return None
    no_match = sum(not r["enrolled"] for r in records)
    best = None
    for cutoff in grid(eligible):
        accepted = [r for r in records if r["passed"] and r["score"] is not None and r["score"] >= cutoff]
        false = sum(not r["enrolled"] for r in accepted)
        wrong = sum(r["enrolled"] and r["true"] != r["candidate"] for r in accepted)
        if false / no_match > target or wrong:
            continue
        correct = len(accepted) - false
        key = (correct, -false, cutoff)
        if best is None or key > best:
            best = key
    return best[-1] if best else None


class SoftminEvidence:
    def __init__(self, bench):
        self.bench = bench
        self.base = Evidence(bench)
        self.cache = {}

    def item(self, case, enrolled):
        key = case, enrolled
        if key not in self.cache:
            row, old = self.base.score(case, enrolled)
            trials = self.bench.inputs.trials
            sessions = tuple(trials[j].session for j in case.gallery)
            raw = row.raw
            center, scale = np.transpose([self.base.scales[k] for k in ("v3", "v4", "f36")])
            z = (raw - center) / scale
            cnn_ref, f36_ref = z[:, :2].mean(axis=1), z[:, 2]
            # Equal weights let legacy min and mean reconstruct the two groups
            # without changing the old identity-level computation.
            cnn_id, f36_id = {}, {}
            for p in row.people:
                columns = z[np.asarray(row.labels) == p].max(axis=0)
                cnn_id[p], f36_id[p] = float(columns[:2].mean()), float(columns[2])
            scores = {"multimin_detector_calibration": old["multi_min"], "multimin_end_to_end": old["multi_min"],
                      "mean_end_to_end": old["multi_mean"]}
            for beta in (1, 3):
                scores[f"softmin_b{beta}"] = {p: float(softmin(cnn_id[p], f36_id[p], beta)) for p in row.people}
                pairs = softmin(cnn_ref, f36_ref, beta)
                for alpha in (0, 50):
                    scores[f"same_ref_b{beta}_a{alpha}"] = session_fusion(row.labels, sessions, pairs, alpha / 100)
            diagnostic = {"uuid": row.trial.id, "enrolled": enrolled, "true": row.label,
                          "gallery": [{"uuid": ref, "identity": p, "session": s}
                                      for ref, p, s in zip(row.references, row.labels, sessions, strict=True)],
                          "candidate": {k: next(iter(v), None) for k, v in row.candidates.items()},
                          "raw": raw.tolist(), "fixed_z": z.tolist(), "cnn_identity": cnn_id, "f36_identity": f36_id,
                          "cnn_minus_f36": {p: cnn_id[p] - f36_id[p] for p in row.people}, "membership": scores,
                          "reference_sessions": {p: len({s for label, s in zip(row.labels, sessions) if label == p})
                                                 for p in row.people}}
            self.cache[key] = row, scores, diagnostic
        return self.cache[key]


def decision_records(items, method, thresholds):
    selector, verifier = ("v4", "capped") if method == "v4_capped" else ("fixed_bme", "radius")
    for row, scores, _ in items:
        state, confirmed = decide_row(row, selector, RULES[verifier], thresholds)
        candidate = next(iter(row.candidates[selector]), None)
        values = scores.get(method, {})
        yield {"uuid": row.trial.id, "enrolled": row.enrolled, "true": row.label,
               "candidate": candidate, "verifier_state": state, "passed": confirmed is not None,
               "verifier_score_margin": score_vector(row, RULES[verifier], candidate) if candidate else None,
               "score": values.get(candidate), "best_membership": max(values.values()) if values else None}


def score_records(records, cutoff, *, baseline=False):
    counts = Counter({k: 0 for k in ("known", "unknown", "known_correct", "unknown_false_accept",
                                    "known_wrong_accept", "verifier_known_correct", "verifier_unknown_false_accept",
                                    "verifier_uncertain", "verifier_unknown", "membership_blocked",
                                    "no_candidate", "uncalibrated", "invalid", "no_name")})
    traces = []
    for row in records:
        membership = row["score"] is not None and cutoff is not None and row["score"] >= cutoff
        accepted = row["passed"] and (baseline or membership)
        correct = row["candidate"] == row["true"]
        counts["known" if row["enrolled"] else "unknown"] += 1
        counts["known_correct"] += row["enrolled"] and accepted and correct
        counts["unknown_false_accept"] += not row["enrolled"] and accepted
        counts["known_wrong_accept"] += row["enrolled"] and accepted and not correct
        counts["verifier_known_correct"] += row["enrolled"] and row["passed"] and correct
        counts["verifier_unknown_false_accept"] += not row["enrolled"] and row["passed"]
        counts["verifier_uncertain"] += row["verifier_state"] == "UNCERTAIN"
        counts["verifier_unknown"] += row["verifier_state"] == "UNKNOWN"
        counts["membership_blocked"] += not baseline and row["passed"] and not membership
        counts["no_candidate"] += row["candidate"] is None
        counts["uncalibrated"] += row["verifier_state"] == "UNCALIBRATED" or (not baseline and cutoff is None)
        counts["no_name"] += not accepted
        reason = ("accepted" if accepted else "verifier_" + row["verifier_state"].lower()
                  if not row["passed"] else "membership_unavailable" if cutoff is None
                  else "candidate_membership_below_cutoff")
        traces.append({**row, "membership_pass": None if baseline else membership,
                       "state": "KNOWN" if accepted else "NO_NAME", "reason": reason})
    return dict(counts), traces


def folds(bench):
    inputs = bench.inputs
    source = inputs.protocols["december_cross"]
    for day in TEST_DAYS:
        others = set(TEST_DAYS) - {day}
        held = {t.session for t in inputs.trials if t.day == day}
        calibration, removed_cal = gallery_scenarios(
            inputs, (c for c in source if inputs.trials[c.query].day in others
                     and inputs.trials[c.query].session not in held), others, held)
        cross, removed_test = gallery_scenarios(inputs, (c for c in source if inputs.trials[c.query].day == day),
                                                others, held)
        cohorts = {"cross": cross}
        if day == TEST_DAYS[-1]:
            cohorts["same_session"], _ = gallery_scenarios(inputs, inputs.protocols["december_verify"], {day})
            cohorts["unknown_only"] = [(c, False) for c in novel_cases(inputs, day)]
        assert all(inputs.trials[j].day != day and inputs.trials[j].session not in held
                   for c, _ in calibration + cross for j in c.gallery)
        assert all(inputs.trials[c.query].session not in held for c, _ in calibration)
        yield day, calibration, cohorts, {"calibration": removed_cal, "cross": removed_test}


def check_replay(rows, *, root=OUTPUT):
    """Compare original-gallery controls with archived aggregates and known UUID decisions."""
    next_benchmark = json.loads((root / "next_verification.json").read_text(encoding="utf8"))
    multirep = json.loads((root / "membership_multirep.json").read_text(encoding="utf8"))
    amev = json.loads((root / "amev_fpir_0.25.json").read_text(encoding="utf8"))
    before = {(r["cohort"], r["selector"], r["method"]): r for r in next_benchmark["results"]
              if r["target"] == .25}
    old_multi = {(r["cohort"], r["selector"], r["verifier"]): r for r in multirep["results"]
                 if (r["scenario"], r["target"], r["detector"], r["rule"]) ==
                 ("original", .25, "multi_min", "candidate_pass")}
    counts = ("known_correct", "unknown_false_accept", "known_wrong_accept")
    compared = 0
    for r in rows:
        if (r["scenario"], r["target"]) != ("original", .25) or r["method"] not in BASE:
            continue
        c, m = r["cohort"], r["method"]
        if m == "multimin_detector_calibration":
            source = old_multi[c, "fixed_bme", "radius"]
        elif c != "unknown_only":
            s, v = ("v4", "capped") if m == "v4_capped" else ("fixed_bme", "radius")
            source = before["test" if c == "cross" else c, s, v]
            old = amev["results"][s][v] if c == "cross" else amev["folds"][TEST_DAYS[-1]][s][v]["same_session"]
            assert all(source[k] == old[old_k] for k, old_k in
                       zip(counts, ("correct_known", "false_accepts", "wrong_known"), strict=True))
        else:
            continue
        assert all(r[k] == source[k] for k in counts), (c, m, r, source)
        compared += 1
    return compared


def run(bench):
    evidence = SoftminEvidence(bench)
    pooled, results, diagnostics, curves = defaultdict(Counter), [], [], []
    scenarios = {"original": (None, None, TARGETS), "two_refs": (None, 2, (.25,)),
                 "four_people_two_refs": (4, 2, (.25,))}
    for day, calibration, cohorts, excluded in folds(bench):
        for scenario, (people, refs, targets) in scenarios.items():
            def prepare(pairs):
                return [evidence.item(restrict_gallery(bench.inputs, c, enrolled, people_limit=people,
                                                       references_per_person=refs), enrolled) for c, enrolled in pairs]
            train = prepare(calibration)
            test = {name: prepare(cases) for name, cases in cohorts.items()}
            diagnostics.append({"day": day, "scenario": scenario, "excluded": excluded,
                                "calibration": [d for _, _, d in train],
                                "queries": {c: [d for _, _, d in rows] for c, rows in test.items()}})
            for target in targets:
                radius = legacy_cutoffs([r for r, _, _ in train], "fixed_bme", "radius", target)
                capped = legacy_cutoffs([r for r, _, _ in train], "v4", "capped", target)
                for method in METHODS:
                    threshold = capped if method == "v4_capped" else radius
                    baseline = method in BASE[:2]
                    cal = list(decision_records(train, method, threshold))
                    if method == "multimin_detector_calibration":
                        cutoff = detector_threshold([(r, {"min": s[method]}) for r, s, _ in train], "min", target)
                    elif baseline or threshold is None:
                        cutoff = None
                    else:
                        cutoff = end_to_end_cutoff(cal, target)
                    if not baseline:
                        for possible in grid(r["score"] for r in cal):
                            metrics, _ = score_records(cal, possible)
                            curves.append({"day": day, "scenario": scenario, "target": target, "method": method,
                                           "cutoff": possible, **add_rates(metrics)})
                    cal_metrics, _ = score_records(cal, cutoff, baseline=baseline)
                    for cohort, items in test.items():
                        rows = list(decision_records(items, method, threshold))
                        metrics, trace = score_records(rows, cutoff, baseline=baseline)
                        pooled[scenario, target, cohort, method].update(metrics)
                        results.append({"scenario": scenario, "day": day, "target": target, "cohort": cohort,
                                        "method": method, "verifier_thresholds": threshold,
                                        "membership_cutoff": cutoff, "calibration": add_rates(cal_metrics),
                                        "metrics": add_rates(metrics), "queries": trace})
        print(f"Completed held day {day}", flush=True)
    summary = [{"scenario": s, "target": t, "cohort": c, "method": m, **add_rates(dict(counts))}
               for (s, t, c, m), counts in pooled.items()]
    return summary, results, diagnostics, curves, evidence.base.scales


def main():
    output, bench = setup()
    summary, results, diagnostics, curves, scales = run(bench)
    compared = check_replay(summary)
    write_json(output / "softmin_results.json", {"p0_aggregate_checks": compared, "parameters": bench.parameters,
                                                "archive_score_scales": scales,
                                                "results": summary, "folds": results, "calibration_curves": curves})
    write_json(output / "softmin_diagnostics.json", {"excluded_qc": bench.inputs.excluded, "folds": diagnostics})
    write_csv(output / "softmin_results.csv", summary)
    print(f"Verified {compared} legacy aggregates; wrote {len(results)} fold/cohort results.")


if __name__ == "__main__":
    main()
