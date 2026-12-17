"""Learn one candidate verifier per selector and test two thresholds with optional PCA."""

from collections import Counter, defaultdict
from itertools import combinations, product
from pathlib import Path

import numpy as np
import torch
from sklearn.linear_model import LogisticRegression
from sklearn.preprocessing import StandardScaler

from scripts.audit_cross_session_signal import OUTPUT
from scripts.benchmark_cross_session_two_thresholds import SCENARIOS
from scripts.benchmark_open_set_metric import base_record, distance_matrix, measure, proposal
from scripts.benchmark_open_set_next import (
    Benchmark, RULES, SELECTORS, add_rates, decide_row, gallery_scenarios, legacy_cutoffs, score_vector, write_csv, write_json,
)
from scripts.benchmark_unknown_membership import grid, native_cases
from scripts.benchmark_unknown_membership_multirep import restrict_gallery
from scripts.benchmark_unknown_softmin import folds


VERIFIERS = {"gallery_bme": "radius", "fixed_bme": "radius", "v3": "capped", "v4": "capped", "features36": "no_a1"}
EVIDENCE = ("capped", "radius", "no_a1", "v3", "v4", "f36")
FEATURES = [name + suffix for name in EVIDENCE for suffix in ("_absolute", "_margin")] + ["gallery_capped", "bme_changed_reference"]


def fit_pca(features, trials, archive):
    """Learn nuisance axes on within-person centroid differences across archive days."""
    grouped = defaultdict(list)
    for j in archive:
        t = trials[j]
        grouped[t.label, t.day, t.session].append(features[j])
    by_person = defaultdict(list)
    for (person, day, _), rows in grouped.items():
        by_person[person].append((day, np.mean(rows, axis=0)))
    blocks, used = [], 0
    for group in by_person.values():
        diff = [v - w for (day, v), (other, w) in combinations(group, 2) if day != other]
        if diff:
            blocks.extend(np.asarray(diff) / np.sqrt(len(diff)))
            used += 1
    if not blocks:
        raise ValueError("No cross-day within-person residuals in archive.")
    _, singular, axes = np.linalg.svd(blocks, full_matrices=False)
    k = min(3, int(np.sum(singular > singular[0] * 1e-8)))
    if not k:
        raise ValueError("No nonzero within-person components.")
    return axes[:k], {"archive_session_pairs": len(blocks), "archive_identities": used,
                      "variance_share": (singular[:k] ** 2 / np.sum(singular ** 2)).tolist(), "retained_axis_factor": .5}


def shrink_axes(features, axes):
    return features - .5 * ((features @ axes.T) @ axes)


def identity_scores(labels, people, pair):
    return [float(max(pair[i] for i, label in enumerate(labels) if label == p)) for p in people]


def signed(scores, idx):
    return [scores[idx], scores[idx] - max(s for i, s in enumerate(scores) if i != idx)]


def build_batch(bench, pca, pairs, limits):
    people, refs = limits
    result = []
    for case, enrolled in pairs:
        case = restrict_gallery(bench.inputs, case, enrolled, people_limit=people, references_per_person=refs)
        row = bench.build(case, enrolled)
        scores = {k: row.scores[k] for k in EVIDENCE[:3]}
        scores.update({name: identity_scores(row.labels, row.people, row.raw[:, i])
                       for i, name in enumerate(EVIDENCE[3:])})
        pca_dist = pca[case.query, list(case.gallery)]
        pca_scores = identity_scores(row.labels, row.people, -pca_dist)
        pca_rank = proposal(pca_dist, row.labels)[0]
        evidence = {}
        for selector in SELECTORS:
            p = next(iter(row.candidates[selector]), None)
            if p is None:
                evidence[selector] = None
                continue
            idx = row.people.index(p)
            vector = [v for k in EVIDENCE for v in signed(scores[k], idx)] + [max(scores["capped"]), float(row.boosted.get(selector, False))]
            evidence[selector] = vector, [*vector, *signed(pca_scores, idx)]
        result.append((base_record(bench.inputs, case, enrolled), row, evidence, pca_rank))
    return result


def fit_verifier(batch, selector, variant):
    entries = [(meta, row.candidates[selector][0], feats[selector][variant]) for meta, row, feats, _ in batch
               if feats[selector] is not None]
    y = [int(meta["enrolled"] and name == meta["true"]) for meta, name, _ in entries]
    if len(set(y)) != 2:
        return None
    groups = Counter((meta["true"], meta["session"], meta["enrolled"]) for meta, _, _ in entries)
    w = np.array([1 / groups[meta["true"], meta["session"], meta["enrolled"]] for meta, _, _ in entries])
    w /= w.mean()
    matrix = np.asarray([x for _, _, x in entries])
    scaler = StandardScaler().fit(matrix, sample_weight=w)
    lr = LogisticRegression(C=.3, class_weight="balanced", max_iter=1000, random_state=42)
    lr.fit(scaler.transform(matrix), y, sample_weight=w)
    artifact = {"feature_names": FEATURES + (["pca_absolute", "pca_margin"] if variant else []), "classes": lr.classes_.tolist(),
                "center": scaler.mean_.tolist(), "scale": scaler.scale_.tolist(), "coef": lr.coef_[0].tolist(),
                "intercept": float(lr.intercept_[0]), "fit_queries": len(entries), "fit_correct_proposals": sum(y)}
    return scaler, lr, artifact


def score_rows(batch, selector, cutoff, cap_cutoff, models):
    all_scores = np.full((len(batch), 2), np.nan)
    indices = [j for j, (_, _, feats, _) in enumerate(batch) if feats[selector] is not None]
    for v, model in enumerate(models):
        if model is not None and indices:
            scaler, lr, _ = model
            x = [batch[j][2][selector][v] for j in indices]
            all_scores[indices, v] = lr.predict_proba(scaler.transform(x))[:, 1]
    for (meta, row, vector, pca_rank), scores in zip(batch, all_scores, strict=True):
        candidate = next(iter(row.candidates[selector]), None)
        state, name = decide_row(row, selector, RULES[VERIFIERS[selector]], cutoff)
        cap = score_vector(row, RULES["capped"], candidate) if candidate else None
        best_cap = max(row.scores["capped"], default=None)
        yield {**meta, "candidate": candidate, "pca_rank": pca_rank, "baseline_name": name, "baseline_state": state,
               "scores": [float(s) if np.isfinite(s) else None for s in scores],
               "low_guard": bool(cap_cutoff and best_cap is not None and best_cap < cap_cutoff[0]),
               "high_guard": bool(cap_cutoff and cap and cap[0] >= cap_cutoff[0]),
               "features": vector[selector][1] if vector[selector] is not None else None}


def route(row, variant, thresholds, *, middle_veto=False):
    """The second stage accepts or rejects the selected name without changing it."""
    if thresholds is None:
        return "CONTROL", row["baseline_state"], row["baseline_name"]
    lower, upper = thresholds
    score = row["scores"][variant]
    if score is not None:
        if lower is not None and score < lower and row["low_guard"]:
            return "LOW", "PREDICTED_UNKNOWN", None
        if upper is not None and score >= upper and row["high_guard"]:
            return "HIGH", "KNOWN", row["candidate"]
    if middle_veto and lower is not None and (score is None or score < lower):
        return "MIDDLE", "UNCERTAIN", None
    return "MIDDLE", "KNOWN" if row["baseline_name"] else "UNCERTAIN", row["baseline_name"]


def evaluate(rows, variant, thresholds, *, trace=False, middle_veto=False):
    decisions = []
    stats = Counter(dict.fromkeys(("known_low", "unknown_low", "high_calls", "high_correct", "high_false_accept",
                                 "middle_calls", "middle_vetoes", "pca_top1_correct", "rescued", "lost", "control_calls"), 0))
    for row in rows:
        branch, status, name = route(row, variant, thresholds, middle_veto=middle_veto)
        decisions.append({**row, "route": branch, "status": status, "name": name})
        known = row["enrolled"]
        correct = known and name == row["true"]
        base_correct = known and row["baseline_name"] == row["true"]
        stats["known_low"] += branch == "LOW" and known
        stats["unknown_low"] += branch == "LOW" and not known
        stats["high_calls"] += branch == "HIGH"
        stats["high_correct"] += branch == "HIGH" and correct
        stats["high_false_accept"] += branch == "HIGH" and not known and name is not None
        stats["middle_calls"] += branch == "MIDDLE"
        stats["middle_vetoes"] += branch == "MIDDLE" and name is None and row["baseline_name"] is not None
        stats["control_calls"] += branch == "CONTROL"
        stats["pca_top1_correct"] += known and row["pca_rank"] == row["true"]
        stats["rescued"] += correct and not base_correct
        stats["lost"] += base_correct and not correct
    stats.update(measure(decisions))
    return stats, decisions if trace else None


def calibrate(rows, variant, target, *, middle_veto=False):
    unknown = sum(not row["enrolled"] for row in rows)
    if not unknown or unknown == len(rows):
        return None
    edges = grid(row["scores"][variant] for row in rows)
    best = None
    for low, high in product([None, *edges], repeat=2):
        if low is not None and high is not None and low >= high:
            continue
        c, _ = evaluate(rows, variant, (low, high), middle_veto=middle_veto)
        if (not c["known_correct"] or c["unknown_false_accept"] / unknown > target or c["known_wrong_accept"]
                or c["known_low"] or c["high_false_accept"]):
            continue
        low_support = c["unknown_low"] or (middle_veto and c["middle_vetoes"])
        if (low is not None and not low_support) or (high is not None and not c["high_correct"]):
            continue
        key = (c["known_correct"], -c["unknown_false_accept"], c["unknown_low"], -c["high_calls"],
               high if high is not None else float("inf"))
        if best is None or key > best[0]:
            best = key, (low, high)
    return best[1] if best else None


def run(bench):
    inputs = bench.inputs
    f36 = bench.matrix[4]
    axes, pca_metadata = fit_pca(f36, inputs.trials, inputs.train)
    pca_dist = distance_matrix(shrink_axes(f36, axes), np.ones(f36.shape[1]))
    archive_days = {inputs.trials[i].day for i in inputs.train}
    protocol = list(folds(bench))
    held = {t.session for t in inputs.trials if t.day in {day for day, *_ in protocol}}
    assert all(inputs.trials[i].session not in held for i in inputs.train)
    source = native_cases(bench)
    archive, _ = gallery_scenarios(inputs, source, archive_days, held)
    pooled, all_rows, artifacts = defaultdict(Counter), [], {}
    for scenario, (people, refs, targets) in SCENARIOS.items():
        limits = people, refs
        train_archive = build_batch(bench, pca_dist, archive, limits)
        models = {sel: tuple(fit_verifier(train_archive, sel, v) for v in (0, 1)) for sel in SELECTORS}
        artifacts[scenario] = {sel: [model[2] if model else None for model in fitted] for sel, fitted in models.items()}
        for day, calibration, cohorts, _ in protocol:
            cal = build_batch(bench, pca_dist, calibration, limits)
            test = {cohort: build_batch(bench, pca_dist, pairs, limits) for cohort, pairs in cohorts.items()}
            native = [row for _, row, _, _ in cal]
            for selector in SELECTORS:
                method = VERIFIERS[selector]
                for target in targets:
                    cut = legacy_cutoffs(native, selector, method, target)
                    cap = cut if method == "capped" else legacy_cutoffs(native, selector, "capped", target)
                    training = list(score_rows(cal, selector, cut, cap, models[selector]))
                    scored = {c: list(score_rows(r, selector, cut, cap, models[selector])) for c, r in test.items()}
                    variants = ((-1, "baseline", False), (0, "learned", False), (1, "learned_pca", False),
                                (0, "learned_middle_veto", True), (1, "learned_pca_middle_veto", True))
                    for v, name, middle_veto in variants:
                        threshold = calibrate(training, v, target, middle_veto=middle_veto) if v >= 0 else None
                        cal_counts, _ = evaluate(training, v, threshold, middle_veto=middle_veto)
                        for cohort, rows in scored.items():
                            c, trace = evaluate(rows, v, threshold, trace=True, middle_veto=middle_veto)
                            pooled[scenario, cohort, selector, target, name].update(c)
                            all_rows.append({"scenario": scenario, "day": day, "cohort": cohort, "selector": selector,
                                             "target": target, "method": name, "primary_verifier": method,
                                             "cutoffs": cut, "cap_cutoffs": cap, "thresholds": threshold,
                                             "fallback": v >= 0 and threshold is None,
                                             "calibration": add_rates(dict(cal_counts)), "metrics": add_rates(dict(c)), "queries": trace})
        print(f"Evaluated all five selectors in {scenario}", flush=True)
    return {"provenance": bench.parameters, "fit_days": sorted(archive_days), "pca": {**pca_metadata, "axes": axes.tolist()},
            "models": artifacts, "folds": all_rows,
            "results": [{"scenario": s, "cohort": c, "selector": sel, "target": t, "method": m, **add_rates(dict(counts))}
                        for (s,c,sel,t,m), counts in pooled.items()]}


def main():
    torch.set_num_threads(1)
    torch.manual_seed(42)
    OUTPUT.mkdir(parents=True, exist_ok=True)
    results = run(Benchmark(Path("data").resolve(strict=True)))
    write_json(OUTPUT / "learned_verifier_results.json", results)
    write_csv(OUTPUT / "learned_verifier_results.csv", results["results"])
    print(f"Wrote {len(results['folds'])} fold outputs.")


if __name__ == "__main__":
    main()
