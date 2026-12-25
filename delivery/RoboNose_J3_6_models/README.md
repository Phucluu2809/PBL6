# RoboNose S3 · Bàn giao 6 model nhận diện mùi

**23/12/2026 · 40 giây nền · 40 giây chờ · 120 giây tín hiệu · 30 giây phục hồi**

Để bàn giao cho Codex phía web, mở [TICH_HOP_WEB.md](TICH_HOP_WEB.md) trước. Tệp này mô tả API, cấu trúc snapshot, cách trả kết quả tạm và các trường hợp lỗi. Chọn tên model trong bảng để đọc tài liệu riêng. Mỗi thư mục có thể sao chép độc lập vào backend. Giữ nguyên tên thư mục để dùng các câu lệnh import trong ví dụ.

## Chạy thử từ thư mục vừa giải nén

Dùng Python 3.11 có NumPy 2.4.6. Không cần thiết bị, dữ liệu thật hoặc kết nối mạng để chạy demo sau khi có môi trường. Với môi trường Python mới, cài phụ thuộc bằng `python -m pip install -r requirements.txt`.

~~~powershell
python -B -X utf8 demo_all.py
~~~

Lệnh kiểm tra mã băm và chạy demo của sáu package. Mỗi dòng JSON phải có `mode = SIMULATED`, `correct = 3`, `total = 3`. Để thử một model, ví dụ J3_120, chạy `python -B -X utf8 robonose_j3_120/run.py demo`. Không mở cổng nối tiếp hay khởi động web.

## Chọn model để đối chiếu

| Model và tài liệu | Điểm khác biệt | Đúng trước → sau trên 95 | Đúng trước → sau trên 17 | Giữ đủ 11 khi trễ |
| --- | --- | --- | --- | --- |
| [J3_120](robonose_j3_120/README.md) | Hiệu chuẩn từng giây | 41/95 → 40/95 | 10/17 → 12/17 | 32/36 |
| [J3_55](robonose_j3_55/README.md) | Trung vị theo đoạn | 41/95 → 41/95 | 11/17 → 12/17 | 17/36 |
| [Align](robonose_align/README.md) | Căn lệch thời gian | 41/95 → 40/95 | 10/17 → 12/17 | 29/36 |
| [Motion](robonose_motion/README.md) | Biến thiên theo thời gian | 38/95 → 41/95 | 10/17 → 12/17 | 18/36 |
| [Contrast](robonose_contrast/README.md) | Chênh lệch giữa các kênh | 40/95 → 40/95 | 9/17 → 12/17 | 31/36 |
| [Onset](robonose_onset/README.md) | Đáp ứng đầu WAIT | 41/95 → 42/95 | 10/17 → 12/17 | 22/36 |

**J3_120** là lựa chọn đầu tiên để kiểm tra độ nhạy thời gian vì giữ đủ 11 lượt gốc ở nhiều tổ hợp nhất. **Onset** đúng nhiều nhất trên 95 lượt sau cắt, hơn J3_120 hai lượt. **J3_55** là mốc đối chiếu với bản cũ. Chưa có đủ bằng chứng để chọn một model tốt nhất cho các phiên mới.

- Mọi model đều dùng đặc trưng tính từ 5 kênh, đăng ký một chuẩn đại diện mỗi người và bỏ phiếu theo cặp. Cần ít nhất hai người. Có thể dùng khác phiên, khác ngày, đo mẫu thử trước chuẩn. Không dùng cùng lượt cho cả hai vai trò.
- Bài toán là nhận diện trong nhóm đã đăng ký. Model luôn chọn một người khi dữ liệu hợp lệ. Không có xác thực 1:1, ngưỡng từ chối người lạ hay xác suất tin cậy.
- Bộ 95 gồm 60 lượt tháng 11 theo ngày, 18 lượt trong giai đoạn hiệu chuẩn 01–03/12 và 17 lượt từ 04, 18, 19, 21/12. Với J3_55 và J3_120, điểm trước cắt được kiểm tra bằng bản gốc với 60 giây nền. Bốn biến thể dùng 40 giây cuối nền và đoạn EXPOSURE thực tế để đối chứng. Bộ 17 đã được dùng để điều chỉnh trọng số của Motion, Contrast và Onset.
- Cột cuối đếm 36 tổ hợp trễ 0–5 giây của nhóm chuẩn và mẫu thử trên dữ liệu cũ. Mỗi tổ hợp kiểm tra khả năng giữ đủ 11 lượt J3_55 từng nhận đúng trước cắt. Đây là chỉ số độ nhạy thời gian. Tỷ lệ nhận diện sau cắt trên 17 lượt là 12/17, tương đương 70,59%, cho cả sáu model.
- Xem [results.csv](results.csv) và `results/` trong từng package. Các tệp chỉ chứa kết quả tổng hợp hoặc bí danh. Không có raw cá nhân, dữ liệu phiên đăng ký thật, khóa truy cập hoặc thông tin cấu hình máy cá nhân.

## Timeline cần chuyển cho nhóm thu mẫu

| Mốc từ lúc start | Pha và đường khí | Việc cần làm |
| --- | --- | --- |
| 00:00–00:40 | BASELINE · 40 s · SAMPLE | Chưa đặt mẫu. Đo nền qua đầu lấy mẫu. |
| 00:40–01:20 | WAIT_EXPOSURE · 40 s · SAMPLE | Đặt mẫu ngay khi vào WAIT và giữ ổn định. Gửi `expose` sau 40 giây. |
| 01:20–03:20 | EXPOSURE · 120 s · SAMPLE | Giữ nguyên vị trí. Khi hết pha, có thể chấm bản xem trước. |
| Từ 03:20 | WAIT_RECOVERY · SAMPLE | Gửi `recover` để chuyển sang khí lọc. |
| 03:20–03:50 dự kiến | RECOVERY · 30 s · FILTER | Có thể hiển thị dự đoán trong lúc bơm làm sạch. Model không cần dữ liệu recovery. |
| Sau recovery | WAIT_FINISH và đặt tên | `finish`, `name ...`, rồi `next`. Có thể `extend` khi cần thêm thời gian làm sạch. |

**200 giây đến lúc đủ tín hiệu, 230 giây cho cả chu trình danh định.** Bơm giữ PWM 80% trong phiên thu. Mốc trên chưa tính warm-up, chậm thao tác, chờ lệnh, đặt tên hoặc kéo dài recovery. 30 giây là thời lượng đề xuất, chưa xác nhận đủ làm sạch trong mọi điều kiện. Đây là lịch thu mục tiêu của gói model. Gói không mở COM, đổi firmware, đặt thời lượng cho thiết bị hoặc tự gửi lệnh chuyển pha. Kiểm tra cấu hình thu thực tế trước khi dùng.

Mốc `t = 0` của bộ cắt là đầu WAIT_EXPOSURE. Lấy nền ở [−40, 0), chờ ở [0, 40), tín hiệu ở [40, 160) giây. Không đếm hai lần điểm biên. Nếu WAIT gốc kéo dài 90 giây, 120 điểm tín hiệu gồm 50 điểm cuối WAIT và 70 điểm đầu EXPOSURE. Đó là mô phỏng từ dữ liệu cũ. Thời điểm đặt mẫu ngay đầu WAIT đã được xác nhận cho phiên sáng 21/12. Với những phiên khác, đặc biệt khi WAIT dài hơn 160 giây, chưa thể coi phần cắt là phép đo mới.


## Cấu trúc mỗi thư mục

| Tệp | Mục đích |
| --- | --- |
| README.md | Cách dùng, kiến trúc riêng, timeline, kiểm nghiệm, giới hạn |
| api.py, __init__.py | Hàm công khai để backend import |
| run.py | CLI nhận tham số và xuất JSON |
| matcher.py, j3/ | Đặc trưng, trọng số, kiểm tra dữ liệu, đăng ký và bỏ phiếu |
| model/J3.json | Hiệu chuẩn cố định, không phải dữ liệu đăng ký của người dùng |
| test_model.py | Kiểm thử mô phỏng và điều kiện lỗi |
| results/ | Kết quả trước và sau cắt, chi tiết từng ngày, từng lượt và JSON demo |
| requirements.txt, SHA256SUMS.txt | Phiên bản phụ thuộc và danh sách mã kiểm tra |
