# RoboNose — Học khoảng cách trên Features36 để nhận diện người lạ

**Kết quả.** Triplet trọng số 36 chiều làm giảm số lượt quen được đề cử đúng từ **6/11 với Euclid xuống 2/11** trên test khác phiên ngày 1–4/12/2026. Không fold nào tìm được ngưỡng Triplet vừa nhận đúng ít nhất một lượt trên calibration vừa giữ giới hạn lỗi, nên Triplet trả `UNCALIBRATED` cho cả **22 lượt khác phiên**. Giữ **V4 capped** làm mốc với **3/11 quen đúng, 0/11 lạ lọt, 0/11 quen sai tên** trên gallery gốc.

## Kiến trúc và cách train

```mermaid
flowchart LR
    A[Raw trial qua QC] --> B[Baseline pre30 và chuẩn hóa std_base]
    B --> C[Đưa tín hiệu về thang của encoder cũ]
    C --> D[Features36 đã chuẩn hóa]
    D --> E[Nhân từng chiều với căn trọng số Triplet]
    E --> F[Khoảng cách nhỏ nhất tới reference của từng người]
    F --> G[Ứng viên gần nhất và margin tới người kế]
    G --> H{Qua bán kính và margin đã hiệu chuẩn?}
    H -->|Có| I[Trả tên ứng viên]
    H -->|Trượt hoặc thiếu ngưỡng| J[Không trả tên và ghi lý do]
```

1. **Tiền xử lý.** Dùng đúng nhánh `pre30/std_base` của Features36 hiện hành. Baseline là median các điểm hợp lệ trong 30 giây trước exposure nếu đủ mẫu cùng đường khí. Khi thiếu, lấy median 30 điểm cuối BASELINE. Với các kênh điện áp và độ ẩm, đáp ứng là `exposure − baseline`. Với BME gas, dùng `ln(exposure/baseline)`. Chia cho độ lệch chuẩn kênh trong BASELINE, tính trên miền log cho BME gas. Sàn độ lệch chuẩn lần lượt là `0,000375` cho bốn kênh analog, `0,001` cho log gas và `0,05` cho độ ẩm. Dùng hiệu chỉnh theo median và IQR, chuẩn hóa đầu vào và chuẩn hóa Features36 đã lưu trong checkpoint.
2. **Vector 36 chiều.** Sáu kênh, mỗi kênh cho sáu đặc trưng gồm median của bốn đoạn 30 điểm exposure, `Q90 − Q10` và hệ số dốc theo trục thời gian chuẩn hóa `[-1, 1]`. Cả Euclid và Triplet nhận cùng vector.
3. **Metric.** Học 36 trọng số dương, có trung bình bằng 1. Ánh xạ `z_k = √w_k · x_k` rồi tính Euclid trên `z`, tương đương `d(x,y) = √Σ w_k(x_k−y_k)²`. Euclid gốc dùng toàn bộ `w_k = 1`. Biến thể *Triplet shrink 25%* dùng `w'_k = 0,75 + 0,25w_k` làm đối chứng mức độ thay đổi khoảng cách. Chỉ học trọng số, giữ nguyên checkpoint và bộ trích xuất Features36.
4. **Train.** Tái dùng `DiagonalEncoder` và cách chọn negative của benchmark Triplet cũ. Dùng 68 lượt của 9 người từ 7 ngày tháng 11. Có 47 anchor với positive hợp lệ và 290 cặp positive có hướng cùng người khác ngày/phiên. Ưu tiên negative khác người nằm ngay trong khoảng margin so với positive, rồi dùng negative gần nhất nếu thiếu. Loss là `max(0, D(a,p) − D(a,n) + 0,2)` cộng `0,03 × mean(log(w)²)`. `D` là khoảng cách bình phương chia median khoảng cách bình phương Euclid của cặp khác người trong train. AdamW chạy 80 epoch, learning rate `0,03`, seed `42`.
5. **Open-set.** Khoảng cách của một người là khoảng cách nhỏ nhất tới các reference của người đó. Chọn ứng viên có khoảng cách `d1` nhỏ nhất, tính margin `d2−d1` với *danh tính khác* gần thứ hai. Chỉ trả tên khi `d1 ≤ R` và `d2−d1 ≥ M`. Chọn `R/M` trên các ngày calibration của từng fold, tối đa lượt quen xác nhận đúng trong giới hạn FPIR và 0 lượt quen sai tên trên calibration. Khi không tìm được cấu hình nhận đúng ít nhất một lượt, trả `UNCALIBRATED`. V4 giữ quy tắc hiệu chuẩn capped hiện hành làm mốc.

## Kết quả test ngày 1–4/12/2026

Train metric dùng archive tháng 11. Tháng 12 chỉ dùng cho calibration và test theo fold giữ riêng ngày. Trong nhóm khác phiên, loại reference thuộc ngày/phiên giữ lại. Mỗi lượt đã đăng ký có bản lạ giả lập bằng cách bỏ toàn bộ reference của chính danh tính đó. Lượt cùng phiên và 7 lượt Huy ngoài gallery được chấm riêng. Fold 4/12 có 0 cặp khác phiên do thiếu reference hợp lệ của người đo.

| Model, gallery gốc khác phiên | Đề cử Top-1 đúng / 11 | Quen xác nhận đúng / 11 | Lạ bị gán tên / 11 | Quen sai tên / 11 | Thiếu ngưỡng / 22 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| V4 capped | 6 | 3 | 0 | 0 | 0 |
| Features36 + Euclid | 6 | 0 | 1 | 1 | 8 |
| Features36 + Triplet | 2 | 0 | 0 | 0 | 22 |
| Features36 + Triplet shrink 25% | 5 | 0 | 1 | 1 | 8 |

Các số đếm trên gallery gốc khác phiên giống nhau ở bốn target calibration 0%, 10%, 25% và 50%. Ở target 25%, V4 nhận đúng **2/7 lượt quen ngày 1/12**, **1/2 ngày 2/12** và **0/2 ngày 3/12**. Hai bản Euclid và shrink cùng gán nhầm `23a4ca54` thành Huy ở fold 1/12, một lần ở chế độ đã đăng ký và một lần ở chế độ lạ giả lập.

| Kiểm tra riêng, target 25% | V4 capped | Euclid | Triplet | Triplet shrink 25% |
| --- | ---: | ---: | ---: | ---: |
| Quen cùng phiên được xác nhận đúng | 1/4 | 0/4 | 0/4 | 0/4 |
| Lượt Huy ngoài gallery bị gán tên | 0/7 | 2/7 | 0/7, thiếu ngưỡng cả 7 | 1/7 |
| Khác phiên, tối đa 2 reference/người | 2 · 0 · 0 | 0 · 1 · 1 | 0 · 0 · 0, thiếu ngưỡng cả 22 | 0 · 1 · 1 |
| Khác phiên, tối đa 4 người × 2 reference | 3 · 1 · 0 | 0 · 0 · 0 | 0 · 0 · 0 | 0 · 0 · 0 |

Hai hàng stress gallery dùng thứ tự **quen đúng · lạ bị gán tên · quen sai tên**. Ở gallery thu gọn 4 người, Triplet có 18/22 lượt khác phiên thiếu ngưỡng và gán tên cho 2/7 lượt Huy khi chấm nhóm ngoài gallery riêng. Vì thế `0/11` lạ lọt trong một cấu hình không đủ để đánh giá khả năng từ chối người lạ.

## Vì sao metric yếu

![Khoảng cách tới đúng người và tới người khác gần nhất trước và sau khi học metric](runtime/ensemble/open_set_december/metric_learning_distances.png)

Mỗi điểm là một lượt quen khác phiên. Trục ngang là khoảng cách tới reference gần nhất của đúng người, trục dọc là khoảng cách tới người khác gần nhất. Điểm nằm **trên** đường chéo có reference đúng gần hơn. Đây là khoảng cách đo trên test, không phải minh họa cụm giả lập.

- **Yếu ngay ở bước chọn người.** Trung vị của `d_người khác − d_đúng người` trên tháng 12 chuyển từ **+0,026** với Euclid thành **−0,545** với Triplet. Lùi 75% về Euclid cho **−0,108** và lấy lại Top-1 từ 2/11 lên 5/11. Trên 47 truy vấn khác ngày/phiên thuộc chính archive đã dùng để học, cả Euclid lẫn Triplet chỉ đề cử đúng 8/47 dù Triplet cải thiện nhẹ margin trung vị từ −1,276 lên −1,178. Cải thiện nhẹ trong archive chưa chuyển thành thứ hạng danh tính tốt hơn. Chưa tách riêng được tác động của chuyển tháng, phiên và drift cảm biến.
- **Khoảng cách ngắn hơn chưa chắc phân biệt tốt hơn.** Với Tài `711de148`, khoảng cách đúng giảm **3,658 → 3,385**, nhưng khoảng cách tới đối thủ cũng giảm **4,293 → 4,016**, khiến margin gần như cũ **0,635 → 0,632**. Với Tài `72e8f501`, margin còn giảm **0,227 → 0,086**. Lượt lạ giả lập `6eb8bd81` vẫn được đề cử Tuấn và cũng tiến gần hơn, **3,738 → 3,421**. Bán kính đơn lẻ khó tách hai trường hợp khi khoảng cách sát như vậy.
- **Hiệu chuẩn phát hiện vấn đề thay vì che đi bằng 0 false accept.** Với Triplet trên gallery gốc, quét bán kính/margin không cho ra cấu hình nhận được ít nhất một known mà vẫn giữ ràng buộc calibration ở mọi fold. Do đó 0 lượt lạ bị gán tên ở đây đi kèm 0 lượt được xác nhận. Metric đường chéo chỉ đổi độ nặng của từng chiều và không biểu diễn tương tác giữa kênh hoặc biến đổi theo phiên.

## Tái lập và bàn giao

Benchmark tái lập **222 quyết định V4** từ trace đã lưu. **16 unit test open-set đã qua**, trong đó 3 test mới cho khoảng cách có trọng số, margin giữa hai danh tính và hiệu chuẩn. Model lưu 36 trọng số, biến thể shrink, thông số train và chuẩn hóa đi kèm. Ngưỡng theo fold nằm trong file kết quả để đối chiếu thí nghiệm. Chưa dùng các trọng số này cho web hay test độc lập trên người lạ mới.

```powershell
& 'D:/PBL6/.venv/Scripts/python.exe' -B -m scripts.benchmark_open_set_metric
& 'D:/PBL6/.venv/Scripts/python.exe' -B -m unittest discover -s tests -p 'test_open_set*.py' -v
```

- [Code benchmark](scripts/benchmark_open_set_metric.py) và [unit test](tests/test_open_set_metric.py)
- [Model và trọng số](runtime/ensemble/open_set_december/metric_learning_model.json)
- [Kết quả theo fold, cấu hình và UUID](runtime/ensemble/open_set_december/metric_learning_results.json)
