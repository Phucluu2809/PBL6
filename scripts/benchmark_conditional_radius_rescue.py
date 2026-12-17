"""Audit and benchmark conditional relaxation of the Radius margin after R1."""

from collections import Counter, defaultdict
import json
from math import isfinite
from pathlib import Path

import torch

from scripts.benchmark_adaptive_candidate_rescue import (
    OUTPUT, SCENARIOS, calibrate_base, draft, rescue, seeded_gallery, stats, valid_vector,
)
from scripts.benchmark_cross_session_preprocessing import score_batch
from scripts.benchmark_open_set_next import Benchmark, add_rates, gallery_scenarios, write_csv, write_json
from scripts.benchmark_unknown_membership import native_cases
from scripts.benchmark_unknown_softmin import SoftminEvidence, folds


def margin_case(row, cutoffs):
    """Return the positive margin deficit only if that is the single failed condition."""
    decision = rescue(row, "R1")
    if decision[1] != "BME" or decision[3] != "alternative_verify_fail":
        return None, "r1_not_bme_verifier_reject"
    if not row["fixed_capped_pass"] or not row["fixed_no_a1_pass"]:
        return None, "capped_or_no_a1_failed"
    if not valid_vector(row["fixed_evidence"]["radius"]) or not valid_vector(cutoffs["radius"]):
        return None, "radius_evidence_or_threshold_missing"
    absolute, margin = row["fixed_evidence"]["radius"]
    min_absolute, min_margin = cutoffs["radius"]
    if absolute < min_absolute:
        return None, "radius_absolute_failed"
    if margin >= min_margin:
        return None, "radius_margin_passed"
    return min_margin - margin, "radius_margin_only"


def prepare_rows(bench, batch, cuts):
    result = []
    for r in draft(bench, batch, cuts):
        gap, reason = margin_case(r, cuts)
        result.append({**r, "radius_margin_deficit": gap, "conditional_eligibility": reason,
                       "r1_decision": rescue(r, "R1")})
    return result


def calibrate(rows):
    """Choose the smallest useful observed gap, with no new erroneous names on calibration."""
    eligible = [r for r in rows if r["radius_margin_deficit"] is not None]
    positive = [r for r in eligible if r["enrolled"] and r["true"] == r["fixed_candidate"]]
    negative = [r for r in eligible if not r["enrolled"] or r["true"] != r["fixed_candidate"]]
    support = {"eligible": len(eligible), "genuine": len(positive), "negative": len(negative),
               "unknown": sum(not r["enrolled"] for r in eligible),
               "genuine_min_gap": min((r["radius_margin_deficit"] for r in positive), default=None),
               "negative_min_gap": min((r["radius_margin_deficit"] for r in negative), default=None)}
    if not positive or not negative:
        return None, {**support, "status": "insufficient_genuine_and_negative_margin_only_cases"}
    ceiling = support["negative_min_gap"]
    gaps = sorted({r["radius_margin_deficit"] for r in positive if r["radius_margin_deficit"] < ceiling})
    if not gaps:
        return None, {**support, "status": "genuine_not_separated_from_negative"}
    # The largest admissible genuine gap maximizes valid rescue. Use that observed gap, not a looser value.
    return gaps[-1], {**support, "status": "fitted"}


def apply(rows, tolerance=None, *, diagnostic=False):
    if tolerance is not None and (not isfinite(tolerance) or tolerance < 0):
        raise ValueError("Acceptance tolerance must be finite and nonnegative.")
    output = []
    for row in rows:
        state, route, name, reason = row["r1_decision"]
        gap = row["radius_margin_deficit"]
        added = gap is not None and (diagnostic or (tolerance is not None and gap <= tolerance))
        if added:
            state, route, name, reason = "KNOWN", "BME", row["fixed_candidate"], "conditional_radius_margin_pass"
        output.append({**row, "status": state, "route": route, "name": name, "reason": reason, "conditional_accept": added,
                       "candidate": row["fixed_candidate"] if route == "BME" else row["v4_candidate"]})
    return output


def augmented_metrics(rows):
    result = stats(rows)
    result["margin_only_eligible"] = sum(r["radius_margin_deficit"] is not None for r in rows)
    result["new_correct"] = sum(r["conditional_accept"] and r["enrolled"] and r["name"] == r["true"] for r in rows)
    result["new_unknown_false_accept"] = sum(r["conditional_accept"] and not r["enrolled"] for r in rows)
    result["new_known_wrong"] = sum(r["conditional_accept"] and r["enrolled"] and r["name"] != r["true"] for r in rows)
    result["primary_false_accept"] = sum(not r["enrolled"] and r["v4_verified"] is not None for r in rows)
    return result


def audit_known(rows, cuts):
    out = []
    for r in rows:
        if not r["enrolled"] or r["name"] is not None:
            continue
        out.append({"uuid": r["uuid"], "true": r["true"], "v4_candidate": r["v4_candidate"],
                    "v4_result_if_true_candidate": r["primary_oracle"], "primary_reject": r["primary_reject"],
                    "fixed_before_bme": r["fixed_before_bme"], "fixed_candidate": r["fixed_candidate"],
                    "bme_changed_identity": r["bme_changed_identity"], "branch": r["route"], "r1_reason": r["reason"],
                    "primary_capped": r["primary_evidence"]["capped"], "fixed_radius": r["fixed_evidence"]["radius"],
                    "fixed_capped_pass": r["fixed_capped_pass"], "fixed_no_a1_pass": r["fixed_no_a1_pass"],
                    "radius_cutoffs": cuts["radius"], "conditional_eligibility": r["conditional_eligibility"],
                    "radius_margin_deficit": r["radius_margin_deficit"]})
    return out


def archive_inventory(bench, ev):
    inputs = bench.inputs
    days = {inputs.trials[i].day for i in inputs.train}
    source = native_cases(bench)
    audit = []
    for day in sorted(days):
        held = {t.session for t in inputs.trials if t.day == day}
        others = days - {day}
        cal, _ = gallery_scenarios(inputs, [c for c in source if inputs.trials[c.query].day in others
                                            and inputs.trials[c.query].session not in held], others, held)
        test, _ = gallery_scenarios(inputs, [c for c in source if inputs.trials[c.query].day == day], others, held)
        cuts = calibrate_base(score_batch(bench, ev, cal), .25)
        rows = prepare_rows(bench, score_batch(bench, ev, test), cuts)
        _, support = calibrate(rows)
        audit.append({"day": day, "count": len(rows), "support": support})
    return audit


def run(bench):
    ev = SoftminEvidence(bench)
    old = json.loads((OUTPUT / "rescue_diagnostics.json").read_text(encoding="utf8"))
    prior = {(f["scenario"], f["day"], f["target"], f["cohort"]): f["queries"] for f in old["traces"] if f.get("method") == "R1"}
    protocol = list(folds(bench))
    archive = archive_inventory(bench, ev)
    pooled, result, missed, leaks = defaultdict(Counter), [], [], []
    replay = 0
    for scenario, people, refs, seed, targets in SCENARIOS:
        for day, calibration, cohorts, _ in protocol:
            def batch(cases):
                sampled = [(seeded_gallery(bench.inputs, case, known, people, refs, seed), known) for case, known in cases]
                return score_batch(bench, ev, sampled)

            training = batch(calibration)
            test = {k: batch(v) for k, v in cohorts.items()}
            for target in targets:
                cuts = calibrate_base(training, target)
                cal = prepare_rows(bench, training, cuts)
                tolerance, support = calibrate(cal)
                for cohort, batch_rows in test.items():
                    rows = prepare_rows(bench, batch_rows, cuts)
                    baseline = apply(rows)
                    previous = prior[scenario, day, target, cohort]
                    for r, old_r in zip(baseline, previous, strict=True):
                        keys = ("uuid", "enrolled", "gallery_hash", "route", "name", "status", "reason")
                        assert tuple(r[k] for k in keys) == tuple(old_r[k] for k in keys)
                        replay += 1
                    if target == .25 and cohort == "cross":
                        if scenario == "original":
                            missed.extend({"day": day, **r} for r in audit_known(baseline, cuts))
                        leaks.extend({"scenario": scenario, "day": day, "uuid": r["uuid"], "assigned": r["name"],
                                      "route": r["route"], "primary_capped": r["primary_evidence"]["capped"]}
                                     for r in baseline if not r["enrolled"] and r["name"] is not None)
                    for method, decisions in (("R1", baseline), ("conditional_radius", apply(rows, tolerance)),
                                              ("margin_ablation_diagnostic", apply(rows, diagnostic=True))):
                        counts = augmented_metrics(decisions)
                        pooled[scenario, cohort, target, method].update(counts)
                        trace = [{k: q[k] for k in ("uuid", "enrolled", "true", "v4_candidate", "fixed_candidate",
                                                   "gallery_hash", "route", "name", "reason", "conditional_eligibility",
                                                   "radius_margin_deficit", "conditional_accept")} for q in decisions]
                        result.append({"scenario": scenario, "day": day, "target": target, "cohort": cohort, "method": method,
                                       "thresholds": cuts, "tolerance": tolerance if method == "conditional_radius" else None,
                                       "calibration_support": support, "metrics": add_rates(dict(counts)), "queries": trace})
        print(f"Completed {scenario}", flush=True)
    summary = [{"scenario": s, "cohort": c, "target": t, "method": m, **add_rates(dict(counts))}
               for (s, c, t, m), counts in pooled.items()]
    return {"baseline_replayed_queries": replay, "provenance": bench.parameters, "archive_inner_inventory": archive,
            "results": summary, "folds": result, "missed_known_gallery_original": missed, "primary_and_rescue_leaks": leaks}


def main():
    torch.set_num_threads(1)
    torch.manual_seed(42)
    results = run(Benchmark(Path("data").resolve(strict=True)))
    write_json(OUTPUT / "conditional_radius_results.json", results)
    write_csv(OUTPUT / "conditional_radius_results.csv", results["results"])
    print(f"Replayed {results['baseline_replayed_queries']} R1 decisions; wrote {len(results['folds'])} fold results.")


if __name__ == "__main__":
    main()
