"""Held-day open-set diagnostics and candidate-level verification policies."""

import argparse
from collections import Counter, defaultdict
import csv
from dataclasses import dataclass
from itertools import combinations, product
import json
from pathlib import Path

import numpy as np
import torch

from models_v2.learned import checkpoint_hash
from models_v5.december import TEST_DAYS
from robonose_s3.ensemble import normalize, tied
from robonose_s3.open_set import Evidence
from scripts.benchmark_learned_ensemble import Inputs
from scripts.benchmark_open_set import CHECKPOINT_DIR, calibrate
from scripts.benchmark_open_set_amev import Experiment
from scripts.benchmark_robust_ensemble import channel_distances, score_case, unique_best
from scripts.benchmark_three_model_ensemble import Case


OUTPUT = Path("runtime/ensemble/open_set_december")
TARGETS = (.10, .25, .50)
BASELINES = ("f36", "no_a1", "radius", "capped")
SELECTORS = ("gallery_bme", "fixed_bme", "v3", "v4", "features36")


@dataclass
class Row:
    trial: object
    enrolled: bool
    people: tuple
    references: tuple
    labels: tuple
    candidates: dict
    promotions: dict
    boosted: dict
    scores: dict
    best_ref: dict
    residuals: np.ndarray
    raw: np.ndarray
    radii: dict
    legacy_radii: dict
    cap_counts: np.ndarray
    channel_support: dict

    @property
    def label(self):
        return self.trial.label


@dataclass(frozen=True)
class Rule:
    keys: tuple
    mode: str = "and"
    margin: bool = False


RULES = {
    **{key: Rule((key,), margin=True) for key in BASELINES},
    "joint_or": Rule(("no_a1", "radius"), "or"),
    "joint_and": Rule(("no_a1", "radius")),
    "channel_radius": Rule(("channel_radius",), margin=True),
    "channel_radius_capped": Rule(("channel_radius_capped",), margin=True),
    "radius_absolute": Rule(("channel_radius", "f36")),
    "radius_absolute_no_a1": Rule(("channel_radius", "no_a1")),
    "channel_support": Rule(("support",)),
    "absolute_support": Rule(("f36", "support")),
}


def fit_channel_radius(trials, residuals, archive, shrink=4.):
    """One robust residual per independent session pair, then one center per person."""
    grouped = defaultdict(list)
    for a, b in combinations(archive, 2):
        left, right = trials[a], trials[b]
        if left.label == right.label and left.day != right.day and left.session != right.session:
            grouped[left.label, tuple(sorted((left.session, right.session)))].append(residuals[a, b])
    by_person = defaultdict(list)
    sessions = defaultdict(set)
    for (identity, pair), values in grouped.items():
        by_person[identity].append(np.median(values, axis=0))
        sessions[identity].update(pair)
    if not by_person:
        raise ValueError("No cross-day/session genuine archive pairs for channel-radius fit.")
    center = np.maximum(np.median([np.median(v, axis=0) for v in by_person.values()], axis=0), 1e-6)
    radii = {}
    for person, values in by_person.items():
        count = len(sessions[person])
        value = (count * np.median(values, axis=0) + shrink * center) / (count + shrink)
        radii[person] = np.clip(value, .5 * center, 2 * center)
    normalized = [np.square(np.asarray(values) / radii[person]) for person, values in by_person.items()]
    caps = np.maximum(np.median([np.quantile(value, .90, axis=0) for value in normalized], axis=0), 1e-6)
    return center, radii, caps, {p: len(v) for p, v in sessions.items()}


def channel_scores(residuals, radii, caps):
    squared = np.square(residuals / radii)
    return (-np.sqrt(squared.mean(axis=1)), -np.sqrt(np.minimum(squared, caps).mean(axis=1)),
            (squared > caps).sum(axis=1))


def gallery_scenarios(inputs, source, allowed_days, excluded_sessions=()):
    rows, excluded = [], []
    for case in source:
        q = inputs.trials[case.query]
        gallery = tuple(j for j in case.gallery if inputs.trials[j].day in allowed_days
                        and inputs.trials[j].session not in excluded_sessions)
        if not any(inputs.trials[j].label == q.label for j in gallery):
            excluded.append({"uuid": q.id, "reason": "no_eligible_genuine_reference"})
            continue
        for enrolled in (True, False):
            refs = gallery if enrolled else tuple(j for j in gallery if inputs.trials[j].label != q.label)
            if len({inputs.trials[j].label for j in refs}) < 2:
                excluded.append({"uuid": q.id, "enrolled": enrolled, "reason": "insufficient_competition"})
                continue
            rows.append((Case(case.query, refs, case.protocol), enrolled))
    return rows, excluded


def candidate_order(scores, labels):
    winner = unique_best(scores)
    if winner is None:
        return ()
    # Preserve the legacy unique UUID winner, then collapse further candidates by identity.
    highest = {person: max(scores[i] for i, label in enumerate(labels) if label == person)
               for person in set(labels)}
    order = sorted(highest, key=lambda p: (-highest[p], p))
    distinct = []
    for index, person in enumerate(order):
        if index and tied(highest[person], highest[order[index - 1]]):
            break
        if index + 1 < len(order) and tied(highest[person], highest[order[index + 1]]):
            break
        distinct.append(person)
    return (labels[winner], *[p for p in distinct if p != labels[winner]])


def check_unique_trials(trials):
    if len({t.id for t in trials}) != len(trials) or len({t.raw_hash for t in trials}) != len(trials):
        raise ValueError("Duplicate trial UUID or raw hash.")


class Benchmark:
    def __init__(self, data):
        self.inputs = Inputs(data)
        self.bundles = {name: torch.load(CHECKPOINT_DIR / file, weights_only=True, map_location="cpu")
                        for name, file in (("gallery_bme", "gallery_z_bme.pt"), ("fixed_bme", "fixed_z_bme.pt"))}
        fixed = self.bundles["fixed_bme"]
        if any(bundle["base_sha256"] != self.inputs.hashes or bundle["fronts"] != fixed["fronts"]
               for bundle in self.bundles.values()):
            raise ValueError("Checkpoint and scaler provenance did not match the installed models.")
        self.matrix = self.inputs.matrices(states=fixed["fronts"])
        self.legacy = Experiment(self.inputs, self.matrix, fixed)
        f36 = self.matrix[4]
        self.squared = channel_distances(f36[:, None], f36[None])
        self.residuals = np.sqrt(self.squared)
        self.global_radius, self.radii, self.caps, self.counts = fit_channel_radius(
            self.inputs.trials, self.residuals, self.inputs.train)
        self.parameters = {
            "base_sha256": self.inputs.hashes,
            "preset_sha256": {f: checkpoint_hash(CHECKPOINT_DIR / f)
                              for f in ("gallery_z_bme.pt", "fixed_z_bme.pt")},
            "frozen_fronts": fixed["fronts"], "fixed_z": fixed["fixed"],
            "archive_manifest": self.inputs.archive_manifest,
            "legacy_capped": self.legacy.caps, "legacy_global_radius": self.legacy.radius,
            "legacy_radius_shrinkage": 4, "radius_shrinkage": 4,
            "global_channel_radius": self.global_radius.tolist(),
            "identity_channel_radii": {p: v.tolist() for p, v in self.radii.items()},
            "channel_caps": self.caps.tolist(), "fit_sessions_by_identity": self.counts,
        }
        check_unique_trials(self.inputs.trials)

    def build(self, case, enrolled):
        inputs = self.inputs
        q, g = case.query, list(case.gallery)
        labels = tuple(inputs.trials[j].label for j in g)
        people = tuple(sorted(set(labels)))
        raw = self.matrix[0][q, g]
        residuals = self.residuals[q, g]
        sensor_radius = np.stack([self.radii.get(p, self.global_radius) for p in labels])
        radius, radius_cap, cap_counts = channel_scores(residuals, sensor_radius, self.caps)
        old = self.legacy.scores(q, g, labels)
        squared = self.squared[q, g]
        by_reference = {"f36": raw[:, 2], "no_a1": -np.sqrt(np.maximum(0., squared.sum(axis=1) - squared[:, 1])),
                        "radius": old["radius"], "capped": old["capped"],
                        "channel_radius": radius, "channel_radius_capped": radius_cap}
        positions = [np.flatnonzero(np.asarray(labels) == p) for p in people]
        best_ref = {key: [int(i[np.argmax(values[i])]) for i in positions]
                    for key, values in by_reference.items()}
        scores = {key: tuple(float(by_reference[key][i]) for i in best) for key, best in best_ref.items()}
        per_channel = np.stack([-residuals[i].min(axis=0) for i in positions])
        channel_margin = [value - np.delete(per_channel, i, axis=0).max(axis=0)
                          for i, value in enumerate(per_channel)]
        count = [int(np.sum((value > 0) & ~tied(value, 0.))) for value in channel_margin]
        scores["support"] = tuple(count)
        support = {p: {"signed_margin": margin.tolist(), "positive": n, "median": float(np.median(margin)),
                       "analog_positive": int(np.sum((margin[:4] > 0) & ~tied(margin[:4], 0.))),
                       "bme_positive": bool(margin[4] > 0 and not tied(margin[4], 0.)),
                       "rh_positive": bool(margin[5] > 0 and not tied(margin[5], 0.))}
                   for p, margin, n in zip(people, channel_margin, count, strict=True)}
        rankings = {name: raw[:, i] for i, name in enumerate(SELECTORS[2:])}
        promotions, boosted = {}, {}
        for name, bundle in self.bundles.items():
            rankings[name], detail = score_case(inputs, case, self.matrix, bundle)[name]
            promotions[name] = detail.get("bme_reference")
            preset = bundle["preset"]
            original = normalize(raw, preset["normalization"], bundle.get("fixed")) @ preset["weights"]
            boosted[name] = promotions[name] is not None and unique_best(original) != unique_best(rankings[name])
        candidates = {name: candidate_order(values, labels) for name, values in rankings.items()}
        return Row(inputs.trials[q], enrolled, people, tuple(inputs.trials[j].id for j in g), labels,
                   candidates, promotions, boosted, scores, best_ref, residuals, raw,
                   {p: self.radii.get(p, self.global_radius).tolist() for p in people},
                   self.legacy.gallery_radii(g, labels),
                   cap_counts, support)

    def folds(self):
        inputs = self.inputs
        source = inputs.protocols["december_cross"]
        for day in TEST_DAYS:
            others = set(TEST_DAYS) - {day}
            sessions = {t.session for t in inputs.trials if t.day == day}
            calibration, excluded = gallery_scenarios(
                inputs, (c for c in source if inputs.trials[c.query].day in others
                         and inputs.trials[c.query].session not in sessions), others, sessions)
            test, excluded_test = gallery_scenarios(
                inputs, (c for c in source if inputs.trials[c.query].day == day), others, sessions)
            auxiliary, excluded_aux = gallery_scenarios(inputs, inputs.protocols["december_verify"], {day}) \
                if day == TEST_DAYS[-1] else ([], [])
            assert all(inputs.trials[c.query].day != day and inputs.trials[c.query].session not in sessions
                       for c, _ in calibration)
            assert all(inputs.trials[j].day != day and inputs.trials[j].session not in sessions
                       for c, _ in calibration + test for j in c.gallery)
            yield (day, [self.build(c, e) for c, e in calibration], [self.build(c, e) for c, e in test],
                   [self.build(c, e) for c, e in auxiliary],
                   {"calibration": excluded, "test": excluded_test, "same_session": excluded_aux})


def score_vector(row, rule, identity):
    i = row.people.index(identity)
    scores = tuple(row.scores[key][i] for key in rule.keys)
    if rule.margin:
        if len(row.people) < 2:
            return None
        scores += (scores[0] - max(value for j, value in enumerate(row.scores[rule.keys[0]]) if j != i),)
    return scores


def passes(values, thresholds, mode):
    if values is None:
        return False
    checks = (v >= t for v, t in zip(values, thresholds, strict=True))
    return any(checks) if mode == "or" else all(checks)


def decide_row(row, selector, rule, cutoffs, *, k=1, oracle=False):
    if not row.people:
        return "EMPTY_GALLERY", None
    if cutoffs is None:
        return "UNCALIBRATED", None
    if len(row.people) < 2:
        return "UNCERTAIN", None
    candidates = (row.label,) if oracle and row.enrolled else row.candidates[selector][:k]
    accepted = [p for p in candidates if passes(score_vector(row, rule, p), cutoffs, rule.mode)]
    if len(accepted) == 1:
        return "KNOWN", accepted[0]
    if not candidates or accepted:
        return "UNCERTAIN", None
    # Keep UNKNOWN at the absolute evidence level, as in the legacy margin verifier.
    absolute_cutoffs = cutoffs[:-1] if rule.margin else cutoffs
    if any(passes(score_vector(row, rule, p)[:len(absolute_cutoffs)], absolute_cutoffs, rule.mode)
           for p in row.people):
        return "UNCERTAIN", None
    return "UNKNOWN", None


def find_cutoffs(rows, selector, rule, target, *, k=1):
    if {row.enrolled for row in rows} != {True, False}:
        return None
    # Score a padded candidate array in one batch per threshold pair.
    dims = len(rule.keys) + rule.margin
    scores = np.full((len(rows), k, dims), -np.inf)
    positive = np.zeros((len(rows), k), dtype=bool)
    known = np.array([r.enrolled for r in rows], dtype=bool)
    for i, row in enumerate(rows):
        for j, candidate in enumerate(row.candidates[selector][:k]):
            values = score_vector(row, rule, candidate)
            if values is not None:
                scores[i, j] = values
                positive[i, j] = row.enrolled and row.label == candidate
    grids = []
    for j in range(dims):
        values = sorted(set(scores[..., j][np.isfinite(scores[..., j])]))
        if j == dims - 1 and rule.margin:
            values = [0., *(v for v in values if v > 0)]
        if not values:
            return None
        grids.append([*values, float(np.nextafter(values[-1], np.inf))])
    best = None
    for t in product(*grids):
        checks = scores >= t
        accepted = checks.any(axis=-1) if rule.mode == "or" else checks.all(axis=-1)
        single = accepted.sum(axis=1) == 1
        false = int((single & ~known).sum())
        if false / int((~known).sum()) > target:
            continue
        correct = (single & (accepted & positive).any(axis=1)).sum()
        wrong = (single & known).sum() - correct
        key = (correct, -wrong, -false, *(-v for v in t))
        if best is None or key > best[0]:
            best = key, tuple(float(v) for v in t)
    return best[1] if best is not None else None


def legacy_cutoffs(rows, selector, method, target):
    """Match the historical tie-breaks on the four reproduced controls."""
    from types import SimpleNamespace
    prepared = []
    for row in rows:
        order = row.candidates[selector]
        score, margin = score_vector(row, RULES[method], order[0]) if order else (None, None)
        e = Evidence(order[0] if order else None, score, max(row.scores[method]), margin)
        prepared.append(SimpleNamespace(evidence=e, enrolled=row.enrolled, label=row.label))
    if {r.enrolled for r in prepared} != {True, False} or not any(r.evidence.proposal for r in prepared):
        return None
    return calibrate(prepared, target, use_margin=True)[0]


def summarize(rows, selector, rule, thresholds, *, k=1, oracle=False):
    counts = Counter({key: 0 for key in ("known", "unknown", "known_correct", "known_wrong_accept",
                                        "unknown_false_accept", "unknown_rejected", "known_rejected",
                                        "uncertain", "invalid", "no_candidate", "uncalibrated", "recall_at_k",
                                        "correct_accept", "correct_reject", "wrong_accept", "wrong_reject")})
    for row in rows:
        order = row.candidates[selector][:k]
        state, identity = decide_row(row, selector, rule, thresholds, k=k, oracle=oracle)
        counts["known" if row.enrolled else "unknown"] += 1
        counts["uncertain"] += state == "UNCERTAIN"
        counts["uncalibrated"] += state == "UNCALIBRATED"
        counts["no_candidate"] += not order
        if row.enrolled:
            counts["recall_at_k"] += row.label in order
            counts["known_correct"] += identity == row.label
            counts["known_wrong_accept"] += state == "KNOWN" and identity != row.label
            counts["known_rejected"] += state == "UNKNOWN"
            if order:
                right = row.label == (identity if k > 1 and identity is not None else order[0])
                counts[("correct_" if right else "wrong_") + ("accept" if state == "KNOWN" else "reject")] += 1
        else:
            counts["unknown_false_accept"] += state == "KNOWN"
            counts["unknown_rejected"] += state == "UNKNOWN"
    return dict(counts)


def verify_row(row, selector, rule, threshold, *, k=1):
    status, identity = decide_row(row, selector, rule, threshold, k=k)
    order = row.candidates[selector][:k]
    proposal = order[0] if order else None
    oracle_state, _ = decide_row(row, selector, rule, threshold, oracle=True) if row.enrolled and k == 1 else (None, None)
    reason = {"KNOWN": "accepted", "UNKNOWN": "insufficient_absolute_evidence",
              "UNCERTAIN": "no_unique_proposal" if not order else "candidate_or_margin_failed",
              "UNCALIBRATED": "missing_calibration", "EMPTY_GALLERY": "empty_gallery"}[status]
    if k > 1 and threshold is not None and sum(passes(score_vector(row, rule, person), threshold, rule.mode)
                     for person in order) > 1:
        reason = "multiple_identities_pass"
    return {"uuid": row.trial.id, "day": row.trial.day, "session": row.trial.session, "enrolled": row.enrolled,
            "true_label": row.label, "candidate": proposal, "top_k": order, "confirmed": identity,
            "score_vector": score_vector(row, rule, proposal) if proposal else None,
            "signed_margins": {key: score_vector(row, Rule((key,), margin=True), proposal)[-1]
                               for key in rule.keys} if proposal else {},
            "oracle_state": oracle_state, "thresholds": threshold, "state": status, "reason": reason,
            "bme_reference": row.promotions.get(selector),
            "bme_promoted": row.boosted.get(selector, False),
            "evidence_references": {key: row.references[references[row.people.index(proposal)]]
                                    for key, references in row.best_ref.items()} if proposal else {}}


def add_rates(counts):
    known, unknown = counts["known"], counts["unknown"]
    tpir = counts["known_correct"] / known if known else None
    return {**counts, "tpir": tpir, "fnir": 1 - tpir if tpir is not None else None,
            "fpir": counts["unknown_false_accept"] / unknown if unknown else None}


def run(bench, *, counts=(1,), multicandidate=False):
    return evaluate_folds(list(bench.folds()), counts=counts, multicandidate=multicandidate)


def evaluate_folds(folds, *, counts=(1,), multicandidate=False, methods=None, include_traces=True):
    output, traces, totals = [], [], defaultdict(Counter)
    if methods is None:
        methods = ("no_a1", "radius", "capped", "channel_radius") if multicandidate else tuple(RULES)
    for day, fit, test, auxiliary, excluded in folds:
        if include_traces:
            traces.append({"fold": day, "excluded": excluded,
                       "gallery_manifest": {kind: [{"query": r.trial.id, "enrolled": r.enrolled,
                                                    "references": r.references} for r in rows]
                                            for kind, rows in (("calibration", fit), ("test", test),
                                                               ("same_session", auxiliary))},
                       "reference_evidence": [{"query": r.trial.id, "enrolled": r.enrolled,
                                               "uuid_labels": dict(zip(r.references, r.labels, strict=True)),
                                               "raw_v3_v4_f36": r.raw.tolist(),
                                               "channel_squared_residuals": np.square(r.residuals).tolist(),
                                               "radii": r.radii, "legacy_radii": r.legacy_radii,
                                               "channel_support": r.channel_support,
                                               "radius_cap_counts": r.cap_counts.tolist(),
                                               "scores": dict(zip(r.people, (dict(zip(r.scores, values))
                                                              for values in zip(*r.scores.values())), strict=True))}
                                              for r in test + auxiliary]})
        for target, selector, k in product(TARGETS, SELECTORS, counts):
            for method in methods:
                rule = RULES[method]
                threshold = (legacy_cutoffs(fit, selector, method, target)
                             if k == 1 and method in BASELINES else find_cutoffs(fit, selector, rule, target, k=k))
                for cohort, rows in (("test", test), ("same_session", auxiliary)):
                    if cohort == "same_session" and day != TEST_DAYS[-1]:
                        continue
                    summary = summarize(rows, selector, rule, threshold, k=k)
                    oracle = summarize([r for r in rows if r.enrolled], selector, rule, threshold, oracle=True) \
                        if k == 1 else None
                    output.append({"day": day, "cohort": cohort, "target": target, "selector": selector,
                                   "method": method, "k": k, "thresholds": threshold,
                                   "calibration": add_rates(summarize(fit, selector, rule, threshold, k=k)),
                                   "metrics": add_rates(summary), "oracle": add_rates(oracle) if oracle else None,
                                   "queries": [verify_row(r, selector, rule, threshold, k=k) for r in rows]})
                    totals[cohort, target, selector, method, k].update(summary)
    return output, traces, [{"cohort": c, "target": t, "selector": s, "method": m, "k": k,
                             **add_rates(value)} for (c, t, s, m, k), value in totals.items()]


def independent_overlap(runs):
    """Compare the old independently calibrated accept sets, row by row."""
    groups = defaultdict(dict)
    for run in runs:
        if run["method"] in ("no_a1", "radius"):
            key = run["day"], run["cohort"], run["target"], run["selector"]
            groups[key][run["method"]] = run["queries"]
    results = []
    for (day, cohort, target, selector), methods in groups.items():
        entry = {"day": day, "cohort": cohort, "target": target, "selector": selector,
                 "known": defaultdict(list), "unknown": defaultdict(list)}
        for left, right in zip(methods["no_a1"], methods["radius"], strict=True):
            assert (left["uuid"], left["enrolled"]) == (right["uuid"], right["enrolled"])
            accepted = [row["state"] == "KNOWN" and
                        (not row["enrolled"] or row["confirmed"] == row["true_label"]) for row in (left, right)]
            group = {(True, True): "both", (True, False): "no_a1_only",
                     (False, True): "radius_only", (False, False): "neither"}[tuple(accepted)]
            entry["known" if left["enrolled"] else "unknown"][group].append(left["uuid"])
        results.append(entry)
    return results


def write_json(path, value):
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2, allow_nan=False) + "\n", encoding="utf8")


def write_csv(path, rows):
    with path.open("w", newline="", encoding="utf-8-sig") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def csv_records(runs):
    return [{"day": r["day"], "cohort": r["cohort"], "target": r["target"], "selector": r["selector"],
             "method": r["method"], "k": r["k"], "thresholds": json.dumps(r["thresholds"]),
             "calibration_fpir": r["calibration"]["fpir"], "calibration_tpir": r["calibration"]["tpir"],
             "oracle_correct": r["oracle"]["known_correct"] if r["oracle"] is not None else None,
             "query_outcomes": json.dumps(r["queries"], ensure_ascii=False),
             **r["metrics"]} for r in runs]


def pareto_points(rows):
    """Report observed trade-offs with wrong-name accepts as a separate cost."""
    groups = defaultdict(list)
    for row in rows:
        if row["known_correct"]:
            groups[row["cohort"], row["target"], row["selector"]].append(row)
    result = []
    for group in groups.values():
        for candidate in group:
            vector = (candidate["known_correct"], -candidate["unknown_false_accept"],
                      -candidate["known_wrong_accept"])
            rivals = [(r["known_correct"], -r["unknown_false_accept"], -r["known_wrong_accept"]) for r in group]
            if not any(r != vector and all(a >= b for a, b in zip(r, vector, strict=True)) for r in rivals):
                result.append(candidate)
    return result


def reproduce_baselines(bench, path=OUTPUT):
    from scripts.benchmark_open_set_alternatives import run as legacy_run

    checks = {}
    for name, experiment in (("full", None), ("amev", bench.legacy)):
        previous = json.loads((path / f"{name}_fpir_0.25.json").read_text(encoding="utf8"))
        result = legacy_run(bench.inputs, bench.matrix, bench.bundles, .25, full=True, experiment=experiment)
        # Normalize tuples as they were serialized in the existing files.
        result = json.loads(json.dumps(result, allow_nan=False))
        if previous["results"] != result["results"] or previous["folds"] != result["folds"]:
            raise ValueError(f"P0 mismatch against {name}_fpir_0.25.json.")
        checks[name] = {"matches": True, "selectors": len(result["results"]),
                        "methods": len(result["results"]["fixed_bme"]), "target": .25}
    return checks


def setup():
    parser = argparse.ArgumentParser()
    parser.add_argument("--data", type=Path, default=Path("data"))
    parser.add_argument("--output", type=Path, default=OUTPUT)
    args = parser.parse_args()
    torch.set_num_threads(1)
    torch.manual_seed(42)
    args.output.mkdir(parents=True, exist_ok=True)
    return args.output, Benchmark(args.data.resolve(strict=True))


def main():
    output, bench = setup()
    p0 = reproduce_baselines(bench)
    print("P0 reproduced both archived benchmarks", flush=True)
    folds = list(bench.folds())
    runs, totals, traces = [], [], []
    stages = (("P1", BASELINES), ("P2", ("joint_or", "joint_and")),
              ("P3", ("channel_radius", "channel_radius_capped", "radius_absolute", "radius_absolute_no_a1")),
              ("P4", ("channel_support", "absolute_support")))
    for stage, methods in stages:
        evaluated, details, summary = evaluate_folds(folds, methods=methods, include_traces=stage == "P1")
        runs.extend(evaluated)
        totals.extend(summary)
        traces.extend(details)
        print(f"{stage}: {len(evaluated)} fold/protocol results", flush=True)
    write_json(output / "next_verification.json", {"p0": p0, "parameters": bench.parameters,
                                                  "results": totals, "pareto": pareto_points(totals), "folds": runs})
    write_json(output / "next_diagnostics.json", {"exclusions": bench.inputs.excluded, "folds": traces,
                                                 "independent_overlap": independent_overlap(runs)})
    write_csv(output / "next_verification.csv", csv_records(runs))
    print(f"{len(runs)} fold/protocol results written to {output}")


if __name__ == "__main__":
    main()
