# Hướng dẫn chạy RoboNose V3

Trong **04 · Đối sánh**, chọn **ResCNN64 V3 · Làm mịn nhẹ**. Trong **06 · Phát hiện cà phê**, chọn **Logistic V3 · Làm mịn nhẹ**.

## Chạy lại

Dùng Python có PyTorch và scikit-learn. Script chỉ ghi các checkpoint và báo cáo trong `models_v3`.

```powershell
& D:/PBL6/.venv/Scripts/python.exe -m models_v3.train identity
& D:/PBL6/.venv/Scripts/python.exe -m models_v3.train coffee --nov07-root D:/PBL6/curated_raw
```

[Kiến trúc, tiền xử lý và kết quả V3](../BAO_CAO_AI_ROBONOSE.md#ky-thuat-v3)
