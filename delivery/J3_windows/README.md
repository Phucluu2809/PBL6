# J3 only_time · Chia nhỏ 120 giây tiếp xúc

**Giữ 6 đoạn × 20 giây cho demo hiện tại.** Không bản nào vượt 8/10 khi L2 chọn chuẩn. Với chuẩn đầu, cả 14 bản cho đúng cùng 13 nhãn, trong đó 6 nhãn đúng. Bản 11 đoạn gần nhất về số đoạn mà vẫn giữ 8/10. Bản 30 đoạn giữ 8/10 và 22/61 như bản gốc nhưng thay đổi một số dự đoán.

## 1. Đối chiếu trên cùng lượt đo

Chọn tên số đoạn để mở gói riêng. Từng ngày là một phiên độc lập với D = Dương, P = Phúc và T = Tài. Chữ số sau tên chỉ thứ tự đo của người đó trong phiên. Dùng đúng ba chuẩn, một mẫu mỗi người. L2 chỉ chọn từ nhóm đăng ký đã biết nhãn.

|Đoạn / ZIP|Giây mỗi đoạn|Đặc trưng|04 L2|18 L2|19 L2|L2 đủ|L2 cuối|Hợp giờ|Offline|
|---|---|---|---|---|---|---|---|---|---|
|[6](J3_time_006.zip)|20|30|4/4|2/3|2/3|8/10|7/9|22/61|100/240|
|[7](J3_time_007.zip)|17–18|35|4/4|2/3|1/3|7/10|6/9|18/61|98/240|
|[8](J3_time_008.zip)|15|40|4/4|2/3|1/3|7/10|6/9|19/61|95/240|
|[9](J3_time_009.zip)|13–14|45|4/4|2/3|0/3|6/10|5/9|17/61|95/240|
|[10](J3_time_010.zip)|12|50|4/4|2/3|1/3|7/10|6/9|18/61|93/240|
|[11](J3_time_011.zip)|10–11|55|4/4|2/3|2/3|8/10|7/9|21/61|99/240|
|[12](J3_time_012.zip)|10|60|4/4|2/3|0/3|6/10|5/9|17/61|92/240|
|[15](J3_time_015.zip)|8|75|4/4|2/3|2/3|8/10|7/9|20/61|95/240|
|[20](J3_time_020.zip)|6|100|4/4|2/3|1/3|7/10|6/9|19/61|97/240|
|[24](J3_time_024.zip)|5|120|4/4|2/3|1/3|7/10|6/9|19/61|100/240|
|[30](J3_time_030.zip)|4|150|4/4|2/3|2/3|8/10|7/9|22/61|100/240|
|[40](J3_time_040.zip)|3|200|4/4|2/3|2/3|8/10|7/9|21/61|98/240|
|[60](J3_time_060.zip)|2|300|4/4|2/3|2/3|8/10|7/9|21/61|94/240|
|[120](J3_time_120.zip)|1|600|4/4|2/3|1/3|7/10|6/9|22/61|96/240|

L2 đủ chấm mọi lượt còn lại sau khi khóa đăng ký. L2 cuối chỉ giữ lượt cuối mỗi người mỗi ngày. Hợp giờ gồm mọi cách thay chuẩn mà cả ba chuẩn đều đo xong trước truy vấn. Offline gồm cả chuẩn đo sau. 240 trường hợp lặp trên 23 mẫu thật, không dùng số này làm số mẫu độc lập.

|Phiên|Ứng viên L2|Chuẩn đã chọn|Các lượt chấm sau khóa|Chuẩn đầu, đủ lượt|L2 bản 6 đoạn|
|---|---|---|---|---|---|
|4/12|D1 P1 T1|D1 P1 T1|D2 P2 T2 T3|4/4|4/4|
|18/12|D1 P1 P2 T1|D1 P1 T1|D2 P3 T2|2/3|2/3|
|19/12|D1 D2 P1 P2 P3 T1|D2 P2 T1|D3 P4 T2|0/6|2/3|

Ngày 04 các bản đều đúng D2, P2, T2, T3. Ngày 18 đều nhầm D2 thành Phúc và nhận đúng P3, T2. Ngày 19 với chuẩn đầu đều sai cả 6 lượt. Giữ cố định đúng 10 truy vấn của L2 rồi dùng chuẩn đầu, tất cả các bản đạt 6/10. Như vậy trên chính 10 lượt này, bản 6 đoạn tăng từ 6 lên 8 nhờ thay chuẩn. Ngày 19, P3 đã tham gia đăng ký. Khóa sớm hơn ở 5 lượt thì bản 6 đoạn với cùng D2 P2 T1 nhầm P3 thành Dương và đạt 2/4.

## 2. Lượt nào đổi kết quả ngày 19?

Ba cột D3, P4, T2 là người được dự đoán. Điểm chênh của cặp A/B bằng (khoảng cách tới B − khoảng cách tới A) chia cho tổng hai khoảng cách cộng 10⁻¹². Dương nghĩa là nghiêng về A, âm nghiêng về B. Đây là một phiếu trong ba cặp, không phải xác suất.

|Đoạn|D3|P4|T2|D/T với D3|P/T với P4|D/T với T2|
|---|---|---|---|---|---|---|
|6|D|P|D|+0.0275|+0.0141|+0.2786|
|7|T|P|D|-0.0153|+0.0017|+0.2612|
|8|T|P|D|-0.0074|+0.0200|+0.2592|
|9|T|T|D|-0.0103|-0.0051|+0.2635|
|10|T|P|D|-0.0003|+0.0083|+0.2720|
|11|D|P|D|+0.0137|+0.0198|+0.2673|
|12|T|T|D|-0.0147|-0.0075|+0.2754|
|15|D|P|D|+0.0220|+0.0164|+0.2629|
|20|D|T|D|+0.0263|-0.0021|+0.2716|
|24|D|T|D|+0.0171|-0.0182|+0.2820|
|30|D|P|D|+0.0493|+0.0075|+0.2705|
|40|D|P|D|+0.0539|+0.0008|+0.2698|
|60|D|P|D|+0.0531|+0.0033|+0.2752|
|120|D|T|D|+0.0799|-0.0106|+0.2679|

- **Dương 3.** Từ 6 sang 12 đoạn, chênh D/T chuyển từ +0,0275 xuống −0,0147. Phần đóng góp A2 thay đổi nhiều nhất, từ −0,1372 xuống −0,1699. A3 vẫn nghiêng về Dương nhưng không đủ bù.

- **Phúc 4.** Chênh P/T từ +0,0141 xuống −0,0075. A2 đổi từ +0,0008 sang −0,0115, A1 và A3 cũng giảm mức ủng hộ Phúc. Đây là hai trường hợp gần ranh giới nên thay cửa sổ và trọng số có thể đảo kết quả.

- **Tài 2.** Cả 14 bản đều gọi là Dương với L2. Ở bản 6 đoạn, A1, A2, A3 đóng góp lần lượt +0,1042, +0,1112, +0,1129 vào điểm D/T, gas chỉ bù −0,0648. Tăng số đoạn chưa giải quyết được xung đột giữa các kênh. Đây là phân tích điểm model, chưa xác nhận nguyên nhân vật lý.

## 3. Cách làm và giới hạn

A0–A3 theo mV trừ trung vị 30 giây cuối nền, gas theo 100 × ln(R/R₀). Chia 120 điểm thành các đoạn liên tiếp, không chồng lấn. Mốc biên i là vị trí làm tròn của 120 × i / số đoạn. Với 7, 9 và 11 đoạn, độ dài lệch nhau tối đa một điểm. Mỗi kênh lấy một trung vị cho mỗi đoạn. Bản 120 đoạn giữ từng điểm nên không còn lọc bằng trung vị.

Hiệu chuẩn riêng từng bản trên cùng 30 lượt ngày 01–03/12, chỉ tính độ lặp lại từ cặp trong cùng phiên. Giữ cách chuẩn hóa, trọng số theo cặp và bỏ phiếu J3. Giữ nguyên quy tắc L2 chọn chuẩn. Không dùng nhãn truy vấn để chọn chuẩn hay học trọng số. Các phiên này đã được xem khi phát triển nên kết quả mang tính thăm dò.

Đã giải nén và chạy lại 14 gói, tổng cộng 3.360 dự đoán. Bản 6 đoạn khớp 240/240 nhãn cũ và các tham số chuẩn hóa, độ tin cậy. Kiểm tra lại sáu mốc khóa L2 bằng trình nhận diện từng gói. Không chạy phần cứng. Dùng Python 3.11 và NumPy theo requirements.txt sau khi giải nén. Ví dụ dưới đây thay D1, P1, T1 và Test bằng thư mục thật chứa raw.csv và metadata.json.

```powershell
python -B -X utf8 recognize.py --ref D "D1" --ref P "P1" --ref T "T1" --query "Test"
```

Thêm --policy L2 và lặp --ref cho từng người nếu có nhiều mẫu đăng ký. Mã tái lập trong experiments/j3_windows gồm build.py, replay.py, report.py chạy theo thứ tự bằng web_model_python. Chi tiết phiếu, điểm từng kênh ở runtime/j3_windows trên máy phát triển.

## 4. Mọi thay đổi dự đoán trên 61 trường hợp hợp giờ so với 6 đoạn

|Đoạn|Ngày|Chuẩn|Mẫu|Cũ → mới|Kết quả|
|---|---|---|---|---|---|
|7|18/12|D1 P2 T1|T2|T → P|Mất lượt đúng|
|7|19/12|D1 P2 T1|P4|P → D|Mất lượt đúng|
|7|19/12|D2 P2 T1|D3|D → T|Mất lượt đúng|
|7|19/12|D2 P3 T1|D3|D → T|Mất lượt đúng|
|8|18/12|D1 P2 T1|T2|T → P|Mất lượt đúng|
|8|19/12|D2 P2 T1|D3|D → T|Mất lượt đúng|
|8|19/12|D2 P3 T1|D3|D → T|Mất lượt đúng|
|9|19/12|D1 P2 T1|P4|P → D|Mất lượt đúng|
|9|19/12|D2 P1 T1|P3|D → T|Vẫn sai|
|9|19/12|D2 P2 T1|P3|D → T|Vẫn sai|
|9|19/12|D2 P2 T1|D3|D → T|Mất lượt đúng|
|9|19/12|D2 P2 T1|P4|P → T|Mất lượt đúng|
|9|19/12|D2 P3 T1|D3|D → T|Mất lượt đúng|
|9|19/12|D3 P2 T1|P4|P → T|Mất lượt đúng|
|10|18/12|D1 P2 T1|T2|T → P|Mất lượt đúng|
|10|19/12|D1 P2 T1|P4|P → D|Mất lượt đúng|
|10|19/12|D2 P2 T1|D3|D → T|Mất lượt đúng|
|10|19/12|D2 P3 T1|D3|D → T|Mất lượt đúng|
|11|19/12|D1 P2 T1|P4|P → D|Mất lượt đúng|
|12|19/12|D1 P2 T1|P4|P → D|Mất lượt đúng|
|12|19/12|D2 P1 T1|P3|D → T|Vẫn sai|
|12|19/12|D2 P2 T1|P3|D → T|Vẫn sai|
|12|19/12|D2 P2 T1|D3|D → T|Mất lượt đúng|
|12|19/12|D2 P2 T1|P4|P → T|Mất lượt đúng|
|12|19/12|D2 P3 T1|D3|D → T|Mất lượt đúng|
|12|19/12|D3 P2 T1|P4|P → T|Mất lượt đúng|
|15|18/12|D1 P2 T1|T2|T → P|Mất lượt đúng|
|15|19/12|D1 P2 T1|P4|P → D|Mất lượt đúng|
|15|19/12|D2 P1 T1|P3|D → T|Vẫn sai|
|15|19/12|D2 P2 T1|P3|D → T|Vẫn sai|
|20|19/12|D1 P2 T1|P4|P → D|Mất lượt đúng|
|20|19/12|D2 P1 T1|P3|D → T|Vẫn sai|
|20|19/12|D2 P2 T1|P3|D → T|Vẫn sai|
|20|19/12|D2 P2 T1|P4|P → T|Mất lượt đúng|
|20|19/12|D3 P2 T1|P4|P → T|Mất lượt đúng|
|24|19/12|D1 P2 T1|P4|P → D|Mất lượt đúng|
|24|19/12|D2 P2 T1|P4|P → T|Mất lượt đúng|
|24|19/12|D3 P2 T1|P4|P → T|Mất lượt đúng|
|30|19/12|D1 P2 T1|P4|P → D|Mất lượt đúng|
|30|19/12|D2 P1 T1|P3|D → T|Vẫn sai|
|30|19/12|D2 P1 T1|D3|P → D|Sửa được|
|30|19/12|D2 P2 T1|P3|D → T|Vẫn sai|
|40|19/12|D1 P2 T1|P4|P → D|Mất lượt đúng|
|40|19/12|D2 P1 T1|P3|D → T|Vẫn sai|
|40|19/12|D2 P2 T1|P3|D → T|Vẫn sai|
|60|19/12|D1 P2 T1|P4|P → D|Mất lượt đúng|
|120|4/12|D2 P1 T1|T3|D → T|Sửa được|
|120|4/12|D2 P2 T1|T3|D → T|Sửa được|
|120|19/12|D1 P2 T1|P4|P → D|Mất lượt đúng|
|120|19/12|D2 P1 T1|P3|D → T|Vẫn sai|
|120|19/12|D2 P1 T1|D3|P → D|Sửa được|
|120|19/12|D2 P2 T1|P3|D → T|Vẫn sai|
|120|19/12|D2 P2 T1|P4|P → T|Mất lượt đúng|
|120|19/12|D3 P2 T1|P4|P → T|Mất lượt đúng|
