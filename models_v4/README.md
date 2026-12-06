# Hướng dẫn chạy RoboNose V4

## Cách chạy

Trên dashboard, chọn **ResCNN64 V4 · Kết hợp ba nhánh** ở **04 · Đối sánh**
hoặc **Logistic V4 · Kết hợp ba nhánh** ở **06 · Phát hiện cà phê**. V4 là
tùy chọn thử nghiệm. Có thể dùng lại cùng mẫu với các bản trước để đối chiếu.

Chạy lại huấn luyện từ thư mục gốc bằng Python có PyTorch và scikit-learn. Lệnh chỉ ghi artifact trong `models_v4`.

```powershell
& D:/PBL6/.venv/Scripts/python.exe -m models_v4.train identity
& D:/PBL6/.venv/Scripts/python.exe -m models_v4.train coffee --nov07-root D:/PBL6/curated_raw
```

Chấm một CSV cà phê bằng Python của dự án:

```powershell
.\.venv\Scripts\python.exe -m models_v4.predict coffee "D:\duong-dan-den-luot\raw.csv"
```

Đối sánh các lượt hardware theo UUID đầy đủ. Có thể chỉ định thêm `--sample-root` để chọn cây dữ liệu khác.

```powershell
& D:/PBL6/.venv/Scripts/python.exe -m models_v4.predict identity UUID_THAM_CHIEU UUID_UNG_VIEN_1 UUID_UNG_VIEN_2
```

[Kiến trúc, tiền xử lý và kết quả V4](../BAO_CAO_AI_ROBONOSE.md#ky-thuat-v4)
