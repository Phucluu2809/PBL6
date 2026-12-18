# RoboNose · Gói chạy ngoại tuyến

Mở [demo](../01_MO_DEMO.html), [báo cáo](../02_BAO_CAO.html) hoặc [xếp hạng](../03_XEP_HANG.html) ngay trên trình duyệt. Demo dùng hai bản học 34 lượt. Mục dự đoán mới dùng bản học 44 lượt. JavaScript và dữ liệu demo nằm ngay trong HTML, không cần máy chủ.

## Python tùy chọn

Các lệnh sau dành cho người muốn kiểm tra mã nguồn hoặc huấn luyện lại. Mở PowerShell **trong thư mục classifier**. Bản đã kiểm tra dùng Python 3.11.9 và NumPy 2.4.6. Nếu máy đã có Python 3.11 với NumPy, dùng trực tiếp trình thông dịch đó. Nếu cần môi trường mới, chạy hai dòng sau với mạng để cài NumPy.

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

```powershell
$py = ".\.venv\Scripts\python.exe"
& $py -B -X utf8 predict.py --demo
& $py -B -X utf8 predict.py --demo --model m25-dev
& $py -B -X utf8 -m unittest -v test_classifier
```

Kỳ vọng M15 đúng 6/10 và M25 đúng 7/10 khi chấm lại. Có 7 kiểm thử về chia tập, chọn model, khớp dự đoán, chống trùng, xử lý dữ liệu lỗi và đánh giá lồng nhau. Để dự đoán mẫu mới, thay đường dẫn ví dụ bằng thư mục chứa raw.csv và metadata.json.

```powershell
& $py -B -X utf8 predict.py "D:\DuLieu\LuotMoi" --model m25
```

## Tái lập ba vòng

Tạo một bản sao thư mục đã giải nén trước khi chạy lại. Các lệnh dưới ghi lại bảng xếp hạng, bản model và kết quả Python, làm thay đổi checksum ban đầu. Bản HTML vẫn chứa dữ liệu và model đã khóa lúc bàn giao.

```powershell
$env:OPENBLAS_NUM_THREADS = "1"
& $py -B -X utf8 dataset.py
& $py -B -X utf8 develop.py
& $py -B -X utf8 evaluate.py
& $py -B -X utf8 followup.py
& $py -B -X utf8 -m unittest -v test_classifier
```

- [Manifest](manifest.json) trỏ đến 44 thư mục đã đánh số ngắn trong ../data. Giữ nguyên nội dung raw và metadata. Sáu lượt bị loại chỉ có bản ghi lý do. Các đường dẫn cũ trong metadata chỉ có giá trị truy xuất nguồn gốc.
- [M15 học 34 lượt](models/frozen.json) và [M25 học 34 lượt](models/M25_dev.json) dùng cho demo. [M15 học 44 lượt](models/all44.json) và [M25 học 44 lượt](models/round3_all44.json) dùng thử với lượt mới. Điểm xếp hạng không phải xác suất.
- [Báo cáo Markdown](BAO_CAO.md) · [Xếp hạng vòng 1–2](RANKING.md) · [Vòng 3](RANKING_3.md). Thư mục results có các dự đoán, đánh giá theo phiên, theo ngày và từng lượt.
