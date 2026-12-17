# RoboNose Coffee V5

Sao chép nguyên thư mục `models_v5`. Chạy từ thư mục này bằng Python 3.11:

```powershell
python -B verify.py
python -B -m coffee.predict_v5 "D:\du-lieu\raw.csv"
python -B -m coffee.predict_v5 --binary "D:\du-lieu\raw.csv"
```

Đầu vào là một lượt ESP32-S3 có `BASELINE`, `EXPOSURE`, PWM 80% và BME profile `s3_bringup_300_100_t2h2p4.v1`. Gói chỉ dùng thư viện chuẩn Python. Model dùng cả năm kênh khí và cần dữ liệu hợp lệ ở từng cửa sổ exposure.

`PREDICTED` trả `has_coffee: true` hoặc `false` và exit code 0. `UNCERTAIN` trả `null` và exit code 3 để đánh dấu lượt cần kiểm tra lại. `UNAVAILABLE` trả `null` và exit code 2 nếu đầu vào không hợp lệ hoặc thiếu dữ liệu bắt buộc. `--binary` dùng cùng trọng số và tắt nhánh kiểm tra lại.

V5 là ứng viên ưu tiên recall. Trên archive, nó bắt đúng 11/13 khi giữ từng ngày hoặc từng phiên. Số báo dương ở 68 lượt mang tên người là 3 khi giữ ngày và 4 khi giữ phiên. Ngày 07/11 vẫn chỉ xác nhận đúng 1/9 mẫu dương. Báo cáo đầy đủ nằm ở `coffee/README.md` của repo nguồn.
