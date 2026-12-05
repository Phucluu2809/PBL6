"""Fit and inspect V5 using the V3 signal path and robust baseline correction."""

import argparse
import csv
from dataclasses import replace
import json
from pathlib import Path

import torch

from models_v2.improve import ARCHIVE_NAMES, END, START, TEST_NAMES, Trial, fit, load, ranks, summarize, vectors
from models_v2.learned import GROUPED_CHECKPOINT, checkpoint_hash, load_corrector
from models_v3 import IDENTITY_ARTIFACT
from robonose_s3.rescnn64 import ResCNN64Predictor

from .evaluate_december import write_csv
from .features import phase_trace
from .preprocessing import DEFAULT_CHECKPOINT, PIPELINES, V3_CONTROL, load_selected, transform
from .report import KEYS, UNITS, write_plot


MODEL_DIR = Path("models/rescnn64/20261119_053351_6b8717")
UPGRADED = tuple(name for name in PIPELINES if name.endswith("light3") or name.endswith("light3_gain"))


def read_clean(root, encoder, reader):
    snapshot = json.loads((root / "provenance.json").read_text(encoding="utf-8"))
    trials, seen_ids, seen_hashes = [], set(), set()
    for row in snapshot["retained"]:
        folder = (root / row["copy"]).resolve(strict=True)
        if not folder.is_relative_to(root):
            raise ValueError(f"Manifest points outside data_clean: {folder}")
        metadata = json.loads((folder / "metadata.json").read_text(encoding="utf-8-sig"))
        baseline, exposure, info = reader(folder, encoder)
        trial_id, raw_hash = info["trial_id"], info["raw_sha256"]
        if (trial_id != row["trial_id"] or raw_hash != row["sha256"]["raw.csv"] or trial_id in seen_ids
                or raw_hash in seen_hashes or row["label"] not in encoder.labels):
            raise ValueError(f"Unexpected trial, hash or label in filtered dataset: {folder}")
        seen_ids.add(trial_id)
        seen_hashes.add(raw_hash)
        trials.append(Trial(trial_id, raw_hash, metadata["started_at"][:10], info["session_id"],
                            row["label"], baseline, exposure))
    return trials


def prepare(trials, pipeline):
    return [replace(trial, exposure=pipeline.prepare_exposure(trial.exposure)) for trial in trials]


def score(encoder, queries, gallery, model):
    query_vectors = vectors(encoder, queries, model)
    gallery_vectors = query_vectors if gallery is queries else vectors(encoder, gallery, model)
    return ranks(queries, gallery, query_vectors @ gallery_vectors.T, cross_session=True)


def validate(encoder, trials, pipeline, settings, epochs):
    results = []
    for day in sorted({row.day for row in trials}):
        train = [row for row in trials if row.day != day]
        query = [row for row in trials if row.day == day]
        if not {row.label for row in train}.intersection(row.label for row in query):
            continue
        model = fit(encoder, train, settings, epochs, corrector_type=pipeline.model_factory(),
                    reference_transform=pipeline.reference_transform())
        results.extend(score(encoder, query, train, model))
    return summarize(results)


def describe_trial(folder, encoder, checkpoint, output):
    saved, pipeline, corrector = load_selected(encoder, checkpoint)
    normalized, filtered, adjusted, info = transform(folder, encoder, pipeline, corrector)
    bt, br = phase_trace(folder, "BASELINE")
    et, er = phase_trace(folder, "EXPOSURE")
    bt, et = bt - et[0], et - et[0]
    output.mkdir(parents=True, exist_ok=True)
    image = output / "truoc_sau.png"
    filter_label = "Sau lọc thích nghi" if pipeline.alpha_radius else "Sau lọc V3"
    write_plot(image, f"{saved['selected']} · {info['trial_id'][:8]}", bt, br, et, er, normalized.numpy(),
               {f"{filter_label} / trước MLP": filtered.numpy(), "Sau MLP V5": adjusted.numpy()}, before_label="Trước lọc")
    write_csv(output / "truoc_sau.csv", ("trial_uuid", "channel", "index", "elapsed_s", "raw_exposure", "raw_unit",
              "before_filter", "before_mlp", "after_mlp", "mlp_delta"),
              ((info["trial_id"], key, t, elapsed, er[c, t], UNITS[c], float(normalized[c, t]), float(filtered[c, t]),
                float(adjusted[c, t]), float(adjusted[c, t] - filtered[c, t]))
               for c, key in enumerate(KEYS) for t, elapsed in enumerate(et)))
    return info["trial_id"]


def preview_examples(trials, encoder, pipeline, checkpoint, output):
    previews = []
    for row in trials:
        folder = encoder.resolver.resolve(row.id)
        info = pipeline.reader(folder, encoder)[2]
        previews.append((max(info["baseline_drift_pct"].values()), row.id, row.label, folder))
    previews.sort()
    selected = [("Nền trôi thấp", previews[0], Path("mau_01")), ("Nền trôi cao", previews[-1], Path("."))]
    if len(previews) == 1:
        selected = [("Lượt minh họa", previews[0], Path("."))]
    for title, (drift, trial_id, label, folder), relative in selected:
        describe_trial(folder, encoder, checkpoint, output / relative)
        yield title, drift, trial_id, label, relative


def report(output, source, training, results, selected, holdout, examples):
    lines = ["# RoboNose — Nâng cấp tiền xử lý và MLP V5", "",
             "V5 kế thừa đường xử lý V3: kiểm tra chất lượng, lấy mốc trung vị cuối baseline, trừ nền "
             "(gas dùng log tỷ số), chuẩn hóa theo checkpoint ResCNN64 và lọc nhẹ `[1,6,1]/8` trên exposure. "
             "Giữ hai điểm biên. ResCNN64 đóng băng trong mọi cấu hình.", "",
             "```mermaid", "flowchart LR", '    R["Raw đã qua kiểm tra"] --> B["BASELINE 6 × 60"]',
             '    R --> E["EXPOSURE 6 × 120"]', '    B --> F["36 cửa sổ + 6 Theil–Sen slope + 6 residual MAD"]',
             '    F --> M["MLP 48 → 16 → 12 hoặc 18"]', '    B --> N["Mốc trung vị 30 điểm cuối"]',
             '    N --> S["Trừ nền / log tỷ số + scaler"]', '    E --> S', '    S --> L["Lọc nhẹ V3"]',
             '    L --> C["Cộng bù vào exposure đã lọc"]', '    M --> C',
             '    C --> X["ResCNN64 cố định → embedding 64D"]', "```", "",
             "Bản 12 đầu ra dự đoán offset và slope, có 988 tham số. Bản 18 đầu ra bổ sung gain theo lượt/kênh, "
             "có 1.090 tham số. Gain nằm trong ±10% và tổng chỉnh so với tín hiệu đã lọc bị chặn ở ±0,5. "
             "Lớp ra khởi tạo để mức bù bằng 0.", "",
             f"Đợt chạy dùng **{len(training)} lượt / {len({row.label for row in training})} nhãn** từ `{source}`. "
             "Mỗi fold giữ riêng một ngày và chọn trong các biến thể V5 có lọc V3 theo Macro Recall, rồi MRR. "
             "Đối chứng V3 được fit lại trên cùng các fold. Một số ngày archive đã được dùng học CNN gốc, "
             "nên validation này dùng để chọn bộ hiệu chỉnh.", "",
             "| Cấu hình | Top-1 validation | Macro Recall | MRR | Top-1 hardware khác phiên | MRR hardware |",
             "|---|---:|---:|---:|---:|---:|"]
    for name, metrics in {**results, "v3_checkpoint_cu": None}.items():
        hardware = holdout.get(name)
        validation = (f"{metrics['top1']}/{metrics['queries']} | {metrics['macro_top1']:.2%} | {metrics['mrr']:.4f}"
                      if metrics else "— | — | —")
        test = f"{hardware['top1']}/{hardware['queries']} | {hardware['mrr']:.4f}" if hardware and hardware["queries"] else "— | —"
        lines.append(f"| `{name}` | {validation} | {test} |")
    lines.extend(["", f"Cấu hình chọn theo validation: **`{selected}`**. "
                  "Hardware được chấm sau khi chọn cấu hình và đã từng được dùng để đối chiếu model cũ.", "",
                  "[Checkpoint V5 đã chọn](model_v5.pt) · [Chỉ số và thiết lập chạy](metrics.json)", ""])
    for index, (title, drift, trial_id, label, relative) in enumerate(examples, start=1):
        image = (relative / "truoc_sau.png").as_posix()
        data = (relative / "truoc_sau.csv").as_posix()
        lines.extend([f"## Mẫu {index} — {label}, {title.lower()}", "",
                      f"UUID `{trial_id}`. Độ trôi nền lớn nhất **{drift:.2f}%**.", "",
                      f"![Đồ thị trước và sau MLP của mẫu {index}]({image})", "",
                      "**BME688 Gas ở bốn mốc exposure** · đơn vị chuẩn hóa", "",
                      "| Giây | Trước lọc | Trước MLP (sau lọc V3) | Sau MLP V5 |",
                      "|---:|---:|---:|---:|"])
        with (output / data).open(encoding="utf-8-sig", newline="") as handle:
            for row in csv.DictReader(handle):
                if row["channel"] == "gas_resistance_ohm" and int(row["index"]) in (0, 39, 79, 119):
                    lines.append(f"| {float(row['elapsed_s']):.2f} | {float(row['before_filter']):.5f} | "
                                 f"{float(row['before_mlp']):.5f} | {float(row['after_mlp']):.5f} |")
        lines.extend(["", f"[CSV đầy đủ sáu kênh của mẫu {index}]({data})", "", "---", ""])
    lines.extend(["## Chạy lại", "", "```powershell",
                  "& 'D:/PBL6/.venv/Scripts/python.exe' -B -m models_v5.upgrade train",
                  "```", "", "Khi dùng `train --clean-root data_clean`, checkpoint được xuất sang `bao_cao/upgrade_clean`. "
                  "Lệnh `inspect` nhận đường dẫn thư mục của một lượt đã lưu và `--output` để xuất ảnh và CSV. "
                  "Dùng `--checkpoint` khi xem một checkpoint khác bản archive mặc định.", ""])
    (output / "BAO_CAO_NANG_CAP_MLP_V5.md").write_text("\n".join(lines), encoding="utf-8")


def train(args):
    root = args.data.resolve(strict=True)
    hardware = root / "hardware"
    encoder = ResCNN64Predictor(args.model_dir, [hardware])
    encoder.model.requires_grad_(False).eval()
    old_settings = json.loads(GROUPED_CHECKPOINT.with_name("grouped_training_report.json").read_text(encoding="utf-8"))
    settings, epochs = old_settings["selected_settings"], old_settings["epochs"]
    clean = args.clean_root.resolve(strict=True) if args.clean_root else None
    encoder_hash = checkpoint_hash(encoder.model_dir / "model.pt")
    trials = {}
    for pipeline in PIPELINES.values():
        if pipeline.statistic in trials:
            continue
        if clean:
            trials[pipeline.statistic] = read_clean(clean, encoder, pipeline.reader)
        else:
            items, _ = load(root, ARCHIVE_NAMES, encoder, exclude_root=hardware, date_range=(START, END),
                            input_reader=pipeline.reader)
            trials[pipeline.statistic] = items
    archive = trials[None]
    manifest = [(row.id, row.raw_hash) for row in archive]
    if not manifest or any([(row.id, row.raw_hash) for row in items] != manifest for items in trials.values()):
        raise ValueError("Cần cùng một tập không rỗng cho mọi cấu hình.")
    results = {}
    prepared = {name: prepare(trials[pipeline.statistic], pipeline) for name, pipeline in PIPELINES.items()}
    for name, pipeline in PIPELINES.items():
        metrics = validate(encoder, prepared[name], pipeline, settings, epochs)
        results[name] = metrics
        print(f"{name}: {metrics['top1']}/{metrics['queries']}, MRR={metrics['mrr']}", flush=True)
    if any(not metrics["queries"] for metrics in results.values()):
        raise ValueError("Tập học thiếu truy vấn đánh giá khác ngày và khác phiên.")
    selected = max(UPGRADED, key=lambda name: (results[name]["macro_top1"], results[name]["mrr"]))
    pipeline = PIPELINES[selected]
    chosen = fit(encoder, prepared[selected], settings, epochs, corrector_type=pipeline.model_factory())
    if any(parameter.grad is not None for parameter in encoder.model.parameters()) or encoder_hash != checkpoint_hash(encoder.model_dir / "model.pt"):
        raise RuntimeError("ResCNN64 changed while fitting V5.")
    args.output.mkdir(parents=True, exist_ok=True)
    checkpoint = args.output / "model_v5.pt"
    torch.save({"schema": 1, "selected": selected, "encoder_sha256": encoder_hash,
                "settings_sha256": checkpoint_hash(encoder.model_dir / "model.json"),
                "corrector_options": {key: settings[key] for key in ("gain", "relative_context")},
                "training_trials": manifest, "weights": chosen.state_dict()}, checkpoint)

    references = encoder.references[0] if encoder.references else []
    excluded_ids = {row.id for row in archive} | {row["trial_id"] for row in references}
    excluded_hashes = {row.raw_hash for row in archive} | {row["raw_sha256"] for row in references}
    excluded_sessions = {row.session for row in archive}
    holdout = {}
    examples = []
    for name, candidate in {**PIPELINES, "v3_checkpoint_cu": PIPELINES[V3_CONTROL]}.items():
        items, _ = load(hardware, TEST_NAMES, encoder, input_reader=candidate.reader)
        test = prepare([row for row in items if row.id not in excluded_ids and row.raw_hash not in excluded_hashes
                        and row.session not in excluded_sessions], candidate)
        if not test:
            continue
        if name == selected:
            model = chosen
            examples = list(preview_examples(test, encoder, candidate, checkpoint, args.output))
        elif name == "v3_checkpoint_cu":
            model = load_corrector(encoder, IDENTITY_ARTIFACT)
        else:
            model = fit(encoder, prepared[name], settings, epochs, corrector_type=candidate.model_factory())
        holdout[name] = summarize(score(encoder, test, test, model))
    metrics = {"selected": selected, "training_trials": len(archive), "validation": results, "hardware": holdout,
               "settings": {**settings, "epochs": epochs, "seed": 42}}
    (args.output / "metrics.json").write_text(json.dumps(metrics, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    report(args.output, clean or root, archive, results, selected, holdout, examples)
    print(args.output / "BAO_CAO_NANG_CAP_MLP_V5.md", flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    training = commands.add_parser("train")
    training.add_argument("--data", type=Path, default=Path("data"))
    training.add_argument("--clean-root", type=Path)
    training.add_argument("--model-dir", type=Path, default=MODEL_DIR)
    training.add_argument("--output", type=Path)
    inspect = commands.add_parser("inspect")
    inspect.add_argument("trial_folder", type=Path)
    inspect.add_argument("--model-dir", type=Path, default=MODEL_DIR)
    inspect.add_argument("--checkpoint", type=Path, default=DEFAULT_CHECKPOINT)
    inspect.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    torch.set_num_threads(1)
    if args.command == "train":
        if args.output is None:
            args.output = (DEFAULT_CHECKPOINT.parent.with_name("upgrade_clean") if args.clean_root
                           else DEFAULT_CHECKPOINT.parent)
        train(args)
    else:
        encoder = ResCNN64Predictor(args.model_dir, [args.trial_folder.parent])
        describe_trial(args.trial_folder, encoder, args.checkpoint, args.output)


if __name__ == "__main__":
    main()
