"""Compare a November-fit diagonal Triplet metric with Euclid and V4 on December."""

from collections import Counter, defaultdict
import json

import numpy as np
import torch

from models_v5.december import TEST_DAYS
from robonose_s3.ensemble import tied
from scripts.benchmark_open_set_next import OUTPUT, RULES, add_rates, decide_row, legacy_cutoffs, setup, write_json
from scripts.benchmark_selective_verification import SCENARIOS
from scripts.benchmark_siamese_triplet import EPOCHS, PENALTY, TRIPLET_MARGIN, fit
from scripts.benchmark_unknown_membership import grid, native_cases
from scripts.benchmark_unknown_membership_multirep import restrict_gallery
from scripts.benchmark_unknown_softmin import TARGETS, folds


def distance_matrix(features, weights):
    features, weights = np.asarray(features, dtype=float), np.asarray(weights, dtype=float)
    if features.ndim != 2 or weights.shape != (features.shape[1],):
        raise ValueError("Need one metric weight per feature.")
    if not np.isfinite(features).all() or not np.isfinite(weights).all() or np.any(weights <= 0):
        raise ValueError("Features must be finite and weights finite and positive.")
    weighted = features * np.sqrt(weights)
    return np.linalg.norm(weighted[:, None] - weighted[None, :], axis=-1)


def proposal(distances, labels):
    best = {}
    for name, distance in zip(labels, distances, strict=True):
        best[name] = min(best.get(name, float("inf")), float(distance))
    ordered = sorted(best, key=best.get)
    if len(ordered) < 2 or tied(best[ordered[0]], best[ordered[1]]):
        return None, None, None, best
    winner, second = ordered[:2]
    return winner, best[winner], best[second] - best[winner], best


def thresholds(rows, target):
    """Select a global radius and a different-identity margin on calibration queries."""
    if {r["enrolled"] for r in rows} != {True, False}:
        return None
    eligible = [r for r in rows if r["candidate"] is not None]
    if not eligible:
        return None
    radii = sorted({r["distance"] for r in eligible})
    margins = [0., *grid(r["margin"] for r in eligible)]
    unknown_count = sum(not r["enrolled"] for r in rows)
    best = None
    for radius in radii:
        for margin in margins:
            accepted = [r for r in eligible if r["distance"] <= radius and r["margin"] >= margin]
            false = sum(not r["enrolled"] for r in accepted)
            if false / unknown_count > target or any(r["enrolled"] and r["candidate"] != r["true"] for r in accepted):
                continue
            correct = len(accepted) - false
            key = (correct, -false, -radius, margin)
            if correct and (best is None or key > best[0]):
                best = key, {"radius": radius, "margin": margin}
    return best[1] if best is not None else None


def metric_decision(row, cutoff):
    if cutoff is None:
        return "UNCALIBRATED", None
    if row["candidate"] is None:
        return "UNCERTAIN", None
    if row["distance"] > cutoff["radius"]:
        return "NO_MATCH", None
    if row["margin"] < cutoff["margin"]:
        return "UNCERTAIN", None
    return "KNOWN", row["candidate"]


def base_record(inputs, case, enrolled):
    trial = inputs.trials[case.query]
    references = [inputs.trials[j] for j in case.gallery]
    assert all(trial.id != ref.id and trial.raw_hash != ref.raw_hash for ref in references)
    assert any(ref.label == trial.label for ref in references) == enrolled
    return {"uuid": trial.id, "session": trial.session, "enrolled": enrolled, "true": trial.label,
            "gallery": [ref.id for ref in references]}


def metric_record(inputs, case, enrolled, matrix):
    row = base_record(inputs, case, enrolled)
    candidate, distance, margin, best = proposal(matrix[case.query, list(case.gallery)],
                                                [inputs.trials[j].label for j in case.gallery])
    return {**row, "candidate": candidate, "distance": distance, "margin": margin,
            "genuine_distance": best.get(row["true"]),
            "impostor_distance": min((v for p, v in best.items() if p != row["true"]), default=None)}


def measure(rows):
    counts = Counter(dict.fromkeys(("known", "unknown", "top1_correct", "known_correct", "unknown_false_accept",
                                   "known_wrong_accept", "known_correct_candidate_rejected", "no_name",
                                   "no_match", "uncertain", "uncalibrated"), 0))
    for r in rows:
        known, name = r["enrolled"], r["name"]
        correct_candidate = known and r["candidate"] == r["true"]
        counts["known" if known else "unknown"] += 1
        counts["top1_correct"] += correct_candidate
        counts["known_correct"] += known and name == r["true"]
        counts["known_wrong_accept"] += known and name is not None and name != r["true"]
        counts["unknown_false_accept"] += not known and name is not None
        counts["known_correct_candidate_rejected"] += correct_candidate and name is None
        counts["no_name"] += name is None
        if r["status"] in ("NO_MATCH", "UNCERTAIN", "UNCALIBRATED"):
            counts[r["status"].lower()] += 1
    return counts


def apply_cutoff(rows, cutoff):
    result = []
    for row in rows:
        status, name = metric_decision(row, cutoff)
        result.append(dict(row, status=status, name=name))
    return result


def geometry(rows):
    gaps = [r["impostor_distance"] - r["genuine_distance"] for r in rows
            if r["genuine_distance"] is not None and r["impostor_distance"] is not None]
    return {"queries": len(gaps), "top1_correct": sum(r["candidate"] == r["true"] for r in rows),
            "median_impostor_minus_genuine": float(np.median(gaps)) if gaps else None}


def run(bench, prior):
    inputs = bench.inputs
    fit_trials = [inputs.trials[i] for i in inputs.train]
    held_sessions = {t.session for t in inputs.trials if t.day in TEST_DAYS}
    assert all(t.day < TEST_DAYS[0] and t.session not in held_sessions for t in fit_trials)
    assert prior["parameters"]["base_sha256"] == bench.parameters["base_sha256"]
    assert prior["parameters"]["preset_sha256"] == bench.parameters["preset_sha256"]
    saved = {(f["scenario"], f["day"], f["cohort"], f["target"]): f for f in prior["folds"]
             if f["method"] == "v4_capped"}
    features = bench.matrix[4]
    learned, training = fit(torch.from_numpy(features[inputs.train]), fit_trials, "Triplet")
    weights = learned.weights().detach().numpy()
    shrunk = .75 + .25 * weights
    matrices = {"Euclid": distance_matrix(features, np.ones(36)), "Triplet": distance_matrix(features, weights),
                "Triplet shrink 25%": distance_matrix(features, shrunk)}
    # The old float32 cdist can report nonzero self-distance. Galleries never include the query.
    different_trials = ~np.eye(len(features), dtype=bool)
    np.testing.assert_allclose(matrices["Euclid"][different_trials], -bench.matrix[0][..., 2][different_trials],
                               atol=.001, rtol=1e-5)
    results, pooled, excluded = [], defaultdict(Counter), []
    replayed = 0

    def save(scenario, day, cohort, target, method, cutoff, calibration, rows):
        counts = measure(rows)
        pooled[scenario, cohort, target, method].update(counts)
        results.append({"scenario": scenario, "day": day, "cohort": cohort, "target": target, "method": method,
                        "cutoff": cutoff, "calibration": add_rates(dict(measure(calibration))),
                        "metrics": add_rates(dict(counts)), "queries": rows})

    for day, fit_cases, cohorts, removed in folds(bench):
        excluded.append({"day": day, **removed})
        for scenario, (people, refs) in SCENARIOS.items():
            def restrict(pairs):
                return [(restrict_gallery(inputs, c, k, people_limit=people, references_per_person=refs), k)
                        for c, k in pairs]

            batches = {"calibration": restrict(fit_cases), **{c: restrict(rows) for c, rows in cohorts.items()}}
            control = {c: [(base_record(inputs, case, known), bench.build(case, known)) for case, known in rows]
                       for c, rows in batches.items()}
            metric_rows = {method: {c: [metric_record(inputs, case, known, matrix) for case, known in rows]
                                    for c, rows in batches.items()} for method, matrix in matrices.items()}
            for target in TARGETS if scenario == "original" else (.25,):
                v4_cutoff = legacy_cutoffs([row for _, row in control["calibration"]], "v4", "capped", target)

                def v4_outcomes(rows):
                    result = []
                    for metadata, row in rows:
                        status, name = decide_row(row, "v4", RULES["capped"], v4_cutoff)
                        result.append({**metadata, "candidate": next(iter(row.candidates["v4"]), None),
                                       "status": status, "name": name})
                    return result

                v4_cal = v4_outcomes(control["calibration"])
                for cohort in cohorts:
                    expected = saved[scenario, day, cohort, target]
                    actual = v4_outcomes(control[cohort])
                    assert (list(v4_cutoff) if v4_cutoff is not None else None) == expected["verifier_thresholds"]
                    old = {(q["uuid"], q["enrolled"]): q for q in expected["queries"]}
                    assert len(actual) == len(old)
                    for q in actual:
                        reference = old[q["uuid"], q["enrolled"]]
                        assert q["candidate"] == reference["candidate"]
                        assert (q["name"] is not None) == (reference["state"] == "KNOWN")
                    replayed += len(actual)
                    save(scenario, day, cohort, target, "V4 capped", v4_cutoff, v4_cal, actual)
                for method, rows in metric_rows.items():
                    cutoff = thresholds(rows["calibration"], target)
                    cal = apply_cutoff(rows["calibration"], cutoff)
                    for cohort in cohorts:
                        save(scenario, day, cohort, target, method, cutoff, cal, apply_cutoff(rows[cohort], cutoff))
        print(f"Completed held day {day}", flush=True)
    archive_geometry = {}
    archive_cases = [c for c in native_cases(bench)
                     if any(inputs.trials[j].label == inputs.trials[c.query].label for j in c.gallery)]
    for method, matrix in matrices.items():
        rows = [metric_record(inputs, c, True, matrix) for c in archive_cases]
        archive_geometry[method] = geometry(rows)
    return {"model": {"schema": 1, "weights": weights.tolist(), "shrunk_weights": shrunk.tolist(),
                      "feature_front": "pre30/std_base",
                      "preprocessing": bench.parameters["frozen_fronts"][-1],
                      "training": {**training, "trials": len(fit_trials), "days": sorted({t.day for t in fit_trials}),
                                   "identities": len({t.label for t in fit_trials}), "epochs": EPOCHS,
                                   "margin": TRIPLET_MARGIN, "penalty": PENALTY, "seed": 42}},
            "provenance": bench.parameters, "excluded_qc": inputs.excluded, "excluded_folds": excluded,
            "v4_replayed_decisions": replayed, "archive_in_sample_geometry": archive_geometry, "folds": results,
            "results": [{"scenario": s, "cohort": c, "target": t, "method": m, **add_rates(dict(counts))}
                        for (s, c, t, m), counts in pooled.items()]}


def plot(results, path):
    import matplotlib
    matplotlib.use("Agg")
    from matplotlib import pyplot as plt

    fig, axes = plt.subplots(1, 2, figsize=(10, 4), sharex=True, sharey=True, layout="constrained")
    offsets = {"711de148": (11, 17), "72e8f501": (11, -18)}
    for ax, method in zip(axes, ("Euclid", "Triplet"), strict=True):
        rows = [q for f in results["folds"] if (f["scenario"], f["cohort"], f["target"], f["method"]) ==
                ("original", "cross", .25, method) for q in f["queries"] if q["enrolled"]]
        genuine = [q["genuine_distance"] for q in rows]
        impostor = [q["impostor_distance"] for q in rows]
        ax.scatter(genuine, impostor, alpha=.8, color="#166d85")
        for q in rows:
            short_id = q["uuid"][:8]
            if short_id in offsets:
                ax.annotate(short_id, (q["genuine_distance"], q["impostor_distance"]),
                            xytext=offsets[short_id], textcoords="offset points", fontsize=8,
                            arrowprops={"arrowstyle": "-", "color": "#555555", "linewidth": .7})
        ax.axline((0, 0), slope=1, color="#777777", linestyle="--", linewidth=1)
        ax.set_title(method)
        ax.set_xlabel("Nearest correct identity distance")
    axes[0].set_ylabel("Nearest other identity distance")
    fig.suptitle("Held-day genuine vs impostor distance · 11 enrolled queries")
    fig.savefig(path, dpi=160)
    plt.close(fig)


def main():
    output, bench = setup()
    prior = json.loads((OUTPUT / "softmin_results.json").read_text(encoding="utf8"))
    results = run(bench, prior)
    write_json(output / "metric_learning_results.json", results)
    model = {**results["model"], "base_sha256": results["provenance"]["base_sha256"],
             "preset_sha256": results["provenance"]["preset_sha256"], "offline_benchmark_only": True}
    write_json(output / "metric_learning_model.json", model)
    plot(results, output / "metric_learning_distances.png")
    print(f"Replayed {results['v4_replayed_decisions']} V4 decisions; wrote {len(results['folds'])} fold results.")


if __name__ == "__main__":
    main()
