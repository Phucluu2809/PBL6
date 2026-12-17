"""Evaluate a single candidate rescue after a valid V4 rejection."""

from collections import Counter, defaultdict
from hashlib import sha256
import json
from math import isfinite
from pathlib import Path

import numpy as np
import torch

from robonose_s3.ensemble import normalize
from scripts.audit_cross_session_signal import OUTPUT as CROSS_SESSION
from scripts.benchmark_cross_session_preprocessing import load, score_batch
from scripts.benchmark_cross_session_two_thresholds import baseline, fit_policy, make_rows, routed
from scripts.benchmark_open_set_metric import measure
from scripts.benchmark_open_set_next import Benchmark, RULES, add_rates, decide_row, gallery_scenarios, legacy_cutoffs
from scripts.benchmark_open_set_next import score_vector, write_csv, write_json
from scripts.benchmark_robust_ensemble import unique_best
from scripts.benchmark_three_model_ensemble import Case
from scripts.benchmark_unknown_membership import grid, native_cases
from scripts.benchmark_unknown_membership_multirep import restrict_gallery
from scripts.benchmark_unknown_softmin import TARGETS, SoftminEvidence, folds


OUTPUT = Path("runtime/ensemble/candidate_rescue_next")
KEYS = ("capped", "radius", "no_a1")
SEEDS = (11, 29, 47)
SCENARIOS = [("original", None, None, None, TARGETS), ("two_refs", None, 2, None, (.25,)),
             ("four_people_two_refs", 4, 2, None, (.25,))]
SCENARIOS += [(f"{name}_seed{seed}", people, refs, seed, targets)
              for name, people, refs, _, targets in SCENARIOS[1:] for seed in SEEDS]


def valid_vector(values):
    return values is not None and len(values) == 2 and all(isfinite(v) for v in values)


def alternative(row, *, cross_selector=False):
    fixed, primary, before = row["fixed_candidate"], row["v4_candidate"], row["fixed_before_bme"]
    if not primary or not fixed or fixed == primary or fixed not in row["identities"]:
        return None
    if row["bme_changed_identity"] and before is not None and before != fixed:
        return "BME"
    if cross_selector and fixed == row["gallery_candidate"]:
        return "CROSS_SELECTOR"
    return None


def rescue(row, method, threshold=None, *, qc_ok=True, compatible=True):
    """Return the primary decision or one verified alternative. Offline labels are unused."""
    if not qc_ok:
        return "INVALID", "NONE", None, "qc_failed"
    if not row["gallery"]:
        return "EMPTY_GALLERY", "NONE", None, "gallery_empty"
    if not compatible or row["v4_status"] == "UNCALIBRATED":
        return "UNCALIBRATED", "NONE", None, "artifact_unavailable"
    if not row["v4_candidate"] or not valid_vector(row["primary_evidence"]["capped"]):
        return "UNCERTAIN", "NONE", None, "primary_evidence_unavailable"
    if row["v4_verified"] is not None:
        return "KNOWN", "PRIMARY", row["v4_verified"], "primary_pass"
    if method == "B0":
        return row["v4_status"], "NONE", None, row["primary_reject"]
    mode = alternative(row, cross_selector=method == "R3")
    if mode is None:
        return "UNCERTAIN", "NONE", None, "no_eligible_alternative"
    if not all(valid_vector(row["fixed_evidence"][j]) for j in KEYS):
        return "UNCERTAIN", mode, None, "alternative_evidence_unavailable"
    if not all(row[f"fixed_{j}_pass"] for j in KEYS):
        return "UNCERTAIN", mode, None, "alternative_verify_fail"
    field = {"R2a": "slack", "R2b": "delta", "R3": "slack"}.get(method)
    needs_guard = field is not None and (method != "R3" or mode == "CROSS_SELECTOR")
    if needs_guard and (threshold is None or row[field] is None or row[field] < threshold):
        return "UNCERTAIN", mode, None, "rescue_guard_failed_or_disabled"
    return "KNOWN", mode, row["fixed_candidate"], "alternative_pass"


def draft(bench, batch, cuts):
    bundle = bench.bundles["fixed_bme"]
    trial_ids = {t.id: i for i, t in enumerate(bench.inputs.trials)}
    trial_map = {t.id: t for t in bench.inputs.trials}
    rows = make_rows(batch, cuts, bundle)
    for record, (_, (row, _, _)) in zip(rows, batch, strict=True):
        p, a, f0 = (record[k] for k in ("v4_candidate", "fixed_candidate", "fixed_before_bme"))
        primary = {j: score_vector(row, RULES[j], p) if p else None for j in KEYS}
        before = {j: score_vector(row, RULES[j], f0) if f0 else None for j in KEYS}
        capped, check = primary["capped"], cuts["capped"]
        if not valid_vector(capped) or check is None:
            reason = "unavailable"
        else:
            ap, mp = capped[0] >= check[0], capped[1] >= check[1]
            reason = {(True, True): "pass", (False, True): "absolute_fail", (True, False): "margin_fail",
                      (False, False): "absolute_and_margin_fail"}[ap, mp]
        preset = bundle["preset"]
        pair = normalize(row.raw, preset["normalization"], bundle["fixed"]) @ preset["weights"]
        winner = unique_best(pair)
        before_ref = row.references[winner] if winner is not None else None
        backup = row.promotions["fixed_bme"]
        after_ref = backup if row.boosted["fixed_bme"] else before_ref
        q_ix = trial_ids[record["uuid"]]
        refs = [{"uuid": uid, "session": trial_map[uid].session, "identity": trial_map[uid].label,
                 "raw_hash": trial_map[uid].raw_hash} for uid in row.references]
        delta = lambda other: {j: record["fixed_evidence"][j][0] - other[j][0]
                               for j in KEYS if valid_vector(record["fixed_evidence"][j]) and valid_vector(other[j])}
        _, oracle = decide_row(row, "v4", RULES["capped"], cuts["capped"], oracle=True) if row.enrolled else (None, None)
        yield {**record, "identities": row.people, "gallery_candidate": next(iter(row.candidates["gallery_bme"]), None),
               "primary_evidence": primary, "fixed_before_evidence": before, "primary_reject": reason, "primary_oracle": oracle,
               "qc": "accepted_by_loader", "bme_reference_before": before_ref, "bme_reference_after": after_ref,
               "bme_reference_changed": before_ref != after_ref, "bme_reference": backup,
               "bme_reason": "near_cnn_and_f36_agree_only_with_bme" if backup is not None else None,
               "near_cnn_backup": float(bench.matrix[3][q_ix, trial_ids[backup]]) if backup is not None else None,
               "bme_f36_backup": float(row.raw[row.references.index(backup), 2]) if backup is not None else None,
               "bme_pre_promotion_fixed_score": float(pair[row.references.index(backup)]) if backup is not None else None,
               "references": refs, "gallery_hash": sha256(json.dumps(refs, sort_keys=True).encode()).hexdigest(),
               "delta_primary": delta(primary), "delta_fixed": delta(before),
               "alternative_sessions": len({r["session"] for r in refs if r["identity"] == a})}


def calibrate_base(batch, target):
    native = [row for _, (row, _, _) in batch]
    return {j: legacy_cutoffs(native, "v4" if j == "capped" else "fixed_bme", j, target) for j in KEYS}


def archive_scales(rows):
    result = {}
    for key in KEYS:
        values = [r["fixed_evidence"][key] for r in rows if valid_vector(r["fixed_evidence"][key])]
        deltas = [r["delta_primary"][key] for r in rows if key in r["delta_primary"] and r["v4_candidate"] != r["fixed_candidate"]]
        if not values or not deltas:
            return None
        v25, v75 = np.quantile(values, [.25, .75], axis=0)
        d25, d75 = np.quantile(deltas, [.25, .75])
        result[key] = [*np.maximum(v75 - v25, 1e-6).tolist(), max(float(d75 - d25), 1e-6)]
    return result


def evidence_strength(row, cuts, scales):
    if scales is None or any(cuts[j] is None or not valid_vector(row["fixed_evidence"][j]) for j in KEYS):
        return {**row, "slack": None, "delta": None}
    slack = {j: min((row["fixed_evidence"][j][i] - cuts[j][i]) / scales[j][i] for i in (0, 1)) for j in KEYS}
    deltas = [row["delta_primary"][j] / scales[j][2] for j in KEYS if j in row["delta_primary"]]
    return {**row, "slack": min(slack.values()), "delta": float(np.median(deltas)) if len(deltas) == len(KEYS) else None,
            "slack_by_verifier": slack}


def apply_policy(rows, method, threshold=None):
    out = []
    for r in rows:
        state, route, name, reason = rescue(r, method, threshold)
        out.append({**r, "status": state, "route": route, "name": name, "reason": reason,
                    "candidate": r["fixed_candidate"] if route in ("BME", "CROSS_SELECTOR") else r["v4_candidate"]})
    return out


def stats(rows):
    counts = measure(rows)
    counts.update(dict.fromkeys(("primary_reject", "primary_correct", "primary_oracle_correct", "bme_identity_change",
                                 "bme_reference_change", "bme_eligible", "cross_eligible", "alternative_correct",
                                 "rescue_attempted", "rescue_capped_pass", "rescue_radius_pass", "rescue_no_a1_pass",
                                 "rescue_pass", "rescue_gain", "rescue_false", "rescue_wrong", "baseline_correct_lost",
                                 "low_known"), 0))
    for r in rows:
        known, name = r["enrolled"], r["name"]
        corrected = known and name == r["true"]
        base_correct = known and r["v4_verified"] == r["true"]
        attempt = r["route"] in ("BME", "CROSS_SELECTOR") or (r["route"] == "MIDDLE" and r["reason"].startswith("fixed_confirmed"))
        counts["primary_reject"] += r["v4_verified"] is None
        counts["primary_correct"] += base_correct
        counts["primary_oracle_correct"] += known and r["primary_oracle"] == r["true"]
        counts["bme_identity_change"] += r["bme_changed_identity"]
        counts["bme_reference_change"] += r["bme_reference_changed"]
        mode = alternative(r, cross_selector=True) if r["v4_verified"] is None else None
        counts["bme_eligible"] += mode == "BME"
        counts["cross_eligible"] += mode == "CROSS_SELECTOR"
        counts["alternative_correct"] += mode is not None and known and r["fixed_candidate"] == r["true"]
        counts["rescue_attempted"] += attempt
        for j in KEYS:
            counts[f"rescue_{j}_pass"] += attempt and r[f"fixed_{j}_pass"]
        counts["rescue_pass"] += attempt and name is not None
        counts["rescue_gain"] += corrected and not base_correct
        counts["rescue_false"] += not known and r["v4_verified"] is None and name is not None
        counts["rescue_wrong"] += known and r["v4_verified"] is None and name is not None and not corrected
        counts["baseline_correct_lost"] += base_correct and not corrected
        counts["low_known"] += r["route"] == "LOW" and known
    return counts


def cohort(rows, *, cross):
    mode = "CROSS_SELECTOR" if cross else "BME"
    eligible = [r for r in rows if r["v4_verified"] is None and valid_vector(r["primary_evidence"]["capped"])
                and alternative(r, cross_selector=cross) == mode]
    good = lambda r: r["enrolled"] and r["fixed_candidate"] == r["true"]
    triple = [r for r in eligible if all(r[f"fixed_{j}_pass"] for j in KEYS)]
    return {"eligible": len(eligible), "eligible_correct": sum(map(good, eligible)), "triple_pass": len(triple),
            "triple_correct": sum(map(good, triple)), "triple_unknown": sum(not r["enrolled"] for r in triple),
            "triple_wrong_known": sum(r["enrolled"] and not good(r) for r in triple),
            "positive_identity_sessions": len({(r["true"], r["session"]) for r in eligible if good(r)}),
            "negative_identity_sessions": len({(r["true"], r["session"]) for r in eligible if not good(r)})}, triple


def fit_guard(rows, method, target):
    summary, candidates = cohort(rows, cross=method == "R3")
    field = "delta" if method == "R2b" else "slack"
    unknown = sum(not r["enrolled"] for r in rows)
    if not unknown or summary["triple_correct"] == 0 or summary["triple_correct"] == summary["triple_pass"]:
        return None, {**summary, "status": "insufficient_positive_and_negative_triple_pass"}
    baseline = stats(apply_policy(rows, "R1" if method == "R3" else "B0"))
    best = None
    for threshold in grid(r[field] for r in candidates):
        counts = stats(apply_policy(rows, method, threshold))
        if (counts["known_wrong_accept"] or counts["unknown_false_accept"] / unknown > target
                or counts["known_correct"] <= baseline["known_correct"]):
            continue
        key = (counts["known_correct"], -counts["unknown_false_accept"], threshold)
        if best is None or key > best[0]:
            best = key, threshold
    return (best[1], {**summary, "status": "fitted"}) if best else (None, {**summary, "status": "no_useful_operating_point"})


def seeded_gallery(inputs, case, enrolled, people, refs, seed):
    if seed is None:
        return restrict_gallery(inputs, case, enrolled, people_limit=people, references_per_person=refs)
    groups = defaultdict(list)
    for j in case.gallery:
        groups[inputs.trials[j].label].append(j)

    def key(value):
        return sha256(f"{seed}/{value}".encode()).hexdigest()

    names = sorted(groups, key=key)
    target = inputs.trials[case.query].label
    if people is not None and len(names) > people:
        names = [target, *[p for p in names if p != target]] if enrolled else names
        names = names[:people]
    eligible = set()
    for name in names:
        ordered = sorted(groups[name], key=lambda j: key(inputs.trials[j].id))
        first, repeated, seen = [], [], set()
        for j in ordered:
            session = inputs.trials[j].session
            (repeated if session in seen else first).append(j)
            seen.add(session)
        eligible.update((first + repeated)[:refs])
    return Case(case.query, tuple(j for j in case.gallery if j in eligible), case.protocol)


def check_replay(rows, expected, *, b0):
    assert len(rows) == len(expected)
    fields = ("uuid", "enrolled", "name") if b0 else ("uuid", "enrolled", "name", "route", "reason")
    for row, old in zip(rows, expected, strict=True):
        observed = tuple(row[k] for k in fields)
        if b0:
            true_name = old["candidate"] if old["state"] == "KNOWN" else None
            assert observed == (old["uuid"], old["enrolled"], true_name)
            assert row["v4_candidate"] == old["candidate"]
            assert list(row["primary_evidence"]["capped"] or ()) == (old["verifier_score_margin"] or [])
        else:
            assert observed == tuple(old[k] for k in fields)
            assert row["v4_candidate"] == old["v4_candidate"] and row["fixed_candidate"] == old["fixed_candidate"]
    return len(rows)


def archive_diagnostics(bench, ev, source, days, *, people=None, refs=None, seed=None):
    out, summaries = [], []
    inputs = bench.inputs

    def prepare(pairs):
        return score_batch(bench, ev, [(seeded_gallery(inputs, c, k, people, refs, seed), k) for c, k in pairs])

    for day in sorted(days):
        held = {t.session for t in inputs.trials if t.day == day}
        others = days - {day}
        fit_rows, _ = gallery_scenarios(inputs, [c for c in source if inputs.trials[c.query].day in others
                                                and inputs.trials[c.query].session not in held], others, held)
        test, _ = gallery_scenarios(inputs, [c for c in source if inputs.trials[c.query].day == day], others, held)
        if not fit_rows:
            continue
        cut = calibrate_base(prepare(fit_rows), .25)
        rows = list(draft(bench, prepare(test), cut))
        out.extend(rows)
        summaries.append({"day": day, "training_query_scenarios": len(fit_rows), "query_scenarios": len(rows),
                          "bme": cohort(rows, cross=False)[0], "cross": cohort(rows, cross=True)[0]})
    eligible = [r for r in out if r["v4_verified"] is None and valid_vector(r["primary_evidence"]["capped"])
                and alternative(r, cross_selector=True)]
    positive = [r for r in eligible if r["enrolled"] and r["fixed_candidate"] == r["true"]]
    negative = [r for r in eligible if not r["enrolled"] or r["fixed_candidate"] != r["true"]]
    counts = {"positive_queries": len(positive), "negative_queries": len(negative),
              "positive_identities": len({r["true"] for r in positive}),
              "negative_identities": len({r["true"] for r in negative}),
              "positive_sessions": len({r["session"] for r in positive}),
              "negative_sessions": len({r["session"] for r in negative}),
              "positive_triple_pass": sum(all(r[f"fixed_{j}_pass"] for j in KEYS) for r in positive),
              "negative_triple_pass": sum(all(r[f"fixed_{j}_pass"] for j in KEYS) for r in negative)}
    return summaries, out, counts


def run(bench):
    inputs = bench.inputs
    ev = SoftminEvidence(bench)
    source = native_cases(bench)
    archive_days = {inputs.trials[i].day for i in inputs.train}
    protocol = list(folds(bench))
    session_holdout = {t.session for t in inputs.trials if t.day in {d for d, *_ in protocol}}
    if any(inputs.trials[i].session in session_holdout for i in inputs.train):
        raise ValueError("Archive overlaps December held sessions.")
    oof, oof_rows, learned_counts = archive_diagnostics(bench, ev, source, archive_days)
    history = json.loads((CROSS_SESSION / "two_threshold_results.json").read_text(encoding="utf8"))
    old_b1 = {(r["scenario"], r["day"], r["cohort"], r["target"]): r for r in history["folds"]
              if r["method"] == "guarded_bme_rescue"}
    old_b0 = {(r["scenario"], r["day"], r["cohort"], r["target"]): r for r in load("softmin_results")["folds"]
              if r["method"] == "v4_capped"}
    pooled, results, traces, calibration_trace = defaultdict(Counter), [], [], []
    cohort_trace, scales_used = [], {}
    replayed = Counter()
    for scenario, people, refs, seed, targets in SCENARIOS:
        def prepare(pairs):
            return score_batch(bench, ev, [(seeded_gallery(inputs, c, k, people, refs, seed), k) for c, k in pairs])

        if scenario == "original":
            sc = archive_scales(oof_rows)
        else:
            _, stress_oof, _ = archive_diagnostics(bench, ev, source, archive_days, people=people, refs=refs, seed=seed)
            sc = archive_scales(stress_oof)
        scales_used[scenario] = sc
        for day, calibration, cohorts, _ in protocol:
            train = prepare(calibration)
            test = {name: prepare(pairs) for name, pairs in cohorts.items()}
            for target in targets:
                cuts = calibrate_base(train, target)
                cal = [evidence_strength(r, cuts, sc) for r in draft(bench, train, cuts)]
                batches = {c: [evidence_strength(r, cuts, sc) for r in draft(bench, batch, cuts)] for c, batch in test.items()}
                fitted = {m: fit_guard(cal, m, target) for m in ("R2a", "R2b", "R3")}
                fitted_b1 = fit_policy(cal, target, guard=True, middle="bme_rescue")
                b1_bounds = {"low": fitted_b1[0], "high": fitted_b1[1]} if fitted_b1 else None
                calibration_trace.append({"scenario": scenario, "day": day, "target": target, "verifier_thresholds": cuts,
                                          "b1_thresholds": b1_bounds, "r1_eligible": cohort(cal, cross=False)[0],
                                          "guards": {m: {"threshold": v, **summary} for m, (v, summary) in fitted.items()}})
                for phase, group in (("calibration", cal), *((c, rs) for c, rs in batches.items())):
                    for r in group:
                        if r["v4_verified"] is None:
                            mode = alternative(r, cross_selector=True)
                            if mode:
                                cohort_trace.append({"scenario": scenario, "day": day, "target": target,
                                                     "cohort": phase, "uuid": r["uuid"], "session": r["session"],
                                                     "enrolled": r["enrolled"], "mode": mode, "true": r["true"],
                                                     "primary": r["v4_candidate"], "alternative": r["fixed_candidate"],
                                                     "triple_pass": all(r[f"fixed_{j}_pass"] for j in KEYS),
                                                     "slack": r["slack"], "delta": r["delta"]})
                for method in ("B0", "B1", "R1", "R2a", "R2b", "R3"):
                    threshold, support = fitted.get(method, (None, None))
                    if method == "B1":
                        def evaluate(rows):
                            if fitted_b1 is None:
                                return baseline(rows)
                            return routed(rows, *fitted_b1, guard=True, middle="bme_rescue")
                    else:
                        def evaluate(rows):
                            return apply_policy(rows, method, threshold)

                    cal_stats = add_rates(dict(stats(evaluate(cal))))
                    for cohort_name, test_rows in batches.items():
                        rows = evaluate(test_rows)
                        key = scenario, day, cohort_name, target
                        if seed is None and method in ("B0", "B1"):
                            old = (old_b0 if method == "B0" else old_b1)[key]
                            if method == "B0":
                                assert list(cuts["capped"]) == old["verifier_thresholds"]
                            else:
                                assert b1_bounds == old["thresholds"]
                            replayed[method] += check_replay(rows, old["queries"], b0=method == "B0")
                        counts = stats(rows)
                        pooled[scenario, target, cohort_name, method].update(counts)
                        label = {"scenario": scenario, "seed": seed, "day": day, "target": target, "cohort": cohort_name,
                                 "method": method}
                        results.append({**label, "calibration": cal_stats, "metrics": add_rates(dict(counts)),
                                        "b1_thresholds": b1_bounds if method == "B1" else None,
                                        "b1_fallback": method == "B1" and fitted_b1 is None,
                                        "threshold": threshold, "guard_availability": support})
                        traces.append({**label, "queries": [{k: v for k, v in q.items() if k != "references"} for q in rows]})
                # Share each gallery manifest across all policies/targets.
                if target == targets[0]:
                    traces.append({"scenario": scenario, "day": day, "gallery_manifest": {
                        c: [{k: r[k] for k in ("uuid", "enrolled", "session", "gallery_hash", "references")} for r in rows]
                        for c, rows in {"calibration": cal, **batches}.items()}})
        print(f"Completed {scenario}", flush=True)
    summary = [{"scenario": s, "target": t, "cohort": c, "method": m, **add_rates(dict(counts))}
               for (s, t, c, m), counts in pooled.items()]
    return {"baseline_replay": dict(replayed), "results": summary, "folds": results,
            "learned_status": "NOT_RUN_INSUFFICIENT_POST_VERIFIER_COHORT", "learned_archive_support": learned_counts}, \
        {"traces": traces, "archive_inner": oof, "archive_inner_queries": oof_rows}, \
        {"folds": calibration_trace, "archive_scales": scales_used}, cohort_trace


def main():
    torch.set_num_threads(1)
    torch.manual_seed(42)
    OUTPUT.mkdir(parents=True, exist_ok=True)
    bench = Benchmark(Path("data").resolve(strict=True))
    results, diagnostics, calibration, cohort_rows = run(bench)
    write_json(OUTPUT / "manifest.json", {"checkpoint_parameters": bench.parameters, "preprocessing": "C0", "policy_version": 1,
               "seed": 42, "gallery_scenarios": SCENARIOS, "excluded_qc": bench.inputs.excluded,
               "excluded_folds": [{"day": day, **excluded} for day, _, _, excluded in folds(bench)]})
    write_json(OUTPUT / "rescue_results.json", results)
    write_csv(OUTPUT / "rescue_results.csv", results["results"])
    write_json(OUTPUT / "rescue_diagnostics.json", diagnostics)
    write_json(OUTPUT / "calibration.json", calibration)
    write_csv(OUTPUT / "rescue_cohort.csv", cohort_rows)
    print(f"Replayed {results['baseline_replay']}; wrote {len(results['folds'])} folds.")


if __name__ == "__main__":
    main()
