"""Compare same-person pairs across RoboNose V1–V5 without fitting any model."""

from itertools import combinations
from pathlib import Path
from statistics import median

import torch

from models_v2.learned import inputs, load_corrector
from models_v3 import IDENTITY_ARTIFACT
from models_v3.identity import filter_exposure
from models_v4.identity import encode as encode_v4, fuse, load as load_v4
from models_v5.december import TEST_DAYS, evaluate_scores, load_holdout
from models_v5.encoder import load_model, vectors
from models_v5.final import MODEL_DIR, hardware_trials, prepare, training_trials
from models_v5.final_report import write_csv
from robonose_s3.rescnn64 import ResCNN64Predictor


OUTPUT = Path("runtime/doi_sanh_cung_nguoi_v1_v5")
MODELS = ("V1", "V2", "V3", "V4", "V5")


def scores(encoder, trials):
    old = [inputs(encoder.resolver.resolve(row.id), encoder) for row in trials]
    baseline, exposure = (torch.stack(items) for items in zip(*(row[:2] for row in old), strict=True))
    v2 = load_corrector(encoder)
    v3 = load_corrector(encoder, IDENTITY_ARTIFACT)
    v4, corrected, filtered = load_v4(encoder)
    saved, v5 = load_model(encoder)
    smooth = torch.stack([filter_exposure(row, v3.version.removeprefix("v3-smoothed-")) for row in exposure])
    with torch.inference_mode():
        encode = encoder.model.encode
        embeddings = (encode(exposure), encode(v2(baseline, exposure)), encode(v3(baseline, smooth)),
                      fuse(encode_v4(encoder, baseline, exposure, corrected, filtered, v4["smoothing"]), v4["fusion_weights"]),
                      vectors(trials, v5))
        matrices = {key: (value @ value.T).clamp(-1, 1) for key, value in zip(MODELS, embeddings, strict=True)}
    return matrices, v2.version, saved["variant"]


def pair_summary(trials, matrices, lines, title, *, cross_day=False):
    pairs = [(i, j) for i, j in combinations(range(len(trials)), 2)
             if (trials[i].day != trials[j].day if cross_day else trials[i].session != trials[j].session)]
    positive = [(i, j) for i, j in pairs if trials[i].label == trials[j].label]
    negative = [(i, j) for i, j in pairs if trials[i].label != trials[j].label]
    lines.extend(["", f"## {title}", "", f"Có **{len(positive)} cặp cùng người** và **{len(negative)} cặp khác người**.", "",
                  "| Model | Trung vị cùng người | Trung vị khác người | Cùng người ≥0,80 | Khác người ≥0,80 | AUC cặp |",
                  "|---|---:|---:|---:|---:|---:|"])
    for model, matrix in matrices.items():
        a = torch.tensor([float(matrix[i,j]) for i,j in positive])
        b = torch.tensor([float(matrix[i,j]) for i,j in negative])
        d = a[:,None] - b
        auc = ((d > 0).float() + .5 * (d == 0).float()).mean().item()
        lines.append(f"| {model} | {median(a.tolist()):.4f} | {median(b.tolist()):.4f} | {(a >= .8).sum()}/{len(a)} | "
                     f"{(b >= .8).sum()}/{len(b)} | {auc:.4f} |")


def main():
    torch.set_num_threads(1)
    data = Path("data").resolve()
    encoder = ResCNN64Predictor(MODEL_DIR, [data / "hardware", *(data / day for day in TEST_DAYS)])
    archive = training_trials(data, encoder, None)
    records, excluded = load_holdout(data, encoder, archive)
    december = [row.trial for row in records]
    november = prepare(hardware_trials(data, encoder, archive))
    matrices, v2, v5 = scores(encoder, december)
    nov_scores, _, _ = scores(encoder, november)
    names = {t.id: encoder.resolver.resolve(t.id).name for t in (*december, *november)}
    OUTPUT.mkdir(parents=True, exist_ok=True)
    write_csv(OUTPUT / "cap_mau_v1_v5.csv", ("split", "uuid_a", "name_a", "label_a", "day_a", "uuid_b", "name_b", "label_b",
              "day_b", "same_person", "same_session", *MODELS),
              ((label, a.id, names[a.id], a.label, a.day, b.id, names[b.id], b.label, b.day, a.label == b.label,
                a.session == b.session, *(f"{matrix[i,j]:.8f}" for matrix in models.values()))
               for label, trials, models in (("december", december, matrices), ("november", november, nov_scores))
               for i,j in combinations(range(len(trials)), 2) for a,b in [(trials[i],trials[j])]))
    lines = ["# V1–V5 — Hai lượt lấy mùi của cùng một người", "",
             f"Đo trên **{len(december)} lượt người ngày 1–4/12** và **{len(november)} lượt hardware tháng 11**. "
             f"Loại {len(excluded)} lượt trước khi chấm tháng 12, gồm đối chứng không khí và lượt lỗi hoặc chưa chốt. "
             "Mỗi cặp dùng cùng UUID ở cả năm model. Báo cáo kiểm tra hai lượt đo mang cùng nhãn người.", "",
             f"V1 dùng ResCNN64 gốc của web, V2 dùng `{v2}`, V3 dùng checkpoint làm mịn, V4 dùng ba nhánh fusion, "
             f"V5 dùng `{v5}`. Điểm 0,80 chỉ dùng để đếm cặp. AUC là xác suất xếp một cặp cùng người trên một cặp khác người, "
             "tính nửa điểm khi hòa. Nhiều cặp dùng chung lượt đo.", "", "[CSV đầy đủ từng cặp và năm điểm](cap_mau_v1_v5.csv)"]
    pair_summary(december, matrices, lines, "Tháng 12 · khác phiên")
    pair_summary(december, matrices, lines, "Tháng 12 · khác ngày", cross_day=True)
    pair_summary(november, nov_scores, lines, "Tháng 11 · khác phiên")
    lines.extend(["", "## Đăng ký và xác minh ngày 4/12", "",
                  "Mỗi lượt xác minh xếp hạng ba mẫu đăng ký của Dương, Phúc và Tài. Bảng điểm cùng người lấy đúng cặp đăng ký và xác minh.", "",
                  "| Người | Lượt xác minh | V1 | V2 | V3 | V4 | V5 |", "|---|---|---:|---:|---:|---:|---:|"])
    for i, record in enumerate(records):
        if record.role != "verification":
            continue
        j = next(j for j, row in enumerate(records) if row.role == "registration" and row.trial.label == record.trial.label)
        lines.append(f"| {record.trial.label} | `{record.trial.id[:8]}` | " + " | ".join(f"{m[i,j]:.4f}" for m in matrices.values()) + " |")
    lines.extend(["", "| Model | Top-1 khác phiên tháng 12 | Top-1 xác minh ngày 4/12 |", "|---|---:|---:|"])
    for model, matrix in matrices.items():
        result = evaluate_scores(records, matrix.tolist())
        a,b = (result[key] for key in ("cross_session", "verification"))
        lines.append(f"| {model} | {a['top1']}/{a['queries']} | {b['top1']}/{b['queries']} |")
    path = OUTPUT / "BAO_CAO_CAP_CUNG_NGUOI_V1_V5.md"
    path.write_text("\n".join((*lines,"")), encoding="utf-8")
    print(path, flush=True)


if __name__ == "__main__":
    main()
