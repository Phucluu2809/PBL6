# So sánh 6 cách nhận diện trên một lần đo 40–40–120

Xem [bảng xếp hạng trên 17 lượt cũ](BANG_XEP_HANG.md). Để xếp hạng trên mẫu mới, dùng --expect với từng --query. Terminal và trường ranking trong JSON xếp theo số lượt đúng trong lần chạy hiện tại. Những bản bằng điểm cùng hạng. Bảng cho lượt mới không dùng kết quả mô phỏng cũ để phân hạng.

Gói Python chạy offline. Dùng chung một bộ chuẩn cho 4 biến thể mới và 2 bản đối chứng. Gói không mở COM và không thay đổi firmware hay giao diện web. Cần Python 3.11 với NumPy theo requirements.txt. Các lệnh PowerShell dưới đây chạy trong thư mục vừa giải nén. Đổi đường dẫn Python nếu chuyển máy.

## Thử nhanh

```powershell
$py = 'D:/PBL6/.venv/Scripts/python.exe'
& $py -B -X utf8 run.py verify
& $py -B -X utf8 run.py demo
& $py -B -X utf8 test_compare.py
```

Demo dùng 3 người mô phỏng. Để chạy mẫu thật, thay các đường dẫn ví dụ bằng thư mục lượt chứa raw.csv và metadata.json. Mỗi lượt cần xuất xong ở trạng thái HARDWARE COMPLETE. Đưa ít nhất 2 người khác nhau vào bộ chuẩn.

```powershell
& $py -B -X utf8 run.py compare --ref D "D:/mau/D1" --ref P "D:/mau/P1" --ref T "D:/mau/T1" --query "D:/mau/D2" --expect D --query "D:/mau/P2" --expect P --out lan1.json
```

Bỏ toàn bộ --expect khi chưa biết nhãn. Nếu có nhãn, ghi một --expect cho từng --query theo đúng thứ tự. Chỉ dùng nhãn để chấm kết quả. --out lưu chi tiết từng cặp vào tệp mới. --json in chi tiết ra terminal. Tên giống nhau trong nhiều --ref cho phép L2 chọn một chuẩn của người đó theo chất lượng và độ tách biệt. Không dùng một lượt cho cả hai vai trò. Có thể thử chéo phiên hoặc không theo thứ tự thời gian.

## Đăng ký một lần rồi thử nhiều lần

```powershell
& $py -B -X utf8 run.py enroll --ref D "D:/mau/D1" --ref P "D:/mau/P1" --ref T "D:/mau/T1" --save phien1.json
& $py -B -X utf8 run.py predict --session phien1.json --query "D:/mau/T2" --expect T
```

Tạo lại bộ chuẩn từ các thư mục lượt gốc khi dùng gói này. Tệp phiên riêng của J3 55 hoặc 120 không chứa đủ đặc trưng cho cả 6 cách. Giữ tệp phiên và kết quả ở máy của bạn vì chúng chứa đặc trưng, nhãn hoặc đường dẫn. Hàm Python variants.preview(snapshot, record) nhận bản sao lịch sử sau EXPOSURE để chấm trong lúc recovery nếu ứng dụng gọi hàm này.

## Đọc kết quả

Mỗi cột là người thắng trong nhóm đã đăng ký. Mô hình luôn chọn một người, kể cả khi mẫu lạ. Dấu * báo Q dưới 2. Trong JSON, margin dương nghiêng về người bên trái, âm nghiêng về bên phải. Giá trị gần 0 cho thấy cặp khó phân biệt. Margin không phải xác suất.

Lấy mốc 0 khi vào WAIT_EXPOSURE. Dùng 40 giây nền ngay trước mốc đó, 40 giây đầu sau mốc đó và 120 giây tiếp theo. Đặt mẫu ngay đầu WAIT. Đầu hút ở SAMPLE, PWM 80%, đủ 200 điểm 1 Hz. Gói kiểm tra cả đoạn WAIT. Với bản ghi WAIT 90 giây, 50 giây cuối WAIT nằm trong cửa sổ 120 giây. Không dùng recovery. Nếu thao tác thực tế khác, kết quả cắt dữ liệu cũ chỉ có tính tham khảo.

| Bản | Cách so | Đúng | Giữ đủ 11 khi trễ 0–5 s | Giữ đủ 11 khi dịch cửa sổ ±5 s |
| --- | --- | --- | --- | --- |
| J3_55 | Trung vị 55 đoạn | 12/17 | 17/36 | 53/121 |
| J3_120 | Hiệu chuẩn theo từng giây | 12/17 | 32/36 | 99/121 |
| Align | Tìm độ lệch chung cho 5 kênh trong ±5 giây, có phạt độ lệch | 12/17 | 29/36 | 93/121 |
| Motion | Thêm thay đổi của trung bình trượt 10 giây ở hai khoảng 10 và 30 giây | 12/17 | 18/36 | 68/121 |
| Contrast | Thêm chênh lệch 10 cặp kênh sau chuẩn hóa và nén asinh | 12/17 | 31/36 | 97/121 |
| Onset | Thêm đáp ứng trong 40 giây WAIT | 12/17 | 22/36 | Không áp dụng |

Các bản mới dùng thang và độ lặp lại theo kênh lấy trung vị từ hiệu chuẩn J3 120. Motion, Contrast và Onset cộng 90% điểm so cặp từ 120 giây chính với 10% điểm phụ. Lần đầu dùng lần lượt 30%, 35%, 25% điểm phụ chỉ đúng 10, 10, 11 lượt. Đã giảm các trọng số sau khi xem bộ 17 lượt nên cần đánh giá lại bằng phiên mới. Không học thêm tham số J3 hoặc thay mẫu chuẩn theo nhãn truy vấn.

Bộ 17 lượt từ ngày 4, 18, 19, 21 tháng 12 có 11 lượt J3 55 nhận đúng trước khi cắt. Cả 6 cách cùng sai 19/T2, 21/D04, 21/D09, 21/D12 và 21/L13. Tệp results/trials.csv ghi từng lượt. Bộ này đã được dùng nhiều lần để thử cấu hình. Các phép dịch thời gian đều tái sử dụng dữ liệu cũ.

- delay mô phỏng đặt trễ bằng cách dịch toàn bộ đoạn 200 giây về trước 0–5 giây, dùng điểm nền có thật. Giả định tiếp xúc từ đầu WAIT đã được xác nhận cho phiên 21.
- window giữ nguyên nền và dịch riêng cửa sổ 120 giây từ −5 đến +5 giây. Bỏ qua Onset vì dịch sớm sẽ trùng điểm với đoạn WAIT.
- all11 trong results/summary.csv đếm số tổ hợp giữ đủ 11 lượt gốc khi nhóm chuẩn và mẫu thử dịch riêng. worst tính trên 17 lượt. independent_mean cho phép mỗi chuẩn và mẫu thử lệch độc lập rồi cộng tỷ lệ đúng của từng lượt, tối đa 17. always_correct đếm số lượt luôn đúng trong phép dịch độc lập.

Để so sánh tiếp, giữ nguyên bộ chuẩn trong từng phiên, ghi nhãn trước khi xem kết quả và tính tất cả lượt hợp lệ, kể cả lượt cả 6 cách cùng sai.
