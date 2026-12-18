# RoboNose · Phân loại 13 người từ dữ liệu tháng 11–12/2026

**Hai model dùng thử đã học đủ 152 lượt của 13 người trong 34 phiên.** M15E đúng 11/13 lượt demo (84,62%) khi học từ 139 lượt còn lại. Có 12/13 lượt demo có ví dụ cùng người trong cùng phiên học. Nếu giữ lại toàn bộ ngày của mẫu cần đoán, M15E chỉ đúng 12/136 và M25 đúng 16/136. Chưa đủ bằng chứng để dùng xác thực danh tính trên phiên mới.

[Hướng dẫn](README.md) · [Xếp hạng](RANKING.md) · [Danh mục và mã băm](manifest.json) · [Điểm từng người theo từng lượt](results/evaluation.json)

## 1. Dữ liệu đã học

Đọc theo ngày bắt đầu trong metadata từ 01/11 đến hết 04/12/2026. Ngày sớm nhất có dữ liệu là 07/11. Có 273 bản xuất, trong đó 72 bản trùng UUID đã được đối chiếu metadata và SHA-256 raw. Hai ZIP lưu trữ trong data không có thêm UUID lượt mới. Trong 201 lượt riêng biệt, loại 16 mẫu không khí, 13 mẫu cà phê riêng, 8 lượt thiếu nhãn người, 8 lượt hủy, 3 lượt lỗi và 1 lượt chưa chốt. Các bản sao và lý do loại nằm trong manifest.

Giữ cả 9 lượt có tên người kèm cà phê theo nhãn dự án. Hợp nhất bí danh theo bảng trong dataset.py, bao gồm PhucLuu vào Phúc, aDuong vào Dương. Giữ cách viết Tan và Lam từ dữ liệu gốc. Tên chỉ dùng để gán nhãn. Model không dùng đường dẫn, thời gian, độ dài WAIT, UUID hay thứ tự thu để dự đoán.

| Người | Tháng 11 | 01–04/12 | Tổng | Số ngày | Số phiên |
|---|---:|---:|---:|---:|---:|
| Anh | 0 | 3 | 3 | 1 | 1 |
| Châu | 7 | 5 | 12 | 2 | 3 |
| Cúc | 2 | 0 | 2 | 2 | 2 |
| Dương | 17 | 2 | 19 | 7 | 9 |
| Huy | 0 | 7 | 7 | 1 | 2 |
| Lam | 5 | 0 | 5 | 1 | 1 |
| Phúc | 16 | 2 | 18 | 4 | 6 |
| Quốc | 1 | 0 | 1 | 1 | 1 |
| Sơn | 10 | 5 | 15 | 3 | 3 |
| Tan | 15 | 0 | 15 | 3 | 3 |
| Toàn | 9 | 7 | 16 | 4 | 4 |
| Tuấn | 5 | 6 | 11 | 2 | 2 |
| Tài | 21 | 7 | 28 | 8 | 12 |
| **Tổng** | **108** | **44** | **152** | **15** | **34** |

## 2. Kiến trúc và thay đổi so với bản tháng 12

**Lý do điều chỉnh M15.** Có 35 lượt người chỉ ghi được 3, 5 hoặc 30 điểm RECOVERY. M15 cũ cần đủ 60 điểm để tính đặc trưng cuối. M15E thay đặc trưng ấy bằng chênh lệch cuối và đầu EXPOSURE. Cả hai model mới chỉ dùng 60 giây BASELINE và 120 giây EXPOSURE. Không bù dữ liệu thiếu, không sửa raw và không thay quy trình thu phần cứng.

1. Kiểm tra bản xuất HARDWARE đã hoàn thành, schema v1, UUID khớp, thứ tự pha, 1 Hz với sai số 0,1 giây, PWM 80%, đường SAMPLE, ánh xạ ADC, profile BME, cờ mới và hợp lệ. Đọc A0 TGS2602, A1 MQ3 số 1, A2 MQ135 số 2, A3 MQ3 số 2, log tự nhiên điện trở khí BME688 và độ ẩm tương đối.
2. Chia EXPOSURE thành 8 cửa sổ 15 giây. Khối mức tuyệt đối gồm 8 × 5 giá trị trung bình của bốn kênh analog và log gas. Mỗi lượt tạo một vector duy nhất.
3. **M15E, 48 chiều** dùng 95% khối mức tuyệt đối và 5% khối 8 đặc trưng MQ3. Trên A1 và A3, tính trung bình 30 giây đầu, 60 giây giữa và 30 giây cuối so với trung vị 30 giây cuối nền, rồi thêm mức cuối trừ mức đầu.
4. **M25, 88 chiều** giữ kiến trúc cũ, học lại tham số. Dùng 75% khối mức tuyệt đối và 25% từ 8 × 6 trung bình sau khi trừ trung bình 30 giây nền cuối trên từng kênh. Khối này có thêm RH.
5. Trong từng lần chia, học trung bình và độ lệch chuẩn từng chiều bằng các lượt train. Khoảng cách là tổng có trọng số của sai số bình phương trung bình từng khối sau chuẩn hóa. Điểm một người bằng âm khoảng cách nhỏ nhất tới các mẫu của người đó. Điểm cao nhất thắng. Không diễn giải điểm như xác suất. B00 chỉ dùng trung vị 30 giây nền cuối để kiểm tra mức phụ thuộc vào môi trường.

## 3. Kiểm thử và ý nghĩa kết quả

| Cách chấm | M15E | M25 | Đối chứng B00 |
|---|---:|---:|---:|
| Bỏ phiên trong 139 lượt phát triển | 29/131 | 26/131 | 29/131 |
| 13 lượt demo | 11/13 · 84,62% | 9/13 · 69,23% | 7/13 · 53,85% |
| Bỏ từng lượt | 110/151 · 72,85% | 108/151 · 71,52% | 108/151 · 71,52% |
| Bỏ toàn bộ phiên | 30/143 · 20,98% | 29/143 · 20,28% | 27/143 · 18,88% |
| Bỏ toàn bộ ngày | 12/136 · 8,82% | 16/136 · 11,76% | 13/136 · 9,56% |
| Học tháng 11 rồi thử tháng 12 | 3/34 · 8,82% | 7/34 · 20,59% | 3/34 · 8,82% |

**Tách bản demo và bản cuối.** Hai bản dev học 139 lượt. Giữ lượt cuối từng người có ít nhất hai lượt cùng tất cả lượt xác minh. Tài có hai lượt xác minh. Quốc chỉ có một lượt nên luôn ở tập học. Chia theo thứ tự của từng người, các người khác có thể có mẫu học muộn hơn thời điểm query. Mười lượt tháng 12 đã từng được phân tích trong phiên bản trước. Đây là đánh giá hồi cứu. Hai bản full học cả 152 lượt và chưa có tập mới độc lập để chấm.

Chỉ chấm khi người cần đoán có ví dụ trong phần học. Mọi người có trong phần học đều được cạnh tranh. Bỏ từng lượt không chấm được Quốc. Bỏ phiên thiếu Anh, Lam và Quốc. Bỏ ngày thiếu thêm Huy. Khi huấn luyện bằng 108 lượt tháng 11, Huy và Anh chưa xuất hiện nên 10 lượt của họ không được tính vào 34 lượt tháng 12 chấm được. M25 đúng 5 lượt Tài và 2 lượt Phúc. M15E chỉ đúng 3 lượt Tài.

## 4. Từng lượt demo và nguyên nhân sai

| Lượt | Nhãn thật | M15E | M25 |
|---|---|---|---|
| 17/11 18:29 | Lam | Lam | **Châu** |
| 30/11 16:06 | Tan | Tan | Tan |
| 30/11 16:37 | Cúc | **Toàn** | **Tan** |
| 01/12 11:18 | Châu | Châu | **Tài** |
| 01/12 19:04 | Sơn | Sơn | Sơn |
| 02/12 10:05 | Anh | Anh | Anh |
| 02/12 10:17 | Toàn | **Anh** | **Huy** |
| 03/12 10:53 | Tuấn | Tuấn | Tuấn |
| 04/12 13:24 | Huy | Huy | Huy |
| 04/12 16:11 | Dương | Dương | Dương |
| 04/12 16:20 | Phúc | Phúc | Phúc |
| 04/12 16:27 | Tài | Tài | Tài |
| 04/12 16:39 | Tài | Tài | Tài |

Trên demo, macro recall của M15E là 83,33% và macro F1 là 80,56%. M25 lần lượt đạt 66,67% và 59,44%. Tính trung bình trên 12 người có lượt thử.

- **Cúc** có hai lượt cách nhau 13 ngày và là người duy nhất trong demo không có mẫu cùng phiên ở tập học. Cả hai model đều sai. **Toàn** có một lượt cùng phiên nhưng biên độ A1 thay đổi mạnh. Lúc 09:57 mức A1 khi tiếp xúc giảm khoảng 4 mV so với nền, lúc 10:17 lại tăng khoảng 16 mV.
- **Môi trường và trôi nền.** Chỉ dùng nền cũng đúng 108/151 khi bỏ từng lượt. Khi bỏ phiên, kết quả giảm mạnh ngay cả với M15E. Nhiều lượt gần nhau có thể giống nhau do điều kiện đo. Chưa xác định được nguyên nhân vật lý từ dữ liệu này.
- **Hướng cải thiện.** Đo thêm Quốc và Cúc, thu xen kẽ người trong nhiều phiên, có mẫu không khí trước và giữa phiên. Tách điều kiện có cà phê và không cà phê để đo ảnh hưởng. Khóa một ngày kiểm tra hoàn toàn mới trước khi chọn trọng số hoặc thử bù trôi theo blank. Hệ thống luôn chọn một trong 13 lớp và chưa có cơ chế xác minh người lạ.

## 5. Tệp bàn giao

[Model M15E đủ 152 lượt](models/M15E_full.json) · [Model M25 đủ 152 lượt](models/M25_full.json) · [Mã dự đoán](predict.py) · [Mã huấn luyện](train.py) · [Bộ kiểm thử](test_classifier.py). Bản Python có 7 kiểm thử. Bản HTML đối chiếu 13 lượt × 13 điểm × 2 model với kết quả Python.
