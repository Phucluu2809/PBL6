"""Train and export the final V5 preprocessing pipeline and its signal report."""

import argparse
import json
from pathlib import Path

import torch

from models_v2.improve import ARCHIVE_NAMES, END, START, TEST_NAMES, fit, load, summarize
from models_v2.learned import GROUPED_CHECKPOINT, checkpoint_hash, load_corrector
from models_v3 import IDENTITY_ARTIFACT
from robonose_s3.rescnn64 import ResCNN64Predictor

from .final_report import export_examples, write_report
from .preprocessing import FINAL_PIPELINES, PIPELINES, V3_CONTROL, load_selected
from .upgrade import MODEL_DIR, prepare, score, validate


OUTPUT = Path(__file__).parent / "bao_cao" / "final"


def hardware_trials(hardware, encoder, archive, reader):
    references = encoder.references[0] if encoder.references else []
    ids = {row.id for row in archive} | {row["trial_id"] for row in references}
    hashes = {row.raw_hash for row in archive} | {row["raw_sha256"] for row in references}
    sessions = {row.session for row in archive}
    records, _ = load(hardware, TEST_NAMES, encoder, input_reader=reader)
    trials = [row for row in records if row.id not in ids and row.raw_hash not in hashes and row.session not in sessions]
    if not trials:
        raise ValueError("Hardware has no compatible independent recordings for figures.")
    return trials


def render_report(output, encoder, test, checkpoint, metrics):
    examples = export_examples(output, encoder, test, checkpoint)
    print(write_report(output, metrics, examples), flush=True)


def regenerate_report(data, model_dir, output):
    data = data.resolve(strict=True)
    hardware = data / "hardware"
    encoder = ResCNN64Predictor(model_dir, [hardware])
    checkpoint = output / "model_v5_final.pt"
    saved, pipeline, _ = load_selected(encoder, checkpoint)
    metrics = json.loads((output / "metrics.json").read_text(encoding="utf-8"))
    if saved["selected"] != metrics["selected"]:
        raise ValueError("Saved metrics and V5 checkpoint use different configurations.")
    archive, _ = load(data, ARCHIVE_NAMES, encoder, exclude_root=hardware, date_range=(START, END),
                      input_reader=pipeline.reader)
    if {(row.id, row.raw_hash) for row in archive} != {tuple(row) for row in saved["training_trials"]}:
        raise ValueError("Training snapshot differs from the saved V5 checkpoint.")
    test = hardware_trials(hardware, encoder, archive, pipeline.reader)
    render_report(output, encoder, test, checkpoint, metrics)


def run(data, model_dir, output):
    data = data.resolve(strict=True)
    hardware = data / "hardware"
    encoder = ResCNN64Predictor(model_dir, [hardware])
    encoder.model.requires_grad_(False).eval()
    model_hash = checkpoint_hash(encoder.model_dir / "model.pt")
    settings_hash = checkpoint_hash(encoder.model_dir / "model.json")
    report_v2 = json.loads(GROUPED_CHECKPOINT.with_name("grouped_training_report.json").read_text(encoding="utf-8"))
    settings, epochs = report_v2["selected_settings"], report_v2["epochs"]
    reader = FINAL_PIPELINES["v5_median_light3"].reader
    archive, _ = load(data, ARCHIVE_NAMES, encoder, exclude_root=hardware, date_range=(START, END), input_reader=reader)
    if not archive:
        raise ValueError("Archive has no compatible labeled recordings.")

    validation, fitted = {}, {}
    for name, pipeline in FINAL_PIPELINES.items():
        trials = prepare(archive, pipeline)
        metrics = validate(encoder, trials, pipeline, settings, epochs)
        if not metrics["queries"]:
            raise ValueError("Archive has no eligible validation queries.")
        validation[name] = metrics
        print(f"{name}: {metrics['top1']}/{metrics['queries']}; MRR={metrics['mrr']}", flush=True)
        fitted[name] = fit(encoder, trials, settings, epochs, corrector_type=pipeline.model_factory(),
                           reference_transform=pipeline.reference_transform())
    selected = max(validation, key=lambda name: (validation[name]["macro_top1"], validation[name]["mrr"]))
    adaptive_names = [name for name, pipeline in FINAL_PIPELINES.items() if pipeline.alpha_radius]
    adaptive_candidate = max(adaptive_names, key=lambda name: (validation[name]["macro_top1"], validation[name]["mrr"]))

    test = hardware_trials(hardware, encoder, archive, reader)
    hardware_metrics = {}
    for name, pipeline in FINAL_PIPELINES.items():
        queries = prepare(test, pipeline)
        hardware_metrics[name] = summarize(score(encoder, queries, queries, fitted[name]))
    v3_path = PIPELINES[V3_CONTROL]
    v3_test, _ = load(hardware, TEST_NAMES, encoder, input_reader=v3_path.reader)
    v3_by_id = {row.id: row for row in v3_test}
    v3_test = prepare([v3_by_id[row.id] for row in test], v3_path)
    hardware_metrics["v3_checkpoint_cu"] = summarize(score(encoder, v3_test, v3_test, load_corrector(encoder, IDENTITY_ARTIFACT)))
    if any(p.grad is not None for p in encoder.model.parameters()) or checkpoint_hash(encoder.model_dir / "model.pt") != model_hash:
        raise RuntimeError("ResCNN64 changed during V5 training.")

    output.mkdir(parents=True, exist_ok=True)
    checkpoint = output / "model_v5_final.pt"
    artifact = {
        "schema": 1, "encoder_sha256": model_hash, "settings_sha256": settings_hash,
        "corrector_options": {key: settings[key] for key in ("gain", "relative_context")},
        "training_trials": [(row.id, row.raw_hash) for row in archive],
    }
    torch.save({**artifact, "selected": selected, "weights": fitted[selected].state_dict()}, checkpoint)
    torch.save({**artifact, "selected": adaptive_candidate, "weights": fitted[adaptive_candidate].state_dict()},
               output / "model_v5_adaptive.pt")
    metrics = {"selected": selected, "adaptive_candidate": adaptive_candidate,
               "training_trials": len(archive), "training_labels": len({row.label for row in archive}),
               "settings": {**settings, "epochs": epochs, "seed": 42}, "validation": validation, "hardware": hardware_metrics}
    (output / "metrics.json").write_text(json.dumps(metrics, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    render_report(output, encoder, test, checkpoint, metrics)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data", type=Path, default=Path("data"))
    parser.add_argument("--model-dir", type=Path, default=MODEL_DIR)
    parser.add_argument("--output", type=Path, default=OUTPUT)
    parser.add_argument("--report-only", action="store_true", help="Regenerate figures using the saved V5 checkpoint.")
    args = parser.parse_args()
    torch.set_num_threads(1)
    if args.report_only:
        regenerate_report(args.data, args.model_dir, args.output)
    else:
        run(args.data, args.model_dir, args.output)


if __name__ == "__main__":
    main()
