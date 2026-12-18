# RoboNose · 10 người huấn luyện, 3 người để thử riêng

**Đã loại toàn bộ 6 lượt của Quốc, Cúc và Anh khỏi dữ liệu học.** Hai model M15E và M25 đã học lại trên 146 lượt từ ngày 07/11 đến 04/12/2026, gồm 105 lượt tháng 11 và 41 lượt tháng 12. Gói này giữ nguyên kiến trúc hai model trước đó và tính lại toàn bộ tham số chuẩn hóa cùng kho tham chiếu.

[Hướng dẫn](README.md) · [Xếp hạng](RANKING.md) · [Manifest 10 người](manifest.json) · [Kết quả chi tiết](results/evaluation.json)

## 1. Ba người có ít lượt hợp lệ nhất

| Người | Lượt | Ngày | Thư mục trong TEST_3_NGUOI |
|---|---:|---|---|
| Quốc | 1 | 25/11 | Quoc/Luot_01 |
| Cúc | 2 | 17/11 và 30/11 | Cuc/Luot_01 và Luot_02 |
| Anh | 3 | 02/12 | Anh/Luot_01 đến Luot_03 |

Trong file 01_MO_DEMO.html, chọn từng người hoặc cả sáu lượt rồi bấm **Chạy thử người ngoài**. Hai model full sẽ chấm trực tiếp khi bạn bấm. Một tên xuất hiện ở đầu bảng chỉ có nghĩa là tín hiệu gần người ấy nhất trong 10 lớp. Hai model chưa có ngưỡng từ chối người lạ. Không tính accuracy phân loại 10 lớp trên 6 lượt này vì nhãn thật đều nằm ngoài danh sách. Không dùng 6 lượt để đặt ngưỡng rồi đánh giá lại trên chính chúng.

Các lượt này từng thuộc gói 13 người. Trong bản mới, cả tên lớp, UUID và SHA-256 raw đều được kiểm tra không trùng với danh sách học của 4 file model. Các bước lựa chọn trên dữ liệu cũ vẫn khiến đây là phép thử hồi cứu. Tách theo người không bảo đảm tách theo phiên. Điểm giữa M15E và M25 không cùng thang xác suất.

## 2. Dữ liệu và kiến trúc

Có 273 bản xuất, 72 bản sao cùng UUID. Trong 201 lượt riêng biệt, loại 49 lượt không khí, cà phê riêng, thiếu nhãn, lỗi, hủy hoặc chưa chốt. Trong 152 lượt người hợp lệ, tách 6 lượt nói trên. Kho huấn luyện gồm Tài 28, Dương 19, Phúc 18, Toàn 16, Tan 15, Sơn 15, Châu 12, Tuấn 11, Huy 7 và Lam 5. Hai tên Tan và Lam giữ theo dữ liệu gốc. Bản full dùng đủ 146 lượt. Bản dev chỉ dùng 135 lượt và dành 11 lượt cho demo người đã biết.

1. Đọc metadata và CSV. Kiểm tra schema v1, UUID, trạng thái HARDWARE đã chốt, ánh xạ cảm biến, cờ hợp lệ, PWM 80%, đường SAMPLE, 1 Hz và 60 điểm BASELINE, 120 điểm EXPOSURE. Không dùng phần WAIT và RECOVERY. Có 34 lượt người đăng ký thiếu thời lượng RECOVERY chuẩn.
2. Dùng điện áp A0–A3, log tự nhiên điện trở khí BME688 và RH. Chia EXPOSURE thành tám đoạn 15 giây. Khối mức tuyệt đối gồm 40 trung bình từ A0–A3 và log gas. Mỗi lượt tạo một vector. Không dùng tên, ngày giờ, địa chỉ tệp hay UUID làm đặc trưng.
3. M15E có 48 chiều. Khối mức tuyệt đối chiếm 95%. Phần 5% còn lại dùng hai kênh MQ3. Tính 30 giây đầu, 60 giây giữa và 30 giây cuối so với trung vị nửa cuối nền, thêm chênh lệch cuối trừ đầu.
4. M25 có 88 chiều. Khối mức tuyệt đối chiếm 75%. Phần 25% còn lại dùng tám đoạn trên cả sáu kênh trừ trung bình 30 giây cuối nền.
5. Chuẩn hóa từng chiều bằng trung bình và độ lệch chuẩn của tập học trong mỗi lần chia. Điểm của một người là âm khoảng cách nhỏ nhất tới các ví dụ của người đó. Khoảng cách là tổng có trọng số của sai số bình phương trung bình theo khối. B00 là đối chứng chỉ dùng trung vị 30 giây cuối nền.

## 3. Kết quả trên người đã đăng ký

| Phép đánh giá | M15E | M25 |
|---|---:|---:|
| 11 lượt demo | 10/11 · 90,91% | 9/11 · 81,82% |
| Bỏ từng lượt | 109/146 · 74,66% | 106/146 · 72,60% |
| Bỏ cả phiên | 34/141 · 24,11% | 29/141 · 20,57% |
| Bỏ cả ngày | 14/134 · 10,45% | 17/134 · 12,69% |
| Học tháng 11 rồi chấm tháng 12 | 7/34 · 20,59% | 9/34 · 26,47% |

Demo giữ lượt cuối mỗi người và hai lượt xác minh Tài. Cả 11 lượt đều có mẫu cùng người và cùng phiên trong tập học. M15E nhầm Toàn thành Huy. M25 còn nhầm Lam thành Châu. Macro F1 lần lượt đạt 86,67% và 73,33%. Các số này không đo khả năng từ chối người lạ. Bản full chưa có bộ người quen mới để kiểm chứng riêng.

Chỉ chấm người có ví dụ còn lại trong tập học. Khi giữ phiên, thiếu Lam. Khi giữ ngày, thiếu Lam và Huy. Khi học tháng 11, chưa có Huy. Kết quả khác ngày thấp, trong khi đối chứng chỉ dùng nền đã đúng 106/146 khi bỏ từng lượt. Model có thể dựa nhiều vào điều kiện phiên. Nên thu xen kẽ các người trong nhiều ngày, ghi mẫu không khí và dùng thêm một nhóm người ngoài độc lập để hiệu chuẩn khả năng từ chối.

## 4. Kiểm tra gói

Bản HTML đối chiếu 11 lượt × 2 model × 10 điểm với Python. Bộ kiểm thử Python kiểm tra nhóm người tách riêng, thứ tự chia, mã băm, khả năng tái lập model và lỗi đầu vào. Xem [mã kiểm thử](test_classifier.py), [M15E](models/M15E_full.json) và [M25](models/M25_full.json).
