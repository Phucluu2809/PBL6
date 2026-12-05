"""Use, train, or regenerate the report for the single RoboNose V5 model."""

import argparse
from dataclasses import replace
import json
from pathlib import Path

import torch

from models_v2.improve import ARCHIVE_NAMES, END, START, TEST_NAMES, Trial, fit, load, ranks, summarize, vectors
from models_v2.learned import GROUPED_CHECKPOINT, checkpoint_hash
from robonose_s3.rescnn64 import ResCNN64Predictor

from .final_report import export_examples, write_report
from .preprocessing import CORRECTOR, DEFAULT_CHECKPOINT, PIPELINE, inputs, load_corrector, prepare_exposure


MODEL_DIR = Path("models/rescnn64/20261119_053351_6b8717")
OUTPUT = DEFAULT_CHECKPOINT.parent


def clean_trials(root, encoder):
    manifest = json.loads((root / "provenance.json").read_text(encoding="utf-8"))
    trials, seen_ids, seen_hashes = [], set(), set()
    for row in manifest["retained"]:
        folder = (root / row["copy"]).resolve(strict=True)
        if not folder.is_relative_to(root):
            raise ValueError(f"Manifest points outside data_clean: {folder}")
        baseline, exposure, info = inputs(folder, encoder)
        trial_id, digest = info["trial_id"], info["raw_sha256"]
        if (trial_id != row["trial_id"] or digest != row["sha256"]["raw.csv"] or trial_id in seen_ids
                or digest in seen_hashes or row["label"] not in encoder.labels):
            raise ValueError(f"Unexpected trial, hash or label in data_clean: {folder}")
        day = json.loads((folder / "metadata.json").read_text(encoding="utf-8-sig"))["started_at"][:10]
        seen_ids.add(trial_id)
        seen_hashes.add(digest)
        trials.append(Trial(trial_id, digest, day, info["session_id"], row["label"], baseline, exposure))
    return trials


def training_trials(data, encoder, clean_root):
    if clean_root:
        return clean_trials(clean_root.resolve(strict=True), encoder)
    trials, _ = load(data, ARCHIVE_NAMES, encoder, exclude_root=data / "hardware", date_range=(START, END), input_reader=inputs)
    return trials


def hardware_trials(data, encoder, archive):
    references = encoder.references[0] if encoder.references else []
    ids = {row.id for row in archive} | {row["trial_id"] for row in references}
    hashes = {row.raw_hash for row in archive} | {row["raw_sha256"] for row in references}
    sessions = {row.session for row in archive}
    records, _ = load(data / "hardware", TEST_NAMES, encoder, input_reader=inputs)
    return [row for row in records if row.id not in ids and row.raw_hash not in hashes and row.session not in sessions]


def prepare(trials):
    return [replace(row, exposure=prepare_exposure(row.exposure)) for row in trials]


def score(encoder, queries, gallery, model):
    q = vectors(encoder, queries, model)
    g = q if gallery is queries else vectors(encoder, gallery, model)
    return ranks(queries, gallery, q @ g.T, cross_session=True)


def validate(encoder, trials, settings, epochs):
    results = []
    for day in sorted({row.day for row in trials}):
        train = [row for row in trials if row.day != day]
        query = [row for row in trials if row.day == day]
        if {row.label for row in train}.intersection(row.label for row in query):
            model = fit(encoder, train, settings, epochs, corrector_type=CORRECTOR)
            results.extend(score(encoder, query, train, model))
    return summarize(results)


def render_report(output, encoder, test, checkpoint, metrics):
    examples = export_examples(output, encoder, test, checkpoint)
    print(write_report(output, metrics, examples), flush=True)


def regenerate_report(output, encoder, archive, test):
    checkpoint = output / DEFAULT_CHECKPOINT.name
    saved, _ = load_corrector(encoder, checkpoint)
    metrics = json.loads((output / "metrics.json").read_text(encoding="utf-8"))
    if metrics["selected"] != PIPELINE or {(row.id, row.raw_hash) for row in archive} != {tuple(row) for row in saved["training_trials"]}:
        raise ValueError("Training snapshot or metrics differ from the saved V5 checkpoint.")
    render_report(output, encoder, test, checkpoint, metrics)


def train(output, encoder, archive, test, clean_root):
    encoder.model.requires_grad_(False).eval()
    model_hash = checkpoint_hash(encoder.model_dir / "model.pt")
    settings_hash = checkpoint_hash(encoder.model_dir / "model.json")
    v2 = json.loads(GROUPED_CHECKPOINT.with_name("grouped_training_report.json").read_text(encoding="utf-8"))
    settings, epochs = v2["selected_settings"], v2["epochs"]
    prepared = prepare(archive)
    validation = validate(encoder, prepared, settings, epochs)
    if not validation["queries"]:
        raise ValueError("Training data has no eligible cross-day validation queries.")
    model = fit(encoder, prepared, settings, epochs, corrector_type=CORRECTOR)
    queries = prepare(test)
    hardware = summarize(score(encoder, queries, queries, model)) if queries else summarize([])
    if any(p.grad is not None for p in encoder.model.parameters()) or checkpoint_hash(encoder.model_dir / "model.pt") != model_hash:
        raise RuntimeError("ResCNN64 changed during V5 training.")

    output.mkdir(parents=True, exist_ok=True)
    checkpoint = output / DEFAULT_CHECKPOINT.name
    torch.save({"schema": 1, "selected": PIPELINE, "encoder_sha256": model_hash, "settings_sha256": settings_hash,
                "corrector_options": {key: settings[key] for key in ("gain", "relative_context")},
                "training_trials": [(row.id, row.raw_hash) for row in archive], "weights": model.state_dict()}, checkpoint)
    metrics = {"selected": PIPELINE, "training_source": "data_clean" if clean_root else "archive",
               "training_trials": len(archive), "training_labels": len({row.label for row in archive}),
               "settings": {**settings, "epochs": epochs, "seed": 42},
               "validation": {PIPELINE: validation}, "hardware": {PIPELINE: hardware}}
    (output / "metrics.json").write_text(json.dumps(metrics, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    render_report(output, encoder, test, checkpoint, metrics)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data", type=Path, default=Path("data"))
    parser.add_argument("--model-dir", type=Path, default=MODEL_DIR)
    parser.add_argument("--output", type=Path)
    parser.add_argument("--clean-root", type=Path)
    modes = parser.add_mutually_exclusive_group()
    modes.add_argument("--report-only", action="store_true", help="Regenerate the report with the saved checkpoint.")
    modes.add_argument("--inspect", type=Path, metavar="TRIAL_FOLDER", help="Export raw and processed signals for one trial.")
    parser.add_argument("--checkpoint", type=Path, default=DEFAULT_CHECKPOINT, help="Checkpoint for --inspect.")
    args = parser.parse_args()
    torch.set_num_threads(1)
    if args.inspect:
        folder = args.inspect.resolve(strict=True)
        encoder = ResCNN64Predictor(args.model_dir, [folder])
        metadata = json.loads((folder / "metadata.json").read_text(encoding="utf-8-sig"))
        baseline, exposure, info = inputs(folder, encoder)
        trial = Trial(info["trial_id"], info["raw_sha256"], metadata["started_at"][:10], info["session_id"],
                      metadata.get("name") or "Chưa đặt tên", baseline, exposure)
        output = args.output or Path("runtime/v5_inspect")
        export_examples(output, encoder, [trial], args.checkpoint)
        print(output, flush=True)
        return
    data = args.data.resolve(strict=True)
    encoder = ResCNN64Predictor(args.model_dir, [data / "hardware"])
    archive = training_trials(data, encoder, args.clean_root)
    if not archive:
        raise ValueError("Training dataset has no compatible labeled recordings.")
    test = hardware_trials(data, encoder, archive)
    output = args.output or (Path("runtime/v5_clean") if args.clean_root else OUTPUT)
    if args.report_only:
        regenerate_report(output, encoder, archive, test)
    else:
        train(output, encoder, archive, test, args.clean_root)


if __name__ == "__main__":
    main()
