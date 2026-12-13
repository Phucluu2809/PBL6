"""Vectorized exhaustive search of integer percentage weights for E3."""

from collections import Counter
import csv
import json
from pathlib import Path

import numpy as np

from robonose_s3.ensemble import EQUAL, MEMBERS, normalize, tied


OUTPUT = Path("runtime/ensemble")
PERCENTAGES = np.array([(a, b, 100 - a - b) for a in range(101) for b in range(101 - a)])


def query_results(scores, related):
    """Score every weight with the same anchored tie groups as the engine."""
    order = np.argsort(-scores, axis=0, kind="stable")
    ranked = np.take_along_axis(scores, order, axis=0)
    lead = ranked[0]
    groups = np.zeros(order.shape, dtype=np.int16)
    for pos in range(1, len(ranked)):
        same = tied(lead, ranked[pos])
        groups[pos] = np.where(same, groups[pos - 1], pos)
        lead = np.where(same, lead, ranked[pos])
    unique = groups[1] != 0
    ranked_labels = related[order]
    first = ranked_labels.argmax(axis=0)
    start = groups[first, np.arange(scores.shape[1])]
    stop = np.where(groups > start, np.arange(len(ranked))[:, None], len(ranked)).min(axis=0)
    return unique & ranked_labels[0], 2 / (start + 1 + stop), unique


def score_protocol(trials, batch, scores, method, calibrators, weights):
    labels = Counter(trials[case.query].label for case in batch)
    top1 = np.zeros(len(weights), dtype=int)
    macro = np.zeros(len(weights))
    mrr = np.zeros(len(weights))
    coverage = np.zeros(len(weights), dtype=int)
    for case in batch:
        raw = scores[case.query, list(case.gallery)]
        frozen = calibrators[case.query][method] if method.startswith("fixed_") else None
        mapped = normalize(raw, method, frozen)
        label = trials[case.query].label
        positive = np.array([trials[j].label == label for j in case.gallery])
        correct, reciprocal, covered = query_results(mapped @ weights.T, positive)
        top1 += correct
        macro += correct / (len(labels) * labels[label])
        mrr += reciprocal / len(batch)
        coverage += covered
    return top1, np.round(macro, 12), np.round(mrr, 12), coverage


def run(trials, protocols, datasets, modes, evaluate, names):
    weights = np.vstack((PERCENTAGES / 100, EQUAL))
    stats = {}
    for variant, (matrix, validation, calibration) in datasets.items():
        for method in modes:
            stats[variant, method] = {
                protocol: score_protocol(trials, batch, validation if protocol == "november_archive" else matrix,
                                         method, calibration, weights)
                for protocol, batch in protocols.items()
            }
        print(f"Scored {len(PERCENTAGES)} weight splits, {len(modes)} normalizers: {variant}", flush=True)

    indices = range(len(PERCENTAGES))
    both = tuple(datasets)

    def metric(variant, method, index, protocol):
        top1, macro, mrr, coverage = stats[variant, method][protocol]
        return {"n": len(protocols[protocol]), "top1": int(top1[index]), "macro": float(macro[index]),
                "mrr": float(mrr[index]), "coverage": int(coverage[index])}

    def exact(variant, method, index):
        matrix, validation, calibration = datasets[variant]
        output = {}
        for protocol, batch in protocols.items():
            metrics, examples = evaluate(trials, batch, validation if protocol == "november_archive" else matrix,
                                         method, weights=weights[index], calibrators=calibration)
            expected = metric(variant, method, index, protocol)
            if any(abs(metrics[key] - expected[key]) > 1e-10 for key in expected):
                raise ValueError("Vectorized and scalar fusion evaluation disagree.")
            output[protocol] = {**expected, "queries": [
                {**row, "name": names[row["uuid"]]} for row in examples
            ]} if protocol.startswith("december") else expected
        return output

    def rank_key(variants, method, i, *, november=False):
        values = [stats[v, method] for v in variants]
        if november:
            main = [r["november_archive"] for r in values]
            return min(r[1][i] for r in main), min(r[2][i] for r in main), min(r[0][i] for r in main)
        cross = [r["december_cross"] for r in values]
        verify = [r["december_verify"] for r in values]
        return min(r[0][i] for r in cross), min(r[0][i] for r in verify), min(r[2][i] for r in cross)

    def select(variants, commands, minimum=0, *, november=False):
        # Prefer a more even mix only after the evaluated metrics tie.
        best_key = None
        winners = []
        for method in commands:
            for i in indices:
                if PERCENTAGES[i].min() < minimum:
                    continue
                key = rank_key(variants, method, i, november=november)
                if best_key is None or key > best_key:
                    best_key, winners = key, [(method, i)]
                elif key == best_key:
                    winners.append((method, i))
        method, i = max(winners, key=lambda entry: (-int(((3 * PERCENTAGES[entry[1]] - 100) ** 2).sum()),
                                                     -modes.index(entry[0])))
        result = {
            "normalization": method, "percent": PERCENTAGES[i].tolist(),
            "equally_ranked": len(winners), "minimum_member_percent": minimum,
            "metrics": {variant: exact(variant, method, i) for variant in variants},
        }
        if method.startswith("fixed_"):
            result["calibration"] = {}
            for variant in variants:
                reference_query = protocols["december_cross"][0].query
                center, scale = datasets[variant][2][reference_query][method]
                result["calibration"][variant] = {"center": center.tolist(), "scale": scale.tolist()}
        return result

    results = {
        "weight_order": MEMBERS, "grid_size": len(PERCENTAGES),
        "configurations": len(PERCENTAGES) * len(stats),
        "best_by_variant": {variant: select((variant,), modes) for variant in both},
        "best_by_normalizer": {mode: select(both, (mode,)) for mode in modes},
        "best_across_variants": select(both, modes),
        "best_with_all_members": select(both, modes, minimum=1),
        "best_with_members_at_least_ten": select(both, modes, minimum=10),
        "best_november_selected": select(both, modes, minimum=1, november=True),
        "equal_reference": {variant: exact(variant, "gallery_minmax", len(PERCENTAGES)) for variant in both},
    }
    previous = next(i for i, row in enumerate(PERCENTAGES) if tuple(row) == (25, 50, 25))
    results["previous_fixed_minmax_25_50_25"] = {variant: exact(variant, "fixed_minmax", previous) for variant in both}
    OUTPUT.mkdir(parents=True, exist_ok=True)
    with (OUTPUT / "three_model_weight_grid.csv").open("w", encoding="utf-8-sig", newline="") as handle:
        writer = csv.writer(handle)
        writer.writerow(("v4_version", "normalization", "v3_percent", "v4_percent", "features36_percent",
                         *[f"{p}_{k}" for p in protocols for k in ("top1", "macro", "mrr", "coverage")]))
        for (variant, method), row in stats.items():
            for i in indices:
                writer.writerow((variant, method, *PERCENTAGES[i],
                                 *[values[i] for protocol in protocols for values in row[protocol]]))
    (OUTPUT / "three_model_weight_grid.json").write_text(
        json.dumps(results, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"Completed {results['configurations']} configurations. {OUTPUT / 'three_model_weight_grid.csv'}", flush=True)
