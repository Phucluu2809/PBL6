# RoboNose — MLP V5 cuối và toàn bộ tiền xử lý

Cấu hình chọn bằng validation là **`v5_median_light3`**, kiến trúc **48 → 16 → 12 · 988 tham số**. Bản được chốt dùng làm mịn cố định `light3`. Hai cấu hình thích nghi được chấm trong cùng thí nghiệm.

[Checkpoint cuối](model_v5_final.pt) · [Checkpoint MLP thích nghi 18 đầu ra](model_v5_adaptive.pt) · [Kết quả chi tiết](metrics.json)

## Sơ đồ kiến trúc

![Kiến trúc MLP V5 cuối](so_do_mlp.png)

```mermaid
flowchart LR
    R["Raw hợp lệ"] --> B["BASELINE 6 × 60"]
    R --> E["EXPOSURE 6 × 120"]
    B --> F["Median cửa sổ + Theil–Sen + residual MAD"]
    F --> Z["Chuẩn hóa 48 đặc trưng"]
    Z --> M["MLP V5"]
    B --> N["Mốc trung vị 30 điểm cuối"]
    N --> X["Trừ nền / log tỷ số + scaler CNN"]
    E --> X
    X --> S["Lọc 3 điểm"]
    M --> Q["Đường bù offset + slope"]
    S --> Y["Tensor Y · 6 × 120"]
    Q --> Y
    Y --> C["ResCNN64 cố định · 64D"]
```

## Toàn bộ tiền xử lý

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

Với `h = tanh(W₁z + b₁)` và `a = W₂h + b₂`, sáu đầu ra đầu tiên cho `o = 0,5 × tanh(a[0:6])`, sáu đầu ra kế tiếp cho `s = 0,5 × tanh(a[6:12])`. Bản thích nghi dùng thêm sáu đầu ra để tính `α = 0,25 + r × tanh(a[12:18])`. Thử `r = 0,25` và `r = 0,125`. Bản lọc cố định dùng `α = 0,25`, tương đương trọng số `[1,6,1]/8` của V3.

```text
S[c,t] = (1 − α[c]) × X[c,t] + α[c]/2 × (X[c,t−1] + X[c,t+1])
S[c,0] = X[c,0] và S[c,119] = X[c,119]       giữ hai biên ở bước lọc
u[t]   = −1 + 2t/119
q[c,t] = 0,5 × (o[c] + s[c] × u[t])          |q[c,t]| ≤ 0,5
Y[c,t] = S[c,t] + q[c,t]
```

Khởi tạo lớp ra bằng 0, nên `q = 0` và bước lọc bắt đầu từ `light3`. `α` là một hệ số cho mỗi lượt và mỗi kênh, dùng chung trên toàn EXPOSURE. Giới hạn `0,5` áp dụng cho phần cộng `q` sau lọc. Tensor `Y` vẫn có kích thước `6 × 120` và là đầu vào ResCNN64. `Y` đã chuẩn hóa, nên đơn vị khác dữ liệu gốc V, Ω và %RH.

### 5. Huấn luyện và cách chấm

Đóng băng ResCNN64 và truyền gradient qua encoder về MLP. Thiết lập V2 grouped dùng AdamW, LR `0,003`, batch tối đa 24, 20 epoch và seed 42. Loss dùng cross-entropy có trọng số nghịch căn bậc hai tần suất lớp, phạt độ lệch so với tín hiệu `light3` và contrastive với các lượt train khác ngày, temperature `0,15`.

```text
L = CE + 0,25 × mean((Y − light3(X))²) + 0,5 × L_contrastive
```

CNN trả embedding 64 chiều chuẩn L2. Đối sánh xếp hạng theo cosine và lấy Top-1, Macro Recall, MRR. Chọn cấu hình bằng Macro Recall rồi MRR trên các fold giữ riêng từng ngày. Hardware được chấm khác phiên sau khi chọn.

## Kết quả thử nghiệm

Dùng **68 lượt archive / 9 nhãn**. Một số ngày archive từng được dùng để học CNN gốc. Bộ hardware 13 lượt cũng đã xuất hiện trong các thử nghiệm trước.

| Cấu hình | Top-1 validation | Macro Recall | MRR validation | Top-1 hardware | MRR hardware |
|---|---:|---:|---:|---:|---:|
| `v5_median_light3` | 38/47 | 78.18% | 0.834134 | 7/13 | 0.6949 |
| `v5_median_adaptive` | 38/47 | 78.18% | 0.833985 | 6/13 | 0.6205 |
| `v5_median_adaptive_narrow` | 38/47 | 78.18% | 0.834064 | 6/13 | 0.6397 |
| `v3_checkpoint_cu` | — | — | — | 8/13 | 0.7372 |

## Đồ thị dữ liệu từng mẫu

Báo cáo có **10 lượt hardware**. Hai mẫu đầu có drift thấp nhất và cao nhất. Các mẫu tiếp theo ưu tiên cân bằng người, phủ nhiều phiên và bổ sung các mức drift còn ít đại diện. Ảnh gốc có BASELINE và EXPOSURE. Ảnh sau xử lý vẽ đúng 120 điểm EXPOSURE đưa vào CNN. Cả hai dùng mốc thời gian `0 s` tại đầu EXPOSURE.

| Mẫu | Người | Ngày thu | Drift nền | Cảnh báo |
|---|---|---|---:|---:|
| [Mẫu 1](#mau-01) | Tài | 2026-11-25 | 1.00% | 0 |
| [Mẫu 2](#mau-02) | Tài | 2026-11-25 | 9.42% | 1 |
| [Mẫu 3](#mau-03) | Phúc | 2026-11-23 | 2.48% | 0 |
| [Mẫu 4](#mau-04) | Phúc | 2026-11-23 | 1.79% | 0 |
| [Mẫu 5](#mau-05) | Phúc | 2026-11-25 | 1.45% | 1 |
| [Mẫu 6](#mau-06) | Tài | 2026-11-25 | 1.17% | 1 |
| [Mẫu 7](#mau-07) | Phúc | 2026-11-23 | 1.31% | 0 |
| [Mẫu 8](#mau-08) | Tài | 2026-11-25 | 1.08% | 0 |
| [Mẫu 9](#mau-09) | Phúc | 2026-11-23 | 1.14% | 1 |
| [Mẫu 10](#mau-10) | Tài | 2026-11-25 | 1.16% | 0 |

<a id="mau-01"></a>

### Mẫu 1 — Tài

Ngày thu 2026-11-25 · UUID `6cbc63d5-9b86-4b0f-8004-f3a31c7d75bb` · Drift **1.00%** · 0 cảnh báo.

**Data gốc**

![Data gốc mẫu 1](mau_01/data_goc.png)

**Data sau xử lý**

![Data sau xử lý mẫu 1](mau_01/data_sau_xu_ly.png)

Hệ số `α` theo thứ tự sáu kênh là 0.2500, 0.2500, 0.2500, 0.2500, 0.2500, 0.2500.

[CSV data gốc](mau_01/data_goc.csv) · [CSV data sau xử lý](mau_01/data_sau_xu_ly.csv)

---


<a id="mau-02"></a>

### Mẫu 2 — Tài

Ngày thu 2026-11-25 · UUID `215e0f49-a0ce-44c7-ba9b-f6238b96efc8` · Drift **9.42%** · 1 cảnh báo.

**Data gốc**

![Data gốc mẫu 2](mau_02/data_goc.png)

**Data sau xử lý**

![Data sau xử lý mẫu 2](mau_02/data_sau_xu_ly.png)

Hệ số `α` theo thứ tự sáu kênh là 0.2500, 0.2500, 0.2500, 0.2500, 0.2500, 0.2500.

[CSV data gốc](mau_02/data_goc.csv) · [CSV data sau xử lý](mau_02/data_sau_xu_ly.csv)

---


<a id="mau-03"></a>

### Mẫu 3 — Phúc

Ngày thu 2026-11-23 · UUID `afa070e7-f04d-4554-ae09-99dd7323977d` · Drift **2.48%** · 0 cảnh báo.

**Data gốc**

![Data gốc mẫu 3](mau_03/data_goc.png)

**Data sau xử lý**

![Data sau xử lý mẫu 3](mau_03/data_sau_xu_ly.png)

Hệ số `α` theo thứ tự sáu kênh là 0.2500, 0.2500, 0.2500, 0.2500, 0.2500, 0.2500.

[CSV data gốc](mau_03/data_goc.csv) · [CSV data sau xử lý](mau_03/data_sau_xu_ly.csv)

---


<a id="mau-04"></a>

### Mẫu 4 — Phúc

Ngày thu 2026-11-23 · UUID `00e04a6f-81c9-4c9b-929d-0f845d6d1892` · Drift **1.79%** · 0 cảnh báo.

**Data gốc**

![Data gốc mẫu 4](mau_04/data_goc.png)

**Data sau xử lý**

![Data sau xử lý mẫu 4](mau_04/data_sau_xu_ly.png)

Hệ số `α` theo thứ tự sáu kênh là 0.2500, 0.2500, 0.2500, 0.2500, 0.2500, 0.2500.

[CSV data gốc](mau_04/data_goc.csv) · [CSV data sau xử lý](mau_04/data_sau_xu_ly.csv)

---


<a id="mau-05"></a>

### Mẫu 5 — Phúc

Ngày thu 2026-11-25 · UUID `3c6f33f0-68fc-487e-a3c4-1a6ccfe6efba` · Drift **1.45%** · 1 cảnh báo.

**Data gốc**

![Data gốc mẫu 5](mau_05/data_goc.png)

**Data sau xử lý**

![Data sau xử lý mẫu 5](mau_05/data_sau_xu_ly.png)

Hệ số `α` theo thứ tự sáu kênh là 0.2500, 0.2500, 0.2500, 0.2500, 0.2500, 0.2500.

[CSV data gốc](mau_05/data_goc.csv) · [CSV data sau xử lý](mau_05/data_sau_xu_ly.csv)

---


<a id="mau-06"></a>

### Mẫu 6 — Tài

Ngày thu 2026-11-25 · UUID `56b6a5d4-af97-4447-a0b0-df674d9f133c` · Drift **1.17%** · 1 cảnh báo.

**Data gốc**

![Data gốc mẫu 6](mau_06/data_goc.png)

**Data sau xử lý**

![Data sau xử lý mẫu 6](mau_06/data_sau_xu_ly.png)

Hệ số `α` theo thứ tự sáu kênh là 0.2500, 0.2500, 0.2500, 0.2500, 0.2500, 0.2500.

[CSV data gốc](mau_06/data_goc.csv) · [CSV data sau xử lý](mau_06/data_sau_xu_ly.csv)

---


<a id="mau-07"></a>

### Mẫu 7 — Phúc

Ngày thu 2026-11-23 · UUID `852e9296-b978-4f6c-bfb2-dd4cf778bbfb` · Drift **1.31%** · 0 cảnh báo.

**Data gốc**

![Data gốc mẫu 7](mau_07/data_goc.png)

**Data sau xử lý**

![Data sau xử lý mẫu 7](mau_07/data_sau_xu_ly.png)

Hệ số `α` theo thứ tự sáu kênh là 0.2500, 0.2500, 0.2500, 0.2500, 0.2500, 0.2500.

[CSV data gốc](mau_07/data_goc.csv) · [CSV data sau xử lý](mau_07/data_sau_xu_ly.csv)

---


<a id="mau-08"></a>

### Mẫu 8 — Tài

Ngày thu 2026-11-25 · UUID `b72e106a-c812-4cc5-adc6-4520bceafcb4` · Drift **1.08%** · 0 cảnh báo.

**Data gốc**

![Data gốc mẫu 8](mau_08/data_goc.png)

**Data sau xử lý**

![Data sau xử lý mẫu 8](mau_08/data_sau_xu_ly.png)

Hệ số `α` theo thứ tự sáu kênh là 0.2500, 0.2500, 0.2500, 0.2500, 0.2500, 0.2500.

[CSV data gốc](mau_08/data_goc.csv) · [CSV data sau xử lý](mau_08/data_sau_xu_ly.csv)

---


<a id="mau-09"></a>

### Mẫu 9 — Phúc

Ngày thu 2026-11-23 · UUID `b6d5a321-7539-4a69-81af-ee6d06fc3975` · Drift **1.14%** · 1 cảnh báo.

**Data gốc**

![Data gốc mẫu 9](mau_09/data_goc.png)

**Data sau xử lý**

![Data sau xử lý mẫu 9](mau_09/data_sau_xu_ly.png)

Hệ số `α` theo thứ tự sáu kênh là 0.2500, 0.2500, 0.2500, 0.2500, 0.2500, 0.2500.

[CSV data gốc](mau_09/data_goc.csv) · [CSV data sau xử lý](mau_09/data_sau_xu_ly.csv)

---


<a id="mau-10"></a>

### Mẫu 10 — Tài

Ngày thu 2026-11-25 · UUID `2966df95-142e-42ee-911b-5cd4323317f6` · Drift **1.16%** · 0 cảnh báo.

**Data gốc**

![Data gốc mẫu 10](mau_10/data_goc.png)

**Data sau xử lý**

![Data sau xử lý mẫu 10](mau_10/data_sau_xu_ly.png)

Hệ số `α` theo thứ tự sáu kênh là 0.2500, 0.2500, 0.2500, 0.2500, 0.2500, 0.2500.

[CSV data gốc](mau_10/data_goc.csv) · [CSV data sau xử lý](mau_10/data_sau_xu_ly.csv)

---

## Tạo lại báo cáo

```powershell
& 'D:/PBL6/.venv/Scripts/python.exe' -B -m models_v5.final --report-only
```
