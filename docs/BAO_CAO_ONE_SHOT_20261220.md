# Nhận diện mùi trong ngày với một mẫu chuẩn mỗi người

**Bản bàn giao một model** · [Tải RoboNose_J3_55.zip](../delivery/RoboNose_J3_55.zip) · [Hướng dẫn và 25 cấu hình đạt 8/10](../delivery/RoboNose_J3_55/README.md). Đổi `SO_DOAN = 55` ở [dòng đầu run.py](../delivery/RoboNose_J3_55/run.py#L1), lưu và đăng ký lại vào tệp phiên mới. Các bản 55, 56, 57, 59 và 65 cùng đạt 8/10 với L2 và 24/61 khi thay chuẩn. Thư mục `RoboNose_J3_BanGiao` dùng `CAU_HINH.json` riêng cho bản trước.

**J3 only_time · [Đủ 115 bản từ 6 đến 120 đoạn](../delivery/J3_6_120/README.md) · [Tải tất cả gói riêng](../delivery/J3_6_120/J3_6_120.zip).** 25 bản đồng hạng 8/10 khi L2 chọn chuẩn, gồm bản gốc 6 đoạn. Các bản 55, 56, 57, 59 và 65 đoạn còn đồng dẫn đầu khi thay chuẩn với 24/61 so với 22/61 của bản gốc. Cả 115 bản đều đạt 6/13 nếu giữ chuẩn đầu. Đã đối chiếu khớp cả 14 bản cũ. Các phép thử dùng lại 23 mẫu trong ba phiên.

**J3 only_time · [So sánh 14 cách chia 120 giây](../delivery/J3_windows/README.md) · [Gói thử riêng](../delivery/J3_windows/J3_windows.zip).** Giữ chuẩn đầu thì cả 14 bản cùng đúng 6/13. Với L2, bản 6 đoạn đạt 8/10, bản 12 đoạn giảm còn 6/10. Chưa có bản chia nhỏ hơn vượt mốc 8/10.

**Bộ chạy offline đã kiểm tra sau khi đóng gói.** [Gói riêng và bảng so sánh 85 cấu hình](../delivery/RoboNose/README.md) · [Tải trọn bộ](../delivery/RoboNose_Separate.zip) · [Gallery](../delivery/RoboNose/cards/Gallery.md) · [G](../delivery/RoboNose/cards/G.md). Cùng chấm chín lượt cuối, L2 đưa Gallery từ 5/9 lên 6/9 và G từ 4/9 lên 6/9. Chấm cả mười lượt sau mốc khóa L2, Gallery đạt 7/10, G đạt 6/10. Bản J3 chỉ dùng cửa sổ thời gian đạt 8/10, cần xác nhận trên phiên mới.

**Chọn mẫu trong từng buổi · L2.** [Báo cáo và đồ thị](ROBONOSE_MAU_DEP_TRONG_BUOI.md) · [Từng cấu hình và từng bộ chuẩn](ROBONOSE_MAU_DEP_CHI_TIET.md). G ngày 19 nhận đúng 1/3 với chuẩn đầu, 2/3 với chuẩn có đáp ứng mạnh nhất, 3/3 với chuẩn L2 trên cùng ba lượt cuối. Khóa sau năm lượt và chấm cả Phúc 3 thì đạt 3/4. Ngày 04 và 18 chưa cải thiện với L2. Giữ nguyên các kết quả trước để đối chiếu.

**Kiểm tra toàn bộ tổ hợp trong phiên · 20/12/2026.** [Bảng tra từng lỗi, model và bộ chuẩn](ROBONOSE_DOI_CHIEU_TUNG_MAU.html) · [Phân tích tín hiệu và kết quả 82 cấu hình theo ngày](ROBONOSE_DOI_CHIEU_TUNG_MAU.md). Trong 240 trường hợp mỗi cấu hình, 61 trường hợp có đủ ba chuẩn trước truy vấn. Với hai lượt cuối mỗi người ngày 19, chưa cấu hình nào đúng 3/3. Giữ Dương 2 và Tài 1, đổi Phúc 3 về Phúc 2 giúp E và G đúng ba lượt cuối nhưng cả hai sai Phúc 3, tức 3/4 nếu chấm đủ. Không có quy tắc chung để tự thay chuẩn bằng lượt mới nhất.

**Vòng K · [Báo cáo riêng, mã nguồn và lệnh thử một mẫu](../experiments/oneshot_k1/README.md).** K1 khớp Gallery trên 13 lượt demo. K2 nhỉnh hơn V4 khi đổi chuẩn nhưng giảm một lượt đúng khi đăng ký trước. Giữ nguyên bảng lịch sử ở mục 13. Bảng dưới đây so sánh trực tiếp các ứng viên mới với hai mốc cũ theo từng ngày.

| Hạng theo demo | Model | 04/12 | 18/12 | 19/12 | Sau đăng ký | Đổi chuẩn, lượt lặp |
|---:|---|---:|---:|---:|---:|---:|
| 1 | Gallery Z+BME | 4/4 | 1/3 | 2/6 | 7/13 | 114/240 |
| 1 | V4 | 3/4 | 1/3 | 3/6 | 7/13 | 117/240 |
| 1 | K1 · điều chỉnh theo độ nhạy với nền | 4/4 | 1/3 | 2/6 | 7/13 | 116/240 |
| 4 | K2 · chiếu vector V4 | 3/4 | 1/3 | 2/6 | 6/13 | 121/240 |
| 4 | K2_mix · chiếu ba nhánh | 4/4 | 1/3 | 1/6 | 6/13 | 113/240 |
| 6 | K3 · học trọng số lịch sử | 1/4 | 1/3 | 3/6 | 5/13 | 101/240 |
| 6 | K3_prior · điều chuẩn theo tỷ trọng cũ | 3/4 | 1/3 | 1/6 | 5/13 | 113/240 |

K1 có sáu ca sai mà cả 37 cách ước lượng đều đồng thuận. Hai ca không nhất trí hoàn toàn lại đúng. Độ ổn định trong một lượt chưa đủ để kết luận mẫu chuẩn đại diện tốt. Không tự động loại mẫu, không thay model trên Pi. Toàn bộ mã vòng K nằm riêng trong experiments/oneshot_k1.

**Cập nhật J3 ngày 20/12.** [Xem bảng xếp hạng 12 model](#xep-hang-j3) · [Báo cáo chi tiết từng lỗi](BAO_CAO_ONE_SHOT_J3.md) · [Đặc tả và kết quả J3](../ROBONOSE_J3_KIEN_TRUC_VA_TRIEN_KHAI.md). Giữ Gallery trên Pi. J3 chưa đạt mục tiêu nhận diện trọn phiên.

**RoboNose • Kiểm nghiệm offline ngày 20/12/2026 • Dương, Phúc, Tài**

**Đọc nhanh theo từng phiên ở mục 12.** Chọn mẫu đầu tiên mỗi người và chấm toàn bộ mẫu thường còn lại trong chính phiên đó, Gallery và V4 cùng đúng 8/14. Khi chỉ chấm các lượt đo sau khi đăng ký đủ ba người, cả hai đúng 7/13. [Xem tín hiệu gốc sau trừ nền](one_shot_session_traces.png).

**Cập nhật vòng 2 ở mục 7–11.** Bốn kiến trúc mới đạt 5–6/13 lượt đúng. Gallery và V4 vẫn dẫn đầu với 7/13. [Xem bảng dự đoán từng lượt](one_shot_20261220_predictions.png). Mục 1–6 giữ kết quả vòng đầu để đối chiếu.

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

## Kết luận cho buổi demo

**Giữ Gallery Z+BME làm mốc trên Pi và chạy V4 độc lập để đối chiếu.** Cả hai đúng 7/13 lượt sau đăng ký (53,8%). Ngày 04 Gallery đúng 4/4, ngày 19 V4 đúng 3/6. Chưa có bằng chứng để thay Gallery bằng các kiến trúc mới. Nếu mục tiêu là gọi đúng cả ba người liên tục, dữ liệu này chưa đủ để cam kết.

Ba vấn đề ảnh hưởng trực tiếp đến quyết định:

- **Kết quả lệch theo người.** V4 đúng Tài 4/4, Phúc 2/5, Dương 1/4. Ngày 19 cả hai lượt Dương đều bị gọi là Phúc.
- **Thêm biến thể có thể làm mất thông tin.** Trong 240 dự đoán lặp, V4 thêm biến thể làm sai 4 lần V4 gốc đã đúng và không sửa được lần sai nào. Ưu tiên kiểm tra độ lặp lại của mẫu thật trước khi tăng số biến thể.
- **Mức tách biệt thay đổi theo phiên.** Khoảng cách giữa điểm trung bình cùng người và khác người của V4 giảm từ 0,167 ngày 04 xuống 0,016 ngày 19. Môi trường và thứ tự đo là các yếu tố cần kiểm soát, chưa xác định được nguyên nhân vật lý duy nhất.

## 1. Câu hỏi và thiết kế kiểm nghiệm

Bài toán nhận diện đóng 1 trong 3 người. Mỗi người cung cấp một mẫu có nhãn. Mỗi truy vấn được chấm độc lập, chọn điểm cao nhất, cho phép lặp danh tính. Không dùng nhãn truy vấn để cập nhật mẫu chuẩn, không ép mỗi người xuất hiện một lần. Không đánh giá phát hiện người lạ hoặc xác thực danh tính kiểu chấp nhận/từ chối.

| Ngày tháng 12 | Dương / Phúc / Tài | Hoàn tất đăng ký theo giờ bắt đầu lượt Tài 1 | Số truy vấn sau đăng ký | Số bộ chuẩn × số truy vấn còn lại |
|---|---|---|---:|---:|
| 04 | 2 / 2 / 3 | 16:00:27 | 4 | 12 × 4 |
| 18 | 2 / 3 / 2 | 16:28:42 | 3 | 12 × 4 |
| 19 | 3 / 4 / 2 | 21:00:23 | 6 | 24 × 6 |

**Phép thử chính** lấy lượt đầu của mỗi người làm chuẩn và chỉ chấm các lượt bắt đầu sau lượt chuẩn cuối. Phúc 2 ngày 18 lúc 16:21:17 có trước Tài 1 nên bị loại khỏi phép này. Đây là lý do các kết quả trước chấm đủ 14 lượt có mẫu số khác. Mỗi ngày một phiên, chưa có phiên nào mà cả ba người đều có 3–4 mẫu.

**Phép thử độ nhạy** duyệt 48 cách chọn một mẫu mỗi người, chấm toàn bộ phần còn lại, kể cả mẫu đo trước bộ chuẩn. Có 240 dự đoán trên 23 mẫu thật, tái sử dụng nhiều lần. Ngày 19 chiếm 60% lượt. Không dùng bộ chuẩn tốt nhất tìm được sau khi xem nhãn để ước tính demo. Các kết quả mang tính thăm dò vì đã xem dữ liệu này trong quá trình phát triển.

**Nguồn và lọc.** Đọc raw và metadata gốc, dùng started_at. Ngày 18 nằm trong data/test, ngày 19 trong data/2026-12-29. Chỉ lấy các lượt phần cứng COMPLETE đã xuất xong của ba người trong phiên mục tiêu, bỏ mẫu cà phê và các lượt ngoài nhóm. Tài 2 ngày 19 có tên chứa dk, vẫn được chấm như truy vấn vì là lượt thứ hai. Kiểm tra UUID, SHA-256, thời gian, cờ hợp lệ, tuyến khí, PWM 80%, profile S3, đủ 60 điểm nền và 120 điểm exposure. WAIT dài 90–91 giây ở các phiên kiểm tra. Không thay đổi raw. Dữ liệu tháng 12 đã có trong các phân tích trước, chưa có phiên xác nhận độc lập mới.

## 2. Kiến trúc và cách học

### 2.1. Đối chứng từ sản phẩm Pi

**Gallery Z+BME** dùng các thành phần V3, V4 và Features36 với trọng số 0,15 / 0,57 / 0,28 cùng xử lý BME của bản Product dựng lại. Dùng dự đoán đã lưu từ lần chạy offline mã Pi tại commit 9d1241552f6f7dee25380213ca2d508ae4214ce7. Adapter mô phỏng cấu hình WAIT 30 + 60 giây trong bộ nhớ. Bản này chưa được hiệu chuẩn cho quy trình WAIT 90 giây. Không tuyên bố tương đương tuyệt đối thiết bị thật.

**V4 gốc** dùng 4 kênh analog, điện trở khí BME và RH. Lấy trung vị 60 giây baseline, tính hiệu với nền, riêng gas dùng log tỷ số. Chia theo độ lệch chuẩn nền có sàn rồi căn chỉnh và chuẩn hóa theo cấu hình đi kèm. Ba đường xử lý gồm tín hiệu trực tiếp và hai bộ hiệu chỉnh dùng ngữ cảnh nền. Cùng một ResCNN64 mã hóa từng đường. Nhân từng vector 64 chiều với căn trọng số 0,6 / 0,2 / 0,2 rồi nối thành vector 192 chiều. Đối sánh bằng tích vô hướng. Đã tính lại V4 và đối chiếu trùng nhãn cả 240 lượt với kết quả Pi lưu trước. Chưa xác nhận được toàn bộ lịch sử huấn luyện encoder cũ có tách người thử hay không.

### 2.2. A — V4 Augmented Prototype

Giữ nguyên encoder và baseline_context. Từ đáp ứng đã chia độ lệch chuẩn nền, tạo 8 biến thể bằng tích Descartes của hệ số biên độ 0,85 và 1,15, hệ số thời gian 0,93 và 1,07, dịch −2 hoặc +2 giây. Nội suy tuyến tính, ngoài biên giữ giá trị đầu/cuối. Cùng biến đổi cho cả sáu kênh. Mã hóa mẫu gốc và 8 biến thể, lấy trung bình 9 vector rồi chuẩn hóa L2. Truy vấn chỉ mã hóa một lần. Chọn prototype có tích vô hướng cao nhất.

Mỗi người vẫn chỉ có một lần đo thật. Biến thể kiểm tra giả thuyết nồng độ, tốc độ và độ trễ thay đổi đồng đều giữa các kênh. Thay đổi đồng thời RH và khí là một hạn chế của giả thuyết này.

### 2.3. B — Multi-Branch Shape Matching

Dùng TGS2602, MQ3 số 1, MQ135 số 2, MQ3 số 2 và 100 × ln(R khí). Trừ trung vị 30 giây cuối BASELINE rồi lấy trung vị từng đoạn 5 giây thành ma trận 24 × 5. Mỗi nhánh trả về một điểm, càng cao càng giống.

| Nhánh | Cách tính | Hạn chế |
|---|---|---|
| Shape | Trung bình cosine theo kênh, Pearson theo kênh và 2 exp(−DTW) − 1. DTW trên tín hiệu trừ trung bình, chuẩn L2, cửa sổ ±2 đoạn | Chuẩn hóa mạnh làm yếu thông tin biên độ |
| Slope | Cosine của sai phân bậc một trên từng kênh rồi lấy trung bình | Nhiễu và độ trễ có thể đổi dấu sai phân |
| Corr | 1 trừ trung bình sai lệch tuyệt đối của 10 phần tử phía trên đường chéo ma trận tương quan Pearson | Chỉ 24 điểm có phụ thuộc thời gian, dễ bị xu hướng chung chi phối |

**Multi** lấy trung bình đều ba nhánh. **Near** giữ nguyên thuật toán nhưng đổi mốc trừ nền thành 30 giây ngay trước exposure thuộc WAIT. WAIT có thể đã có mẫu nên phép này chỉ là kiểm tra độ nhạy. Corr đo hiệp phương sai đã chuẩn hóa, chưa thử nhánh hiệp phương sai thô hay đặc trưng thời gian đạt ngưỡng.

### 2.4. C — Siamese Contrastive

Huấn luyện mới trên 30 lượt ngày 01–03/12. Chỉ ghép cặp trong cùng phiên, gồm 51 cặp cùng người và 63 cặp khác người. Không đưa 04, 18, 19 vào tối ưu trọng số. Có Tài trong dữ liệu lịch sử, do đó đây là tách theo ngày, chưa phải kiểm tra toàn bộ người mới. Một số phiên huấn luyện chỉ có một người, chỉ đóng góp cặp dương. Thời gian WAIT cũng khác các phiên kiểm tra.

Hai đầu vào dùng chung encoder. Mỗi đầu vào là 5 × 24 sau trừ nền, gộp trung vị và chuẩn hóa L2 từng kênh.

```text
Conv1D 5→16, kernel 5, padding 2 → ReLU
Conv1D 16→16, kernel 3, padding 1 → ReLU
AveragePool 4 → Flatten 96 → Linear 16 → chuẩn hóa L2
```

Khoảng cách d là Euclid giữa hai embedding. Hàm mất mát bằng 0,5 × [trung bình d² trên cặp dương + trung bình max(0, 1−d)² trên cặp âm]. AdamW, learning rate 0,003, 100 bước toàn bộ tập. Huấn luyện ba lần với seed 7, 17, 27. Khi đăng ký lưu embedding của mẫu gốc, khi đoán lấy trung bình ba cosine. Không chọn seed theo ngày kiểm tra.

### 2.5. Fusion

Trung bình đều điểm V4 Augmented Prototype và Multi rồi lấy người có điểm cao nhất. Hai loại điểm chưa được hiệu chuẩn theo cùng phân phối. Đây là phép thử ghép đơn giản để đo giá trị bổ sung của nhánh hình dạng.

## 3. Kết quả

### 3.1. Đăng ký trước, nhận diện sau

| Phương pháp | 04/12 | 18/12 | 19/12 | Tổng đúng | Tỷ lệ |
|---|---:|---:|---:|---:|---:|
| Gallery Z+BME | 4/4 | 1/3 | 2/6 | 7/13 | 53,8% |
| V4 | 3/4 | 1/3 | 3/6 | 7/13 | 53,8% |
| A · V4 Augmented Prototype | 3/4 | 1/3 | 2/6 | 6/13 | 46,2% |
| B · Multi | 2/4 | 1/3 | 2/6 | 5/13 | 38,5% |
| B · Near | 2/4 | 0/3 | 1/6 | 3/13 | 23,1% |
| C · Siamese trung bình | 1/4 | 3/3 | 2/6 | 6/13 | 46,2% |
| Fusion | 1/4 | 1/3 | 2/6 | 4/13 | 30,8% |

Đoán đều ngẫu nhiên có kỳ vọng 33,3%. Luôn đoán Phúc sẽ đúng 5/13 trong tập này. Chênh lệch một lượt tương ứng 7,7 điểm phần trăm. Ba phiên quá ít để suy ra độ chính xác dài hạn hay khẳng định khác biệt có ý nghĩa thống kê.

### 3.2. Ảnh hưởng của việc đổi mẫu chuẩn

| Model | 04, đúng/48 | 18, đúng/48 | 19, đúng/144 | Tổng/240 | Khoảng đúng trên 6 truy vấn ngày 19 |
|---|---:|---:|---:|---:|---:|
| V4 | 28 | 24 | 65 | 117 (48,8%) | 1–5 |
| Gallery | 34 | 20 | 60 | 114 (47,5%) | 0–4 |
| Prototype | 28 | 22 | 63 | 113 (47,1%) | 1–5 |
| Multi | 11 | 12 | 39 | 62 (25,8%) | 0–4 |
| Near | 16 | 11 | 37 | 64 (26,7%) | 0–3 |
| Siamese | 11 | 28 | 30 | 69 (28,8%) | 0–3 |
| Fusion | 26 | 20 | 53 | 99 (41,3%) | 0–5 |

Không có bộ chuẩn đạt 6/6 ngày 19 trong bảy phương pháp trên. Đổi bộ chuẩn cũng đổi tập truy vấn, nên khoảng dao động phản ánh cả hai yếu tố.

### 3.3. Từng truy vấn trong phép thử chính

D = Dương, P = Phúc, T = Tài. Số đi sau tên là thứ tự đo của người đó trong ngày.

| Ngày | Mẫu thật | Gallery | V4 | Prototype | Multi | Siamese | Fusion |
|---|---|---|---|---|---|---|---|
| 04 | Dương2 | D | D | D | T | P | T |
| 04 | Phúc2 | P | T | T | P | P | T |
| 04 | Tài2 | T | T | T | T | P | T |
| 04 | Tài3 | T | T | T | P | D | P |
| 18 | Dương2 | T | T | T | T | D | T |
| 18 | Phúc3 | T | T | T | T | P | T |
| 18 | Tài2 | T | T | T | T | T | T |
| 19 | Dương2 | P | P | P | P | P | P |
| 19 | Phúc2 | D | P | P | D | P | P |
| 19 | Phúc3 | P | P | T | T | T | T |
| 19 | Dương3 | P | P | P | P | T | P |
| 19 | Phúc4 | D | D | D | P | T | D |
| 19 | Tài2 | T | T | T | T | T | T |

## 4. Vì sao nhận diện thấp?

### 4.1. Điểm cùng người và khác người chồng lấn

Tính mỗi cặp thật một lần trong cùng ngày, không tính cặp tự so với mình. Mỗi ô là điểm trung bình cùng người / khác người. Chỉ so sánh trong từng model.

| Ngày | Số cặp cùng / khác | V4 | Multi | Siamese |
|---|---:|---:|---:|---:|
| 04 | 5 / 16 | 0,813 / 0,646 | 0,202 / 0,203 | 0,889 / 0,854 |
| 18 | 5 / 16 | 0,361 / 0,225 | 0,246 / 0,262 | 0,909 / 0,872 |
| 19 | 10 / 26 | 0,282 / 0,266 | 0,109 / 0,155 | 0,603 / 0,731 |

Ngày 19, V4 chấm Dương 2 với Dương 1 là 0,519 nhưng với Phúc 1 là 0,774. Dương 3 cũng gần Phúc 1 hơn Dương 1 (0,639 so với 0,257). Sai số lớn ở cả hai lượt này. Ngược lại, Phúc 2 được V4 đoán đúng dù điểm với Phúc 1 chỉ −0,177, nhỉnh hơn Dương 1 ở −0,188. Điểm đứng đầu không phải xác suất đúng.

### 4.2. Nền và chiều đáp ứng không lặp lại hoàn toàn

| Ngày | Khoảng nhiệt độ nền °C | Khoảng RH nền % | Khoảng nền A3 mV | Lượt có biên độ cuối A2 ≤ 1 độ lệch chuẩn nền |
|---|---:|---:|---:|---:|
| 04 | 29,14–30,03 | 70,48–71,67 | 1808,62–1874,44 | 0/7 |
| 18 | 23,62–25,67 | 39,18–43,27 | 1428,94–1561,03 | 5/7 |
| 19 | 29,40–29,83 | 68,90–71,87 | 1963,12–2047,12 | 4/9 |

Nhiệt độ lấy trung vị 60 giây nền, RH và A3 lấy trung vị 30 giây cuối nền. Biên độ cuối là trị tuyệt đối của trung vị 30 giây cuối exposure sau trừ nền. Tiêu chí 1 độ lệch chuẩn chỉ mô tả tín hiệu yếu ở cuối pha, không dùng để bỏ mẫu.

Ngày 19, A3 của Phúc 1–4 sau trừ nền lần lượt là +35,16, −3,19, +7,78, −1,31 mV. A3 của Dương 1–3 là +7,69, +27,75, +26,62 mV. Dương 2 và 3 khá gần nhau trên kênh này nhưng đều cách xa chuẩn đầu. Chuẩn hóa biên độ không thể tự khôi phục chiều khi đáp ứng đổi dấu. A3 của Phúc 3 đã lệch +24,47 mV ngay trước exposure so với nền. Chuyển toàn bộ sang mốc gần exposure cũng làm Multi giảm từ 5 xuống 3 lượt đúng.

Ngày 04 và 19 có nhiệt độ, RH gần nhau nhưng V4 chênh lệch lớn về mức tách điểm. Chưa thể quy lỗi cho RH hoặc nhiệt độ. Độ trôi, mùi tồn dư, nồng độ, cách đặt mẫu và thời gian chờ chưa được tách bằng thí nghiệm đối chứng. Với V4 ngày 19, ba lượt đầu sau đăng ký đúng 2/3, ba lượt cuối đúng 1/3. Chưa thấy quy luật càng đo muộn càng dễ nhận diện.

### 4.3. Hạn chế riêng của từng kiến trúc

- **Prototype.** Phúc 3 ngày 19 có điểm V4 theo thứ tự D/P/T là 0,387 / 0,479 / 0,431. Thêm biến thể làm bộ điểm thành 0,444 / 0,384 / 0,568, đổi dự đoán đúng thành Tài. Các biến thể chỉ xoay quanh một mẫu, thiếu thông tin về cách từng cảm biến thay đổi độc lập.
- **Multi.** Chấm riêng Shape đúng 5/13, Slope 3/13, Corr 5/13. Điểm trung bình cùng người của Multi thấp hơn khác người ở cả ba phiên. Chuẩn hóa L2 từng kênh cho kênh yếu trọng lượng ngang kênh mạnh là một giả thuyết cần kiểm tra. Mục 8.2 bổ sung phép loại từng cảm biến cho phiên bản D.
- **Siamese.** Sau huấn luyện, khoảng cách cặp dương trung bình chỉ 0,009–0,013, cặp âm 1,018–1,074. Tuy nhiên trên ngày 19, cosine cặp khác người cao hơn cặp cùng người. Ba seed riêng đúng 4, 6 và 7 trên 13, bất đồng ở 9/13 lượt. Đây là dấu hiệu học quá sát tập nhỏ. Có 114 cặp nhưng chỉ 30 lần đo, một số người được đo theo cụm nên mô hình có thể học đặc điểm thời gian hoặc phiên.
- **Fusion.** Ngày 04, Tài 3 được Prototype chấm Tài 0,906 và Phúc 0,899. Multi nghiêng về Phúc 0,334 so với Tài 0,266, làm đảo kết quả khi cộng đều. Cần kiểm tra độ tin cậy từng nhánh trước khi ghép.

## 5. Hướng cải thiện theo thứ tự ưu tiên

1. **Đo lại để tách ảnh hưởng của lượt đầu.** Giữ Gallery và V4 cố định. Sau warm-up, ghi một blank với cùng tuyến khí và thời gian pha. Thu 4 vòng × 3 người, đổi thứ tự theo vòng, ghi thời gian đặt mẫu, T/RH, khoảng cách giữa lượt và điều kiện mẫu. Chọn vòng 1 làm chuẩn trước khi chấm, khóa bộ chuẩn, nhận diện 9 lượt còn lại. Lặp ở nhiều ngày. Ghi riêng tỷ lệ đúng từng người, cả phiên đúng 9/9 và số lần phải đo lại.
2. **Đánh giá chất lượng mẫu gốc ngay khi đăng ký.** Tính độ dốc nền, độ lệch WAIT so với nền, biên độ trên nhiễu và số kênh đáp ứng. Xác định ngưỡng trên ngày phát triển rồi khóa trước ngày kiểm tra. Nếu mẫu yếu, thử đo lại trước khi đăng ký, vẫn chỉ giữ một chuẩn mỗi người. Báo cáo cả chi phí đo lại. So với cách lấy mẫu đầu cố định trên cùng tập truy vấn.
3. **Thử từng thay đổi nhỏ trước khi huấn luyện thêm.** Lần lượt so V4 gốc với V4 chỉ đổi thời gian, chỉ đổi biên độ analog và giữ RH nguyên. Với Multi, thử trọng số theo nhiễu nền từng kênh và bỏ lần lượt mỗi kênh để kiểm tra giả thuyết A2. Không chọn cấu hình theo nhãn ngày demo.
4. **Nếu cần giảm gọi sai**, thử yêu cầu đo lại khi điểm cao nhất thấp hoặc cách điểm nhì quá ít. Hiệu chuẩn trên ngày khác, báo cáo tỷ lệ chấp nhận cùng tỷ lệ đúng trong số được chấp nhận. Vẫn công bố kết quả bắt buộc chọn một trong ba để so sánh công bằng.
5. **Chỉ mở rộng Siamese khi có thêm phiên xen kẽ.** Thu nhiều người trong mỗi phiên, cân bằng cặp theo người và khoảng cách thời gian. Tách ngày huấn luyện, ngày chọn tham số và ngày kiểm tra cuối. Kiểm tra thêm người chưa từng có trong tập học. Chỉ cân nhắc thay Gallery khi cải thiện lặp lại ở nhiều ngày và không đánh đổi mạnh độ đúng của Dương hoặc Phúc.

## 6. Tái lập và giới hạn

Chạy tại thư mục gốc dự án trên Windows, dùng môi trường ML đã cấu hình. Cần dữ liệu địa phương và bundle BAN_GIAO_ROBONOSE_3_MODELS của bản Pi nêu trên tại runtime/pi_demo_review. Mã kiểm tra SHA của dữ liệu kiểm nghiệm và đối chiếu với [dự đoán Pi lưu sẵn](../scripts/oneshot_dec/pi_reference.json). Gallery dùng lại kết quả đó, các kiến trúc mới và V4 được tính trực tiếp.

```powershell
$ml = (Get-Content configs/paths.local.json -Raw | ConvertFrom-Json).web_model_python
& $ml -B -X utf8 scripts/oneshot_dec/benchmark.py
& $ml -B -X utf8 scripts/oneshot_dec/check.py
```

Đã chạy lại huấn luyện và dự đoán hai lần, SHA-256 của tệp kết quả giống nhau. Kiểm tra tự động đạt về tách tập, tổ hợp bộ chuẩn, thời gian, số truy vấn và nhãn theo điểm. Đây là kiểm nghiệm offline trên dữ liệu đo thật. Chưa đo tốc độ, RAM hoặc chạy phần cứng Pi. Không thay đổi firmware, dữ liệu thu hay model sản phẩm.

- [Nạp và kiểm tra dữ liệu](../scripts/oneshot_dec/dataset.py) · [Huấn luyện và suy luận](../scripts/oneshot_dec/benchmark.py) · [Kiểm tra và phân tích lỗi](../scripts/oneshot_dec/check.py)
- [Điểm và nhãn từng lượt](../runtime/shape_dec/architecture_results.json) · [Tổng hợp](../runtime/shape_dec/architecture_summary.json). Mỗi mảng tổng hợp lần lượt là số đúng sau đăng ký, tổng đúng mọi bộ chuẩn, ít nhất và nhiều nhất trên một bộ. Thứ tự điểm là Dương, Phúc, Tài.
- Trọng số Siamese nằm tại runtime/shape_dec/siamese_7.pt, siamese_17.pt và siamese_27.pt. Các tệp runtime được tạo lại khi chạy, không mặc định đưa vào Git.

## 7. Vòng 2 — Bốn kiến trúc mới

**Quyết định sau vòng 2.** Tiếp tục dùng Gallery trên Pi, lưu thêm dự đoán V4 khi thử nghiệm. Trong các kiến trúc mới, G gần nhất với V4 nhưng vẫn mất một lượt đúng trong demo. D, E, F cùng đúng 5/13 và mắc lỗi ở những mẫu khác nhau. Chưa có cơ sở thay model đang dùng.

![So sánh danh tính dự đoán trên từng truy vấn của mười model](one_shot_20261220_predictions.png)

Các mục 1–6 lưu kết quả và đề xuất ban đầu. Vòng này thực hiện các thử nghiệm về nền, chất lượng kênh, biến thể dữ liệu và chọn mẫu chuẩn ở mục 5. Giữ nguyên mã, trọng số và kết quả cũ. Tất cả kiến trúc mới dùng đúng một lần đo thật làm chuẩn cho mỗi người, không cập nhật sau truy vấn. D và F dùng công thức cố định. E và G dùng encoder V4 đã đóng băng. Không huấn luyện lại CNN bằng 23 mẫu kiểm tra.

Các phép thử được thiết kế sau khi đã xem kết quả vòng 1. Riêng G được bổ sung sau khi thấy lỗi ngày 18 của D, E và F. Tất cả đều là kết quả thăm dò trên dữ liệu đã biết. Tên D–G bên dưới là ký hiệu của các phương án trong dự án.

### 7.1. Ước lượng độ ổn định của từng kênh cho D và E

Năm kênh theo thứ tự A0 TGS2602, A1 MQ3 số 1, A2 MQ135 số 2, A3 MQ3 số 2, BME gas. Dùng mV và 100 × ln(R) cho gas. Tính riêng từng lượt và từng kênh, không dùng nhãn hoặc số đo của truy vấn khác.

1. Lấy nền b bằng trung vị 30 giây cuối BASELINE. Ước lượng nhiễu σ bằng độ lệch chuẩn mẫu trong 60 giây BASELINE, với sàn 0,375 mV cho analog và 0,1 cho gas sau biến đổi.
2. Chia 120 giây EXPOSURE thành 24 đoạn, mỗi đoạn lấy trung vị 5 giây rồi trừ b. Đặt r bằng trung vị trị tuyệt đối của 24 giá trị chia cho σ. Điểm chất lượng q = 0,2 + 0,8 × r/(r + 2). Khi r = 2 thì q = 0,6. Sàn 0,2 giữ lại một phần đóng góp của kênh yếu.
3. Tính xu hướng nền h bằng trung vị 15 giây cuối trừ 15 giây đầu BASELINE. Tính u bằng trung vị 30 giây cuối WAIT trừ b. Nếu h và u cùng dấu, phần bù δ mang dấu của u và có độ lớn nhỏ nhất trong |u|, |h| và σ. Trường hợp khác đặt δ = 0. Đây là dịch mốc có giới hạn, không ngoại suy đường thẳng qua toàn bộ pha.
4. Cố định q trước khi bù δ để tách tác dụng của hai thay đổi. Chỉ dùng điểm q khi đã có đủ một lượt đo, kể cả EXPOSURE. q đo cường độ tương đối so với dao động nền. Một kênh có q cao vẫn có thể phản ứng giống nhau ở cả ba người.

| Ngày | q trung bình A0 | A1 | A2 | A3 | Gas | Số kênh được bù trên tổng số kênh × lượt |
|---|---:|---:|---:|---:|---:|---:|
| 04 | 0,706 | 0,577 | 0,668 | 0,903 | 0,869 | 15/35 |
| 18 | 0,747 | 0,576 | 0,485 | 0,650 | 0,591 | 10/35 |
| 19 | 0,607 | 0,649 | 0,551 | 0,790 | 0,673 | 16/45 |

### 7.2. D — Multi có bù nền và trọng số cảm biến

Giữ ba nhánh hình dạng, sai phân và tương quan ở mục 2.3. Trừ thêm δ khỏi đường cong từng kênh. Với một cặp chuẩn và truy vấn, đặt trọng số kênh tỷ lệ với căn bậc hai của tích hai điểm q, sau đó chuẩn hóa tổng bằng 1. Dùng các trọng số này cho cosine, Pearson, chi phí từng bước DTW và cosine của sai phân. Với tương quan giữa hai cảm biến i và j, dùng tích trọng số i và j. Điểm cuối vẫn là trung bình ba nhánh.

Đối chứng tắt cả hai thay đổi phải khôi phục Multi. Khi bỏ một kênh, đặt trọng số của kênh đó bằng 0 rồi chuẩn hóa lại, kể cả các cặp tương quan liên quan.

### 7.3. E — V4 có bù nền và giảm biên độ kênh yếu

Giữ nguyên tiền xử lý V4 với mốc trung vị 60 giây, ngữ cảnh nền 36 chiều và cả ba đường mã hóa. Đổi δ về V hoặc ln(R), chia theo mẫu số chuẩn hóa gốc của V4 rồi trừ khỏi đáp ứng từng kênh. Nhân đáp ứng đã bù với √q trước bước căn chỉnh và chuẩn hóa của encoder. Giữ nguyên RH. Mẫu chuẩn và truy vấn đi qua cùng một quy trình. So sánh vector 192 chiều bằng tích vô hướng.

Dùng thêm hai đối chứng chỉ thay đổi mẫu chuẩn của V4 gốc. **Amp** lấy trung bình vector gốc và hai biến thể nhân 0,85 hoặc 1,15 cho bốn kênh analog. **Time** dùng vector gốc cùng bốn biến thể kết hợp tốc độ 0,93 hoặc 1,07 và dịch ±2 giây trên năm kênh, giữ nguyên RH. Chuẩn hóa L2 vector trung bình. Hai đối chứng này độc lập với E.

### 7.4. F — Đối sánh riêng WAIT, EXPOSURE và mức thay đổi giữa hai pha

Tạo ba biểu diễn độc lập từ cùng một mẫu. WAIT dùng 90 giây cuối pha chờ, EXPOSURE dùng đủ 120 giây. Hai nhánh đầu trừ b. Nhánh thay đổi lấy đường EXPOSURE trừ trung vị của sáu đoạn 5 giây cuối WAIT. WAIT vẫn mang nhãn riêng, không kéo dài EXPOSURE.

Mỗi nhánh lấy trung vị từng 5 giây, chia σ, dùng hàm asinh để nén giá trị lớn và giữ dấu. Chia đều thành sáu khoảng thời gian, lấy trung vị từng khoảng cho năm cảm biến rồi ghép thành 30 số. Chuẩn hóa L2 chung cả vector nhằm giữ tương quan biên độ giữa các kênh. Tính cosine riêng từng nhánh rồi lấy trung bình. F không dùng δ hoặc q. Không giả định WAIT là khí sạch vì thao tác đặt mẫu có thể đã xảy ra.

### 7.5. G — V4 trừ tâm của ba mẫu chuẩn

Ngày 18, D, E và F đều gọi cả ba truy vấn là Tài. Để kiểm tra liệu một phần tín hiệu chung của phiên có làm lệch so sánh, G lấy trung bình ba vector V4 gốc làm tâm c. Lưu ba hướng đã chuẩn hóa từ c tới ba mẫu chuẩn. Với mỗi truy vấn x, lấy cosine giữa x − c và từng hướng. Giữ c cố định trong phiên. Đối chứng G_dot chỉ trừ tâm rồi tính tích vô hướng. Với ba chuẩn, tâm này nhạy với một mẫu bất thường, chưa thể coi đó là ước lượng riêng của môi trường.

## 8. Kết quả kiểm nghiệm vòng 2

### 8.1. Cùng mẫu chuẩn, cùng truy vấn

Phép chính vẫn là 13 truy vấn sau đăng ký của mục 1. Cột cuối dùng 48 bộ chuẩn với 240 dự đoán lặp. Điểm của từng kiến trúc chỉ dùng để xếp hạng trong kiến trúc đó.

| Model | 04/12 | 18/12 | 19/12 | Tổng demo | Tỷ lệ | Đúng / 240 |
|---|---:|---:|---:|---:|---:|---:|
| Gallery cũ | 4/4 | 1/3 | 2/6 | **7/13** | 53,8% | 114 |
| V4 cũ | 3/4 | 1/3 | 3/6 | **7/13** | 53,8% | 117 |
| A · Prototype | 3/4 | 1/3 | 2/6 | 6/13 | 46,2% | 113 |
| B · Multi | 2/4 | 1/3 | 2/6 | 5/13 | 38,5% | 62 |
| C · Siamese | 1/4 | 3/3 | 2/6 | 6/13 | 46,2% | 69 |
| Fusion cũ | 1/4 | 1/3 | 2/6 | 4/13 | 30,8% | 99 |
| **D · Multi có trọng số** | 2/4 | 1/3 | 2/6 | 5/13 | 38,5% | 59 |
| **E · V4 điều chỉnh đầu vào** | 3/4 | 1/3 | 1/6 | 5/13 | 38,5% | 115 |
| **F · Ba nhánh theo pha** | 2/4 | 1/3 | 2/6 | 5/13 | 38,5% | 74 |
| **G · V4 trừ tâm** | 2/4 | 1/3 | 3/6 | 6/13 | 46,2% | 116 |

| Model mới | Dương | Phúc | Tài | 04 đúng/48 | 18 đúng/48 | 19 đúng/144 | Ít nhất–nhiều nhất trên 6 mẫu ngày 19 |
|---|---:|---:|---:|---:|---:|---:|---:|
| D | 0/4 | 2/5 | 3/4 | 10 | 12 | 37 | 0–4 |
| E | 1/4 | 0/5 | 4/4 | 30 | 26 | 59 | 0–4 |
| F | 1/4 | 2/5 | 2/4 | 24 | 22 | 28 | 0–2 |
| G | 1/4 | 3/5 | 2/4 | 29 | 23 | 64 | 1–4 |

### 8.2. Tắt từng thành phần

| Nhóm | Cấu hình | Đúng demo / 13 | Đúng mọi bộ / 240 |
|---|---|---:|---:|
| D | Multi gốc | 5 | 62 |
| D | Chỉ bù nền | 5 | 67 |
| D | Chỉ điều chỉnh trọng số | 5 | 59 |
| D | Kết hợp | 5 | 59 |
| E | V4 gốc | 7 | 117 |
| E | Chỉ bù nền | 6 | 114 |
| E | Chỉ giảm biên độ theo q | 5 | 118 |
| E | Kết hợp | 5 | 115 |
| V4 | Amp | 7 | 117 |
| V4 | Time | 6 | 113 |
| F | Chỉ WAIT | 5 | 86 |
| F | Chỉ EXPOSURE | 4 | 75 |
| F | Chỉ thay đổi từ WAIT | 3 | 64 |
| F | Trung bình ba nhánh | 5 | 74 |
| G | G_dot | 6 | 113 |
| G | Trừ tâm và chuẩn hóa | 6 | 116 |

E chỉ giảm biên độ có số đúng lặp cao nhất bảng, hơn V4 đúng 1/240. Nó sửa 8 lỗi nhưng làm sai 7 lượt khác, đồng thời mất 2 lượt đúng trong kịch bản demo. Amp trùng toàn bộ 240 nhãn của V4. Chưa có lý do để trả thêm chi phí mã hóa cho hai biến thể biên độ này.

| D khi loại một kênh | Đủ 5 kênh | Bỏ A0 | Bỏ A1 | Bỏ A2 | Bỏ A3 | Bỏ gas |
|---|---:|---:|---:|---:|---:|---:|
| Đúng demo / 13 | 5 | 5 | 3 | 3 | 4 | 4 |
| Đúng mọi bộ / 240 | 59 | 70 | 57 | 52 | 58 | 68 |

Bỏ A2 làm mất Phúc 2 ngày 04 và Tài 2 ngày 19. Bỏ A0 tăng số đúng lặp nhưng không cải thiện demo. Kết quả giới hạn trong kiến trúc D, chưa thể dùng để quyết định thay phần cứng.

## 9. Phân tích lỗi và giới hạn của kết quả

### 9.1. Điểm phân biệt cùng người và khác người

Tính trung bình trên cặp không thứ tự, mỗi cặp chỉ một lần như mục 4.1. Mỗi ô là cùng người / khác người. G phụ thuộc cả ba chuẩn nên không có một điểm duy nhất cho mỗi cặp.

| Ngày | V4 | D | E | F | Riêng WAIT của F |
|---|---:|---:|---:|---:|---:|
| 04 | 0,813 / 0,646 | 0,210 / 0,212 | 0,785 / 0,577 | 0,678 / 0,557 | 0,930 / 0,903 |
| 18 | 0,361 / 0,225 | 0,250 / 0,264 | 0,377 / 0,159 | 0,478 / 0,405 | 0,638 / 0,384 |
| 19 | 0,282 / 0,266 | 0,108 / 0,162 | 0,211 / 0,201 | 0,179 / 0,350 | 0,475 / 0,581 |

**D không cải thiện khả năng tách người.** Điểm cùng người trung bình thấp hơn khác người trên cả ba ngày. Bù một hằng số không đổi sai phân và tương quan sau khi trừ trung bình. Trong D, phần bù chỉ tác động tới cosine chưa trừ trung bình của nhánh Shape. Vì vậy dù điều chỉnh 41/115 tổ hợp lượt và kênh, D dự đoán giống Multi ở cả 13 lượt demo. Trọng số phản ánh độ lớn so với nền, chưa đo được khả năng phân biệt người.

**E làm mất hai trường hợp Phúc.** Ngày 19, Phúc 2 có điểm V4 theo Dương/Phúc/Tài là −0,188 / −0,177 / −0,387. E đổi thành −0,050 / −0,144 / −0,386 và chọn Dương. Phúc 3 từ 0,387 / 0,479 / 0,431 thành 0,324 / 0,389 / 0,470 và chọn Tài. Hai dự đoán đúng ban đầu chỉ hơn hạng nhì khoảng 0,011 và 0,048. Việc làm yếu một kênh trước encoder có thể làm lệch tỷ lệ giữa các kênh mà V4 đã học. Chưa xác định riêng kênh nào gây ra hai lần đảo hạng.

**F cho thấy WAIT phụ thuộc phiên.** Ngày 18 điểm WAIT cùng người cao hơn khác người 0,254. Ngày 19 lại thấp hơn 0,106. F ghép cả ba nhánh chỉ đạt tối đa 2/6 dù thay bộ chuẩn ngày 19. Thời điểm thực sự đặt mẫu, độ trễ đường ống và mùi tồn dư có thể thay đổi giữa các lần đo. Chưa có mốc độc lập để quy tác động cho từng yếu tố. Điểm WAIT cao cũng có thể xuất hiện ở hai người khác nhau, như ngày 04 đạt 0,903.

**G không sửa được hiện tượng cùng gọi một người.** Ngày 18 cả ba lượt vẫn được gọi là Tài. Ngày 04 G sửa Phúc 2 nhưng làm sai cả Tài 2 và Tài 3. Trừ tâm là một phép biến đổi hình học dựa trên ba điểm, chưa đủ để tách nhiễu môi trường khỏi đặc trưng cá nhân.

### 9.2. Vì sao thay model vẫn khó nhận Dương ngày 19?

Cả 10 model trong hình đều gọi Dương 2 là Phúc. Với Dương 3, chín model gọi Phúc và Siamese gọi Tài. Các phương án có chung nguồn dữ liệu và một số dùng chung encoder, nên đây là lỗi lặp giữa phương án chứ không phải 10 bằng chứng độc lập. Đổi sang bỏ phiếu đa số sẽ giữ nguyên hai lỗi đó.

**Kiểm tra trực tiếp vai trò của mẫu chuẩn.** Giữ Phúc 1 và Tài 1, thay duy nhất Dương 1 bằng Dương 2 trong V4. Chỉ lấy năm truy vấn sau khi có đủ cả hai lựa chọn. Điểm q trung bình của Dương tăng từ 0,500 lên 0,746.

| Mẫu ngày 19 | Chuẩn Dương 1 | Chuẩn Dương 2 |
|---|---|---|
| Phúc 2 | Phúc | Phúc |
| Phúc 3 | Phúc | Dương |
| Dương 3 | Phúc | Dương |
| Phúc 4 | Dương | Tài |
| Tài 2 | Tài | Tài |
| **Tổng** | **3/5** | **3/5** |

Đổi chuẩn giúp Dương 3 nhưng kéo Phúc 3 sang Dương. Một mẫu mạnh hơn có thể gần nhiều truy vấn khác người hơn. Chọn chuẩn dựa duy nhất vào q không giải quyết được sự chồng lấn.

Mở rộng phép thử cho từng người từng ngày, mỗi lần chỉ thay một chuẩn từ lượt 1 sang lượt 2, giữ hai chuẩn còn lại ở lượt 1. Loại những truy vấn trước hoặc trùng mốc đăng ký muộn hơn. Có 7 trường hợp còn truy vấn, do Tài 2 kết thúc chuỗi đo ngày 18 và 19. Tổng cộng 20 lượt so sánh có lặp. Dùng chuẩn đầu đúng 12/20, dùng chuẩn thứ hai đúng 9/20, chọn chuẩn có q cao hơn đúng 12/20. Quy tắc q chỉ đổi lựa chọn ở trường hợp Dương ngày 19. Đây là phân tích cần hai lần đo ứng viên, tách khỏi phép demo chỉ cần một mẫu.

### 9.3. Điều đã xác nhận và điều còn thiếu

- **Đã xác nhận trên ba phiên** rằng tăng cường biên độ analog không thay đổi thứ hạng đầu của V4, bỏ A2 không cải thiện D, và lần đo thứ hai chưa đem lại lợi ích nhất quán khi thay chuẩn.
- **Chưa tách được nguyên nhân vật lý.** Dữ liệu không có đối chứng đồng thời cho thời gian, cách đặt mẫu, nồng độ và tồn dư. Ngay cả khi nhiệt độ, độ ẩm gần nhau cũng chưa thể kết luận môi trường không ảnh hưởng.
- **Chưa đủ dữ liệu đánh giá hoàn chỉnh 3 người × 4 mẫu.** Chỉ ba ngày với 13 truy vấn chính. Với ngày 19, Tài có một truy vấn. Các biến thể dùng lại dữ liệu cũ nên điểm cao nhất trong bảng không phải ước lượng đáng tin cho ngày mới.

## 10. Ưu tiên cải thiện sau vòng 2

1. **Kiểm tra độ lặp lại trong một phiên mới.** Thu bốn vòng mỗi ngày, mỗi vòng ba người, đảo thứ tự và ghi thời điểm đặt mẫu bằng mark nếu có. Giữ đúng thời lượng, tuyến khí và PWM đang dùng. Thu blank đầu phiên và giữa phiên với cùng quy trình để ước lượng thay đổi khi không có mẫu. Vòng đầu đăng ký ba chuẩn, vòng 2–4 tạo chín truy vấn thật. Đánh giá Gallery và V4 cố định trước khi cân nhắc model mới.
2. **Tách ảnh hưởng của thời gian và mẫu chuẩn.** Dùng vòng 3–4 làm sáu truy vấn chung. So chuẩn vòng 1 với chuẩn vòng 2, rồi thay từng người như mục 9.2. Ghi số lỗi mới và số lỗi sửa được cho từng người. Phép này cho biết mẫu đo muộn có giúp khi giữ nguyên tập kiểm tra hay không. Không chọn bộ tốt hơn sau khi biết đáp án để báo cáo 9 lượt chính.
3. **Đổi tiêu chí chất lượng sang độ lặp lại và khả năng tách người.** Trên các ngày phát triển riêng, đo từng kênh thay đổi bao nhiêu giữa hai lần cùng người so với khác người, sau khi kiểm soát khoảng cách thời gian. Chỉ cho kênh trọng số cao nếu vừa lặp lại được vừa phân biệt người. Khóa trọng số rồi kiểm tra ngày mới, vẫn đăng ký một mẫu mỗi người. So với D trọng số theo cường độ và V4 gốc.
4. **Tách tín hiệu nền khỏi tín hiệu đặt mẫu bằng blank.** Học mức trôi theo kênh từ các blank, đánh giá trước trên blank chưa dùng. Nếu giảm sai lệch nền mới thử bù lên dữ liệu người. So sánh với E và V4 gốc, theo dõi riêng lỗi Phúc. Không dùng toàn bộ WAIT làm nền sạch.
5. **Điều kiện thay model.** Ưu tiên số lượt đúng trên chín truy vấn tương lai, số phiên đúng 9/9 và tỷ lệ đúng thấp nhất trong ba người. Ghi thêm ma trận nhầm, số lần phải đo lại, thời gian suy luận và RAM trên Pi. Chỉ đề xuất thay khi lợi ích lặp lại trên nhiều phiên chưa dùng để chọn cấu hình và không làm một người bị bỏ sót có hệ thống.

## 11. Mã nguồn và kiểm tra vòng 2

Dùng cùng môi trường và bundle như mục 6. Nếu chưa có architecture_results.json, tạo trước bằng lệnh ở mục 6. Khi đã có kết quả cũ, ba lệnh sau chỉ tạo đầu ra vòng 2 và biểu đồ. Lệnh cuối cần matplotlib.

```powershell
$ml = (Get-Content configs/paths.local.json -Raw | ConvertFrom-Json).web_model_python
& $ml -B -X utf8 scripts/oneshot_dec/run_adaptive.py
& $ml -B -X utf8 scripts/oneshot_dec/check_adaptive.py
& $ml -B -X utf8 scripts/oneshot_dec/plot_adaptive.py
```

- [Kiến trúc D–G](../scripts/oneshot_dec/adaptive.py) · [Chạy kiểm nghiệm](../scripts/oneshot_dec/run_adaptive.py) · [Kiểm tra và phân tích](../scripts/oneshot_dec/check_adaptive.py) · [Tạo hình](../scripts/oneshot_dec/plot_adaptive.py)
- [Kết quả theo mẫu và điểm từng người](../runtime/shape_dec/adaptive_results.json) · [Tổng hợp, ma trận nhầm và đổi mẫu chuẩn](../runtime/shape_dec/adaptive_summary.json). Ma trận theo thứ tự Dương, Phúc, Tài với hàng là người thật và cột là dự đoán. Trường live vòng 2 chỉ đánh dấu đúng 13 truy vấn chính.
- Kiểm tra tự động đã xác nhận 48 bộ chuẩn, 240 dự đoán mỗi phương án, 13 truy vấn chính, tính hữu hạn, không hòa điểm đầu, không lẫn mẫu chuẩn vào truy vấn, khớp điểm V4 và Multi với vòng trước. Đã thử tín hiệu phẳng, dữ liệu không hợp lệ, giới hạn bù nền và tính bất biến của G khi đảo thứ tự chuẩn hoặc đổi gốc tọa độ.
- Chạy lại vòng 2 cho cùng SHA-256 của tệp dự đoán. SHA-256 của tệp kết quả vòng 1 giữ nguyên. Chỉ kiểm nghiệm offline, chưa thay đổi Pi, firmware, trọng số cũ hoặc raw.

## 12. Kiểm tra từng phiên đo và truy nguyên các lượt sai

**Đơn vị kiểm tra là một phiên phần cứng liên tục.** Mỗi lần đổi session_id, tạo lại bộ chuẩn từ đầu. Chọn mẫu đầu tiên của từng người trong phiên, giữ đúng một mẫu cho mỗi người. Không ghép mẫu chuẩn khác ngày hoặc khác phiên. Các encoder có sẵn vẫn giữ trọng số đã học trước đó. Không dùng nhãn của các lượt còn lại để cập nhật model. Các phép đổi chuẩn ở mục 8 và 9 chỉ nhằm kiểm tra độ nhạy.

### 12.1. Toàn bộ mẫu thường còn lại trong chính phiên

| Phiên | ID rút gọn | Giờ bắt đầu ba chuẩn Dương / Phúc / Tài | Các truy vấn theo thứ tự bắt đầu |
|---|---|---|---|
| 04/12 | 1c932472 | 15:44:30 / 15:52:42 / 16:00:27 | Dương 2, Phúc 2, Tài 2, Tài 3 |
| 18/12 | ed12c153 | 16:04:11 / 16:12:34 / 16:28:42 | Phúc 2, Dương 2, Phúc 3, Tài 2 |
| 19/12 | 8ab7c99e | 20:47:11 / 20:53:14 / 21:00:23 | Dương 2, Phúc 2, Phúc 3, Dương 3, Phúc 4, Tài 2 |

| Model | 04/12 | 18/12 | 19/12 | Tất cả mẫu thường còn lại | Chỉ truy vấn sau đăng ký |
|---|---:|---:|---:|---:|---:|
| Gallery | 4/4 | 2/4 | 2/6 | **8/14** | **7/13** |
| V4 | 3/4 | 2/4 | 3/6 | **8/14** | **7/13** |
| A · Prototype | 3/4 | 2/4 | 2/6 | 7/14 | 6/13 |
| B · Multi | 2/4 | 1/4 | 2/6 | 5/14 | 5/13 |
| C · Siamese | 1/4 | 3/4 | 2/6 | 6/14 | 6/13 |
| Fusion | 1/4 | 2/4 | 2/6 | 5/14 | 4/13 |
| D · Multi có trọng số | 2/4 | 1/4 | 2/6 | 5/14 | 5/13 |
| E · V4 điều chỉnh đầu vào | 3/4 | 2/4 | 1/6 | 6/14 | 5/13 |
| F · Ba nhánh theo pha | 2/4 | 2/4 | 2/6 | 6/14 | 5/13 |
| G · V4 trừ tâm | 2/4 | 2/4 | 3/6 | 7/14 | 6/13 |

Chỉ một mẫu tạo ra khác biệt giữa hai cột cuối. Phúc 2 ngày 18 được đo lúc 16:21:17, trước Tài 1. Có thể đưa mẫu này vào chấm sau khi thu xong phiên. Khi mô phỏng nhận diện ngay lúc đo, lúc đó chưa đủ ba chuẩn. Vì vậy Siamese đúng 3/3 sau đăng ký nhưng 3/4 nếu tính cả phiên.

**Phiên ngày 19 có 10 lượt vật lý.** Lượt 8 lúc 21:40:22 là Duong_cf_1912_phongTai, nằm giữa Dương 3 và Phúc 4. Không tính lượt cà phê vào tập người ở điều kiện thường, cũng không coi Phúc 4 là lượt ngay sau Dương 3. Lượt 10 là Tai_dk_1912_phongTai_02. Bảng dùng mẫu đó làm truy vấn thứ hai của Tài theo quy ước giữ chuẩn đầu tiên. Nếu chỉ chấm đúng năm tệp có tên xm ngày 19, V4 đúng 2/5 và Gallery đúng 1/5, không có truy vấn Tài trong nhóm đó.

### 12.2. Dữ liệu gốc giải thích được gì?

![Ba ca nhận nhầm của V4 và tín hiệu cùng phiên](one_shot_session_traces.png)

Hình dùng trung vị từng 5 giây để quan sát. Các số dưới đây dùng trung vị 30 giây cuối pha tương ứng trừ trung vị 30 giây cuối BASELINE. A3 là MQ3 số 2 tính bằng mV, gas là 100 × chênh lệch ln(R), RH là điểm phần trăm. Đây là phép mô tả tín hiệu. Khi tái chạy V4 vẫn dùng đúng mốc nền 60 giây của model, đủ sáu kênh và toàn bộ chuỗi.

**04/12 — Phúc 2 bị V4 gọi là Tài.** Gas cuối pha của Phúc 2 là −7,70, sát Phúc 1 ở −7,80 và khác Tài 1 ở −3,78. A3 lại đạt +48,38, gần Tài 1 ở +33,56 hơn Phúc 1 ở +106,88. Các kênh cho tín hiệu trái chiều. Cả ba nhánh V4 cùng chọn Tài, nhưng điểm hợp nhất chỉ hơn Phúc khoảng 0,012. Gallery gọi đúng Phúc. Đây là lỗi sát ranh giới giữa hai ứng viên.

**18/12 — Dương 2 và Phúc 3 cùng bị gọi là Tài.** Dương 2 có A3 cuối pha −2,06 so với −20,81 của Dương 1. Gas giảm từ +2,56 ở chuẩn xuống −0,04 ở lượt sau. Với Phúc, cả A3 và gas đổi dấu từ −4,12 và +1,21 ở chuẩn sang +6,75 và −1,01 ở Phúc 3, cùng hướng với Tài 1 (+24,56 và −1,48). Cả ba nhánh V4 đều chọn Tài cho hai truy vấn này. Khi lần lượt triệt đáp ứng từng kênh, chỉ thử nghiệm A2 giúp sửa Dương 2, không có kênh đơn lẻ nào sửa Phúc 3.

**19/12 — Các lượt cần ưu tiên kiểm tra lại.** Mỗi bộ ba điểm V4 được sắp theo Dương / Phúc / Tài. Cột A3 cho thấy đường tín hiệu đã lệch nền bao nhiêu trước và sau khi bắt đầu EXPOSURE.

| Mẫu | Giờ | A3 cuối WAIT → cuối EXPOSURE | Gas cuối EXPOSURE | Điểm V4 | V4 / Gallery |
|---|---|---:|---:|---|---|
| Dương 1 | 20:47:11 | +12,19 → +7,69 | −0,43 | Chuẩn | — |
| Phúc 1 | 20:53:14 | +18,66 → +35,16 | −1,45 | Chuẩn | — |
| Tài 1 | 21:00:23 | +18,66 → +4,13 | −0,91 | Chuẩn | — |
| Dương 2 | 21:07:34 | +24,00 → +27,75 | −3,56 | 0,519 / 0,774 / 0,519 | Phúc / Phúc |
| Phúc 2 | 21:14:39 | +9,84 → −3,19 | +1,05 | −0,188 / −0,177 / −0,387 | Phúc / Dương |
| Phúc 3 | 21:22:10 | +24,47 → +7,78 | +1,04 | 0,387 / 0,479 / 0,431 | Phúc / Phúc |
| Dương 3 | 21:31:20 | +17,25 → +26,62 | −5,21 | 0,257 / 0,639 / 0,266 | Phúc / Phúc |
| Phúc 4 | 21:47:47 | −8,72 → −1,31 | −1,98 | 0,550 / 0,179 / 0,400 | Dương / Dương |
| Tài 2 | 21:55:33 | +32,53 → +26,44 | −0,72 | 0,483 / 0,244 / 0,594 | Tài / Tài |

- Dương 2 và 3 tăng từ cuối WAIT đến cuối EXPOSURE trên A3, trong khi Dương 1 giảm. Hai lượt sau có gas âm mạnh hơn cả ba chuẩn. Điều này cho thấy chuẩn đầu không đại diện tốt cho hai lượt sau trên các đặc trưng này. Không đủ căn cứ quy cho nồng độ hoặc nhiệt độ riêng lẻ.
- Phúc 2 được V4 gọi đúng dù cả ba điểm đều âm. Cách chọn giá trị lớn nhất vẫn trả về một danh tính ngay cả khi mẫu khác xa các chuẩn. Phúc 3 là trường hợp ngược lại về vai trò kiến trúc. Nhánh trực tiếp chọn Tài, hai nhánh hiệu chỉnh chọn Phúc và giúp kết quả chung đúng.
- Phúc 4 có A3 cuối WAIT âm trong khi cả ba chuẩn đều dương. Cả ba nhánh chọn Dương. Đây là lượt đầu tiên sau mẫu cà phê. Không có blank xen giữa để xác nhận hay bác bỏ ảnh hưởng tồn dư.
- Tài 2 có A3 khác Tài 1 rõ rệt nhưng V4 vẫn đúng. Chỉ xem A3 cuối pha sẽ bỏ sót thông tin từ các kênh và thời điểm còn lại.

### 12.3. Lỗi ở trọng số ghép hay ở biểu diễn của V4?

Tách vector 192 chiều thành ba đoạn 64 chiều, tính riêng tích vô hướng theo từng đoạn. Tổng ba phần khớp điểm model gốc trên cả 14 truy vấn. **Cả 6 lỗi V4 sau đăng ký đều là trường hợp cả ba nhánh cùng chọn sai một người.** Chỉ chỉnh ba trọng số không âm, với ít nhất một trọng số dương, sẽ không đảo được người đứng đầu trong các ca đó. Muốn sửa cần thay đổi tín hiệu đầu vào, mẫu chuẩn hoặc cách biểu diễn.

Thử đặt đáp ứng sau trừ nền của một kênh về 0 trên cả chuẩn và truy vấn, trước bước căn chỉnh V4. Giữ nguyên ngữ cảnh nền và trọng số. Đây là phép thử độ nhạy trong bộ nhớ, không sửa raw hay thay bằng cảm biến khác. Khác với mục 8.2 vốn chỉ loại kênh khi so khớp trong D.

| Đáp ứng bị triệt | 04 | 18 | 19 | Đúng / 13 | Số lượt đổi nhãn so với V4 |
|---|---:|---:|---:|---:|---:|
| Không | 3/4 | 1/3 | 3/6 | 7 | 0 |
| A0 | 2/4 | 1/3 | 2/6 | 5 | 4 |
| A1 | 4/4 | 1/3 | 2/6 | 7 | 2 |
| A2 | 2/4 | 2/3 | 0/6 | 4 | 7 |
| A3 | 3/4 | 1/3 | 3/6 | 7 | 6 |
| Gas | 3/4 | 1/3 | 1/6 | 5 | 5 |
| RH | 3/4 | 1/3 | 1/6 | 5 | 7 |

Triệt A3 sửa Dương 3 ngày 19 nhưng làm sai Tài 2 cùng ngày. Dương 2 ngày 19 vẫn sai trong cả sáu phép thử. Triệt A2 giúp Dương 2 ngày 18 nhưng làm số đúng ngày 19 giảm còn 0/6. Một số thao tác có thể tạo đầu vào khác phân phối huấn luyện. Bảng chỉ cho biết độ nhạy của V4 trên các phiên này, không chứng minh một cảm biến bị hỏng.

### 12.4. Cập nhật ưu tiên cho phiên đo tiếp theo

Giữ cách chấm một bộ chuẩn trong một phiên. Đặt dấu thời gian khi đưa mẫu vào, ghi riêng lượt khác điều kiện như cà phê. Thử căn trục thời gian theo lúc đặt mẫu, giữ các pha gốc, rồi so với V4 đang dùng trên đúng cùng các lượt. Theo dõi riêng hai lỗi Dương → Phúc và Phúc → Tài. Chỉ đánh giá quy tắc mới trên phiên tiếp theo sau khi đã cố định cách xử lý. Chưa nên bỏ A2, A3 hoặc chỉ tối ưu trọng số ba nhánh.

[Tệp phân tích theo phiên](../scripts/oneshot_dec/session_errors.py) đọc raw, kiểm tra ID phiên, thứ tự lượt và hash, tính lại V4 và các phép triệt đáp ứng. [Dữ liệu kiểm tra](../runtime/shape_dec/session_errors.json) lưu tên gốc, UUID, giờ, tín hiệu từng kênh, điểm từng nhánh và dự đoán. Các model ngoài V4 dùng kết quả đã lưu ở vòng 2. Sau mục 11, chạy lại bằng lệnh sau.

```powershell
& $ml -B -X utf8 scripts/oneshot_dec/session_errors.py
```

<a id="xep-hang-j3"></a>

## 13. Bảng xếp hạng sau khi bổ sung J3

A dùng một chuẩn đầu mỗi người, chỉ xét truy vấn sau đăng ký đủ ba người. B dùng mọi mẫu thường còn lại, kể cả Phúc 2 ngày 18 đo sớm. C dùng 48 bộ chuẩn, 240 dự đoán lặp, không độc lập. Mỗi bộ chuẩn nằm trong cùng phiên với truy vấn.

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

### 13.1. Kiến trúc và kết quả J3

J3 dùng 120 cột từ 5 cảm biến gồm 40 biên độ, 30 cửa sổ thời gian, 30 động học và 20 quan hệ. Học IQR, độ lặp theo người và phiên trên 30 lượt ngày 01–03/12. Tại đăng ký, mỗi cặp nhận trọng số riêng theo độ lặp và khoảng cách hai chuẩn. Khi nhận diện, dùng khoảng cách Manhattan trên cùng các cột hợp lệ, rồi bỏ phiếu giữa ba cặp. Bộ chuẩn khóa suốt phiên. Đã chạy lại V4 và Gallery bằng mã Pi, khớp nhãn đã lưu.

| Chỉ số A | Gallery | V4 | J3 |
|---|---:|---:|---:|
| Dương | 1/4 | 1/4 | 1/4 |
| Phúc | 2/5 | 2/5 | 2/5 |
| Tài | 4/4 | 4/4 | 2/4 |
| Balanced accuracy | 55,0% | 55,0% | 38,3% |
| F1 macro | 0,510 | 0,502 | 0,380 |
| Phiên đúng toàn bộ | 1/3 | 0/3 | 0/3 |

**04/12.** J3 sửa Phúc 2 so với V4 nhưng làm sai Tài 2. Ở Phúc 2, gas và A3 ủng hộ hai phía khác nhau. Ở Tài 2, tốc độ tăng cực đại A1 lệch khoảng 54,5 IQR. Bỏ động học sửa được lỗi này trên dữ liệu đã xem.

**18/12.** J3 sửa Phúc 3 so với cả hai mốc. Dương 2 vẫn thua Tài trực tiếp, gas đóng góp −0,281 vào chênh lệch theo hướng người thật.

**19/12.** J3 sai cả sáu lượt. Dương 2 thua Phúc, Dương 3 thua cả Phúc và Tài. Không có cột nào trong 119 cột đủ dữ liệu tách hoàn toàn miền giá trị của ba lượt Dương khỏi bốn lượt Phúc. Đổi chuẩn Dương 1 thành Dương 2 với cùng chuẩn Phúc và Tài giúp V4 nhận Dương 3 từ 0/8 lên 8/8, J3 vẫn 0/8. Đây là tám cách kiểm tra lại cùng một truy vấn.

### 13.2. Điều rút ra và hướng tiếp theo

Dùng trọng số chung hoặc bỏ độ lặp đều đạt 6/13 so với 5/13 của J3. Cột tương phản A0–A2 có IQR gần 0, làm khoảng cách lên hàng tỷ. Loại cột này trong kiểm tra hồi cứu tăng từ 67 lên 86/240 nhưng không đổi kết quả 13 lượt demo. Không chọn lại model theo điểm cao nhất. Chưa có phiên xác nhận độc lập.

Giữ Gallery và V4 làm mốc. Ưu tiên đo một phiên mới với bốn vòng xen kẽ, đánh dấu lúc đặt mẫu và giữ thời lượng phục hồi đồng nhất. Chấm chín lượt sau vòng đăng ký. Trên sáu lượt cuối, thay riêng chuẩn Dương để kiểm tra liệu có cứu được Dương 3 mà vẫn giữ Phúc 3 và Tài 2.

[Báo cáo J3 đầy đủ](BAO_CAO_ONE_SHOT_J3.md) gồm 14 đồ thị, khoảng cách từng cặp, trọng số, đặc trưng đóng góp hai phía, bảng tắt từng thành phần và hướng dẫn tái lập. 10/10 kiểm thử đạt, 240 dự đoán J3 lặp lại giống nhau từng byte. Chưa thử trên Pi thật.
