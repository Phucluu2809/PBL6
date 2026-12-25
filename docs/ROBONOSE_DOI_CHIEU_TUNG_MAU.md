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

### Tám trường hợp cả 17 model chính cùng sai

Tất cả đều thuộc ngày 19. Bảng liệt kê trọn bộ đối chứng đúng để tránh kết luận một mẫu đã hỏng chỉ vì nhiều model cùng sai.

| Chuẩn | Truy vấn | Gallery | V4 | G | J3 | Đối chứng đúng |
|---|---|---|---|---|---|---|
|D1 P1 T1|D2|P|P|P|P|Corr RawCorr RawWaitShape features36|
|D1 P1 T1|D3|P|P|P|T|Corr D_no_A3 D_no_Gas RawCorr RawWaitShape Siam27 euclidean features36 only_rel|
|D1 P2 T1|P3|D|T|T|T|SVM_aug|
|D1 P3 T1|P4|D|D|D|D|SVM_aug Siam7 V1|
|D2 P2 T1|P3|T|D|D|T|SVM_aug|
|D2 P3 T1|P4|T|T|T|T|Corr SVM_aug Siam27 Siam7 V1|
|D3 P1 T1|P4|T|T|T|D|RawWaitScale SVM_aug|
|D3 P3 T1|P4|T|T|T|D|SVM_aug V1|

**Kiểm tra thiên lệch theo người.** Ngày 19, trên mọi bộ chuẩn hợp giờ, SVM_aug đúng Phúc 14/15, Dương 0/7, Tài 2/12. Với D2 P3 T1, nó gọi cả D3, P4 và T2 là Phúc. RawWaitShape đúng Dương 7/7 nhưng Tài 0/12. Không ghép các model theo người thật để tính điểm. Khi thử phương án mới cần kiểm tra số đúng riêng từng người và số lần cả ba cùng đúng.

## 5. Kết quả kiểm tra theo thứ tự đo của từng mẫu

Mỗi dòng là một lần đo thật. Cột 17 là số phương án chính đúng khi giữ chuẩn đầu. Sáu cột model sau là số đúng trên **tất cả bộ chuẩn có trước mẫu đó**. Dấu — nghĩa là chưa thể kiểm tra trực tiếp. Không lấy số phiếu giữa các model làm tiêu chuẩn loại mẫu.

### 04/12 · phiên 1c932472

| Lượt | Giờ | 17 | Gallery | V4 | Siam | G | E | J3 | A3 cuối WAIT → cuối E | Gas cuối E | Cos K1 |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
|D1|15:44:30|—|—|—|—|—|—|—|+7.12 → +8.34|-1.83|0.993|
|P1|15:52:42|—|—|—|—|—|—|—|+80.06 → +106.88|-7.80|0.995|
|T1|16:00:27|—|—|—|—|—|—|—|+22.31 → +33.56|-3.78|0.997|
|D2|16:11:02|12|1/1|1/1|0/1|1/1|1/1|1/1|+10.69 → +4.88|-1.46|0.995|
|P2|16:20:28|11|2/2|0/2|2/2|2/2|0/2|2/2|+44.44 → +48.38|-7.70|0.988|
|T2|16:27:46|11|2/4|2/4|0/4|0/4|1/4|0/4|+15.66 → +15.00|-1.61|0.958|
|T3|16:39:42|9|5/8|4/8|1/8|2/8|4/8|2/8|+24.00 → +20.81|-2.68|0.990|

**Các cách chọn đúng một truy vấn mỗi người có thể diễn ra theo thời gian.** Cột cuối liệt kê những lượt cũng đủ điều kiện sau khi đăng ký nhưng nằm ngoài bộ ba. Các model phụ chỉ hiển thị trong bảng tra HTML.

| Chuẩn | Truy vấn | Đúng 3/3 trong 17 phương án | Ngoài bộ ba |
|---|---|---|---|
|D1 P1 T1|D2 P2 T2|Gallery K1 K2_mix|T3|
|D1 P1 T1|D2 P2 T3|Gallery J3 K1 K2_mix K3_prior|T2|

### 18/12 · phiên ed12c153

| Lượt | Giờ | 17 | Gallery | V4 | Siam | G | E | J3 | A3 cuối WAIT → cuối E | Gas cuối E | Cos K1 |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
|D1|16:04:11|—|—|—|—|—|—|—|-6.28 → -20.81|+2.56|0.855|
|P1|16:12:34|—|—|—|—|—|—|—|+1.31 → -4.12|+1.21|0.929|
|P2|16:21:17|—|—|—|—|—|—|—|+5.53 → -3.38|+1.38|0.941|
|T1|16:28:42|—|—|—|—|—|—|—|+30.38 → +24.56|-1.48|0.974|
|D2|16:37:10|1|0/2|0/2|2/2|0/2|0/2|0/2|+4.22 → -2.06|-0.04|0.991|
|P3|16:47:46|2|0/4|0/4|2/4|0/4|0/4|3/4|+2.91 → +6.75|-1.01|0.986|
|T2|16:54:06|16|6/6|6/6|6/6|6/6|6/6|4/6|+21.09 → +12.84|-1.36|0.928|

**Các cách chọn đúng một truy vấn mỗi người có thể diễn ra theo thời gian.** Cột cuối liệt kê những lượt cũng đủ điều kiện sau khi đăng ký nhưng nằm ngoài bộ ba. Các model phụ chỉ hiển thị trong bảng tra HTML.

| Chuẩn | Truy vấn | Đúng 3/3 trong 17 phương án | Ngoài bộ ba |
|---|---|---|---|
|D1 P1 T1|D2 P3 T2|Siam|—|
|D1 P2 T1|D2 P3 T2|—|—|

### 19/12 · phiên 8ab7c99e

| Lượt | Giờ | 17 | Gallery | V4 | Siam | G | E | J3 | A3 cuối WAIT → cuối E | Gas cuối E | Cos K1 |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
|D1|20:47:11|—|—|—|—|—|—|—|+12.19 → +7.69|-0.43|0.986|
|P1|20:53:14|—|—|—|—|—|—|—|+18.66 → +35.16|-1.45|0.996|
|T1|21:00:23|—|—|—|—|—|—|—|+18.66 → +4.13|-0.91|0.983|
|D2|21:07:34|0|0/1|0/1|0/1|0/1|0/1|0/1|+24.00 → +27.75|-3.56|0.986|
|P2|21:14:39|6|1/2|2/2|2/2|2/2|1/2|0/2|+9.84 → -3.19|+1.05|0.983|
|P3|21:22:10|5|1/4|1/4|0/4|1/4|0/4|0/4|+24.47 → +7.78|+1.04|0.998|
|D3|21:31:20|0|4/6|3/6|0/6|3/6|3/6|0/6|+17.25 → +26.62|-5.21|0.959|
|P4|21:47:47|5|0/9|0/9|2/9|2/9|3/9|0/9|-8.72 → -1.31|-1.98|0.963|
|T2|21:55:33|15|12/12|12/12|8/12|11/12|9/12|1/12|+32.53 → +26.44|-0.72|0.854|

**Các cách chọn đúng một truy vấn mỗi người có thể diễn ra theo thời gian.** Cột cuối liệt kê những lượt cũng đủ điều kiện sau khi đăng ký nhưng nằm ngoài bộ ba. Các model phụ chỉ hiển thị trong bảng tra HTML.

| Chuẩn | Truy vấn | Đúng 3/3 trong 17 phương án | Ngoài bộ ba |
|---|---|---|---|
|D1 P1 T1|D2 P2 T2|—|P3 D3 P4|
|D1 P1 T1|D2 P3 T2|—|P2 D3 P4|
|D1 P1 T1|D2 P4 T2|—|P2 P3 D3|
|D1 P1 T1|D3 P2 T2|—|D2 P3 P4|
|D1 P1 T1|D3 P3 T2|—|D2 P2 P4|
|D1 P1 T1|D3 P4 T2|—|D2 P2 P3|
|D1 P2 T1|D3 P3 T2|—|P4|
|D1 P2 T1|D3 P4 T2|—|P3|
|D1 P3 T1|D3 P4 T2|—|—|
|D2 P1 T1|D3 P2 T2|Gallery V4 Proto Fusion E G K1 K2 K3_prior|P3 P4|
|D2 P1 T1|D3 P3 T2|—|P2 P4|
|D2 P1 T1|D3 P4 T2|—|P2 P3|
|D2 P2 T1|D3 P3 T2|—|P4|
|D2 P2 T1|D3 P4 T2|E G|P3|
|D2 P3 T1|D3 P4 T2|—|—|

## 6. Đủ từng model và từng ngày

Đầu = mẫu đầu của mỗi người cố định. Gần = chuẩn gần nhất đã đo xong trước **từng** truy vấn, giả định đã có nhãn thật. Trước = mọi bộ chuẩn hợp thời gian. Offline = mọi bộ chuẩn, gồm chuẩn tương lai. Cột 3/3 là số bộ ba hợp thời gian đúng toàn bộ. Lỗi liệt kê theo chuẩn đầu, ví dụ P2→T nghĩa là Phúc 2 bị gọi thành Tài. Cột đổi chuẩn ghi số đúng trước → sau trên các phép thay một mẫu. Cột đổi truy vấn giữ nguyên chuẩn và thay lượt cùng người từ sớm sang muộn.

**Phân loại từng lỗi hợp giờ.** Bốn số theo thứ tự **C / M / CM / ?**. C chỉ sửa được bằng đổi đúng một chuẩn đã đo trước đó trong cùng model. M chỉ sửa được bằng chuyển sang một trong 17 model chính với chuẩn giữ nguyên. CM có cả hai cách. ? là cả hai phép thử đều chưa sửa được. Tổng bốn số bằng số sai ở cột Trước. Đây là cách khoanh vùng để kiểm tra, chưa xác định nguyên nhân vật lý. Trong bảng HTML, mở Từng lượt để xem cụ thể chuẩn thay thế và từng model nhận đúng.

### 04/12 · 17 phép đổi chuẩn và 4 phép đổi truy vấn

| Model | Đầu | Gần | Trước | Offline | 3/3 | Đổi chuẩn | Đổi truy vấn | C / M / CM / ? | Lỗi với chuẩn đầu |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---|
|Gallery|4/4|2/4|10/15|34/48|2/2|14 → 7|2 → 4|0/0/5/0|—|
|V4|3/4|1/4|7/15|28/48|0/2|11 → 5|2 → 4|0/2/6/0|P2→T|
|Siam|1/4|2/4|3/15|11/48|0/2|1 → 4|0 → 0|0/9/3/0|D2→P T2→P T3→D|
|Proto|3/4|1/4|7/15|28/48|0/2|11 → 5|2 → 4|0/2/6/0|P2→T|
|Multi|2/4|0/4|5/15|11/48|0/2|7 → 4|2 → 1|0/3/7/0|D2→T T3→P|
|Near|2/4|2/4|7/15|16/48|0/2|6 → 7|4 → 0|0/5/3/0|D2→T T3→P|
|Fusion|1/4|0/4|4/15|26/48|0/2|6 → 4|2 → 2|0/5/6/0|D2→T P2→T T3→P|
|D|2/4|0/4|5/15|10/48|0/2|7 → 4|2 → 1|0/3/7/0|D2→T T3→P|
|E|3/4|1/4|6/15|30/48|0/2|10 → 4|1 → 4|0/3/6/0|P2→T|
|F|2/4|2/4|3/15|24/48|0/2|1 → 1|0 → 0|0/12/0/0|T2→P T3→D|
|G|2/4|2/4|5/15|29/48|0/2|4 → 4|0 → 2|0/6/4/0|T2→D T3→P|
|J3|3/4|2/4|5/15|26/48|1/2|6 → 2|0 → 2|0/6/4/0|T2→D|
|K1|4/4|2/4|11/15|35/48|2/2|15 → 9|2 → 4|0/0/4/0|—|
|K2|3/4|1/4|7/15|29/48|0/2|11 → 5|2 → 4|0/2/6/0|P2→T|
|K2_mix|4/4|2/4|10/15|31/48|2/2|14 → 8|1 → 4|0/1/4/0|—|
|K3|1/4|2/4|3/15|16/48|0/2|1 → 5|0 → 0|0/8/4/0|P2→D T2→D T3→D|
|K3_prior|3/4|3/4|9/15|35/48|1/2|10 → 10|0 → 2|0/4/2/0|T2→D|
|Amp|3/4|1/4|7/15|28/48|0/2|11 → 5|2 → 4|0/2/6/0|P2→T|
|Corr|1/4|1/4|6/15|14/48|0/2|7 → 7|4 → 0|0/5/4/0|D2→P P2→T T3→P|
|DTW|1/4|1/4|5/15|12/48|0/2|5 → 5|1 → 1|0/4/6/0|D2→P T2→P T3→P|
|D_base|2/4|0/4|5/15|11/48|0/2|7 → 4|2 → 1|0/3/7/0|D2→T T3→P|
|D_drift|2/4|1/4|7/15|14/48|0/2|8 → 7|4 → 1|0/3/5/0|D2→T T3→P|
|D_no_A0|2/4|1/4|5/15|10/48|0/2|5 → 4|2 → 0|0/5/5/0|D2→T T3→P|
|D_no_A1|1/4|0/4|4/15|8/48|0/2|6 → 4|2 → 1|0/5/6/0|D2→T P2→T T3→P|
|D_no_A2|1/4|0/4|5/15|10/48|0/2|8 → 5|2 → 1|0/4/6/0|D2→T P2→T T3→P|
|D_no_A3|1/4|0/4|4/15|12/48|0/2|5 → 4|1 → 1|0/4/7/0|D2→P T2→P T3→P|
|D_no_Gas|1/4|0/4|4/15|10/48|0/2|6 → 4|2 → 1|0/5/6/0|D2→T P2→T T3→P|
|D_weight|2/4|0/4|5/15|9/48|0/2|7 → 4|2 → 1|0/3/7/0|D2→T T3→P|
|E_drift|3/4|1/4|7/15|30/48|0/2|11 → 5|2 → 4|0/2/6/0|P2→T|
|E_weight|3/4|1/4|7/15|29/48|0/2|11 → 5|2 → 4|0/2/6/0|P2→T|
|F2|4/4|4/4|13/15|36/48|2/2|14 → 14|4 → 2|0/0/2/0|—|
|F_change|2/4|2/4|3/15|24/48|0/2|1 → 1|0 → 0|0/12/0/0|T2→P T3→D|
|F_exp|2/4|3/4|10/15|28/48|0/2|9 → 13|4 → 2|0/1/4/0|D2→T T3→P|
|F_wait|2/4|2/4|8/15|27/48|0/2|8 → 8|4 → 0|0/3/4/0|D2→T T3→P|
|G_dot|2/4|2/4|3/15|26/48|0/2|1 → 1|0 → 0|0/12/0/0|T2→D T3→P|
|LR36|2/4|2/4|7/15|21/48|0/2|7 → 7|0 → 1|0/4/4/0|T2→D T3→D|
|NN36|3/4|2/4|8/15|27/48|1/2|10 → 7|0 → 2|0/4/3/0|T2→D|
|RH|3/4|2/4|5/15|24/48|1/2|4 → 2|2 → 0|0/8/2/0|T3→D|
|RawChannel|1/4|1/4|5/15|19/48|0/2|5 → 5|1 → 1|0/4/6/0|D2→P T2→P T3→P|
|RawCorr|2/4|1/4|8/15|20/48|0/2|12 → 8|4 → 2|0/3/4/0|D2→P P2→T|
|RawDTW|2/4|1/4|4/15|10/48|0/2|4 → 3|0 → 0|0/6/5/0|T2→P T3→D|
|RawNear|1/4|1/4|5/15|19/48|0/2|5 → 5|1 → 1|0/4/6/0|D2→T T2→P T3→P|
|RawNorm|2/4|4/4|6/15|30/48|0/2|2 → 7|2 → 0|0/4/5/0|T2→P T3→P|
|RawScale|4/4|3/4|11/15|41/48|2/2|13 → 11|2 → 2|0/0/4/0|—|
|RawShape|2/4|1/4|2/15|6/48|0/2|1 → 0|0 → 0|0/12/1/0|T2→D T3→D|
|RawWaitScale|4/4|3/4|11/15|41/48|2/2|13 → 11|2 → 2|0/0/4/0|—|
|RawWaitShape|1/4|1/4|4/15|20/48|0/2|4 → 4|0 → 0|0/7/4/0|D2→P T2→P T3→P|
|SVM|3/4|2/4|8/15|27/48|1/2|10 → 7|0 → 2|0/4/3/0|T2→D|
|SVM_aug|3/4|1/4|10/15|24/48|0/2|15 → 9|3 → 3|0/2/3/0|P2→T|
|Shape|2/4|2/4|4/15|8/48|0/2|2 → 3|0 → 0|0/8/3/0|T2→P T3→P|
|Siam17|1/4|2/4|3/15|17/48|0/2|1 → 3|2 → 0|0/10/2/0|P2→T T2→P T3→D|
|Siam27|2/4|2/4|3/15|17/48|0/2|1 → 1|0 → 0|0/12/0/0|T2→P T3→D|
|Siam7|1/4|3/4|5/15|12/48|0/2|2 → 8|1 → 1|0/4/6/0|D2→T T2→P T3→D|
|Slope|1/4|1/4|6/15|10/48|0/2|7 → 7|4 → 2|0/5/4/0|D2→T P2→D T3→P|
|TemplateCos|1/4|1/4|5/15|14/48|0/2|5 → 5|1 → 1|0/4/6/0|D2→P T2→P T3→P|
|TemplateSVM|1/4|1/4|5/15|14/48|0/2|5 → 5|1 → 1|0/4/6/0|D2→P T2→P T3→P|
|Time|3/4|1/4|7/15|28/48|0/2|11 → 5|2 → 4|0/2/6/0|P2→T|
|V1|2/4|2/4|3/15|26/48|0/2|1 → 1|0 → 0|0/12/0/0|T2→P T3→D|
|V3|1/4|2/4|3/15|16/48|0/2|1 → 5|0 → 0|0/8/4/0|P2→D T2→D T3→D|
|audit_scale|3/4|2/4|5/15|32/48|1/2|6 → 2|0 → 2|0/6/4/0|T2→D|
|drop_amp|2/4|1/4|4/15|22/48|0/2|6 → 2|0 → 2|0/7/4/0|D2→T T2→D|
|drop_kin|4/4|3/4|11/15|38/48|2/2|13 → 11|2 → 2|0/0/4/0|—|
|drop_rel|3/4|2/4|5/15|32/48|1/2|6 → 2|0 → 2|0/6/4/0|T2→D|
|drop_time|3/4|2/4|5/15|24/48|1/2|6 → 2|0 → 2|0/6/4/0|T2→D|
|euclidean|1/4|1/4|4/15|16/48|0/2|6 → 4|2 → 2|0/5/6/0|D2→T P2→D T2→D|
|features36|2/4|2/4|3/15|20/48|0/2|1 → 1|0 → 0|0/12/0/0|T2→D T3→D|
|fixed|4/4|2/4|11/15|36/48|2/2|15 → 9|2 → 4|0/0/4/0|—|
|global|3/4|2/4|5/15|26/48|1/2|6 → 2|0 → 2|0/6/4/0|T2→D|
|median_only|4/4|2/4|11/15|35/48|2/2|15 → 9|2 → 4|0/0/4/0|—|
|no_adapt|3/4|2/4|5/15|26/48|1/2|6 → 2|0 → 2|0/6/4/0|T2→D|
|no_repeat|3/4|2/4|5/15|26/48|1/2|6 → 2|0 → 2|0/6/4/0|T2→D|
|only_amp|3/4|3/4|9/15|36/48|1/2|10 → 10|0 → 2|0/4/2/0|T2→D|
|only_kin|1/4|1/4|3/15|20/48|0/2|3 → 2|0 → 1|0/9/3/0|D2→T T2→D T3→P|
|only_rel|1/4|1/4|7/15|16/48|0/2|9 → 10|2 → 1|0/3/5/0|D2→P P2→T T3→P|
|only_time|4/4|3/4|11/15|42/48|2/2|13 → 11|2 → 2|0/0/4/0|—|
|sensor_0|2/4|2/4|3/15|30/48|0/2|1 → 1|0 → 0|0/12/0/0|T2→D T3→D|
|sensor_1|2/4|3/4|7/15|34/48|0/2|5 → 9|0 → 0|0/4/4/0|T2→D T3→D|
|sensor_2|3/4|1/4|6/15|28/48|0/2|9 → 3|2 → 2|0/3/6/0|D2→T|
|sensor_3|2/4|1/4|4/15|22/48|0/2|6 → 2|0 → 2|0/7/4/0|D2→T T2→D|
|sensor_4|3/4|2/4|5/15|22/48|1/2|6 → 2|0 → 2|0/6/4/0|T2→D|
|uniform|3/4|2/4|5/15|26/48|1/2|6 → 2|0 → 2|0/6/4/0|T2→D|
|v4_only|2/4|1/4|5/15|26/48|0/2|6 → 4|2 → 2|0/4/6/0|P2→T T3→P|

### 18/12 · 14 phép đổi chuẩn và 0 phép đổi truy vấn

| Model | Đầu | Gần | Trước | Offline | 3/3 | Đổi chuẩn | Đổi truy vấn | C / M / CM / ? | Lỗi với chuẩn đầu |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---|
|Gallery|1/3|1/3|6/12|20/48|0/2|9 → 9|—|0/6/0/0|D2→T P3→T|
|V4|1/3|1/3|6/12|24/48|0/2|9 → 9|—|0/6/0/0|D2→T P3→T|
|Siam|3/3|2/3|10/12|28/48|1/2|13 → 11|—|0/0/2/0|—|
|Proto|1/3|1/3|6/12|22/48|0/2|9 → 9|—|0/6/0/0|D2→T P3→T|
|Multi|1/3|1/3|6/12|12/48|0/2|9 → 9|—|0/6/0/0|D2→T P3→T|
|Near|0/3|1/3|4/12|11/48|0/2|4 → 8|—|0/6/2/0|D2→T P3→T T2→P|
|Fusion|1/3|1/3|6/12|20/48|0/2|9 → 9|—|0/6/0/0|D2→T P3→T|
|D|1/3|1/3|6/12|12/48|0/2|9 → 9|—|0/6/0/0|D2→T P3→T|
|E|1/3|1/3|6/12|26/48|0/2|9 → 9|—|0/6/0/0|D2→T P3→T|
|F|1/3|1/3|6/12|22/48|0/2|9 → 9|—|0/6/0/0|D2→T P3→T|
|G|1/3|1/3|6/12|23/48|0/2|9 → 9|—|0/6/0/0|D2→T P3→T|
|J3|2/3|1/3|7/12|27/48|0/2|11 → 7|—|0/2/3/0|D2→T|
|K1|1/3|1/3|6/12|20/48|0/2|9 → 9|—|0/6/0/0|D2→T P3→T|
|K2|1/3|1/3|6/12|23/48|0/2|9 → 9|—|0/6/0/0|D2→P P3→T|
|K2_mix|1/3|1/3|6/12|23/48|0/2|9 → 9|—|0/6/0/0|D2→T P3→T|
|K3|1/3|1/3|5/12|24/48|0/2|7 → 6|—|0/2/5/0|D2→T P3→T|
|K3_prior|1/3|0/3|3/12|22/48|0/2|6 → 3|—|0/6/3/0|D2→T P3→T|
|Amp|1/3|1/3|6/12|24/48|0/2|9 → 9|—|0/6/0/0|D2→T P3→T|
|Corr|1/3|0/3|4/12|14/48|0/2|8 → 4|—|0/6/2/0|D2→P P3→T|
|DTW|1/3|1/3|6/12|20/48|0/2|9 → 9|—|0/6/0/0|D2→T P3→T|
|D_base|1/3|1/3|6/12|12/48|0/2|9 → 9|—|0/6/0/0|D2→T P3→T|
|D_drift|1/3|1/3|6/12|12/48|0/2|9 → 9|—|0/6/0/0|D2→T P3→T|
|D_no_A0|1/3|1/3|6/12|14/48|0/2|9 → 9|—|0/6/0/0|D2→T P3→T|
|D_no_A1|1/3|1/3|6/12|14/48|0/2|9 → 9|—|0/6/0/0|D2→T P3→T|
|D_no_A2|1/3|0/3|4/12|10/48|0/2|8 → 4|—|0/6/2/0|D2→T P3→T|
|D_no_A3|1/3|1/3|6/12|10/48|0/2|9 → 9|—|0/6/0/0|D2→T P3→T|
|D_no_Gas|1/3|1/3|6/12|12/48|0/2|9 → 9|—|0/6/0/0|D2→T P3→T|
|D_weight|1/3|1/3|6/12|12/48|0/2|9 → 9|—|0/6/0/0|D2→T P3→T|
|E_drift|1/3|1/3|6/12|24/48|0/2|9 → 9|—|0/6/0/0|D2→T P3→T|
|E_weight|1/3|1/3|6/12|26/48|0/2|9 → 9|—|0/6/0/0|D2→T P3→T|
|F2|1/3|0/3|2/12|20/48|0/2|5 → 1|—|0/7/3/0|D2→T P3→T|
|F_change|0/3|1/3|2/12|16/48|0/2|1 → 5|—|0/6/4/0|D2→T P3→T T2→P|
|F_exp|1/3|1/3|6/12|22/48|0/2|9 → 9|—|0/6/0/0|D2→T P3→T|
|F_wait|2/3|2/3|9/12|26/48|0/2|11 → 12|—|0/0/3/0|P3→T|
|G_dot|1/3|1/3|6/12|23/48|0/2|9 → 9|—|0/6/0/0|D2→T P3→T|
|LR36|1/3|1/3|7/12|32/48|0/2|10 → 10|—|0/3/2/0|D2→T P3→T|
|NN36|1/3|1/3|7/12|31/48|0/2|10 → 10|—|0/3/2/0|D2→T P3→T|
|RH|2/3|1/3|7/12|29/48|0/2|11 → 7|—|0/2/3/0|D2→T|
|RawChannel|1/3|1/3|6/12|16/48|0/2|9 → 9|—|0/6/0/0|D2→T P3→T|
|RawCorr|2/3|1/3|8/12|26/48|0/2|12 → 10|—|0/2/2/0|D2→P|
|RawDTW|0/3|1/3|4/12|10/48|0/2|4 → 8|—|0/6/2/0|D2→T P3→T T2→P|
|RawNear|0/3|1/3|2/12|13/48|0/2|1 → 5|—|0/6/4/0|D2→T P3→T T2→P|
|RawNorm|1/3|1/3|6/12|20/48|0/2|9 → 9|—|0/6/0/0|D2→T P3→T|
|RawScale|1/3|1/3|7/12|26/48|0/2|10 → 10|—|0/3/2/0|D2→T P3→T|
|RawShape|1/3|1/3|5/12|11/48|0/2|5 → 8|—|0/4/3/0|P3→T T2→P|
|RawWaitScale|1/3|1/3|7/12|26/48|0/2|10 → 10|—|0/3/2/0|D2→T P3→T|
|RawWaitShape|1/3|1/3|6/12|16/48|0/2|9 → 9|—|0/6/0/0|D2→T P3→T|
|SVM|1/3|1/3|7/12|31/48|0/2|10 → 10|—|0/3/2/0|D2→T P3→T|
|SVM_aug|1/3|1/3|6/12|22/48|0/2|8 → 9|—|0/3/3/0|D2→T P3→T|
|Shape|1/3|1/3|6/12|12/48|0/2|9 → 9|—|0/6/0/0|D2→T P3→T|
|Siam17|3/3|3/3|12/12|30/48|2/2|14 → 14|—|0/0/0/0|—|
|Siam27|3/3|2/3|9/12|23/48|1/2|12 → 10|—|0/1/2/0|—|
|Siam7|2/3|2/3|9/12|24/48|0/2|12 → 11|—|0/0/3/0|D2→P|
|Slope|0/3|1/3|4/12|11/48|0/2|4 → 8|—|0/6/2/0|D2→T P3→T T2→P|
|TemplateCos|1/3|1/3|6/12|16/48|0/2|9 → 9|—|0/6/0/0|D2→T P3→T|
|TemplateSVM|1/3|1/3|6/12|16/48|0/2|9 → 9|—|0/6/0/0|D2→T P3→T|
|Time|1/3|1/3|6/12|22/48|0/2|9 → 9|—|0/6/0/0|D2→T P3→T|
|V1|1/3|1/3|6/12|24/48|0/2|9 → 9|—|0/6/0/0|D2→T P3→T|
|V3|1/3|1/3|5/12|24/48|0/2|7 → 6|—|0/2/5/0|D2→T P3→T|
|audit_scale|2/3|1/3|7/12|27/48|0/2|11 → 7|—|0/2/3/0|D2→T|
|drop_amp|2/3|1/3|8/12|28/48|0/2|12 → 8|—|0/2/2/0|D2→T|
|drop_kin|2/3|0/3|4/12|24/48|0/2|8 → 2|—|0/3/5/0|D2→P|
|drop_rel|2/3|1/3|6/12|28/48|0/2|9 → 5|—|0/3/3/0|D2→T|
|drop_time|2/3|1/3|8/12|30/48|0/2|12 → 8|—|0/2/2/0|D2→T|
|euclidean|2/3|1/3|8/12|30/48|0/2|12 → 8|—|0/2/2/0|D2→T|
|features36|0/3|1/3|2/12|13/48|0/2|1 → 5|—|0/6/4/0|D2→T P3→T T2→P|
|fixed|1/3|1/3|6/12|20/48|0/2|9 → 9|—|0/6/0/0|D2→T P3→T|
|global|2/3|1/3|7/12|29/48|0/2|10 → 7|—|0/2/3/0|D2→T|
|median_only|1/3|1/3|6/12|20/48|0/2|9 → 9|—|0/6/0/0|D2→T P3→T|
|no_adapt|2/3|1/3|7/12|27/48|0/2|11 → 7|—|0/2/3/0|D2→T|
|no_repeat|2/3|1/3|7/12|27/48|0/2|11 → 7|—|0/2/3/0|D2→T|
|only_amp|2/3|0/3|4/12|24/48|0/2|8 → 2|—|0/3/5/0|D2→T|
|only_kin|1/3|2/3|8/12|30/48|0/2|8 → 12|—|0/2/2/0|D2→T T2→P|
|only_rel|1/3|0/3|4/12|22/48|0/2|8 → 4|—|0/6/2/0|D2→T P3→T|
|only_time|2/3|0/3|4/12|22/48|0/2|8 → 2|—|0/3/5/0|D2→P|
|sensor_0|2/3|1/3|7/12|27/48|0/2|11 → 7|—|0/2/3/0|D2→P|
|sensor_1|2/3|1/3|7/12|27/48|0/2|11 → 7|—|0/2/3/0|D2→T|
|sensor_2|2/3|1/3|7/12|29/48|0/2|11 → 7|—|0/2/3/0|D2→P|
|sensor_3|2/3|0/3|4/12|24/48|0/2|8 → 2|—|0/3/5/0|D2→T|
|sensor_4|2/3|1/3|8/12|30/48|0/2|12 → 8|—|0/2/2/0|D2→P|
|uniform|2/3|1/3|5/12|25/48|0/2|8 → 4|—|0/3/4/0|D2→T|
|v4_only|1/3|1/3|6/12|24/48|0/2|9 → 9|—|0/6/0/0|D2→T P3→T|

### 19/12 · 62 phép đổi chuẩn và 9 phép đổi truy vấn

| Model | Đầu | Gần | Trước | Offline | 3/3 | Đổi chuẩn | Đổi truy vấn | C / M / CM / ? | Lỗi với chuẩn đầu |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---|
|Gallery|2/6|3/6|18/34|60/144|1/15|37 → 38|3 → 1|2/5/3/6|D2→P P2→D D3→P P4→D|
|V4|3/6|3/6|18/34|65/144|1/15|36 → 37|5 → 1|2/5/3/6|D2→P D3→P P4→D|
|Siam|2/6|1/6|12/34|30/144|0/15|30 → 20|4 → 2|2/7/7/6|D2→P P3→T D3→T P4→T|
|Proto|2/6|3/6|17/34|63/144|1/15|34 → 37|4 → 0|1/7/2/7|D2→P P3→T D3→P P4→D|
|Multi|2/6|2/6|13/34|39/144|0/15|29 → 24|0 → 4|4/6/7/4|D2→P P2→D P3→T D3→P|
|Near|1/6|2/6|10/34|37/144|0/15|18 → 20|0 → 3|3/6/10/5|D2→P P2→D P3→D D3→P T2→D|
|Fusion|2/6|3/6|14/34|53/144|1/15|28 → 28|4 → 0|1/7/5/7|D2→P P3→T D3→P P4→D|
|D|2/6|2/6|12/34|37/144|0/15|26 → 23|0 → 2|3/7/7/5|D2→P P2→D P3→T D3→P|
|E|1/6|3/6|16/34|59/144|2/15|33 → 34|2 → 2|5/2/8/3|D2→P P2→D P3→T D3→P P4→D|
|F|2/6|2/6|12/34|28/144|0/15|29 → 26|0 → 2|2/6/8/6|D2→P P2→T P3→T D3→P|
|G|3/6|3/6|19/34|64/144|2/15|38 → 38|5 → 3|4/0/7/4|D2→P D3→P P4→D|
|J3|0/6|0/6|1/34|14/144|0/15|4 → 1|0 → 0|0/20/5/8|D2→P P2→D P3→T D3→T P4→D T2→P|
|K1|2/6|3/6|18/34|61/144|1/15|37 → 38|3 → 1|2/5/3/6|D2→P P2→D D3→P P4→D|
|K2|2/6|3/6|17/34|69/144|1/15|34 → 35|4 → 0|1/7/2/7|D2→P P3→T D3→P P4→D|
|K2_mix|1/6|3/6|17/34|59/144|0/15|34 → 38|3 → 1|2/5/4/6|D2→P P2→D P3→T D3→P P4→D|
|K3|3/6|1/6|17/34|61/144|0/15|41 → 34|2 → 6|5/4/5/3|D2→T P2→D D3→P|
|K3_prior|1/6|3/6|16/34|56/144|1/15|33 → 37|2 → 0|1/7/3/7|D2→T P2→D P3→T D3→P P4→D|
|Amp|3/6|3/6|18/34|65/144|1/15|36 → 37|5 → 1|2/5/3/6|D2→P D3→P P4→D|
|Corr|3/6|2/6|12/34|43/144|0/15|23 → 24|1 → 2|2/6/11/3|P2→D P3→D P4→D|
|DTW|2/6|1/6|9/34|35/144|0/15|24 → 13|0 → 4|4/5/12/4|D2→P P2→D P3→T D3→P|
|D_base|2/6|2/6|13/34|39/144|0/15|29 → 24|0 → 4|4/6/7/4|D2→P P2→D P3→T D3→P|
|D_drift|2/6|2/6|13/34|41/144|0/15|29 → 24|0 → 4|4/6/7/4|D2→P P2→D P3→T D3→P|
|D_no_A0|2/6|2/6|15/34|46/144|0/15|35 → 30|0 → 4|4/5/6/4|D2→P P2→D P3→D D3→P|
|D_no_A1|1/6|1/6|7/34|35/144|0/15|12 → 12|0 → 2|3/12/7/5|D2→P P2→D P3→T D3→P T2→D|
|D_no_A2|1/6|1/6|6/34|32/144|0/15|10 → 9|0 → 2|3/18/2/5|D2→P P2→D P3→D D3→P T2→D|
|D_no_A3|2/6|1/6|10/34|36/144|0/15|23 → 15|0 → 1|0/11/6/7|D2→P P2→D P3→T P4→T|
|D_no_Gas|2/6|1/6|9/34|46/144|0/15|19 → 11|0 → 6|3/16/2/4|D2→P P2→D P3→T T2→D|
|D_weight|2/6|2/6|12/34|38/144|0/15|26 → 23|0 → 2|3/7/7/5|D2→P P2→D P3→T D3→P|
|E_drift|2/6|3/6|17/34|60/144|1/15|34 → 37|4 → 0|1/7/2/7|D2→P P3→T D3→P P4→D|
|E_weight|1/6|3/6|19/34|63/144|2/15|39 → 43|2 → 2|5/2/5/3|D2→P P2→D P3→T D3→P P4→D|
|F2|0/6|1/6|3/34|34/144|0/15|3 → 6|0 → 0|1/21/2/7|D2→T P2→D P3→D D3→T P4→T T2→D|
|F_change|1/6|2/6|9/34|24/144|0/15|18 → 19|0 → 3|3/6/11/5|D2→P P2→T P3→D D3→P T2→D|
|F_exp|1/6|1/6|6/34|25/144|0/15|14 → 10|0 → 0|1/11/9/7|D2→P P2→D P3→T D3→P P4→D|
|F_wait|1/6|1/6|6/34|33/144|0/15|14 → 10|0 → 0|1/11/9/7|D2→T P2→T P3→T D3→T P4→D|
|G_dot|3/6|3/6|20/34|64/144|2/15|39 → 41|5 → 3|6/0/6/2|D2→P D3→P P4→D|
|LR36|2/6|1/6|9/34|35/144|0/15|22 → 14|1 → 2|5/5/12/3|D2→T P2→D D3→T P4→D|
|NN36|2/6|1/6|10/34|39/144|0/15|23 → 16|1 → 2|5/4/12/3|D2→T P2→D D3→T P4→D|
|RH|0/6|1/6|2/34|19/144|0/15|4 → 2|2 → 0|0/18/6/8|D2→T P2→D P3→T D3→T P4→D T2→P|
|RawChannel|2/6|2/6|9/34|42/144|0/15|18 → 13|4 → 0|1/7/10/7|D2→T P3→T D3→T P4→T|
|RawCorr|2/6|2/6|7/34|37/144|0/15|11 → 14|1 → 2|1/8/13/5|P2→D P3→D P4→D T2→D|
|RawDTW|1/6|2/6|10/34|38/144|0/15|20 → 23|0 → 2|3/7/9/5|D2→P P2→D P3→T D3→P T2→D|
|RawNear|1/6|2/6|11/34|33/144|0/15|22 → 22|0 → 2|3/7/8/5|D2→P P2→D P3→D D3→P T2→D|
|RawNorm|1/6|2/6|9/34|47/144|0/15|18 → 15|2 → 1|4/5/12/4|D2→T P2→D P3→T D3→T P4→T|
|RawScale|2/6|2/6|11/34|45/144|0/15|22 → 17|3 → 3|6/2/13/2|D2→T P2→D D3→T P4→D|
|RawShape|1/6|2/6|10/34|40/144|0/15|20 → 23|0 → 2|3/7/9/5|D2→P P2→D P3→T D3→P T2→D|
|RawWaitScale|1/6|2/6|10/34|47/144|0/15|19 → 18|2 → 1|3/4/13/4|D2→T P2→D P3→T D3→T P4→D|
|RawWaitShape|3/6|2/6|9/34|55/144|0/15|16 → 10|1 → 5|3/17/2/3|P2→T P3→T T2→D|
|SVM|2/6|1/6|10/34|39/144|0/15|23 → 16|1 → 2|5/4/12/3|D2→T P2→D D3→T P4→D|
|SVM_aug|3/6|3/6|16/34|44/144|0/15|25 → 27|8 → 8|0/8/8/2|D2→P D3→P T2→P|
|Shape|2/6|1/6|11/34|34/144|1/15|29 → 18|0 → 4|4/6/9/4|D2→P P2→D P3→T D3→P|
|Siam17|2/6|0/6|10/34|25/144|0/15|25 → 17|2 → 4|4/8/8/4|D2→P P2→T D3→T P4→T|
|Siam27|2/6|1/6|9/34|29/144|0/15|16 → 14|4 → 1|2/7/12/4|D2→T P3→T P4→D T2→D|
|Siam7|1/6|0/6|6/34|24/144|0/15|17 → 9|0 → 2|1/12/10/5|D2→P P2→T P3→T D3→T P4→T|
|Slope|2/6|2/6|8/34|42/144|0/15|11 → 10|4 → 2|3/16/2/5|D2→P P3→T D3→P T2→P|
|TemplateCos|2/6|1/6|9/34|36/144|0/15|24 → 13|0 → 4|4/5/12/4|D2→P P2→D P3→T D3→P|
|TemplateSVM|2/6|1/6|9/34|36/144|0/15|24 → 13|0 → 4|4/5/12/4|D2→P P2→D P3→T D3→P|
|Time|2/6|3/6|17/34|63/144|1/15|34 → 37|4 → 0|1/7/2/7|D2→P P3→T D3→P P4→D|
|V1|0/6|1/6|6/34|43/144|0/15|9 → 15|0 → 2|1/21/2/4|D2→P P2→D P3→D D3→T P4→D T2→D|
|V3|3/6|1/6|17/34|61/144|0/15|41 → 34|2 → 6|5/4/5/3|D2→T P2→D D3→P|
|audit_scale|0/6|0/6|2/34|27/144|0/15|6 → 4|0 → 0|0/18/6/8|D2→P P2→D P3→T D3→T P4→D T2→P|
|drop_amp|1/6|0/6|2/34|15/144|0/15|9 → 1|0 → 0|0/18/6/8|D2→T P2→D P3→T D3→T P4→D|
|drop_kin|0/6|0/6|1/34|14/144|0/15|4 → 1|0 → 0|0/20/5/8|D2→P P2→D P3→T D3→T P4→D T2→P|
|drop_rel|0/6|0/6|2/34|29/144|0/15|6 → 4|0 → 0|0/18/6/8|D2→P P2→D P3→T D3→P P4→T T2→P|
|drop_time|1/6|0/6|2/34|15/144|0/15|9 → 1|0 → 0|0/18/6/8|D2→T P2→D P3→T D3→T P4→D|
|euclidean|1/6|0/6|6/34|21/144|0/15|14 → 9|0 → 2|1/9/12/6|D2→T P2→D P3→T P4→D T2→D|
|features36|2/6|3/6|13/34|36/144|0/15|22 → 26|1 → 1|0/10/5/6|P2→T P3→D P4→D T2→D|
|fixed|2/6|3/6|18/34|60/144|1/15|37 → 38|3 → 1|2/5/3/6|D2→P P2→D D3→P P4→D|
|global|1/6|0/6|2/34|16/144|0/15|9 → 1|0 → 0|0/18/6/8|D2→P P2→D P3→T D3→T P4→D|
|median_only|2/6|3/6|18/34|63/144|1/15|37 → 38|3 → 1|2/5/3/6|D2→P P2→D D3→P P4→D|
|no_adapt|1/6|0/6|2/34|15/144|0/15|9 → 1|0 → 0|0/18/6/8|D2→P P2→D P3→T D3→T P4→D|
|no_repeat|1/6|0/6|2/34|15/144|0/15|9 → 1|0 → 0|0/18/6/8|D2→P P2→D P3→T D3→T P4→D|
|only_amp|0/6|1/6|5/34|34/144|0/15|9 → 10|0 → 0|1/13/8/7|D2→P P2→D P3→T D3→P P4→D T2→P|
|only_kin|1/6|1/6|9/34|30/144|0/15|24 → 21|0 → 0|0/14/3/8|D2→T P2→D P3→D D3→P P4→T|
|only_rel|2/6|0/6|6/34|21/144|0/15|18 → 6|0 → 1|0/11/10/7|D2→T P2→D P3→T P4→D|
|only_time|0/6|1/6|7/34|36/144|0/15|13 → 15|0 → 2|4/8/11/4|D2→P P2→D P3→T D3→P P4→D T2→P|
|sensor_0|1/6|1/6|6/34|30/144|0/15|16 → 14|0 → 0|0/15/5/8|D2→P P2→D P3→T D3→P P4→D|
|sensor_1|0/6|0/6|1/34|15/144|0/15|4 → 1|0 → 0|0/20/5/8|D2→T P2→D P3→T D3→T P4→T T2→P|
|sensor_2|0/6|1/6|5/34|29/144|0/15|9 → 10|0 → 0|1/13/8/7|D2→P P2→D P3→D D3→T P4→D T2→P|
|sensor_3|1/6|1/6|3/34|19/144|0/15|9 → 2|2 → 0|0/16/7/8|D2→T P2→D P3→T D3→T P4→D|
|sensor_4|0/6|0/6|3/34|17/144|0/15|9 → 4|0 → 2|2/15/8/6|D2→P P2→D P3→T D3→T P4→D T2→P|
|uniform|1/6|0/6|2/34|15/144|0/15|9 → 1|0 → 0|0/18/6/8|D2→T P2→D P3→T D3→T P4→D|
|v4_only|3/6|3/6|18/34|69/144|1/15|36 → 37|5 → 1|2/5/3/6|D2→P D3→P P4→D|

## 7. Phạm vi và tái lập

17 cấu hình chính là Gallery, V4, Siam, Proto, Multi, Near, Fusion, D–G, J3, K1, K2, K2_mix, K3 và K3_prior. Các hàng khác là đối chứng, nhánh thành phần, seed riêng hoặc phép tắt thành phần, có chung dữ liệu và kiến trúc. 82 cấu hình không phải 82 nguồn bằng chứng độc lập. Một số model đã học trên lịch sử, riêng bộ chuẩn luôn trong cùng phiên. Không kiểm tra người lạ hoặc quy trình khác số người.

9 phép đo khoảng cách tính mới từ raw gồm RawScale = Giữ biên độ sau trừ nền, RawNear = Nền sát exposure, RawNorm = Chuẩn biên độ chung, RawChannel = Chuẩn từng kênh, RawShape = Chỉ hình dạng, RawDTW = Hình dạng + DTW, RawCorr = Tương quan giữa kênh, RawWaitShape = Hình dạng cả đoạn chờ, RawWaitScale = Giữ biên độ cả đoạn chờ. 73 cấu hình khác dùng nhãn dự đoán đã lưu, đối chiếu UUID, hash raw, metadata, thứ tự và các model giao nhau. Các tệp cũ chỉ lưu tên lượt được ghép theo ngày, chuẩn, mẫu, nhãn thật và giờ khi có. Không huấn luyện lại. Mọi tập con được ghép từ các quyết định độc lập, không chạy lại theo hoán vị thứ tự truy vấn.

Nguồn cục bộ gồm runtime/shape_dec, runtime/oneshot_j3/20261220_061823_976193 và runtime/oneshot_k1/20261220_064058_176615. Tệp HTML đã nhúng dữ liệu cần thiết, có thể mở offline. Các tệp JSON để kiểm tra thêm chỉ nằm trên máy chạy.

[Dự đoán từng mẫu](../runtime/session_sweep/cases.json) · [Tổ hợp, cặp so sánh](../runtime/session_sweep/comparisons.json) · [1.872 tập con](../runtime/session_sweep/subsets.json) · [Mã kiểm tra](../experiments/session_sweep/build.py)

```powershell
$ml = (Get-Content configs/paths.local.json -Raw | ConvertFrom-Json).web_model_python
& $ml -B -X utf8 experiments/session_sweep/build.py
& $ml -B -X utf8 experiments/session_sweep/report.py
```

Kiểm tra logic bảy thẻ của bảng HTML bằng Node.js với DOM mô phỏng. Lệnh chạy là `node.exe experiments/session_sweep/check.cjs`.
