# Kiểm nghiệm bàn giao và cách thử phiên mới

[Hướng dẫn](README.md) · [Kiến trúc](KIEN_TRUC.md) · [115 cấu hình](results/115_cau_hinh.md) · [Dự đoán và phiếu từng lượt](results/cases55.json)

## Quyết định cho demo

**Sẵn sàng để thử có giám sát trên các lượt đã xuất trong cùng phiên.** Khuyến nghị J3 55 đoạn và L2 chọn một chuẩn mỗi người. Chưa đủ căn cứ để dùng làm xác thực danh tính, tự động mở khóa hoặc cam kết nhận đúng cả ba người. Chưa kiểm nghiệm trên một buổi mới sau khi chốt tham số.

Chọn 55 vì đây là số đoạn nhỏ nhất trong nhóm 55, 56, 57, 59 và 65 vừa đạt 8/10 với L2 vừa đạt 24/61 khi thay chuẩn. Bản gốc 6 đoạn cũng đạt 8/10, có ít đặc trưng hơn và là mốc đối chiếu phù hợp. Trên cùng 10 lượt, hai bản đưa ra cùng đáp án, kể cả hai lỗi.

![Kết quả 115 cấu hình](images/thu_115_ban.png)

## Nhóm từ hai người

Đã phát lại dữ liệu thật với J3 55 đoạn. Trong từng buổi, giữ nguyên nhóm ứng viên đăng ký ban đầu của từng người có mặt, chạy lại L2 rồi thử các lượt sau đăng ký của họ. Mỗi ô ghi số lượt đúng trên số lượt thử.

| Buổi | D và P | D và T | P và T | Cả ba người |
|---|---:|---:|---:|---:|
| 04/12 | 2/2 | 3/3 | 3/3 | 4/4 |
| 18/12 | 1/2 | 1/2 | 2/2 | 2/3 |
| 19/12 | 2/2 | 1/2 | 2/2 | 2/3 |
| Tổng | 5/6 | 5/7 | 7/7 | 8/10 |

Ba nhóm hai người đạt tổng cộng 17/20 quyết định. Mỗi lượt trong 10 lượt gốc xuất hiện ở hai nhóm, nên đây chỉ là phép thử lại trên cùng dữ liệu. Ngày 18, D2 bị nhận thành P khi ghép với P và thành T khi ghép với T. Ngày 19, T2 bị nhận thành D trong cặp D và T. Giảm số người vẫn còn các lỗi này.

Đã thử mô phỏng nhóm 2–6 người, kiểm tra tổng phiếu, số cặp, phá hòa và đọc lại phiên ba người cũ. Nhóm 10 người với 3 ứng viên đạt ngưỡng mỗi người dùng cách tìm gần đúng trên 59.049 tổ hợp và cho đủ 45 cặp. Chưa có đánh giá độ chính xác trên dữ liệu thật từ 4 người cùng buổi. Các bảng lịch sử bên dưới dùng nhóm ba người.

## Kết quả theo phiên tháng 12/2026

D, P, T là ba mã người, chữ số là thứ tự lượt thường của một người trong chính phiên đó. Mỗi lần chỉ cho model thấy một chuẩn mỗi người. Các buổi chấm độc lập. Không bắt buộc ba kết quả khác nhau. Mọi mẫu thử đều được tính, kể cả Q thấp.

| Ngày | Ứng viên đăng ký L2 | Chuẩn được chọn | Thử theo giờ | Dự đoán | Điểm |
|---|---|---|---|---|---:|
| 04 | D1 P1 T1 | D1 P1 T1 | D2 P2 T2 T3 | D P T T | 4/4 |
| 18 | D1 P1 P2 T1 | D1 P1 T1 | D2 P3 T2 | P P T | 2/3 |
| 19 | D1 P1 T1 D2 P2 P3 | D2 P2 T1 | D3 P4 T2 | D P D | 2/3 |
| **Tổng** | | | | | **8/10** |

Ngày 04 có hai truy vấn của T. Nếu chỉ giữ lượt cuối mỗi người ở mỗi ngày, J3 đúng 7/9. Ngày 19, P3 đã tham gia đăng ký. Nếu chốt sau 5 ứng viên và chấm thêm P3, chuẩn vẫn là D2 P2 T1 nhưng P3 bị gọi là D. Khi đó điểm ngày 19 là 2/4.

| Phép chấm | 04 | 18 | 19 | Tổng |
|---|---:|---:|---:|---:|
| 55 đoạn, chuẩn đầu và mọi lượt sau đăng ký | 4/4 | 2/3 | 0/6 | 6/13 |
| 55 đoạn, chuẩn đầu trên đúng 10 lượt của L2 | 4/4 | 2/3 | 0/3 | 6/10 |
| 55 đoạn, chuẩn L2 trên 10 lượt đó | 4/4 | 2/3 | 2/3 | **8/10** |
| 6 đoạn, mọi bộ chuẩn có trước truy vấn | 11/15 | 4/12 | 7/34 | 22/61 |
| 55 đoạn, mọi bộ chuẩn có trước truy vấn | 13/15 | 4/12 | 7/34 | 24/61 |

Trên 61 trường hợp, phần tăng ròng hai lượt đến từ cùng mẫu T3 ngày 04 khi thay hai bộ chuẩn. Ngày 19 sửa một trường hợp D3 và làm mất một trường hợp P4. Khi thử tất cả chuẩn, kể cả chuẩn đo sau truy vấn, bản 55 đạt 97/240 và bản 6 đạt 100/240. Những tổ hợp này không mô phỏng nhận diện trực tiếp. Toàn bộ phép so sánh dùng lại 23 mẫu của ba phiên. 115 cấu hình đã được xem trên cùng dữ liệu, do đó 8/10 chưa phải ước lượng độc lập của độ chính xác ở phiên mới.

## Mẫu yếu và lỗi thật

| Lượt | Q | Kết quả | Điểm cần chú ý |
|---|---:|---|---|
| 18 · D2 | 1,453 | Dự đoán P, sai | Điểm biên D/P là −0,178674. D2 yếu, P1 được chọn làm chuẩn cũng yếu. Dữ liệu chưa đủ xác định nguyên nhân vật lý. |
| 19 · P4 | 1,541 | Dự đoán P, đúng | Chênh lệch P/T chỉ +0,004316. Cặp này rất sát. Nếu lọc hết mẫu yếu sẽ mất một lượt đúng. |
| 19 · T2 | 6,850 | Dự đoán D, sai | Chênh lệch D/T là +0,270737. Tín hiệu nổi rõ nhưng T1 là chuẩn duy nhất của T, có Q 1,914. Toàn bộ 115 cấu hình nhầm lượt này khi dùng L2. |

Trong 10 truy vấn có 2 lượt Q dưới 2, đúng 1/2. Tám lượt còn lại đúng 7/8. Nếu bỏ hai lượt yếu thì không còn chấm cùng tập. Vì vậy kết quả chính vẫn là 8/10. Ngày 18, cả hai ứng viên P đều dưới ngưỡng. Ngày 19, chỉ có một chuẩn T và chuẩn đó yếu. Hai tình huống này đáng ưu tiên đo bổ sung.

## Kiểm tra phần mềm

Các phép kiểm toàn bộ 2.645 dự đoán và 61 trường hợp dưới đây thuộc lần bàn giao ba người trước. Bản linh hoạt được kiểm tra lại ở 6, 12, 30 và 55 đoạn trên 23 trường hợp mỗi cấu hình cùng với thử CLI ngày 19 ở cả 120 đoạn.

- Đã chạy từ thư mục giải nén trên Windows với Python 3.11.9 và NumPy 2.4.6. Cài đặt ở máy kiểm tra đã có thư viện. Chưa thử tải thư viện trên một máy mới.
- Đã đối chiếu tham số tạo từ một model duy nhất với đủ 115 cấu hình gốc và chạy 12 kiểm thử phần mềm, bao gồm chia đoạn, cấu hình ngoài phạm vi, ví dụ A/B/C, trùng chuẩn, điều kiện cùng phiên, đổi tham số sau đăng ký và trạng thái phiên bất biến.
- Đã đọc 23 lượt thật từng thu bằng phần cứng và chạy lại cả 115 cấu hình trên hai danh sách gồm 13 và 10 lượt. Khớp cả 2.645 dự đoán với bảng cũ, bao gồm các lỗi cũ. Các danh sách có dùng lại lượt đo. Hai cấu hình 6 và 55 còn khớp cả 61 trường hợp theo thứ tự thời gian mỗi bản.
- Đã chạy CLI đăng ký, lưu, mở lại và nhận diện ba phiên ở 55 đoạn. Đã đổi cấu hình sang 6 và 120, kiểm tra phải đăng ký lại, từ chối giá trị 121, tệp đã tồn tại, mẫu trùng, mẫu khác phiên và mẫu từng là ứng viên đăng ký.
- ZIP không chứa raw cá nhân. Các kiểm thử mô phỏng chạy được khi không có dataset. Để lặp lại phép kiểm trên dữ liệu thật cần các thư mục lượt đo gốc. Không có lần mở serial, thu mới hoặc chạy thử trực tiếp trên Pi trong quá trình bàn giao này.

## Kịch bản thử trong ngày tiếp theo

1. Chốt 55 đoạn trước khi xem nhãn thử. Giữ 6 đoạn làm đối chứng. Không chọn bản thắng sau từng người.
2. Đo hai vòng đăng ký đủ nhóm đã đăng ký, đổi thứ tự giữa các vòng. Kiểm tra Q từng ứng viên. Nếu cả hai lượt một người đều yếu, cân nhắc đo lại trước khi khóa, ghi rõ lý do. Phiên mới cần có ít nhất một chuẩn thật và một lượt thử khác cho mỗi người.
3. Lưu chuẩn bằng `enroll`. Chụp lại danh sách ID đã chọn. Không trộn mẫu người lạ, blank hoặc cà phê vào nhóm đăng ký. Ghi nhận thay đổi môi trường, quy trình và thời gian nghỉ.
4. Đo một hoặc hai vòng thử mới đủ nhóm đã đăng ký sau khi khóa chuẩn. Người vận hành đối chiếu danh tính sau khi đã lưu dự đoán. Ghi kết quả từng người, cả lượt yếu, số lần phải đo lại và số vòng đúng cả nhóm.
5. Nếu có lỗi, giữ nguyên phiên và chạy đối chứng 6 đoạn trên cùng nhóm ứng viên, cùng truy vấn. Tách lần thử mới khỏi lịch sử đã dùng chọn 55 đoạn. Không dùng câu trả lời của model làm nhãn đăng ký.

Mẫu ghi nhanh cho mỗi lượt

| ID lượt | Thứ tự | Người thật | Q | Cờ yếu | Dự đoán 55 | Dự đoán 6 | Đúng lần đầu | Ghi chú |
|---|---:|---|---:|---|---|---|---|---|
| | | | | | | | | |
