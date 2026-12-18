# RoboNose · Gói tháng 11 và tháng 12/2026

Giải nén toàn bộ. Nhấp đúp [01_MO_DEMO.html](../01_MO_DEMO.html) trong thư mục chính. Chạy 13 lượt, kiểm tra độ khớp với Python, xem [báo cáo](../02_BAO_CAO.html) và [bảng xếp hạng](../03_XEP_HANG.html). Không cần cài đặt hoặc có mạng để dùng bản HTML.

## Chạy bằng Python nếu cần

Mở PowerShell trong thư mục classifier. Bản đã kiểm tra dùng Python 3.11.9, NumPy 2.4.6. Có thể dùng môi trường sẵn có. Nếu cần tạo môi trường riêng, hai dòng đầu cần Python 3.11 và mạng để cài NumPy.

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
$py = ".\.venv\Scripts\python.exe"
& $py -B -X utf8 predict.py --demo
& $py -B -X utf8 predict.py --demo --model m25-dev
& $py -B -X utf8 -m unittest -v test_classifier
```

Kỳ vọng demo M15E đúng 11/13, M25 đúng 9/13. Với lượt mới, thay đường dẫn sau bằng thư mục có metadata.json và raw.csv.

```powershell
& $py -B -X utf8 predict.py "D:\DuLieu\LuotMoi" --model m15e
```

Model m15e và m25 học 152 lượt. Bản m15e-dev và m25-dev học 139 lượt. Chặn dự đoán trên lượt đã học trùng UUID hoặc hash, ngoại trừ khi chọn --replay để kiểm tra phần mềm.

Muốn tái tạo model và kết quả, chạy lệnh dưới trong bản sao gói giải nén. Lệnh ghi lại models, results và RANKING.md. Các trang HTML vẫn dùng dữ liệu đóng gói lúc bàn giao.

```powershell
& $py -B -X utf8 train.py
```

Dữ liệu được đánh số rút gọn trong ../data, tham chiếu theo manifest.json. Mã băm giữ nguyên theo bản gốc. Các trường đường dẫn phiên lịch sử trong metadata chỉ phục vụ truy xuất nguồn gốc. Xem [báo cáo Markdown](BAO_CAO.md) và [bảng xếp hạng](RANKING.md).
