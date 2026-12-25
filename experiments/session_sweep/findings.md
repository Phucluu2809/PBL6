# RoboNose · Mẫu đo sau có dễ nhận hơn trong cùng phiên?

**Ngày 19/12, dùng hai lượt cuối của mỗi người, không cấu hình nào đúng cả ba.** Dương 2 là chuẩn tốt hơn Dương 1 để nhận Dương 3. Phúc 3 lại làm E và G mất lượt Phúc 4 mà Phúc 2 nhận đúng. Tài chỉ có hai lượt nên chưa đo được xu hướng riêng của Tài ngày 19.

[Mở bảng tra từng lỗi và từng tổ hợp](ROBONOSE_DOI_CHIEU_TUNG_MAU.html) · [Báo cáo kiến trúc và xếp hạng cũ](BAO_CAO_ONE_SHOT_20261220.md)

Mở tệp HTML bằng trình duyệt, chọn **Từng lượt → Chỉ xem lỗi** để xem mẫu nào nhầm thành ai, đổi đúng một chuẩn nào thì sửa được, và model nào đúng trên chính trường hợp ấy. **So model** xếp hạng theo bộ lọc. **Ba người** và **Tập con** liệt kê cả những lượt bị bỏ qua. **Chất lượng** hiển thị biên độ, nền và độ nhạy theo mẫu.

## 1. Kiểm tra đúng kịch bản demo

D, P, T lần lượt là Dương, Phúc, Tài. Số theo sau đếm lượt thường của từng người theo giờ bắt đầu trong phiên. Mỗi lần đăng ký đúng một mẫu mỗi người, sau đó đoán độc lập từng lượt còn lại. Không ép ba câu trả lời khác nhau, không cập nhật bằng nhãn dự đoán. Thời gian lấy từ metadata, kể cả ngày 19 nằm trong thư mục ghi 29. Chỉ coi là hợp thời gian khi cả ba chuẩn **đã kết thúc trước khi truy vấn bắt đầu**.

| Ngày | Mẫu D/P/T | Bộ chuẩn | Lượt so khớp hợp giờ / tất cả | Bộ ba hợp giờ / tất cả | Tập con hợp giờ / tất cả | Đổi đúng một chuẩn | So hai lượt cùng người |
|---|---|---:|---:|---:|---:|---:|---:|
| 04/12 | 2/2/3 | 12 | 15/48 | 2/24 | 32/180 | 17 | 4 |
| 18/12 | 2/3/2 | 12 | 12/48 | 2/24 | 22/180 | 14 | 0 |
| 19/12 | 3/4/2 | 24 | 34/144 | 15/144 | 150/1.512 | 62 | 9 |
| **Tổng mỗi cấu hình** | **23 mẫu** | **48** | **61/240** | **19/192** | **204/1.872** | **93** | **13** |

Một bộ ba lấy một truy vấn mỗi người. Tập con lấy bất kỳ nhóm truy vấn khác rỗng, gồm cả các bộ ba trên. Cùng một quyết định được dùng trong nhiều nhóm. Chỉ có **13 lượt thật sau đăng ký đầu** trên ba ngày. 19.680 kết quả là 240 trường hợp × 82 cấu hình. Không lấy các lượt lặp để suy ra độ tin cậy thống kê. Ngày 01 có một phiên Toàn, Châu, Tài. Ngày 02 và 03 có hai người mỗi phiên. Các ngày đó đã dùng để học một số model, không gộp vào kiểm tra Dương, Phúc, Tài. Không ghép với phiên riêng của Huy ngày 04.

### So sánh hai cách dùng mẫu mới hơn

| Chính sách | 04/12 | 18/12 | 19/12 |
|---|---|---|---|
| Gallery, chuẩn đầu → chuẩn gần nhất | 4/4 → 2/4 | 1/3 → 1/3 | 2/6 → 3/6 |
| V4 | 3/4 → 1/4 | 1/3 → 1/3 | 3/6 → 3/6 |
| G | 2/4 → 2/4 | 1/3 → 1/3 | 3/6 → 3/6 |
| E | 3/4 → 1/4 | 1/3 → 1/3 | 1/6 → 3/6 |
| Siam | 1/4 → 2/4 | 3/3 → 2/3 | 2/6 → 1/6 |
| J3 | 3/4 → 2/4 | 2/3 → 1/3 | 0/6 → 0/6 |

Chuẩn gần nhất giả định có người xác nhận danh tính sau mỗi lượt. Đây là giả lập để tách ảnh hưởng của thời gian. Khi giữ chuẩn đầu xuyên suốt, mức cao nhất trong cả 82 cấu hình là **7/13**. Trên 62 lần đổi một chuẩn sang mẫu muộn hơn ngày 19, V4 sửa 3 nhưng mất 2, Gallery sửa 4 mất 3, G sửa 8 mất 8, Siam sửa 2 mất 12. Vì vậy điểm tổng bằng nhau có thể che các lỗi khác nhau.

## 2. Ngày 19/12 · tách tác động của chuẩn, mẫu thử và model

| Chuẩn cố định | Tập được xem | Gallery | V4 | E | G | J3 | K1 |
|---|---|---:|---:|---:|---:|---:|---:|
| D1 P1 T1 | Tất cả 6 lượt sau | 2/6 | 3/6 | 1/6 | 3/6 | 0/6 | 2/6 |
| D2 P1 T1 | Tất cả 5 lượt sau | 3/5 | 3/5 | 3/5 | 3/5 | 0/5 | 3/5 |
| D2 P2 T1 | Tất cả 4 lượt sau | 2/4 | 2/4 | 3/4 | 3/4 | 0/4 | 2/4 |
| D2 P2 T1 | Chỉ D3 P4 T2, bỏ P3 | 2/3 | 2/3 | **3/3** | **3/3** | 0/3 | 2/3 |
| D2 P3 T1 | Hai lượt cuối mỗi người, thử D3 P4 T2 | 2/3 | 2/3 | 1/3 | 2/3 | 0/3 | 2/3 |

Không cấu hình nào nhận đúng toàn bộ các lượt còn lại ngày 19 với đủ ba người để kiểm tra sau đăng ký. Kể cả khi cho dùng chuẩn tương lai, không cấu hình nào đạt 6/6. Với D2 P1 T1, nhiều model đúng D3 P2 T2 nhưng cùng hụt P3 và P4. Đó là lý do có thể thấy 3/3 khi thử thủ công rồi chỉ đạt 3/5 khi chấm đủ.

**Dương 2 và 3 · chuẩn Dương 1 thiếu đại diện.** Với D1 P1 T1, cả 17 phương án chính đều sai D2 và D3. Cùng truy vấn D3, giữ T1 và lần lượt giữ P1, P2, P3, chỉ đổi D1 thành D2. V4, G, E tăng từ 0/3 lên 3/3, Gallery và K1 từ 1/3 lên 3/3. A3 cuối pha của D1, D2, D3 lần lượt +7,69, +27,75, +26,62 mV. Độ lệch chuẩn nền A3 của D1 là 3,65 mV so với 0,73 mV ở D2. D2 bị nhầm thành Phúc nhưng vẫn là chuẩn hữu ích. Corr, RawCorr, RawWaitShape và features36 vẫn nhận đúng D2 ngay từ chuẩn đầu.

**Phúc 2, 3, 4 · về sau khó hơn khi giữ cùng chuẩn.** Có đúng hai bộ chuẩn trước cả ba lượt này, D1 P1 T1 và D2 P1 T1. V4 và G lần lượt đạt 2/2 → 1/2 → 0/2, Gallery đạt 1/2 → 1/2 → 0/2. Riêng P3, khi dùng D2 P2 T1, cả 17 đều sai. Khi xét cả bốn bộ chuẩn trước P3, chỉ SVM_aug đúng 4/4. Cos K1 của P3 đạt 0,998 nhưng độ ổn định khi đổi cách lấy nền không bảo đảm nhận đúng danh tính.

**Phúc 4 · ưu tiên đo lại để đối chứng.** Gallery, V4, K1 và J3 cùng đúng 0/9. E đạt 3/9, G đạt 2/9, mọi lần đúng của E và G đều dùng P2. Đổi P2 thành P3 trong D2 P2 T1 làm cả hai chuyển từ Phúc sang Tài. Đáp ứng A3 trước → cuối exposure của P2 là +9,84 → −3,19 mV, P3 là +24,47 → +7,78 và P4 là −8,72 → −1,31. P4 có độ lệch chuẩn nền A3 lớn nhất phiên, 6,11 mV. Độ lớn cuối pha trên A0–A3 chỉ bằng khoảng 0,9 / 0,8 / 0,9 / 0,2 lần dao động nền tương ứng, trong khi gas đạt 5,4 lần. Mẫu có ít thông tin biên độ cuối pha trên các kênh analog, vẫn có thông tin ở gas và diễn biến theo thời gian. Lượt cà phê lúc 21:40:22 nằm giữa D3 và P4. RH nền đổi từ 68,90% ở D3 lên 71,01% ở P4. Thiếu phép đo trắng xen giữa để tách ảnh hưởng tồn dư, môi trường và cách đặt mẫu.

**Tài 2 · khác biệt theo model.** Lượt cuối lúc 21:55:33 mang tên dk_02, vẫn chấm như truy vấn nếu đã dùng T1. V4, Gallery và K1 đúng 12/12 bộ chuẩn trước đó. J3 chỉ đúng 1/12. Cos K1 chỉ 0,854. Không nên loại theo một ngưỡng cosine. Cả 12 lần đều dùng cùng T1 và T2 nên không chứng minh Tài cải thiện dần.

## 3. Hai phiên đối chứng

**04/12.** Giữ nguyên T1, thay đổi D1/D2 và P1/P2 để được bốn bộ chuẩn trước cả T2 và T3. V4 và Gallery cùng tăng từ 2/4 ở T2 lên 4/4 ở T3. Nhưng khi nhận chính T3 và chỉ đổi chuẩn T1 thành T2, V4 giảm 4/4 → 0/4, Gallery giảm 4/4 → 1/4. T2 có một điểm qua biên pha và bước nhảy A1 lớn khoảng 48,3 lần mức nhiễu theo phép kiểm K1. Đây là dấu hiệu cần xem lại đoạn chuyển pha. Không có thử nghiệm đủ để quy lỗi cho riêng điểm đó. Với P2, V4 sai cả 2 bộ chuẩn còn Gallery đúng 2/2. A3 của P2 gần T1 hơn P1, nhưng gas của P2 và P1 rất gần nhau (−7,70 và −7,80). F2 đạt 13/15 trên mọi bộ chuẩn hợp giờ, Gallery, K1 và K2_mix đều đạt 4/4 khi khóa chuẩn đầu.

**18/12.** P2 lúc 16:21:17 có trước T1 lúc 16:28:42 nên có thể làm chuẩn nhưng không thể là truy vấn sau khi đủ ba chuẩn. Mỗi người chỉ còn một lượt thử. Số phương án chính đúng tăng 1/17 → 2/17 → 16/17 theo giờ, nhưng ba lượt là ba người khác nhau. Nhiệt độ nền từ D1 tới T2 giảm 25,67 → 23,62°C, RH giảm 43,27 → 39,73%, nền A3 giảm 1.561,03 → 1.436,81 mV. A3 sau trừ nền của D1 và D2 là −20,81 và −2,06 mV. P1 sang P3 đổi dấu cả A3 và gas. Với chuẩn đầu, Gallery và V4 gọi cả ba là Tài, Siam đúng 3/3. Đổi riêng P1 thành P2, Siam nhầm P3 thành Tài. Siam17 đạt 12/12 trên các tổ hợp hợp giờ, tất cả xoay quanh ba truy vấn. Chọn seed sau khi biết nhãn sẽ làm kết quả lạc quan.

## 4. Kết luận và cách kiểm tra tiếp

- **Giữ đủ mẫu khi chấm.** Cả 23 lượt đều không có cờ kênh phẳng, giá trị không hợp lệ hoặc chạm giới hạn ADC theo bộ kiểm đã lưu. Dấu hiệu yếu, trôi nền, điểm qua biên hoặc nhiều model cùng sai là lý do kiểm tra lại. Chưa có bằng chứng để gắn nhãn hỏng hay sai người cho lượt nào.
- **Phân biệt lỗi.** Nếu cùng truy vấn đổi đúng một chuẩn rồi đúng, kết quả nhạy với chuẩn. Nếu cùng bộ chuẩn và truy vấn mà model khác đúng, các cách biểu diễn hoặc tính điểm khác nhau có ảnh hưởng. Nếu cả hai xảy ra, giữ cả hai giả thuyết. Không thể xác nhận lỗi lập trình hay nguyên nhân vật lý chỉ từ nhãn dự đoán.
- **Lần đo tiếp theo** nên có bốn vòng đủ ba người, đổi thứ tự người giữa các vòng. Chốt trước hai phép so sánh dùng cùng truy vấn vòng 3 và 4 với chuẩn vòng 1 hoặc vòng 2. Giữ cố định thời gian recovery giữa các buổi, ghi blank nếu xen cà phê. Phiên 19 có 30 điểm recovery so với 60 ở hai phiên trước. Không tự đổi chương trình thu.
- **Chưa thay model trên Pi.** Dùng Gallery và V4 làm mốc, đối chiếu Siam và G trên phiên mới. Ưu tiên thử cảnh báo nền dao động mạnh và xác nhận lại mẫu đăng ký bằng phép đo độc lập. Giữ báo cáo cả trước và sau đo lại, không loại lỗi sau khi xem đáp án.

A3 là MQ3 thứ hai, đơn vị mV. Các số mô tả dùng trung vị 30 giây cuối pha tương ứng trừ trung vị 30 giây cuối BASELINE. WAIT là đoạn sát trước EXPOSURE, E trong tiêu đề cột tín hiệu là EXPOSURE. Gas dùng 100 × chênh lệch log tự nhiên của điện trở. Cos K1 là cosine nhỏ nhất khi thay cách ước lượng nền trong phép kiểm K1. Các chỉ số này phục vụ đối chiếu, mỗi model vẫn dùng tiền xử lý riêng.
