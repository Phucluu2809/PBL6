"""Develop V3 offline with a locked manifest and nested grouped validation."""

import argparse
from functools import lru_cache
from itertools import product
import json
from pathlib import Path

import numpy as np

from .benchmark import FOLDER, MANIFEST, POSITIVE, PROFILE, ROOT, digest, dump, fit, load_entries
from .benchmark_v2 import counts
from .predict import model_logit
from .predict_v3 import CHANNELS, SCHEMA, decide, measure


RATIOS = (0., .35, .5, .65, .8)
WEAK_RULES = (None, (6., 6., None), (6., 4., .35), (6., 3., .25), (8., 4., .35), (10., 4., .35), (8., 6., None))
POLICIES = [{"ratio_min": ratio, "weak": weak} for ratio, weak in product(RATIOS, WEAK_RULES)]
BINARY = POLICIES[0]
MIN_COVERAGE = .85


def decisions(scores, signals, policy):
    return np.array([decide(float(score), signal, policy)[0] for score, signal in zip(scores, signals, strict=True)])


class Archive:
    def __init__(self, entries):
        self.entries = entries
        self.groups = np.array([x["group"] for x in entries])
        self.labels = np.isin(self.groups, tuple(POSITIVE))
        self.days = np.array([x["day"] for x in entries])
        self.sessions = np.array([x["session"] for x in entries])
        vectors, signals = zip(*(measure(x["rows"]) for x in entries))
        self.vectors, self.signals = np.array(vectors), np.array(signals, dtype=object)

    @lru_cache(maxsize=None)
    def train(self, days=(), sessions=()):
        mask = ~np.isin(self.days, days) & ~np.isin(self.sessions, sessions)
        return fit(self.vectors[mask], self.labels[mask])

    @lru_cache(maxsize=None)
    def scores(self, days=(), sessions=()):
        model = self.train(days, sessions)
        return np.array([model_logit(vector, model) for vector in self.vectors])

    def calibrate(self, days=(), sessions=()):
        mask = ~np.isin(self.days, days) & ~np.isin(self.sessions, sessions)
        inner = np.full(len(mask), np.nan)
        for day in sorted(set(self.days[mask])):
            test = mask & (self.days == day)
            inner[test] = self.scores(tuple(sorted((*days, day))), sessions)[test]
        groups, logits, signals = self.groups[mask], inner[mask], self.signals[mask]
        baseline = counts(groups, decisions(logits, signals, BINARY))

        def rank(policy):
            score = counts(groups, decisions(logits, signals, policy))
            if score["coverage"] < MIN_COVERAGE or score["tp"] < baseline["tp"]:
                return -1, 0, 0., 0.
            return (baseline["fp_air"] + baseline["fp_proxy"] - score["fp_air"] - score["fp_proxy"],
                    score["uncertain_positive"], score["coverage"], -policy["ratio_min"])

        return max(POLICIES, key=rank)

    def evaluate(self, by):
        axis = self.days if by == "day" else self.sessions
        logits = np.full(len(axis), np.nan)
        outcomes = np.zeros(len(axis), int)
        folds = {}
        for key in sorted(set(axis)):
            mask = axis == key
            days, sessions = ((key,), ()) if by == "day" else ((), (key,))
            policy = self.calibrate(days, sessions)
            logits[mask] = self.scores(days, sessions)[mask]
            outcomes[mask] = decisions(logits[mask], self.signals[mask], policy)
            folds[key] = {"policy": policy, "metrics": counts(self.groups[mask], outcomes[mask])}
        return {"binary": counts(self.groups, decisions(logits, self.signals, BINARY)),
                "v3": counts(self.groups, outcomes), "folds": folds,
                "trials": {entry["uuid"]: {"group": entry["group"], "logit": float(logit), "signals": signal,
                                          "decision": int(outcome)} for entry, logit, signal, outcome in
                           zip(self.entries, logits, self.signals, outcomes, strict=True)}}


def historical(entries, model):
    trials = {}
    for entry in entries:
        vector, signals = measure(entry["rows"])
        logit = model_logit(vector, model)
        verdict, reason = decide(logit, signals, model["policy"])
        trials[entry["uuid"]] = {"group": entry["group"], "logit": logit, "signals": signals,
                                 "decision": verdict, "reason": reason}
    return {"v3": counts(np.array([t["group"] for t in trials.values()]),
                         np.array([t["decision"] for t in trials.values()])), "trials": trials}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data-root", type=Path, default=ROOT / "data")
    parser.add_argument("--output", type=Path, default=FOLDER)
    args = parser.parse_args()
    entries = load_entries(args.data_root.resolve())
    archive = Archive([entry for entry in entries if entry["cohort"] == "archive"])
    v2 = json.loads((FOLDER / "benchmark_v2_results.json").read_text(encoding="utf-8"))
    sha = digest(MANIFEST)
    if v2["manifest_sha256"] != sha:
        raise ValueError("V2 and V3 manifests differ")
    model = {"schema": SCHEMA, "version": "coffee-fixed-v3", **PROFILE, "threshold": 0., "channels": CHANNELS,
             "policy": archive.calibrate(), "manifest_sha256": sha, "training_count": len(archive.entries),
             **archive.train()}
    results = {"manifest_sha256": sha, "fixed_policy": model["policy"], "policies": POLICIES,
               "day": archive.evaluate("day"), "session": archive.evaluate("session"),
               "nov07": historical([x for x in entries if x["cohort"] == "nov07"], model)}
    for axis in ("day", "session", "nov07"):
        baseline = "v2_fixed_guard" if axis == "nov07" else "v2_nested_guard"
        results[axis]["v2"] = v2[axis][baseline]
        print(axis, {key: value for key, value in results[axis].items() if key in {"binary", "v2", "v3"}})
    print("fixed policy", model["policy"])
    args.output.mkdir(parents=True, exist_ok=True)
    dump(args.output / "fixed_model_v3.json", model)
    dump(args.output / "benchmark_v3_results.json", results)


if __name__ == "__main__":
    main()
