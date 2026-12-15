"""Compare multi-reference scoring and an archive-trained logistic verifier."""

import argparse
from dataclasses import replace
import json
from pathlib import Path

import numpy as np
import torch

from models_v5.december import TEST_DAYS
from robonose_s3.open_set import Evidence, identity_evidence
from scripts.benchmark_learned_ensemble import Inputs
from scripts.benchmark_open_set import CHECKPOINT_DIR, build_searches, calibrate, decisions, metrics
from scripts.benchmark_three_model_ensemble import cases


OUTPUT = Path("runtime/ensemble/open_set_december/alternatives.json")


def train_verifier(rows):
    features, targets, weights = [], [], []
    for row in rows:
        for identity, values in row.candidate_features:
            features.append(values)
            targets.append(row.enrolled and identity == row.label)
            weights.append(1 / row.gallery_people)
    if len(set(targets)) != 2:
        raise ValueError("Verifier requires positive and negative examples.")
    x = torch.tensor(features, dtype=torch.float64)
    y = torch.tensor(targets, dtype=x.dtype)
    w = torch.tensor(weights, dtype=x.dtype)
    w /= w.sum()
    center = (x * w[:, None]).sum(0)
    scale = (((x - center).square() * w[:, None]).sum(0)).sqrt().clamp_min(1e-6)
    x = (x - center) / scale
    model = torch.nn.Linear(x.shape[1], 1, dtype=x.dtype)
    torch.nn.init.zeros_(model.weight)
    torch.nn.init.zeros_(model.bias)
    optimizer = torch.optim.LBFGS(model.parameters(), max_iter=80, line_search_fn="strong_wolfe")

    def closure():
        optimizer.zero_grad()
        loss = torch.nn.functional.binary_cross_entropy_with_logits(model(x).flatten(), y, weight=w,
                                                                    reduction="sum")
        loss = loss + .05 * model.weight.square().sum()
        loss.backward()
        return loss

    optimizer.step(closure)
    return {"center": center.tolist(), "scale": scale.tolist(),
            "weight": model.weight.detach()[0].tolist(), "bias": model.bias.item()}


def transforms(row, method, verifier):
    if method == "fixed_max":
        return row
    if method == "fixed_top2_mean":
        return replace(row, evidence=row.reference_mean)
    if method != "logistic":
        return replace(row, evidence=row.extra_evidence.get(method, Evidence(None, None, 1., None)))
    people, x = zip(*row.candidate_features)
    logits = ((np.asarray(x) - verifier["center"]) / verifier["scale"]) @ verifier["weight"] + verifier["bias"]
    # A logit threshold gives the same ordering as sigmoid and avoids implying calibration.
    winner = people.index(row.evidence.proposal) if row.evidence.proposal is not None else None
    return replace(row, evidence=identity_evidence(people, logits, winner))


def run(inputs, matrix, bundles, target, *, extended=False, full=False, experiment=None):
    archive = inputs.train
    archive_days = {inputs.trials[j].day for j in archive}
    source = cases(inputs.trials, archive, archive, "archive", cross_session=True)
    source = [replace(case, gallery=tuple(j for j in case.gallery
                                          if inputs.trials[j].day != inputs.trials[case.query].day))
              for case in source]
    training = build_searches(inputs, matrix, bundles, source, archive_days)
    verifier = train_verifier(training["fixed_bme"])
    methods = ("fixed_max", "fixed_top2_mean", "logistic")
    if full:
        methods = ("forced_top1", "similarity", *methods)
    if extended or full:
        methods += ("v3_only", "v4_only", "f36_only", "cnn_median", "f36_no_a1", "f36_no_bme",
                    "f36_stable", "near_cnn", "votes", "f36_a1_quarter", "f36_no_a1_rerank",
                    "f36_no_a1_and_no_bme", "f36_no_a1_and_near")
    if experiment is not None:
        methods = ("forced_top1", "fixed_max", "f36_no_a1", *experiment.methods)
    folds = {}
    options = {"extended": extended or full, "include_base_models": full}
    if experiment is not None:
        options.update(extended=True, new_scores=experiment.scores)
    verify = build_searches(inputs, matrix, bundles, inputs.protocols["december_verify"], {TEST_DAYS[-1]},
                            **options)
    pooled = {preset: {method: [] for method in methods} for preset in verify}
    december = inputs.protocols["december_cross"]
    for day in TEST_DAYS:
        others = set(TEST_DAYS) - {day}
        held_sessions = {trial.session for trial in inputs.trials if trial.day == day}
        train = build_searches(inputs, matrix, bundles,
                               (c for c in december if inputs.trials[c.query].day in others
                                and inputs.trials[c.query].session not in held_sessions), others, held_sessions,
                               **options)
        test = build_searches(inputs, matrix, bundles,
                              (c for c in december if inputs.trials[c.query].day == day), others, held_sessions,
                              **options)
        folds[day] = {}
        for preset in pooled:
            folds[day][preset] = {}
            for method in methods:
                evidence_method = "fixed_max" if method in ("forced_top1", "similarity") else method
                cutoffs, calibration = (None, None) if method == "forced_top1" else calibrate(
                    [transforms(r, evidence_method, verifier) for r in train[preset]],
                    target, use_margin=method != "similarity")

                def score(rows):
                    return list(decisions([transforms(r, evidence_method, verifier) for r in rows], cutoffs))

                outcomes = score(test[preset])
                pooled[preset][method].extend(outcomes)
                folds[day][preset][method] = {
                    "thresholds": cutoffs, "calibration": calibration, "test": metrics(outcomes),
                    "queries": [{"uuid": r.uuid, "enrolled": r.enrolled, "label": r.label,
                                 "proposal": r.evidence.proposal, "score": r.evidence.proposed_score,
                                 "best_score": r.evidence.best_score, "margin": r.evidence.margin,
                                 "status": status, "confirmed": identity} for r, status, identity in outcomes],
                }
                if day == TEST_DAYS[-1]:
                    folds[day][preset][method]["same_session"] = metrics(score(verify[preset]))
    return {"target_fpir": target, "archive_searches": len(training["fixed_bme"]), "verifier": verifier,
            "folds": folds, "results": {p: {m: metrics(rows) for m, rows in methods.items()}
                                        for p, methods in pooled.items()}}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--target-fpir", type=float, default=.10)
    parser.add_argument("--output", type=Path)
    parser.add_argument("--extended", action="store_true", help="Also test sensor and model evidence ablations")
    parser.add_argument("--full", action="store_true", help="Compare all recorded verifiers and five rankers")
    args = parser.parse_args()
    if not 0 <= args.target_fpir <= 1:
        parser.error("--target-fpir must be between 0 and 1")
    output = args.output or (OUTPUT.with_name(f"full_fpir_{args.target_fpir:g}.json")
                             if args.full else OUTPUT)
    torch.set_num_threads(1)
    inputs = Inputs(Path("data").resolve(strict=True))
    bundles = {name: torch.load(CHECKPOINT_DIR / filename, weights_only=True, map_location="cpu")
               for name, filename in (("gallery_bme", "gallery_z_bme.pt"), ("fixed_bme", "fixed_z_bme.pt"))}
    fixed = bundles["fixed_bme"]
    if any(bundle["base_sha256"] != inputs.hashes or bundle["fronts"] != fixed["fronts"]
           for bundle in bundles.values()):
        raise ValueError("Checkpoints disagree on the frozen preprocessing or model weights.")
    result = run(inputs, inputs.matrices(states=fixed["fronts"]), bundles, args.target_fpir,
                 extended=args.extended, full=args.full)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(result, ensure_ascii=False, indent=2, allow_nan=False) + "\n",
                      encoding="utf-8")
    print(json.dumps({p: {m: [v["correct_known"], v["known"], v["false_accepts"], v["unknown"]]
                          for m, v in methods.items()} for p, methods in result["results"].items()}))


if __name__ == "__main__":
    main()
