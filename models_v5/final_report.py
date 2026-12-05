"""Draw separate raw and processed figures and document the V5 signal path."""

from collections import Counter
import csv

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from .preprocessing import KEYS, load_corrector, phase_trace, inputs, transform


CHANNELS = ("A0 · TGS2602", "A1 · MQ3 #1", "A2 · MQ135 #2", "A3 · MQ3 #2", "BME688 · Gas", "BME688 · RH")
UNITS = ("V", "V", "V", "V", "Ω", "%RH")


def write_csv(path, header, rows):
    with path.open("w", encoding="utf-8-sig", newline="") as handle:
        writer = csv.writer(handle)
        writer.writerow(header)
        writer.writerows(rows)


def plot_signals(path, title, exposure_time, exposure, units, *, baseline_time=None, baseline=None):
    figure, axes = plt.subplots(2, 3, figsize=(13, 6.5), sharex=True, layout="constrained")
    figure.suptitle(title, fontsize=16, fontweight="bold")
    for channel, axis in enumerate(axes.flat):
        if baseline is not None:
            axis.plot(baseline_time, baseline[channel], color="#687385", linewidth=1.05, label="BASELINE")
            axis.axvline(0, color="#514e48", alpha=.6, linestyle=":", linewidth=1)
        axis.plot(exposure_time, exposure[channel], color="#0068a2", linewidth=1.2, label="EXPOSURE")
        axis.set_title(CHANNELS[channel], loc="left")
        axis.set_ylabel(units[channel])
        axis.grid(alpha=.22)
    if baseline is not None:
        axes[0, 0].legend(loc="best", fontsize=8)
    for axis in axes[-1]:
        axis.set_xlabel("Giây so với đầu EXPOSURE")
    figure.savefig(path, dpi=140)
    plt.close(figure)


def plot_mlp(path):
    figure, axis = plt.subplots(figsize=(11, 3.7), layout="constrained")
    axis.set(xlim=(0, 1), ylim=(0, 1))
    axis.axis("off")
    axis.set_title("Kiến trúc MLP V5 cuối", fontsize=17, fontweight="bold")
    heads = [(0.74, "6 offset", "#d8ebf6"), (0.50, "6 slope", "#d8ebf6")]
    boxes = [(0.13, 0.50, "48 đặc trưng nền\nchuẩn hóa + clip", "#e7edf3"),
             (0.40, 0.50, "Linear 48 → 16\nTanh", "#d8ebf6"),
             (0.64, 0.50, "Linear 16 → 12\nTanh ở các đầu ra", "#d8ebf6")]
    boxes.extend((0.88, y, text, color) for y, text, color in heads)
    for x, y, text, color in boxes:
        axis.text(x, y, text, ha="center", va="center", fontsize=11, color="#182836",
                  bbox={"boxstyle": "round,pad=.6", "facecolor": color, "edgecolor": "#496277"}, zorder=2)
    arrows = [((.22, .50), (.32, .50)), ((.48, .50), (.55, .50))]
    arrows.extend(((.72, .50), (.80, y)) for y, _, _ in heads)
    for start, end in arrows:
        axis.annotate("", xy=end, xytext=start, arrowprops={"arrowstyle": "->", "color": "#465c6d", "lw": 1.5})
    figure.savefig(path, dpi=150)
    plt.close(figure)


def select_examples(trials, encoder):
    ranked = []
    for trial in trials:
        folder = encoder.resolver.resolve(trial.id)
        _, _, info = inputs(folder, encoder)
        ranked.append((max(info["baseline_drift_pct"].values()), trial, folder))
    ranked.sort(key=lambda item: (item[0], item[1].id))
    if len(ranked) <= 2:
        return ranked
    chosen, remaining = [ranked[0], ranked[-1]], ranked[1:-1]
    labels = Counter(item[1].label for item in chosen)
    sessions = Counter(item[1].session for item in chosen)
    while remaining and len(chosen) < 10:
        def priority(index):
            drift, trial, _ = remaining[index]
            distance = min(abs(drift - item[0]) for item in chosen)
            return labels[trial.label], sessions[trial.session], -distance, trial.id

        item = remaining.pop(min(range(len(remaining)), key=priority))
        chosen.append(item)
        labels[item[1].label] += 1
        sessions[item[1].session] += 1
    return chosen


def export_examples(output, encoder, trials, checkpoint):
    _, corrector = load_corrector(encoder, checkpoint)
    output.mkdir(parents=True, exist_ok=True)
    examples = []
    for index, (drift, trial, folder) in enumerate(select_examples(trials, encoder), 1):
        trial_id, label = trial.id, trial.label
        directory = output / f"mau_{index:02d}"
        directory.mkdir(parents=True, exist_ok=True)
        bt, br = phase_trace(folder, "BASELINE")
        et, er = phase_trace(folder, "EXPOSURE")
        bt, et = bt - et[0], et - et[0]
        normalized, filtered, adjusted, info = transform(folder, encoder, corrector)
        x, s, y = (tensor.numpy() for tensor in (normalized, filtered, adjusted))
        plot_signals(directory / "data_goc.png", f"Mẫu {index} · {label} · dữ liệu gốc", et, er, UNITS,
                     baseline_time=bt, baseline=br)
        plot_signals(directory / "data_sau_xu_ly.png", f"Mẫu {index} · {label} · dữ liệu sau xử lý", et, y, ("Đv. chuẩn hóa",) * 6)
        write_csv(directory / "data_goc.csv", ("trial_uuid", "phase", "channel", "index", "seconds_from_exposure", "raw", "unit"),
                  ((trial_id, phase, key, t, elapsed, values[c, t], UNITS[c])
                   for phase, times, values in (("BASELINE", bt, br), ("EXPOSURE", et, er))
                   for c, key in enumerate(KEYS) for t, elapsed in enumerate(times)))
        write_csv(directory / "data_sau_xu_ly.csv", ("trial_uuid", "channel", "index", "seconds_from_exposure",
                  "x_normalized", "alpha", "s_filtered", "q_mlp", "y_final"),
                  ((trial_id, key, t, elapsed, x[c, t], .25, s[c, t], y[c, t] - s[c, t], y[c, t])
                   for c, key in enumerate(KEYS) for t, elapsed in enumerate(et)))
        examples.append((label, trial.day, trial_id, drift, directory.relative_to(output).as_posix(), info["warnings"]))
    plot_mlp(output / "so_do_mlp.png")
    return examples


DETAILS = """## Toàn bộ tiền xử lý

### 1. Đọc và kiểm tra dữ liệu

Đọc `raw.csv` và `metadata.json` của lượt `COMPLETE`. Đối chiếu schema, cấu hình cảm biến, profile BME, PWM và tốc độ lấy mẫu với checkpoint ResCNN64. Thứ tự sáu kênh là A0 TGS2602, A1 MQ3 #1, A2 MQ135 #2, A3 MQ3 #2, điện trở gas BME688 và độ ẩm RH.

BASELINE có đúng 60 điểm, EXPOSURE có đúng 120 điểm. Khoảng lấy mẫu trong mỗi pha là `1 ± 0,1 s` và `mono_s` phải tăng trên toàn lượt. Kiểm tra `status`, `valid`, `fresh`, các cờ `new_data`, `gas_valid`, `heater_stable` cho BME688 gas và miền hợp lệ của điện áp, điện trở, độ ẩm. Lượt thiếu điểm hợp lệ hoặc có kênh điện áp/gas phẳng suốt EXPOSURE bị loại. `WAIT_EXPOSURE` chỉ hỗ trợ kiểm tra. Dữ liệu raw được đọc, không nội suy, không điền giá trị thiếu và không ghi đè.

Với mỗi kênh điện áp và gas, chỉ số drift của 30 điểm cuối baseline là `100 × max(60 × |slope OLS|, max − min) / median`. Cấu hình hiện tại ghi cảnh báo khi drift vượt 5%. Khi có ít nhất 24 dòng BASELINE hoặc WAIT_EXPOSURE trong 30 giây trước exposure, bộ kiểm tra xét drift và độ lệch của trung vị so với mốc nền nếu đoạn đó hợp lệ. Độ lệch quá 5% hoặc dữ liệu đoạn trước exposure không hợp lệ đều có cảnh báo riêng. Dòng EXPOSURE đi qua thời điểm đổi ngữ cảnh được đánh dấu.

### 2. Trừ nền và chuẩn hóa exposure

Với kênh `c`, lấy `b[c] = median(B[c,30:60])` từ 30 điểm cuối BASELINE, đánh số từ 0. Dùng điện trở dương cho tỷ số gas.

```text
d[c,t] = E[c,t] − b[c]                 A0–A3 và RH
d[c,t] = ln(E[c,t] / b[c])             BME688 gas
X[c,t] = (d[c,t] − center_CNN[c]) / scale_CNN[c]
```

`center_CNN` và `scale_CNN` lấy từ checkpoint ResCNN64, cố định khi fit MLP và suy luận. `X` có kích thước `6 × 120`.

### 3. Tạo 48 đặc trưng baseline

Đặt `L[c] = B[c]` với A0–A3 và RH. Riêng gas, đặt `L[c] = ln(B[c])`. Dùng thời gian monotonic tính bằng giây kể từ đầu BASELINE.

```text
w[c,j] = median(L[c,10j:10j+10]), j = 0..5      36 trung vị cửa sổ
k[c]   = median((L[c,j] − L[c,i]) / (t[j] − t[i]), i < j)
                                                6 độ dốc Theil–Sen
e[c,i] = L[c,i] − k[c] × t[i]
m[c]   = median(|e[c,i] − median(e[c])|)          6 residual MAD
f      = concat(flatten(w), k, m)                48 đặc trưng
z      = clip((f − mean_train) / max(std_train, 10⁻⁶), −4, 4)
```

`mean_train` và `std_train` của MLP chỉ tính từ tập học của mỗi fold. Thống kê MAD tính quanh trung vị phần dư để tách dao động khỏi xu hướng tuyến tính của nền.

### 4. Từ MLP đến tensor sau xử lý

Với `h = tanh(W₁z + b₁)` và `a = W₂h + b₂`, sáu đầu ra đầu tiên cho `o = 0,5 × tanh(a[0:6])`, sáu đầu ra kế tiếp cho `s = 0,5 × tanh(a[6:12])`. Bộ lọc `light3` dùng trọng số `[1,6,1]/8` của V3, tương đương hệ số `α = 0,25` cho mọi kênh.

```text
S[c,t] = (X[c,t−1] + 6 × X[c,t] + X[c,t+1]) / 8
S[c,0] = X[c,0] và S[c,119] = X[c,119]       giữ hai biên ở bước lọc
u[t]   = −1 + 2t/119
q[c,t] = 0,5 × (o[c] + s[c] × u[t])          |q[c,t]| ≤ 0,5
Y[c,t] = S[c,t] + q[c,t]
```

Khởi tạo lớp ra bằng 0 nên `q = 0` lúc bắt đầu học. Giới hạn `0,5` áp dụng cho phần cộng `q` sau lọc. Tensor `Y` vẫn có kích thước `6 × 120` và là đầu vào ResCNN64. `Y` đã chuẩn hóa, nên đơn vị khác dữ liệu gốc V, Ω và %RH.

### 5. Huấn luyện và cách chấm

Đóng băng ResCNN64 và truyền gradient qua encoder về MLP. Thiết lập V2 grouped dùng AdamW, LR `0,003`, batch tối đa 24, 20 epoch và seed 42. Loss dùng cross-entropy có trọng số nghịch căn bậc hai tần suất lớp, phạt độ lệch so với tín hiệu `light3` và contrastive với các lượt train khác ngày, temperature `0,15`.

```text
L = CE + 0,25 × mean((Y − light3(X))²) + 0,5 × L_contrastive
```

CNN trả embedding 64 chiều chuẩn L2. Đối sánh xếp hạng theo cosine và lấy Top-1, Macro Recall, MRR. Validation giữ riêng từng ngày. Hardware được chấm khác phiên.
"""


HISTORY = """### Kết quả các lần thử trước

Trên cùng 47 truy vấn validation và 13 lượt hardware, đối chứng V3 fit lại đạt `36/47` và `6/13`. V5 mean trước khi thêm `light3` đạt `38/47` và `6/13`. Sau lọc `light3`, V5 mean và median cùng đạt `7/13`, với MRR hardware lần lượt là `0,6821` và `0,6949`. Hai cấu hình làm mịn thích nghi cùng đạt `6/13`, nên quy trình hiện tại dùng `light3` cố định. Checkpoint V3 cũ đạt `8/13` và MRR `0,7372` trên tập này.

Trong đợt đối chiếu **1–4/12/2026**, các bản V5 mean và median **trước khi thêm `light3`** cùng đạt `3/18` Top-1 khác phiên. V3 và V4 cũng đạt `3/18`. Trong bài đăng ký–xác minh riêng ngày 4/12, mỗi cấu hình đạt `2/4`. Đây là mốc của đợt đo cũ với các checkpoint đã dùng lúc đó.

| Model đợt 1–4/12 | Top-1 khác phiên | MRR khác phiên | Đăng ký–xác minh |
|---|---:|---:|---:|
| ResCNN64 gốc | 2/18 | 0,2751 | 2/4 |
| V3 | 3/18 | 0,3017 | 2/4 |
| V4 | 3/18 | 0,3013 | 2/4 |
| V5 mean trước lọc light3 | 3/18 | 0,2919 | 2/4 |
| V5 median trước lọc light3 | 3/18 | 0,2860 | 2/4 |
"""


def write_report(output, metrics, examples):
    lines = ["# RoboNose — MLP V5 và tiền xử lý", "",
             "Cấu hình sử dụng là **V5 median + light3**, với MLP **48 → 16 → 12** có 988 tham số. "
             "Checkpoint V5 chứa bộ hiệu chỉnh và dùng ResCNN64 có sẵn trong `models/rescnn64`.", "",
             "[Checkpoint V5](model_v5_final.pt) · [Mã tiền xử lý](../../preprocessing.py) · [Số liệu chấm](metrics.json)", "",
             "## Sơ đồ kiến trúc", "", "![Kiến trúc MLP V5 cuối](so_do_mlp.png)", "",
             "```mermaid", "flowchart LR", '    R["Raw hợp lệ"] --> B["BASELINE 6 × 60"]',
             '    R --> E["EXPOSURE 6 × 120"]', '    B --> F["Median cửa sổ + Theil–Sen + residual MAD"]',
             '    F --> Z["Chuẩn hóa 48 đặc trưng"]', '    Z --> M["MLP V5"]',
             '    B --> N["Mốc trung vị 30 điểm cuối"]', '    N --> X["Trừ nền / log tỷ số + scaler CNN"]',
             '    E --> X', '    X --> S["Lọc 3 điểm"]', '    M --> Q["Đường bù offset + slope"]',
             '    S --> Y["Tensor Y · 6 × 120"]', '    Q --> Y', '    Y --> C["ResCNN64 cố định · 64D"]']
    lines.extend(["```", "", DETAILS.rstrip(), "", "## Kết quả thử nghiệm", "",
                  f"Dùng **{metrics['training_trials']} lượt từ `{metrics.get('training_source', 'archive')}` / "
                  f"{metrics['training_labels']} nhãn**. Một số ngày archive từng được dùng để học CNN gốc. "
                  "Tập hardware cũ đã xuất hiện trong các thử nghiệm trước.", "",
                  "| Cấu hình | Top-1 validation | Macro Recall | MRR validation | Top-1 hardware | MRR hardware |",
                  "|---|---:|---:|---:|---:|---:|"])
    name = metrics["selected"]
    val, hardware = metrics["validation"][name], metrics["hardware"][name]
    left = f"{val['top1']}/{val['queries']} | {val['macro_top1']:.2%} | {val['mrr']:.6f}"
    right = f"{hardware['top1']}/{hardware['queries']} | {hardware['mrr']:.4f}" if hardware["queries"] else "— | —"
    lines.extend([f"| V5 median + light3 | {left} | {right} |", "", HISTORY.rstrip(), "", "## Đồ thị dữ liệu từng mẫu", "",
                  f"Báo cáo có **{len(examples)} lượt hardware**. Hai mẫu đầu có drift thấp nhất và cao nhất. "
                  "Các mẫu tiếp theo ưu tiên cân bằng người, phủ nhiều phiên và bổ sung các mức drift còn ít đại diện. "
                  "Ảnh gốc có BASELINE và EXPOSURE. Ảnh sau xử lý vẽ đúng 120 điểm EXPOSURE đưa vào CNN. "
                  "Cả hai dùng mốc thời gian `0 s` tại đầu EXPOSURE.", "",
                  "| Mẫu | Người | Ngày thu | Drift nền | Cảnh báo |", "|---|---|---|---:|---:|"])
    for index, (label, day, _, drift, _, warnings) in enumerate(examples, 1):
        lines.append(f"| [Mẫu {index}](#mau-{index:02d}) | {label} | {day} | {drift:.2f}% | {len(warnings)} |")
    for index, (label, day, trial_id, drift, path, warnings) in enumerate(examples, 1):
        lines.extend(["", f'<a id="mau-{index:02d}"></a>', "", f"### Mẫu {index} — {label}", "",
                      f"Ngày thu {day} · UUID `{trial_id}` · Drift **{drift:.2f}%** · {len(warnings)} cảnh báo.", "",
                      "**Data gốc**", "", f"![Data gốc mẫu {index}]({path}/data_goc.png)", "",
                      "**Data sau xử lý**", "", f"![Data sau xử lý mẫu {index}]({path}/data_sau_xu_ly.png)", "",
                      f"[CSV data gốc]({path}/data_goc.csv) · [CSV data sau xử lý]({path}/data_sau_xu_ly.csv)", "", "---", ""])
    lines.extend(["## Cách dùng", "", "Chạy từ thư mục gốc của workspace bằng môi trường Python có PyTorch.", "", "```powershell",
                  "& 'D:/PBL6/.venv/Scripts/python.exe' -B -m models_v5.final --report-only", "```", "",
                  "Dùng `--inspect <thư-mục-lượt>` để xuất tín hiệu trước/sau của một lượt. "
                  "Dùng `--clean-root data_clean` để train lại cùng pipeline và lưu kết quả dưới `runtime/v5_clean`.", ""])
    path = output / "BAO_CAO_MLP_V5_FINAL.md"
    path.write_text("\n".join(lines), encoding="utf-8")
    return path
