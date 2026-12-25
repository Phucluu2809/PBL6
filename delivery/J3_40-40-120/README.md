# J3_40-40-120

Gói nhận diện độc lập cho RoboNose S3, chạy bằng Python 3.11 và NumPy. Mô hình dùng 55 đoạn trên 5 kênh, tổng cộng 275 đặc trưng. Tham số J3 giữ nguyên từ bản 55 đoạn. Gói gồm mã Python, tham số, kiểm thử và ví dụ mô phỏng. Không kèm dữ liệu cá nhân, firmware hay giao diện web.

## Chạy thử trên Windows

Giải nén ZIP rồi mở PowerShell trong thư mục chứa `run.py`. Dùng Python của môi trường có NumPy. Nếu chuyển sang máy khác, thay đường dẫn ở dòng đầu và cài thư viện từ `requirements.txt` vào môi trường đó.

```powershell
$python = 'D:\PBL6\.venv\Scripts\python.exe'
& $python -B -X utf8 run.py verify
& $python -B -X utf8 run.py demo
& $python -B -X utf8 test_profile.py
```

## Đăng ký và chấm mẫu

Thay đường dẫn ví dụ bằng thư mục từng lượt chứa `metadata.json` và `raw.csv` đã xuất hoàn chỉnh. Tạo bộ chuẩn mới bằng chính gói này. Có thể dùng lại bản ghi cũ đủ dữ liệu. Không dùng trực tiếp tệp chuẩn đã mã hóa bởi gói khác.

```powershell
& $python -B -X utf8 run.py check 'D:\Mau\A1' 'D:\Mau\B1'
& $python -B -X utf8 run.py enroll --ref A 'D:\Mau\A1' --ref B 'D:\Mau\B1' --save phien.json
& $python -B -X utf8 run.py predict --session phien.json --query 'D:\Mau\Thu1'
```

Lặp `--ref` với cùng tên để L2 chọn một chuẩn trong nhiều ứng viên. Dùng ít nhất hai tên. Lặp `--query` để thử nhiều mẫu. Chọn tên tệp mới nếu `phien.json` đã tồn tại. Mặc định cho phép khác phiên, khác lần khởi động và mẫu thử thu trước chuẩn. Gói chặn tự đối sánh, kể cả ứng viên đăng ký không được chọn.

`winner` là người đứng đầu trong nhóm. `votes` là số phiếu và `Q` là điểm chất lượng tín hiệu. J3 luôn chọn trong nhóm nếu chấm được. Chưa có ngưỡng xác nhận người lạ. Kết quả khác phiên chỉ dùng để khảo sát.

## Cửa sổ đo

Lấy đầu WAIT_EXPOSURE trên đồng hồ thiết bị làm giây 0. Đặt mẫu ngay đầu WAIT. Giữ bơm 80% và đường lấy mẫu liên tục trong 200 giây. Dữ liệu S3 v1 được đọc ở 1 Hz.

| Khoảng | Cách dùng |
|---|---|
| −40 đến trước 0 s | 40 điểm nền, lấy trung vị 30 điểm cuối để tính đáp ứng |
| 0 đến trước 40 s | Chờ sau khi đặt mẫu |
| 40 đến trước 160 s | 120 điểm liên tục cho J3 |
| Sau đó | Có thể chạy Recovery 30 s riêng. J3 không dùng đoạn này |

Với bản ghi có WAIT 90 s, gói lấy 50 s cuối WAIT và 70 s đầu Exposure nếu thời điểm chuyển pha khớp mốc giây. Với WAIT 40 s, gói dùng 120 s sau thời gian chờ. Mốc cắt cố định theo đầu WAIT, kể cả khi lệnh expose được bấm trễ. Nếu đặt mẫu muộn, kết quả có thể khác. Gói từ chối thiếu điểm hoặc lẫn khí lọc, không nội suy và không sửa file gốc.

## Xem trước khi Recovery

Ứng dụng Python có thể gọi hàm sau khi hết Exposure, từ luồng xử lý riêng. Snapshot phải giữ lịch sử của lượt hiện tại, gồm cả WAIT_EXPOSURE. Hàm chỉ đọc dữ liệu đã có, không gửi lệnh tới thiết bị.

```python
from j3.session import calibration, preview, read_json

def cham_tam(snapshot):
    return preview(snapshot, read_json("phien.json"), calibration(55))
```

Giữ nguyên quy trình chuyển pha, hoàn tất và lưu dữ liệu của ứng dụng thu. Thời gian danh định để có đủ tín hiệu là 3 phút 20 giây, chưa tính xử lý. Với 30 giây Recovery, tổng là 3 phút 50 giây trước thời gian thao tác.
