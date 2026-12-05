"""Audit all pairs in the December recordings with the web's default ResCNN64."""

import argparse
from collections import Counter
import csv
from dataclasses import dataclass
from itertools import combinations, combinations_with_replacement
import json
from pathlib import Path

import torch

from robonose_s3.rescnn64 import ResCNN64Predictor, prepare_trial
from scripts.clean_with_v3 import original_label


DAYS = tuple(f"2026-12-{day:02d}" for day in range(1, 5))
THRESHOLD = .8
AIR = "Không khí"
OUTPUT = Path("runtime/doi_sanh_cheo_01_04_12_v1")


@dataclass(frozen=True)
class Sample:
    id: str
    label: str
    name: str
    day: str
    session: str
    started_at: str
    vector: torch.Tensor


def load_samples(data, encoder):
    samples, excluded = [], []
    ids, hashes = set(), set()
    for day in DAYS:
        directory = (data / day).resolve(strict=True)
        for path in sorted(directory.rglob("trials/*/metadata.json")):
            metadata = json.loads(path.read_text(encoding="utf-8-sig"))
            name = metadata.get("name") or ""
            key = name.strip().casefold()
            label = AIR if key == "kk_phongtai" else original_label(name)
            try:
                if metadata.get("mode") != "HARDWARE" or metadata.get("status") != "COMPLETE":
                    raise ValueError(f"Trạng thái {metadata.get('mode')}/{metadata.get('status')}")
                if not metadata.get("export_finalized"):
                    raise ValueError("Bản xuất chưa chốt")
                if not label:
                    raise ValueError("Chưa có nhãn dùng để đối chiếu")
                if metadata["started_at"][:10] != day:
                    raise ValueError("Ngày metadata khác thư mục")
                exposure, info = prepare_trial(path.parent, baseline_warn=encoder.settings.get("baseline_warn", False),
                                               compatibility=encoder.artifact.get("compatibility"))
                trial_id, raw_hash = info["trial_id"], info["raw_sha256"]
                if trial_id in ids or raw_hash in hashes:
                    raise ValueError("Trùng UUID hoặc hash")
            except (OSError, ValueError, KeyError, csv.Error) as error:
                excluded.append((day, name, metadata.get("trial_id"), str(error)))
                continue
            ids.add(trial_id)
            hashes.add(raw_hash)
            samples.append(Sample(trial_id, label, name, day, info["session_id"], metadata["started_at"],
                                  encoder.encode_tensor(exposure)[0]))
    return sorted(samples, key=lambda row: (row.started_at, row.id)), excluded


def grouped_references(indices, scores):
    representatives, assignments = [], {}
    for index in indices:
        compatible = [rep for rep in representatives if scores[index, rep] > THRESHOLD]
        if compatible:
            assignments[index] = max(compatible, key=lambda rep: float(scores[index, rep]))
        else:
            representatives.append(index)
            assignments[index] = index
    return representatives, assignments


def compare_sample(index, samples, scores, split):
    query = samples[index]
    pool = [j for j, row in enumerate(samples) if (row.label == AIR) == (query.label == AIR)
            and getattr(row, split) != getattr(query, split)]
    positive = [j for j in pool if samples[j].label == query.label]
    negative = [j for j in pool if samples[j].label != query.label]
    same = max(positive, key=lambda j: float(scores[index, j]), default=None)
    other = max(negative, key=lambda j: float(scores[index, j]), default=None)
    margin = float(scores[index, same] - scores[index, other]) if same is not None and other is not None else None
    return same, other, margin


def score_field(index, match, scores):
    return f"{sample_code(match)} · {scores[index, match]:.4f}" if match is not None else "—"


def sample_code(index):
    return f"M{index + 1:02d}"


def pair_counts(pairs, samples, scores):
    counts = Counter()
    for i, j in pairs:
        scope = "control" if AIR in (samples[i].label, samples[j].label) else (
            "same" if samples[i].label == samples[j].label else "different")
        counts[scope] += 1
        if scores[i, j] > THRESHOLD:
            counts[scope + "_high"] += 1
    return counts


def export(output, samples, excluded, scores, artifact):
    output.mkdir(parents=True, exist_ok=True)
    pairs = list(combinations(range(len(samples)), 2))
    groups = {label: [i for i, sample in enumerate(samples) if sample.label == label]
              for label in sorted({sample.label for sample in samples})}
    summaries = {label: grouped_references(indices, scores) for label, indices in groups.items()}
    with (output / "tat_ca_cap_mau.csv").open("w", encoding="utf-8-sig", newline="") as handle:
        writer = csv.writer(handle)
        writer.writerow(("mau_a", "uuid_a", "lop_a", "ngay_a", "phien_a", "mau_b", "uuid_b", "lop_b", "ngay_b", "phien_b",
                         "cung_lop", "khac_ngay", "khac_phien", "cosine", "tren_0_80"))
        for i, j in pairs:
            a, b = samples[i], samples[j]
            writer.writerow((sample_code(i), a.id, a.label, a.day, a.session, sample_code(j), b.id, b.label, b.day, b.session,
                             a.label == b.label, a.day != b.day, a.session != b.session, f"{scores[i,j]:.8f}", scores[i,j] > THRESHOLD))

    per_sample = {(i, split): compare_sample(i, samples, scores, split) for i in range(len(samples)) for split in ("day", "session")}
    with (output / "ket_qua_tung_mau.csv").open("w", encoding="utf-8-sig", newline="") as handle:
        writer = csv.writer(handle)
        writer.writerow(("ma", "uuid", "lop", "ten_goc", "ngay", "phien", "dai_dien", "cosine_voi_dai_dien", "giao_thuc",
                         "mau_cung_lop_gan_nhat", "cosine_cung_lop", "mau_khac_lop_gan_nhat", "cosine_khac_lop", "margin"))
        for i, row in enumerate(samples):
            representative = summaries[row.label][1][i]
            for split in ("day", "session"):
                same, other, margin = per_sample[i, split]
                writer.writerow((sample_code(i), row.id, row.label, row.name, row.day, row.session, sample_code(representative),
                                 "" if representative == i else f"{scores[i,representative]:.8f}", split,
                                 "" if same is None else sample_code(same), "" if same is None else f"{scores[i,same]:.8f}",
                                 "" if other is None else sample_code(other), "" if other is None else f"{scores[i,other]:.8f}",
                                 "" if margin is None else f"{margin:.8f}"))

    across_days = [(i, j) for i, j in pairs if samples[i].day != samples[j].day]
    cross_counts = pair_counts(across_days, samples, scores)
    top1 = {}
    for split in ("day", "session"):
        margins = [result[2] for (i, key), result in per_sample.items() if key == split and result[2] is not None]
        top1[split] = f"{sum(value > 0 for value in margins)}/{len(margins)}"
    lines = ["# Đối sánh từng cặp RoboNose 1–4/12/2026", "",
             f"Dùng model mặc định của web **`{artifact}`**. Rà **{len(samples) + len(excluded)} lượt**, "
             f"tính được **{len(pairs)} cặp** từ **{len(samples)} lượt** và loại **{len(excluded)} lượt**.", "",
             "Cosine dùng thang từ −1 đến 1. Mốc **trên 0,80** dùng để rút gọn mẫu cùng lớp. "
             "Mỗi mẫu được gom cần có điểm trực tiếp trên 0,80 với đại diện. Chấm từng mẫu bằng điểm thực của chính nó. "
             "Mẫu không khí có lớp đối chứng riêng. Điểm của nó nằm trong bảng cặp và được tách khỏi Top-1 người.", "",
             f"- Khác ngày, **{cross_counts['same_high']}/{cross_counts['same']}** cặp cùng người và "
             f"**{cross_counts['different_high']}/{cross_counts['different']}** cặp khác người vượt 0,80.",
             f"- Top-1 khác ngày **{top1['day']}**, khác phiên **{top1['session']}**. "
             "Lượt đăng ký và xác minh được đối sánh chung với các lượt có nhãn trong phép rà này.",
             f"- Rút xuống **{sum(len(reps) for reps, _ in summaries.values())} mẫu đại diện** "
             f"khi xem theo lớp, từ {len(samples)} mẫu hợp lệ.", "",
             "[Toàn bộ cặp và cosine](tat_ca_cap_mau.csv) · [Kết quả từng mẫu, khác ngày và khác phiên](ket_qua_tung_mau.csv)", "",
             "## Kết quả chéo theo ngày", "",
             "| Ngày A | Ngày B | Cùng người | Cùng người >0,80 | Khác người | Khác người >0,80 | Cặp có không khí |",
             "|---|---|---:|---:|---:|---:|---:|"]
    for a, b in combinations_with_replacement(DAYS, 2):
        subset = [(i,j) for i,j in pairs if sorted((samples[i].day, samples[j].day)) == [a,b]]
        counts = pair_counts(subset, samples, scores)
        lines.append(f"| {a} | {b} | {counts['same']} | {counts['same_high']} | {counts['different']} | "
                     f"{counts['different_high']} | {counts['control']} |")

    lines.extend(["", "## Kết quả theo lớp", "", "Cột Top-1 chỉ tính lượt có cả ứng viên đúng lớp và ứng viên khác lớp.", "",
                  "| Lớp | Lượt | Đại diện | Cặp cùng lớp khác ngày >0,80 | Top-1 khác ngày | Top-1 khác phiên |",
                  "|---|---:|---:|---:|---:|---:|"])
    for label, indices in groups.items():
        reps, _ = summaries[label]
        across = [(i,j) for i,j in combinations(indices,2) if samples[i].day != samples[j].day]
        label_top1 = []
        for split in ("day", "session"):
            margins = [per_sample[i,split][2] for i in indices if per_sample[i,split][2] is not None]
            label_top1.append(f"{sum(m > 0 for m in margins)}/{len(margins)}" if margins else "—")
        lines.append(f"| {label} | {len(indices)} | {len(reps)} | {sum(scores[i,j] > THRESHOLD for i,j in across)}/{len(across)} | "
                     f"{label_top1[0]} | {label_top1[1]} |")

    for label, indices in groups.items():
        reps, assignment = summaries[label]
        lines.extend(["", f"### {label}", "", "**Đại diện và thành viên**", ""])
        for rep in reps:
            members = [f"{sample_code(i)} ({scores[i,rep]:.4f})" for i in indices if i != rep and assignment[i] == rep]
            lines.append(f"- **{sample_code(rep)}**" + (f" → {', '.join(members)}" if members else " · đứng riêng"))
        if len(reps) > 1:
            compact = [f"{sample_code(i)}–{sample_code(j)} `{scores[i,j]:.4f}`" for i,j in combinations(reps, 2)]
            lines.extend(["", "Điểm giữa các đại diện cùng lớp. " + " · ".join(compact), ""])
        lines.extend(["", "| Mẫu | Ngày | Tên gốc | Cùng lớp gần nhất khác ngày | Khác lớp gần nhất khác ngày | Margin |",
                      "|---|---|---|---|---|---:|"])
        for i in indices:
            row = samples[i]
            same, other, margin = per_sample[i,"day"]
            value = f"{margin:+.4f}" if margin is not None else "—"
            lines.append(f"| {sample_code(i)} | {row.day} | {row.name} | {score_field(i,same,scores)} | "
                         f"{score_field(i,other,scores)} | {value} |")

    lines.extend(["", "## Lượt loại trước khi tính cosine", "", "| Ngày | Tên | UUID | Lý do |", "|---|---|---|---|"])
    lines.extend(f"| {day} | {name or '—'} | `{trial_id}` | {reason} |" for day,name,trial_id,reason in excluded)
    lines.extend(["", "## Cách chạy lại", "", "```powershell", "& 'D:/PBL6/.venv/Scripts/python.exe' -B -m scripts.compare_december_web_v1", "```", ""])
    path = output / "BAO_CAO_DOI_SANH_CHEO_01_04_12_V1.md"
    path.write_text("\n".join(lines), encoding="utf-8")
    print(path, flush=True)
    print(f"Samples: {len(samples)}; pairs: {len(pairs)}; excluded: {len(excluded)}; cross-day: {dict(cross_counts)}", flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data", type=Path, default=Path("data"))
    parser.add_argument("--output", type=Path, default=OUTPUT)
    args = parser.parse_args()
    torch.set_num_threads(1)
    config = json.loads(Path("configs/run.json").read_text(encoding="utf-8-sig"))
    encoder = ResCNN64Predictor(config["model"]["directory"], [args.data / day for day in DAYS])
    samples, excluded = load_samples(args.data, encoder)
    if len(samples) < 2:
        raise ValueError("At least two eligible recordings are needed for comparison.")
    vectors = torch.stack([sample.vector for sample in samples])
    scores = (vectors @ vectors.T).clamp(-1, 1).numpy()
    export(args.output, samples, excluded, scores, encoder.model_id)


if __name__ == "__main__":
    main()
