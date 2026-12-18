# Phân loại người RoboNose · 01–04/12

[Báo cáo kiến trúc, kết quả và lỗi](BAO_CAO.md) · [Xếp hạng 24 cấu hình đầu](RANKING.md) · [6 cấu hình vòng cuối](RANKING_3.md)

Chạy offline trong PowerShell ở thư mục gốc dự án. Dùng Python ML có sẵn trong cấu hình của máy. Đã chạy với Python 3.11.9 và NumPy 2.4.6. Không cần PyTorch hay kết nối ESP32.

```powershell
$py = (Get-Content -Raw .\configs\paths.local.json | ConvertFrom-Json).web_model_python
Set-Location .\person_classifier_dec01_04
& $py -B -X utf8 predict.py --demo
& $py -B -X utf8 predict.py --demo --model m25-dev
```

Lệnh đầu chấm M15 trên 10 lượt, lệnh sau chấm lại bằng M25. Cả hai bản demo chỉ học 34 lượt. Các lệnh sau chạy khi đang ở trong thư mục này.

## Dự đoán một lượt mới

Truyền đường dẫn thư mục chứa `metadata.json` và `raw.csv` của một lượt hoàn chỉnh, hoặc đường dẫn đến chính file raw. Ví dụ dưới đây dùng đường dẫn minh họa.

```powershell
& $py -B -X utf8 predict.py "D:\DuLieu\LuotMoi" --model m25
```

- `m25` mặc định và `m15` đã học lại trên 44 lượt. `m25-dev`, `m15-dev` là bản học 34 lượt.
- JSON trả người đứng đầu, chênh lệch với người thứ hai và điểm cả 9 người. Điểm càng cao càng gần. Kết quả chỉ có ý nghĩa khi người đo nằm trong danh sách đã học.
- Mẫu trùng UUID hoặc hash với dữ liệu học sẽ bị chặn. Chỉ dùng `--replay` để kiểm tra phần mềm. Lệnh không ghi đè dữ liệu.
- Phép thử dùng dữ liệu hồi cứu, ảnh hưởng của phiên đo lớn. Không dùng kết quả làm căn cứ xác thực.

## Kiểm thử và tái lập

```powershell
& $py -B -X utf8 -m unittest -v test_classifier
```

Các lệnh dưới đây tái tạo model và kết quả trong thư mục này. Cần đủ bốn thư mục gốc từ `../data/2026-12-01` đến `../data/2026-12-04`. Tệp manifest và khóa lựa chọn giúp phát hiện dữ liệu hay kết quả phát triển thay đổi. Nếu một lệnh báo lỗi, dừng và kiểm tra trước khi chạy bước sau.

```powershell
$env:OPENBLAS_NUM_THREADS = "1"
& $py -B -X utf8 dataset.py
& $py -B -X utf8 develop.py
& $py -B -X utf8 evaluate.py
& $py -B -X utf8 followup.py
& $py -B -X utf8 -m unittest -v test_classifier
```

`results/dev.json` và `results/round3.json` lưu thứ hạng, chỉ số và điểm chi tiết. `stress_*.json` lưu các lượt bỏ theo UUID, phiên hoặc ngày. `nested.json` và `nested3.json` lưu từng lựa chọn bên trong phép đánh giá lồng nhau. Các model chứa vector tham chiếu và tên người, cần quản lý cùng mức riêng tư với dữ liệu nghiên cứu.
