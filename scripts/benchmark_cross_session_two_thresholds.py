"""Evaluate low/medium/high routing with the original cross-session signal front."""

from collections import Counter, defaultdict
from itertools import product
from math import isfinite
from pathlib import Path

import torch

from scripts.audit_cross_session_signal import OUTPUT
from scripts.benchmark_cross_session_preprocessing import score_batch, load
from scripts.benchmark_open_set_metric import measure
from scripts.benchmark_open_set_next import Benchmark, RULES, add_rates, decide_row, legacy_cutoffs, passes, score_vector
from scripts.benchmark_open_set_next import write_csv, write_json
from scripts.benchmark_selective_verification import raw_fixed
from scripts.benchmark_unknown_membership import grid
from scripts.benchmark_unknown_membership_multirep import restrict_gallery
from scripts.benchmark_unknown_softmin import TARGETS, SoftminEvidence, folds


POLICIES = {"literal_v4": (False, "v4"), "guarded_v4": (True, "v4"),
            "guarded_cross_or": (True, "cross_or"), "guarded_cross_and": (True, "cross_and"),
            "guarded_bme_rescue": (True, "bme_rescue")}
SCENARIOS = {"original": (None, None, TARGETS), "two_refs": (None, 2, (.25,)),
             "four_people_two_refs": (4, 2, (.25,))}


def decide(evidence, lower, upper, *, guard, middle):
    """Use the best capped score in the gallery for routing, and classify only on a valid proposal."""
    g = evidence["gate_score"]
    if g is None or not isfinite(g):
        return "NONE", "UNCERTAIN", None, "missing_gate_score"
    if lower is not None and g < lower:
        return "LOW", "PREDICTED_UNKNOWN", None, "below_lower_threshold"
    proposal = evidence["v4_candidate"]
    if upper is not None and g >= upper and proposal is not None and (not guard or evidence["v4_capped_agree"]):
        return "HIGH", "KNOWN", proposal, "v4_direct"
    if evidence["v4_verified"] is not None:
        return "MIDDLE", "KNOWN", evidence["v4_verified"], "v4_capped_margin"
    if middle != "v4" and evidence["fixed_capped_pass"]:
        radius, no_a1 = evidence["fixed_radius_pass"], evidence["fixed_no_a1_pass"]
        supported = (radius and no_a1) if middle == "cross_and" else (radius or no_a1)
        if middle == "bme_rescue":
            supported = radius and no_a1 and evidence["bme_changed_identity"]
        if supported:
            return "MIDDLE", "KNOWN", evidence["fixed_candidate"], "fixed_confirmed_by_capped_and_other_verifier"
    return "MIDDLE", "UNCERTAIN", None, "middle_verifier_rejected"


def routed(rows, lower, upper, *, guard, middle):
    output = []
    for row in rows:
        route, status, name, reason = decide(row, lower, upper, guard=guard, middle=middle)
        output.append({**row, "route": route, "status": status, "name": name, "reason": reason,
                       "candidate": row["fixed_candidate"] if reason == "fixed_confirmed_by_capped_and_other_verifier"
                       else row["v4_candidate"]})
    return output


def metrics(rows):
    counts = measure(rows)
    counts.update(dict.fromkeys(("known_low", "unknown_low", "high_calls", "high_correct", "high_false_accept",
                                  "high_wrong", "middle_calls", "middle_rescued", "extra_unknown_accept",
                                  "baseline_correct_lost", "middle_disagreement"), 0))
    for q in rows:
        enrolled, name, route = q["enrolled"], q["name"], q["route"]
        correct = enrolled and name == q["true"]
        baseline_correct = enrolled and q["v4_verified"] == q["true"]
        counts["known_low"] += route == "LOW" and enrolled
        counts["unknown_low"] += route == "LOW" and not enrolled
        counts["high_calls"] += route == "HIGH"
        counts["high_correct"] += route == "HIGH" and correct
        counts["high_false_accept"] += route == "HIGH" and not enrolled and name is not None
        counts["high_wrong"] += route == "HIGH" and enrolled and name != q["true"]
        counts["middle_calls"] += route == "MIDDLE"
        counts["middle_rescued"] += route == "MIDDLE" and correct and not baseline_correct
        counts["extra_unknown_accept"] += not enrolled and name is not None and q["v4_verified"] is None
        counts["baseline_correct_lost"] += baseline_correct and not correct
        counts["middle_disagreement"] += route == "MIDDLE" and q["v4_candidate"] != q["fixed_candidate"]
    return counts


def fit_policy(rows, target, *, guard, middle):
    unknown = sum(not r["enrolled"] for r in rows)
    if not unknown or unknown == len(rows):
        return None
    edges = grid(r["gate_score"] for r in rows)
    best = None
    for lower, upper in product([None, *edges], [None, *edges]):
        if lower is not None and upper is not None and lower >= upper:
            continue
        counts = metrics(routed(rows, lower, upper, guard=guard, middle=middle))
        if (counts["known_low"] or counts["high_false_accept"] or counts["known_wrong_accept"]
                or counts["unknown_false_accept"] / unknown > target):
            continue
        # Do not mark a region active without even one supporting calibration example.
        if (lower is not None and not counts["unknown_low"]) or (upper is not None and not counts["high_correct"]):
            continue
        key = (counts["known_correct"], -counts["unknown_false_accept"], counts["unknown_low"],
               counts["high_correct"], -counts["middle_calls"], upper if upper is not None else float("inf"))
        if counts["known_correct"] and (best is None or key > best[0]):
            best = key, (lower, upper)
    return best[1] if best else None


def make_rows(batch, cutoffs, bundle):
    rows = []
    for metadata, (row, _, _) in batch:
        v4 = next(iter(row.candidates["v4"]), None)
        fixed = next(iter(row.candidates["fixed_bme"]), None)
        _, pre_bme = raw_fixed(row, bundle)
        capped = score_vector(row, RULES["capped"], v4) if v4 is not None else None
        agree = capped is not None and capped[1] > 0.
        state, verified = decide_row(row, "v4", RULES["capped"], cutoffs["capped"])
        fixed_values = {method: score_vector(row, RULES[method], fixed) if fixed is not None else None
                        for method in cutoffs}
        fixed_pass = {method: cutoff is not None and passes(fixed_values[method], cutoff, "and")
                      for method, cutoff in cutoffs.items()}
        rows.append({**metadata, "gate_score": max(row.scores["capped"], default=None),
                     "v4_candidate": v4, "v4_capped": capped, "v4_capped_agree": agree,
                     "v4_status": state, "v4_verified": verified, "fixed_candidate": fixed,
                     "fixed_before_bme": pre_bme,
                     "bme_changed_identity": bool(row.boosted["fixed_bme"] and pre_bme and fixed and fixed != pre_bme),
                     "fixed_capped_pass": fixed_pass["capped"], "fixed_radius_pass": fixed_pass["radius"],
                     "fixed_no_a1_pass": fixed_pass["no_a1"], "fixed_evidence": fixed_values})
    return rows


def baseline(rows):
    return [{**r, "route": "CONTROL", "name": r["v4_verified"], "status": r["v4_status"],
             "candidate": r["v4_candidate"], "reason": "v4_capped_baseline"} for r in rows]


def run_scenario(bench, ev, saved, scenario, people, refs, targets):
    result, pooled = [], defaultdict(Counter)
    replayed = 0
    for day, calibration, cohorts, _ in folds(bench):
        def prepare(cases):
            restricted = [(restrict_gallery(bench.inputs, case, enrolled, people_limit=people,
                                           references_per_person=refs), enrolled) for case, enrolled in cases]
            return score_batch(bench, ev, restricted)

        train = prepare(calibration)
        test = {name: prepare(cases) for name, cases in cohorts.items()}
        for target in targets:
            train_rows = [row for _, (row, _, _) in train]
            cutoffs = {method: legacy_cutoffs(train_rows, "v4" if method == "capped" else "fixed_bme", method, target)
                       for method in ("capped", "radius", "no_a1")}
            bundle = bench.bundles["fixed_bme"]
            cal = make_rows(train, cutoffs, bundle)
            queries = {cohort: make_rows(batch, cutoffs, bundle) for cohort, batch in test.items()}
            for cohort, rows in queries.items():
                prior = saved[scenario, day, cohort, target]
                assert list(cutoffs["capped"]) == prior["verifier_thresholds"]
                for q, old in zip(rows, prior["queries"], strict=True):
                    assert (q["uuid"], q["enrolled"], q["v4_candidate"], q["v4_verified"] is not None) == (
                        old["uuid"], old["enrolled"], old["candidate"], old["state"] == "KNOWN")
                    replayed += 1
            for method in ("B0", *POLICIES):
                fitted = None
                transform = baseline
                if method != "B0":
                    guard, middle = POLICIES[method]
                    fitted = fit_policy(cal, target, guard=guard, middle=middle)
                    if fitted is not None:
                        def transform(rows):
                            return routed(rows, *fitted, guard=guard, middle=middle)
                chosen = {"low": fitted[0], "high": fitted[1]} if fitted is not None else None
                scored_cal = transform(cal)
                for cohort, rows in queries.items():
                    trace = transform(rows)
                    counts = metrics(trace)
                    pooled[cohort,target,method].update(counts)
                    result.append({"scenario": scenario, "day": day, "target": target, "cohort": cohort, "method": method,
                                   "cutoffs": cutoffs, "thresholds": chosen, "fallback_b0": method != "B0" and fitted is None,
                                   "calibration": add_rates(dict(metrics(scored_cal))), "metrics": add_rates(dict(counts)),
                                   "queries": trace})
    summary = [{"scenario": scenario, "cohort": c, "target": t, "method": m, **add_rates(dict(counts))}
               for (c,t,m), counts in pooled.items()]
    return result, summary, replayed


def run(bench):
    ev = SoftminEvidence(bench)
    saved = {(f["scenario"], f["day"], f["cohort"], f["target"]): f for f in load("softmin_results")["folds"]
             if f["method"] == "v4_capped"}
    result, summary, replayed = [], [], 0
    for scenario, limits in SCENARIOS.items():
        local, pooled, checked = run_scenario(bench, ev, saved, scenario, *limits)
        result.extend(local)
        summary.extend(pooled)
        replayed += checked
    return {"provenance": bench.parameters, "front": "C0", "b0_replayed_decisions": replayed,
            "results": summary, "folds": result}


def main():
    torch.set_num_threads(1)
    torch.manual_seed(42)
    OUTPUT.mkdir(parents=True, exist_ok=True)
    result = run(Benchmark(Path("data").resolve(strict=True)))
    write_json(OUTPUT / "two_threshold_results.json", result)
    write_csv(OUTPUT / "two_threshold_results.csv", result["results"])
    print(f"Replayed {result['b0_replayed_decisions']} V4 decisions; evaluated {len(result['folds'])} fold outputs.")


if __name__ == "__main__":
    main()
