"""Train the first V5 correctors and export a signal report without ranking identities."""

import argparse
from functools import partial
import json
from pathlib import Path

import torch

from models_v2.improve import ARCHIVE_NAMES, END, START, TEST_NAMES, fit, load
from models_v2.learned import GROUPED_CHECKPOINT, checkpoint_hash, inputs as v2_inputs, load_corrector
from robonose_s3.rescnn64 import ResCNN64Predictor

from .features import CORRECTOR, WINDOW_STATISTICS, inputs
from .report import export_report


def select_examples(hardware, encoder, archive):
    candidates, _ = load(hardware, TEST_NAMES, encoder)
    references = encoder.references[0] if encoder.references else []
    excluded_ids = {row.id for row in archive} | {row["trial_id"] for row in references}
    excluded_hashes = {row.raw_hash for row in archive} | {row["raw_sha256"] for row in references}
    excluded_sessions = {row.session for row in archive}
    examples = []
    for trial in candidates:
        if trial.id in excluded_ids or trial.raw_hash in excluded_hashes or trial.session in excluded_sessions:
            continue
        folder = encoder.resolver.resolve(trial.id)
        features, before, info = v2_inputs(folder, encoder)
        drift = max(info["baseline_drift_pct"].values())
        examples.append((drift, trial.id, trial.label, folder, features, before, info))
    if len(examples) < 2:
        raise ValueError("Need at least two eligible hardware recordings for the signal report.")
    examples.sort(key=lambda item: item[:2])
    chosen = [("Độ trôi thấp trong tập minh họa", examples[0]),
              ("Độ trôi cao trong tập minh họa", examples[-1])]
    tai = [item for item in examples[1:-1] if item[2] == "Tài"]
    if tai and all(item[2] != "Tài" for _, item in chosen):
        chosen.append(("Lượt của Tài", tai[len(tai) // 2]))
    return chosen, len(examples)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data", type=Path, default=Path("data"))
    parser.add_argument("--model-dir", type=Path, default=Path("models/rescnn64/20261119_053351_6b8717"))
    parser.add_argument("--output", type=Path, default=Path(__file__).parent / "bao_cao")
    args = parser.parse_args()
    torch.set_num_threads(1)
    root = args.data.resolve(strict=True)
    hardware = root / "hardware"
    encoder = ResCNN64Predictor(args.model_dir, [hardware])
    encoder.model.requires_grad_(False).eval()
    encoder_path = encoder.model_dir / "model.pt"
    encoder_hash = checkpoint_hash(encoder_path)
    v2_settings = json.loads(GROUPED_CHECKPOINT.with_name("grouped_training_report.json").read_text(encoding="utf-8"))
    option, epochs = v2_settings["selected_settings"], v2_settings["epochs"]
    models = {}
    archive = None
    for statistic in WINDOW_STATISTICS:
        trials, excluded = load(root, ARCHIVE_NAMES, encoder, exclude_root=hardware, date_range=(START, END),
                                input_reader=partial(inputs, window_statistic=statistic))
        manifest = [(row.id, row.raw_hash) for row in trials]
        if not trials or (archive is not None and manifest != [(row.id, row.raw_hash) for row in archive]):
            raise ValueError("Mean and median must use the same non-empty training snapshot.")
        archive = trials
        print(f"Training V5-{statistic}: {len(trials)} trials, {len(excluded)} excluded, {epochs} epochs", flush=True)
        models[statistic] = fit(encoder, trials, option, epochs, corrector_type=CORRECTOR)
    if any(parameter.grad is not None for parameter in encoder.model.parameters()) or checkpoint_hash(encoder_path) != encoder_hash:
        raise RuntimeError("ResCNN64 changed while fitting the correctors.")
    v2 = load_corrector(encoder, GROUPED_CHECKPOINT)
    cases, candidate_count = select_examples(hardware, encoder, archive)
    args.output.mkdir(parents=True, exist_ok=True)
    torch.save({
        "schema": 1, "encoder_sha256": encoder_hash,
        "settings_sha256": checkpoint_hash(encoder.model_dir / "model.json"),
        "corrector_options": {key: option[key] for key in ("gain", "relative_context")},
        "training_settings": {**option, "epochs": epochs, "seed": 42},
        "training_trials": manifest,
        "weights": {key: model.state_dict() for key, model in models.items()},
    }, args.output / "baseline_corrector_v5.pt")
    print(export_report(args.output, v2, models, cases, candidate_count, archive, epochs,
                        v2_settings["training_trials"]), flush=True)


if __name__ == "__main__":
    main()
