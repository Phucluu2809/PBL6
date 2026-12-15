"""Exploratory open-set calibration and held-day evaluation on December 1–4."""

import argparse
from collections import Counter
from dataclasses import asdict, dataclass
import json
from pathlib import Path

import numpy as np
import torch

from models_v5.december import TEST_DAYS
from robonose_s3.ensemble import normalize
from robonose_s3.open_set import Evidence, decide, identity_evidence
from scripts.benchmark_learned_ensemble import Inputs
from scripts.benchmark_robust_ensemble import FIXED_PRIOR, channel_distances, score_case, unique_best
from scripts.benchmark_three_model_ensemble import Case


CHECKPOINT_DIR = Path("models/ensemble/gallery_fixed_bme")
OUTPUT = Path("runtime/ensemble/open_set_december/results.json")
METHODS = ("forced_top1", "similarity", "similarity_margin")


@dataclass(frozen=True)
class Search:
    uuid: str
    day: str
    session: str
    label: str
    enrolled: bool
    gallery_people: int
    gallery_trials: int
    evidence: Evidence
    reference_mean: Evidence | None = None
    candidate_features: tuple = ()
    extra_evidence: dict | None = None


def reference_evidence(labels, fixed, raw, winner):
    """Score each person from up to two references; derive per-model signed margins."""
    fixed = np.asarray(fixed)
    raw = np.asarray(raw)
    identities = np.asarray(labels)
    people = sorted(set(labels))
    groups = [np.flatnonzero(identities == person) for person in people]
    means = [float(np.sort(fixed[group])[-2:].mean()) for group in groups]
    nominated = people.index(labels[winner]) if winner is not None else None
    maximum = np.stack([raw[group].max(axis=0) for group in groups])
    rivals = np.stack([np.delete(maximum, i, axis=0).max(axis=0) for i in range(len(people))])
    features = np.column_stack((maximum, maximum - rivals))
    return identity_evidence(people, means, nominated), tuple(
        (person, tuple(vector.tolist())) for person, vector in zip(people, features, strict=True))


def additional_evidence(labels, raw, pool, direct, channel_sq, valid_near, winner):
    """Derive several independent tests of the proposal from unboosted scores."""
    result = {name: identity_evidence(labels, raw[:, i], winner)
              for i, name in enumerate(("v3_only", "v4_only", "f36_only"))}
    result["cnn_median"] = identity_evidence(labels, np.median(pool[:, [0, 1, 3, 4, 6, 7]], axis=1), winner)
    channel_total = channel_sq.sum(axis=1, keepdims=True)
    # Require the candidate's relative Euclid lead to survive deletion of any one sensor.
    ablated = -np.sqrt(np.maximum(0., channel_total - channel_sq))
    for name, scores in (("f36_no_a1", ablated[:, 1]), ("f36_no_bme", ablated[:, 4])):
        result[name] = identity_evidence(labels, scores, winner)
    weighted = -np.sqrt(np.maximum(0., channel_total[:, 0] - .75 * channel_sq[:, 1]))
    result["f36_a1_quarter"] = identity_evidence(labels, weighted, winner)
    people = sorted(set(labels))
    identities = np.asarray(labels)
    f36_no_a1 = np.array([ablated[identities == p, 1].max() for p in people])
    result["f36_no_a1_rerank"] = identity_evidence(people, f36_no_a1, unique_best(f36_no_a1))
    ablated_evidence = [identity_evidence(labels, ablated[:, i], winner) for i in range(channel_sq.shape[1])]
    f36 = result["f36_only"]
    result["f36_stable"] = replace_evidence_margin(f36, ablated_evidence)

    # Use the near-exposure CNN with real near windows on both sides only.
    eligible = np.flatnonzero(valid_near)
    if len({labels[i] for i in eligible}) >= 2:
        nominated = next((i for i, j in enumerate(eligible) if j == winner), None)
        # Other references of the nominated identity may still supply valid evidence.
        if nominated is None and winner is not None:
            nominated = next((i for i, j in enumerate(eligible) if labels[j] == labels[winner]), None)
        result["near_cnn"] = identity_evidence([labels[i] for i in eligible], direct[eligible], nominated)
    no_a1 = result["f36_no_a1"]
    result["f36_no_a1_and_no_bme"] = replace_evidence_margin(no_a1, [result["f36_no_bme"]])
    if "near_cnn" in result and result["near_cnn"].margin is not None:
        # A cosine margin here serves only as agreement about the margin sign.
        # Keep the Euclidean margin units whenever the CNN agrees.
        near = result["near_cnn"]
        result["f36_no_a1_and_near"] = (
            no_a1 if near.margin >= 0 or no_a1.margin is None
            else Evidence(no_a1.proposal, no_a1.proposed_score, no_a1.best_score, min(no_a1.margin, -1.))
        )

    # Relative votes can corroborate an identity but do not encode absolute similarity.
    votes = np.zeros(len(people))
    for column in pool.T:
        best = unique_best(np.array([column[identities == p].max() for p in people]))
        if best is not None:
            votes[best] += 1
    nomination = people.index(labels[winner]) if winner is not None else None
    result["votes"] = identity_evidence(people, votes, nomination)
    return result


def replace_evidence_margin(evidence, alternatives):
    if evidence.margin is None:
        return evidence
    return Evidence(evidence.proposal, evidence.proposed_score, evidence.best_score,
                    min(evidence.margin, *(item.margin for item in alternatives)))


def build_searches(inputs, matrix, bundles, source, allowed_days, excluded_sessions=(), *,
                   extended=False, include_base_models=False, new_scores=None):
    base_models = ("v3", "v4", "features36") if include_base_models else ()
    rows = {name: [] for name in (*bundles, *base_models)}
    for case in source:
        query = inputs.trials[case.query]
        refs = tuple(j for j in case.gallery if inputs.trials[j].day in allowed_days
                     and inputs.trials[j].session not in excluded_sessions)
        if not any(inputs.trials[j].label == query.label for j in refs):
            continue
        for enrolled in (True, False):
            gallery = refs if enrolled else tuple(j for j in refs if inputs.trials[j].label != query.label)
            labels = [inputs.trials[j].label for j in gallery]
            size = len(set(labels))
            if size < 2:
                continue
            current = Case(case.query, gallery, case.protocol)
            q, g = case.query, list(gallery)
            raw = matrix[0][q, g]
            fixed = normalize(raw, "fixed_zscore", bundles["fixed_bme"]["fixed"]) @ FIXED_PRIOR
            if extended:
                _, pool, _, direct, f36, _ = matrix
                channels = channel_distances(f36[q], f36[g])
                valid_near = inputs.near_valid[q] & inputs.near_valid[g]
            experimental = new_scores(q, g, labels) if new_scores is not None else {}
            rankings = {name: score_case(inputs, current, matrix, bundle)[name][0]
                        for name, bundle in bundles.items()}
            rankings.update({name: raw[:, i] for i, name in enumerate(base_models)})
            for name, scores in rankings.items():
                winner = unique_best(scores)
                evidence = identity_evidence(labels, fixed, winner)
                reference_mean, features = reference_evidence(labels, fixed, raw, winner)
                extra = additional_evidence(labels, raw, pool[q, g], direct[q, g], channels, valid_near,
                                            winner) if extended else None
                if experimental:
                    extra = {**(extra or {}), **{method: identity_evidence(labels, values, winner)
                                                for method, values in experimental.items()}}
                rows[name].append(Search(query.id, query.day, query.session, query.label, enrolled,
                                         size, len(gallery), evidence, reference_mean, features, extra))
    return rows


def decisions(rows, cutoffs):
    for row in rows:
        if cutoffs is None:
            proposal = row.evidence.proposal
            result = ("KNOWN", proposal) if proposal is not None else ("UNCERTAIN", None)
        else:
            result = decide(row.evidence, *cutoffs)
        yield row, *result


def metrics(outcomes):
    result = Counter()
    for row, status, identity in outcomes:
        result["known" if row.enrolled else "unknown"] += 1
        result["uncertain"] += status == "UNCERTAIN"
        if row.enrolled:
            result["correct_known"] += status == "KNOWN" and identity == row.label
            result["wrong_known"] += status == "KNOWN" and identity != row.label
            result["known_rejected"] += status == "UNKNOWN"
        else:
            result["false_accepts"] += status == "KNOWN"
            result["unknown_rejected"] += status == "UNKNOWN"
    for key in ("known", "unknown", "correct_known", "wrong_known", "false_accepts",
                "known_rejected", "unknown_rejected", "uncertain"):
        result.setdefault(key, 0)
    return {**result, "fpir": result["false_accepts"] / result["unknown"] if result["unknown"] else None,
            "tpir": result["correct_known"] / result["known"] if result["known"] else None}


def calibrate(rows, target_fpir, *, use_margin):
    if not any(row.enrolled for row in rows) or not any(not row.enrolled for row in rows):
        raise ValueError("Calibration needs both known and simulated-unknown searches.")
    scores = sorted({row.evidence.proposed_score for row in rows if row.evidence.proposed_score is not None})
    if not scores:
        raise ValueError("No unique proposal available for calibration.")
    cutoffs = [*scores, float(np.nextafter(scores[-1], np.inf))]
    margins = sorted({0., *(row.evidence.margin for row in rows
                            if row.evidence.margin is not None and row.evidence.margin > 0)})
    best = None
    for similarity in cutoffs:
        for margin in margins if use_margin else [None]:
            summary = metrics(decisions(rows, (similarity, margin)))
            if summary["fpir"] > target_fpir:
                continue
            key = (summary["correct_known"], -summary["wrong_known"], -summary["false_accepts"],
                   -summary["uncertain"], -similarity, -(margin or 0))
            if best is None or key > best[0]:
                best = key, (similarity, margin), summary
    return best[1:]


def evaluate(inputs, matrix, bundles, target):
    source = inputs.protocols["december_cross"]
    folds = {}
    pooled = {name: {method: [] for method in METHODS} for name in bundles}
    verify = build_searches(inputs, matrix, bundles, inputs.protocols["december_verify"], {"2026-12-04"})
    same_session = {}
    for day in TEST_DAYS:
        others = set(TEST_DAYS) - {day}
        held_sessions = {trial.session for trial in inputs.trials if trial.day == day}
        train = build_searches(inputs, matrix, bundles,
                               (c for c in source if inputs.trials[c.query].day in others
                                and inputs.trials[c.query].session not in held_sessions),
                               others, held_sessions)
        test = build_searches(inputs, matrix, bundles,
                              (c for c in source if inputs.trials[c.query].day == day),
                              others, held_sessions)
        folds[day] = {}
        for name in bundles:
            folds[day][name] = {}
            for method in METHODS:
                thresholds, calibration = (None, None) if method == "forced_top1" else calibrate(
                    train[name], target, use_margin=method == "similarity_margin")
                outcomes = list(decisions(test[name], thresholds))
                pooled[name][method].extend(outcomes)
                folds[day][name][method] = {
                    "thresholds": thresholds, "calibration": calibration, "test": metrics(outcomes),
                    "searches": [{**asdict(row), "status": status, "confirmed": identity}
                                 for row, status, identity in outcomes],
                }
                if day == "2026-12-04":
                    auxiliary = list(decisions(verify[name], thresholds))
                    same_session.setdefault(name, {})[method] = {
                        "metrics": metrics(auxiliary),
                        "searches": [{**asdict(row), "status": status, "confirmed": identity}
                                     for row, status, identity in auxiliary],
                    }
    return (folds, {name: {method: metrics(rows) for method, rows in items.items()}
                    for name, items in pooled.items()}, same_session)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data", type=Path, default=Path("data"))
    parser.add_argument("--output", type=Path, default=OUTPUT)
    parser.add_argument("--target-fpir", type=float, default=.10,
                        help="Exploratory calibration target, not an operating requirement")
    args = parser.parse_args()
    if not 0 <= args.target_fpir <= 1:
        parser.error("--target-fpir must be between 0 and 1")
    torch.set_num_threads(1)
    inputs = Inputs(args.data.resolve(strict=True))
    bundles = {name: torch.load(CHECKPOINT_DIR / filename, weights_only=True, map_location="cpu")
               for name, filename in (("gallery_bme", "gallery_z_bme.pt"), ("fixed_bme", "fixed_z_bme.pt"))}
    fixed = bundles["fixed_bme"]
    if any(bundle["base_sha256"] != inputs.hashes or bundle["fronts"] != fixed["fronts"]
           for bundle in bundles.values()):
        raise ValueError("Checkpoints disagree on the frozen preprocessing or model weights.")
    matrix = inputs.matrices(states=fixed["fronts"])
    folds, results, verification = evaluate(inputs, matrix, bundles, args.target_fpir)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps({"target_fpir": args.target_fpir, "folds": folds, "results": results,
                                       "december_04_same_session": verification},
                                      ensure_ascii=False, indent=2, allow_nan=False) + "\n", encoding="utf-8")
    print(json.dumps(results))


if __name__ == "__main__":
    main()
