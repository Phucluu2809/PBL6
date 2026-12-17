# Gói bàn giao model cà phê RoboNose

Sao chép nguyên thư mục `models` đến máy cần test. Gói chạy bằng Python 3.11 với thư viện chuẩn. Đầu vào là `raw.csv` của một lượt đo S3 có `BASELINE`, `EXPOSURE`, các cột trạng thái cảm biến và `trial_id`.

Chạy từ thư mục `models`:

```powershell
python -B predict.py --list
python -B predict.py --verify
python -B predict.py "D:\du-lieu\luot-mau\raw.csv"
python -B predict.py --model logistic "D:\du-lieu\luot-mau\raw.csv"
python -B predict.py --model all "D:\du-lieu\luot-mau\raw.csv"
```

`has_coffee` là `true` hoặc `false` khi model đọc được tín hiệu. Nếu mẫu không đủ điều kiện, kết quả là `UNAVAILABLE` với `has_coffee: null`. `--model all` trả một kết quả cho từng model. Exit code `2` báo có ít nhất một kết quả không khả dụng hoặc checksum không khớp.

| ID | Model | File trọng số |
| --- | --- | --- |
| `fixed_m1` | M1 cố định, A1–A3 và ba log-tỷ số BME. Đây là mặc định của gói | [fixed_model.json](_engine/coffee/fixed_model.json) |
| `legacy_v1` | Logistic A1 + BME đời đầu | [model.json](_engine/robonose_s3/coffee_detection/model.json) |
| `legacy_v2` | Logistic A1–A3, mốc API cũ | [model_sensor_v2.json](_engine/robonose_s3/coffee_detection/model_sensor_v2.json) |
| `logistic` | Logistic Regression trên dashboard | [ml_logistic.json](_engine/robonose_s3/coffee_detection/ml_logistic.json) |
| `random_forest` | Random Forest trên dashboard | [ml_random_forest.json](_engine/robonose_s3/coffee_detection/ml_random_forest.json) |
| `svm` | SVM RBF trên dashboard | [ml_svm.json](_engine/robonose_s3/coffee_detection/ml_svm.json) |
| `smoothed_v3` | Logistic V3 làm mịn theo pha | [coffee_model.json](_engine/models_v3/coffee_model.json) |
| `fusion_v4` | V4 kết hợp nhiều nhánh Logistic | [coffee_ensemble.json](_engine/models_v4/coffee_ensemble.json) |

`fixed_m1` kiểm tra mode hardware, BME profile `s3_bringup_300_100_t2h2p4.v1` và PWM 80%. Các model lịch sử dùng luật kiểm tra tín hiệu và ngưỡng đã có. Danh mục và SHA-256 của từng file nằm trong [catalog.json](catalog.json). Gói chứa các model có artifact cố định, gồm M1 phát hành và các đối chứng lịch sử. Các thử nghiệm M2–M8 nằm trong benchmark nghiên cứu của task cà phê.

Trong repo nguồn, chạy `python -m coffee.export_models` để cập nhật bản snapshot từ code và artifact chính thức. Báo cáo kết quả và giới hạn đánh giá nằm trong `coffee/README.md` của repo nguồn.

Bản sao đặt ngoài repo đã chạy cả 8 model trên 106 lượt raw. Với 6 model có kết quả lịch sử để đối chiếu, 636/636 nhãn dự đoán khớp. Các phép kiểm này xác nhận bản đóng gói chạy và giữ đầu ra suy luận, còn độ chính xác theo nhãn tham chiếu xem trong báo cáo của repo nguồn.
