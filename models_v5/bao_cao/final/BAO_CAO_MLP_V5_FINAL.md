# RoboNose — MLP V5 và tiền xử lý

Cấu hình chọn bằng validation tháng 11 là **`frozen_guard`**. Tiền xử lý dùng **median + light3** và MLP **48 → 16 → 12**. Checkpoint chứa bộ hiệu chỉnh MLP và dùng trọng số ResCNN64 gốc. Đường bù được giới hạn theo độ dao động từng kênh.

[Checkpoint V5](model_v5_final.pt) · [Mã tiền xử lý](../../preprocessing.py) · [Mã model](../../encoder.py) · [Số liệu chấm](metrics.json) · [Khuyết điểm và bối cảnh](KHUYET_DIEM_HIEN_TAI_MLP_V5.md)

## Sơ đồ kiến trúc

![Kiến trúc MLP V5 cuối](so_do_mlp.png)

![Kiến trúc ResCNN64 trong V5](so_do_rescnn64.png)

![Quy trình tiền xử lý V5](so_do_tien_xu_ly.png)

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
    Y --> C["ResCNN64 · embedding 64D"]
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

### Giới hạn đường bù đã thử

Tùy chọn `guard` lấy `d = MAD(S)` trên 120 điểm của từng kênh exposure, rồi đặt `budget = clip(2d, 0,02, 0,5)`. Nó nhân toàn bộ đường bù qua thời gian của kênh với `min(1, budget / max(max|q|, 10⁻⁶))`. Median trong `guard` dùng phần tử giữa thấp hơn khi số điểm chẵn, theo `torch.median`. Cách này giữ dạng offset + slope và giảm độ bù ở kênh ít biến thiên.

## Kiến trúc và quy trình của model

| Khối | Thao tác | Kích thước đầu ra |
|---|---|---:|
| Đầu vào | Exposure sau tiền xử lý và MLP | `6 × 120` |
| Stem | Conv1d `6 → 32`, kernel 7, GroupNorm 8 nhóm, GELU | `32 × 120` |
| Residual 1 | Hai Conv1d, kernel 5, stride 1, nhánh tắt identity | `32 × 120` |
| Residual 2 | Hai Conv1d, kernel 5, stride 2 ở lớp đầu, nhánh tắt Conv1d `1 × 1` | `64 × 60` |
| Residual 3 | Hai Conv1d, kernel 3, stride 2 ở lớp đầu, nhánh tắt Conv1d `1 × 1` | `128 × 30` |
| Pooling | Ghép mean và max theo thời gian | `256` |
| Embedding head | Linear `256 → 128`, GELU, dropout 0,2 trong kiến trúc, Linear `128 → 64`, chuẩn L2 | `64` |
| Phân lớp khi học | `12 × cosine` giữa embedding và 9 vector lớp cố định | `9` |

ResCNN64 có **168,960 tham số** kể cả đầu phân lớp. Các cấu hình `tuned` chỉ cập nhật **123,584 tham số** ở Residual 3 và embedding head. Mỗi residual block dùng GroupNorm sau hai phép tích chập, GELU sau tích chập đầu và sau cộng nhánh tắt.

1. Fit MLP trong từng fold tháng 11, giữ CNN gốc cố định như bước tiền xử lý nêu trên.
2. Với nhánh `tuned`, khóa MLP, stem, Residual 1–2 và đầu phân lớp. Fine-tune Residual 3 và embedding head bằng AdamW, LR `0.0001`, 8 epoch, batch tối đa 24, weight decay 0,01 và seed 42. Dùng `eval()` để dropout tắt trong phép fine-tune.
3. Loss encoder là `CE + 0,5 × L_rank + 0,1 × L_anchor`. CE dùng trọng số nghịch căn tần suất lớp. `L_rank = max(0, 0,15 + cosine âm khó nhất − cosine dương khó nhất)` với cặp khác phiên trong batch. `L_anchor = mean(1 − cosine(embedding mới, embedding CNN gốc trên light3))` trên cùng lượt.
4. Chọn cấu hình trên validation giữ riêng từng ngày theo Macro Recall, rồi MRR. Sau khi chốt, chạy suy luận cho ngày 1–4/12. Kho ứng viên và cách chấm giống nhau cho cả bốn cấu hình.

Suy luận đưa `Y` vào ResCNN64, chuẩn L2 embedding và xếp hạng bằng cosine. Đợt test này đo thứ hạng trong kho ứng viên, chưa hiệu chuẩn ngưỡng từ chối người lạ.

## Test và đánh giá

Dùng **68 lượt từ `archive` / 9 nhãn**. Dữ liệu ngày 1–4/12 được giữ ngoài quá trình fit và chọn cấu hình. CNN gốc đã học trên một số ngày tháng 11 trùng fold validation. Tập tháng 12 đã xuất hiện trong phân tích trước đó, nên đây là phép giữ riêng theo thời gian của lần huấn luyện này.

Tháng 12 có 44 lượt hợp lệ, 6 lượt loại trước chấm và 19 lượt truy vấn thiếu ứng viên phù hợp. Đối sánh thường chỉ dùng ứng viên khác phiên. Các lượt xác minh ngày 4/12 có kho đăng ký riêng.

`frozen` giữ CNN gốc, `tuned` mở Residual 3 và embedding head. Hậu tố `guard` dùng giới hạn theo MAD.

| Cấu hình | Top-1 validation | Macro Recall | MRR validation | Top-1 tháng 12 khác phiên | MRR tháng 12 | Xác minh 4/12 |
|---|---:|---:|---:|---:|---:|---:|
| `frozen` | 38/47 | 78.18% | 0.8341 | 3/18 | 0.2942 | 2/4 |
| `frozen_guard` **(đã chọn)** | 39/47 | 80.18% | 0.8518 | 3/18 | 0.3191 | 2/4 |
| `tuned` | 38/47 | 76.75% | 0.8258 | 2/18 | 0.2828 | 2/4 |
| `tuned_guard` | 38/47 | 77.32% | 0.8322 | 3/18 | 0.3273 | 2/4 |

| Ngày test | Top-1 khác phiên của cấu hình đã chọn | MRR |
|---|---:|---:|
| 2026-12-01 | 0/7 | 0.1100 |
| 2026-12-02 | 0/2 | 0.0801 |
| 2026-12-03 | 0/2 | 0.2708 |
| 2026-12-04 | 3/7 | 0.6102 |

Trên mốc hardware tháng 11 đã dùng trước đây, cấu hình đã chọn đạt **7/13** Top-1.

### Kết quả các lần thử trước

Trên cùng 47 truy vấn validation và 13 lượt hardware, đối chứng V3 fit lại đạt `36/47` và `6/13`. V5 mean trước khi thêm `light3` đạt `38/47` và `6/13`. Sau lọc `light3`, V5 mean và median cùng đạt `7/13`, với MRR hardware lần lượt là `0,6821` và `0,6949`. Hai cấu hình làm mịn thích nghi cùng đạt `6/13`, nên quy trình hiện tại dùng `light3` cố định. Checkpoint V3 cũ đạt `8/13` và MRR `0,7372` trên tập này.

Trong đợt đối chiếu **1–4/12/2026**, các bản V5 mean và median **trước khi thêm `light3`** cùng đạt `3/18` Top-1 khác phiên. V3 và V4 cũng đạt `3/18`. Trong bài đăng ký–xác minh riêng ngày 4/12, mỗi cấu hình đạt `2/4`. Đây là mốc của đợt đo cũ với các checkpoint đã dùng lúc đó.

| Model đợt 1–4/12 | Top-1 khác phiên | MRR khác phiên | Đăng ký–xác minh |
|---|---:|---:|---:|
| ResCNN64 gốc | 2/18 | 0,2751 | 2/4 |
| V3 | 3/18 | 0,3017 | 2/4 |
| V4 | 3/18 | 0,3013 | 2/4 |
| V5 mean trước lọc light3 | 3/18 | 0,2919 | 2/4 |
| V5 median trước lọc light3 | 3/18 | 0,2860 | 2/4 |

<!-- v5-head-features:start -->
### Benchmark head-only và 36 đặc trưng

Cả ba cấu hình dùng cùng tensor sau `median + light3 + MLP guard`. MLP được fit riêng trên phần train của mỗi fold. `head_only_guard` chỉ cập nhật hai lớp Linear của embedding head, giữ loss và anchor hiện tại. `features36_guard` dùng Euclid trọng số đều trên 36 đặc trưng, với median và IQR fit riêng trên phần train. Không có chiều nào chạm sàn scale `0,05`.

| Cấu hình | Top-1 validation tháng 11 | Macro Recall tháng 11 | MRR tháng 11 | Top-1 khác phiên 1–4/12 | MRR 1–4/12 | Xác minh 4/12 |
|---|---:|---:|---:|---:|---:|---:|
| `frozen_guard` | **39/47** | **80,18%** | **0,8518** | 3/18 | 0,3191 | 2/4 |
| `head_only_guard` | 38/47 | 77,32% | 0,8306 | 3/18 | 0,3442 | 2/4 |
| `features36_guard` | 8/47 | 15,82% | 0,3180 | **6/18** | **0,4431** | **3/4** |

Validation tháng 11 chọn `frozen_guard` trước khi mở test tháng 12. Trên 18 truy vấn khác phiên tháng 12, bộ 36 đặc trưng sửa thêm **3 lượt** đã đoán sai, gồm một lượt Tài và hai lượt Huy, đồng thời giữ đúng cả 3 lượt đã đúng. Với xác minh ngày 4/12, nó sửa cả hai lượt Tài và làm sai một lượt Dương từng đúng. Head-only giữ đúng cùng các UUID với V5 trên cả hai giao thức tháng 12.

**Giới hạn so sánh.** Có **63/68 lượt archive** trùng UUID hoặc hash với kho tham chiếu của CNN gốc, và **5 ngày** archive trùng ngày encoder đã học. Kho tham chiếu có 81 lượt. Báo cáo encoder ghi 77 lượt học, nên số trùng này chỉ xác nhận giao với kho tham chiếu. Kết quả validation tháng 11 chịu ảnh hưởng của encoder huấn luyện trước. Test tháng 12 được giữ ngoài mọi bước fit và chọn cấu hình trong lần chạy này.

Chạy lại qua `python -B -m models_v5.benchmark_head_features` bằng môi trường Python của dự án. Chương trình xuất `metrics.json`, `validation_by_uuid.csv`, `december_by_uuid.csv`, `rank_changes.csv` và `integrity_checks.json` dưới `runtime/v5_head_features_benchmark`.
### Bộ ba mẫu Tài đạt cosine ≥ 0,80 với V5

| Mẫu A | Mẫu B | Điều kiện | Cosine V5 |
|---|---|---|---:|
| 72e8f501 | 031ec545 | Khác ngày | **0.8566** |
| 72e8f501 | 2c98945e | Khác ngày | **0.8641** |
| 031ec545 | 2c98945e | Cùng ngày | **0.8082** |

[Mẫu 72e8f501](#mau-07) và [mẫu 031ec545](#mau-09) đã có ảnh trong bộ 10 lượt test. Mẫu 2c98945e có thêm một cặp ảnh dưới đây. Cả ba cặp trực tiếp đều vượt 0,80. Đây là điểm của nhóm cùng người đã biết nhãn. Trong đối sánh 04→03, mẫu 2c98945e vẫn xếp Tuấn trên Tài với cosine 0,8774 so với 0,8641.

**Data gốc · 2c98945e**

![Data gốc của Tài 2c98945e](tai_2c98945e/data_goc.png)

**Data sau xử lý · 2c98945e**

![Data sau xử lý của Tài 2c98945e](tai_2c98945e/data_sau_xu_ly.png)

<!-- v5-head-features:end -->

## Đồ thị của 10 mẫu tháng 12

Có **10 lượt minh họa**. Mẫu được chọn theo ngày và drift nền, có cả lượt đúng, sai hoặc thiếu ứng viên. Ảnh gốc có BASELINE và EXPOSURE. Ảnh sau xử lý vẽ đúng 120 điểm EXPOSURE đưa vào CNN. Cả hai dùng mốc thời gian `0 s` tại đầu EXPOSURE.

| Mẫu | Người | Ngày thu | Drift nền | Cảnh báo |
|---|---|---|---:|---:|
| [Mẫu 1](#mau-01) | chau | 2026-12-01 | 0.76% | 0 |
| [Mẫu 2](#mau-02) | toan | 2026-12-01 | 2.20% | 1 |
| [Mẫu 3](#mau-03) | son | 2026-12-01 | 0.97% | 0 |
| [Mẫu 4](#mau-04) | Anh | 2026-12-02 | 1.49% | 0 |
| [Mẫu 5](#mau-05) | Anh | 2026-12-02 | 2.54% | 0 |
| [Mẫu 6](#mau-06) | tuan | 2026-12-03 | 0.89% | 0 |
| [Mẫu 7](#mau-07) | Tài | 2026-12-03 | 1.66% | 0 |
| [Mẫu 8](#mau-08) | Huy | 2026-12-04 | 1.10% | 0 |
| [Mẫu 9](#mau-09) | Tài | 2026-12-04 | 5.74% | 1 |
| [Mẫu 10](#mau-10) | Dương | 2026-12-04 | 1.24% | 1 |

<a id="mau-01"></a>

### Mẫu 1 — chau

Ngày thu 2026-12-01 · UUID `47add980-75a2-4beb-9941-105052018906` · Drift **0.76%** · 0 cảnh báo.

Lượt minh họa tín hiệu thiếu ứng viên phù hợp để tính Top-1.

**Data gốc**

![Data gốc mẫu 1](mau_01/data_goc.png)

**Data sau xử lý**

![Data sau xử lý mẫu 1](mau_01/data_sau_xu_ly.png)

[CSV data gốc](mau_01/data_goc.csv) · [CSV data sau xử lý](mau_01/data_sau_xu_ly.csv)

---


<a id="mau-02"></a>

### Mẫu 2 — toan

Ngày thu 2026-12-01 · UUID `8a08f4ec-1276-4b72-9432-3767bb799f26` · Drift **2.20%** · 1 cảnh báo.

Đối sánh khác phiên. Model xếp **Huy** hạng 1 với cosine **0.916**. Hạng đầu tiên của mẫu đúng là **8**, margin **-0.114**.

**Data gốc**

![Data gốc mẫu 2](mau_02/data_goc.png)

**Data sau xử lý**

![Data sau xử lý mẫu 2](mau_02/data_sau_xu_ly.png)

[CSV data gốc](mau_02/data_goc.csv) · [CSV data sau xử lý](mau_02/data_sau_xu_ly.csv)

---


<a id="mau-03"></a>

### Mẫu 3 — son

Ngày thu 2026-12-01 · UUID `9189b8d3-35fb-40d1-8097-9c78b1ed064f` · Drift **0.97%** · 0 cảnh báo.

Lượt minh họa tín hiệu thiếu ứng viên phù hợp để tính Top-1.

**Data gốc**

![Data gốc mẫu 3](mau_03/data_goc.png)

**Data sau xử lý**

![Data sau xử lý mẫu 3](mau_03/data_sau_xu_ly.png)

[CSV data gốc](mau_03/data_goc.csv) · [CSV data sau xử lý](mau_03/data_sau_xu_ly.csv)

---


<a id="mau-04"></a>

### Mẫu 4 — Anh

Ngày thu 2026-12-02 · UUID `2ed1de02-baf7-4a47-ab09-a2df267a14d5` · Drift **1.49%** · 0 cảnh báo.

Lượt minh họa tín hiệu thiếu ứng viên phù hợp để tính Top-1.

**Data gốc**

![Data gốc mẫu 4](mau_04/data_goc.png)

**Data sau xử lý**

![Data sau xử lý mẫu 4](mau_04/data_sau_xu_ly.png)

[CSV data gốc](mau_04/data_goc.csv) · [CSV data sau xử lý](mau_04/data_sau_xu_ly.csv)

---


<a id="mau-05"></a>

### Mẫu 5 — Anh

Ngày thu 2026-12-02 · UUID `60bffe0e-24fd-4833-8a65-8c9b888f40c9` · Drift **2.54%** · 0 cảnh báo.

Lượt minh họa tín hiệu thiếu ứng viên phù hợp để tính Top-1.

**Data gốc**

![Data gốc mẫu 5](mau_05/data_goc.png)

**Data sau xử lý**

![Data sau xử lý mẫu 5](mau_05/data_sau_xu_ly.png)

[CSV data gốc](mau_05/data_goc.csv) · [CSV data sau xử lý](mau_05/data_sau_xu_ly.csv)

---


<a id="mau-06"></a>

### Mẫu 6 — tuan

Ngày thu 2026-12-03 · UUID `2e59955b-146d-40a4-83d7-5f554e75bd17` · Drift **0.89%** · 0 cảnh báo.

Lượt minh họa tín hiệu thiếu ứng viên phù hợp để tính Top-1.

**Data gốc**

![Data gốc mẫu 6](mau_06/data_goc.png)

**Data sau xử lý**

![Data sau xử lý mẫu 6](mau_06/data_sau_xu_ly.png)

[CSV data gốc](mau_06/data_goc.csv) · [CSV data sau xử lý](mau_06/data_sau_xu_ly.csv)

---


<a id="mau-07"></a>

### Mẫu 7 — Tài

Ngày thu 2026-12-03 · UUID `72e8f501-2b55-417f-b153-3fdd58e655b7` · Drift **1.66%** · 0 cảnh báo.

Đối sánh khác phiên. Model xếp **chau** hạng 1 với cosine **0.952**. Hạng đầu tiên của mẫu đúng là **24**, margin **-0.444**.

**Data gốc**

![Data gốc mẫu 7](mau_07/data_goc.png)

**Data sau xử lý**

![Data sau xử lý mẫu 7](mau_07/data_sau_xu_ly.png)

[CSV data gốc](mau_07/data_goc.csv) · [CSV data sau xử lý](mau_07/data_sau_xu_ly.csv)

---


<a id="mau-08"></a>

### Mẫu 8 — Huy

Ngày thu 2026-12-04 · UUID `2c413eba-6fbb-4375-9fe9-1addd5641ed7` · Drift **1.10%** · 0 cảnh báo.

Đối sánh khác phiên. Model xếp **Phúc** hạng 1 với cosine **0.945**. Hạng đầu tiên của mẫu đúng là **2**, margin **-0.005**.

**Data gốc**

![Data gốc mẫu 8](mau_08/data_goc.png)

**Data sau xử lý**

![Data sau xử lý mẫu 8](mau_08/data_sau_xu_ly.png)

[CSV data gốc](mau_08/data_goc.csv) · [CSV data sau xử lý](mau_08/data_sau_xu_ly.csv)

---


<a id="mau-09"></a>

### Mẫu 9 — Tài

Ngày thu 2026-12-04 · UUID `031ec545-959e-47c8-8818-896de6b7893a` · Drift **5.74%** · 1 cảnh báo.

Xác minh với kho đăng ký. Model xếp **Phúc** hạng 1 với cosine **0.817**. Hạng đầu tiên của mẫu đúng là **3**, margin **-0.421**.

**Data gốc**

![Data gốc mẫu 9](mau_09/data_goc.png)

**Data sau xử lý**

![Data sau xử lý mẫu 9](mau_09/data_sau_xu_ly.png)

[CSV data gốc](mau_09/data_goc.csv) · [CSV data sau xử lý](mau_09/data_sau_xu_ly.csv)

---


<a id="mau-10"></a>

### Mẫu 10 — Dương

Ngày thu 2026-12-04 · UUID `ae4c9651-3b88-44b9-bd4a-f48601319d45` · Drift **1.24%** · 1 cảnh báo.

Xác minh với kho đăng ký. Model xếp **Dương** hạng 1 với cosine **0.910**. Hạng đầu tiên của mẫu đúng là **1**, margin **+0.209**.

**Data gốc**

![Data gốc mẫu 10](mau_10/data_goc.png)

**Data sau xử lý**

![Data sau xử lý mẫu 10](mau_10/data_sau_xu_ly.png)

[CSV data gốc](mau_10/data_goc.csv) · [CSV data sau xử lý](mau_10/data_sau_xu_ly.csv)

---

## Cách dùng

Chạy từ thư mục gốc của workspace bằng môi trường Python có PyTorch.

```powershell
& 'D:/PBL6/.venv/Scripts/python.exe' -B -m models_v5.final --report-only
```

Dùng `--inspect <thư-mục-lượt>` để xuất tín hiệu trước/sau của một lượt. Dùng `--clean-root data_clean` để train lại cùng pipeline và lưu kết quả dưới `runtime/v5_clean`.
