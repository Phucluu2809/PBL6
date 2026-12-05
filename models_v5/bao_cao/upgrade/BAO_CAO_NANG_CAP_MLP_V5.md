# RoboNose — Nâng cấp tiền xử lý và MLP V5

V5 kế thừa đường xử lý V3: kiểm tra chất lượng, lấy mốc trung vị cuối baseline, trừ nền (gas dùng log tỷ số), chuẩn hóa theo checkpoint ResCNN64 và lọc nhẹ `[1,6,1]/8` trên exposure. Giữ hai điểm biên. ResCNN64 đóng băng trong mọi cấu hình.

```mermaid
flowchart LR
    R["Raw đã qua kiểm tra"] --> B["BASELINE 6 × 60"]
    R --> E["EXPOSURE 6 × 120"]
    B --> F["36 cửa sổ + 6 Theil–Sen slope + 6 residual MAD"]
    F --> M["MLP 48 → 16 → 12 hoặc 18"]
    B --> N["Mốc trung vị 30 điểm cuối"]
    N --> S["Trừ nền / log tỷ số + scaler"]
    E --> S
    S --> L["Lọc nhẹ V3"]
    L --> C["Cộng bù vào exposure đã lọc"]
    M --> C
    C --> X["ResCNN64 cố định → embedding 64D"]
```

Bản 12 đầu ra dự đoán offset và slope, có 988 tham số. Bản 18 đầu ra bổ sung gain theo lượt/kênh, có 1.090 tham số. Gain nằm trong ±10% và tổng chỉnh so với tín hiệu đã lọc bị chặn ở ±0,5. Lớp ra khởi tạo để mức bù bằng 0.

Đợt chạy dùng **68 lượt / 9 nhãn** từ `D:\PBL6_feature\data`. Mỗi fold giữ riêng một ngày và chọn trong các biến thể V5 có lọc V3 theo Macro Recall, rồi MRR. Đối chứng V3 được fit lại trên cùng các fold. Một số ngày archive đã được dùng học CNN gốc, nên validation này dùng để chọn bộ hiệu chỉnh.

| Cấu hình | Top-1 validation | Macro Recall | MRR | Top-1 hardware khác phiên | MRR hardware |
|---|---:|---:|---:|---:|---:|
| `v3_refit` | 36/47 | 74.55% | 0.8099 | 6/13 | 0.6269 |
| `v5_mean_original` | 38/47 | 78.18% | 0.8320 | 6/13 | 0.6333 |
| `v5_mean_light3` | 38/47 | 78.18% | 0.8340 | 7/13 | 0.6821 |
| `v5_median_light3` | 38/47 | 78.18% | 0.8341 | 7/13 | 0.6949 |
| `v5_median_light3_gain` | 36/47 | 73.90% | 0.8093 | 7/13 | 0.6782 |
| `v3_checkpoint_cu` | — | — | — | 8/13 | 0.7372 |

Cấu hình chọn theo validation: **`v5_median_light3`**. Hardware được chấm sau khi chọn cấu hình và đã từng được dùng để đối chiếu model cũ.

[Checkpoint V5 đã chọn](model_v5.pt) · [Chỉ số và thiết lập chạy](metrics.json)

## Mẫu 1 — Tài, nền trôi thấp

UUID `6cbc63d5-9b86-4b0f-8004-f3a31c7d75bb`. Độ trôi nền lớn nhất **1.00%**.

![Đồ thị trước và sau MLP của mẫu 1](mau_01/truoc_sau.png)

**BME688 Gas ở bốn mốc exposure** · đơn vị chuẩn hóa

| Giây | Trước lọc | Trước MLP (sau lọc V3) | Sau MLP V5 |
|---:|---:|---:|---:|
| 0.00 | -0.01237 | -0.01237 | -0.30742 |
| 39.00 | 0.04093 | 0.02096 | -0.19593 |
| 79.00 | -0.27758 | -0.25775 | -0.39446 |
| 119.00 | -0.01237 | -0.01237 | -0.06891 |

[CSV đầy đủ sáu kênh của mẫu 1](mau_01/truoc_sau.csv)

---

## Mẫu 2 — Tài, nền trôi cao

UUID `215e0f49-a0ce-44c7-ba9b-f6238b96efc8`. Độ trôi nền lớn nhất **9.42%**.

![Đồ thị trước và sau MLP của mẫu 2](truoc_sau.png)

**BME688 Gas ở bốn mốc exposure** · đơn vị chuẩn hóa

| Giây | Trước lọc | Trước MLP (sau lọc V3) | Sau MLP V5 |
|---:|---:|---:|---:|
| 0.00 | 0.08144 | 0.08144 | -0.23869 |
| 39.00 | 0.18831 | 0.21182 | -0.01782 |
| 79.00 | 0.45704 | 0.39321 | 0.25638 |
| 119.00 | 0.18831 | 0.18831 | 0.14430 |

[CSV đầy đủ sáu kênh của mẫu 2](truoc_sau.csv)

---

## Chạy lại

```powershell
& 'D:/PBL6/.venv/Scripts/python.exe' -B -m models_v5.upgrade train
```

Khi dùng `train --clean-root data_clean`, checkpoint được xuất sang `bao_cao/upgrade_clean`. Lệnh `inspect` nhận đường dẫn thư mục của một lượt đã lưu và `--output` để xuất ảnh và CSV. Dùng `--checkpoint` khi xem một checkpoint khác bản archive mặc định.
