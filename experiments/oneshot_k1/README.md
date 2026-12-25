# RoboNose · Cải thiện Gallery và V4 trên từng phiên đo

**Quyết định ngày 20/12/2026.** Giữ Gallery và V4 để demo. K1 đạt 4/4 ngày 04 nhưng cho đúng cùng 13 nhãn với Gallery. K2 cải thiện 4 lượt trên 240 dự đoán khi đổi chuẩn so với V4 nhưng mất một lượt đúng trong demo. K3 học từ dữ liệu cũ, điểm thấp và có dấu hiệu phụ thuộc quá nhiều vào một nhánh. Không thay model trên Pi.

## 1. Phạm vi và chống học thuộc

Mọi mã mới nằm trong thư mục này. Chương trình sao chép bundle đóng băng vào thư mục riêng cho từng lần chạy. Mã mới gọi bản sao để lấy vector, không ghi vào bộ mã hóa gốc. Không cập nhật CNN, firmware, dashboard, bộ chuẩn hay kết quả trước. Kiểm tra hash bundle và raw trước/sau. Khi tái lập cần thư mục runtime/pi_demo_review/BAN_GIAO_ROBONOSE_3_MODELS và danh mục cùng dự đoán của lần chạy J3 20261220_061823_976193.

Mỗi phiên tạo bộ chuẩn mới. Mỗi người góp một lượt thật. Không dùng tên, giờ, thứ tự hoặc nhãn người làm đặc trưng. Dự đoán theo ba chỉ số ẩn danh rồi mới ghép nhãn. Không cập nhật từ truy vấn. Giữ tất cả các mẫu hợp lệ, kể cả mẫu bất ổn hoặc nhầm với điểm cao.

- **A** là demo. Đăng ký lượt đầu của từng người, chỉ chấm lượt bắt đầu sau khi cả ba chuẩn đã đo xong.
- **B** chấm mọi mẫu thường còn lại. Thêm Phúc 2 ngày 18, đo trước Tài 1.
- **C** thay chuẩn theo 12, 12 và 24 tổ hợp ngày 04, 18 và 19. Tái sử dụng 23 lượt, không có 240 quan sát độc lập.
- K1, K2 không học trọng số từ nhãn. K3 chỉ fit trên 01–03/12. Dữ liệu 04, 18, 19 đã được quan sát khi thiết kế nên các phép so sánh là hồi cứu. Chưa kiểm chứng trên phiên mới, không khẳng định lịch sử học encoder cũ hoàn toàn tách người thử.

## 2. Kết quả theo phiên

| Model | A ngày 04 | A ngày 18 | A ngày 19 | A tổng | B tổng | C ngày 04 | C ngày 18 | C ngày 19 | C tổng |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Gallery Z+BME | 4/4 | 1/3 | 2/6 | 7/13 | 8/14 | 34/48 | 20/48 | 60/144 | 114/240 |
| V4 | 3/4 | 1/3 | 3/6 | 7/13 | 8/14 | 28/48 | 24/48 | 65/144 | 117/240 |
| K1 | 4/4 | 1/3 | 2/6 | 7/13 | 8/14 | 35/48 | 20/48 | 61/144 | 116/240 |
| K2 | 3/4 | 1/3 | 2/6 | 6/13 | 7/14 | 29/48 | 23/48 | 69/144 | 121/240 |
| K2_mix | 4/4 | 1/3 | 1/6 | 6/13 | 7/14 | 31/48 | 23/48 | 59/144 | 113/240 |
| K3 | 1/4 | 1/3 | 3/6 | 5/13 | 6/14 | 16/48 | 24/48 | 61/144 | 101/240 |
| K3_prior | 3/4 | 1/3 | 1/6 | 5/13 | 6/14 | 35/48 | 22/48 | 56/144 | 113/240 |

Gallery lấy nhãn đã lưu từ lần chạy đối chứng Pi offline với cùng hash, bộ chuẩn và truy vấn. V4 được mã hóa lại và trùng đủ 240 nhãn. K1 không dùng quy tắc ưu tiên BME của Gallery. K2_mix là kiểm tra bổ sung khi ghép điểm, K3_prior là phép kiểm tra sau khi thấy K3 chỉ giữ V3.

| Ngày | Lượt | Gallery = K1 | V4 | K2 | K3 |
|---|---|---|---|---|---|
| 04 | Dương 2 | D | D | D | D |
| 04 | Phúc 2 | P | T | T | D |
| 04 | Tài 2 | T | T | T | D |
| 04 | Tài 3 | T | T | T | D |
| 18 | Dương 2 | T | T | P | T |
| 18 | Phúc 3 | T | T | T | T |
| 18 | Tài 2 | T | T | T | T |
| 19 | Dương 2 | P | P | P | T |
| 19 | Phúc 2 | D | P | P | D |
| 19 | Phúc 3 | P | P | T | P |
| 19 | Dương 3 | P | P | P | P |
| 19 | Phúc 4 | D | D | D | P |
| 19 | Tài 2 | T | T | T | T |

D/P/T lần lượt là Dương, Phúc, Tài. Gallery và V4 cùng sai năm lượt. Ngay cả nếu biết chọn nhãn đúng khi hai model bất đồng, chỉ đạt tối đa 8/13 khi giới hạn trong hai câu trả lời cũ. Tỷ lệ theo D/P/T của K1 là 1/4, 2/5, 4/4. K2 đạt 1/4, 1/5, 4/4. K3 đạt 1/4, 2/5, 2/4.

## 3. Kiến trúc và lý do thử

### K1 · Kiểm tra độ nhạy với việc ước lượng nền

Một xung ngắn trong nền có thể kéo độ lệch chuẩn và thay đổi cả đường đáp ứng. Với 60 giây nền, tạo 6 ước lượng bằng cách lần lượt không dùng một đoạn 10 giây để tính thống kê. Với mốc 30 giây của V3 và Features36, lần lượt bỏ một đoạn 5 giây khi tính mốc. Giữ ngữ cảnh nền thực của encoder và đủ 120 điểm EXPOSURE. Không sửa tín hiệu lưu trên đĩa. Features36 dùng 30 giây cuối WAIT theo cấu hình gốc, không giả định WAIT là khí sạch.

Ba nhánh giữ V3, V4 và Features36. Tính điểm gốc cùng 36 cặp biến đổi nền chuẩn × truy vấn. Lấy trung vị điểm từng ứng viên. Đo độ dao động sau khi trừ trung bình ba ứng viên trong từng phép so. Nếu độ tách ba điểm trung vị là s và độ dao động là j thì hệ số tin cậy là s/√(s²+j²). Nhân với tỷ trọng gốc 0,15/0,57/0,28, chuẩn hóa tổng rồi ghép các điểm đã chuẩn hóa theo ba người. Nếu không có độ tách thì báo lỗi. Không chuyển điểm sang xác suất.

| Thử thành phần | A | C |
|---|---:|---:|
| Ghép tỷ trọng cố định, không ưu tiên BME | 7/13 | 116/240 |
| Trung vị 37 điểm, giữ tỷ trọng | 7/13 | 118/240 |
| Chỉ V4 với trung vị 37 điểm | 6/13 | 119/240 |
| K1 đầy đủ | 7/13 | 116/240 |

Mức tăng của K1 so với Gallery ở C không đủ chứng minh phần điều chỉnh trọng số hữu ích. Trên A, chính hai mẫu đúng Tài 2 ngày 04 và Phúc 3 ngày 19 chỉ có 19/37 và 25/37 cách tính ủng hộ nhãn cuối. Sáu ca sai đều có 37/37. Không dùng chỉ số đồng thuận để tự động loại mẫu. 37 cách tính chia sẻ một lần đo, không độc lập.

### K2 · Giảm ảnh hưởng của những hướng thay đổi theo nền

Mỗi lần đăng ký, lấy chênh giữa sáu vector khi thay đổi cách tính nền và vector gốc của chính lượt đó. Ghép 18 chênh lệch của ba chuẩn rồi phân rã SVD. Với λ là bình phương trị riêng suy biến của từng hướng, đặt τ bằng tổng λ² chia tổng λ. Nhân tọa độ theo mỗi hướng với √(τ/(τ+λ)). Hướng không dao động được giữ nguyên. Không dùng truy vấn để học phép chiếu. K2 dùng cosine trên V4 đã chiếu, K2_mix làm tương tự cho ba nhánh và ghép theo tỷ trọng cũ.

K2 sửa 10 và làm sai thêm 6 lượt so với V4 trên C. Riêng ngày 19 là sửa 9 và mất 5. Tuy nhiên trên A, K2 không sửa được lượt nào và làm Phúc 3 ngày 19 bị gọi là Tài. Hướng thay đổi theo nền có thể đồng thời mang thông tin nhận diện. Kết quả C cao hơn không đủ để quyết định dùng K2.

### K3 · Học năm trọng số chung

Chỉ sử dụng các phiên có ít nhất hai người từ tập phát triển. Có 25 lần đo, 3 phiên và 390 tổ hợp truy vấn, chuẩn đúng, chuẩn sai. Phiên chỉ có Sơn không tạo được cặp khác người. Các tổ hợp dùng lại lượt đo nên cỡ mẫu thực nhỏ. Đã loại giao hash giữa tập học và tập chấm.

Dùng cosine V3, ba cosine thành phần V4 và âm khoảng cách Features36. Chia theo IQR điểm từng nhánh trên dữ liệu phát triển. Học năm trọng số không âm với mất mát logistic trên chênh điểm đúng và sai, cân bằng phiên và cặp danh tính. Điều chuẩn L2 hệ số 1, không dò tham số. K3 dùng tâm phạt bằng 0, K3_prior dùng tỷ trọng gốc của các thành phần.

K3 chỉ còn trọng số V3 dương, vì vậy thực tế cùng thứ hạng với V3. K3_prior giữ tỷ trọng tương đối 33,4% V3, 49,2% nhánh trực tiếp V4, 17,4% Features36, hai nhánh hiệu chỉnh về 0. K3 dự đoán toàn Dương ngày 04 và toàn Tài ngày 18. Cả hai bản đạt 5/13. Chỉ năm hệ số vẫn có thể học sai khi người được đo thành cụm, thời gian chờ và điều kiện khác phiên đích.

## 4. Chất lượng tín hiệu và các ca khó

**04/12.** Nền A1 của Tài 2 có bước nhảy lớn nhất bằng 48,3 lần mức dao động điển hình (trung vị trị tuyệt đối sai phân, có sàn). Khi đổi cách tính nền, độ giống nhỏ nhất giữa embedding V4 và bản gốc là 0,958. K1 vẫn đúng nhưng chỉ hơn 19–18 theo số lượt ủng hộ. Không tự cắt xung hay bỏ mẫu.

**18/12.** Dương 1 nhạy với cách tính nền, cosine nhỏ nhất 0,855. Đổi sang Dương 2 đạt 0,991 nhưng số đúng V4 trên hai truy vấn chung vẫn 1/2. K1 gọi tất cả là Tài dù 37/37 cách tính nhất trí. Cả ba nhánh gốc đồng thuận sai ở Dương 2 và Phúc 3. Đổi trọng số đơn thuần không cứu được nếu mọi nhánh đều xếp cùng người sai đầu tiên.

**19/12.** Dương 1 có độ ổn định 0,9864, Dương 2 là 0,9860. Hai chỉ số gần bằng nhau, nhưng khi dùng Dương 2 thay Dương 1 thì V4 nhận đúng Dương 3 và làm sai Phúc 3. A3 cuối pha của Dương 1/2/3 lần lượt +7,69 / +27,75 / +26,62 mV. Tín hiệu ổn định bên trong một lượt chưa chắc đại diện cho người đó ở lượt khác. Tài 2 có chỉ số thấp 0,854 nhưng vẫn đúng với V4 và K1. Phúc 4 sau mẫu cà phê được K3 nhận đúng, song K3 phải đánh đổi các lỗi khác. Chưa thể quy nguyên nhân cho tồn dư.

**Thử chọn chuẩn theo độ ổn định.** Chỉ để phân tích, cho phép hai ứng viên của một người và giữ nguyên hai người khác. Chọn một chuẩn có cosine nhỏ nhất giữa các biến thể và vector gốc cao hơn. Chỉ chấm mẫu sau khi có cả hai lựa chọn. Bảy phép thay, 20 so sánh có lặp. Gallery, K1 và V4 cùng từ 12/20 xuống 11/20. K2 từ 10/20 xuống 9/20. Không áp dụng quy tắc chọn lại này cho demo.

Kiểm tra phụ của K1/K2 trên phiên 01/12 gồm Toàn, Châu và Tài không gộp vào bảng chính. WAIT 103–256 giây, đo theo cụm và chỉ còn một truy vấn sau khi đủ chuẩn. K1 đúng 4/9 và K2 đúng 3/9 khi chấm offline. Cả hai sai truy vấn duy nhất theo thời gian. Phiên này về sau dùng để fit K3 nên không coi là xác nhận độc lập.

## 5. Thử nghiệm tiếp theo

Dùng Gallery làm mốc và chạy song song K1 để xem độ nhạy, giữ nguyên nhãn trả về cho mọi lượt. Tập trung kiểm tra mức lặp giữa các lần đặt mẫu. Đo bốn vòng xen kẽ, giữ thời gian phục hồi đồng nhất, ghi mốc đặt mẫu, thêm blank đầu và giữa phiên. Chọn chuẩn vòng 1 trước khi chấm, khóa quyết định cho cả chín truy vấn. Dùng riêng vòng 3 và 4 để thay một chuẩn từ vòng 1 sang vòng 2, đối chiếu số lỗi mất và sửa theo người. Chưa có bằng chứng đủ mạnh để đổi model sản phẩm.

## 6. Chạy lại và thử từng mẫu

Từ thư mục gốc, chạy bằng PowerShell. Mỗi lần benchmark tạo thư mục mới. Chép đường dẫn in ở đầu ra vào biến $run nếu cần chạy audit cho lần khác.

```powershell
$ml = (Get-Content configs/paths.local.json -Raw | ConvertFrom-Json).web_model_python
& $ml -B -X utf8 -m unittest discover -s experiments/oneshot_k1 -p test_k.py -v
& $ml -B -X utf8 experiments/oneshot_k1/run.py
$run = 'runtime/oneshot_k1/20261220_064058_176615'
& $ml -B -X utf8 experiments/oneshot_k1/audit.py $run
```

Ví dụ chạy riêng Phúc 3 ngày 19 với ba chuẩn đầu bằng bản sao tạm, không cần tải model từ mạng. Lệnh có thể đổi K1 thành K2 hoặc K2_mix. Mỗi thư mục phải có metadata.json và raw.csv. Ba tên do người đăng ký cung cấp. Người vận hành phải chọn đúng một mẫu của từng người. Không suy danh tính từ tên thư mục.

```powershell
$timeline = Get-Content runtime/oneshot_j3/20261220_061823_976193/timeline.json -Raw -Encoding UTF8 | ConvertFrom-Json
$day = $timeline | Where-Object { $_.role -eq "test" -and $_.day -eq 19 } | Sort-Object start | ForEach-Object { Split-Path -Parent $_.path }
& $ml -B -X utf8 experiments/oneshot_k1/predict_trial.py --model K1 --ref Duong $day[0] --ref Phuc $day[1] --ref Tai $day[2] --query $day[5]
```

Đã chạy ví dụ, nhận Phuc với 25/37 cách tính nhất trí. Bốn kiểm thử đạt về dữ liệu lỗi, độc lập truy vấn và thứ tự chuẩn, phép chiếu không biến thiên, chặn fit trên tập chấm. Hai lần chạy cho kết quả blind, scored, calibration và diagnostics giống nhau từng byte. Audit kiểm tra cả 240 dự đoán trên 48 bộ chuẩn, hash bundle và raw. Thử trên Windows, chưa đo tài nguyên trên Pi.

[Model K1](model.py) · [K2](projection.py) · [K3](ranker.py) · [Kiểm nghiệm](run.py) · [Kiểm tra](audit.py) · [Dự đoán riêng](predict_trial.py) · [Bảng kết quả](../../runtime/oneshot_k1/20261220_064058_176615/audit.json) · [Dự đoán từng lượt](../../runtime/oneshot_k1/20261220_064058_176615/scored.json). Các tệp runtime chỉ có tại máy chạy.
