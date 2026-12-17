"""Evaluate primary-only guards under reference-gallery changes, with R1 as control."""

from collections import Counter, defaultdict
import json
from pathlib import Path

import numpy as np
import torch

from robonose_s3.ensemble import tied
from scripts.benchmark_adaptive_candidate_rescue import OUTPUT, SCENARIOS, calibrate_base, draft, rescue, seeded_gallery, stats
from scripts.benchmark_cross_session_preprocessing import score_batch
from scripts.benchmark_open_set_next import Benchmark, add_rates, write_csv, write_json
from scripts.benchmark_unknown_softmin import SoftminEvidence, folds


TARGET = .25
FIELDS = ("v4_pair", "capped_absolute", "no_a1_absolute", "joint_pair", "second_reference", "leave_one_reference_out")


def archive_standardization(bench):
    archive = np.asarray(bench.inputs.train)
    trials = bench.inputs.trials
    different = np.array([[trials[i].label != trials[j].label and trials[i].day != trials[j].day
                           and trials[i].session != trials[j].session for j in archive] for i in archive])
    samples = bench.matrix[0][np.ix_(archive, archive, [1, 2])][different]
    q25, median, q75 = np.quantile(samples, [.25, .5, .75], axis=0)
    return median, np.maximum(q75 - q25, 1e-6)


def uniquely_top(values, selected):
    winner = values[selected]
    runner = np.max(np.delete(values, selected))
    return bool(winner > runner and not tied(winner, runner))


def leave_one_out(labels, candidate, v4, capped, cut):
    support = []
    for omitted in range(len(labels)):
        kept = np.arange(len(labels)) != omitted
        people = sorted(set(labels[kept]))
        if len(people) < 2 or candidate not in people:
            continue
        own = people.index(candidate)
        cosine = np.array([v4[kept & (labels == name)].max() for name in people])
        verification = np.array([capped[kept & (labels == name)].max() for name in people])
        margin = verification[own] - np.max(np.delete(verification, own))
        support.append(uniquely_top(cosine, own) and verification[own] >= cut[0] and margin >= cut[1])
    return float(np.mean(support)) if support else None


def evidence(row, capped, cut, candidate, standardization):
    if candidate is None or cut is None:
        return dict.fromkeys(FIELDS)
    labels = np.asarray(row.labels)
    own = labels == candidate
    pair_scores = row.raw[:, [1, 2]]
    center, scale = standardization
    joint = np.min((pair_scores[own] - center) / scale, axis=1)
    return {"v4_pair": float(pair_scores[own, 0].max()), "capped_absolute": float(capped[own].max()),
            "no_a1_absolute": row.scores["no_a1"][row.people.index(candidate)], "joint_pair": float(joint.max()),
            "second_reference": float(np.sort(joint)[-2]) if len(joint) >= 2 else None,
            "leave_one_reference_out": leave_one_out(labels, candidate, pair_scores[:, 0], capped, cut)}


def calibrate(groups, field, *, allow_stress_loss=False):
    """Fit one threshold across all galleries on the calibration days only."""
    candidates = [r for rows in groups.values() for r in rows if r["route"] == "PRIMARY" and r["name"] is not None]
    values = sorted({r["evidence"][field] for r in candidates if r["evidence"][field] is not None})
    if values:
        values.append(float(np.nextafter(values[-1], np.inf)))
    best = None
    for cutoff in values:
        correct_lost = Counter()
        removed_errors = set()
        for r in candidates:
            value = r["evidence"][field]
            if value is None or value >= cutoff:
                continue
            if r["enrolled"] and r["name"] == r["true"]:
                correct_lost[r["scenario"]] += 1
            else:
                removed_errors.add((r["uuid"], r["enrolled"], r["gallery_hash"]))
        if correct_lost["original"] or max(correct_lost.values(), default=0) > int(allow_stress_loss):
            continue
        if not removed_errors:
            continue
        key = (len(removed_errors), -sum(correct_lost.values()), -cutoff)
        if best is None or key > best[0]:
            best = key, cutoff, len(removed_errors), sum(correct_lost.values())
    if best is None:
        return {"threshold": None, "errors_removed": 0, "known_lost": 0}
    return dict(zip(("threshold", "errors_removed", "known_lost"), best[1:], strict=True))


def apply(rows, field, threshold):
    result = []
    for row in rows:
        value = row["evidence"].get(field)
        vetoed = (row["route"] == "PRIMARY" and row["name"] is not None and threshold is not None
                  and value is not None and value < threshold)
        if vetoed:
            result.append({**row, "name": None, "status": "UNCERTAIN", "reason": "gallery_stability_guard",
                           "vetoed": True})
        else:
            result.append({**row, "vetoed": False})
    return result


def measure_guard(rows):
    counts = stats(rows)
    counts["known_lost_by_guard"] = sum(r["vetoed"] and r["enrolled"] and r["v4_verified"] == r["true"] for r in rows)
    counts["unknown_blocked_by_guard"] = sum(r["vetoed"] and not r["enrolled"] for r in rows)
    return counts


def run(bench):
    scales = archive_standardization(bench)
    ev = SoftminEvidence(bench)
    prior = json.loads((OUTPUT / "conditional_radius_results.json").read_text(encoding="utf8"))
    previous = {(f["day"], f["scenario"], f["cohort"]): f["queries"] for f in prior["folds"]
                if f["target"] == TARGET and f["method"] == "R1"}
    pooled, folds_out, errors = defaultdict(Counter), [], []
    replayed = 0

    def prepare(cases, people, refs, seed):
        pairs = [(seeded_gallery(bench.inputs, c, known, people, refs, seed), known) for c, known in cases]
        return pairs, score_batch(bench, ev, pairs)

    def items(pairs, batch, cuts, scenario):
        for ((case, _), (_, (row, _, _)), record) in zip(pairs, batch, draft(bench, batch, cuts), strict=True):
            state, branch, name, reason = rescue(record, "R1")
            capped = bench.legacy.static["capped"][case.query, list(case.gallery)]
            features = evidence(row, capped, cuts["capped"], record["v4_candidate"], scales)
            yield {**{k: v for k, v in record.items() if k != "references"}, "candidate": name or record["v4_candidate"],
                   "status": state, "route": branch, "name": name, "reason": reason, "evidence": features,
                   "scenario": scenario, "v4_reference_count": row.labels.count(record["v4_candidate"])}

    for day, calibration, cohorts, _ in folds(bench):
        training, testing = {}, {}
        for scenario, people, refs, seed, _ in SCENARIOS:
            pairs, rows = prepare(calibration, people, refs, seed)
            cuts = calibrate_base(rows, TARGET)
            training[scenario] = list(items(pairs, rows, cuts, scenario))
            for cohort, cases in cohorts.items():
                pairs, rows = prepare(cases, people, refs, seed)
                trial_rows = list(items(pairs, rows, cuts, scenario))
                for current, old in zip(trial_rows, previous[day, scenario, cohort], strict=True):
                    keys = ("uuid", "enrolled", "gallery_hash", "route", "name", "reason")
                    assert tuple(current[k] for k in keys) == tuple(old[k] for k in keys)
                    replayed += 1
                testing[scenario, cohort] = trial_rows
        configs = {"R1": (None, {"threshold": None})}
        for field in FIELDS:
            configs[field] = field, calibrate(training, field)
            configs[field + "_tradeoff"] = field, calibrate(training, field, allow_stress_loss=True)
        for (scenario, cohort), rows in testing.items():
            for method, (field, fitted) in configs.items():
                decisions = apply(rows, field, fitted["threshold"])
                counts = measure_guard(decisions)
                pooled[scenario, cohort, method].update(counts)
                folds_out.append({"day": day, "scenario": scenario, "cohort": cohort, "method": method,
                                  "calibration": fitted, "metrics": add_rates(dict(counts)),
                                  "queries": [{k: q[k] for k in ("uuid", "enrolled", "true", "candidate", "v4_verified", "name", "route", "reason", "gallery_hash", "evidence", "vetoed")}
                                              for q in decisions]})
                if method == "R1":
                    errors.extend({"day": day, "scenario": scenario, "cohort": cohort, **r} for r in rows
                                  if r["name"] is not None and (not r["enrolled"] or r["name"] != r["true"]))
        print(f"Completed {day}", flush=True)
    summary = [{"scenario": s, "cohort": c, "method": m, **add_rates(dict(r))} for (s, c, m), r in pooled.items()]
    return {"target": TARGET, "replayed_r1": replayed, "archive_center_and_scale": [v.tolist() for v in scales],
            "results": summary, "folds": folds_out, "baseline_errors": errors}


def main():
    torch.set_num_threads(1)
    torch.manual_seed(42)
    result = run(Benchmark(Path("data").resolve(strict=True)))
    write_json(OUTPUT / "primary_gallery_stability.json", result)
    write_csv(OUTPUT / "primary_gallery_stability.csv", result["results"])
    print(f"Replayed {result['replayed_r1']} R1 decisions, evaluated {len(result['folds'])} fold results.")


if __name__ == "__main__":
    main()
