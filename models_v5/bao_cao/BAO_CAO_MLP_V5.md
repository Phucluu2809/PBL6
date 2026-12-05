# RoboNose V5 — Dữ liệu trước và sau hiệu chỉnh MLP

[Báo cáo MLP V5 cuối và toàn bộ tiền xử lý](final/BAO_CAO_MLP_V5_FINAL.md)

[Test 1–4/12/2026 và bốn ảnh trước/sau](test_01_04_12/BAO_CAO_TEST_01_04_12.md)

[Hai mẫu trước/sau của MLP V5 nâng cấp](upgrade/BAO_CAO_NANG_CAP_MLP_V5.md)

Hai biến thể đầu của ABC-MLP được huấn luyện offline trên **68 lượt đo, 9 nhãn**, từ **2026-11-09** đến **2026-11-20**. Cả hai dùng 20 epoch, seed 42, AdamW với LR 0,003 và cùng loss của V2 grouped. Trọng số ResCNN64 được đóng băng. Báo cáo trình bày hiệu chỉnh trên tín hiệu; chưa thực hiện chấm đối sánh.

Đường V2 trong hình lấy từ checkpoint `v2-grouped` đã lưu. Báo cáo huấn luyện của V2 ghi 93 lượt, còn hai bản V5 được fit trên cùng 68 lượt hợp lệ hiện có. Chênh lệch giữa V2 và V5 trong hình phản ánh cả cách hiệu chỉnh lẫn dữ liệu huấn luyện.

## Kiến trúc hệ thống

```mermaid
flowchart LR
    A["Cảm biến A0–A3 và BME688"] --> B["ESP32-S3 · 1 Hz"]
    B -->|USB| C["Laptop · raw.csv và metadata.json"]
    C --> Q["Kiểm tra chất lượng và tách pha"]
    Q --> D["BASELINE · 6 × 60"]
    Q --> E["EXPOSURE · 6 × 120"]
    D --> F["36 thống kê cửa sổ + 6 Theil–Sen slope + 6 residual MAD"]
    F --> G["Chuẩn hóa đặc trưng từ tập học · MLP 48 → 16 → 12"]
    G --> H["6 offset + 6 slope · tạo đường bù q"]
    D --> I["Mốc trung vị 30 điểm cuối"]
    E --> J["Trừ nền; gas dùng log tỷ số · scaler ResCNN64"]
    I --> J
    J --> K["X · trước MLP"]
    K --> L["X + q · sau MLP"]
    H --> L
    L --> M["ResCNN64 cố định · embedding 64 chiều"]
    M --> N["Loss theo nhãn và contrastive khi train"]
    K --> P["CSV và đồ thị trước/sau"]
    L --> P
```

V5 dùng **48 → 16 → 12** với Tanh tại lớp ẩn và **988 tham số**. Sáu kênh baseline được chia thành sáu cửa sổ 10 điểm. Hai bản lần lượt dùng mean hoặc median cho 36 thống kê cửa sổ, rồi bổ sung 6 độ dốc Theil–Sen và 6 residual MAD. Gas dùng `ln(R)` khi trích đặc trưng baseline. Residual MAD là trung vị độ lệch tuyệt đối quanh trung vị của phần dư sau khi loại độ dốc. MLP cộng `q = 0,5 × (offset + slope × u)` vào `X`, với `offset` và `slope` qua `0,5 × tanh`, `u` chạy từ −1 đến 1 và `|q| ≤ 0,5`. Vòng này thử phần đầu vào robust và đường bù offset/slope. Gain, denoising thích nghi và đặc trưng môi trường thuộc các vòng sau.

## Dữ liệu trước và sau MLP

- [Trước MLP](truoc_mlp.csv) gồm giá trị exposure raw và `X` sau hiệu chỉnh mốc nền và chuẩn hóa theo checkpoint ResCNN64.
- [Sau MLP](sau_mlp.csv) gồm `X + q` của V2 grouped, V5 mean, V5 median và mức chỉnh V5. Dùng `trial_uuid`, `channel` và `exposure_index` để ghép hai bảng.
- Raw dùng V, Ω hoặc %RH theo kênh. Các giá trị trước/sau MLP và mức chỉnh dùng đơn vị chuẩn hóa.
- [Checkpoint V5](baseline_corrector_v5.pt) lưu cả hai biến thể và danh sách UUID/hash raw đã dùng để fit.

Các hình lấy từ 13 lượt hardware đủ điều kiện minh họa sau khi kiểm tra trùng UUID, hash và phiên với tập học V5, đồng thời kiểm UUID/hash với kho tham chiếu của CNN. Lượt có chỉ số drift thấp/cao được chọn theo giá trị lớn nhất trong năm kênh điện áp và gas, tính trên 30 giây cuối baseline. Ca của Tài được bổ sung khi hai ca đầu chưa có Tài.

---

## Mẫu 1 — Tài · Độ trôi thấp trong tập minh họa

UUID `6cbc63d5-9b86-4b0f-8004-f3a31c7d75bb`. Chỉ số drift lớn nhất **1.00%**. Cảnh báo đầu vào: 0.

![Tín hiệu trước và sau MLP của lượt 1](01_6cbc63d5.png)

| Kênh | Mean trước MLP | Mean sau V5 mean | Mean sau V5 median | Max \|Δ\| V5 mean | Max \|Δ\| V5 median |
|---|---:|---:|---:|---:|---:|
| A0 · TGS2602 | -0.0560 | -0.0787 | -0.0800 | 0.0867 | 0.0888 |
| A1 · MQ3 #1 | -0.8072 | -0.7910 | -0.7886 | 0.0721 | 0.0752 |
| A2 · MQ135 #2 | 0.3986 | 0.4687 | 0.4809 | 0.0990 | 0.1234 |
| A3 · MQ3 #2 | 0.6171 | 0.5737 | 0.5682 | 0.1109 | 0.1194 |
| BME688 · Gas | 0.0752 | -0.0686 | -0.0781 | 0.2485 | 0.2592 |
| BME688 · RH | -0.2762 | -0.3162 | -0.3187 | 0.1272 | 0.1396 |

Ví dụ các điểm của **BME688 · Gas**, kênh có mức chỉnh V5 mean lớn nhất trong lượt.

| Giây | Trước MLP | Sau V2 | Sau V5 mean | Sau V5 median |
|---:|---:|---:|---:|---:|
| 0.00 | -0.01237 | -0.07202 | -0.26083 | -0.27157 |
| 39.00 | 0.04093 | 0.03255 | -0.13893 | -0.14887 |
| 79.00 | -0.27758 | -0.23339 | -0.38709 | -0.39622 |
| 119.00 | -0.01237 | 0.08440 | -0.05152 | -0.05984 |

---

## Mẫu 2 — Tài · Độ trôi cao trong tập minh họa

UUID `215e0f49-a0ce-44c7-ba9b-f6238b96efc8`. Chỉ số drift lớn nhất **9.42%**. Cảnh báo đầu vào: 1.

![Tín hiệu trước và sau MLP của lượt 2](02_215e0f49.png)

| Kênh | Mean trước MLP | Mean sau V5 mean | Mean sau V5 median | Max \|Δ\| V5 mean | Max \|Δ\| V5 median |
|---|---:|---:|---:|---:|---:|
| A0 · TGS2602 | 0.1007 | 0.0700 | 0.0680 | 0.0756 | 0.0781 |
| A1 · MQ3 #1 | 1.7027 | 1.7382 | 1.7404 | 0.0834 | 0.0850 |
| A2 · MQ135 #2 | -0.2333 | -0.1699 | -0.1581 | 0.0999 | 0.1233 |
| A3 · MQ3 #2 | 0.5110 | 0.4769 | 0.4719 | 0.0898 | 0.0967 |
| BME688 · Gas | 0.2137 | 0.0751 | 0.0656 | 0.2317 | 0.2409 |
| BME688 · RH | 0.7372 | 0.7026 | 0.7015 | 0.1256 | 0.1349 |

Ví dụ các điểm của **BME688 · Gas**, kênh có mức chỉnh V5 mean lớn nhất trong lượt.

| Giây | Trước MLP | Sau V2 | Sau V5 mean | Sau V5 median |
|---:|---:|---:|---:|---:|
| 0.00 | 0.08144 | 0.03166 | -0.15022 | -0.15942 |
| 39.00 | 0.18831 | 0.18568 | 0.01766 | 0.00823 |
| 79.00 | 0.45704 | 0.50276 | 0.34895 | 0.33930 |
| 119.00 | 0.18831 | 0.28241 | 0.14279 | 0.13291 |

## Cách tạo lại báo cáo

```powershell
& 'D:/PBL6/.venv/Scripts/python.exe' -B -m models_v5.train
```
