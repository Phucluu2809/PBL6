# Phân loại 9 người bằng RoboNose · 01–04/12/2026

**Sau 3 vòng, chưa đạt mục tiêu trên 80% ở phép kiểm tra chính.** Model M15 được chọn trước khi chấm 10 lượt để riêng và đúng **6/10**. Sau khi xem lỗi, M25 chấm lại đúng **7/10**. M25 là bản dùng thử mặc định, phù hợp để khảo sát dữ liệu đã thu. Khi kiểm tra trên ngày khác, cả hai model đều sai 14/14 lượt có thể chấm. Chưa nên dùng để xác thực danh tính.

[Hướng dẫn chạy](README.md) · [Xếp hạng vòng 1–2](RANKING.md) · [Xếp hạng vòng 3](RANKING_3.md) · [Thiết kế đánh giá ban đầu](protocol.md) · [Danh mục dữ liệu](manifest.json)

## 1. Kết quả theo cách chia dữ liệu

| Phép kiểm tra | M15 | M25 | Câu hỏi được trả lời |
|---|---:|---:|---|
| Phát triển, bỏ từng lượt trong 34 lượt | 30/32 · 93,75% | 29/32 · 90,63% | Cấu hình nào nên chọn trong từng vòng? |
| 10 lượt cuối theo người | **6/10 · 60%** | **7/10 · 70%** | Đúng bao nhiêu lượt khi học từ các lượt trước của từng người? M25 đã được thiết kế sau khi xem lỗi. |
| Bỏ từng lượt trong 44 lượt, cấu hình cố định | 37/44 · 84,09% | 38/44 · 86,36% | Có thể phân biệt các lượt khi còn mẫu gần nhau trong cùng phiên đến đâu? |
| Bỏ cả phiên | 6/21 · 28,57% | 4/21 · 19,05% | Có nhận được người từng đo trong phiên khác không? |
| Bỏ cả ngày | 0/14 · 0% | 0/14 · 0% | Có nhận được người từng đo vào ngày khác không? |

**Vì sao 86,36% và 70% khác nhau?** Khi bỏ từng lượt (LOO), mỗi lần học từ 43 lượt khác, có thể có lượt đo sau query vài phút hoặc một lần xác minh khác của chính người đó. Khi chấm 10 lượt, chỉ dùng 34 lượt phát triển. Dương và Phúc mỗi người chỉ còn một ví dụ. Mười lượt nhỏ đến mức chỉ cần đổi một dự đoán là điểm đổi 10 điểm phần trăm. Cần đúng ít nhất 9/10 mới vượt 80%.

| Đánh giá trên 10 lượt | Top-1 | Top-2 | Recall trung bình 9 người | F1 trung bình 9 người |
|---|---:|---:|---:|---:|
| M15, lần đầu | 60% | 90% | 55,56% | 44,44% |
| M25, chấm lại | 70% | 90% | 66,67% | 58,89% |

**Đánh giá lồng nhau.** Mỗi lần giữ riêng một trong 44 lượt, xếp hạng lại các cấu hình bằng LOO trên 43 lượt còn lại rồi dự đoán lượt ngoài. [Vòng 1–2](results/nested.json) đúng 34/44 (77,27%, macro F1 75,02%). [Vòng 3](results/nested3.json) đúng 38/44 (86,36%, macro F1 83,98%). Trong vòng 3, 42 lần chọn M26 và hai lần chọn M25. Đây là điểm của quy trình chọn model. Sáu cấu hình vòng 3 được đề xuất sau khi đã biết các lỗi của M15 nên vẫn cần kiểm chứng trên dữ liệu mới.

## 2. Dữ liệu và chống trùng lặp

Chỉ đọc bốn thư mục ngày 01–04/12/2026 trong `data`. Trong 50 lượt, giữ 44 lượt người thuộc 7 phiên. Loại 3 lượt không khí, 1 ABORTED, 1 ERROR và 1 COMPLETE chưa chốt xuất file. Không dùng dữ liệu đã lọc, model học từ tháng 11 hay checkpoint của ứng dụng web. [Manifest](manifest.json) lưu nguồn, UUID, SHA-256 và lý do loại.

| Người | 01/12 | 02/12 | 03/12 | 04/12 | Học | Để riêng |
|---|---:|---:|---:|---:|---:|---:|
| Anh | 0 | 3 | 0 | 0 | 2 | 1 |
| Châu | 5 | 0 | 0 | 0 | 4 | 1 |
| Dương | 0 | 0 | 0 | 2 | 1 | 1 |
| Huy | 0 | 0 | 0 | 7 | 6 | 1 |
| Phúc | 0 | 0 | 0 | 2 | 1 | 1 |
| Sơn | 5 | 0 | 0 | 0 | 4 | 1 |
| Tài | 2 | 0 | 2 | 3 | 5 | 2 |
| Toàn | 5 | 2 | 0 | 0 | 6 | 1 |
| Tuấn | 0 | 0 | 6 | 0 | 5 | 1 |
| **Tổng** | **17** | **5** | **8** | **14** | **34** | **10** |

- Dùng tên trong metadata để lập nhãn. Mỗi lượt có một UUID và một hash raw riêng. Dữ liệu đo, tên, đường dẫn, thời gian và ID được tách trước khi tính đặc trưng. Chỉ giá trị cảm biến đi vào bộ phân loại.
- Giữ lượt cuối của từng người và mọi lượt xác minh, vì vậy có hai lượt Tài. Đây là chia theo thời gian riêng từng người. Người khác có thể có dữ liệu huấn luyện muộn hơn thời điểm của query.
- Trong 34 lượt phát triển, chỉ 32 lượt có thể làm query vì bỏ lượt duy nhất của Dương hoặc Phúc sẽ làm mất lớp đó. Cả hai vẫn có mặt trong tập học và được chấm trên 10 lượt. Không tách cửa sổ trong cùng lượt sang nhiều tập.
- Với phép bỏ phiên, chỉ Tài, Toàn và Huy có dữ liệu ở phiên khác. Với phép bỏ ngày, chỉ còn Tài và Toàn. Các lớp khác có mặt trong phần học vẫn cạnh tranh khi dự đoán. Không thể suy rộng tỷ lệ này cho cả 9 người.

## 3. Kiến trúc và ba vòng thử

**Đầu vào.** [Bộ đọc](dataset.py) kiểm tra bản xuất phần cứng, schema v1, UUID, ánh xạ ADC, profile BME, PWM 80%, đường khí, cờ hợp lệ và khoảng thời gian 1 giây ±0,1 giây trong từng pha. Cần đủ 60 điểm BASELINE, 120 EXPOSURE và 60 RECOVERY. Dừng khi dữ liệu bắt buộc lỗi. Không điền giá trị thiếu. Không dùng các đoạn WAIT để học.

**Biểu diễn.** Dùng bốn điện áp A0–A3 theo thứ tự TGS2602, MQ3 số 1, MQ135 số 2 và MQ3 số 2, sau đó là log tự nhiên của điện trở khí BME688 và độ ẩm tương đối. Chia EXPOSURE thành tám đoạn 15 giây, RECOVERY thành bốn đoạn 15 giây. Từng chiều được chuẩn hóa bằng trung bình và độ lệch chuẩn tính riêng trên phần học của từng lượt đánh giá.

| Vòng | Thay đổi | Kết quả phát triển và quyết định |
|---|---|---|
| 1 · M01–M12 | So sánh tâm lớp, láng giềng gần nhất và ridge đa lớp dùng kernel RBF. Thử đáp ứng trừ nền, hình dạng và giá trị tuyệt đối. | M11 và M12 cùng đúng 29/32. M11 nhầm hai lượt Anh–Toàn và một lượt Tài–Phúc. |
| 2 · M13–M24 | Thay tỷ trọng đáp ứng, chọn kênh, thêm độ dốc và mức tăng ở hai kênh MQ3. | M15 và M16 đúng 30/32, hòa cả macro recall và Top-2. Chọn M15 theo thứ tự thử và [khóa cấu hình](results/lock.json). |
| 3 · M25–M30 | Tăng phần đáp ứng đã trừ nền lên 25%, 50% và 75%. So sánh bình phương sai khác với hàm Cauchy giảm ảnh hưởng các chênh lệch lớn. | M25 đứng đầu vòng theo tiêu chí phát triển, đúng 29/32. Chấm lại tăng một lượt so với M15. Khác phiên giảm hai lượt. Dừng theo giới hạn ba vòng. |

Bảng xếp hạng cập nhật sau từng cấu hình. Ưu tiên số đúng Top-1, sau đó recall trung bình trên các lớp có query và số đúng Top-2. Nếu vẫn hòa, giữ thứ tự thử. Hai bảng riêng để tránh so lẫn các cấu hình đã xem lỗi với các cấu hình ban đầu.

**Cách tính điểm của hai bản lưu.** Với mỗi mẫu học, lấy trung bình bình phương chênh lệch của từng khối đặc trưng sau chuẩn hóa, rồi cộng theo trọng số. Điểm của một người bằng âm khoảng cách nhỏ nhất tới các mẫu học của người đó. Chọn người có điểm cao nhất. Điểm và chênh lệch giữa hai người đầu chưa được hiệu chuẩn thành xác suất.

- **M15, 48 chiều.** 95% từ 8 × 5 giá trị trung bình EXPOSURE của A0–A3 và log gas. 5% từ 4 × 2 đặc trưng A1 và A3, gồm 30 giây đầu, 60 giây giữa và 30 giây cuối so với trung vị 30 giây cuối nền, thêm chênh lệch 30 giây cuối RECOVERY với 30 giây cuối EXPOSURE.
- **M25, 88 chiều.** 75% từ cùng 40 giá trị tuyệt đối và 25% từ 8 × 6 giá trị EXPOSURE trừ trung bình 30 giây cuối nền. Có thêm RH trong khối đáp ứng. RECOVERY vẫn được kiểm tra khi đọc lượt hoàn chỉnh.
- Trong [mã model](model.py), `level` là mức tuyệt đối, `delta` trừ trung vị nền cuối, `cycle` thêm RECOVERY đã trừ nền, `shape` trừ đoạn đầu EXPOSURE, `contrast` trừ đoạn cuối RECOVERY, `early` trừ trung vị nửa đầu nền, `slope` là xu hướng từng 30 giây. `rise` và `response` lần lượt là khối thứ hai của M15 và M25.

## 4. Lỗi cụ thể và cách sửa

| Ngày, giờ | UUID đầu | Thực tế | M15 | M25 |
|---|---|---|---|---|
| 01/12 11:18 | 5c4f7688 | Châu | **Tài** | Châu |
| 01/12 19:04 | 8860ca86 | Sơn | Sơn | Sơn |
| 02/12 10:05 | 65263eb0 | Anh | Anh | **Huy** |
| 02/12 10:17 | 1c4ca369 | Toàn | **Huy** | **Huy** |
| 03/12 10:53 | 8a732f99 | Tuấn | Tuấn | Tuấn |
| 04/12 13:24 | 2909e155 | Huy | Huy | Huy |
| 04/12 16:11 | ae4c9651 | Dương | **Tài** | **Tài** |
| 04/12 16:20 | ee5096a8 | Phúc | **Anh** | Phúc |
| 04/12 16:27 | 031ec545 | Tài | Tài | Tài |
| 04/12 16:39 | 2c98945e | Tài | Tài | Tài |

**Châu và Phúc.** Ở M15, hai người đều đứng thứ hai với chênh lệch điểm lần lượt khoảng 0,007 và 0,018. M25 tăng trọng số đáp ứng và sửa được cả hai. Đổi lại, Anh bị xếp sau Huy. Xem [điểm M15](results/holdout.json) và [điểm M25](results/stress_M25.json).

**Toàn và Dương.** Lượt Toàn lúc 10:17 có A1 trung bình EXPOSURE tăng khoảng 16 mV so với 30 giây nền cuối, trong khi lượt Toàn 09:57 giảm khoảng 4 mV. Với Dương, A0 nền trung bình giảm từ khoảng 1,400 V khi đăng ký xuống 1,340 V khi xác minh. Nền lúc xác minh gần Tài đăng ký ở 1,360 V hơn. Đây là khác biệt quan sát được, chưa đủ để kết luận nguyên nhân vật lý.

**Rủi ro model học điều kiện đo.** [Đối chứng chỉ dùng nền](results/stress_B00.json) đã đúng 33/44 khi bỏ từng lượt dù chưa quan sát EXPOSURE. Nhiều người được đo liên tiếp trong một phiên. Khi bỏ cả phiên, M15 và M25 chỉ nhận đúng lần lượt 6 và 4 lượt Huy, không đúng lượt Tài hay Toàn nào. Model có thể sử dụng độ trôi nền, dư lượng hay môi trường làm dấu hiệu nhận diện. Bảy người chỉ có dữ liệu trong một ngày nên chưa thể tách riêng các tác động này.

**Ưu tiên cho lần thu tiếp.** Thu xen kẽ đủ 9 người trong nhiều ngày, đổi thứ tự mỗi phiên và ghi blank đầu, giữa, cuối phiên. Lặp lại Dương và Phúc ở nhiều phiên trước khi tăng độ phức tạp model. Thử bù nền bằng blank gần nhất, so sánh với M15 và M25 trên một ngày mới đã khóa trước, báo recall từng người. Nếu cần phát hiện người lạ, phải thu riêng người ngoài danh sách và kiểm định ngưỡng từ chối. Cả hai bản hiện tại luôn chọn một trong 9 người.

## 5. Mã nguồn và kiểm chứng

Hai bản học 34 lượt [M15](models/frozen.json) và [M25](models/M25_dev.json) tái hiện bảng 10 lượt. Các bản học đủ 44 lượt [M15](models/all44.json) và [M25](models/round3_all44.json) dùng để thử trên lượt mới và chưa có điểm kiểm tra độc lập. Đã chạy **7/7 kiểm thử** và hai lệnh demo, tái hiện 6/10 và 7/10. Toàn bộ xử lý offline, không mở COM hoặc điều khiển tải.
