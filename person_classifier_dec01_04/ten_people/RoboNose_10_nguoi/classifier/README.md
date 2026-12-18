# Chạy thử RoboNose 10 người

Giải nén gói đầy đủ rồi mở [01_MO_DEMO.html](../01_MO_DEMO.html). Chọn người ở phần đầu trang để thử cả hai model. [Báo cáo](BAO_CAO.md) và [bảng xếp hạng](RANKING.md) có chi tiết cách đánh giá.

## Tùy chọn Python

Mở PowerShell trong classifier. Môi trường đã thử là Python 3.11.9 và NumPy 2.4.6. Nếu cần cài riêng, dùng Python 3.11 và kết nối mạng để cài NumPy. Bản HTML không cần bước này.

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
$py = ".\.venv\Scripts\python.exe"
& $py -B -X utf8 -m unittest -v test_classifier
& $py -B -X utf8 predict.py --demo
& $py -B -X utf8 predict.py --demo --model m25-dev
& $py -B -X utf8 predict.py ..\TEST_3_NGUOI\Quoc\Luot_01 --model m15e
```

Thay đường dẫn ví dụ bằng Cuc\Luot_01, Cuc\Luot_02 hoặc Anh\Luot_01 tới Anh\Luot_03 trong TEST_3_NGUOI. Dùng --model m25 để so sánh. Mỗi lần trả điểm xếp hạng 10 người. Hai model full chỉ dùng 146 lượt trong data. Lệnh sau tái tạo các model, bảng xếp hạng và kết quả Python trong bản sao gói. Bản HTML giữ nguyên model tại thời điểm giao.

```powershell
& $py -B -X utf8 train.py
```
