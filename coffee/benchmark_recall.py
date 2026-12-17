"""Measure recall and false positives for threshold and sensor rescue policies."""

import argparse
from itertools import product
from pathlib import Path

import numpy as np

from .benchmark import FOLDER, MANIFEST, ROOT, digest, dump, load_entries
from .benchmark_v2 import counts
from .benchmark_v4 import Archive
from .predict import model_logit
from .predict_v4 import measure


THRESHOLDS = (0., -.25, -.5, -.75, -1., -1.25, -1.5, -1.6, -1.75, -2., -2.1, -2.25, -2.5, -3.1)
BASELINE = (0., 0., 0., 100., 0.)
RULES = (*product((-.75, -1.25, -1.75, -2.25, -2.75, -3.25), (2., 4., 6., 8., 10.),
                  (2., 4., 6., 8., 10.), (.35, .6, 100.), (0., .1, .25)), BASELINE)
BUDGETS = (.05, .10, .15, .20, .30)


def rescue(logits, signals, rule):
    threshold, a0_snr, bme_snr, a2_max, ratio_min = rule
    a0, bme, a2, ratio = signals.T
    return (logits > 0) | ((logits > threshold) & (a0 >= a0_snr) & (bme >= bme_snr)
                           & (a2 <= a2_max) & (ratio >= ratio_min))


def summarize(groups, predicted):
    result = counts(groups, predicted.astype(int))
    result["recall"] = result["tp"] / (result["tp"] + result["fn"])
    result["unlabeled_alerts"] = int((predicted & np.isin(groups, ("unknown", "ambient"))).sum())
    return result


def choose_rule(logits, signals, groups, budget):
    positive = np.isin(groups, ("coffee", "person_coffee"))
    air, proxy = groups == "air", groups == "person_proxy"
    base = logits > 0
    max_air = int((base & air).sum())
    max_proxy = max(int((base & proxy).sum()), budget * proxy.sum())

    def rank(rule):
        predicted = rescue(logits, signals, rule)
        fp_proxy, fp_air = (predicted & proxy).sum(), (predicted & air).sum()
        within = fp_proxy <= max_proxy and fp_air <= max_air
        return within, (predicted & positive).sum(), -fp_proxy, -fp_air, rule[0], rule[1] + rule[2]

    return max(RULES, key=rank)


def evidence(values):
    return tuple(values[name] for name in ("a0_snr", "bme_snr", "a2_magnitude_pct", "a3_a0_ratio"))


def held_out_days(archive, signals, days=(), sessions=()):
    use = ~np.isin(archive.days, days) & ~np.isin(archive.sessions, sessions)
    predictions = np.full(len(use), np.nan)
    for day in sorted(set(archive.days[use])):
        mask = use & (archive.days == day)
        predictions[mask] = archive.scores("v4", tuple(sorted((*days, day))), sessions)[mask]
    return predictions[use], signals[use], archive.groups[use]


def run(archive, signals, historical_scores, historical_signals, historical_groups):
    result = {}
    for axis in ("day", "session"):
        keys = archive.days if axis == "day" else archive.sessions
        logits = np.full(len(keys), np.nan)
        nested = {budget: np.zeros(len(keys), dtype=bool) for budget in BUDGETS}
        for key in sorted(set(keys)):
            mask = keys == key
            days, sessions = ((key,), ()) if axis == "day" else ((), (key,))
            logits[mask] = archive.scores("v4", days, sessions)[mask]
            calibration = held_out_days(archive, signals, days, sessions)
            for budget, output in nested.items():
                rule = choose_rule(*calibration, budget)
                output[mask] = rescue(logits[mask], signals[mask], rule)
        result[axis] = {"thresholds": {str(t): summarize(archive.groups, logits > t) for t in THRESHOLDS},
                        "nested_rescue": {str(b): summarize(archive.groups, out) for b, out in nested.items()}}
    calibration = held_out_days(archive, signals)
    frozen = {str(b): choose_rule(*calibration, b) for b in BUDGETS}
    result["nov07"] = {"thresholds": {str(t): summarize(historical_groups, historical_scores > t)
                                      for t in THRESHOLDS}, "archive_selected_rules": frozen,
                       "rescue": {b: summarize(historical_groups, rescue(historical_scores, historical_signals, rule))
                                  for b, rule in frozen.items()}}
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data-root", type=Path, default=ROOT / "data")
    args = parser.parse_args()
    entries = load_entries(args.data_root.resolve())
    archive = Archive([x for x in entries if x["cohort"] == "archive"])
    signals = np.array([evidence(measure(x["rows"])[1]) for x in archive.entries])
    historical = [x for x in entries if x["cohort"] == "nov07"]
    model = archive.train("v4")
    vectors, values = zip(*(measure(x["rows"]) for x in historical))
    report = run(archive, signals, np.array([model_logit(x, model) for x in vectors]),
                 np.array([evidence(x) for x in values]), np.array([x["group"] for x in historical]))
    dump(FOLDER / "benchmark_recall_results.json", {"manifest_sha256": digest(MANIFEST), **report})
    print("Recall benchmark written to coffee/benchmark_recall_results.json")


if __name__ == "__main__":
    main()
