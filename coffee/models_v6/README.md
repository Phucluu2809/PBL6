# Coffee V6A

Sao chép nguyên thư mục `models_v6`. Mở terminal tại thư mục này với Python 3.11:

```powershell
python -B verify.py
python -B -m coffee.predict_v6 "D:\du-lieu\raw.csv"
python -B -m coffee.predict_v6 --binary "D:\du-lieu\raw.csv"
```

Model cố định nhận một lượt S3 với đủ `BASELINE` và `EXPOSURE`, BME profile `s3_bringup_300_100_t2h2p4.v1` và PWM 80%. Dùng thư viện chuẩn, không cần dataset huấn luyện. `decision` là `COFFEE`, `NO_COFFEE`, `UNCERTAIN` hoặc `UNAVAILABLE`. Exit code lần lượt là 0, 0, 3 và 2. `--binary` tắt nhánh kiểm tra lại cho lượt hợp lệ. Logit là điểm quyết định.

V6A là ứng viên kiểm thử. Kết quả phát triển đạt 11/13 lượt dương ở cả phép giữ ngày và giữ phiên. Chưa có đánh giá trên ngày thu mới. Báo cáo so sánh và giới hạn nằm trong `coffee/README.md` của repo nguồn.
