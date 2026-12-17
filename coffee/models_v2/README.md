# RoboNose model cà phê V2

Sao chép nguyên thư mục này. Gói dùng Python 3.11 và thư viện chuẩn. Từ thư mục gói, đưa vào đúng một `raw.csv` do ESP32-S3 thu, với profile `s3_bringup_300_100_t2h2p4.v1` và PWM 80%.

```powershell
python -B predict.py --verify
python -B predict.py "D:\du-lieu\raw.csv"
```

| Trạng thái | Ý nghĩa | Exit code |
| --- | --- | ---: |
| `PREDICTED`, `has_coffee: true` | Model dự đoán có cà phê | 0 |
| `PREDICTED`, `has_coffee: false` | Model dự đoán không có cà phê | 0 |
| `UNCERTAIN`, `has_coffee: null` | Logistic chấm âm nhưng A0 và BME cùng có đáp ứng đủ mạnh theo hướng quan sát ở mẫu cà phê. Kiểm tra lại lượt này | 3 |
| `UNAVAILABLE`, `has_coffee: null` | Lỗi đầu vào hoặc dữ liệu không đủ để chấm | 2 |

Model dùng 13 đặc trưng từ A2, A3 và BME688, với ngưỡng logit 0. A0 chỉ tham gia khi kiểm tra lại một dự đoán âm. Phản ứng A0 tăng và BME giảm phải cùng đạt SNR* ≥ 6 để chuyển sang `UNCERTAIN`. Trọng số, scaler và ngưỡng đã cố định trong [artifact V2](_engine/coffee/fixed_model_v2.json). Logit không phải xác suất.

Trong đánh giá giữ riêng từng ngày trên 90 lượt archive, V2 bắt đúng 10/13 lượt có cà phê, báo dương 3/68 lượt mang tên người và trả `UNCERTAIN` cho 5/90 lượt. Nhóm mang tên người được dùng làm âm quy ước. Ở 9 lượt dương yếu ngày 07/11, V2 xác nhận 1, để chưa chắc 6 và dự đoán âm 2. Ngày 07/11 là tập chẩn đoán đã được xem trong các vòng trước. Cần mẫu mới có nhãn xác nhận để kiểm tra hiệu quả vận hành.
