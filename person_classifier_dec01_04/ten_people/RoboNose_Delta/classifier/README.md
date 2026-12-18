# RoboNose Delta

Giải nén toàn bộ. Nhấp đúp 01_MO_DEMO.html ở thư mục trên, chọn model rồi bấm chạy thử. Không cần máy đo hoặc cài Python. Đọc [báo cáo](BAO_CAO.md) và [xếp hạng](RANKING.md) trước khi diễn giải kết quả. Chỉ dùng để nghiên cứu.

Nếu muốn chạy bằng mã nguồn, mở PowerShell tại thư mục classifier. Dùng Python 3.11 với NumPy theo requirements.txt. Ví dụ dưới đây dùng môi trường .venv đã cài NumPy ngay trong classifier.

```powershell
.\.venv\Scripts\python.exe -B -X utf8 predict.py --demo
.\.venv\Scripts\python.exe -B -X utf8 predict.py --help
.\.venv\Scripts\python.exe -B -X utf8 train.py
.\.venv\Scripts\python.exe -B -X utf8 evaluate_external.py
.\.venv\Scripts\python.exe -B -X utf8 -m unittest -v test_classifier test_open_set test_responses
```

Dự đoán lượt mới bằng cách truyền đường dẫn thư mục lượt thay cho --demo. Mặc định là k_l3f36, thêm --model d30 nếu muốn dùng trung bình 30 giây. Tên có hậu tố -dev chỉ dành cho bản học 135 lượt. Tên không hậu tố dùng bản học 146 lượt. --replay chỉ kiểm tra phần mềm trên lượt đã học.

train.py ghi lại models, RANKING.md, kết quả đánh giá nội bộ và hiệu chỉnh ngưỡng. Sau đó chạy evaluate_external.py để cập nhật kết quả ngoài. HTML, báo cáo, băm và JSON kiểm chứng đối chiếu là bản chụp lúc bàn giao. Chạy lại Python không tự cập nhật bản chụp. Chỉ chia sẻ dữ liệu cá nhân với người có quyền.
