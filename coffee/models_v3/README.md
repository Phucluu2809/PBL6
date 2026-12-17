# RoboNose Coffee V3

Sao chép nguyên thư mục `models_v3`. Chạy từ thư mục đó với Python 3.11:

```powershell
python -B -m coffee.predict_v3 "D:\du-lieu\raw.csv"
```

Gói dùng thư viện chuẩn. Đầu vào là một lượt ESP32-S3 với `BASELINE`, `EXPOSURE`, BME profile `s3_bringup_300_100_t2h2p4.v1` và PWM 80%.

| Trạng thái | `has_coffee` | Exit code |
| --- | --- | ---: |
| `PREDICTED` | `true` là có cà phê, `false` là không có cà phê | 0 |
| `UNCERTAIN` | `null`, kiểm tra lại lượt đo | 3 |
| `UNAVAILABLE` | `null`, đầu vào không đủ điều kiện | 2 |

`A3_RESPONSE_SMALL_RELATIVE_TO_A0` báo model nghiêng về có cà phê nhưng A3 phản ứng yếu so với A0. `COFFEE_LIKE_RESPONSE_WITH_NEGATIVE_LOGIT` báo model nghiêng về không cà phê nhưng A0 và BME cùng có đáp ứng theo hướng cà phê. V3 ưu tiên giảm số kết luận dương sai và có thể gửi cả mẫu có cà phê sang kiểm tra lại.
