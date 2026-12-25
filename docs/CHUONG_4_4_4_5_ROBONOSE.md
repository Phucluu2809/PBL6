# 4.4. Thu nhận và tiền xử lý tín hiệu

RoboNose nhận diện mùi dựa trên cách nhiều kênh cảm biến cùng thay đổi trong thời gian tiếp xúc mẫu. Ngay cả khi đo cùng một người, điện áp ban đầu, mức dao động nền và thời điểm xuất hiện đáp ứng đều có thể khác nhau. Vì vậy, nhóm lưu cả pha lấy nền và pha tiếp xúc để xác định phần biến thiên gắn với từng lượt đo.

## 4.4.1. Các kênh dữ liệu

Giao diện thu hiển thị tám tín hiệu. Bốn tín hiệu đầu là điện áp của các cảm biến analog nối với ADS1115. BME688 cung cấp bốn đại lượng còn lại gồm điện trở khí, độ ẩm tương đối, nhiệt độ và áp suất. Trong bộ đối sánh V3, V4 và Features36, nhóm sử dụng sáu kênh theo thứ tự cố định trong Bảng 4.6. Nhiệt độ và áp suất được lưu để theo dõi điều kiện đo. [11]

**Bảng 4.6. Các kênh đầu vào của ba phương pháp đối sánh**

| Kênh | Nguồn tín hiệu | Cột trong raw.csv | Đơn vị |
| --- | --- | --- | --- |
| A0 | TGS2602 | tgs2602_voltage_v | V |
| A1 | MQ3 số 1 | mq3_1_voltage_v | V |
| A2 | MQ135 số 2 | mq135_2_voltage_v | V |
| A3 | MQ3 số 2 | mq3_2_voltage_v | V |
| Gas | BME688, điện trở khí | gas_resistance_ohm | Ω |
| RH | BME688, độ ẩm tương đối | humidity_pct | % |

**Quy đổi điện áp.** Ở cấu hình thu S3, mỗi đơn vị đếm của ADS1115 tương ứng 0,0001875 V. Nếu n là giá trị đếm của một kênh, điện áp ghi vào tệp bằng n × 0,0001875 V. Chẳng hạn, 10.207 đơn vị đếm tương ứng 1,9138125 V. Hệ số chia áp bằng 1 nên bộ xử lý đọc trực tiếp cột điện áp. Kênh TGS2602 được dùng theo điện áp đầu ra vì chưa có dữ liệu hiệu chuẩn để quy đổi sang nồng độ.

**Ý nghĩa của thứ tự kênh.** Hai cảm biến MQ3 cùng loại vẫn có thể khác mức nền và độ nhạy. Nếu đảo vị trí A1 và A3, kích thước ma trận vẫn đúng nhưng từng chuỗi sẽ đi qua bộ tham số của kênh khác. Vì vậy, bước kiểm tra cấu hình đối chiếu cả ánh xạ kênh, tần số lấy mẫu, hệ số điện áp và cấu hình BME688 trước khi mã hóa.

**Quy trình thu trên ESP32-S3.** Vi điều khiển đọc cảm biến và điều khiển bơm, van theo pha. Máy tính nhận dữ liệu qua USB và ghi tệp. Trong 60 giây lấy nền và 120 giây tiếp xúc, khí đi qua đầu lấy mẫu. Khi người vận hành gửi lệnh `recover`, van chuyển sang khí lọc trong 60 giây hồi phục. Bơm duy trì PWM 80% kể cả khi chờ lệnh. Vì đường khí đã đổi, nhóm không dùng đoạn hồi phục để thay thế nền của lượt đo.

Mỗi lượt có mã định danh riêng. Tệp raw.csv lưu giá trị đo và thời gian, còn metadata.json lưu thông tin phiên, trạng thái và cấu hình. Tên người và tên thư mục chỉ phục vụ quản lý mẫu và đối chiếu nhãn khi đánh giá.

---

## 4.4.2. Tách pha và chuẩn hóa

### a) Tách chuỗi theo trạng thái đo

Hệ thống chọn dòng theo nhãn pha trong dữ liệu gốc. Ở tần số 1 Hz, pha lấy nền (BASELINE) có 60 điểm và pha tiếp xúc mẫu (EXPOSURE) có 120 điểm trên mỗi kênh. Gọi B là ma trận nền kích thước 6 × 60 và E là ma trận tiếp xúc kích thước 6 × 120. Hàng c tương ứng một kênh, cột t tương ứng thứ tự điểm trong pha.

Trong thời gian chờ đặt và ổn định mẫu, thiết bị vẫn có thể ghi số đo. Nếu cắt tệp theo 180 dòng đầu tiên, một phần thời gian chờ có thể bị tính nhầm vào pha tiếp xúc. Việc tách theo nhãn pha giữ đủ 120 điểm tiếp xúc và cho phép truy xuất riêng cửa sổ ngay trước khi chuyển pha. Pha hồi phục được lưu để khảo sát mức trở về nền.

![Hình 4.3. Quy trình tiền xử lý chung và vị trí lựa chọn mốc nền của từng phương pháp.](chuong4_ai/hinh_4_3.png)

### b) Kiểm tra tính hợp lệ của tín hiệu

Bộ đọc kiểm tra trạng thái hoàn tất, mã lượt, mã phiên và cấu hình đo. Gói ba mô hình sử dụng dữ liệu 1 Hz, bơm ở PWM 80% và cấu hình BME688 với nhiệt độ bộ gia nhiệt 300 °C trong 100 ms. Hệ số lấy mẫu quá mức của nhiệt độ, độ ẩm và áp suất lần lượt là 2, 2 và 4.

Mốc thời gian của mỗi dòng phải lớn hơn mốc của dòng trước. Trong từng pha, khoảng cách giữa hai điểm liên tiếp phải nằm từ 0,9 đến 1,1 giây. Bộ đọc kiểm tra cờ hợp lệ, độ mới của dữ liệu, trạng thái bộ gia nhiệt và miền vật lý của từng đại lượng. Bốn điện áp và điện trở khí phải dương, còn độ ẩm phải nằm trong khoảng 0 đến 100%.

Lượt thiếu điểm, có giá trị không xác định hoặc có một trong năm kênh điện áp và khí không đổi suốt pha tiếp xúc sẽ bị từ chối ở bước này. Việc điền 0 có thể tạo bước nhảy giả, còn lặp lại điểm trước làm sai độ dốc và độ phân tán. Do đó, nhóm giữ nguyên dữ liệu gốc để có thể kiểm tra nguyên nhân.

---

### c) Đánh giá độ ổn định và lựa chọn mốc nền

Đối với bốn kênh điện áp và điện trở khí, nhóm kiểm tra 30 điểm cuối pha nền. Gọi k là độ dốc của đường hồi quy tuyến tính theo thời gian, R là khoảng biến thiên lớn nhất trừ nhỏ nhất và b là trung vị trong cửa sổ đó. Chỉ số dao động tương đối được tính theo công thức

```text
D = 100 × max(60 × |k|, R) / b
```

Thành phần 60 × |k| quy đổi xu hướng tuyến tính thành mức thay đổi trong một phút. Thành phần R phản ánh dao động ngay cả khi đầu và cuối cửa sổ gần bằng nhau. Trong gói mô hình đang xét, D vượt 5% tạo cảnh báo. Cảnh báo giúp người vận hành xem lại đường tín hiệu, không tự động xóa đỉnh hoặc thay đổi số đo.

**V3 dùng trung bình 30 điểm cuối nền.** Với chỉ số bắt đầu từ 0, mốc của kênh c bằng tổng các giá trị B từ vị trí 30 đến 59 chia cho 30. Phép lấy trung bình sử dụng toàn bộ mức đo trong nửa cuối pha và có thể bị ảnh hưởng bởi một vài giá trị lớn.

**V4 dùng trung vị 60 điểm nền.** Mốc này xét toàn bộ pha và ít bị chi phối bởi một đỉnh đơn lẻ. Nếu tín hiệu tiếp tục trôi trong thời gian chờ, trung vị của pha nền có thể cách xa mức ngay trước khi tiếp xúc.

**Features36 ưu tiên trung vị 30 giây sát pha tiếp xúc.** Cửa sổ lấy các dòng BASELINE hoặc WAIT_EXPOSURE trong khoảng 30 giây trước thời điểm bắt đầu EXPOSURE. Cần ít nhất 24 dòng, cùng đường khí với pha tiếp xúc và đủ điều kiện hợp lệ. Nếu không đạt, thuật toán chuyển sang trung vị 30 điểm cuối BASELINE. [11]

### d) Ảnh hưởng của thời gian chờ trong một lượt đo

Trong các ví dụ dưới đây, D, P và T là mã của ba người tham gia. Chữ số theo sau là thứ tự lượt đo của từng người trong phiên. Xét lượt P2 ngày 04/12/2026. Điểm A3 đầu tiên trong pha tiếp xúc bằng 1,9138125 V. Các mốc V3, V4 và Features36 lần lượt là 1,8668250 V, 1,8675000 V và 1,9111875 V.

Nếu chỉ xét hiệu điện áp, mức tăng so với mốc V4 là 46,3125 mV, còn mức tăng so với mốc Features36 chỉ là 2,6250 mV. Khoảng chênh 43,6875 mV giữa hai mốc đã hình thành trước pha tiếp xúc. Một mốc gần thời điểm chuyển pha sẽ giảm phần biến thiên này. Tuy nhiên, nếu mẫu đã ảnh hưởng đến cảm biến trong lúc chờ, mốc gần cũng có thể làm giảm một phần đáp ứng cần nhận diện.

---

### e) Biến đổi đáp ứng và chuẩn hóa theo kênh

Gọi b là mốc của kênh đang xét. Phép trừ E − b giữ độ thay đổi theo đơn vị gốc. Phép biến đổi ln(E/b) biểu diễn thay đổi theo tỷ lệ. Ví dụ, điện trở khí giảm từ 100 kΩ xuống 90 kΩ và từ 50 kΩ xuống 45 kΩ đều cho ln(0,9) xấp xỉ −0,1054. Hai lần giảm có cùng tỷ lệ dù chênh lệch tuyệt đối khác nhau.

**Đối với V3**, nhóm dùng ln(E/b) cho A0, A2, A3 và Gas. A1 và RH dùng E − b. V3 không chia đáp ứng cho độ lệch chuẩn nền của từng lượt. Bước căn chỉnh bằng tham số lưu trong mô hình vẫn được thực hiện.

**Đối với V4 và Features36**, nhóm dùng E − b cho bốn điện áp và RH, dùng ln(E/b) cho Gas. Sau đó, mỗi kênh được chia cho độ lệch chuẩn của 60 điểm nền. Riêng Gas được lấy log tự nhiên trước khi tính độ lệch chuẩn. Mẫu số không nhỏ hơn 0,000375 V cho điện áp, 0,001 cho log điện trở và 0,05 điểm phần trăm cho RH.

```text
r = Δ / max(σ nền, ε)
```

Sàn ε hạn chế tình trạng khuếch đại một thay đổi nhỏ khi nền gần như phẳng. Với P2, độ lệch chuẩn nền A3 bằng 0,000779191 V, cao hơn mức sàn. Do đó, V4 cho r = 0,0463125 / 0,000779191 ≈ 59,437, còn Features36 cho r = 0,002625 / 0,000779191 ≈ 3,369. V3 cho ln(1,9138125 / 1,8668250) ≈ 0,024858.

### f) Căn chỉnh đầu vào theo tham số đã lưu

Từng nhánh có trung vị nguồn m, hệ số g và trung vị đích h riêng theo kênh. Sau khi căn chỉnh, hệ thống dùng tâm μ và thang đo s của bộ mã hóa để tạo đầu vào X. Các tham số căn chỉnh được xác định trên chín lượt lịch sử đến ngày 10/11/2026 và được giữ cố định khi suy luận.

```text
A = (r − m) × g + h                 X = (A − μ) / s
```

Ở điểm A3 vừa xét, giá trị X của V3, V4 và Features36 lần lượt là 0,6494, 5,9677 và 1,2992. Các giá trị biểu diễn cùng một điểm đo dưới ba cách xử lý. Việc so sánh hai lượt phải dùng đúng bộ tham số của cùng một nhánh.

Công cụ tiền xử lý cho phép xuất ma trận gốc, mốc nền, hiệu tín hiệu, mẫu số, đáp ứng, ma trận căn chỉnh và đầu vào cuối ra tệp NPZ. Khi kết quả bất thường, nhóm có thể lần ngược từng bước để xác định khác biệt xuất hiện trước hay sau khi mã hóa. [11]

---

# 4.5. Phát triển mô hình AI

## 4.5.1. Kiến trúc ResCNN64 dùng chung

Nhóm chọn ba phương pháp cùng xử lý sáu kênh tín hiệu. V3 học cách bù mức nền trước khi mã hóa. V4 giữ thêm một đường truyền trực tiếp để đối chiếu với hai cách bù. Features36 mô tả từng kênh bằng các thống kê có thể kiểm tra trên đường đo. Cả ba cùng xếp hạng một tập mẫu, nên có thể phân tích riêng đóng góp của từng phương pháp.

Với mỗi lượt thử q, hệ thống cần so sánh q với các mẫu đã đăng ký. Để sử dụng cùng một mô hình khi danh sách người thay đổi, hai nhánh V3 và V4 dùng ResCNN64 làm bộ mã hóa. Mỗi lượt được ánh xạ từ ma trận 6 × 120 thành vector 64 chiều. Khi bổ sung một mẫu tham chiếu, hệ thống có thể mã hóa riêng mẫu đó và so sánh với các vector tương thích. [9], [11]

**Bảng 4.7. Kiến trúc bộ mã hóa ResCNN64**

| Khối | Đầu ra | Phép xử lý |
| --- | --- | --- |
| Đầu vào | 6 × 120 | Sáu kênh theo thứ tự Bảng 4.6 |
| Lớp đầu | 32 × 120 | Conv1D 6 → 32, nhân 7, GroupNorm 8 nhóm, GELU |
| Khối dư 1 | 32 × 120 | Hai tích chập nhân 5, bước 1, nhánh tắt giữ nguyên |
| Khối dư 2 | 64 × 60 | Hai tích chập nhân 5, lớp đầu bước 2, nhánh tắt 1 × 1 |
| Khối dư 3 | 128 × 30 | Hai tích chập nhân 3, lớp đầu bước 2, nhánh tắt 1 × 1 |
| Gộp thời gian | 256 | Nối 128 trung bình và 128 cực đại |
| Mã hóa | 64 | Tuyến tính 256 → 128, GELU, dropout 0,2, tuyến tính 128 → 64 |
| Chuẩn hóa L2 | 64 | Chia vector cho độ dài Euclid có bảo vệ mẫu số |

**Tích chập theo thời gian.** Ở lớp đầu, mỗi bộ lọc kết hợp sáu kênh trong một cửa sổ bảy điểm. Khi dịch cửa sổ dọc pha tiếp xúc, cùng bộ trọng số có thể phát hiện một dạng thay đổi tại nhiều thời điểm. GroupNorm chia các kênh thành tám nhóm để chuẩn hóa đặc trưng trong từng mẫu. GELU tạo quan hệ phi tuyến giữa đầu vào và đầu ra.

**Liên kết dư.** Gọi F(X) là kết quả của hai lớp tích chập và P(X) là tín hiệu trên nhánh tắt. Mỗi khối cho đầu ra GELU(F(X) + P(X)). Khi số kênh và độ dài giữ nguyên, P(X) = X. Ở hai khối tiếp theo, phép tích chập 1 × 1 với bước 2 trên nhánh tắt đưa hai vế về cùng kích thước.

**Vùng tiếp nhận theo thời gian.** Xét riêng đường tích chập dài nhất, gọi r là số điểm đầu vào trong vùng tiếp nhận và j là khoảng cách giữa hai vị trí kề nhau, quy về trục đầu vào. Với nhân dài k và bước s, lớp tiếp theo có r′ = r + (k − 1) × j và j′ = j × s. Từ r = j = 1, lớp đầu và ba khối dư lần lượt cho r bằng 7, 15, 27 và 39 điểm. Hai vị trí cuối kề nhau cách nhau bốn điểm gốc. Đây là phạm vi của các phép tích chập. GroupNorm còn sử dụng thống kê trên nhiều vị trí thời gian.

---

### Biểu diễn đặc trưng và hàm điểm cosine

Sau khối dư cuối cùng, đầu ra gồm 128 chuỗi đặc trưng, mỗi chuỗi dài 30 vị trí. Phép lấy trung bình phản ánh mức hoạt hóa duy trì trong pha, còn phép lấy cực đại giữ mức hoạt hóa cao nhất của từng bộ lọc. Hai phép gộp này không lưu chỉ số thời gian của đỉnh. Nối hai nhóm thống kê tạo 256 giá trị đầu vào cho tầng mã hóa.

Gọi h là vector 64 chiều trước chuẩn hóa. Với h khác 0, vector đặc trưng e và độ tương đồng giữa lượt thử q với mẫu tham chiếu j được tính như sau

```text
e = h / ‖h‖₂                 s(q,j) = Σᵢ eᵢ(q) × eᵢ(j)
```

Vì hai vector có độ dài bằng một, tích vô hướng chính là cosine của góc giữa chúng. Điểm gần 1 cho thấy hai vector cùng hướng. Một điểm cao chỉ có ý nghĩa tương đối khi so với các ứng viên khác và phân bố điểm của người ngoài nhóm.

**Số lượng tham số.** Phần mã hóa có 168.384 tham số. Tệp trọng số còn chứa lớp tuyến tính 64 → 9 không có hệ số chặn, tương ứng 576 tham số. Tổng cộng mạng có 168.960 tham số. Luồng đối sánh sử dụng hàm encode, vì vậy danh sách chín lớp của đầu huấn luyện không giới hạn số người có thể xuất hiện trong tập tham chiếu.

## 4.5.2. Mô hình V3 với bộ hiệu chỉnh nền MLP

![Sơ đồ V3. Tín hiệu nền quyết định đường bù cho từng kênh trước khi mã hóa.](chuong4_ai/so_do_v3.png)

### a) Mã hóa diễn biến nền

Một giá trị trung bình cuối pha không cho biết nền đang tăng, giảm hay dao động. Vì vậy, ngoài đầu vào X, nhóm cung cấp cho V3 một vector mô tả toàn bộ 60 giây nền. Mỗi kênh được chia thành sáu đoạn 10 điểm. Với Gas, dữ liệu được chuyển sang log tự nhiên trước khi tính trung bình. Kết quả của sáu kênh tạo vector 36 chiều.

Ví dụ, hai đường nền có thể có cùng trung bình trong 30 giây cuối nhưng một đường tăng liên tục và đường còn lại gần như phẳng. Sáu trung bình liên tiếp giúp bộ hiệu chỉnh nhận biết sự khác nhau giữa hai trường hợp. Các giá trị được chuẩn hóa bằng tâm và thang đo đã lưu rồi giới hạn trong khoảng [−4, 4] trước khi đi vào mạng truyền thẳng nhiều lớp (MLP).

---

### b) Học độ lệch và độ dốc cho từng kênh

MLP gồm lớp tuyến tính 36 → 16, hàm kích hoạt tanh và lớp tuyến tính 16 → 12. Số tham số có thể học là (36 × 16 + 16) + (16 × 12 + 12) = 796. Sáu giá trị đầu điều khiển độ lệch và sáu giá trị sau điều khiển độ dốc của đường hiệu chỉnh.

Gọi a là đầu ra 12 chiều của MLP. Với kênh c đánh số từ 1 đến 6, o và k lần lượt là độ lệch và hệ số dốc. Thời gian của 120 điểm tiếp xúc được đưa về trục u từ −1 đến 1.

```text
o(c) = 0,5 × tanh(a(c))                k(c) = 0,5 × tanh(a(c+6))
u(t) = −1 + 2t/119                  t = 0, …, 119
Y(c,t) = X(c,t) + 0,5 × [o(c) + k(c) × u(t)]
```

Hệ số 0,5 bên ngoài ngoặc là mức hiệu chỉnh trong tệp trọng số V3. Do tanh giới hạn đầu ra trong khoảng từ −1 đến 1, độ lớn phần cộng thêm không vượt quá 0,5 trên thang đầu vào đã chuẩn hóa. Bộ bù chỉ thay đổi mức và xu hướng tuyến tính của mỗi kênh. Nó không thể tự tái tạo một đoạn tín hiệu bị mất.

### c) Ví dụ tính trên A3 của lượt P2

Ở điểm tiếp xúc đầu tiên, giá trị X bằng 0,64937. MLP tính phần hiệu chỉnh −0,04037 nên giá trị sau bù xấp xỉ 0,60900. Đến điểm cuối, phần hiệu chỉnh là −0,11310. Sự thay đổi giữa hai đầu cho thấy MLP đã điều chỉnh cả độ dốc của chuỗi.

Ma trận Y đi qua ResCNN64 một lần. Với ba chuẩn D1, P1 và T1 trong phiên 04/12, V3 cho điểm lần lượt 0,7654, 0,6812 và 0,2394. V3 xếp D1 đầu tiên dù nhãn thật là P. Trường hợp này cho thấy mức tương đồng của riêng một nhánh có thể dẫn tới xếp hạng sai.

### d) Phân biệt các phiên bản V3

Trong thí nghiệm V3 ban đầu, nhóm từng dùng bộ lọc ba điểm có trọng số [1, 6, 1]/8 trên chuỗi tiếp xúc. Bản V3 dùng trong Gallery Z+BME có cấu hình mean30/log_a023/none. Bản này đưa tín hiệu đã căn chỉnh vào MLP rồi qua CNN, không làm mịn thêm. [11]

### e) Giới hạn của bộ hiệu chỉnh

Cộng cùng một hằng số vào cả chuỗi sẽ dịch mức đáp ứng. Cộng một đường thẳng còn có thể làm thay đổi xu hướng tăng hoặc giảm. Tuy nhiên, hai hệ số của một kênh không mô tả được mọi biến thiên xảy ra trong 120 giây. Nếu tín hiệu cong hoặc đổi chiều, một đường bù có thể làm giảm sai lệch ở đầu pha nhưng tăng sai lệch ở cuối pha. V4 giữ thêm đường truyền trực tiếp để giảm sự phụ thuộc vào một cách bù duy nhất.

---

## 4.5.3. Mô hình V4 với ba nhánh dùng chung ResCNN64

V4 sử dụng trung vị của toàn bộ pha nền và chia đáp ứng cho độ lệch chuẩn theo kênh. Từ cùng ma trận X, mô hình tạo ba biểu diễn. Nhánh đầu giữ nguyên tín hiệu đã chuẩn hóa. Hai nhánh sau sử dụng hai MLP có cùng cấu trúc 36 → 16 → 12 nhưng khác trọng số. Cả ba lần mã hóa dùng chung tham số ResCNN64. [11]

![Hình 4.4. Ba nhánh V4 dùng chung ResCNN64 và ghép ba vector 64 chiều.](chuong4_ai/hinh_4_4.png)

### a) Cách ghép ba vector

Gọi e₀, e₁ và e₂ là ba vector 64 chiều đã chuẩn hóa. V4 nhân từng vector với căn bậc hai của trọng số tương ứng rồi nối thành vector 192 chiều. Ký hiệu ⊕ biểu thị phép nối.

```text
v = √0,60 × e₀ ⊕ √0,20 × e₁ ⊕ √0,20 × e₂
s₄(q,j) = 0,60 × s₀ + 0,20 × s₁ + 0,20 × s₂
```

Khi lấy tích vô hướng, mỗi hệ số căn được nhân một lần ở mẫu thử và một lần ở mẫu chuẩn, tạo đúng trọng số mong muốn. Bình phương độ dài vector ghép bằng 0,60 + 0,20 + 0,20 = 1. Nếu nhân trực tiếp các vector với 0,60 và 0,20, đóng góp của mỗi nhánh sẽ bị bình phương khi tính điểm.

### b) Kết quả trên cùng lượt P2

Khi so P2 với P1, ba nhánh cho cosine 0,92272, 0,92018 và 0,92204. Tổng có trọng số là 0,92208. Khi so P2 với T1, điểm gộp đạt 0,93400. V4 xếp T1 trên P1 với chênh lệch khoảng 0,01192.

Bản V4 trong Gallery Z+BME sử dụng median60/std_base/none. Dù một bộ hiệu chỉnh mang tên filtered trong tệp trọng số, đường chạy này không chèn bộ lọc trung bình ba điểm. Khi so sánh với bản khảo sát có lọc, cần ghi rõ cấu hình được dùng.

---

## 4.5.4. Features36 và khoảng cách Euclid

Hai nhánh CNN học biểu diễn từ chuỗi tín hiệu. Để kiểm tra trực tiếp sự khác nhau về mức đáp ứng, biên độ dao động và xu hướng, nhóm xây dựng thêm một nhánh thống kê. Features36 sử dụng ma trận X đã xử lý theo mốc sát pha tiếp xúc và độ lệch chuẩn nền. Mỗi hàng có 120 điểm, từ đó tính sáu đặc trưng. [11]

![Sơ đồ Features36. Mỗi kênh đóng góp bốn trung vị, một khoảng phân vị và một hệ số dốc.](chuong4_ai/so_do_features36.png)

### a) Bốn trung vị theo thời gian

Với kênh c, chia chuỗi thành bốn đoạn liên tiếp có chỉ số 0–29, 30–59, 60–89 và 90–119. Mỗi đoạn được đại diện bằng trung vị. Bốn giá trị này mô tả mức đáp ứng đầu pha, giữa pha và cuối pha. Một đỉnh ngắn chỉ chiếm một vài điểm sẽ ít ảnh hưởng tới trung vị hơn tới giá trị cực đại.

### b) Độ rộng phân bố và xu hướng

Đặc trưng thứ năm là hiệu giữa phân vị 90% và 10% của toàn chuỗi. Đặc trưng thứ sáu là hệ số dốc hồi quy tuyến tính theo trục u(t) đã chuẩn hóa về [−1, 1]. Do trung bình của u bằng 0, hệ số được tính theo công thức

```text
R(c) = P90(Xc) − P10(Xc)
k(c) = Σₜ [u(t) × X(c,t)] / Σₜ u(t)²
```

Hệ số dốc dương cho biết xu hướng tăng trên toàn pha và hệ số âm cho biết xu hướng giảm. Độ dốc này tính theo trục thời gian đã chuẩn hóa. Một chuỗi tăng mạnh rồi giảm ở cuối pha vẫn có thể cho hệ số âm dù cực đại nằm ở nửa sau.

### c) Chuẩn hóa đặc trưng và đối sánh

Với A3 của P2, bốn trung vị là 3,8532, 5,8211, 6,8259 và 1,8853. Độ rộng phân bố đạt 6,3893 và hệ số dốc bằng −0,5715. Đoạn cuối giảm rõ rệt so với đoạn thứ ba. Sau chuẩn hóa riêng từng đặc trưng bằng tâm và thang đo lưu trong gói, sáu giá trị lần lượt thành 3,4569, 3,8699, 3,8908, 0,7038, 2,0796 và −0,4808.

Nối sáu nhóm theo thứ tự kênh tạo vector z có 36 chiều. Khoảng cách giữa hai vector là căn bậc hai của tổng bình phương chênh lệch. Khi ghép với cosine, hệ thống đổi dấu khoảng cách để cả ba nhánh đều xếp điểm cao hơn lên trước.

```text
s₃₆(q,j) = −√[Σᵢ (zᵢ(q) − zᵢ(j))²]
```

Với P2, khoảng cách đến P1 là 13,9168, nhỏ hơn khoảng cách tới T1 là 16,6424 và D1 là 17,4695. Features36 xếp đúng P1 ở vị trí đầu.

---

## 4.5.5. Kết hợp nhiều phương pháp đối sánh

**Bảng 4.8. So sánh ba phương pháp cơ sở trong cấu hình Gallery Z+BME**

| Tiêu chí | V3 | V4 | Features36 |
| --- | --- | --- | --- |
| Mốc nền | Trung bình 30 điểm cuối | Trung vị 60 điểm | Trung vị sát tiếp xúc, có dự phòng |
| Kênh dùng log tỷ số | A0, A2, A3, Gas | Gas | Gas |
| Chia độ lệch chuẩn nền | Không | Có | Có |
| Biểu diễn | MLP và CNN | Ba nhánh CNN | Thống kê |
| Số chiều đầu ra | 64 | 192 | 36 |
| Số lần mã hóa CNN | 1 | 3 | 0 |
| Điểm để ghép | Cosine | Cosine có trọng số | Âm khoảng cách Euclid |

Số lần mã hóa trong bảng tính cho một lượt chưa lưu sẵn biểu diễn. Phép kiểm tra bổ sung ở mục 4.5.6 có thể cần thêm một lần chạy CNN. Vector 36 chiều của Features36 mô tả pha tiếp xúc, còn vector 36 chiều đưa vào MLP của V3 và V4 mô tả pha nền.

### a) Bình chọn và kết hợp thứ hạng

Cách đơn giản nhất là mỗi mô hình bỏ một phiếu cho ứng viên duy nhất đứng đầu. Một ứng viên đạt ít nhất hai phiếu sẽ giành đa số. Nếu một nhánh đồng hạng đầu, nhánh đó không bỏ phiếu. Với P2, V3 chọn D1, V4 chọn T1 và Features36 chọn P1. Ba phiếu phân tán nên không có kết quả đa số.

Kết hợp theo thứ hạng sử dụng thêm vị trí của các ứng viên còn lại. Với thứ hạng r và số ứng viên N lớn hơn 1, điểm Borda chuẩn hóa là (N − r)/(N − 1). Phương pháp RRF dùng 1/(k + r), trong đó k là hằng số điều chỉnh mức ưu tiên cho các vị trí đầu. Các vị trí đồng điểm nhận thứ hạng trung bình.

### b) Kết hợp theo điểm số

Thứ hạng không cho biết khoảng cách giữa hai ứng viên. Ở V4, T1 chỉ hơn P1 khoảng 0,012 điểm, trong khi P1 hơn D1 khoảng 0,541 điểm. Hai cặp đều cách nhau một hạng nhưng độ chênh rất khác. Việc chuẩn hóa và ghép điểm giữ lại thông tin này. Trước khi ghép, ba nhánh phải cùng chấm đúng một tập mã mẫu hợp lệ để mỗi tổng điểm có đầy đủ ba thành phần.

### c) Vì sao chọn ba phương pháp này

Ở V3, 36 giá trị đầu vào MLP cho biết trạng thái cảm biến trong pha lấy nền. Ở V4, việc giữ cả ba đường mã hóa cho phép tín hiệu trực tiếp vẫn đóng góp 60% vào điểm ngay cả khi hai bộ hiệu chỉnh cho kết quả khác nhau. Với Features36, có thể truy ngược một khoảng cách lớn về một kênh và một đoạn thời gian cụ thể. Ví dụ P2 cho thấy một nhánh có số lượt đúng thấp hơn trên toàn tập vẫn có thể cung cấp thông tin quyết định cho một lượt riêng lẻ.

---

## 4.5.6. Gallery Z+BME và Fixed Z+BME

### a) Chuẩn hóa theo tập mẫu tham chiếu

Gọi G là tập mẫu tham chiếu hợp lệ và N là số mẫu trong G. Với cùng lượt thử q, mỗi phương pháp m tạo một dãy điểm sₘ(q,j) theo từng mẫu j. Gallery Z tính trung bình μₘ và độ lệch chuẩn tổng thể σₘ trên dãy điểm của chính phương pháp đó. [11]

```text
μₘ = Σⱼ sₘ(q,j) / N
σₘ = √[Σⱼ (sₘ(q,j) − μₘ)² / N]
Zₘ(q,j) = [sₘ(q,j) − μₘ] / σₘ
```

Nếu độ lệch chuẩn gần bằng 0, mọi ứng viên nhận đóng góp bằng 0 từ nhánh đó. Với một mẫu duy nhất, cả ba dãy điểm đều hằng. Hệ thống có thể trả về ứng viên duy nhất kèm cảnh báo thiếu đối chứng. Khi đó, vị trí đầu không cho biết khả năng phân biệt giữa nhiều người.

![Hình 4.5. Luồng Gallery Z+BME trong Product. Ba dãy điểm được chuẩn hóa trước khi cộng và kiểm tra ảnh hưởng của kênh Gas.](chuong4_ai/hinh_4_5.png)

Điểm kết hợp ban đầu của Gallery Z được tính theo biểu thức

```text
S = 0,15 × Z₃ + 0,57 × Z₄ + 0,28 × Z₃₆
```

Trọng số 0,57 áp dụng cho toàn bộ kết quả V4. Ba trọng số 0,60, 0,20 và 0,20 đã được sử dụng bên trong V4 trước khi đưa điểm vào phép chuẩn hóa này.

### b) Chuẩn hóa cố định

Fixed Z sử dụng trung bình và độ lệch chuẩn ước lượng từ dữ liệu lịch sử, với trọng số V3, V4 và Features36 lần lượt là 0,08, 0,66 và 0,26. Khi thêm ứng viên, điểm cơ sở của một cặp cũ được giữ nguyên nếu mô hình và đầu vào không đổi. Thứ hạng và quyết định nâng hạng BME vẫn có thể thay đổi. Fixed Z+BME là cấu hình đối chứng trong công cụ khảo sát.

---

### c) Tính điểm trên một lượt đo thực tế

**Bảng 4.9. Điểm đối sánh P2 ngày 04/12 trước và sau chuẩn hóa**

| Mẫu | V3 | V4 | Âm Euclid | Z₃ | Z₄ | Z₃₆ | Tổng |
| --- | --- | --- | --- | --- | --- | --- | --- |
| P1 | 0,6812 | 0,9221 | −13,9168 | 0,5168 | 0,6839 | 1,3788 | 0,8534 |
| T1 | 0,2394 | 0,9340 | −16,6424 | −1,3984 | 0,7301 | −0,4169 | 0,0897 |
| D1 | 0,7654 | 0,3815 | −17,4695 | 0,8817 | −1,4140 | −0,9619 | −0,9430 |

Ví dụ với V3, trung bình ba điểm là 0,5620 và độ lệch chuẩn là 0,2307. P1 đạt Z₃ ≈ (0,6812 − 0,5620)/0,2307 = 0,5168. Tính tương tự cho hai nhánh còn lại rồi áp dụng trọng số, P1 nhận các đóng góp 0,0775, 0,3898 và 0,3861. Tổng theo số liệu chưa làm tròn là 0,8534.

![Hình 4.6. Đóng góp có dấu của từng phương pháp vào điểm Gallery Z của ba mẫu tham chiếu khi đối sánh P2.](chuong4_ai/hinh_4_6.png)

P1 đứng thứ hai theo cả V3 và V4 nhưng được cả ba nhánh cho điểm trên trung bình. T1 đứng đầu theo V4 nhưng nhận hai đóng góp âm. D1 đứng đầu theo V3 nhưng có điểm V4 thấp nhất. Vì vậy, P1 dẫn đầu sau khi ghép điểm dù chỉ thắng một trong ba nhánh.

### d) Kiểm tra chéo ảnh hưởng của điện trở khí

Khi truy vấn và ít nhất hai mẫu chuẩn có cửa sổ sát tiếp xúc hợp lệ, hệ thống so ba kết quả gồm CNN trực tiếp trên đầu vào gần pha tiếp xúc, Features36 đủ sáu kênh và Features36 sau khi bỏ riêng Gas. Độ ẩm RH vẫn được giữ trong lần tính cuối.

Với P1, tổng bình phương khoảng cách là 193,677. Bỏ đóng góp Gas bằng 48,618 thì còn 145,059. Hai giá trị tương ứng sau khi bỏ Gas của T1 và D1 là 221,656 và 260,261. P1 vẫn đứng đầu nên hệ thống giữ điểm 0,8534. Ví dụ này minh họa kết quả đúng do ghép điểm trước bước kiểm tra BME.

---

### e) Điều kiện nâng hạng và giới hạn của quy tắc

Với mỗi kênh c, hệ thống cộng bình phương sai khác của sáu đặc trưng thuộc kênh đó. Tổng trên sáu kênh cho khoảng cách bình phương đầy đủ. Trừ riêng phần Gas khỏi tổng cho phép kiểm tra liệu thông tin điện trở khí có làm đổi ứng viên gần nhất hay không.

```text
D(c,j) = Σₖ [z(c,k,q) − z(c,k,j)]²
D₆(j) = Σ D(c,j)             D₅(j) = D₆(j) − D(Gas,j)
```

Ứng viên chỉ được ưu tiên khi CNN trực tiếp và Features36 đầy đủ cùng chọn một mã mẫu duy nhất, đồng thời khi bỏ Gas, Features36 chọn một mã duy nhất khác. Nếu mẫu đồng thuận chưa đứng đầu duy nhất, điểm mới của mẫu đó bằng điểm lớn nhất hiện tại cộng 10⁻⁵ × max(1, |điểm lớn nhất|). Các mẫu khác giữ nguyên điểm.

Khoản cộng nhỏ chỉ dùng để thay đổi thứ tự. Nó không biểu thị mức tin cậy của cảm biến. Hệ thống giữ điểm cơ sở nếu thiếu cửa sổ hợp lệ, có đồng hạng trong bước kiểm tra hoặc các điều kiện đồng thuận không thỏa mãn.

**Trường hợp minh họa.** Giả sử A có điểm kết hợp 0,80 và B có điểm 0,78. CNN trực tiếp và Features36 đủ kênh cùng chọn B, trong khi Features36 bỏ Gas chọn A. Nếu cả ba lựa chọn đều duy nhất và cửa sổ dữ liệu hợp lệ, quy tắc đưa B lên 0,80001. Nếu bỏ Gas mà B vẫn đứng đầu, hệ thống giữ A ở 0,80 và B ở 0,78. Hai tình huống này chỉ khác nhau ở kết quả đối chiếu sau khi bỏ Gas.

Trong ví dụ P2, việc loại Gas không làm đổi người đứng đầu của Features36. Vì thế, điểm cuối cùng trùng với điểm ghép ban đầu. Để đánh giá riêng quy tắc này, cần thống kê số lần nó thay đổi dự đoán đúng thành sai và ngược lại trên cùng một tập thử.

---

### f) Đánh giá ba phương pháp và kết quả kết hợp

Nhóm sử dụng ba phiên ngày 04, 18 và 19/12/2026 với tổng cộng 23 lượt thường của ba người, ký hiệu D, P và T. Chữ số sau mỗi mã là thứ tự lượt của người đó trong phiên. Trong từng phiên, chọn D1, P1 và T1 làm chuẩn. Chỉ chấm các lượt bắt đầu sau khi có đủ ba chuẩn. Mỗi dự đoán được thực hiện độc lập và được phép trùng tên với dự đoán trước.

Ba phiên có chín mẫu chuẩn. Lượt P2 ngày 18/12 được đo trước khi hoàn tất đăng ký T1 nên không đưa vào danh sách thử theo thời gian. Còn lại 23 − 9 − 1 = 13 truy vấn. Lượt có nhãn cà phê ở Bảng 4.12 được xử lý riêng. Tất cả mô hình ở Bảng 4.10 được tính trên cùng 13 truy vấn và cùng ba bộ chuẩn.

**Bảng 4.10. Số lượt đúng hạng đầu theo từng phiên khi lấy chuẩn đầu tiên**

| Phương pháp | 04/12 | 18/12 | 19/12 | Tổng | Tỷ lệ |
| --- | --- | --- | --- | --- | --- |
| V3 | 1/4 | 1/3 | 3/6 | 5/13 | 38,5% |
| V4 | 3/4 | 1/3 | 3/6 | 7/13 | 53,8% |
| Features36 | 2/4 | 0/3 | 2/6 | 4/13 | 30,8% |
| Gallery Z+BME | 4/4 | 1/3 | 2/6 | 7/13 | 53,8% |

### g) Phân tích các lượt nhận diện sai

Ngày 04/12, Gallery Z+BME nhận đúng P2 trong khi V4 chọn T1. Ngày 19/12, V4 nhận đúng P2 nhưng Gallery Z+BME chọn D1. Hai thay đổi ngược chiều khiến hai phương pháp cùng đúng 7/13. Trong cả 13 lượt, điều kiện nâng hạng BME không kích hoạt lần nào. Khác biệt ở đây đến từ ghép điểm.

Ngày 18/12, V3, V4 và Gallery Z+BME đều chọn T cho cả ba truy vấn. Riêng D2, ba nhánh của Gallery Z đều nghiêng về T1 và tổng điểm của T1 đạt 1,3925. Điểm lớn hơn 1 vẫn có thể ứng với một nhận diện sai vì đó là tổng điểm chuẩn hóa.

Nhóm chạy lại phép đối sánh ngoại tuyến trên các tệp đã lưu. Ba phiên có quy mô nhỏ và đã được sử dụng trong quá trình khảo sát. Kết quả mô tả hành vi trên các phiên này, chưa cho phép suy rộng sang người mới hoặc ngày đo mới.

---

## 4.5.7. Tích hợp AI vào Product

### a) Xác định mô hình và dữ liệu được phép sử dụng

Product tách nhiệm vụ nhận diện người và nhiệm vụ phát hiện cà phê. Cấu hình mặc định cho nhận diện là Gallery Z+BME. Bản tích hợp được dựng lại từ đặc tả, chưa có xác nhận tương đương hoàn toàn với bản dùng trong khảo sát ban đầu. Phân loại cà phê dùng V6A. Việc một mô hình có trong mã nguồn chưa xác nhận mô hình đó đang chạy trên từng thiết bị.

Khi lập yêu cầu, dịch vụ lưu mã mô hình, phiên bản, thông tin kiểm tra tính toàn vẹn, chế độ đo và danh sách tham chiếu. Mẫu tham chiếu phải thuộc người dùng có quyền, cùng chế độ đo, đã hoàn tất, đã đăng ký và liên kết với hồ sơ còn hoạt động, có sự đồng ý sử dụng dữ liệu.

Trước khi tính điểm, dịch vụ kiểm tra lại quyền truy cập và loại mẫu trùng mã hoặc trùng nội dung với truy vấn. Nếu người tham gia rút lại sự đồng ý sau khi tạo yêu cầu, mẫu của họ sẽ bị bỏ qua. Sau khi tính, dịch vụ đối chiếu lại mã băm để phát hiện thay đổi dữ liệu trong thời gian xử lý.

### b) Tổng hợp theo hồ sơ và trả kết quả

Gallery Z+BME tính điểm theo từng mẫu trước khi gộp theo người. Nếu một hồ sơ có nhiều mẫu tham chiếu, hệ thống giữ mẫu có điểm cao nhất trong danh sách đã xếp hạng. Cách này tránh việc một người chiếm nhiều vị trí hiển thị. Tuy nhiên, hồ sơ có nhiều mẫu vẫn có nhiều cơ hội đạt điểm cao hơn. Khi đánh giá, nhóm cần ghi số mẫu của từng người.

**Bảng 4.11. Các trạng thái cần phân biệt khi nhận diện bằng Gallery Z+BME**

| Trạng thái | Điều kiện | Ý nghĩa khi hiển thị |
| --- | --- | --- |
| RANKED_ONLY | Một hồ sơ đứng đầu duy nhất | Trả người gần nhất và danh sách xếp hạng |
| UNCERTAIN | Nhiều hồ sơ đồng hạng đầu trong sai số cho phép | Không chốt một người thắng |
| NO_REFERENCE | Không còn mẫu tham chiếu phù hợp | Kiểm tra hồ sơ và mẫu đăng ký |
| UNAVAILABLE | Đầu vào hoặc tài nguyên xử lý không đáp ứng yêu cầu | Nêu lý do và giữ nguyên dữ liệu đo |

Theo thiết kế giao diện, ứng dụng hiển thị tối đa ba hồ sơ sau khi xếp hạng. Bộ tính điểm cần toàn bộ gallery hợp lệ để xác định trung bình và độ lệch chuẩn. Nếu chỉ giữ sẵn ba mẫu trước khi chuẩn hóa, điểm Gallery Z có thể thay đổi.

---

## 4.5.8. Nhận diện người ngoài gallery

### a) Phân biệt xếp hạng và xác minh

Trong bài toán tập đóng, giả thiết đặt ra là người cung cấp mẫu đã đăng ký. Mục tiêu là tìm đúng người trong danh sách. Trong bài toán tập mở, người cung cấp mẫu có thể chưa từng đăng ký. Khi đó, việc đứng đầu danh sách mới trả lời câu hỏi ai gần nhất, chưa cho biết độ giống có đủ để chấp nhận danh tính hay không.

Xét trường hợp hai mẫu chuẩn có điểm tương đồng lần lượt 0,90 và 0,80. Sau chuẩn hóa Gallery Z, hai giá trị trở thành +1 và −1. Nếu điểm giảm xuống 0,20 và 0,10, hai giá trị chuẩn hóa vẫn là +1 và −1. Ví dụ giả định này cho thấy chỉ dùng thứ hạng hoặc điểm tương đối có thể làm mất thông tin về mức giống tuyệt đối.

### b) Thiết kế tiêu chí đánh giá

Gọi Nq là số truy vấn của người đã đăng ký và Nl là số truy vấn của người ngoài nhóm. Tại mỗi ngưỡng, nhóm cần đếm riêng số lượt người quen được chấp nhận đúng tên, số lượt bị nhầm sang người khác, số lượt bị từ chối và số lượt người lạ được gán tên.

```text
CCR = số lượt quen được chấp nhận đúng tên / Nq
FPIR = số lượt người lạ bị gán tên / Nl
```

Khi tăng ngưỡng chấp nhận, FPIR có thể giảm nhưng nhiều người quen cũng có thể bị từ chối. Vì vậy, cần báo cáo CCR tại mức FPIR đã định trước. Diện tích dưới đường cong CCR theo FPIR (OSCR) mô tả kết quả trên nhiều ngưỡng, còn một hệ thống vận hành cần kết quả ở đúng ngưỡng được chọn.

### c) Kiểm định ngưỡng trên phiên mới

Trong 13 truy vấn đã đối chiếu, cả ba người đều có mẫu tham chiếu nên Nl = 0. FPIR không xác định trên tập này. Chẳng hạn, việc xếp sai D2 thành T ngày 18/12 là một lỗi giữa hai người đã đăng ký. Kết quả đó không cho biết hệ thống có từ chối một người chưa từng đăng ký hay không.

Để kiểm định, nhóm cần tách các phiên dùng chọn ngưỡng khỏi các phiên báo cáo kết quả. Mỗi phiên kiểm định cần có lượt của người đã đăng ký và lượt của người ngoài danh sách. Sau khi cố định ngưỡng, nhóm ghi lại cả điểm gốc, điểm sau chuẩn hóa và quyết định cuối cùng. Trong Product, trạng thái đồng hạng chỉ phản ánh việc chưa xác định được người đứng đầu.

---

## 4.5.9. Phân loại cà phê

### a) Dữ liệu và cửa sổ thời gian

Ứng dụng cho phép phân tích một lượt mới hoặc một lượt đã lưu phù hợp với tác vụ cà phê. Mô hình V6A sử dụng bốn điện áp A0–A3 và điện trở khí BME688. Khác với nhận diện người, việc phân loại một lượt không cần danh sách mẫu tham chiếu của người dùng.

Mỗi kênh lấy trung vị pha nền làm mốc b. Điện áp được chuyển thành phần trăm thay đổi 100 × (E − b)/|b|. Điện trở khí được chuyển thành 100 × ln(E/b). Thuật toán lấy trung vị trong sáu cửa sổ có biên tại giây 0, 15, 35, 55, 75, 95 và 115. Mỗi cửa sổ bao gồm biên trái và loại biên phải. Cần đủ ít nhất 80% số điểm dự kiến trong từng cửa sổ.

### b) Bảy đặc trưng của V6A

Bốn đặc trưng đầu là giá trị lớn nhất trong sáu trung vị của từng kênh điện áp. Đặc trưng thứ năm là mức giảm mạnh nhất của điện trở khí sau khi đổi dấu chuỗi trung vị. Cách lấy cực trị trên các đoạn giúp giảm ảnh hưởng của một điểm đơn lẻ và không buộc các cảm biến đạt đỉnh cùng lúc.

Hai đặc trưng còn lại mô tả tương quan giữa A0 với A3 và Gas trong một cửa sổ chung. Gọi a và g lần lượt là đáp ứng A3 và Gas trong cửa sổ i. Thuật toán tìm cửa sổ có giá trị H lớn nhất.

```text
H(i) = min[max(0, a)/1,9548, max(0, −g)/2,5091]
```

Hai hệ số trong mẫu số được ước lượng từ tập huấn luyện. Phép lấy giá trị nhỏ hơn buộc cả A3 tăng và Gas giảm mới tạo được mức đồng thuận lớn. Gọi A0, A3 và Gas là ba đáp ứng có dấu tại cửa sổ đã chọn. Hai đặc trưng chênh lệch được tính theo công thức

```text
f₆ = max(0, 0,5 × A0 − A3)          f₇ = max(0, 1,5 × A0 + Gas)
```

Ở công thức thứ hai, Gas giữ dấu của log tỷ số. Khi điện trở giảm, Gas âm. Việc đổi dấu để tìm đỉnh giảm ở bước trước không được áp dụng lần nữa cho đặc trưng này.

### c) Mô hình hồi quy logistic

Sau chuẩn hóa bảy đặc trưng bằng trung bình và độ lệch chuẩn lưu trong mô hình, V6A tính điểm tuyến tính L. Hệ số chặn của bản bàn giao xấp xỉ −0,75847. Hệ thống sử dụng trực tiếp dấu của L để xét lớp dương.

```text
L = −0,75847 + Σᵢ wᵢ × (fᵢ − μᵢ) / sᵢ
```

---

### d) Vùng chưa chắc chắn và ví dụ trên dữ liệu đã thu

Nếu L > 0, V6A trả kết quả có dấu hiệu cà phê. Nếu L ≤ 0, hệ thống kiểm tra thêm hai tỷ số đáp ứng trên nhiễu theo hướng tăng của A0 và hướng giảm của Gas. Mức nhiễu dùng 1,4826 lần trung vị độ lệch tuyệt đối của nền đã biến đổi, có áp dụng sàn cho từng kênh.

Khi L ≤ 0 và cả hai tỷ số đều đạt ít nhất 6, hệ thống trả kết quả chưa chắc chắn. Nếu không thỏa điều kiện này, hệ thống trả về không phát hiện cà phê. Một lượt không đủ dữ liệu có trạng thái riêng, tránh diễn giải việc thiếu tín hiệu thành kết quả âm.

**Bảng 4.12. Tính điểm V6A trên lượt có nhãn cà phê ngày 19/12/2026**

| Đặc trưng | Giá trị đầu vào | Trọng số | Đóng góp sau chuẩn hóa |
| --- | --- | --- | --- |
| Đỉnh A0 | 0,6490 | 0,2043 | −0,1671 |
| Đỉnh A1 | 5,2006 | 0,1492 | +0,7230 |
| Đỉnh A2 | 0,2203 | −0,4111 | +0,1829 |
| Đỉnh A3 | 10,4064 | 0,4023 | +0,7616 |
| Mức giảm Gas | 1,2588 | 0,7489 | −0,4006 |
| Chênh lệch A0 và A3 | 0,0000 | −0,1848 | +0,0658 |
| Chênh lệch A0 và Gas | 0,0000 | −0,5119 | +0,3150 |

Cộng bảy đóng góp và hệ số chặn theo số liệu chưa làm tròn cho L = 0,72215. V6A trả kết quả có dấu hiệu cà phê. Hai đặc trưng cuối có giá trị gốc bằng 0 nhưng vẫn đóng góp sau khi trừ trung bình tập huấn luyện. Giá trị 0,72215 là điểm tuyến tính, không được diễn giải thành độ tin cậy 72,215%.

### e) Trả kết quả về ứng dụng

Bộ xử lý ánh xạ ba quyết định hợp lệ sang DETECTED, NOT_DETECTED và UNCERTAIN. Khi dữ liệu đầu vào không tương thích hoặc thiếu gói mô hình, ứng dụng nhận trạng thái lỗi tương ứng. Đầu ra của nhánh cà phê cung cấp thông tin về mẫu đang đo và không thay đổi danh tính đã đăng ký.

Theo mô tả vận hành của nhóm, đèn LED trên Raspberry Pi có thể được dùng để báo kết quả cà phê. Trong mã Product được đối chiếu, dịch vụ LED hiện gắn với tác vụ nhận diện người. Việc dùng đèn cho phân loại cà phê cần được xác nhận trên đúng phiên bản chương trình chạy tại thiết bị.

---

# Phụ lục đối chiếu kết quả và mã nguồn

## Ma trận dự đoán trên 13 truy vấn

Bảng dưới đây dùng một chuẩn đầu tiên cho từng người trong mỗi phiên. D, P, T là mã ẩn danh của ba người. Chữ cái đầu trong cột lượt thử là nhãn thật. Mỗi ô kết quả là dự đoán đứng đầu của một phương pháp.

| Ngày | Lượt thử | V3 | V4 | Features36 | Gallery Z+BME |
| --- | --- | --- | --- | --- | --- |
| 04/12 | D2 | D | D | D | D |
| 04/12 | P2 | D | T | P | P |
| 04/12 | T2 | D | T | D | T |
| 04/12 | T3 | D | T | D | T |
| 18/12 | D2 | T | T | T | T |
| 18/12 | P3 | T | T | T | T |
| 18/12 | T2 | T | T | P | T |
| 19/12 | D2 | T | P | D | P |
| 19/12 | P2 | D | P | T | D |
| 19/12 | P3 | P | P | D | P |
| 19/12 | D3 | P | P | D | P |
| 19/12 | P4 | P | D | D | D |
| 19/12 | T2 | T | T | D | T |
| Tổng đúng | 13 lượt | 5 | 7 | 4 | 7 |

## Nguồn kiểm tra trong dự án

Các đường dẫn ở ba dòng đầu tính từ runtime/pi_demo_review. Những dòng còn lại tính từ thư mục gốc của dự án.

| Thành phần | Vị trí triển khai hoặc dữ liệu đối chiếu |
| --- | --- |
| Ba nhánh cơ sở | BAN_GIAO_ROBONOSE_3_MODELS/preprocess.py, predict.py và handoff_core/core.py trong cùng gói |
| Ghép điểm và BME | robonose_s3/handoff_bme.py và product/ai_extensions/gallery_z_bme/runtime.py |
| Chính sách Product | product/backend/services/registry.py, ai.py, model_worker.py và result_led.py |
| Phân loại cà phê | coffee/handover_top3/coffee/predict_v6.py |
| Phiên và mẫu chuẩn | runtime/session_quality/results.json và runtime/oneshot_j3/20261220_061823_976193/timeline.json |

