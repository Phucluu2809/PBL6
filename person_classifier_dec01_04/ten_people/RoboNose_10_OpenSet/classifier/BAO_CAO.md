# RoboNose · Kiểm tra nhận diện người quen và từ chối người lạ

**Cả hai model đều từ chối đúng 6/6 lượt người lạ, đồng thời từ chối nhầm cả 7 lượt người quen ngày 18/12/2026.** Hai model chưa phân biệt được hai nhóm trên tập kiểm tra này. Không dùng để xác thực danh tính.

[Chạy thử](README.md) · [Điểm từng lượt](results/external.json) · [Cách chọn ngưỡng](results/calibration.json) · [Xếp hạng trước ngưỡng](RANKING.md)

## 1. Kết quả ngày 18/12

Dữ liệu đo nằm trong data/test của workspace. Thư mục tests ở gốc chứa mã kiểm thử phần mềm. Toàn bộ 7 lượt được chấm đều đủ pha và không trùng UUID hoặc SHA-256 raw với dữ liệu học. Loại sample5 và sample6 vì người thu xác nhận đó là không khí. Không dùng các lượt ngày 18/12 để huấn luyện hay tính ngưỡng.

| Giờ địa phương | Nhãn | UUID đầu | Top-1 của cả hai | M15E | M25 |
|---|---|---|---|---|---|
| 16:04 | Dương | d2888f2b | Lam | Người lạ | Người lạ |
| 16:12 | Phúc | 4b08cf3d | Lam | Người lạ | Người lạ |
| 16:21 | Phúc | 2a1de991 | Lam | Người lạ | Người lạ |
| 16:28 | Tài | 67103a48 | Lam | Người lạ | Người lạ |
| 16:37 | Dương | bd336c68 | Lam | Người lạ | Người lạ |
| 16:47 | Phúc | 288a7c48 | Lam | Người lạ | Người lạ |
| 16:54 | Tài | 4fc512ba | Lam | Người lạ | Người lạ |

Cả hai model đều xếp sai 7/7 trước khi áp ngưỡng. Nới ngưỡng chỉ có thể làm model chấp nhận nhầm Lam vì bước từ chối không thay đổi thứ hạng. Mỗi model xác nhận đúng 0 lượt, gán sai tên 0 lượt và từ chối nhầm 7 lượt.

## 2. Sáu lượt ngoài danh sách

| Người | Ngày, giờ | M15E xếp đầu | M25 xếp đầu | Kết luận của cả hai |
|---|---|---|---|---|
| Quốc | 25/11 16:33 | Tài | Tài | Người lạ |
| Cúc | 17/11 19:52 | Dương | Châu | Người lạ |
| Cúc | 30/11 16:37 | Tan | Tan | Người lạ |
| Anh | 02/12 09:39 | Huy | Châu | Người lạ |
| Anh | 02/12 09:49 | Huy | Huy | Người lạ |
| Anh | 02/12 10:05 | Huy | Huy | Người lạ |

Có 3 người ngoài danh sách và 6 lượt đo. Các lượt này không tham gia tính tham số chuẩn hóa, đăng ký hoặc tính ngưỡng cho bản 10 người. Chúng từng có trong bản 13 người. Trên hai tập kiểm tra trên, balanced accuracy cho bài toán quen/lạ chỉ đạt **50%** vì hệ thống từ chối mọi lượt. Kết quả 6/6 không đủ chứng minh khả năng phát hiện người lạ trên dữ liệu mới.

## 3. Kiểm tra độ lệch khi chuyển phiên

Mỗi lượt được tóm tắt bằng giá trị trung bình 60 giây BASELINE. Bảng ghi khoảng nhỏ nhất đến lớn nhất giữa các lượt.

| Đại lượng | 146 lượt học | 7 lượt ngày 18/12 |
|---|---:|---:|
| Độ ẩm tương đối | 58,10–76,94% | 39,22–43,38% |
| Trung bình log tự nhiên điện trở khí BME688 tính theo Ω | 10,94–11,52 | 12,27–12,45 |
| Điện áp A2 | 0,166–0,329 V | 0,133–0,137 V |

So với mẫu gần nhất của từng lượt, riêng mức log gas tuyệt đối chiếm khoảng 80,2% tổng khoảng cách của M15E và 77,8% của M25, tính bằng tổng đóng góp trên bảy lượt chia tổng khoảng cách. Độ ẩm là chỉ dấu môi trường, M15E không dùng RH trực tiếp. Chưa xác định nguyên nhân vật lý. Cần kiểm tra profile và điều kiện đo, thu xen kẽ nhiều người qua nhiều phiên có blank, rồi so sánh mô hình trừ nền với bản hiện tại trên ngày mới. Giữ nguyên bộ này để đối chiếu, tránh dùng chính nó để chọn ngưỡng rồi báo như thử nghiệm độc lập.

## 4. Model và quy tắc trả Người lạ

Dữ liệu gồm 146 lượt đã chốt của Tài, Dương, Phúc, Toàn, Tan, Sơn, Châu, Tuấn, Huy và Lam. Dùng 60 điểm nền và 120 điểm tiếp xúc ở 1 Hz, kiểm tra UUID, schema, profile, PWM 80%, đường SAMPLE và cờ hợp lệ. Đầu vào dự đoán chỉ gồm cảm biến. Nhãn và đường dẫn phục vụ đối chiếu, không tham gia quyết định. Dữ liệu lỗi bị từ chối ở bước đọc.

- M15E dùng 48 chiều. Tám đoạn 15 giây trên A0–A3 và log gas chiếm 95%. Hai kênh MQ3 đóng góp 5% qua mức đầu, giữa, cuối so với trung vị 30 giây cuối nền và chênh lệch cuối trừ đầu.
- M25 dùng 88 chiều. Khối 40 giá trị tuyệt đối chiếm 75%. Phần còn lại là tám đoạn trên sáu kênh, gồm cả RH, trừ trung bình 30 giây cuối nền.
- Chuẩn hóa theo phần học. Với mỗi người, lấy khoảng cách nhỏ nhất đến một lượt đã đăng ký, dùng tổng có trọng số của trung bình bình phương chênh lệch từng khối. Gọi hai khoảng cách nhỏ nhất theo hai người khác nhau là d1 và d2. Tính s = d1 × (d1/d2)^p. Chỉ xác nhận ứng viên đầu nếu không hòa và s nhỏ hơn ngưỡng. Nếu không, trả UNKNOWN và hiển thị Người lạ. Các điểm này không phải xác suất.

**Chọn ngưỡng.** Với mỗi lượt học, bỏ riêng lượt đó để giả lập người quen và bỏ toàn bộ lượt của người đó để giả lập người lạ. Tính lại chuẩn hóa ở từng lần. Với p thuộc 0, 0,25, 0,5, 1 và 2, chọn ngưỡng theo thứ tự điểm giả lập người lạ, cho phép tối đa 5% lọt trên phần hiệu chuẩn. Chọn p tối đa hóa số đúng tên trừ số gán sai. Đây là mục tiêu hiệu chuẩn, chưa phải cam kết khi triển khai.

| Bản full | p | Ngưỡng | Đúng tên khi hiệu chuẩn | Sai tên | Lạ giả lập lọt |
|---|---:|---:|---:|---:|---:|
| M15E | 1 | 0,00316235 | 46/146 | 3 | 7/146 |
| M25 | 0 | 0,03434063 | 32/146 | 2 | 7/146 |

**Giới hạn kiểm chứng.** [Lần thử đầu](results/first_pass.json) dùng giới hạn riêng cho từng người và yêu cầu không chấp nhận lượt lạ giả lập nào. Bản đó từ chối cả 11 lượt demo cũ. Sau khi xem kết quả, đã đổi cách hiệu chuẩn để giảm từ chối nhầm, chỉ ước lượng tham số từ tập học. Kết quả trên các lượt đã xem là hồi cứu. Trên 11 lượt demo, bản học 135 lượt xếp đúng 10/11 với M15E và 9/11 với M25. Sau ngưỡng, M15E xác nhận đúng 2/11, M25 đúng 1/11. Phần còn lại bị từ chối.

## 5. Tái lập

Từ thư mục classifier, chạy evaluate_external.py theo [hướng dẫn](README.md). Bản HTML chấm trực tiếp 7 lượt ngày 18/12, 6 lượt người ngoài và 11 lượt demo. Kiểm tra khớp 480 điểm và 48 quyết định giữa Python và JavaScript. Tham khảo [mã từ chối](open_set.py), [bộ kiểm thử](test_open_set.py) và [bộ đọc](dataset.py).
