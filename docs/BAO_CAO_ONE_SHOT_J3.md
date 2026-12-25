# RoboNose J3 · Kết quả kiểm nghiệm trên dữ liệu thật

**Khuyến nghị giữ Gallery trên Pi.** J3 đúng 5/13 lượt sau đăng ký, V4 và Gallery cùng đúng 7/13. J3 sửa Phúc 3 ngày 18 mà cả hai mốc bỏ sót, nhưng sai cả 6 lượt ngày 19. Chưa có phiên độc lập đủ 3–4 mẫu mỗi người. Mục tiêu 6/6 hoặc 9/9 chưa được xác nhận.

## Demo theo từng ngày · đăng ký lại khi đổi phiên

Mỗi ngày dưới đây là một phiên riêng. Lấy Dương 1, Phúc 1, Tài 1 làm chuẩn, khóa bộ chuẩn và chỉ nhận diện các lượt bắt đầu sau khi hoàn tất cả ba lượt đăng ký. Mỗi lượt được đoán độc lập. Đây là kết quả chấm lại các dự đoán đã lưu, đối chiếu session_id, hash, giờ kết thúc và nhãn thật. Không ghép mẫu giữa các ngày. Bảng xếp hạng tổng chỉ dùng tham khảo.

| Phiên | Số mẫu thường D/P/T | Gallery | V4 | Siamese | G | J3 | Cao nhất trong 12 model |
|---|---|---:|---:|---:|---:|---:|---|
| 04/12 | 2/2/3 | **4/4** | 3/4 | 1/4 | 2/4 | 3/4 | Gallery |
| 18/12 | 2/3/2 | 1/3 | 1/3 | **3/3** | 1/3 | 2/3 | Siamese |
| 19/12 | 3/4/2 | 2/6 | **3/6** | 2/6 | **3/6** | 0/6 | V4 và G |

**04/12.** Gallery nhận đúng Dương 2, Phúc 2, Tài 2 và Tài 3. V4 nhầm Phúc 2 thành Tài. Gas cuối pha của Phúc 2 gần Phúc 1 (−7,70 và −7,80), còn A3 gần Tài 1 hơn. J3 giữ đúng Phúc 2 nhưng nhầm Tài 2 thành Dương. Bỏ nhóm động học sửa được ca này khi chấm lại.

**18/12.** Phúc 2 đo lúc 16:21:17, trước Tài 1 nên chỉ dùng cho phân tích offline. Trên ba lượt sau đăng ký, Gallery và V4 đều gọi cả ba là Tài. J3 sửa Phúc 3 nhưng vẫn nhầm Dương 2. A3 của Dương từ −20,81 mV ở chuẩn xuống còn −2,06 mV về độ lệch so với nền. Siamese đúng cả ba lượt nhưng chỉ đúng 1/4 ngày 04.

**19/12.** Ba chuẩn đầu được giữ nguyên. Tài 2 có tên chứa dk nhưng được coi là truy vấn theo quy tắc chọn chuẩn đầu. Lượt cà phê lúc 21:40:22 chỉ giữ trong dòng thời gian.

| Giờ | Người thật | V4 | Gallery | J3 |
|---|---|---|---|---|
| 21:07:34 | Dương 2 | Phúc | Phúc | Phúc |
| 21:14:39 | Phúc 2 | Phúc | Dương | Dương |
| 21:22:10 | Phúc 3 | Phúc | Phúc | Tài |
| 21:31:20 | Dương 3 | Phúc | Phúc | Tài |
| 21:47:47 | Phúc 4 | Dương | Dương | Dương |
| 21:55:33 | Tài 2 | Tài | Tài | Phúc |

Dương 2 và 3 có A3 cuối pha +27,75 và +26,62 mV, xa Dương 1 (+7,69) và gần Phúc 1 (+35,16) hơn. V4 và Gallery nhầm cả hai thành Phúc. J3 cũng thua trực tiếp Phúc ở cả hai lượt, riêng Dương 3 còn thua Tài. Đây là bằng chứng chuẩn đầu đại diện kém trên A3. Chưa thể kết luận một kênh gây toàn bộ lỗi.

### Nếu demo chỉ kiểm tra một lượt mỗi người

Vẫn giữ chuẩn đầu, chọn truy vấn đầu hoặc cuối của từng người sau đăng ký. Các tập này có thể trùng mẫu. Đây là phép xem lại kết quả, không dùng nhãn để điều chỉnh dự đoán.

| Ngày | Truy vấn đầu → cuối theo D/P/T | Gallery | V4 | Siamese | J3 |
|---|---|---|---|---|---|
| 04 | 2/2/2 → 2/2/3 | 3/3 → 3/3 | 2/3 → 2/3 | 1/3 → 1/3 | 2/3 → 3/3 |
| 18 | 2/3/2 → 2/3/2 | 1/3 → 1/3 | 1/3 → 1/3 | 3/3 → 3/3 | 2/3 → 2/3 |
| 19 | 2/2/2 → 3/4/2 | 1/3 → 1/3 | 2/3 → 1/3 | 2/3 → 1/3 | 0/3 → 0/3 |

Ngày 19 chỉ Dương và Phúc có nhiều hơn một truy vấn. Tài 2 được dùng trong cả hai tập. Chưa có bằng chứng nhận diện tốt dần theo thời gian. Chưa phiên nào đủ 3–4 mẫu cho cả ba người. Model dẫn đầu từng ngày được xác định sau khi biết kết quả, chưa có quy tắc chọn trước cho phiên mới.

[Mã chấm theo phiên](../scripts/oneshot_j3/daily.py) · [Kết quả 12 model, từng giờ và từng mẫu](../runtime/oneshot_j3/20261220_061823_976193/daily.json).

## 1. Kiến trúc và dữ liệu đã khóa

**J3** nhận tín hiệu từ A0 TGS2602, A1 MQ3, A2 MQ135, A3 MQ3 và BME gas. Trừ trung vị 30 giây cuối nền cho analog mV, dùng 100 ln(R/R₀) với R₀ là trung vị điện trở gốc. Từ 120 điểm exposure tạo 40 cột biên độ, 30 trung vị cửa sổ, 30 cột động học và 20 quan hệ. Giữ nguyên biên độ và mốc thời gian. WAIT và phục hồi chỉ dùng giải thích. Không ghép bộ ba truy vấn.

Học trung vị và IQR trên 01–03/12. Trong từng phiên, cân bằng khoảng cách tuyệt đối theo người và cặp người, lấy tỷ số khác/(cùng + khác + ε) rồi co về 0,5 với ba phiên giả định trung tính. Mỗi phiên mới chỉ ghi nhớ một mẫu thật mỗi người. Mỗi cặp có u = r × (0,2 + 0,8s/(s+0,5)), s là độ tách hai chuẩn sau chuẩn hóa. Chia đều trọng số giữa các nhóm còn hợp lệ. Mỗi cặp dùng chung mặt nạ hai chuẩn và truy vấn, tính Manhattan, bỏ phiếu, phá hòa theo tổng margin, khoảng cách toàn cục rồi hash tín hiệu. Không dùng tên, thứ tự hoặc thời gian làm đặc trưng.

**Đối chứng** chạy lại bằng bundle Pi trên máy Windows và trùng snapshot từng nhãn. V4 dùng 6 kênh, nền 60 giây, ResCNN64 ba đường với trọng số 0,6/0,2/0,2. Gallery Z+BME dùng V3/V4/Features36 tỷ lệ 0,15/0,57/0,28 và xử lý BME của Product. Adapter dựng WAIT 30 + 60 giây trong bộ nhớ. Không sửa raw. V4 được đọc từ điểm thành phần của Gallery. Không đo tốc độ trên Pi.

Kiểm kê 69 lượt tháng 12 theo started_at +07:00. Phát triển 30 lượt, 6 người, 4 phiên. Kiểm tra 23 lượt từ 1c932472, ed12c153, 8ab7c99e. Ngày 19 nằm trong thư mục 2026-12-29. Giữ 16 lượt ngoài tập trong timeline gồm 3 lỗi/chưa hoàn tất xuất hoặc sai chế độ, 7 ngoài phiên, 5 blank/khác và 1 cà phê. Không trùng UUID/hash. Tổng số điểm qua biên ngữ cảnh của 23 lượt là 8. Số kênh không hợp lệ / phẳng / điểm bão hòa là 0 / 0 / 0. Cờ UNCONFIGURED không chứng nhận cảm biến đã hiệu chuẩn.

Các pha chính được kiểm tra 60/120 điểm, nhịp 1 Hz ±0,101 giây, SAMPLE, PWM 80%, profile s3_bringup_300_100_t2h2p4.v1. Kênh lỗi bị che theo lượt thay vì bỏ cả lượt. Không nội suy. Chỉ dùng 3 phiên tháng 12 được chỉ định để kiểm tra, không lấy phiên cũ tháng 11 làm xác nhận tương lai.

Mốc h theo A0/A1/A2/A3/gas là 3.516 / 1.078 / 0.375 / 5.156 / 0.907. Cả 120 cột dùng IQR. Cả 120 cột có ba phiên đủ điều kiện, vì phiên chỉ có Sơn thiếu cặp khác người. Độ tin cậy sau co nằm trong 0.420–0.623. Khoảng cách thời gian theo phút, ghi số cặp và min / trung vị / max, cùng người rồi khác người lần lượt là 51 cặp (6.342 / 16.701 / 49.627) và 63 cặp (8.048 / 57.594 / 154.185). Cặp khác người thường cách xa nhau hơn. Độ lặp có thể chứa thông tin trôi theo thời gian. Tài có trong lịch sử nên chưa phải phép thử toàn người lạ.
Thời điểm đỉnh bị che ở 0/150 kênh trên tập phát triển.
Thời điểm đỉnh bị che ở 2/115 kênh trên tập kiểm tra.

## 2. Bảng xếp hạng và giao thức

A đăng ký lượt đầu của từng người, chỉ chấm sau khi đủ ba chuẩn. B chấm tất cả mẫu thường còn lại, thêm Phúc 2 ngày 18 đo trước Tài 1. C chấm mọi bộ chuẩn. D thay một chuẩn trên cùng truy vấn. E dành cho phiên chưa xem. Tài 2 ngày 19 có tên dk nhưng là lượt thứ hai nên được chấm. Mốc kết thúc tính từ started_at cộng chênh thời gian monotonic. Có 0 thay đổi khi dùng mốc hoàn tất thay cho thời điểm bắt đầu chuẩn cuối. C tái sử dụng 23 lượt, ngày 19 chiếm 60%, không phải 240 quan sát độc lập.

Xếp hạng theo số đúng A, đồng hạng khi bằng nhau. B và C là chẩn đoán riêng. Dữ liệu các model cũ lấy từ adaptive_results.json, đối chiếu cùng từng chuẩn, truy vấn, nhãn và hai model mốc. Không xếp biến thể tắt thành phần vào bảng chính.

| Hạng | Model | 04 A | 18 A | 19 A | A | B | C |
|---:|---|---:|---:|---:|---:|---:|---:|
|1|Gallery|4/4|1/3|2/6|7/13|8/14|114/240|
|1|V4|3/4|1/3|3/6|7/13|8/14|117/240|
|3|Proto|3/4|1/3|2/6|6/13|7/14|113/240|
|3|Siam|1/4|3/3|2/6|6/13|6/14|69/240|
|3|G|2/4|1/3|3/6|6/13|7/14|116/240|
|6|Multi|2/4|1/3|2/6|5/13|5/14|62/240|
|6|D|2/4|1/3|2/6|5/13|5/14|59/240|
|6|E|3/4|1/3|1/6|5/13|6/14|115/240|
|6|F|2/4|1/3|2/6|5/13|6/14|74/240|
|6|J3|3/4|2/3|0/6|5/13|6/14|67/240|
|11|Fusion|1/4|1/3|2/6|4/13|5/14|99/240|
|12|Near|2/4|0/3|1/6|3/13|3/14|64/240|

| Model | 04 A | 18 A | 19 A | A | B | C | E |
|---|---:|---:|---:|---:|---:|---:|---|
|V4|3/4|1/3|3/6|7/13|8/14|117/240|Chưa có|
|Gallery|4/4|1/3|2/6|7/13|8/14|114/240|Chưa có|
|J3|3/4|2/3|0/6|5/13|6/14|67/240|Chưa có|

Ma trận có hàng thật và cột dự đoán theo Dương, Phúc, Tài. BA là trung bình recall ba người. TB phiên cho ba ngày trọng lượng bằng nhau. Đúng/có nhãn giữ riêng mẫu số nếu có lỗi. Mỗi lượt A tương ứng 7,69 điểm phần trăm.

| Tập · model | Đúng/tổng | Đúng/có nhãn | Phủ | TB phiên | BA | F1 macro | Recall D/P/T | Min | Trọn phiên | Ma trận |
|---|---|---|---|---|---|---|---|---|---|---|
|A · V4|7/13|7/13|100.0%|52.8%|55.0%|0.502|0.250 / 0.400 / 1.000|25.0%|0/3|1/2/1 · 1/2/2 · 0/0/4|
|A · Gallery|7/13|7/13|100.0%|55.6%|55.0%|0.510|0.250 / 0.400 / 1.000|25.0%|1/3|1/2/1 · 2/2/1 · 0/0/4|
|A · J3|5/13|5/13|100.0%|47.2%|38.3%|0.380|0.250 / 0.400 / 0.500|25.0%|0/3|1/1/2 · 2/2/1 · 1/1/2|
|B · V4|8/14|8/14|100.0%|58.3%|58.3%|0.535|0.250 / 0.500 / 1.000|25.0%|0/3|1/2/1 · 1/3/2 · 0/0/4|
|B · Gallery|8/14|8/14|100.0%|61.1%|58.3%|0.544|0.250 / 0.500 / 1.000|25.0%|1/3|1/2/1 · 2/3/1 · 0/0/4|
|B · J3|6/14|6/14|100.0%|50.0%|41.7%|0.413|0.250 / 0.500 / 0.500|25.0%|0/3|1/1/2 · 2/3/1 · 1/1/2|
|C · V4|117/240|117/240|100.0%|51.2%|50.8%|0.487|0.431 / 0.426 / 0.667|42.6%|0/3|31/17/24 · 40/46/22 · 9/11/40|
|C · Gallery|114/240|114/240|100.0%|51.4%|50.3%|0.476|0.472 / 0.370 / 0.667|37.0%|0/3|34/17/21 · 37/40/31 · 12/8/40|
|C · J3|67/240|67/240|100.0%|40.0%|28.0%|0.275|0.236 / 0.287 / 0.317|23.6%|0/3|17/28/27 · 36/31/41 · 28/13/19|

### So sánh từng cặp model

| Tập · X / Y | Cùng đúng | Cùng sai | Chỉ X đúng | Chỉ Y đúng |
|---|---:|---:|---:|---:|
|A · J3 / V4|3|4|2|4|
|A · J3 / Gallery|4|5|1|3|
|A · V4 / Gallery|6|5|1|1|
|B · J3 / V4|4|4|2|4|
|B · J3 / Gallery|5|5|1|3|
|B · V4 / Gallery|7|5|1|1|
|C · J3 / V4|45|101|22|72|
|C · J3 / Gallery|44|103|23|70|
|C · V4 / Gallery|102|111|15|12|

Trên A so với V4, J3 sửa 4/Phúc2, 18/Phúc3. J3 làm sai thêm 4/Tài2, 19/Phúc2, 19/Phúc3, 19/Tài2.
Trên A so với Gallery, J3 sửa 18/Phúc3. J3 làm sai thêm 4/Tài2, 19/Phúc3, 19/Tài2.

### Các lượt B, gồm cả A

| Ngày · mẫu thật | UUID | A | V4 | Gallery | J3 | Phiếu D/P/T | Cặp thua của người thật và cột bất lợi nhất |
|---|---|---|---|---|---|---|---|
|4/Dương2|ae4c9651|Có|Dương|Dương|Dương|2.000 / 0.000 / 1.000|Thắng hai cặp|
|4/Phúc2|ee5096a8|Có|Tài|Phúc|Phúc|0.000 / 2.000 / 1.000|Thắng hai cặp|
|4/Tài2|031ec545|Có|Tài|Tài|Dương|2.000 / 0.000 / 1.000|DT A1.maxDiff|
|4/Tài3|2c98945e|Có|Tài|Tài|Tài|1.000 / 0.000 / 2.000|Thắng hai cặp|
|18/Phúc2|2a1de991|—|Phúc|Phúc|Phúc|1.000 / 2.000 / 0.000|Thắng hai cặp|
|18/Dương2|bd336c68|Có|Tài|Tài|Tài|0.000 / 1.000 / 2.000|DP A1.minDiff, DT A2-Gas.contrast|
|18/Phúc3|288a7c48|Có|Tài|Tài|Phúc|0.000 / 2.000 / 1.000|Thắng hai cặp|
|18/Tài2|4fc512ba|Có|Tài|Tài|Tài|0.000 / 1.000 / 2.000|Thắng hai cặp|
|19/Dương2|2d46e2c8|Có|Phúc|Phúc|Phúc|0.000 / 2.000 / 1.000|DP A0-Gas.rho, DT A2.max|
|19/Phúc2|c934b3dd|Có|Phúc|Dương|Dương|2.000 / 0.000 / 1.000|DP A3.slope45, PT A3.t100|
|19/Phúc3|1f18d8f1|Có|Phúc|Phúc|Tài|1.000 / 0.000 / 2.000|DP A0-A3.rho, PT A0-A3.rho|
|19/Dương3|c23f87d7|Có|Phúc|Phúc|Tài|0.000 / 1.000 / 2.000|DP Gas.maxDiff, DT A2.max|
|19/Phúc4|5f7b402c|Có|Dương|Dương|Dương|2.000 / 0.000 / 1.000|DP A0-A3.rho, PT A0-A3.rho|
|19/Tài2|9ed06f27|Có|Tài|Tài|Phúc|0.000 / 2.000 / 1.000|PT A0-Gas.rho|

J3 có recall thấp nhất ở Dương (1/4). Không phiên A nào J3 chỉ trả một nhãn. Cả 240 lượt phân định bằng phiếu. Những sai lệch trong bảng là kết quả so trực tiếp, không do phá hòa.

## 3. Kiểm tra thành phần

uniform dùng u=1, no_repeat dùng r=0,5, no_adapt dùng u=r, global dùng trọng số chung. drop/only bỏ hoặc chỉ giữ nhóm biên độ (amp), thời gian (time), động học (kin), quan hệ (rel). sensor_0…4 bỏ A0…A3, gas và các quan hệ liên quan. RH fit lại 150 cột. Euclidean so khoảng cách L2 có trọng số, nếu giải thích phải dùng hiệu bình phương. audit_scale là phép hậu kiểm riêng sau khi thấy lỗi thang đo, loại thang ≤10⁻⁹. Không thay J3 đã khóa.

| Cấu hình | A | B | C | Đúng 04/18/19 A | Đúng D/P/T A | Sửa/mất A | Sửa/mất B | Sửa/mất C | Đổi nhãn A so với J3 |
|---|---|---|---|---|---|---|---|---|---|
|J3|5/13|6/14|67/240|3/2/0|1/2/2|0/0|0/0|0/0|—|
|uniform|6/13|7/14|66/240|3/2/1|1/2/3|1/0|1/0|1/2|19/Dương2:P→T 19/Tài2:P→T|
|no_repeat|6/13|7/14|68/240|3/2/1|1/2/3|1/0|1/0|1/0|19/Tài2:P→T|
|no_adapt|6/13|7/14|68/240|3/2/1|1/2/3|1/0|1/0|1/0|19/Tài2:P→T|
|global|6/13|7/14|71/240|3/2/1|1/2/3|1/0|1/0|5/1|19/Tài2:P→T|
|drop_amp|5/13|6/14|65/240|2/2/1|0/2/3|1/1|1/1|2/4|4/Dương2:D→T 19/Dương2:P→T 19/Tài2:P→T|
|drop_time|6/13|7/14|69/240|3/2/1|1/2/3|1/0|1/0|4/2|19/Dương2:P→T 19/Tài2:P→T|
|drop_kin|6/13|7/14|76/240|4/2/0|1/2/3|1/0|1/0|14/5|4/Tài2:D→T 18/Dương2:T→P|
|drop_rel|5/13|6/14|89/240|3/2/0|1/2/2|0/0|0/0|31/9|19/Dương3:T→P 19/Phúc4:D→T|
|only_amp|5/13|6/14|94/240|3/2/0|1/2/2|0/0|0/0|33/6|19/Dương3:T→P|
|only_time|6/13|7/14|100/240|4/2/0|1/2/3|1/0|1/0|47/14|4/Tài2:D→T 18/Dương2:T→P 19/Dương3:T→P|
|only_kin|3/13|4/14|80/240|1/1/1|0/2/1|1/3|1/3|36/23|4/Dương2:D→T 4/Tài3:T→P 18/Tài2:T→P 19/Dương2:P→T 19/Phúc3:T→D 19/Dương3:T→P 19/Phúc4:D→T 19/Tài2:P→T|
|only_rel|4/13|5/14|59/240|1/1/2|1/0/3|3/4|3/4|23/31|4/Dương2:D→P 4/Phúc2:P→T 4/Tài2:D→T 4/Tài3:T→P 18/Phúc3:P→T 19/Dương2:P→T 19/Dương3:T→D 19/Tài2:P→T|
|sensor_0|5/13|6/14|87/240|2/2/1|1/2/2|1/1|1/1|32/12|4/Tài3:T→D 18/Dương2:T→P 19/Dương3:T→P 19/Tài2:P→T|
|sensor_1|4/13|5/14|76/240|2/2/0|1/2/1|0/1|0/1|11/2|4/Tài3:T→D 19/Dương2:P→T 19/Phúc4:D→T|
|sensor_2|5/13|6/14|86/240|3/2/0|0/2/3|1/1|1/1|27/8|4/Dương2:D→T 4/Tài2:D→T 18/Dương2:T→P 19/Phúc3:T→D|
|sensor_3|5/13|6/14|65/240|2/2/1|0/2/3|1/1|1/1|5/7|4/Dương2:D→T 19/Dương2:P→T 19/Tài2:P→T|
|sensor_4|5/13|6/14|69/240|3/2/0|1/2/2|0/0|0/0|6/4|18/Dương2:T→P|
|RH|5/13|6/14|72/240|3/2/0|1/2/2|1/1|1/1|9/4|4/Tài2:D→T 4/Tài3:T→D 19/Dương2:P→T|
|euclidean|4/13|5/14|67/240|1/2/1|1/1/2|1/2|1/2|13/13|4/Dương2:D→T 4/Phúc2:P→D 19/Dương2:P→T 19/Dương3:T→D 19/Tài2:P→D|
|audit_scale|5/13|6/14|86/240|3/2/0|1/2/2|0/0|0/0|27/8|—|

**Không thấy lợi thế của trọng số theo cặp.** Trọng số chung đúng 6/13 và 71/240. Tắt độ lặp hoặc tắt thích nghi đều đúng 6/13 và 68/240. Trên A, cả ba cách đều sửa đúng một ca là Tài 2 ngày 19. Dữ liệu chưa chứng minh lợi ích của độ lặp lịch sử. Riêng nhóm thời gian đạt 100/240 nhưng vẫn sai cả sáu lượt ngày 19 với chuẩn đầu. Không chọn lại biến thể theo điểm kiểm tra.

**Vấn đề số học.** Cột A0-A2.contrast có IQR 1,22746 × 10⁻¹², chỉ nhỉnh hơn ngưỡng 10⁻¹² của đặc tả. Khi hai kênh trái dấu, tương phản gần ±1. Một cụm giá trị gần hằng trên tập học khiến độ lệch nhỏ bị phóng đại. Phúc 2 ngày 04 có |z| khoảng 4,62 × 10¹¹. Hai khoảng cách D–P cùng khoảng 2,71 tỷ, nhưng chênh lệch chỉ khoảng 1,14. Cột rất lớn có thể triệt tiêu trong hiệu hai khoảng cách, đồng thời làm margin gần 0. Không dùng margin làm xác suất.

Loại cột này sau khi thấy lỗi vẫn đúng 5/13 và không đổi nhãn nào trên A. Ở C, kết quả tăng 67 lên 86/240, sửa 27 và mất 8. Đây là vấn đề độ ổn định có thật, nhưng không giải thích được toàn bộ thất bại trong demo. Các phép thử dùng lại dữ liệu đã quan sát.

## 4. Đổi chuẩn và độ lặp

| Ngày · truy vấn | J3 đúng/tổng C | V4 | Gallery | J3 khi đổi riêng chuẩn thật, theo thứ tự 1, 2… |
|---|---|---|---|---|
|4/Dương1|6/6|6/6|6/6|Dương2 6/6|
|4/Phúc1|0/6|6/6|4/6|Phúc2 0/6|
|4/Tài1|2/8|2/8|5/8|Tài2 0/4, Tài3 2/4|
|4/Dương2|6/6|4/6|6/6|Dương1 6/6|
|4/Phúc2|6/6|4/6|6/6|Phúc1 6/6|
|4/Tài2|4/8|2/8|2/8|Tài1 0/4, Tài3 4/4|
|4/Tài3|2/8|4/8|5/8|Tài1 2/4, Tài2 0/4|
|18/Dương1|0/6|0/6|0/6|Dương2 0/6|
|18/Phúc1|6/8|6/8|6/8|Phúc2 4/4, Phúc3 2/4|
|18/Phúc2|8/8|6/8|6/8|Phúc1 4/4, Phúc3 4/4|
|18/Tài1|6/6|6/6|2/6|Tài2 6/6|
|18/Dương2|0/6|0/6|0/6|Dương1 0/6|
|18/Phúc3|3/8|0/8|0/8|Phúc1 1/4, Phúc2 2/4|
|18/Tài2|4/6|6/6|6/6|Tài1 4/6|
|19/Dương1|2/16|3/16|1/16|Dương2 1/8, Dương3 1/8|
|19/Phúc1|2/18|2/18|0/18|Phúc2 1/6, Phúc3 1/6, Phúc4 0/6|
|19/Tài1|0/12|8/12|8/12|Tài2 0/12|
|19/Dương2|3/16|10/16|11/16|Dương1 2/8, Dương3 1/8|
|19/Phúc2|4/18|14/18|10/18|Phúc1 2/6, Phúc3 2/6, Phúc4 0/6|
|19/Phúc3|2/18|2/18|2/18|Phúc1 1/6, Phúc2 1/6, Phúc4 0/6|
|19/Dương3|0/16|8/16|10/16|Dương1 0/8, Dương2 0/8|
|19/Phúc4|0/18|6/18|6/18|Phúc1 0/6, Phúc2 0/6, Phúc3 0/6|
|19/Tài2|1/12|12/12|12/12|Tài1 1/12|

D duyệt mọi cặp bộ chuẩn khác đúng một vị trí, loại cả hai ứng viên, giữ các truy vấn giống nhau. Đếm số lần đổi nhãn, có lặp cùng mẫu. Thứ tự trái/phải theo số lượt, không chọn theo đáp án.

| Tập D | Số so sánh | J3 đổi | V4 đổi | Gallery đổi |
|---|---:|---:|---:|---:|
|Tất cả|504|173|155|154|
|Sau cả hai mốc|93|33|22|23|

### Dương 3 ngày 19 với chuẩn Dương 1 → Dương 2

Giữ cùng hai chuẩn Phúc và Tài trong từng phép thay. Mỗi hàng dưới đây vẫn chỉ là một truy vấn thật, không phải các phép đo độc lập.

| Truy vấn · phạm vi | J3 | V4 | Gallery |
|---|---|---|---|
|Dương3 · mọi chuẩn|0/8 → 0/8|0/8 → 8/8|2/8 → 8/8|
|Dương3 · đã có|0/3 → 0/3|0/3 → 3/3|1/3 → 3/3|
|Phúc3 · mọi chuẩn|0/6 → 0/6|1/6 → 0/6|1/6 → 0/6|
|Phúc3 · đã có|0/2 → 0/2|1/2 → 0/2|1/2 → 0/2|
|Phúc2 · mọi chuẩn|0/6 → 2/6|4/6 → 5/6|2/6 → 4/6|
|Phúc2 · đã có|0/1 → 0/1|1/1 → 1/1|0/1 → 1/1|
|Phúc4 · mọi chuẩn|0/6 → 0/6|0/6 → 3/6|0/6 → 3/6|
|Phúc4 · đã có|0/3 → 0/3|0/3 → 0/3|0/3 → 0/3|
|Tài2 · mọi chuẩn|1/4 → 0/4|4/4 → 4/4|4/4 → 4/4|
|Tài2 · đã có|1/4 → 0/4|4/4 → 4/4|4/4 → 4/4|

V4 tái lập đúng 0/8 → 8/8 và 0/3 → 3/3 cho Dương 3. Đổi chuẩn cũng làm V4 mất Phúc 3 với Phúc 1 và Tài 1 cố định. J3 vẫn sai Dương 3 ở cả hai lựa chọn. Với Dương 2, Phúc 1, Tài 1 làm chuẩn, J3 gọi cả Phúc 2, Phúc 3, Dương 3 và Phúc 4 là Tài rồi gọi Tài 2 là Dương.

### Vì sao Dương và Phúc chồng lấn?

Trong 119 cột hợp lệ đủ cho cả bảy lượt Dương và Phúc ngày 19, có 57 cột mà D2–D3 gần nhau hơn từng lượt so với D1. Có 0 cột với hai khoảng min–max hoàn toàn tách rời. Đây là mô tả hồi cứu, không dùng nhãn để chọn đặc trưng cho J3.

| Cột | z D1 / D2 / D3 | z P1 / P2 / P3 / P4 |
|---|---|---|
|A3.absmax|0.694 / 3.085 / 3.026|4.428 / -0.546 / 2.627 / 0.900|
|A3.auc+|1.417 / 3.867 / 3.674|4.112 / -0.150 / 2.788 / -0.220|
|Gas.auc-|0.000804 / 1.900 / 1.926|0.251 / -0.393 / 0.081 / 0.713|
|A3.late|0.694 / 2.772 / 2.655|3.539 / -0.432 / 0.704 / -0.238|
|A3.t100|0.543 / 2.460 / 2.337|3.186 / -0.438 / 0.446 / -0.245|
|A3.t80|0.651 / 2.397 / 2.345|3.035 / -0.555 / 1.017 / -0.205|

## 5. Chẩn đoán và quyết định

**Khác biệt quy trình cần lưu ý.** RECOVERY của ngày 19 dài 30 giây, hai phiên trước dài 60 giây. Để so cùng cửa sổ, lấy trung vị A3 giây 20–29 của RECOVERY, trừ nền từng lượt rồi lấy trung vị trị tuyệt đối trong phiên. Kết quả 04/18/19 lần lượt là 17,06 / 55,22 / 11,06 mV. Mức ngày 19 không lớn nhất. Đường khí phục hồi khác đường nền, nên chưa thể quy lỗi cho tồn dư hay thời lượng phục hồi. Không tìm thấy events.jsonl đi kèm các lượt kiểm tra để xác định thời điểm đặt mẫu thực. Cần giữ cùng thời lượng phục hồi giữa các vòng khi kiểm tra tiếp.

- **04/12.** Phúc 2 được J3 sửa so với V4. Trong P–T, gas đóng góp +0,337 cho Phúc còn A3 góp −0,127. Tắt thích nghi vẫn đúng. Tài 2 thua Dương sát nút. A1.maxDiff lệch khoảng 54,5 IQR, đóng góp −0,129. Bỏ nhóm động học sửa Tài 2, không làm mất ca đúng nào trên A. Cần kiểm tra bước nhảy tín hiệu qua nhiều lần đo trước khi quy lỗi cho cảm biến.
- **18/12.** Dương 2 thua Tài trực tiếp, phần gas cộng gộp −0,281. Phúc 3 thắng Tài, có Gas.maxDiff +0,087 và tương phản A2–gas −0,061. Tài thắng 2/3 lượt A, gồm một lượt đúng. Có thể nền thay đổi trong phiên, cần blank để kiểm tra.
- **19/12.** Dương 2 thua Phúc trực tiếp, A3 góp −0,146 và A1 −0,100. Dương 3 thua cả Phúc và Tài, cuối cùng chọn Tài vì A2 góp −0,147 trong D–T. Phúc 2 thua Dương chủ yếu ở A3 (−0,306). Phúc 3 mất ca mà hai mốc đều đúng, trong P–T có A0–A3.rho −0,073. Phúc 4 có A3 cuối WAIT −8,72 mV, cuối exposure −1,31 mV. Lệch đã xuất hiện trước exposure. Lượt cà phê ngay trước chưa đủ để kết luận tồn dư. Tài 2 thắng Dương nhờ A2 nhưng thua Phúc ở A3. Chuyển sang trọng số chung cứu được lượt này.
- **Ưu tiên duy nhất cho vòng sau.** Đo một phiên mới bốn vòng xen kẽ, ba người, cùng quy trình. Ghi mốc đặt mẫu, có blank trước và giữa phiên, giữ riêng lượt cà phê. Khóa V4, Gallery và J3 trước khi xem nhãn. Chấm vòng 1 làm chuẩn trên chín lượt. Dùng hai vòng cuối làm sáu truy vấn chung để thay riêng chuẩn Dương của vòng 1 bằng vòng 2. Kiểm tra có sửa Dương 3 mà không làm mất Phúc 3 và Tài 2 hay không. Đây là kiểm tra khả năng đại diện của mẫu chuẩn, không phải chọn chuẩn tốt nhất sau khi xem kết quả. Chưa thay model sản phẩm.

**Chi tiết cần kiểm tra trên phần cứng.** Trên đồ thị Tài 2 ngày 04, A1 có bước nhảy cả trong nền và đầu exposure. Tín hiệu vẫn qua cờ hợp lệ. Không tự xóa xung. Lần đo sau cần ghi thời điểm thao tác và chạy blank để kiểm tra bước nhảy có lặp ở cùng thời điểm hay không. Với Phúc 4 ngày 19 cần một blank sau mẫu cà phê trước khi quy ảnh hưởng cho tồn dư.

## 6. Tái lập và tài nguyên

Commit 68245719f5564113b61f862ffbb6de38db044999, Windows-10-10.0.19045-SP0, CPU Intel64 Family 6 Model 140 Stepping 1, GenuineIntel, Python 3.11.9, NumPy 2.4.6, PyTorch 2.15.0+cpu. Hash danh mục 6cb706c89915d8777b8101f8612ffcdd36afab70c5cb710c197078eac609e337. Mã J3 bổ sung được băm riêng trong lock.json. Thời gian trung vị trên máy chạy offline, không tính đọc CSV hay ghi log, đăng ký 1.67 ms, truy vấn 0.96 ms. Model JSON gồm cả thống kê phát triển có trung vị 127.7 KiB. Không ngoại suy sang Pi.

Bộ kiểm thử dùng unittest vì môi trường không có pytest. Lệnh chạy tại gốc dự án.

```powershell
$ml = (Get-Content configs/paths.local.json -Raw | ConvertFrom-Json).web_model_python
& $ml -B -X utf8 -m unittest discover -s tests -p test_oneshot_j3.py -v
& $ml -B -X utf8 -m scripts.oneshot_j3.run_all --output runtime/oneshot_j3
```

Các tệp trong thư mục chạy gồm timeline.json, lock.json, calibration5/6.json, features.json, predictions.json, metrics.json, swaps.json, timings.json, tests.txt. metrics.json chứa ma trận từng biến thể cho A/B/C, ngày, lỗi sửa/mất và toàn bộ thay đổi nhãn. Thư mục ngày_số-bộ chứa model.json và dấu vết dự đoán theo UUID. Ví dụ 19_00 là ba chuẩn đầu ngày 19. Cấu hình kiểm tra gần hằng được thêm sau khi thấy kết quả ban đầu.


**Kiểm chứng thực thi.** 10/10 kiểm thử đạt. Đã chạy lại trên cùng 69 mục danh mục, nạp lại 48 bộ chuẩn, xác minh 240 dấu vết J3 giống nhau từng byte giữa hai lần chạy, kiểm tra tổng đóng góp 720 cặp và ma trận nhầm của mọi biến thể. Dữ liệu dùng cho dự đoán chỉ gồm BASELINE và EXPOSURE. Thời gian chạy và đồ thị không tham gia phép so tất định. Thử nghiệm offline trên Windows, chưa kiểm tra phần cứng Pi.

[Mã nguồn](../scripts/oneshot_j3/) · [Kiểm thử](../tests/test_oneshot_j3.py) · [Nhật ký test](../runtime/oneshot_j3/20261220_061823_976193/tests.txt) · [Danh mục](../runtime/oneshot_j3/20261220_061823_976193/timeline.json) · [Chỉ số và danh sách đổi nhãn](../runtime/oneshot_j3/20261220_061823_976193/metrics.json) · [Đổi một chuẩn](../runtime/oneshot_j3/20261220_061823_976193/swaps.json). Tệp runtime nằm trên máy chạy. Bảng, phân tích và đồ thị trong docs vẫn dùng được khi không mang theo runtime.

Để xác minh hai lần chạy độc lập, thay hai thư mục bằng đường dẫn kết quả tương ứng nếu chạy lại.

```powershell
& $ml -B -X utf8 -m scripts.oneshot_j3.verify runtime/oneshot_j3/20261220_061823_976193 runtime/oneshot_j3/20261220_061626_110301
```

## 7. Hồ sơ từng truy vấn

D/P/T là Dương/Phúc/Tài. Các bảng dưới dùng nền 30 giây cuối, SD và dốc trên 60 giây. Analog tính bằng mV, nền gas bằng Ω, đáp ứng gas và SD/dốc tính theo 100 ln R, dốc tính mỗi giây. WAIT dùng trung vị 30 điểm cuối. E lần lượt dùng cửa sổ 0–30, 45–75, 90–120 giây. Đỉnh có dấu là điểm có trị tuyệt đối lớn nhất. AUC dương/âm là hai diện tích không âm. Dư là trung vị 10 điểm phục hồi cuối so với nền đầu lấy mẫu, khác tuyến khí. Đồ thị ghép 60/90/120/(30 hoặc 60) điểm theo pha, bỏ giây WAIT thừa và khoảng chờ phục hồi. Các cột quan hệ chia đôi khi cộng theo kênh. Phép bỏ kênh được chọn sau khi biết nhãn để giải thích, không phải quy tắc nhận diện.

### 04/12 · Dương2 · ae4c9651 · A và B
Phiên 1c932472, chuẩn 24c5e36a / 48024965 / 09d5a2be (D/P/T). 2026-12-04T16:11:02.801329+07:00, sau Tai_dangky_01 khoảng 304.8 giây. WAIT / phục hồi 91 / 60 điểm. Nền 29.78 °C, RH 70.89%, 1 điểm qua biên ngữ cảnh. Thật **Dương**, V4 / Gallery / J3 **Dương / Dương / Dương**. Phiếu D/P/T 2.000 / 0.000 / 1.000, tổng margin 0.539 / -0.896 / 0.357, quy tắc votes.
| Cặp | d đầu | d sau | Margin | Thắng | Cột | Khối lượng |
|---|---:|---:|---:|---|---:|---:|
|DP|1.022180|2.830696|0.469394|D|119|0.9974|
|DT|1.090713|1.253597|0.069481|D|119|0.9889|
|PT|3.084112|1.240611|-0.42627|T|119|0.9901|

**Dương so với Tài**. Dấu dương ủng hộ người thật. Tổng theo biên độ / thời gian / động học / quan hệ bằng 0.223 / 0.142 / -0.165 / -0.037. Theo A0 / A1 / A2 / A3 / gas bằng -0.082 / -0.387 / 0.249 / 0.295 / 0.088. Chênh khoảng cách +0.16288.
| Cột | Gốc X / thật / đối thủ | z X / thật / đối thủ | r | s | w | Đóng góp |
|---|---|---|---:|---:|---:|---:|
|A3.slope90|0.104 / 0.141 / 0.682|0.913 / 1.225 / 5.850|0.549|4.625|0.01361|+0.06292|
|A2.t100|0.750 / 0.938 / 2.625|1.067 / 1.600 / 6.400|0.500|4.800|0.01007|+0.04833|
|A1.maxDiff|0.113 / 0.863 / 0.188|-0.500 / 9.500 / 0.500|0.583|9.000|0.01501|-0.13512|
|A1.slope90|0.022 / 0.266 / 0.049|0.759 / 8.663 / 1.621|0.484|7.042|0.01233|-0.08679|

Cột có trị tuyệt đối z lớn nhất là A0.slope0 (-1.914), trọng số 0.00768, đóng góp +0.00317.
Kiểm tra hồi cứu khi bỏ A1 cho cả tập. Mẫu này thành **Dương**. Trên A sửa 0, mất 1 lượt đúng. Trọng số chung cho Dương, bỏ độ lặp cho Dương, loại cột gần hằng cho Dương.
![Năm kênh của Dương2 và ba chuẩn](oneshot_j3_figures/ae4c9651-3b88-44b9-bd4a-f48601319d45.png)
| Lượt · kênh | Nền | SD | Dốc/s | WAIT cuối | E đầu / giữa / cuối | Đỉnh có dấu | AUC + / − | Dư |
|---|---:|---:|---:|---:|---|---:|---|---:|
|Dương1 · A0|1399.500|1.211|-0.063|-4.125|-5.625 / -7.688 / -9.188|-10.500|0.000 / 891.281|-12.375|
|Dương1 · A1|443.250|1.279|-0.068|3.000|3.281 / -2.719 / -4.500|-7.312|103.500 / 280.688|8.062|
|Dương1 · A2|166.312|0.368|0.003|0.375|0.375 / 0.562 / 0.938|1.688|71.062 / 0.938|0.188|
|Dương1 · A3|1816.312|0.811|-0.040|7.125|3.562 / 2.250 / 8.344|9.562|540.844 / 0.000|3.938|
|Dương1 · Gas|82901.555|0.178|-0.004|-1.638|-1.351 / -1.015 / -1.829|-2.400|0.000 / 166.078|-2.400|
|Phúc1 · A0|1377.000|1.040|-0.052|-2.062|-2.812 / -3.938 / -4.125|-5.812|0.000 / 433.219|-8.719|
|Phúc1 · A1|440.062|0.505|0.013|5.625|6.938 / 7.969 / 9.750|10.500|967.406 / 0.000|5.719|
|Phúc1 · A2|166.688|0.302|0.003|2.062|2.062 / 2.156 / 2.250|4.312|260.438 / 0.000|0.562|
|Phúc1 · A3|1808.625|0.738|-0.034|80.062|91.312 / 94.125 / 106.875|117.188|11541.281 / 0.000|73.406|
|Phúc1 · Gas|82421.117|0.257|-0.004|-7.488|-7.353 / -6.542 / -7.801|-9.308|0.000 / 853.263|-4.716|
|Tài1 · A0|1359.844|0.820|-0.032|-2.625|-4.031 / -3.844 / -4.406|-5.531|0.000 / 479.812|-7.969|
|Tài1 · A1|445.500|1.379|-0.036|2.344|1.125 / 1.031 / -0.562|2.812|99.281 / 22.125|14.906|
|Tài1 · A2|167.062|0.351|-0.006|1.312|1.125 / 1.688 / 2.531|3.375|205.688 / 0.000|0.750|
|Tài1 · A3|1874.438|0.961|-0.047|22.312|17.344 / 26.812 / 33.562|41.438|3043.594 / 0.000|15.750|
|Tài1 · Gas|81205.410|0.260|-0.002|-3.322|-2.072 / -3.046 / -3.782|-4.875|0.000 / 349.781|-3.368|
|Dương2 · A0|1339.875|0.803|-0.033|-2.438|-3.656 / -4.875 / -6.188|-7.312|0.000 / 561.562|-5.719|
|Dương2 · A1|450.750|2.508|0.103|0.562|0.562 / 0.469 / 0.375|1.500|55.406 / 2.250|5.062|
|Dương2 · A2|168.000|0.326|0.00062|0.938|0.562 / 0.656 / 0.562|1.688|69.000 / 1.688|0.469|
|Dương2 · A3|1871.438|0.735|-0.034|10.688|8.344 / 5.812 / 4.875|11.812|705.562 / 0.000|10.125|
|Dương2 · Gas|81166.773|0.289|-0.000561|-2.536|-1.978 / -1.323 / -1.464|-2.443|0.000 / 177.946|-3.321|

### 04/12 · Phúc2 · ee5096a8 · A và B
Phiên 1c932472, chuẩn 24c5e36a / 48024965 / 09d5a2be (D/P/T). 2026-12-04T16:20:28.465329+07:00, sau Duong_xacminh_01 khoảng 235.3 giây. WAIT / phục hồi 90 / 60 điểm. Nền 29.92 °C, RH 70.63%, 0 điểm qua biên ngữ cảnh. Thật **Phúc**, V4 / Gallery / J3 **Tài / Phúc / Phúc**. Phiếu D/P/T 0.000 / 2.000 / 1.000, tổng margin -2.87e-10 / 3.53e-10 / -6.55e-11, quy tắc votes.
| Cặp | d đầu | d sau | Margin | Thắng | Cột | Khối lượng |
|---|---:|---:|---:|---|---:|---:|
|DP|2711235760.151855|2711235759.012001|-2.10209e-10|P|120|1.0000|
|DT|3514432961.594692|3514432961.053791|-7.69543e-11|T|120|1.0000|
|PT|2279490326.966687|2279490327.616306|1.42492e-10|P|120|1.0000|

**Phúc so với Tài**. Dấu dương ủng hộ người thật. Tổng theo biên độ / thời gian / động học / quan hệ bằng 0.166 / 0.251 / 0.257 / -0.024. Theo A0 / A1 / A2 / A3 / gas bằng -0.038 / 0.457 / 0.021 / -0.127 / 0.337. Chênh khoảng cách +0.64962.
| Cột | Gốc X / thật / đối thủ | z X / thật / đối thủ | r | s | w | Đóng góp |
|---|---|---|---:|---:|---:|---:|
|A3.slope90|-0.201 / -0.146 / 0.682|-1.701 / -1.225 / 5.850|0.549|7.075|0.01188|+0.08407|
|A1.auc+|1349.156 / 967.406 / 99.281|8.580 / 6.106 / 0.479|0.551|5.627|0.00905|+0.05095|
|A0-A1.rho|0.721 / -0.732 / 0.706|0.744 / -2.225 / 0.712|0.547|2.937|0.02181|-0.06406|
|A3.t100|47.438 / 106.031 / 37.969|4.263 / 9.733 / 3.379|0.518|6.354|0.01061|-0.04866|

Cột có trị tuyệt đối z lớn nhất là A0-A2.contrast (4.62361e+11), trọng số 0.00493, đóng góp +0.00006.
Kiểm tra hồi cứu khi bỏ A3 cho cả tập. Mẫu này thành **Phúc**. Trên A sửa 1, mất 1 lượt đúng. Trọng số chung cho Phúc, bỏ độ lặp cho Phúc, loại cột gần hằng cho Phúc.
![Năm kênh của Phúc2 và ba chuẩn](oneshot_j3_figures/ee5096a8-ac02-4a23-bc56-a7c3febf316e.png)
| Lượt · kênh | Nền | SD | Dốc/s | WAIT cuối | E đầu / giữa / cuối | Đỉnh có dấu | AUC + / − | Dư |
|---|---:|---:|---:|---:|---|---:|---|---:|
|Dương1 · A0|1399.500|1.211|-0.063|-4.125|-5.625 / -7.688 / -9.188|-10.500|0.000 / 891.281|-12.375|
|Dương1 · A1|443.250|1.279|-0.068|3.000|3.281 / -2.719 / -4.500|-7.312|103.500 / 280.688|8.062|
|Dương1 · A2|166.312|0.368|0.003|0.375|0.375 / 0.562 / 0.938|1.688|71.062 / 0.938|0.188|
|Dương1 · A3|1816.312|0.811|-0.040|7.125|3.562 / 2.250 / 8.344|9.562|540.844 / 0.000|3.938|
|Dương1 · Gas|82901.555|0.178|-0.004|-1.638|-1.351 / -1.015 / -1.829|-2.400|0.000 / 166.078|-2.400|
|Phúc1 · A0|1377.000|1.040|-0.052|-2.062|-2.812 / -3.938 / -4.125|-5.812|0.000 / 433.219|-8.719|
|Phúc1 · A1|440.062|0.505|0.013|5.625|6.938 / 7.969 / 9.750|10.500|967.406 / 0.000|5.719|
|Phúc1 · A2|166.688|0.302|0.003|2.062|2.062 / 2.156 / 2.250|4.312|260.438 / 0.000|0.562|
|Phúc1 · A3|1808.625|0.738|-0.034|80.062|91.312 / 94.125 / 106.875|117.188|11541.281 / 0.000|73.406|
|Phúc1 · Gas|82421.117|0.257|-0.004|-7.488|-7.353 / -6.542 / -7.801|-9.308|0.000 / 853.263|-4.716|
|Tài1 · A0|1359.844|0.820|-0.032|-2.625|-4.031 / -3.844 / -4.406|-5.531|0.000 / 479.812|-7.969|
|Tài1 · A1|445.500|1.379|-0.036|2.344|1.125 / 1.031 / -0.562|2.812|99.281 / 22.125|14.906|
|Tài1 · A2|167.062|0.351|-0.006|1.312|1.125 / 1.688 / 2.531|3.375|205.688 / 0.000|0.750|
|Tài1 · A3|1874.438|0.961|-0.047|22.312|17.344 / 26.812 / 33.562|41.438|3043.594 / 0.000|15.750|
|Tài1 · Gas|81205.410|0.260|-0.002|-3.322|-2.072 / -3.046 / -3.782|-4.875|0.000 / 349.781|-3.368|
|Phúc2 · A0|1325.812|1.155|-0.026|1.688|3.000 / 4.312 / 4.875|5.812|484.500 / 0.000|3.281|
|Phúc2 · A1|448.688|1.364|-0.061|7.125|9.094 / 12.375 / 12.938|13.875|1349.156 / 0.000|13.969|
|Phúc2 · A2|168.562|0.366|0.005|1.875|2.156 / 2.062 / 1.312|3.562|215.625 / 0.000|-0.094|
|Phúc2 · A3|1866.750|0.786|-0.039|44.438|52.781 / 59.438 / 48.375|63.562|6354.094 / 0.000|24.094|
|Phúc2 · Gas|80820.852|0.271|0.005|-7.304|-8.311 / -9.610 / -7.699|-10.296|0.000 / 1033.745|-5.527|

### 04/12 · Tài2 · 031ec545 · A và B
Phiên 1c932472, chuẩn 24c5e36a / 48024965 / 09d5a2be (D/P/T). 2026-12-04T16:27:46.855329+07:00, sau Phuc_xacminh_01 khoảng 108.0 giây. WAIT / phục hồi 90 / 60 điểm. Nền 30.03 °C, RH 70.48%, 1 điểm qua biên ngữ cảnh. Thật **Tài**, V4 / Gallery / J3 **Tài / Tài / Dương**. Phiếu D/P/T 2.000 / 0.000 / 1.000, tổng margin 0.257 / -0.527 / 0.270, quy tắc votes.
| Cặp | d đầu | d sau | Margin | Thắng | Cột | Khối lượng |
|---|---:|---:|---:|---|---:|---:|
|DP|2.270418|3.639117|0.231609|D|120|1.0000|
|DT|2.388338|2.510951|0.0250266|D|120|1.0000|
|PT|3.125006|1.701339|-0.294978|T|120|1.0000|

**Tài so với Dương**. Dấu dương ủng hộ người thật. Tổng theo biên độ / thời gian / động học / quan hệ bằng -0.013 / 0.031 / -0.218 / 0.078. Theo A0 / A1 / A2 / A3 / gas bằng 0.128 / -0.048 / -0.126 / -0.028 / -0.048. Chênh khoảng cách -0.12261.
| Cột | Gốc X / thật / đối thủ | z X / thật / đối thủ | r | s | w | Đóng góp |
|---|---|---|---:|---:|---:|---:|
|A1.slope90|0.059 / 0.049 / 0.266|1.935 / 1.621 / 8.663|0.484|7.042|0.01178|+0.07555|
|A3.minDiff|-1.275 / -0.900 / -0.300|-4.947 / -2.842 / 0.526|0.490|3.368|0.01128|+0.03800|
|A1.maxDiff|4.237 / 0.188 / 0.863|54.500 / 0.500 / 9.500|0.583|9.000|0.01435|-0.12913|
|A3.slope90|0.176 / 0.682 / 0.141|1.524 / 5.850 / 1.225|0.549|4.625|0.01300|-0.05237|

Cột có trị tuyệt đối z lớn nhất là A1.maxDiff (54.500), trọng số 0.01435, đóng góp -0.12913.
Kiểm tra hồi cứu khi bỏ A2 cho cả tập. Mẫu này thành **Tài**. Trên A sửa 1, mất 1 lượt đúng. Trọng số chung cho Dương, bỏ độ lặp cho Dương, loại cột gần hằng cho Dương.
![Năm kênh của Tài2 và ba chuẩn](oneshot_j3_figures/031ec545-959e-47c8-8818-896de6b7893a.png)
| Lượt · kênh | Nền | SD | Dốc/s | WAIT cuối | E đầu / giữa / cuối | Đỉnh có dấu | AUC + / − | Dư |
|---|---:|---:|---:|---:|---|---:|---|---:|
|Dương1 · A0|1399.500|1.211|-0.063|-4.125|-5.625 / -7.688 / -9.188|-10.500|0.000 / 891.281|-12.375|
|Dương1 · A1|443.250|1.279|-0.068|3.000|3.281 / -2.719 / -4.500|-7.312|103.500 / 280.688|8.062|
|Dương1 · A2|166.312|0.368|0.003|0.375|0.375 / 0.562 / 0.938|1.688|71.062 / 0.938|0.188|
|Dương1 · A3|1816.312|0.811|-0.040|7.125|3.562 / 2.250 / 8.344|9.562|540.844 / 0.000|3.938|
|Dương1 · Gas|82901.555|0.178|-0.004|-1.638|-1.351 / -1.015 / -1.829|-2.400|0.000 / 166.078|-2.400|
|Phúc1 · A0|1377.000|1.040|-0.052|-2.062|-2.812 / -3.938 / -4.125|-5.812|0.000 / 433.219|-8.719|
|Phúc1 · A1|440.062|0.505|0.013|5.625|6.938 / 7.969 / 9.750|10.500|967.406 / 0.000|5.719|
|Phúc1 · A2|166.688|0.302|0.003|2.062|2.062 / 2.156 / 2.250|4.312|260.438 / 0.000|0.562|
|Phúc1 · A3|1808.625|0.738|-0.034|80.062|91.312 / 94.125 / 106.875|117.188|11541.281 / 0.000|73.406|
|Phúc1 · Gas|82421.117|0.257|-0.004|-7.488|-7.353 / -6.542 / -7.801|-9.308|0.000 / 853.263|-4.716|
|Tài1 · A0|1359.844|0.820|-0.032|-2.625|-4.031 / -3.844 / -4.406|-5.531|0.000 / 479.812|-7.969|
|Tài1 · A1|445.500|1.379|-0.036|2.344|1.125 / 1.031 / -0.562|2.812|99.281 / 22.125|14.906|
|Tài1 · A2|167.062|0.351|-0.006|1.312|1.125 / 1.688 / 2.531|3.375|205.688 / 0.000|0.750|
|Tài1 · A3|1874.438|0.961|-0.047|22.312|17.344 / 26.812 / 33.562|41.438|3043.594 / 0.000|15.750|
|Tài1 · Gas|81205.410|0.260|-0.002|-3.322|-2.072 / -3.046 / -3.782|-4.875|0.000 / 349.781|-3.368|
|Tài2 · A0|1321.406|0.823|-0.035|-0.281|-1.219 / -2.156 / -3.281|-4.031|0.188 / 260.719|-3.281|
|Tài2 · A1|483.469|13.127|0.613|1.594|2.812 / 4.031 / 4.500|-18.094|466.688 / 96.750|7.406|
|Tài2 · A2|168.750|0.339|-0.005|0.750|1.125 / 0.750 / 0.938|2.438|114.094 / 0.188|-0.375|
|Tài2 · A3|1869.844|1.880|-0.104|15.656|22.031 / 15.750 / 15.000|25.594|2098.219 / 0.000|10.219|
|Tài2 · Gas|79318.375|0.247|0.005|-1.979|-2.750 / -1.888 / -1.614|-3.695|0.000 / 254.870|-2.524|

### 04/12 · Tài3 · 2c98945e · A và B
Phiên 1c932472, chuẩn 24c5e36a / 48024965 / 09d5a2be (D/P/T). 2026-12-04T16:39:42.504329+07:00, sau Tai_xacminh_01 khoảng 385.2 giây. WAIT / phục hồi 90 / 60 điểm. Nền 30.00 °C, RH 70.63%, 0 điểm qua biên ngữ cảnh. Thật **Tài**, V4 / Gallery / J3 **Tài / Tài / Tài**. Phiếu D/P/T 1.000 / 0.000 / 2.000, tổng margin 0.142 / -0.503 / 0.361, quy tắc votes.
| Cặp | d đầu | d sau | Margin | Thắng | Cột | Khối lượng |
|---|---:|---:|---:|---|---:|---:|
|DP|1.457656|2.223674|0.208082|D|120|1.0000|
|DT|1.454872|1.274452|-0.0661041|T|120|1.0000|
|PT|2.381975|1.296855|-0.294963|T|120|1.0000|

**Tài so với Dương**. Dấu dương ủng hộ người thật. Tổng theo biên độ / thời gian / động học / quan hệ bằng 0.037 / 0.069 / 0.020 / 0.054. Theo A0 / A1 / A2 / A3 / gas bằng 0.141 / 0.276 / -0.200 / -0.035 / -0.002. Chênh khoảng cách +0.18042.
| Cột | Gốc X / thật / đối thủ | z X / thật / đối thủ | r | s | w | Đóng góp |
|---|---|---|---:|---:|---:|---:|
|A1.maxDiff|0.300 / 0.188 / 0.863|2.000 / 0.500 / 9.500|0.583|9.000|0.01435|+0.08609|
|A1.slope90|-0.104 / 0.049 / 0.266|-3.339 / 1.621 / 8.663|0.484|7.042|0.01178|+0.08295|
|A3.slope90|-0.115 / 0.682 / 0.141|-0.964 / 5.850 / 1.225|0.549|4.625|0.01300|-0.06013|
|A2.t100|0.938 / 2.625 / 0.938|1.600 / 6.400 / 1.600|0.500|4.800|0.01007|-0.04833|

Cột có trị tuyệt đối z lớn nhất là A1.auc+ (3.461), trọng số 0.00223, đóng góp -0.00006.
Kiểm tra hồi cứu khi bỏ A2 cho cả tập. Mẫu này thành **Tài**. Trên A sửa 1, mất 1 lượt đúng. Trọng số chung cho Tài, bỏ độ lặp cho Tài, loại cột gần hằng cho Tài.
![Năm kênh của Tài3 và ba chuẩn](oneshot_j3_figures/2c98945e-87dc-484b-8ad6-6c9568457603.png)
| Lượt · kênh | Nền | SD | Dốc/s | WAIT cuối | E đầu / giữa / cuối | Đỉnh có dấu | AUC + / − | Dư |
|---|---:|---:|---:|---:|---|---:|---|---:|
|Dương1 · A0|1399.500|1.211|-0.063|-4.125|-5.625 / -7.688 / -9.188|-10.500|0.000 / 891.281|-12.375|
|Dương1 · A1|443.250|1.279|-0.068|3.000|3.281 / -2.719 / -4.500|-7.312|103.500 / 280.688|8.062|
|Dương1 · A2|166.312|0.368|0.003|0.375|0.375 / 0.562 / 0.938|1.688|71.062 / 0.938|0.188|
|Dương1 · A3|1816.312|0.811|-0.040|7.125|3.562 / 2.250 / 8.344|9.562|540.844 / 0.000|3.938|
|Dương1 · Gas|82901.555|0.178|-0.004|-1.638|-1.351 / -1.015 / -1.829|-2.400|0.000 / 166.078|-2.400|
|Phúc1 · A0|1377.000|1.040|-0.052|-2.062|-2.812 / -3.938 / -4.125|-5.812|0.000 / 433.219|-8.719|
|Phúc1 · A1|440.062|0.505|0.013|5.625|6.938 / 7.969 / 9.750|10.500|967.406 / 0.000|5.719|
|Phúc1 · A2|166.688|0.302|0.003|2.062|2.062 / 2.156 / 2.250|4.312|260.438 / 0.000|0.562|
|Phúc1 · A3|1808.625|0.738|-0.034|80.062|91.312 / 94.125 / 106.875|117.188|11541.281 / 0.000|73.406|
|Phúc1 · Gas|82421.117|0.257|-0.004|-7.488|-7.353 / -6.542 / -7.801|-9.308|0.000 / 853.263|-4.716|
|Tài1 · A0|1359.844|0.820|-0.032|-2.625|-4.031 / -3.844 / -4.406|-5.531|0.000 / 479.812|-7.969|
|Tài1 · A1|445.500|1.379|-0.036|2.344|1.125 / 1.031 / -0.562|2.812|99.281 / 22.125|14.906|
|Tài1 · A2|167.062|0.351|-0.006|1.312|1.125 / 1.688 / 2.531|3.375|205.688 / 0.000|0.750|
|Tài1 · A3|1874.438|0.961|-0.047|22.312|17.344 / 26.812 / 33.562|41.438|3043.594 / 0.000|15.750|
|Tài1 · Gas|81205.410|0.260|-0.002|-3.322|-2.072 / -3.046 / -3.782|-4.875|0.000 / 349.781|-3.368|
|Tài3 · A0|1307.062|0.745|-0.028|0.375|-0.188 / -0.750 / -1.500|-3.000|7.969 / 107.625|-0.562|
|Tài3 · A1|488.906|1.581|0.004|3.938|5.438 / 3.750 / 4.688|7.594|559.312 / 0.000|7.406|
|Tài3 · A2|169.125|0.383|-0.006|0.938|0.844 / 0.938 / 0.938|1.875|102.844 / 0.750|-0.094|
|Tài3 · A3|1855.875|0.478|-0.004|24.000|22.125 / 21.188 / 20.812|24.938|2389.500 / 0.000|19.219|
|Tài3 · Gas|80062.566|0.303|-0.005|-2.913|-2.639 / -2.730 / -2.685|-3.367|0.000 / 299.243|-3.095|

### 18/12 · Phúc2 · 2a1de991 · chỉ B
Phiên ed12c153, chuẩn d2888f2b / 4b08cf3d / 67103a48 (D/P/T). 2026-12-18T16:21:17.105964+07:00, sau PhucNgu_xacminh_E1_01 khoảng 192.7 giây. WAIT / phục hồi 91 / 60 điểm. Nền 24.73 °C, RH 41.38%, 1 điểm qua biên ngữ cảnh. Thật **Phúc**, V4 / Gallery / J3 **Phúc / Phúc / Phúc**. Phiếu D/P/T 1.000 / 2.000 / 0.000, tổng margin -0.054 / 0.612 / -0.558, quy tắc votes.
| Cặp | d đầu | d sau | Margin | Thắng | Cột | Khối lượng |
|---|---:|---:|---:|---|---:|---:|
|DP|1.062692|0.670123|-0.22655|P|120|1.0000|
|DT|0.994965|1.409995|0.172573|D|120|1.0000|
|PT|0.628346|1.417138|0.385626|P|120|1.0000|

**Phúc so với Dương**. Dấu dương ủng hộ người thật. Tổng theo biên độ / thời gian / động học / quan hệ bằng 0.175 / 0.117 / 0.064 / 0.036. Theo A0 / A1 / A2 / A3 / gas bằng 0.060 / 0.169 / -0.042 / 0.134 / 0.071. Chênh khoảng cách +0.39257.
| Cột | Gốc X / thật / đối thủ | z X / thật / đối thủ | r | s | w | Đóng góp |
|---|---|---|---:|---:|---:|---:|
|A1.minDiff|-0.113 / -0.075 / -0.600|0.500 / 1.000 / -6.000|0.500|7.000|0.01321|+0.07926|
|Gas.slope45|-0.023 / -0.007 / 0.030|-1.137 / -0.354 / 1.430|0.560|1.784|0.01289|+0.02301|
|A3.maxDiff|0.938 / 2.850 / 0.637|0.743 / 3.657 / 0.286|0.591|3.371|0.01479|-0.03634|
|A2.slope45|0.032 / -0.018 / 0.006|2.585 / -1.432 / 0.494|0.467|1.926|0.01089|-0.02097|

Cột có trị tuyệt đối z lớn nhất là Gas.auc+ (2.958), trọng số 0.00753, đóng góp +0.00961.
Kiểm tra hồi cứu khi bỏ A2 cho cả tập. Mẫu này thành **Phúc**. Trên A sửa 1, mất 1 lượt đúng. Trọng số chung cho Phúc, bỏ độ lặp cho Phúc, loại cột gần hằng cho Phúc.
![Năm kênh của Phúc2 và ba chuẩn](oneshot_j3_figures/2a1de991-67e0-4587-9bf0-6215b8cec135.png)
| Lượt · kênh | Nền | SD | Dốc/s | WAIT cuối | E đầu / giữa / cuối | Đỉnh có dấu | AUC + / − | Dư |
|---|---:|---:|---:|---:|---|---:|---|---:|
|Dương1 · A0|1346.250|1.565|-0.083|-4.688|-6.188 / -10.031 / -12.656|-14.250|0.000 / 1163.531|-8.812|
|Dương1 · A1|372.938|0.670|-0.031|0.000|0.000 / -0.750 / -4.500|-5.062|6.188 / 170.719|2.062|
|Dương1 · A2|136.688|0.377|0.003|0.000|0.469 / -0.281 / 0.000|1.125|22.781 / 24.000|4.406|
|Dương1 · A3|1561.031|2.774|-0.148|-6.281|-8.156 / -18.938 / -20.812|-23.531|0.000 / 1901.625|48.562|
|Dương1 · Gas|2.13356e+05|0.549|0.023|0.627|0.721 / 2.212 / 2.564|3.531|224.176 / 0.156|-20.491|
|Phúc1 · A0|1318.125|1.362|-0.071|-4.688|-6.562 / -9.000 / -10.125|-11.250|0.000 / 1026.375|-6.750|
|Phúc1 · A1|366.188|0.477|-0.016|1.125|0.750 / 0.469 / 0.750|1.500|80.531 / 0.375|6.188|
|Phúc1 · A2|135.375|0.381|0.003|-0.188|-0.375 / -0.281 / 0.188|1.875|16.875 / 31.594|3.656|
|Phúc1 · A3|1516.312|3.125|-0.155|1.312|-3.562 / -3.938 / -4.125|-9.938|34.125 / 488.625|52.312|
|Phúc1 · Gas|2.27353e+05|0.592|0.025|-0.399|1.172 / 1.781 / 1.206|2.837|183.146 / 0.000|-20.540|
|Tài1 · A0|1275.188|1.100|-0.056|-1.125|-2.344 / -5.250 / -6.750|-8.625|0.000 / 587.062|-3.281|
|Tài1 · A1|360.938|0.439|-0.010|3.375|4.312 / 4.500 / 4.500|5.625|517.969 / 0.000|8.344|
|Tài1 · A2|133.781|0.491|-0.013|1.406|1.125 / 1.406 / 1.500|3.281|157.125 / 0.094|5.250|
|Tài1 · A3|1467.750|3.191|-0.177|30.375|27.094 / 24.844 / 24.562|33.188|2852.719 / 0.000|65.812|
|Tài1 · Gas|2.41680e+05|0.832|0.022|-1.266|-0.600 / -2.310 / -1.476|-3.957|10.239 / 151.586|-19.203|
|Phúc2 · A0|1292.438|1.534|-0.078|-2.250|-4.031 / -6.750 / -7.875|-9.375|0.000 / 759.375|-3.188|
|Phúc2 · A1|363.562|0.508|-0.015|0.000|0.188 / 0.000 / 0.188|1.125|28.406 / 11.438|4.969|
|Phúc2 · A2|134.531|0.526|-0.021|0.469|0.375 / 0.562 / 0.281|1.594|47.812 / 8.344|4.969|
|Phúc2 · A3|1489.031|4.539|-0.240|5.531|1.031 / 0.656 / -3.375|8.344|157.266 / 147.141|54.375|
|Phúc2 · Gas|2.34701e+05|0.758|0.032|-0.172|0.725 / 0.725 / 1.385|2.225|95.940 / 3.631|-18.639|

### 18/12 · Dương2 · bd336c68 · A và B
Phiên ed12c153, chuẩn d2888f2b / 4b08cf3d / 67103a48 (D/P/T). 2026-12-18T16:37:10.458964+07:00, sau Taidz_hihi_E1 khoảng 177.4 giây. WAIT / phục hồi 90 / 60 điểm. Nền 23.99 °C, RH 40.45%, 0 điểm qua biên ngữ cảnh. Thật **Dương**, V4 / Gallery / J3 **Tài / Tài / Tài**. Phiếu D/P/T 0.000 / 1.000 / 2.000, tổng margin -0.367 / 0.161 / 0.206, quy tắc votes.
| Cặp | d đầu | d sau | Margin | Thắng | Cột | Khối lượng |
|---|---:|---:|---:|---|---:|---:|
|DP|1.652854|1.146598|-0.180841|P|120|1.0000|
|DT|1.592109|1.091879|-0.186376|T|120|1.0000|
|PT|1.192324|1.145860|-0.0198716|T|120|1.0000|

**Dương so với Tài**. Dấu dương ủng hộ người thật. Tổng theo biên độ / thời gian / động học / quan hệ bằng -0.164 / -0.044 / -0.215 / -0.078. Theo A0 / A1 / A2 / A3 / gas bằng -0.124 / -0.024 / -0.005 / -0.066 / -0.281. Chênh khoảng cách -0.50023.
| Cột | Gốc X / thật / đối thủ | z X / thật / đối thủ | r | s | w | Đóng góp |
|---|---|---|---:|---:|---:|---:|
|A2.t100|0.281 / 0.000 / 1.594|-0.267 / -1.067 / 3.467|0.500|4.533|0.00897|+0.02632|
|A0-A2.rho|0.449 / 0.478 / -0.102|0.767 / 0.837 / -0.567|0.514|1.404|0.01604|+0.02028|
|A2-Gas.contrast|1.000 / -1.000 / 1.000|-2.5e-12 / -4.054 / 8.98e-13|0.500|4.054|0.01804|-0.07312|
|A1.minDiff|-0.150 / -0.600 / -0.150|0.000 / -6.000 / 0.000|0.500|6.000|0.01163|-0.06975|

Cột có trị tuyệt đối z lớn nhất là A3.minDiff (-9.579), trọng số 0.01101, đóng góp -0.04171.
Kiểm tra hồi cứu khi bỏ Gas cho cả tập. Mẫu này thành **Phúc**. Trên A sửa 0, mất 0 lượt đúng. Trọng số chung cho Tài, bỏ độ lặp cho Tài, loại cột gần hằng cho Tài.
![Năm kênh của Dương2 và ba chuẩn](oneshot_j3_figures/bd336c68-3ec9-464d-8458-8ad5cba0c1fe.png)
| Lượt · kênh | Nền | SD | Dốc/s | WAIT cuối | E đầu / giữa / cuối | Đỉnh có dấu | AUC + / − | Dư |
|---|---:|---:|---:|---:|---|---:|---|---:|
|Dương1 · A0|1346.250|1.565|-0.083|-4.688|-6.188 / -10.031 / -12.656|-14.250|0.000 / 1163.531|-8.812|
|Dương1 · A1|372.938|0.670|-0.031|0.000|0.000 / -0.750 / -4.500|-5.062|6.188 / 170.719|2.062|
|Dương1 · A2|136.688|0.377|0.003|0.000|0.469 / -0.281 / 0.000|1.125|22.781 / 24.000|4.406|
|Dương1 · A3|1561.031|2.774|-0.148|-6.281|-8.156 / -18.938 / -20.812|-23.531|0.000 / 1901.625|48.562|
|Dương1 · Gas|2.13356e+05|0.549|0.023|0.627|0.721 / 2.212 / 2.564|3.531|224.176 / 0.156|-20.491|
|Phúc1 · A0|1318.125|1.362|-0.071|-4.688|-6.562 / -9.000 / -10.125|-11.250|0.000 / 1026.375|-6.750|
|Phúc1 · A1|366.188|0.477|-0.016|1.125|0.750 / 0.469 / 0.750|1.500|80.531 / 0.375|6.188|
|Phúc1 · A2|135.375|0.381|0.003|-0.188|-0.375 / -0.281 / 0.188|1.875|16.875 / 31.594|3.656|
|Phúc1 · A3|1516.312|3.125|-0.155|1.312|-3.562 / -3.938 / -4.125|-9.938|34.125 / 488.625|52.312|
|Phúc1 · Gas|2.27353e+05|0.592|0.025|-0.399|1.172 / 1.781 / 1.206|2.837|183.146 / 0.000|-20.540|
|Tài1 · A0|1275.188|1.100|-0.056|-1.125|-2.344 / -5.250 / -6.750|-8.625|0.000 / 587.062|-3.281|
|Tài1 · A1|360.938|0.439|-0.010|3.375|4.312 / 4.500 / 4.500|5.625|517.969 / 0.000|8.344|
|Tài1 · A2|133.781|0.491|-0.013|1.406|1.125 / 1.406 / 1.500|3.281|157.125 / 0.094|5.250|
|Tài1 · A3|1467.750|3.191|-0.177|30.375|27.094 / 24.844 / 24.562|33.188|2852.719 / 0.000|65.812|
|Tài1 · Gas|2.41680e+05|0.832|0.022|-1.266|-0.600 / -2.310 / -1.476|-3.957|10.239 / 151.586|-19.203|
|Dương2 · A0|1257.469|1.075|-0.053|-2.344|-3.281 / -2.906 / -5.531|-7.594|0.000 / 450.000|-1.312|
|Dương2 · A1|360.562|0.484|-0.015|-0.375|0.000 / 0.938 / 0.562|1.688|73.594 / 4.312|4.875|
|Dương2 · A2|133.500|0.462|-0.007|0.656|0.562 / 0.750 / 0.188|3.375|77.062 / 3.750|4.125|
|Dương2 · A3|1454.250|2.289|-0.127|4.219|4.969 / 7.688 / -2.062|23.625|705.562 / 55.312|50.531|
|Dương2 · Gas|2.47642e+05|0.559|0.020|-0.507|-0.181 / -1.297 / -0.036|-3.142|8.152 / 110.954|-17.646|

### 18/12 · Phúc3 · 288a7c48 · A và B
Phiên ed12c153, chuẩn d2888f2b / 4b08cf3d / 67103a48 (D/P/T). 2026-12-18T16:47:46.285964+07:00, sau DuongNgu_xacminh_E1_02 khoảng 305.6 giây. WAIT / phục hồi 90 / 60 điểm. Nền 23.78 °C, RH 39.20%, 1 điểm qua biên ngữ cảnh. Thật **Phúc**, V4 / Gallery / J3 **Tài / Tài / Phúc**. Phiếu D/P/T 0.000 / 2.000 / 1.000, tổng margin -0.369 / 0.336 / 0.033, quy tắc votes.
| Cặp | d đầu | d sau | Margin | Thắng | Cột | Khối lượng |
|---|---:|---:|---:|---|---:|---:|
|DP|1.453337|0.882533|-0.244365|P|120|1.0000|
|DT|1.415710|1.101610|-0.124776|T|120|1.0000|
|PT|0.921341|1.107394|0.0917089|P|120|1.0000|

**Phúc so với Tài**. Dấu dương ủng hộ người thật. Tổng theo biên độ / thời gian / động học / quan hệ bằng 0.090 / 0.061 / 0.182 / -0.147. Theo A0 / A1 / A2 / A3 / gas bằng -0.097 / 0.140 / 0.090 / 0.102 / -0.049. Chênh khoảng cách +0.18605.
| Cột | Gốc X / thật / đối thủ | z X / thật / đối thủ | r | s | w | Đóng góp |
|---|---|---|---:|---:|---:|---:|
|Gas.maxDiff|0.089 / 0.108 / 0.241|-0.307 / 0.690 / 7.954|0.487|7.263|0.01201|+0.08724|
|A2.t100|0.188 / 0.188 / 1.594|-0.533 / -0.533 / 3.467|0.500|4.000|0.00916|+0.03664|
|A2-Gas.contrast|1.000 / -0.453 / 1.000|1.71e-13 / -2.946 / 8.98e-13|0.500|2.946|0.02058|-0.06063|
|A3.maxDiff|0.938 / 2.850 / 0.900|0.743 / 3.657 / 0.686|0.591|2.971|0.01360|-0.03885|

Cột có trị tuyệt đối z lớn nhất là A0-A1.rho (-2.351), trọng số 0.00646, đóng góp +0.00023.
Kiểm tra hồi cứu khi bỏ A0 cho cả tập. Mẫu này thành **Phúc**. Trên A sửa 1, mất 1 lượt đúng. Trọng số chung cho Phúc, bỏ độ lặp cho Phúc, loại cột gần hằng cho Phúc.
![Năm kênh của Phúc3 và ba chuẩn](oneshot_j3_figures/288a7c48-2fbf-40a9-8aee-0a077a6c559e.png)
| Lượt · kênh | Nền | SD | Dốc/s | WAIT cuối | E đầu / giữa / cuối | Đỉnh có dấu | AUC + / − | Dư |
|---|---:|---:|---:|---:|---|---:|---|---:|
|Dương1 · A0|1346.250|1.565|-0.083|-4.688|-6.188 / -10.031 / -12.656|-14.250|0.000 / 1163.531|-8.812|
|Dương1 · A1|372.938|0.670|-0.031|0.000|0.000 / -0.750 / -4.500|-5.062|6.188 / 170.719|2.062|
|Dương1 · A2|136.688|0.377|0.003|0.000|0.469 / -0.281 / 0.000|1.125|22.781 / 24.000|4.406|
|Dương1 · A3|1561.031|2.774|-0.148|-6.281|-8.156 / -18.938 / -20.812|-23.531|0.000 / 1901.625|48.562|
|Dương1 · Gas|2.13356e+05|0.549|0.023|0.627|0.721 / 2.212 / 2.564|3.531|224.176 / 0.156|-20.491|
|Phúc1 · A0|1318.125|1.362|-0.071|-4.688|-6.562 / -9.000 / -10.125|-11.250|0.000 / 1026.375|-6.750|
|Phúc1 · A1|366.188|0.477|-0.016|1.125|0.750 / 0.469 / 0.750|1.500|80.531 / 0.375|6.188|
|Phúc1 · A2|135.375|0.381|0.003|-0.188|-0.375 / -0.281 / 0.188|1.875|16.875 / 31.594|3.656|
|Phúc1 · A3|1516.312|3.125|-0.155|1.312|-3.562 / -3.938 / -4.125|-9.938|34.125 / 488.625|52.312|
|Phúc1 · Gas|2.27353e+05|0.592|0.025|-0.399|1.172 / 1.781 / 1.206|2.837|183.146 / 0.000|-20.540|
|Tài1 · A0|1275.188|1.100|-0.056|-1.125|-2.344 / -5.250 / -6.750|-8.625|0.000 / 587.062|-3.281|
|Tài1 · A1|360.938|0.439|-0.010|3.375|4.312 / 4.500 / 4.500|5.625|517.969 / 0.000|8.344|
|Tài1 · A2|133.781|0.491|-0.013|1.406|1.125 / 1.406 / 1.500|3.281|157.125 / 0.094|5.250|
|Tài1 · A3|1467.750|3.191|-0.177|30.375|27.094 / 24.844 / 24.562|33.188|2852.719 / 0.000|65.812|
|Tài1 · Gas|2.41680e+05|0.832|0.022|-1.266|-0.600 / -2.310 / -1.476|-3.957|10.239 / 151.586|-19.203|
|Phúc3 · A0|1237.875|0.790|-0.031|-1.312|-1.875 / -4.312 / -6.375|-7.500|0.000 / 513.938|-1.312|
|Phúc3 · A1|357.938|0.489|-0.011|0.188|0.188 / 1.031 / 1.125|2.250|89.250 / 3.281|5.250|
|Phúc3 · A2|132.938|0.370|-0.004|0.188|0.281 / 0.562 / 0.281|1.875|47.250 / 6.188|4.125|
|Phúc3 · A3|1428.938|1.891|-0.099|2.906|3.656 / 11.250 / 6.750|13.688|796.031 / 1.688|59.719|
|Phúc3 · Gas|2.56867e+05|0.338|0.013|-0.488|-0.338 / -2.196 / -1.011|-2.710|0.999 / 141.081|-19.214|

### 18/12 · Tài2 · 4fc512ba · A và B
Phiên ed12c153, chuẩn d2888f2b / 4b08cf3d / 67103a48 (D/P/T). 2026-12-18T16:54:06.921964+07:00, sau Phucluu_xacminh_E1_02 khoảng 50.3 giây. WAIT / phục hồi 91 / 60 điểm. Nền 23.62 °C, RH 39.74%, 1 điểm qua biên ngữ cảnh. Thật **Tài**, V4 / Gallery / J3 **Tài / Tài / Tài**. Phiếu D/P/T 0.000 / 1.000 / 2.000, tổng margin -0.543 / 0.033 / 0.511, quy tắc votes.
| Cặp | d đầu | d sau | Margin | Thắng | Cột | Khối lượng |
|---|---:|---:|---:|---|---:|---:|
|DP|1.725337|1.140689|-0.203993|P|120|1.0000|
|DT|1.704218|0.840647|-0.339338|T|120|1.0000|
|PT|1.190807|0.842680|-0.171197|T|120|1.0000|

**Tài so với Phúc**. Dấu dương ủng hộ người thật. Tổng theo biên độ / thời gian / động học / quan hệ bằng 0.114 / 0.102 / -0.006 / 0.138. Theo A0 / A1 / A2 / A3 / gas bằng 0.089 / -0.016 / 0.069 / 0.069 / 0.138. Chênh khoảng cách +0.34813.
| Cột | Gốc X / thật / đối thủ | z X / thật / đối thủ | r | s | w | Đóng góp |
|---|---|---|---:|---:|---:|---:|
|A2-Gas.contrast|1.000 / 1.000 / -0.453|6.33e-13 / 8.98e-13 / -2.946|0.500|2.946|0.02058|+0.06063|
|Gas.auc+|4.064 / 10.239 / 183.146|0.100 / 0.292 / 5.670|0.494|5.378|0.00717|+0.03855|
|Gas.minDiff|-0.204 / -0.337 / -0.190|-2.694 / -5.597 / -2.386|0.467|3.211|0.01084|-0.02815|
|A3.slope90|-0.234 / 0.127 / -0.055|-1.982 / 1.108 / -0.447|0.549|1.554|0.01150|-0.01788|

Cột có trị tuyệt đối z lớn nhất là Gas.maxDiff (5.121), trọng số 0.01201, đóng góp +0.01919.
Kiểm tra hồi cứu khi bỏ A1 cho cả tập. Mẫu này thành **Tài**. Trên A sửa 0, mất 1 lượt đúng. Trọng số chung cho Tài, bỏ độ lặp cho Tài, loại cột gần hằng cho Tài.
![Năm kênh của Tài2 và ba chuẩn](oneshot_j3_figures/4fc512ba-0d58-440e-8c2a-1f26c73c15f8.png)
| Lượt · kênh | Nền | SD | Dốc/s | WAIT cuối | E đầu / giữa / cuối | Đỉnh có dấu | AUC + / − | Dư |
|---|---:|---:|---:|---:|---|---:|---|---:|
|Dương1 · A0|1346.250|1.565|-0.083|-4.688|-6.188 / -10.031 / -12.656|-14.250|0.000 / 1163.531|-8.812|
|Dương1 · A1|372.938|0.670|-0.031|0.000|0.000 / -0.750 / -4.500|-5.062|6.188 / 170.719|2.062|
|Dương1 · A2|136.688|0.377|0.003|0.000|0.469 / -0.281 / 0.000|1.125|22.781 / 24.000|4.406|
|Dương1 · A3|1561.031|2.774|-0.148|-6.281|-8.156 / -18.938 / -20.812|-23.531|0.000 / 1901.625|48.562|
|Dương1 · Gas|2.13356e+05|0.549|0.023|0.627|0.721 / 2.212 / 2.564|3.531|224.176 / 0.156|-20.491|
|Phúc1 · A0|1318.125|1.362|-0.071|-4.688|-6.562 / -9.000 / -10.125|-11.250|0.000 / 1026.375|-6.750|
|Phúc1 · A1|366.188|0.477|-0.016|1.125|0.750 / 0.469 / 0.750|1.500|80.531 / 0.375|6.188|
|Phúc1 · A2|135.375|0.381|0.003|-0.188|-0.375 / -0.281 / 0.188|1.875|16.875 / 31.594|3.656|
|Phúc1 · A3|1516.312|3.125|-0.155|1.312|-3.562 / -3.938 / -4.125|-9.938|34.125 / 488.625|52.312|
|Phúc1 · Gas|2.27353e+05|0.592|0.025|-0.399|1.172 / 1.781 / 1.206|2.837|183.146 / 0.000|-20.540|
|Tài1 · A0|1275.188|1.100|-0.056|-1.125|-2.344 / -5.250 / -6.750|-8.625|0.000 / 587.062|-3.281|
|Tài1 · A1|360.938|0.439|-0.010|3.375|4.312 / 4.500 / 4.500|5.625|517.969 / 0.000|8.344|
|Tài1 · A2|133.781|0.491|-0.013|1.406|1.125 / 1.406 / 1.500|3.281|157.125 / 0.094|5.250|
|Tài1 · A3|1467.750|3.191|-0.177|30.375|27.094 / 24.844 / 24.562|33.188|2852.719 / 0.000|65.812|
|Tài1 · Gas|2.41680e+05|0.832|0.022|-1.266|-0.600 / -2.310 / -1.476|-3.957|10.239 / 151.586|-19.203|
|Tài2 · A0|1227.562|1.257|-0.063|-0.844|-2.625 / -2.531 / -4.312|-5.625|0.000 / 368.344|-2.062|
|Tài2 · A1|358.125|0.446|-0.010|1.688|2.062 / 2.062 / 2.531|3.562|256.688 / 0.000|5.531|
|Tài2 · A2|133.125|0.435|-0.005|1.500|0.375 / 0.750 / 0.656|2.250|85.219 / 2.344|3.750|
|Tài2 · A3|1436.812|2.630|-0.107|21.094|10.219 / 11.156 / 12.844|22.875|1403.531 / 0.000|48.469|
|Tài2 · Gas|2.51752e+05|0.406|0.015|-2.080|-0.552 / -0.258 / -1.355|-2.369|4.064 / 86.492|-15.543|

### 19/12 · Dương2 · 2d46e2c8 · A và B
Phiên 8ab7c99e, chuẩn f96f9a3f / ba66ceca / 5fae3dcd (D/P/T). 2026-12-19T21:07:34.452858+07:00, sau Tai_dk_1912_phongTai khoảng 131.1 giây. WAIT / phục hồi 90 / 30 điểm. Nền 29.58 °C, RH 69.53%, 0 điểm qua biên ngữ cảnh. Thật **Dương**, V4 / Gallery / J3 **Phúc / Phúc / Phúc**. Phiếu D/P/T 0.000 / 2.000 / 1.000, tổng margin -0.235 / 0.139 / 0.096, quy tắc votes.
| Cặp | d đầu | d sau | Margin | Thắng | Cột | Khối lượng |
|---|---:|---:|---:|---|---:|---:|
|DP|1.368901|1.068693|-0.123157|P|119|0.9891|
|DT|1.484600|1.187041|-0.111377|T|119|0.9884|
|PT|1.084405|1.118403|0.0154336|P|119|0.9910|

**Dương so với Phúc**. Dấu dương ủng hộ người thật. Tổng theo biên độ / thời gian / động học / quan hệ bằng -0.156 / -0.136 / -0.007 / -0.002. Theo A0 / A1 / A2 / A3 / gas bằng 0.021 / -0.100 / -0.063 / -0.146 / -0.012. Chênh khoảng cách -0.30021.
| Cột | Gốc X / thật / đối thủ | z X / thật / đối thủ | r | s | w | Đóng góp |
|---|---|---|---:|---:|---:|---:|
|Gas.maxDiff|0.106 / 0.106 / 0.064|0.608 / 0.608 / -1.681|0.487|2.290|0.01174|+0.02689|
|A2-A3.rho|0.885 / 0.521 / 0.060|1.719 / 0.681 / -0.632|0.507|1.313|0.01851|+0.02431|
|A0-Gas.rho|0.112 / -0.620 / 0.360|0.657 / -0.803 / 1.151|0.558|1.954|0.02187|-0.02114|
|A3.auc+|2857.219 / 1145.531 / 3028.125|3.867 / 1.417 / 4.112|0.488|2.695|0.00934|-0.02060|

Cột có trị tuyệt đối z lớn nhất là A2.maxDiff (7.000), trọng số 0.00282, đóng góp +0.00000.
Kiểm tra hồi cứu khi bỏ A3 cho cả tập. Mẫu này thành **Tài**. Trên A sửa 1, mất 1 lượt đúng. Trọng số chung cho Phúc, bỏ độ lặp cho Phúc, loại cột gần hằng cho Phúc.
![Năm kênh của Dương2 và ba chuẩn](oneshot_j3_figures/2d46e2c8-45bc-47c5-a304-453aad6d7db9.png)
| Lượt · kênh | Nền | SD | Dốc/s | WAIT cuối | E đầu / giữa / cuối | Đỉnh có dấu | AUC + / − | Dư |
|---|---:|---:|---:|---:|---|---:|---|---:|
|Dương1 · A0|1350.188|0.754|-0.032|-0.844|-1.125 / -1.969 / -2.156|-3.750|0.000 / 220.406|-2.250|
|Dương1 · A1|523.125|1.044|-0.052|-0.188|0.375 / 0.188 / 0.000|1.125|32.531 / 16.969|1.125|
|Dương1 · A2|168.188|0.317|-0.007|0.375|0.188 / 0.094 / 0.000|0.750|20.625 / 9.938|-0.469|
|Dương1 · A3|2018.062|3.652|-0.207|12.188|12.656 / 9.188 / 7.688|13.875|1145.531 / 0.000|3.000|
|Dương1 · Gas|91038.406|0.347|0.016|-1.430|-1.061 / -0.426 / -0.426|-1.693|2.244 / 72.334|-0.585|
|Phúc1 · A0|1343.156|0.925|-0.043|-1.406|-1.781 / -2.906 / -3.844|-4.781|0.000 / 319.781|-3.094|
|Phúc1 · A1|519.562|0.698|-0.033|0.375|0.938 / 1.500 / 3.000|3.750|208.500 / 0.938|4.312|
|Phúc1 · A2|167.438|0.330|-0.002|0.562|0.281 / 0.375 / 0.281|0.938|41.156 / 1.875|-0.281|
|Phúc1 · A3|2019.656|0.789|0.038|18.656|19.031 / 22.781 / 35.156|37.594|3028.125 / 0.000|33.094|
|Phúc1 · Gas|92169.246|0.530|0.010|-0.914|-0.914 / -0.592 / -1.448|-1.767|0.000 / 118.301|-1.820|
|Tài1 · A0|1333.312|0.808|-0.033|-0.656|-0.938 / -1.406 / -2.812|-3.562|0.000 / 209.062|-2.625|
|Tài1 · A1|523.125|0.642|-0.022|1.875|1.125 / 1.219 / 0.938|1.875|120.562 / 0.188|1.312|
|Tài1 · A2|167.812|0.266|0.003|0.938|0.562 / 0.656 / 0.375|1.875|64.875 / 0.375|-0.375|
|Tài1 · A3|2047.125|2.597|-0.143|18.656|10.313 / 11.063 / 4.125|15.375|1026.469 / 0.000|-7.312|
|Tài1 · Gas|92268.906|0.615|0.003|-1.662|-1.289 / -1.715 / -0.915|-2.087|0.000 / 155.259|-1.129|
|Dương2 · A0|1323.562|0.633|-0.026|-0.188|-0.375 / -1.312 / -0.750|-2.250|5.062 / 97.781|-1.031|
|Dương2 · A1|519.000|0.545|-0.019|3.188|3.656 / 4.219 / 4.125|6.000|475.781 / 0.000|4.219|
|Dương2 · A2|167.531|0.356|0.001|1.219|1.219 / 1.219 / 2.531|3.656|212.438 / 0.000|1.500|
|Dương2 · A3|2027.812|0.727|-0.033|24.000|22.125 / 22.312 / 27.750|29.062|2857.219 / 0.000|11.344|
|Dương2 · Gas|93936.344|0.847|-0.006|-3.666|-3.453 / -3.506 / -3.559|-4.195|0.000 / 421.121|-2.920|

### 19/12 · Phúc2 · c934b3dd · A và B
Phiên 8ab7c99e, chuẩn f96f9a3f / ba66ceca / 5fae3dcd (D/P/T). 2026-12-19T21:14:39.544858+07:00, sau Duong_xm_1912_phongTai khoảng 124.8 giây. WAIT / phục hồi 90 / 30 điểm. Nền 29.63 °C, RH 69.66%, 0 điểm qua biên ngữ cảnh. Thật **Phúc**, V4 / Gallery / J3 **Phúc / Dương / Dương**. Phiếu D/P/T 2.000 / 0.000 / 1.000, tổng margin 0.379 / -0.356 / -0.023, quy tắc votes.
| Cặp | d đầu | d sau | Margin | Thắng | Cột | Khối lượng |
|---|---:|---:|---:|---|---:|---:|
|DP|0.756112|1.232232|0.239456|D|120|1.0000|
|DT|0.747115|0.989124|0.139387|D|120|1.0000|
|PT|1.223043|0.968623|-0.116085|T|120|1.0000|

**Phúc so với Dương**. Dấu dương ủng hộ người thật. Tổng theo biên độ / thời gian / động học / quan hệ bằng -0.208 / -0.166 / -0.043 / -0.059. Theo A0 / A1 / A2 / A3 / gas bằng -0.024 / -0.119 / -0.014 / -0.306 / -0.013. Chênh khoảng cách -0.47612.
| Cột | Gốc X / thật / đối thủ | z X / thật / đối thủ | r | s | w | Đóng góp |
|---|---|---|---:|---:|---:|---:|
|A0-A2.rho|-0.399 / -0.205 / 0.234|-1.286 / -0.816 / 0.247|0.514|1.063|0.01790|+0.01902|
|A2.peakTime|77.000 / 57.000 / 2.000|0.684 / 0.263 / -0.895|0.485|1.158|0.00991|+0.01148|
|A3.slope45|-0.204 / 0.247 / -0.111|-2.070 / 3.187 / -0.987|0.420|4.174|0.01033|-0.04313|
|A0-A3.rho|0.344 / -0.859 / 0.656|-0.289 / -2.764 / 0.353|0.542|3.117|0.02259|-0.04142|

Cột có trị tuyệt đối z lớn nhất là Gas.auc+ (3.686), trọng số 0.00323, đóng góp -0.00023.
Kiểm tra hồi cứu khi bỏ A3 cho cả tập. Mẫu này thành **Dương**. Trên A sửa 1, mất 1 lượt đúng. Trọng số chung cho Dương, bỏ độ lặp cho Dương, loại cột gần hằng cho Dương.
![Năm kênh của Phúc2 và ba chuẩn](oneshot_j3_figures/c934b3dd-dfa7-49f2-833e-0134a49f1797.png)
| Lượt · kênh | Nền | SD | Dốc/s | WAIT cuối | E đầu / giữa / cuối | Đỉnh có dấu | AUC + / − | Dư |
|---|---:|---:|---:|---:|---|---:|---|---:|
|Dương1 · A0|1350.188|0.754|-0.032|-0.844|-1.125 / -1.969 / -2.156|-3.750|0.000 / 220.406|-2.250|
|Dương1 · A1|523.125|1.044|-0.052|-0.188|0.375 / 0.188 / 0.000|1.125|32.531 / 16.969|1.125|
|Dương1 · A2|168.188|0.317|-0.007|0.375|0.188 / 0.094 / 0.000|0.750|20.625 / 9.938|-0.469|
|Dương1 · A3|2018.062|3.652|-0.207|12.188|12.656 / 9.188 / 7.688|13.875|1145.531 / 0.000|3.000|
|Dương1 · Gas|91038.406|0.347|0.016|-1.430|-1.061 / -0.426 / -0.426|-1.693|2.244 / 72.334|-0.585|
|Phúc1 · A0|1343.156|0.925|-0.043|-1.406|-1.781 / -2.906 / -3.844|-4.781|0.000 / 319.781|-3.094|
|Phúc1 · A1|519.562|0.698|-0.033|0.375|0.938 / 1.500 / 3.000|3.750|208.500 / 0.938|4.312|
|Phúc1 · A2|167.438|0.330|-0.002|0.562|0.281 / 0.375 / 0.281|0.938|41.156 / 1.875|-0.281|
|Phúc1 · A3|2019.656|0.789|0.038|18.656|19.031 / 22.781 / 35.156|37.594|3028.125 / 0.000|33.094|
|Phúc1 · Gas|92169.246|0.530|0.010|-0.914|-0.914 / -0.592 / -1.448|-1.767|0.000 / 118.301|-1.820|
|Tài1 · A0|1333.312|0.808|-0.033|-0.656|-0.938 / -1.406 / -2.812|-3.562|0.000 / 209.062|-2.625|
|Tài1 · A1|523.125|0.642|-0.022|1.875|1.125 / 1.219 / 0.938|1.875|120.562 / 0.188|1.312|
|Tài1 · A2|167.812|0.266|0.003|0.938|0.562 / 0.656 / 0.375|1.875|64.875 / 0.375|-0.375|
|Tài1 · A3|2047.125|2.597|-0.143|18.656|10.313 / 11.063 / 4.125|15.375|1026.469 / 0.000|-7.312|
|Tài1 · Gas|92268.906|0.615|0.003|-1.662|-1.289 / -1.715 / -0.915|-2.087|0.000 / 155.259|-1.129|
|Phúc2 · A0|1317.000|0.798|-0.034|-2.250|-2.906 / -3.188 / -4.031|-5.250|0.000 / 400.875|-3.188|
|Phúc2 · A1|516.375|0.545|-0.017|0.281|-1.125 / -1.312 / -1.312|-2.438|0.000 / 157.312|-0.094|
|Phúc2 · A2|168.938|0.291|-0.00026|-0.375|-0.188 / -0.188 / 0.094|-1.125|9.188 / 26.438|-0.188|
|Phúc2 · A3|2019.188|0.861|-0.034|9.844|0.094 / -2.906 / -3.188|-6.000|51.094 / 278.438|-6.469|
|Phúc2 · Gas|93962.195|0.826|-0.004|-1.764|0.829 / 0.968 / 1.052|1.721|119.359 / 0.000|0.110|

### 19/12 · Phúc3 · 1f18d8f1 · A và B
Phiên 8ab7c99e, chuẩn f96f9a3f / ba66ceca / 5fae3dcd (D/P/T). 2026-12-19T21:22:10.375858+07:00, sau Phuc_xm_1912_phongTai khoảng 150.6 giây. WAIT / phục hồi 90 / 30 điểm. Nền 29.68 °C, RH 69.37%, 0 điểm qua biên ngữ cảnh. Thật **Phúc**, V4 / Gallery / J3 **Phúc / Phúc / Tài**. Phiếu D/P/T 1.000 / 0.000 / 2.000, tổng margin 0.055 / -0.326 / 0.271, quy tắc votes.
| Cặp | d đầu | d sau | Margin | Thắng | Cột | Khối lượng |
|---|---:|---:|---:|---|---:|---:|
|DP|1.066557|1.384880|0.129852|D|120|1.0000|
|DT|1.167909|1.005386|-0.0747814|T|120|1.0000|
|PT|1.404970|0.944302|-0.19609|T|120|1.0000|

**Phúc so với Tài**. Dấu dương ủng hộ người thật. Tổng theo biên độ / thời gian / động học / quan hệ bằng -0.071 / -0.041 / -0.113 / -0.235. Theo A0 / A1 / A2 / A3 / gas bằng -0.145 / 0.030 / -0.120 / -0.183 / -0.043. Chênh khoảng cách -0.46067.
| Cột | Gốc X / thật / đối thủ | z X / thật / đối thủ | r | s | w | Đóng góp |
|---|---|---|---:|---:|---:|---:|
|A1-A2.rho|0.602 / 0.096 / -0.349|1.108 / -0.122 / -1.204|0.457|1.082|0.01575|+0.01705|
|A1.slope0|0.040 / 0.028 / -0.016|1.036 / 0.735 / -0.425|0.472|1.160|0.01019|+0.01182|
|A0-A3.rho|0.824 / -0.859 / 0.933|0.699 / -2.764 / 0.924|0.542|3.688|0.02264|-0.07332|
|A0-Gas.rho|-0.828 / 0.360 / -0.619|-1.219 / 1.151 / -0.803|0.558|1.954|0.02155|-0.04211|

Cột có trị tuyệt đối z lớn nhất là A1.auc+ (4.597), trọng số 0.00761, đóng góp +0.00434.
Kiểm tra hồi cứu khi bỏ A3 cho cả tập. Mẫu này thành **Tài**. Trên A sửa 1, mất 1 lượt đúng. Trọng số chung cho Tài, bỏ độ lặp cho Tài, loại cột gần hằng cho Tài.
![Năm kênh của Phúc3 và ba chuẩn](oneshot_j3_figures/1f18d8f1-2dbe-4179-b243-a1f9b0b05b3b.png)
| Lượt · kênh | Nền | SD | Dốc/s | WAIT cuối | E đầu / giữa / cuối | Đỉnh có dấu | AUC + / − | Dư |
|---|---:|---:|---:|---:|---|---:|---|---:|
|Dương1 · A0|1350.188|0.754|-0.032|-0.844|-1.125 / -1.969 / -2.156|-3.750|0.000 / 220.406|-2.250|
|Dương1 · A1|523.125|1.044|-0.052|-0.188|0.375 / 0.188 / 0.000|1.125|32.531 / 16.969|1.125|
|Dương1 · A2|168.188|0.317|-0.007|0.375|0.188 / 0.094 / 0.000|0.750|20.625 / 9.938|-0.469|
|Dương1 · A3|2018.062|3.652|-0.207|12.188|12.656 / 9.188 / 7.688|13.875|1145.531 / 0.000|3.000|
|Dương1 · Gas|91038.406|0.347|0.016|-1.430|-1.061 / -0.426 / -0.426|-1.693|2.244 / 72.334|-0.585|
|Phúc1 · A0|1343.156|0.925|-0.043|-1.406|-1.781 / -2.906 / -3.844|-4.781|0.000 / 319.781|-3.094|
|Phúc1 · A1|519.562|0.698|-0.033|0.375|0.938 / 1.500 / 3.000|3.750|208.500 / 0.938|4.312|
|Phúc1 · A2|167.438|0.330|-0.002|0.562|0.281 / 0.375 / 0.281|0.938|41.156 / 1.875|-0.281|
|Phúc1 · A3|2019.656|0.789|0.038|18.656|19.031 / 22.781 / 35.156|37.594|3028.125 / 0.000|33.094|
|Phúc1 · Gas|92169.246|0.530|0.010|-0.914|-0.914 / -0.592 / -1.448|-1.767|0.000 / 118.301|-1.820|
|Tài1 · A0|1333.312|0.808|-0.033|-0.656|-0.938 / -1.406 / -2.812|-3.562|0.000 / 209.062|-2.625|
|Tài1 · A1|523.125|0.642|-0.022|1.875|1.125 / 1.219 / 0.938|1.875|120.562 / 0.188|1.312|
|Tài1 · A2|167.812|0.266|0.003|0.938|0.562 / 0.656 / 0.375|1.875|64.875 / 0.375|-0.375|
|Tài1 · A3|2047.125|2.597|-0.143|18.656|10.313 / 11.063 / 4.125|15.375|1026.469 / 0.000|-7.312|
|Tài1 · Gas|92268.906|0.615|0.003|-1.662|-1.289 / -1.715 / -0.915|-2.087|0.000 / 155.259|-1.129|
|Phúc3 · A0|1308.000|0.712|-0.027|-0.375|-0.188 / -0.656 / -1.312|-2.438|4.875 / 91.969|0.188|
|Phúc3 · A1|511.594|0.538|-0.016|4.969|6.000 / 6.656 / 5.156|7.781|734.625 / 0.000|4.781|
|Phúc3 · A2|168.562|0.359|0.002|1.875|1.688 / 1.688 / 1.125|2.438|180.375 / 0.000|0.750|
|Phúc3 · A3|1999.406|1.170|-0.020|24.469|24.656 / 18.562 / 7.781|26.156|2103.094 / 0.000|-4.406|
|Phúc3 · Gas|95034.812|0.306|-0.002|-1.245|-1.052 / -0.555 / 1.035|-3.331|31.136 / 87.107|0.195|

### 19/12 · Dương3 · c23f87d7 · A và B
Phiên 8ab7c99e, chuẩn f96f9a3f / ba66ceca / 5fae3dcd (D/P/T). 2026-12-19T21:31:20.566858+07:00, sau Phuc_xm_1912_phongTai_02 khoảng 249.9 giây. WAIT / phục hồi 91 / 30 điểm. Nền 29.67 °C, RH 68.95%, 1 điểm qua biên ngữ cảnh. Thật **Dương**, V4 / Gallery / J3 **Phúc / Phúc / Tài**. Phiếu D/P/T 0.000 / 1.000 / 2.000, tổng margin -2.52e-11 / 1.94e-12 / 2.32e-11, quy tắc votes.
| Cặp | d đầu | d sau | Margin | Thắng | Cột | Khối lượng |
|---|---:|---:|---:|---|---:|---:|
|DP|5533493423.001305|5533493422.884609|-1.05445e-11|P|120|1.0000|
|DT|6189795371.502459|6189795371.321547|-1.46137e-11|T|120|1.0000|
|PT|1660132930.614615|1660132930.586048|-8.60364e-12|T|120|1.0000|

**Dương so với Tài**. Dấu dương ủng hộ người thật. Tổng theo biên độ / thời gian / động học / quan hệ bằng -0.133 / -0.095 / -0.032 / 0.080. Theo A0 / A1 / A2 / A3 / gas bằng 0.010 / -0.020 / -0.147 / 0.030 / -0.055. Chênh khoảng cách -0.18091.
| Cột | Gốc X / thật / đối thủ | z X / thật / đối thủ | r | s | w | Đóng góp |
|---|---|---|---:|---:|---:|---:|
|A1-A2.rho|0.256 / 0.141 / -0.349|0.268 / -0.011 / -1.204|0.457|1.193|0.01833|+0.02187|
|A3.minDiff|-0.263 / -0.225 / -0.562|0.737 / 0.947 / -0.947|0.490|1.895|0.01309|+0.01929|
|A2.absmax|1.875 / 0.750 / 1.875|0.800 / -1.600 / 0.800|0.476|2.400|0.01038|-0.02492|
|A2.max|1.875 / 0.750 / 1.875|0.800 / -1.600 / 0.800|0.476|2.400|0.01038|-0.02492|

Cột có trị tuyệt đối z lớn nhất là A0-A2.contrast (3.32102e+11), trọng số 0.01864, đóng góp +0.01632.
Kiểm tra hồi cứu khi bỏ A2 cho cả tập. Mẫu này thành **Tài**. Trên A sửa 1, mất 1 lượt đúng. Trọng số chung cho Tài, bỏ độ lặp cho Tài, loại cột gần hằng cho Tài.
![Năm kênh của Dương3 và ba chuẩn](oneshot_j3_figures/c23f87d7-9630-4f66-8f84-436244c9b966.png)
| Lượt · kênh | Nền | SD | Dốc/s | WAIT cuối | E đầu / giữa / cuối | Đỉnh có dấu | AUC + / − | Dư |
|---|---:|---:|---:|---:|---|---:|---|---:|
|Dương1 · A0|1350.188|0.754|-0.032|-0.844|-1.125 / -1.969 / -2.156|-3.750|0.000 / 220.406|-2.250|
|Dương1 · A1|523.125|1.044|-0.052|-0.188|0.375 / 0.188 / 0.000|1.125|32.531 / 16.969|1.125|
|Dương1 · A2|168.188|0.317|-0.007|0.375|0.188 / 0.094 / 0.000|0.750|20.625 / 9.938|-0.469|
|Dương1 · A3|2018.062|3.652|-0.207|12.188|12.656 / 9.188 / 7.688|13.875|1145.531 / 0.000|3.000|
|Dương1 · Gas|91038.406|0.347|0.016|-1.430|-1.061 / -0.426 / -0.426|-1.693|2.244 / 72.334|-0.585|
|Phúc1 · A0|1343.156|0.925|-0.043|-1.406|-1.781 / -2.906 / -3.844|-4.781|0.000 / 319.781|-3.094|
|Phúc1 · A1|519.562|0.698|-0.033|0.375|0.938 / 1.500 / 3.000|3.750|208.500 / 0.938|4.312|
|Phúc1 · A2|167.438|0.330|-0.002|0.562|0.281 / 0.375 / 0.281|0.938|41.156 / 1.875|-0.281|
|Phúc1 · A3|2019.656|0.789|0.038|18.656|19.031 / 22.781 / 35.156|37.594|3028.125 / 0.000|33.094|
|Phúc1 · Gas|92169.246|0.530|0.010|-0.914|-0.914 / -0.592 / -1.448|-1.767|0.000 / 118.301|-1.820|
|Tài1 · A0|1333.312|0.808|-0.033|-0.656|-0.938 / -1.406 / -2.812|-3.562|0.000 / 209.062|-2.625|
|Tài1 · A1|523.125|0.642|-0.022|1.875|1.125 / 1.219 / 0.938|1.875|120.562 / 0.188|1.312|
|Tài1 · A2|167.812|0.266|0.003|0.938|0.562 / 0.656 / 0.375|1.875|64.875 / 0.375|-0.375|
|Tài1 · A3|2047.125|2.597|-0.143|18.656|10.313 / 11.063 / 4.125|15.375|1026.469 / 0.000|-7.312|
|Tài1 · Gas|92268.906|0.615|0.003|-1.662|-1.289 / -1.715 / -0.915|-2.087|0.000 / 155.259|-1.129|
|Dương3 · A0|1300.688|0.518|0.007|0.094|0.656 / 1.688 / 2.250|3.375|185.344 / 1.125|3.469|
|Dương3 · A1|506.812|0.753|-0.037|0.375|0.750 / 1.687 / 2.625|3.562|202.594 / 0.188|3.750|
|Dương3 · A2|169.125|0.348|-0.004|0.844|0.938 / 0.938 / 0.938|1.875|108.562 / 0.188|0.375|
|Dương3 · A3|1963.125|2.639|-0.137|17.250|18.656 / 22.500 / 26.625|28.688|2721.844 / 0.000|19.781|
|Dương3 · Gas|96841.312|0.364|0.012|-2.798|-2.604 / -2.715 / -5.214|-5.644|0.000 / 426.067|-5.107|

### 19/12 · Phúc4 · 5f7b402c · A và B
Phiên 8ab7c99e, chuẩn f96f9a3f / ba66ceca / 5fae3dcd (D/P/T). 2026-12-19T21:47:47.276858+07:00, sau Duong_cf_1912_phongTai khoảng 144.5 giây. WAIT / phục hồi 90 / 30 điểm. Nền 29.83 °C, RH 70.97%, 0 điểm qua biên ngữ cảnh. Thật **Phúc**, V4 / Gallery / J3 **Dương / Dương / Dương**. Phiếu D/P/T 2.000 / 0.000 / 1.000, tổng margin 4.39e-11 / -1.55e-10 / 1.11e-10, quy tắc votes.
| Cặp | d đầu | d sau | Margin | Thắng | Cột | Khối lượng |
|---|---:|---:|---:|---|---:|---:|
|DP|6012169324.297165|6012169324.769954|3.93193e-11|D|120|1.0000|
|DT|6725244797.708877|6725244797.770171|4.55705e-12|D|120|1.0000|
|PT|1803743045.918658|1803743045.501593|-1.15611e-10|T|120|1.0000|

**Phúc so với Dương**. Dấu dương ủng hộ người thật. Tổng theo biên độ / thời gian / động học / quan hệ bằng -0.177 / -0.140 / 0.017 / -0.173. Theo A0 / A1 / A2 / A3 / gas bằng -0.143 / -0.101 / 0.018 / -0.251 / 0.003. Chênh khoảng cách -0.47279.
| Cột | Gốc X / thật / đối thủ | z X / thật / đối thủ | r | s | w | Đóng góp |
|---|---|---|---:|---:|---:|---:|
|A3.slope45|0.344 / 0.247 / -0.111|4.316 / 3.187 / -0.987|0.420|4.174|0.01033|+0.04313|
|A2-A3.rho|0.139 / 0.060 / 0.521|-0.405 / -0.632 / 0.681|0.507|1.313|0.01851|+0.01591|
|A0-A3.rho|0.773 / -0.859 / 0.656|0.593 / -2.764 / 0.353|0.542|3.117|0.02259|-0.07040|
|A0-A1.rho|0.768 / -0.891 / 0.385|0.839 / -2.551 / 0.057|0.547|2.608|0.02231|-0.05818|

Cột có trị tuyệt đối z lớn nhất là A0-A2.contrast (3.60831e+11), trọng số 0.01666, đóng góp -0.01477.
Kiểm tra hồi cứu khi bỏ A3 cho cả tập. Mẫu này thành **Dương**. Trên A sửa 1, mất 1 lượt đúng. Trọng số chung cho Dương, bỏ độ lặp cho Dương, loại cột gần hằng cho Dương.
![Năm kênh của Phúc4 và ba chuẩn](oneshot_j3_figures/5f7b402c-cde6-4d3a-9803-f140cfc41554.png)
| Lượt · kênh | Nền | SD | Dốc/s | WAIT cuối | E đầu / giữa / cuối | Đỉnh có dấu | AUC + / − | Dư |
|---|---:|---:|---:|---:|---|---:|---|---:|
|Dương1 · A0|1350.188|0.754|-0.032|-0.844|-1.125 / -1.969 / -2.156|-3.750|0.000 / 220.406|-2.250|
|Dương1 · A1|523.125|1.044|-0.052|-0.188|0.375 / 0.188 / 0.000|1.125|32.531 / 16.969|1.125|
|Dương1 · A2|168.188|0.317|-0.007|0.375|0.188 / 0.094 / 0.000|0.750|20.625 / 9.938|-0.469|
|Dương1 · A3|2018.062|3.652|-0.207|12.188|12.656 / 9.188 / 7.688|13.875|1145.531 / 0.000|3.000|
|Dương1 · Gas|91038.406|0.347|0.016|-1.430|-1.061 / -0.426 / -0.426|-1.693|2.244 / 72.334|-0.585|
|Phúc1 · A0|1343.156|0.925|-0.043|-1.406|-1.781 / -2.906 / -3.844|-4.781|0.000 / 319.781|-3.094|
|Phúc1 · A1|519.562|0.698|-0.033|0.375|0.938 / 1.500 / 3.000|3.750|208.500 / 0.938|4.312|
|Phúc1 · A2|167.438|0.330|-0.002|0.562|0.281 / 0.375 / 0.281|0.938|41.156 / 1.875|-0.281|
|Phúc1 · A3|2019.656|0.789|0.038|18.656|19.031 / 22.781 / 35.156|37.594|3028.125 / 0.000|33.094|
|Phúc1 · Gas|92169.246|0.530|0.010|-0.914|-0.914 / -0.592 / -1.448|-1.767|0.000 / 118.301|-1.820|
|Tài1 · A0|1333.312|0.808|-0.033|-0.656|-0.938 / -1.406 / -2.812|-3.562|0.000 / 209.062|-2.625|
|Tài1 · A1|523.125|0.642|-0.022|1.875|1.125 / 1.219 / 0.938|1.875|120.562 / 0.188|1.312|
|Tài1 · A2|167.812|0.266|0.003|0.938|0.562 / 0.656 / 0.375|1.875|64.875 / 0.375|-0.375|
|Tài1 · A3|2047.125|2.597|-0.143|18.656|10.313 / 11.063 / 4.125|15.375|1026.469 / 0.000|-7.312|
|Tài1 · Gas|92268.906|0.615|0.003|-1.662|-1.289 / -1.715 / -0.915|-2.087|0.000 / 155.259|-1.129|
|Phúc4 · A0|1305.375|0.819|-0.031|0.000|-0.562 / 0.375 / 0.750|2.062|49.500 / 22.312|2.438|
|Phúc4 · A1|509.906|1.375|-0.075|-2.531|-3.281 / -2.625 / -1.031|-4.219|0.000 / 277.781|0.469|
|Phúc4 · A2|170.719|0.315|-0.003|-0.094|0.094 / 0.281 / 0.281|1.219|27.844 / 5.531|0.000|
|Phúc4 · A3|2008.313|6.115|-0.349|-8.719|-13.688 / -9.469 / -1.313|-15.188|1.688 / 945.656|-11.063|
|Phúc4 · Gas|89698.672|0.364|0.008|-1.254|-1.098 / -1.926 / -1.978|-2.799|0.000 / 203.186|-1.254|

### 19/12 · Tài2 · 9ed06f27 · A và B
Phiên 8ab7c99e, chuẩn f96f9a3f / ba66ceca / 5fae3dcd (D/P/T). 2026-12-19T21:55:33.189858+07:00, sau Phuc_xm_1912_phongTai_03 khoảng 165.6 giây. WAIT / phục hồi 90 / 30 điểm. Nền 29.76 °C, RH 71.83%, 0 điểm qua biên ngữ cảnh. Thật **Tài**, V4 / Gallery / J3 **Tài / Tài / Phúc**. Phiếu D/P/T 0.000 / 2.000 / 1.000, tổng margin -3.57e-11 / 1.82e-11 / 1.75e-11, quy tắc votes.
| Cặp | d đầu | d sau | Margin | Thắng | Cột | Khối lượng |
|---|---:|---:|---:|---|---:|---:|
|DP|6012169325.065914|6012169324.859519|-1.71648e-11|P|120|1.0000|
|DT|6725244798.583428|6725244798.334290|-1.85227e-11|T|120|1.0000|
|PT|1803743046.099434|1803743046.103173|1.03642e-12|P|120|1.0000|

**Tài so với Phúc**. Dấu dương ủng hộ người thật. Tổng theo biên độ / thời gian / động học / quan hệ bằng -0.073 / -0.057 / 0.076 / 0.050. Theo A0 / A1 / A2 / A3 / gas bằng 0.015 / -0.003 / 0.094 / -0.143 / 0.034. Chênh khoảng cách -0.00374.
| Cột | Gốc X / thật / đối thủ | z X / thật / đối thủ | r | s | w | Đóng góp |
|---|---|---|---:|---:|---:|---:|
|A0-A1.rho|0.759 / 0.031 / -0.891|0.821 / -0.667 / -2.551|0.547|1.883|0.02100|+0.03955|
|Gas.maxDiff|0.142 / 0.107 / 0.064|2.528 / 0.621 / -1.681|0.487|2.302|0.01188|+0.02734|
|A0-Gas.rho|0.652 / -0.619 / 0.360|1.734 / -0.803 / 1.151|0.558|1.954|0.02155|-0.04211|
|A0-A2.rho|-0.544 / 0.625 / -0.205|-1.637 / 1.192 / -0.816|0.514|2.008|0.01993|-0.04001|

Cột có trị tuyệt đối z lớn nhất là A0-A2.contrast (3.60831e+11), trọng số 0.00500, đóng góp +0.00005.
Kiểm tra hồi cứu khi bỏ A3 cho cả tập. Mẫu này thành **Tài**. Trên A sửa 1, mất 1 lượt đúng. Trọng số chung cho Tài, bỏ độ lặp cho Tài, loại cột gần hằng cho Phúc.
![Năm kênh của Tài2 và ba chuẩn](oneshot_j3_figures/9ed06f27-2c04-47f5-9fad-167d8bee10c8.png)
| Lượt · kênh | Nền | SD | Dốc/s | WAIT cuối | E đầu / giữa / cuối | Đỉnh có dấu | AUC + / − | Dư |
|---|---:|---:|---:|---:|---|---:|---|---:|
|Dương1 · A0|1350.188|0.754|-0.032|-0.844|-1.125 / -1.969 / -2.156|-3.750|0.000 / 220.406|-2.250|
|Dương1 · A1|523.125|1.044|-0.052|-0.188|0.375 / 0.188 / 0.000|1.125|32.531 / 16.969|1.125|
|Dương1 · A2|168.188|0.317|-0.007|0.375|0.188 / 0.094 / 0.000|0.750|20.625 / 9.938|-0.469|
|Dương1 · A3|2018.062|3.652|-0.207|12.188|12.656 / 9.188 / 7.688|13.875|1145.531 / 0.000|3.000|
|Dương1 · Gas|91038.406|0.347|0.016|-1.430|-1.061 / -0.426 / -0.426|-1.693|2.244 / 72.334|-0.585|
|Phúc1 · A0|1343.156|0.925|-0.043|-1.406|-1.781 / -2.906 / -3.844|-4.781|0.000 / 319.781|-3.094|
|Phúc1 · A1|519.562|0.698|-0.033|0.375|0.938 / 1.500 / 3.000|3.750|208.500 / 0.938|4.312|
|Phúc1 · A2|167.438|0.330|-0.002|0.562|0.281 / 0.375 / 0.281|0.938|41.156 / 1.875|-0.281|
|Phúc1 · A3|2019.656|0.789|0.038|18.656|19.031 / 22.781 / 35.156|37.594|3028.125 / 0.000|33.094|
|Phúc1 · Gas|92169.246|0.530|0.010|-0.914|-0.914 / -0.592 / -1.448|-1.767|0.000 / 118.301|-1.820|
|Tài1 · A0|1333.312|0.808|-0.033|-0.656|-0.938 / -1.406 / -2.812|-3.562|0.000 / 209.062|-2.625|
|Tài1 · A1|523.125|0.642|-0.022|1.875|1.125 / 1.219 / 0.938|1.875|120.562 / 0.188|1.312|
|Tài1 · A2|167.812|0.266|0.003|0.938|0.562 / 0.656 / 0.375|1.875|64.875 / 0.375|-0.375|
|Tài1 · A3|2047.125|2.597|-0.143|18.656|10.313 / 11.063 / 4.125|15.375|1026.469 / 0.000|-7.312|
|Tài1 · Gas|92268.906|0.615|0.003|-1.662|-1.289 / -1.715 / -0.915|-2.087|0.000 / 155.259|-1.129|
|Tài2 · A0|1305.000|0.602|-0.012|3.750|3.750 / 4.125 / 4.500|5.625|495.188 / 0.000|5.531|
|Tài2 · A1|500.625|0.563|-0.026|4.125|4.313 / 4.500 / 5.062|6.000|555.938 / 0.000|5.531|
|Tài2 · A2|171.188|0.279|-0.001|2.625|2.438 / 2.062 / 1.688|3.000|251.344 / 0.000|0.750|
|Tài2 · A3|1965.938|2.321|-0.128|32.531|29.531 / 26.062 / 26.438|32.625|3298.406 / 0.000|12.188|
|Tài2 · Gas|87581.250|0.363|-0.007|-3.232|-2.533 / -1.224 / -0.716|-2.933|0.308 / 181.409|0.308|

