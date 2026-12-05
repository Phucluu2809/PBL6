# RoboNose — Khuyết điểm hiện tại của MLP V5 và model

Ghi nhận ngày **05/12/2026**. Checkpoint hiện tại là `frozen_guard`, gồm V5 median + `light3`, MLP giới hạn đường bù bằng MAD theo từng kênh và ResCNN64 đóng băng. Các phần sau tách kết quả mới khỏi chẩn đoán của checkpoint V5 trước khi thêm `guard`. Kiến trúc, công thức và 10 đồ thị test nằm trong [báo cáo chính](BAO_CAO_MLP_V5_FINAL.md).

## 1. Kết quả thử model mới

Chọn cấu hình trên validation tháng 11. Cả bốn ngày 1–4/12 chỉ dùng sau khi chốt. `frozen_guard` đạt **39/47**, Macro Recall **80,18%**, so với **38/47** và **78,18%** của V5 cũ. Trên test tháng 12, cả hai đạt **3/18** khác phiên. MRR tăng từ **0,2942** lên **0,3191**. Kịch bản đăng ký–xác minh ngày 4/12 giữ **2/4**.

- Mở **Residual 3 và embedding head** đã cập nhật **123.584/168.960 tham số** của ResCNN64. Nhánh fine-tune với `guard` đạt **38/47** trên validation và **3/18** tháng 12. MRR tháng 12 **0,3273** cao hơn `frozen_guard`, nhưng kết quả này được xem sau khi chọn, nên checkpoint vẫn giữ encoder đóng băng. Nhánh fine-tune không `guard` đạt **2/18** trên tháng 12. Trên mốc hardware tháng 11, hai nhánh fine-tune đạt **4/13** và **5/13**, trong khi `frozen_guard` đạt **7/13**.
- Kết quả khác phiên của `frozen_guard` chỉ đúng ở nhóm **Huy 3/7**. Tài **0/4** và Toàn **0/7**. Hai lượt xác minh đúng ngày 4/12 là Dương và Phúc. Cả hai lượt Tài đều sai. Model hiện chưa có ngưỡng từ chối người lạ đã hiệu chuẩn.
- Mức bù trên lượt Phúc `852e9296` giảm từ **0,329** xuống **0,210**. Cosine embedding so với trước MLP tăng từ **0,101** lên **0,431**, nhưng lượt đúng vẫn đứng hạng 4. Lượt Tài `56b6a5d4` có margin cải thiện từ **−0,145** lên **−0,125** và vẫn sai Top-1. `guard` giảm mức biến dạng ở ca Phúc, chưa giải quyết thứ hạng của hai ca lỗi.
- Trong 44 lượt hợp lệ của tháng 12, **792/1.584** giá trị trung vị cửa sổ vượt miền `±4` khi dùng thống kê tháng 11. `guard` giới hạn đầu ra MLP. Vấn đề lệch phân phối ở đầu vào vẫn còn.

[Bảng đánh giá mới](BAO_CAO_MLP_V5_FINAL.md#test-và-đánh-giá) · [Kết quả chi tiết theo UUID](metrics.json)

## 2. Kết quả kiểm tra theo từng bước trước khi thêm guard

Các cấu hình dưới đây dùng cùng 13 lượt hardware, cùng ứng viên khác phiên và cùng ResCNN64. Mỗi hàng chỉ thay đổi bước xử lý tín hiệu hoặc bộ hiệu chỉnh được nạp.

| Đầu vào ResCNN64 | Top-1 | Phúc | Tài | MRR |
|---|---:|---:|---:|---:|
| Trừ nền và chuẩn hóa | 7/13 | 5/8 | 2/5 | 0,6692 |
| Thêm `light3` | 7/13 | 5/8 | 2/5 | 0,6821 |
| Thêm MLP V5 | 7/13 | 6/8 | 1/5 | 0,6949 |
| `light3` và checkpoint MLP V3 cũ | 8/13 | 6/8 | 2/5 | 0,7372 |

V5 cải thiện hạng trung bình so với chỉ dùng `light3`. Top-1 tổng giữ ở 7/13 vì Phúc tăng một lượt đúng và Tài giảm một lượt đúng. Trên đợt 1–4/12, checkpoint V5 cuối và V3 cùng đúng **3/18** khi đối sánh khác phiên, với MRR lần lượt **0,2942** và **0,3017**. Cả hai đúng **0/4** truy vấn của Tài trong phép thử đó. Bảng tháng 12 trong báo cáo chính trình bày đợt chạy trước với V5 chưa có `light3`. [Chỉ số chính và kết quả theo người](metrics.json)

## 3. Các khuyết điểm đã quan sát trước khi thêm guard

### Đường bù có thể làm embedding đổi hướng mạnh

- Lượt Phúc `852e9296-b978-4f6c-bfb2-dd4cf778bbfb` từ đúng hạng 1 sau `light3` xuống hạng 4 sau MLP V5. Cosine giữa embedding trước và sau MLP của chính lượt này chỉ còn **0,101**. Mức bù tuyệt đối lớn nhất là **0,329** đơn vị chuẩn hóa, trong giới hạn **0,5**. [Danh sách lượt Phúc tháng 11](../../../BAO_CAO_AI_ROBONOSE.md#53-đối-sánh-cùng-người--tài-phúc-và-dương-trong-hardware)
- Lượt Tài `56b6a5d4-af97-4447-a0b0-df674d9f133c` đứng đúng hạng 1 với `light3`. Khi bật MLP cho cả truy vấn và kho ứng viên, điểm của ứng viên cùng người tốt nhất tăng từ **0,291** lên **0,322**. Điểm của ứng viên khác người tốt nhất tăng từ **0,143** lên **0,467**, và lượt Phúc ở trên lên hạng 1. [Danh sách lượt Tài tháng 11](../../../BAO_CAO_AI_ROBONOSE.md#53-đối-sánh-cùng-người--tài-phúc-và-dương-trong-hardware)
- Loss hiện phạt mức thay đổi trên **tín hiệu**, đồng thời dùng cross-entropy và contrastive khác ngày. Điều tra trên cho thấy một đường bù nằm trong giới hạn vẫn có thể làm thứ hạng đảo mạnh. [Mã huấn luyện và loss](../../../models_v2/improve.py#L79)

### Đặc trưng nền ở hardware lệch so với tập học

- Trong **36 đặc trưng trung vị theo cửa sổ** của mỗi lượt, tập học có **0/2.448** giá trị vượt ngưỡng chuẩn hóa `±4`, còn hardware có **150/468** giá trị vượt ngưỡng và bị chặn. Các vị trí vượt ngưỡng tập trung ở A0, A2 và A3.
- Cả **5 lượt hardware của Tài** đều có **18/36** đặc trưng cửa sổ bị chặn. V5 chỉ học từ **5 lượt Tài** ở phòng Tài và E205, còn các lượt hardware của Tài được thu ở E304 và F209. Khi nhiều giá trị cùng bị đưa về `−4` hoặc `+4`, MLP mất thông tin về độ lớn chênh lệch giữa những giá trị đó.
- Quan sát này xác nhận lệch phân phối ở đầu vào MLP. Mức đóng góp riêng của clipping vào số lượt nhận sai vẫn cần một phép thử có đối chứng. [Mã đặc trưng và nạp checkpoint](../../preprocessing.py) · [Chuẩn hóa và chặn đầu vào MLP](../../../models_v2/learned.py#L41)

### Dữ liệu và phép chấm còn hạn chế

- V5 học trên **68 lượt thuộc 9 nhãn**. Phúc có 4 lượt trong cùng một ngày và một phiên, nên loss contrastive khác ngày thiếu cặp dương cho nhãn này. Tài có 5 lượt từ ba phiên. Checkpoint V3 cũ fit trên **93 lượt**. Phép đối chiếu hai checkpoint phản ánh cả thiết kế bộ hiệu chỉnh lẫn tập học khác nhau.
- Validation giữ riêng từng ngày khi fit MLP. Một số ngày trong archive từng được dùng để học ResCNN64 gốc. Tập 13 lượt hardware cũng đã được xem qua nhiều vòng thử nghiệm. Các kết quả hiện tại phù hợp để so cấu hình và tìm ca lỗi. Cần phiên mới để xác nhận khả năng tổng quát.
- `data_clean` chỉ giữ các lượt V3 nhận diện đúng. Khi dùng để train lại, cần giữ riêng tập đánh giá **trước khi lọc** để tập đánh giá vẫn có cả lượt khó và các điều kiện thu mà V3 xử lý kém. [Báo cáo tập học V3](../../../models_v3/identity_report.json) · [Báo cáo lọc dữ liệu](../../../data_clean/BAO_CAO_LOC_DATA_V3.md)

## 4. Những điều còn cần kiểm chứng

**Hiệu chỉnh V5 và ResCNN64 đóng băng có thể chưa phối hợp tốt khi nền đổi phiên hoặc đổi phòng.** Hai bằng chứng trực tiếp là đặc trưng nền bị chặn nhiều trên hardware và một số embedding đổi hướng mạnh sau khi cộng đường bù. Vì V3 dùng cùng ResCNN64 và vẫn đạt 8/13, dữ liệu hiện tại chưa tách được lỗi riêng của CNN khỏi lỗi của MLP và lệch tập học.

Thử nghiệm đã so encoder đóng băng và mở khối cuối trên cùng dữ liệu. Kết quả chưa cho thấy nên mở khóa encoder với cấu hình fine-tune hiện tại. Để tách lỗi do lệch nền khỏi lỗi của encoder, có thể kiểm tra lại scaler đầu vào MLP theo phiên/phòng với CNN cố định, rồi so với phương án chỉ mở embedding head. Cần các phiên mới có cùng người ở nhiều phòng và người khác nhau trong cùng điều kiện thu. Báo riêng Top-1, MRR theo người và `margin = cosine cùng người cao nhất − cosine khác người cao nhất`, đặc biệt cho Tài và Toàn. [Mã fine-tune model](../../encoder.py) · [Mã giữ riêng ngày 1–4/12](../../december.py)

## 5. Bổ sung sau benchmark head-only và 36 đặc trưng

- Chỉ mở embedding head đã cập nhật **41.152 tham số**. So sánh tensor xác nhận mọi lớp bên ngoài head giữ nguyên. Head-only mất một lượt đúng của Toàn trên validation, từ **5/7 xuống 4/7**. Trên tháng 12, MRR khác phiên tăng từ **0,3191** lên **0,3442**, với cùng **3/18 UUID đúng**.
- Ranking loss có **356/544 lượt đi qua batch đủ cặp khác phiên** ở lần fit toàn archive. Với Tài, tỷ lệ là **29/40**. Phúc có **0/32** vì toàn bộ lượt train của nhãn này nằm trong một phiên. Kết quả theo fold và theo nhãn nằm trong `integrity_checks.json` của benchmark.
- Bộ 36 đặc trưng đạt **6/18** khác phiên tháng 12, gồm **Huy 5/7**, **Tài 1/4**, **Toàn 0/7**. Validation tháng 11 chỉ đạt **8/47**. Chênh lệch giữa hai tập và phần giao với kho tham chiếu CNN gốc khiến việc chọn model theo một bảng duy nhất dễ thiên lệch.
- Checkpoint chính vẫn là `frozen_guard`. Bộ 36 đặc trưng là ứng viên để đối chiếu trong đợt thu mới với các người đã biết qua nhiều phòng. [Bảng kết quả đầy đủ](BAO_CAO_MLP_V5_FINAL.md#benchmark-head-only-và-36-đặc-trưng) · [Mã benchmark](../../benchmark_head_features.py)

## 6. Kiến trúc, tiền xử lý và ảnh đối chiếu

Các sơ đồ và ảnh dưới đây dùng checkpoint V5 đóng băng với MLP guard, cùng với báo cáo chính.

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
