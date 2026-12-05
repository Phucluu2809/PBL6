"""Export paired time series and a Markdown report for measured recordings."""

import csv

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import torch

from robonose_s3.rescnn64 import MODEL_CHANNELS

from .features import baseline_features, phase_trace


CHANNELS = ("A0 · TGS2602", "A1 · MQ3 #1", "A2 · MQ135 #2", "A3 · MQ3 #2", "BME688 · Gas", "BME688 · RH")
UNITS = ("V", "V", "V", "V", "Ω", "%RH")
KEYS = [key for key, _ in MODEL_CHANNELS]
METHODS = ("V2", "V5 mean", "V5 median")
COLORS = ("#64748b", "#0062a5", "#9a3c0b", "#29765b")


ARCHITECTURE = """```mermaid
flowchart LR
    A["Cảm biến A0–A3 và BME688"] --> B["ESP32-S3 · 1 Hz"]
    B -->|USB| C["Laptop · raw.csv và metadata.json"]
    C --> Q["Kiểm tra chất lượng và tách pha"]
    Q --> D["BASELINE · 6 × 60"]
    Q --> E["EXPOSURE · 6 × 120"]
    D --> F["36 thống kê cửa sổ + 6 Theil–Sen slope + 6 residual MAD"]
    F --> G["Chuẩn hóa đặc trưng từ tập học · MLP 48 → 16 → 12"]
    G --> H["6 offset + 6 slope · tạo đường bù q"]
    D --> I["Mốc trung vị 30 điểm cuối"]
    E --> J["Trừ nền; gas dùng log tỷ số · scaler ResCNN64"]
    I --> J
    J --> K["X · trước MLP"]
    K --> L["X + q · sau MLP"]
    H --> L
    L --> M["ResCNN64 cố định · embedding 64 chiều"]
    M --> N["Loss theo nhãn và contrastive khi train"]
    K --> P["CSV và đồ thị trước/sau"]
    L --> P
```
"""


def write_plot(path, label, baseline_time, baseline_raw, exposure_time, exposure_raw, before, outputs,
               *, before_label="Trước MLP"):
    figure, axes = plt.subplots(6, 3, figsize=(14, 13), layout="constrained")
    figure.suptitle(label, fontsize=16, fontweight="bold")
    for channel, name in enumerate(CHANNELS):
        raw, processed, correction = axes[channel]
        raw.plot(baseline_time, baseline_raw[channel], color="#49566a", label="BASELINE")
        raw.plot(exposure_time, exposure_raw[channel], color="#0062a5", label="EXPOSURE")
        raw.axvline(0, color="#233044", linewidth=0.8, linestyle=":")
        raw.set_ylabel(f"{name}\n{UNITS[channel]}")
        processed.plot(exposure_time, before[channel], color="#151f2e", label=before_label, linewidth=1.2)
        for (method, values), color in zip(outputs.items(), COLORS):
            processed.plot(exposure_time, values[channel], color=color, label=method, linewidth=1, alpha=0.87)
            correction.plot(exposure_time, values[channel] - before[channel], color=color, linewidth=1)
        correction.axhline(0, color="#233044", linewidth=0.7, linestyle=":")
        for axis in axes[channel]:
            axis.grid(alpha=0.2)
    for axis, title in zip(axes[0], ("Raw theo pha", "Exposure chuẩn hóa", "Mức chỉnh sau − trước"), strict=True):
        axis.set_title(title, fontweight="bold")
    axes[0, 0].legend(loc="best", fontsize=7)
    axes[0, 1].legend(loc="best", ncols=2, fontsize=7)
    for axis in axes[-1]:
        axis.set_xlabel("Giây so với đầu EXPOSURE")
    figure.savefig(path, dpi=135)
    plt.close(figure)


def export_report(output, v2, models, cases, candidate_count, archive, epochs, v2_training_count):
    before_name, after_name = "truoc_mlp.csv", "sau_mlp.csv"
    evaluation = "test_01_04_12/BAO_CAO_TEST_01_04_12.md"
    evaluation_link = [f"[Test 1–4/12/2026 và bốn ảnh trước/sau]({evaluation})", ""] if (output / evaluation).is_file() else []
    upgrade = "upgrade/BAO_CAO_NANG_CAP_MLP_V5.md"
    upgrade_link = [f"[Hai mẫu trước/sau của MLP V5 nâng cấp]({upgrade})", ""] if (output / upgrade).is_file() else []
    final = "final/BAO_CAO_MLP_V5_FINAL.md"
    final_link = [f"[Báo cáo MLP V5 cuối và toàn bộ tiền xử lý]({final})", ""] if (output / final).is_file() else []
    lines = [
        "# RoboNose V5 — Dữ liệu trước và sau hiệu chỉnh MLP", "",
        *final_link,
        *evaluation_link,
        *upgrade_link,
        f"Hai biến thể đầu của ABC-MLP được huấn luyện offline trên **{len(archive)} lượt đo, "
        f"{len({row.label for row in archive})} nhãn**, từ **{min(row.day for row in archive)}** "
        f"đến **{max(row.day for row in archive)}**. Cả hai dùng {epochs} epoch, seed 42, "
        "AdamW với LR 0,003 và cùng loss của V2 grouped. Trọng số ResCNN64 được đóng băng. "
        "Báo cáo trình bày hiệu chỉnh trên tín hiệu; chưa thực hiện chấm đối sánh.", "",
        f"Đường V2 trong hình lấy từ checkpoint `v2-grouped` đã lưu. Báo cáo huấn luyện của V2 ghi "
        f"{v2_training_count} lượt, còn hai bản V5 được fit trên cùng {len(archive)} lượt hợp lệ hiện có. "
        "Chênh lệch giữa V2 và V5 trong hình phản ánh cả cách hiệu chỉnh lẫn dữ liệu huấn luyện.", "",
        "## Kiến trúc hệ thống", "", ARCHITECTURE,
        "V5 dùng **48 → 16 → 12** với Tanh tại lớp ẩn và **988 tham số**. "
        "Sáu kênh baseline được chia thành sáu cửa sổ 10 điểm. Hai bản lần lượt dùng mean hoặc median "
        "cho 36 thống kê cửa sổ, rồi bổ sung 6 độ dốc Theil–Sen và 6 residual MAD. "
        "Gas dùng `ln(R)` khi trích đặc trưng baseline. Residual MAD là trung vị độ lệch tuyệt đối "
        "quanh trung vị của phần dư sau khi loại độ dốc. MLP cộng `q = 0,5 × (offset + slope × u)` "
        "vào `X`, với `offset` và `slope` qua `0,5 × tanh`, `u` chạy từ −1 đến 1 và `|q| ≤ 0,5`. "
        "Vòng này thử phần đầu vào robust và đường bù offset/slope. Gain, denoising thích nghi và "
        "đặc trưng môi trường thuộc các vòng sau.", "",
        "## Dữ liệu trước và sau MLP", "",
        f"- [Trước MLP]({before_name}) gồm giá trị exposure raw và `X` sau hiệu chỉnh mốc nền "
        "và chuẩn hóa theo checkpoint ResCNN64.",
        f"- [Sau MLP]({after_name}) gồm `X + q` của V2 grouped, V5 mean, V5 median và mức chỉnh V5. "
        "Dùng `trial_uuid`, `channel` và `exposure_index` để ghép hai bảng.",
        "- Raw dùng V, Ω hoặc %RH theo kênh. Các giá trị trước/sau MLP và mức chỉnh dùng đơn vị chuẩn hóa.",
        "- [Checkpoint V5](baseline_corrector_v5.pt) lưu cả hai biến thể và danh sách UUID/hash raw đã dùng để fit.", "",
        f"Các hình lấy từ {candidate_count} lượt hardware đủ điều kiện minh họa sau khi kiểm tra trùng "
        "UUID, hash và phiên với tập học V5, đồng thời kiểm UUID/hash với kho tham chiếu của CNN. "
        "Lượt có chỉ số drift thấp/cao được chọn theo giá trị lớn nhất trong năm kênh điện áp và gas, "
        "tính trên 30 giây cuối baseline. Ca của Tài được bổ sung khi hai ca đầu chưa có Tài.", "",
    ]
    with (output / before_name).open("w", newline="", encoding="utf-8-sig") as before_file, \
         (output / after_name).open("w", newline="", encoding="utf-8-sig") as after_file:
        before_csv, after_csv = csv.writer(before_file), csv.writer(after_file)
        common = ["trial_uuid", "channel", "exposure_index", "exposure_elapsed_s"]
        before_csv.writerow(common + ["raw_exposure", "raw_unit", "x_before_mlp"])
        after_csv.writerow(common + ["x_after_v2", "x_after_v5_mean", "x_after_v5_median", "delta_v5_mean", "delta_v5_median"])
        for index, (reason, example) in enumerate(cases, start=1):
            drift, trial_id, label, folder, v2_features, before, info = example
            bt, br = phase_trace(folder, "BASELINE")
            et, er = phase_trace(folder, "EXPOSURE")
            bt, et = bt - et[0], et - et[0]
            with torch.inference_mode():
                outputs = {METHODS[0]: v2(v2_features[None], before[None])[0].numpy()}
                for method, (statistic, model) in zip(METHODS[1:], models.items(), strict=True):
                    features = baseline_features(bt, br, statistic)
                    outputs[method] = model(features[None], before[None])[0].numpy()
            x = before.numpy()
            v2_values, mean_values, median_values = outputs.values()
            mean_delta, median_delta = mean_values - x, median_values - x
            for channel, key in enumerate(KEYS):
                for t, elapsed in enumerate(et):
                    row = [trial_id, key, t, f"{elapsed:.6f}"]
                    before_csv.writerow(row + [float(er[channel, t]), UNITS[channel], float(x[channel, t])])
                    values = [array[channel, t] for array in (v2_values, mean_values, median_values, mean_delta, median_delta)]
                    after_csv.writerow(row + [float(value) for value in values])

            image_name = f"{index:02d}_{trial_id[:8]}.png"
            write_plot(output / image_name, f"{label} · {trial_id[:8]} · {reason}", bt, br, et, er, x, outputs)
            lines.extend(["---", "", f"## Mẫu {index} — {label} · {reason}", "", f"UUID `{trial_id}`. "
                          f"Chỉ số drift lớn nhất **{drift:.2f}%**. "
                          f"Cảnh báo đầu vào: {len(info['warnings'])}.", "",
                          f"![Tín hiệu trước và sau MLP của lượt {index}]({image_name})", "",
                          "| Kênh | Mean trước MLP | Mean sau V5 mean | Mean sau V5 median | Max \|Δ\| V5 mean | Max \|Δ\| V5 median |",
                          "|---|---:|---:|---:|---:|---:|"])
            for channel, name in enumerate(CHANNELS):
                stats = (x[channel].mean(), mean_values[channel].mean(), median_values[channel].mean(),
                         np.abs(mean_delta[channel]).max(), np.abs(median_delta[channel]).max())
                lines.append(f"| {name} | " + " | ".join(f"{value:.4f}" for value in stats) + " |")
            channel = int(np.argmax(np.abs(mean_delta).max(axis=1)))
            lines.extend(["", f"Ví dụ các điểm của **{CHANNELS[channel]}**, kênh có mức chỉnh V5 mean lớn nhất trong lượt.", "",
                          "| Giây | Trước MLP | Sau V2 | Sau V5 mean | Sau V5 median |",
                          "|---:|---:|---:|---:|---:|"])
            for t in (0, 39, 79, 119):
                lines.append(f"| {et[t]:.2f} | {x[channel,t]:.5f} | {v2_values[channel,t]:.5f} | "
                             f"{mean_values[channel,t]:.5f} | {median_values[channel,t]:.5f} |")
            lines.append("")

    lines.extend(["## Cách tạo lại báo cáo", "", "```powershell",
                  "& 'D:/PBL6/.venv/Scripts/python.exe' -B -m models_v5.train", "```", ""])
    destination = output / "BAO_CAO_MLP_V5.md"
    destination.write_text("\n".join(lines), encoding="utf-8")
    return destination
