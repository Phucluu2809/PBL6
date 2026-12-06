# Hướng dẫn chạy đối sánh V2

Trong **04 · Đối sánh**, chọn **ResCNN64 V2 · Bộ hiệu chỉnh đã học**. Chọn lượt tham chiếu và các lượt cần so từ **05 · Danh sách mẫu**. Có thể chạy lại cùng danh sách với **Model mặc định** để so thứ hạng.

Muốn thử bù xu hướng và blank, chọn **ResCNN64 V2 · Hiệu chỉnh toàn bộ baseline (thử nghiệm)**. Thu blank như một lượt bình thường với đầu lấy mẫu để trống, rồi lưu tên `blank` hoặc `blank_sau_cf`. Bỏ chọn lượt blank khỏi danh sách ứng viên đối sánh. Xem phương pháp bù thực tế trong kết quả của dashboard.

Chạy từ thư mục gốc với Python có PyTorch.

```powershell
& D:/PBL6/.venv/Scripts/python.exe -m models_v2.improve
```

Lệnh xuất `baseline_corrector_grouped.pt` và `grouped_training_report.json`. Khi triển khai checkpoint, dùng bản CNN và thông số chuẩn hóa khớp hash.

[Kiến trúc, tiền xử lý và kết quả V2](../BAO_CAO_AI_ROBONOSE.md#ky-thuat-v2)
