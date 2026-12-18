# RoboNose Multi · Đánh giá năm kiến trúc mới

**Chưa đạt. Không thay thế K_L3F36 và không dùng bản cũ để xác thực.** Cả năm kiến trúc mới đều xác nhận đúng 0/7 lượt người quen sau ngưỡng. Forest phân loại tốt hơn bản cũ khi giữ riêng từng phiên, nhưng kém hơn khi giữ riêng cả ngày. Việc từ chối đúng người lạ cần đọc kèm tỷ lệ từ chối nhầm người quen.

[Hướng dẫn chạy](README.md) · [Bảng xếp hạng](RANKING.md) · [Kết quả từng lượt](results/external.json) · [Các lần chia tập và ngưỡng](results/internal.json)

## 1. Đánh giá người quen và người lạ

Top-1 là số lượt xếp người thật ở vị trí đầu. Sau đó chỉ xác nhận tên khi chênh lệch của hai điểm cao nhất vượt ngưỡng của model. Ba cột giữa tính trên 7 lượt người quen. Cột cuối tính trên 6 lượt người lạ. Bản cũ dùng ngưỡng riêng của bản đó.

| Model | Top-1 | Đúng tên | Nhầm tên | Từ chối nhầm | Từ chối đúng người lạ |
|---|---:|---:|---:|---:|---:|
| K_L3F36 cũ | 2/7 | 2 | 1 | 4 | 6/6 |
| Forest | 2/7 | 0 | 0 | 7 | 6/6 |
| MKL | 2/7 | 0 | 1 | 6 | 6/6 |
| Fisher | 2/7 | 0 | 0 | 7 | 5/6 |
| TCN | 1/7 | 0 | 0 | 7 | 6/6 |
| Pair | 0/7 | 0 | 0 | 7 | 6/6 |

Bản MKL gọi Dương lúc 16 giờ 04 là Tuấn. Fisher gọi nhầm một lượt Cúc là Tan. Forest đứng đầu danh sách demo theo tiêu chí nội bộ đã đặt trước khi chấm dữ liệu ngoài. Không có phiên bản nào được chọn để triển khai.

## 2. Cách tách dữ liệu và xếp hạng

Dùng lại danh sách 146 lượt của 10 người từ 07/11 đến 04/12/2026. Trong đó có 105 lượt tháng 11 và 41 lượt tháng 12. Mỗi lần chia đều học lại các tham số từ đầu trên phần được phép. Xếp hạng theo trung bình đều recall từng người khi lần lượt bỏ cả phiên trong 135 lượt phát triển. Khi so sánh từng phiên hoặc ngày trên toàn bộ dữ liệu, loại khỏi mẫu số Top-1 các danh tính vắng hoàn toàn ở phần học của lần chia đó. Lưu các trường hợp này trong JSON để đối chiếu.

| Cách đánh giá trước ngưỡng | K_L3F36 cũ | Forest |
|---|---:|---:|
| Bỏ phiên trong 135 lượt phát triển | 23/131 | 29/131 |
| Bỏ phiên trong toàn bộ dữ liệu | 22/141 (15,6%) | 29/141 (20,6%) |
| Bỏ ngày | 25/134 (18,7%) | 23/134 (17,2%) |
| Học tháng 11, chấm 01–04/12 | 10/34 | 8/34 |

Tập ngoài gồm Phúc 3 lượt, Dương 2 và Tài 2 ngày 18/12. Loại sample5 và sample6 là không khí. Quốc 1 lượt, Cúc 2 và Anh 3 được giữ ngoài cả 10 danh tính. Kiểm tra UUID và SHA-256 để tránh chấm lại mẫu đã học. Không dùng 13 lượt này để học trọng số, xếp hạng nội bộ hoặc đặt ngưỡng. Do các lượt này đã được xem ở nhiều vòng, cần ngày đo mới để xác nhận một cải tiến.

## 3. Tiền xử lý và kiến trúc

Đọc raw 1 Hz, kiểm tra schema S3, profile cảm biến, PWM 80%, trạng thái từng kênh, thời gian, số điểm và đường khí. Bốn kênh analog dùng điện áp, gas BME688 dùng log điện trở, RH dùng phần trăm. Mỗi lượt xử lý riêng, giữ dấu thay đổi và trừ nền trước phân loại. Không đưa tên, giờ, ngày hay UUID làm đặc trưng. Không dùng RECOVERY vì 34 lượt học thiếu 60 giây, đồng thời pha này đi qua khí lọc.

Mốc thứ nhất lấy trung vị 30 giây cuối BASELINE. Mốc thứ hai lấy trung vị tối đa 30 giây ngay trước EXPOSURE, có thể gồm WAIT_EXPOSURE. Cần ít nhất 24 điểm hợp lệ liên tục, nếu thiếu thì dùng mốc thứ nhất. WAIT có thể đã chịu tác động mẫu. Bản ghi gốc không bị sửa.

Đặt trọng số mỗi lượt tỷ lệ nghịch với số phiên của người đó và số lượt người đó trong phiên. Như vậy tổng trọng số từng người bằng nhau và các phiên của cùng người đóng góp đều. Tài có 28 lượt trong 12 phiên, Lam chỉ 5 lượt trong một phiên. Việc cân bằng không thể tạo thêm biến thiên giữa các phiên cho Lam.

**Vòng 1.** Ba bộ phân loại dùng 315 đặc trưng. Hai nhánh 72 số là trung vị 12 cửa sổ 10 giây trừ từng mốc nền. Nhánh 72 số tiếp theo mô tả hình dạng chuẩn hóa. Thêm 54 thống kê sai phân ở các độ trễ 1, 5, 15 giây và 45 hệ số tương quan giữa các kênh. Dùng trung vị và IQR trên phần học để chuẩn hóa, chặn biên ở ±4.

- Fisher dùng tâm từng người và hiệp phương sai nội lớp co về ma trận đơn vị với tỷ lệ 65%.
- Forest dùng 160 cây ExtraTrees, độ sâu tối đa 9, tối thiểu 2 lượt mỗi lá.
- MKL ghép năm kernel theo từng nhóm đặc trưng, mỗi nhóm phối hợp hai độ rộng RBF rồi học Kernel Ridge có trọng số.

**Vòng 2.** TCN lấy trung bình mỗi hai giây trong 120 giây EXPOSURE. Hai chuỗi trừ nền và một chuỗi sai phân tạo đầu vào 60 × 18. Chuẩn hóa biên độ bằng trung vị trị tuyệt đối trên tập học, biến đổi asinh. Hai lớp tích chập 1D có 16 kênh, kernel 5, dilation 1 và 2, nối tắt, kích hoạt tanh. Gộp trung bình bốn đoạn và cực đại toàn chuỗi thành 80 số. Dropout 25%, đầu ra 10 lớp khi học đủ dữ liệu. Học 42 bước AdamW, thay đổi gain, thêm nhiễu nhẹ và lấy trung bình logits hai lần khởi tạo.

**Vòng 3.** Pair học so khớp hai lượt từ các phiên khác nhau. Trên tập đầy đủ có 955 cặp cùng người và 9.284 cặp khác người. Hồi quy logistic học trên 39 đặc trưng chênh lệch theo kênh và cặp kênh. Khi dự đoán, gộp điểm các lượt tham chiếu của mỗi người bằng log trung bình mũ có trọng số. Nhiều cặp dùng chung lượt đo nên không thể coi là từng ấy mẫu độc lập.

## 4. Vì sao nới ngưỡng không đủ

Trong tập học, lần lượt bỏ hẳn một người, huấn luyện lại và đo độ chênh giữa hai ứng viên đầu của các lượt người bị bỏ. Với 146 lượt giả lạ, lấy chênh lệch lớn thứ tám làm ngưỡng. Điều kiện lớn hơn nghiêm ngặt giới hạn số lần nhận nhầm trong hiệu chỉnh ở 7/146. Đây là mục tiêu hiệu chỉnh, không phải bảo đảm khi đo thật. Điểm không phải xác suất và không so trực tiếp giữa các kiến trúc.

| Giờ ngày 18/12 | Nhãn thật | Forest Top-1 | Chênh lệch | Kết luận với ngưỡng 0,1691 |
|---|---|---|---:|---|
| 16:04 | Dương | Tuấn | 0,128699 | Người lạ |
| 16:12 | Phúc | Tuấn | 0,068101 | Người lạ |
| 16:21 | Phúc | Tuấn | 0,064551 | Người lạ |
| 16:28 | Tài | Tài | 0,016022 | Người lạ |
| 16:37 | Dương | Tài | 0,027504 | Người lạ |
| 16:47 | Phúc | Tài | 0,018717 | Người lạ |
| 16:54 | Tài | Tài | 0,133070 | Người lạ |

Thử thay ngưỡng để chẩn đoán, không thay model đã khóa. Ở 0,0963, Forest đúng 1 lượt, nhầm 1, từ chối nhầm 5 và từ chối đúng 6 người ngoài tính theo lượt. Để nhận đủ hai lượt Tài, phải giảm xuống dưới chênh lệch của lượt 16 giờ 28. Khi đó cả năm lượt Phúc và Dương đều bị gọi sai tên, đồng thời ít nhất 5/6 lượt người ngoài bị nhận nhầm. Do Top-1 của bảy lượt chỉ có Tuấn và Tài, thay ngưỡng không thể nhận đúng Phúc hay Dương.

## 5. Hạn chế và quyết định tiếp theo

Độ ẩm nền 30 giây cuối khi học nằm trong khoảng 58–77%, ngày 18/12 khoảng 39–43%. Đây là khác biệt đã đo, chưa chứng minh quan hệ nhân quả. Sai số tăng khi giữ riêng ngày. Việc thu thêm nhiều lượt liên tiếp cùng một người trong cùng một phiên sẽ không giải quyết được thiếu dữ liệu khác ngày.

Ưu tiên thu cùng 10 người qua nhiều ngày trong cả hai dải độ ẩm, xen kẽ thứ tự, thêm mẫu không khí riêng để đo độ trôi. Giữ riêng trọn một ngày chưa xem và những người ngoài mới. Nếu sử dụng đăng ký lại tại đầu phiên thì cần đánh giá riêng với lượt đăng ký và lượt truy vấn tách biệt. Không gộp kết quả đó vào phép thử hiện tại.

Gói kèm mô hình JSON, Python, dữ liệu, demo offline và kiểm thử. Kiểm thử phần mềm kiểm tra tính đúng của mã và tính nhất quán kết quả. Không thay thế việc đo độc lập ngoài thực tế.
