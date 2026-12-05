"""Evaluate frozen RoboNose pipelines on the recorded 1–4 December trials."""

import argparse
from collections import Counter
import csv
from dataclasses import dataclass
import json
from pathlib import Path
import re
from statistics import mean

import torch

from models_v2.improve import ARCHIVE_NAMES
from models_v2.learned import checkpoint_hash, inputs, load_corrector
from models_v3 import IDENTITY_ARTIFACT as V3_ARTIFACT
from models_v3.identity import filter_exposure
from models_v4.identity import fuse, load as load_v4
from robonose_s3.rescnn64 import ResCNN64Predictor

from .features import CORRECTOR, baseline_features, phase_trace
from .report import KEYS, UNITS, write_plot


DAYS = tuple(f"2026-12-{day:02d}" for day in range(1, 5))
METHODS = ("ResCNN64 gốc", "V3", "V4", "V5 mean", "V5 median")
PLOT_METHODS = ("V4 · MLP", "V4 · Mịn + MLP", "V5 mean", "V5 median")
LABELS = {**ARCHIVE_NAMES, "anh_phongtai": "Anh", "huy_phongtai": "Huy"}
REGISTRATION_LABELS = {"duong": "Dương", "phuc": "Phúc", "tai": "Tài"}


@dataclass
class Recording:
    day: str
    name: str
    label: str
    role: str
    folder: Path
    baseline: torch.Tensor
    exposure: torch.Tensor
    info: dict


def load_recordings(roots, encoder, v5_checkpoint):
    references = encoder.references[0] if encoder.references else []
    seen_ids = {row["trial_id"] for row in references}
    seen_hashes = {row["raw_sha256"] for row in references}
    for trial_id, raw_hash in v5_checkpoint["training_trials"]:
        seen_ids.add(trial_id)
        seen_hashes.add(raw_hash)
    accepted, excluded = [], []
    for root in roots:
        for path in sorted(root.rglob("trials/*/metadata.json")):
            metadata = json.loads(path.read_text(encoding="utf-8-sig"))
            name = metadata.get("name") or ""
            trial_id = metadata["trial_id"]
            key = name.strip().casefold()
            match = re.fullmatch(r"(duong|phuc|tai)_(dangky|xacminh)_\d+", key)
            label, role = (REGISTRATION_LABELS[match[1]], match[2]) if match else (LABELS.get(key), "ordinary")
            try:
                if metadata.get("mode") != "HARDWARE" or metadata.get("status") != "COMPLETE":
                    raise ValueError(f"Trạng thái {metadata.get('mode')}/{metadata.get('status')}")
                if not metadata.get("export_finalized"):
                    raise ValueError("Bản xuất chưa chốt")
                if label is None:
                    raise ValueError("Mẫu không khí" if key == "kk_phongtai" else "Chưa ánh xạ nhãn người")
                baseline, exposure, info = inputs(path.parent, encoder)
                if trial_id in seen_ids or info["raw_sha256"] in seen_hashes:
                    raise ValueError("Trùng UUID hoặc hash với lượt đã xét, train V5 hoặc kho CNN")
                seen_ids.add(trial_id)
                seen_hashes.add(info["raw_sha256"])
                accepted.append(Recording(root.name, name, label, role, path.parent, baseline, exposure, info))
            except (OSError, ValueError, KeyError, csv.Error) as error:
                excluded.append((root.name, name, trial_id, str(error)))
    return accepted, excluded


def load_v5(path, encoder):
    state = torch.load(path, weights_only=True, map_location="cpu")
    if state["schema"] != 1 or any(state[key] != checkpoint_hash(encoder.model_dir / name)
                                   for name, key in (("model.pt", "encoder_sha256"), ("model.json", "settings_sha256"))):
        raise ValueError("Checkpoint V5 không khớp ResCNN64.")
    models = {}
    for method in ("mean", "median"):
        model = CORRECTOR(**state["corrector_options"])
        model.load_state_dict(state["weights"][method], strict=True)
        models[method] = model.eval()
    return state, models


def infer(encoder, records, v3, v4, v5):
    saved, corrected, filtered = v4
    x = torch.stack([row.exposure for row in records])
    b = torch.stack([row.baseline for row in records])
    traces = [phase_trace(row.folder, "BASELINE") for row in records]

    def smoothed(method):
        return torch.stack([filter_exposure(item, method) for item in x])

    with torch.inference_mode():
        b4 = corrected(b, x)
        c4 = filtered(b, smoothed(saved["smoothing"]))
        x5 = [model(torch.stack([baseline_features(*trace, stat) for trace in traces]), x)
              for stat, model in v5.items()]
        encode = encoder.model.encode
        base = encode(x)
        v3_embedding = encode(v3(b, smoothed(v3.version.removeprefix("v3-smoothed-"))))
        v4_embedding = fuse((base, encode(b4), encode(c4)), saved["fusion_weights"])
        vectors = dict(zip(METHODS, (base, v3_embedding, v4_embedding, *map(encode, x5)), strict=True))
    return vectors, dict(zip(PLOT_METHODS, (b4, c4, *x5), strict=True))


def evaluate(records, vectors):
    results, unscored = [], []
    gallery = [i for i, record in enumerate(records) if record.role == "dangky"]
    for i, query in enumerate(records):
        if query.role == "dangky":
            continue
        if query.role == "xacminh":
            protocol = "dang_ky_xac_minh"
            candidates = gallery
        else:
            protocol = "khac_phien"
            candidates = [j for j, item in enumerate(records) if item.role in {"ordinary", "dangky"}
                          and item.info["session_id"] != query.info["session_id"]]
        labels = {records[j].label for j in candidates}
        if query.label not in labels or len(labels) < 2:
            unscored.append((query.day, query.name, query.info["trial_id"], "Thiếu ứng viên cùng nhãn hoặc nhóm đối chứng"))
            continue
        for method, vector in vectors.items():
            scores = (vector[candidates] @ vector[i]).tolist()
            ranking = sorted(zip(candidates, scores, strict=True),
                             key=lambda item: (-item[1], records[item[0]].info["trial_id"]))
            best, cosine = ranking[0]
            rank = next(k for k, (j, _) in enumerate(ranking, 1) if records[j].label == query.label)
            results.append((protocol, query.day, query.name, query.info["trial_id"], query.label, method,
                            records[best].label, records[best].info["trial_id"], cosine, rank, len(candidates)))
    return results, unscored


def write_csv(path, header, rows):
    with path.open("w", encoding="utf-8-sig", newline="") as handle:
        writer = csv.writer(handle)
        writer.writerow(header)
        writer.writerows(rows)


def export(output, records, traces, results, excluded, unscored):
    write_csv(output / "ket_qua_tung_luot.csv", ("protocol", "date", "name", "trial_uuid", "label", "model",
              "top1_label", "top1_uuid", "top1_cosine", "first_correct_rank", "gallery_size"), results)
    write_csv(output / "luot_khong_cham.csv", ("date", "name", "trial_uuid", "reason"), excluded + unscored)
    lines = [
        "# Test RoboNose trên dữ liệu 1–4/12/2026", "",
        "Test offline với checkpoint đã lưu. V4 là mốc cũ có Top-1 validation cao nhất (54/76). "
        "V3 là mốc cũ có MRR hardware cao nhất. V5 mean và median dùng cùng ResCNN64 đóng băng. "
        "Mỗi model chấm cùng truy vấn và danh sách ứng viên trong từng giao thức.", "",
        f"Có **{len(records)} lượt người đủ điều kiện**, {len(excluded)} lượt loại trước suy luận "
        f"và {len(unscored)} lượt hợp lệ nhưng thiếu điều kiện đối sánh.", "",
        "## Kết quả Top-1", "",
        "**Khác phiên.** Mỗi lượt thông thường đối sánh với các lượt thông thường và các mẫu đăng ký khác phiên trong bốn ngày. "
        "Nhãn lấy theo tên lượt. Truy vấn cần có ứng viên cùng người và ít nhất một nhãn khác. "
        "Điểm là xếp hạng cosine, chưa áp ngưỡng xác nhận danh tính.", "",
        "| Ngày | " + " | ".join(METHODS) + " |", "|---|" + "---:|" * len(METHODS),
    ]
    for day in (*DAYS, None):
        values = []
        for method in METHODS:
            ranks = [row[9] for row in results if row[0] == "khac_phien" and row[5] == method and (day is None or row[1] == day)]
            values.append(f"{ranks.count(1)}/{len(ranks)}" if ranks else "—")
        lines.append(f"| {day or 'Tổng'} | " + " | ".join(values) + " |")
    lines.extend(["", "**Đăng ký–xác minh 4/12.** Chấm các lượt `xacminh` với ba lượt `dangky` cùng phiên ngày 4/12. "
                  "Đây là phép xếp hạng trong kịch bản đăng ký, báo riêng với kết quả khác phiên.", "",
                  "| Model | Top-1 khác phiên | MRR khác phiên | Top-1 đăng ký–xác minh |",
                  "|---|---:|---:|---:|"])
    for method in METHODS:
        across = [row[9] for row in results if row[0] == "khac_phien" and row[5] == method]
        verification = [row[9] for row in results if row[0] == "dang_ky_xac_minh" and row[5] == method]
        mrr = f"{mean(1 / rank for rank in across):.4f}" if across else "—"
        lines.append(f"| {method} | {across.count(1)}/{len(across)} | {mrr} | {verification.count(1)}/{len(verification)} |")
    lines.extend(["", "[Kết quả từng lượt](ket_qua_tung_luot.csv) · [Các lượt không chấm và lý do](luot_khong_cham.csv)", "",
                  "## Ảnh trước và sau tiền xử lý", "",
                  "Mỗi ngày chọn lượt người có drift nền lớn nhất trong các lượt đủ điều kiện. "
                  "Cột trái vẽ raw theo pha. Cột giữa chồng exposure chuẩn hóa trước MLP và các tensor sau MLP. "
                  "Cột phải là hiệu `sau − trước` trên cùng trục thời gian. "
                  "V4 kết hợp điểm cosine của ba nhánh, vì vậy hình hiển thị riêng hai tensor có MLP của V4.", "",
                  "[CSV trước và sau tiền xử lý của các lượt trong hình](tin_hieu_truoc_sau.csv)", ""])
    signals = []
    for day in DAYS:
        def drift(index):
            return max(records[index].info["baseline_drift_pct"].values())

        index = max((i for i, row in enumerate(records) if row.day == day), key=drift)
        record = records[index]
        uuid = record.info["trial_id"]
        baseline_time, baseline_raw = phase_trace(record.folder, "BASELINE")
        exposure_time, exposure_raw = phase_trace(record.folder, "EXPOSURE")
        baseline_time, exposure_time = baseline_time - exposure_time[0], exposure_time - exposure_time[0]
        before = record.exposure.numpy()
        after = {method: batch[index].numpy() for method, batch in traces.items()}
        png = f"{day}_{uuid[:8]}.png"
        write_plot(output / png, f"{day} · {record.label} · {uuid[:8]}", baseline_time, baseline_raw,
                   exposure_time, exposure_raw, before, after)
        for channel, key in enumerate(KEYS):
            for t, elapsed in enumerate(exposure_time):
                signals.append((day, uuid, key, t, elapsed, exposure_raw[channel, t], UNITS[channel],
                                before[channel, t], *(array[channel, t] for array in after.values())))
        lines.extend([f"### {day} · {record.label}", "", f"Lượt `{uuid}`, drift nền lớn nhất **{drift(index):.2f}%**.",
                      "", f"![Raw và tín hiệu trước/sau MLP ngày {day}]({png})", ""])
    write_csv(output / "tin_hieu_truoc_sau.csv", ("date", "trial_uuid", "channel", "exposure_index", "elapsed_s",
              "exposure_raw", "raw_unit", "x_before_mlp", "x_after_v4_corrected", "x_after_v4_smoothed_corrected",
              "x_after_v5_mean", "x_after_v5_median"), signals)
    lines.extend(["## Chạy lại", "", "```powershell",
                  "& 'D:/PBL6/.venv/Scripts/python.exe' -B -m models_v5.evaluate_december", "```", ""])
    path = output / "BAO_CAO_TEST_01_04_12.md"
    path.write_text("\n".join(lines), encoding="utf-8")
    return path


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data", type=Path, default=Path("data"))
    parser.add_argument("--model-dir", type=Path, default=Path("models/rescnn64/20261119_053351_6b8717"))
    parser.add_argument("--checkpoint", type=Path, default=Path("models_v5/bao_cao/baseline_corrector_v5.pt"))
    parser.add_argument("--output", type=Path, default=Path("models_v5/bao_cao/test_01_04_12"))
    args = parser.parse_args()
    torch.set_num_threads(1)
    roots = [(args.data / day).resolve(strict=True) for day in DAYS]
    encoder = ResCNN64Predictor(args.model_dir, roots)
    state, v5 = load_v5(args.checkpoint, encoder)
    records, excluded = load_recordings(roots, encoder, state)
    counts = Counter(row.day for row in records)
    if any(not counts[day] for day in DAYS):
        raise ValueError(f"Need at least one compatible human recording per day; found {dict(counts)}.")
    vectors, traces = infer(encoder, records, load_corrector(encoder, V3_ARTIFACT), load_v4(encoder), v5)
    results, unscored = evaluate(records, vectors)
    args.output.mkdir(parents=True, exist_ok=True)
    print(export(args.output, records, traces, results, excluded, unscored))


if __name__ == "__main__":
    main()
