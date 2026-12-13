"""Preprocess and compare finalized raw trials using one split fusion checkpoint."""

import argparse
from dataclasses import dataclass
import json
from pathlib import Path

import numpy as np
import torch

from models_v5.final import MODEL_DIR
from robonose_s3.ensemble import midranks
from robonose_s3.rescnn64 import ResCNN64Predictor, prepare_trial
from scripts.benchmark_baseline_v5 import read_trace
from scripts.benchmark_learned_ensemble import METHODS, SCHEMA, FusionInputs, predict
from scripts.benchmark_robust_ensemble import score_case
from scripts.benchmark_three_model_ensemble import Case


@dataclass(frozen=True)
class Trial:
    id: str
    label: str | None = None


def prepare_comparison(query, gallery, bundle):
    """Load the raw inputs and apply the alignment and feature scalers saved in the bundle."""
    folders = [Path(path).resolve(strict=True) for path in (query, *gallery)]
    if len(folders) < 3:
        raise ValueError("Supply a query and at least two candidate trial folders.")
    encoder = ResCNN64Predictor(MODEL_DIR, list(dict.fromkeys(path.parent for path in folders)))
    trials, traces, warnings = [], [], {}
    seen_ids, seen_hashes = set(), set()
    for folder in folders:
        metadata = json.loads((folder / "metadata.json").read_text(encoding="utf-8-sig"))
        if not isinstance(metadata, dict) or not metadata.get("export_finalized"):
            raise ValueError(f"Trial export is not finalized: {folder}")
        _, info = prepare_trial(folder, baseline_warn=encoder.settings.get("baseline_warn", False),
                                compatibility=encoder.artifact.get("compatibility"))
        uid, digest = info["trial_id"], info["raw_sha256"]
        if uid in seen_ids or digest in seen_hashes:
            raise ValueError(f"Duplicate trial UUID or raw data: {folder}")
        seen_ids.add(uid)
        seen_hashes.add(digest)
        trials.append(Trial(uid))
        traces.append(read_trace(folder))
        warnings[uid] = info["warnings"]
    inputs = FusionInputs(encoder, trials, traces)
    # Match the four distinct artifact filenames and digests across checkout locations.
    expected = bundle["base_sha256"]
    if bundle["schema"] != SCHEMA or len(expected) != len(inputs.hashes) or {
        Path(p).name: h for p, h in expected.items()
    } != {Path(p).name: h for p, h in inputs.hashes.items()}:
        raise ValueError("Fusion checkpoint does not match the installed base artifacts.")
    matrix = inputs.matrices(states=bundle["fronts"])
    return inputs, Case(0, tuple(range(1, len(trials))), "comparison"), matrix, warnings


def compare_trials(checkpoint, query, gallery):
    bundle = torch.load(checkpoint, weights_only=True, map_location="cpu")
    inputs, case, matrix, warnings = prepare_comparison(query, gallery, bundle)
    if "preset" in bundle:
        [(name, (scores, detail))] = score_case(inputs, case, matrix, bundle).items()
    else:
        members = bundle.get("models", {})
        if len(members) != 1 or next(iter(members)) not in METHODS:
            raise ValueError("Select one split ensemble checkpoint.")
        [(name, state)] = members.items()
        scores, detail = predict(name, state, inputs.evidence(case, matrix))
    if not np.isfinite(scores).all():
        raise ValueError("Fusion returned a nonfinite score.")
    ranks = midranks(scores)
    candidates = [inputs.trials[i].id for i in case.gallery]
    order = sorted(range(len(candidates)), key=lambda i: (ranks[i], candidates[i]))
    winner = candidates[order[0]] if ranks[order[0]] == 1 else None
    return {
        "model": name, "query_uuid": inputs.trials[case.query].id, "winner_uuid": winner,
        "state": "RANKED" if winner else "TIED", **detail,
        "ranking": [{"uuid": candidates[i], "score": float(scores[i]), "rank": float(ranks[i])}
                    for i in order],
        "near_exposure_valid": dict(zip((trial.id for trial in inputs.trials),
                                         inputs.near_valid.tolist(), strict=True)),
        "warnings": warnings,
    }


def main(checkpoint):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--query", type=Path, required=True, help="Trial directory with raw.csv and metadata.json")
    parser.add_argument("--gallery", type=Path, nargs="+", required=True, help="Two or more enrolled trial directories")
    args = parser.parse_args()
    torch.set_num_threads(1)
    result = compare_trials(checkpoint, args.query, args.gallery)
    print(json.dumps(result, indent=2))
