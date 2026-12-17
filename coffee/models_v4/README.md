# RoboNose Coffee V4

Sao chép nguyên thư mục `models_v4`. Chạy từ thư mục này với Python 3.11:

```powershell
python -B verify.py
python -B -m coffee.predict_v4 "D:\du-lieu\raw.csv"
python -B -m coffee.predict_v4 --binary "D:\du-lieu\raw.csv"
```

Đầu vào là đúng một `raw.csv` từ lượt đo ESP32-S3 có `BASELINE` và `EXPOSURE`, profile `s3_bringup_300_100_t2h2p4.v1`, PWM 80%. Gói dùng thư viện chuẩn Python.

`PREDICTED` trả `has_coffee: true` hoặc `false` và exit code 0. `UNCERTAIN` trả `null` và exit code 3 để đánh dấu lượt cần kiểm tra lại. `UNAVAILABLE` trả `null` và exit code 2 cho đầu vào không hợp lệ. `--binary` dùng cùng trọng số, tắt nhánh kiểm tra lại để luôn cho kết quả nhị phân trên đầu vào hợp lệ. Chế độ đó có thể kết luận âm cho các mẫu cà phê yếu.

## Chấm trên tập thu mới

Tạo CSV có hai cột dưới đây. Điền `true` hoặc `false` theo điều kiện thu đã xác nhận. Đường dẫn tương đối được tính từ thư mục chứa CSV nhãn.

```csv
raw_path,has_coffee
samples/co_ca_phe/raw.csv,true
samples/khong_ca_phe/raw.csv,false
```

```powershell
python -B -m coffee.evaluate_v4 "D:\du-lieu\labels.csv"
```

Báo cáo tính tỷ lệ bắt đúng trên **mọi lượt có cà phê**, kể cả lượt chưa chắc hoặc không chấm được. Xem `recall_all_positive`, `false_positive_rate_all_negative` và `decision_coverage` cùng nhau. Công cụ từ chối mẫu trùng trong tập chấm hoặc trùng UUID/hash với manifest phát triển. Người thu cần chọn ngày và phiên độc lập trước khi chấm. Gói này sẵn sàng cho bàn giao thử nghiệm. Mốc recall 70–80% đã quan sát trên archive và còn chờ xác nhận trên ngày thu mới.
