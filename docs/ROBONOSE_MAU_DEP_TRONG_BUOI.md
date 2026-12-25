# Chọn mẫu đẹp trong cùng buổi · RoboNose L2

**Ngày 19/12, G đúng 1/3 với chuẩn đầu, 2/3 với chuẩn mạnh nhất và 3/3 khi chọn ba chuẩn dễ phân biệt.** Cùng chấm Dương 3, Phúc 4, Tài 2. Nếu đăng ký xong sớm hơn một lượt và chấm thêm Phúc 3, G đúng 3/4. Đây là phân tích hồi cứu sau khi đã biết các lỗi của bộ dữ liệu này. Chỉ ngày 19 có nhiều bộ chuẩn cạnh tranh làm thay đổi dự đoán của G trong phép thử cuối. Cần thử lại trên phiên mới trước khi đổi model mặc định.

[Đối chiếu 85 cấu hình, từng mẫu và từng buổi](ROBONOSE_MAU_DEP_CHI_TIET.md) · [Đồ thị 5 kênh ngày 19](ROBONOSE_MAU_DEP_19.png) · [Chương trình chạy riêng](../experiments/session_quality/demo.py) · [Kiểm tra mọi tổ hợp trước đó](ROBONOSE_DOI_CHIEU_TUNG_MAU.md)

## 1. Mẫu nào đủ rõ?

Mỗi buổi độc lập. D là Dương, P là Phúc, T là Tài. Lấy A0–A3 theo mV và gas theo 100 × ln R. Trừ trung vị 30 giây cuối nền. Với mỗi kênh, chia EXPOSURE thành 12 đoạn 10 giây, lấy trung vị từng đoạn rồi lấy trung vị độ lớn của 12 giá trị. Chia cho độ lệch chuẩn nền 60 giây, có sàn 0,375 mV hoặc 0,1 đơn vị gas để tránh khuếch đại nền quá phẳng. Q là trung vị của năm tỷ số. Q ≥ 2 nghĩa là ít nhất ba trong năm kênh có đáp ứng điển hình đạt hai lần dao động nền đã áp sàn. Đây là mốc thử nghiệm, chưa hiệu chuẩn thành tiêu chuẩn đo.

| Buổi | Dương theo thứ tự đo | Phúc theo thứ tự đo | Tài theo thứ tự đo | Đủ rõ |
|---|---|---|---|---:|
| 04/12 | 5,26 · 5,14 | 15,78 · 9,07 | 5,03 · 2,68 · 2,73 | 7/7 |
| 18/12 | 4,09 · **1,45** | **1,38** · **0,62** · 3,26 | 4,65 · 2,13 | 4/7 |
| 19/12 | **1,53** · 4,17 · 3,26 | 2,08 · 2,41 · 4,12 · **1,54** | **1,91** · 6,85 | 6/9 |

In đậm là Q dưới 2. **Chỉ ngày 04 có đủ hai mẫu đạt mốc cho cả ba người.** Ngày 18 thiếu mẫu rõ của Dương và Phúc. Ngày 19 thiếu một mẫu rõ của Tài. Vẫn giữ các lượt yếu trong kết quả chính. Nếu chỉ nhận mẫu đạt mốc ở cả hai phía, không thể báo điểm ba người cho hai buổi sau.

### Hai mẫu nổi rõ nhất của từng người trong buổi

Giữ hai mẫu Q cao nhất mỗi người, thử đủ tám cách đảo mẫu chuẩn và mẫu thử độc lập giữa ba người. Có 24 quyết định lặp mỗi model trên sáu lượt đo. Cách chọn này nhìn toàn buổi và có thể dùng chuẩn đo sau. Bảng dùng để kiểm tra độ lặp lại của mẫu.

| Buổi | Hai mẫu mỗi người, Q cao trước | Gallery | V4 | K1 | Siam | G | Nhận xét |
|---|---|---:|---:|---:|---:|---:|---|
| 04 | D1 D2 · P1 P2 · T1 T3 | 22/24 | 20/24 | **24/24** | 6/24 | 21/24 | K1 đúng cả 8 cách đảo |
| 18 | D1 D2 · P3 P1 · T1 T2 | 7/24 | 10/24 | 7/24 | **20/24** | 9/24 | Siam đúng trọn 4/8 bộ |
| 19 | D2 D3 · P3 P2 · T2 T1 | 18/24 | 18/24 | 18/24 | 4/24 | 18/24 | K3_prior đạt 20/24, K2 đạt 19/24 |

## 2. Thử như demo, chốt chuẩn trước khi đoán

Giữ riêng lượt cuối của từng người. Chỉ đưa các lượt đã kết thúc trước truy vấn đầu tiên của bộ ba đó vào nhóm đăng ký. Mỗi người được chọn đúng một chuẩn. Lượt đã tham gia chọn chuẩn sẽ không được chấm lại trong cùng phép thử. Có chấm thêm tất cả điểm cắt trước đó ở phụ lục. Mỗi lượt được dự đoán độc lập, cho phép trùng đáp án.

**L1** so hai đặc trưng của đường tín hiệu. Một giữ biên độ và dấu sau trừ nền. Một trừ thêm trung bình thời gian của từng kênh để tập trung vào chiều biến thiên. Chia theo trung vị nhiễu nền từng kênh của các chuẩn, nén bằng asinh, chuẩn hóa độ dài, lấy trung bình hai cosine. Dùng L1 trực tiếp chỉ đúng 1/3 trên bộ ba cuối ở cả ba ngày. Không đề xuất dùng riêng.

**L2** dùng hai đặc trưng đó để chọn chuẩn. Lọc Q ≥ 2 trong từng nhóm đăng ký. Nếu không còn mẫu, lấy Q cao nhất của người đó và gắn cờ yếu. Chuẩn hóa bằng nhiễu nền của nhóm đăng ký, thử mọi bộ ba hợp lệ, chọn bộ có độ giống nhau lớn nhất giữa hai người thấp nhất. Nếu hòa thì ưu tiên độ giống trung bình thấp hơn. Không dùng truy vấn hay điểm dự đoán để chọn. Model nhận diện sau đó chỉ thấy ba chuẩn. G dùng encoder V4 đóng băng, trừ tâm ba vector chuẩn khỏi cả chuẩn và truy vấn rồi so cosine. L2 không huấn luyện lại encoder.

| Buổi | Lượt thử cuối D/P/T | Chuẩn L2 | Gallery đầu → L2 | V4 đầu → L2 | G đầu → Q cao nhất → L2 | Siam đầu → L2 |
|---|---|---|---:|---:|---:|---:|
| 04 | D2 P2 T3 | D1 P1 T1 | 3 → 3 | 2 → 2 | 2 → 2 → 2 | 1 → 1 |
| 18 | D2 P3 T2 | D1 P1 T1 | 1 → 1 | 1 → 1 | 1 → 1 → 1 | 3 → 3 |
| 19 | D3 P4 T2 | D2 P2 T1 | 1 → 2 | 1 → 2 | **1 → 2 → 3** | 1 → 2 |

Mỗi số trên tối đa 3. Ngày 04 chấm cả T2 ngoài bộ ba thì K1 và Gallery đều đúng 4/4. Ngày 18 P1 và P2 đều yếu. L2 giữ P1, G vẫn gọi cả ba là Tài. Ngày 19 T1 dưới ngưỡng nhưng là chuẩn Tài duy nhất trước T2. Không được dùng T2 làm chuẩn để tính điểm T2.

## 3. Ngày 19 · vì sao Phúc 2 tốt hơn Phúc 3 khi làm chuẩn?

![Đáp ứng sau trừ nền của ba người](ROBONOSE_MAU_DEP_19.png)

D2 và D3 có A3 đi lên gần nhau. P3 tuy mạnh, đường A3 đi xuống giống T1, cả hai còn có A1 dương. Trong sáu lượt đăng ký, độ giống L1 của P3 và T1 khoảng 0,81, trong khi P2 và T1 khoảng 0,08. Dùng P2 đưa độ giống lớn nhất của ba cặp xuống 0,17. P2 và P4 cùng có A1 âm, A3 cuối pha gần nền, nhưng gas khác dấu. Đây là diễn giải tín hiệu quan sát được, chưa tách được nguyên nhân vật lý.

| Số lượt thường dùng để đăng ký | Chuẩn L2 | Các lượt còn lại theo thời gian | G với chuẩn đầu | G với L2 | Lỗi G với L2 |
|---:|---|---|---:|---:|---|
| 3 | D1 P1 T1 | D2 P2 P3 D3 P4 T2 | 3/6 | 3/6 | D2→P, D3→P, P4→D |
| 4 | D2 P1 T1 | P2 P3 D3 P4 T2 | 3/5 | 3/5 | P3→T, P4→T |
| 5 | D2 P2 T1 | P3 D3 P4 T2 | 2/4 | **3/4** | P3→D |
| 6 | D2 P2 T1 | D3 P4 T2 | 1/3 | **3/3** | Không |

Khi dùng 5 lượt đăng ký, G sửa D3 và P4 nhưng mất P3. Khi dùng 6 lượt, P3 là ứng viên đăng ký, không còn là truy vấn. Nếu chỉ chấm truy vấn Q ≥ 2 ở mốc 6, G đúng 2/2 nhưng bỏ mất Phúc. G nhận đúng P4 dù Q chỉ 1,54, điểm Phúc 0,192 so với Tài 0,126, chênh 0,066. Mẫu yếu vẫn có thể nhận được, kết quả này sát nhau.

**Độ nhạy.** Với sáu ứng viên ngày 19, bỏ lọc Q hoặc dùng ngưỡng 1,5 hay 2 đều chọn D2 P2 T1. Nâng mốc lên 2,5 hoặc 3 loại P2, chọn P3 và G còn 2/3. Đóng góp chính trong buổi này đến từ độ tách biệt của các chuẩn. Không tự loại mẫu dựa trên Q. Bộ dữ liệu đã được xem khi xây dựng L2, việc chọn model tốt nhất theo từng ngày cũng không thể áp dụng trước khi biết đáp án.

## 4. Cách dùng ở buổi tiếp theo

Nên thử đăng ký hai lượt có xác nhận cho mỗi người, sau đó khóa đúng một chuẩn bằng L2 và chấm tất cả lượt mới. Giữ nguyên G để so với G dùng chuẩn đầu trên cùng truy vấn. Nếu chương trình báo weak thì ghi nhận và đo thêm khi có thể. Không cập nhật chuẩn bằng nhãn model đoán. Ba buổi hiện tại chưa có buổi nào đủ hai lượt đăng ký và một lượt thử cho cả ba người.

Mã độc lập ở [experiments/session_quality](../experiments/session_quality). Chương trình chỉ đọc các thư mục chứa metadata.json và raw.csv. Thay các đường dẫn minh họa bằng folder trong cùng buổi. Có thể bỏ toàn bộ tham số query để xem trước ba chuẩn được chọn. Chương trình chặn truy vấn trùng, khác buổi hoặc đo trước khi kết thúc đăng ký.

```powershell
$ml = (Get-Content configs/paths.local.json -Raw | ConvertFrom-Json).web_model_python
& $ml -B -X utf8 experiments/session_quality/demo.py --ref D "D1" --ref D "D2" --ref P "P1" --ref P "P2" --ref T "T1" --ref T "T2" --query "luot_moi"
```

Để tái lập báo cáo với dữ liệu tại máy và bảng session_sweep đã tạo trước đó, chạy từ gốc dự án.

```powershell
$ml = (Get-Content configs/paths.local.json -Raw | ConvertFrom-Json).web_model_python
& $ml -B -X utf8 experiments/session_quality/run.py
& $ml -B -X utf8 experiments/session_quality/check.py
& $ml -B -X utf8 experiments/session_quality/report.py
```

G và V4 được chạy lại từ raw và đối chiếu khớp 240/240 trường hợp mỗi model. 80 cấu hình cũ còn lại dùng dự đoán đã lưu. L1 và hai nhánh thành phần tính mới. Kiểm tra sáu thời điểm khóa chuẩn, đảo thứ tự đầu vào, mẫu trùng và khác phiên đã đạt trên máy. [JSON chi tiết cục bộ](../runtime/session_quality/results.json). Chưa đo phần cứng mới, chưa thay code hay trọng số trên Pi.
