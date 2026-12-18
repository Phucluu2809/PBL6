# Hướng dẫn RoboNose Multi

Giải nén toàn bộ và mở 01_MO_DEMO.html bằng Chrome hoặc Edge. Chọn model, bấm chạy từng tập hoặc nạp cùng lúc raw.csv và metadata.json trong một lượt mới đã hoàn tất. Trình duyệt tính kết quả ngoại tuyến. Không cần sửa mã hay cài phần mềm để xem demo. Gói chứa dữ liệu cá nhân, chỉ chia sẻ với người có quyền.

[Báo cáo](BAO_CAO.md) và [bảng xếp hạng](RANKING.md) giải thích giới hạn. Chưa đạt để sử dụng xác thực.

## Tái lập bằng Python nếu cần

Môi trường dùng Python 3.11. Tại thư mục classifier, nếu có .venv chứa các gói trong requirements.txt, có thể dùng các lệnh sau. Chỉ cần NumPy để dự đoán và chạy kiểm thử. Huấn luyện cần thêm PyTorch CPU và scikit-learn.

```powershell
.\.venv\Scripts\python.exe -B -X utf8 -m unittest -v test_multi
.\.venv\Scripts\python.exe -B -X utf8 evaluate.py
.\.venv\Scripts\python.exe -B -X utf8 predict.py "D:\duong_dan\thu_muc_luot" --model Forest
```

Muốn huấn luyện lại, chạy train.py rồi evaluate.py bằng cùng Python. train.py ghi lại model, bảng xếp hạng và kết quả nội bộ. evaluate.py chỉ đọc các model đã khóa và ghi kết quả ngoài. Trang HTML, báo cáo và mã băm là bản tại thời điểm bàn giao, không tự làm mới khi chạy lại Python.
