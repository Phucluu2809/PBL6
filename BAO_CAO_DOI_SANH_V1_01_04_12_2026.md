# Đối sánh từng cặp RoboNose 1–4/12/2026

Dùng model mặc định của web **`rescnn64:20261119_053351_6b8717`**. Rà **50 lượt**, tính được **1.081 cặp** từ **47 lượt** và loại **3 lượt**.

Cosine dùng thang từ −1 đến 1. Mốc **trên 0,80** dùng để rút gọn mẫu cùng lớp. Mỗi mẫu được gom cần có điểm trực tiếp trên 0,80 với đại diện. Chấm từng mẫu bằng điểm thực của chính nó. Mẫu không khí có lớp đối chứng riêng. Điểm của nó nằm trong bảng cặp và được tách khỏi Top-1 người.

- Khác ngày, **2/26** cặp cùng người và **115/655** cặp khác người vượt 0,80.
- Top-1 khác ngày **0/14**, khác phiên **2/21**. Lượt đăng ký và xác minh được đối sánh chung với các lượt có nhãn trong phép rà này.
- Rút xuống **31 mẫu đại diện** khi xem theo lớp, từ 47 mẫu hợp lệ.

[Toàn bộ cặp và cosine](runtime/doi_sanh_cheo_01_04_12_v1/tat_ca_cap_mau.csv) · [Kết quả từng mẫu, khác ngày và khác phiên](runtime/doi_sanh_cheo_01_04_12_v1/ket_qua_tung_mau.csv)

## Cặp đáng xem ngay

| Loại cặp khác ngày | Mẫu A | Mẫu B | Cosine |
|---|---|---|---:|
| Cùng người | M31 · Tài | M47 · Tài | 0.8532 |
| Cùng người | M31 · Tài | M46 · Tài | 0.8273 |
| Khác người | M09 · chau | M34 · Huy | 0.9529 |
| Khác người | M06 · chau | M34 · Huy | 0.9405 |
| Khác người | M29 · tuan | M42 · Phúc | 0.9396 |
| Khác người | M06 · chau | M37 · Huy | 0.9341 |
| Khác người | M05 · toan | M41 · Dương | 0.9324 |

Với lớp Tài, **M31** làm đại diện cho **M46** và **M47** vì hai điểm trực tiếp đều vượt 0,80. So M31 với **M43** cùng lớp cho cosine 0,4548. Riêng M31, mẫu Tài gần nhất đạt 0,8532. Mẫu khác người gần nhất đạt 0,8734 và đứng hạng 1.

**Nhận xét.** Ngưỡng 0,80 giúp rút gọn bảng trong lớp đã biết. Để dùng làm ngưỡng xác nhận danh tính, cần hiệu chuẩn riêng vì trong đợt này có 115 cặp khác người, khác ngày vượt mốc.

## Kết quả chéo theo ngày

| Ngày A | Ngày B | Cùng người | Cùng người >0,80 | Khác người | Khác người >0,80 | Cặp có không khí |
|---|---|---:|---:|---:|---:|---:|
| 2026-12-01 | 2026-12-01 | 31 | 3 | 105 | 7 | 0 |
| 2026-12-01 | 2026-12-02 | 10 | 0 | 75 | 8 | 0 |
| 2026-12-01 | 2026-12-03 | 4 | 0 | 132 | 12 | 17 |
| 2026-12-01 | 2026-12-04 | 6 | 0 | 232 | 41 | 34 |
| 2026-12-02 | 2026-12-02 | 4 | 1 | 6 | 1 | 0 |
| 2026-12-02 | 2026-12-03 | 0 | 0 | 40 | 4 | 5 |
| 2026-12-02 | 2026-12-04 | 0 | 0 | 70 | 22 | 10 |
| 2026-12-03 | 2026-12-03 | 16 | 6 | 12 | 2 | 8 |
| 2026-12-03 | 2026-12-04 | 6 | 2 | 106 | 28 | 32 |
| 2026-12-04 | 2026-12-04 | 26 | 16 | 65 | 29 | 29 |

## Kết quả theo lớp

Cột Top-1 chỉ tính lượt có cả ứng viên đúng lớp và ứng viên khác lớp.

| Lớp | Lượt | Đại diện | Cặp cùng lớp khác ngày >0,80 | Top-1 khác ngày | Top-1 khác phiên |
|---|---:|---:|---:|---:|---:|
| Anh | 3 | 2 | 0/0 | — | — |
| Dương | 2 | 1 | 0/0 | — | — |
| Huy | 7 | 2 | 0/0 | — | 2/7 |
| Không khí | 3 | 3 | 0/2 | — | — |
| Phúc | 2 | 1 | 0/0 | — | — |
| Tài | 7 | 5 | 2/16 | 0/7 | 0/7 |
| chau | 5 | 4 | 0/0 | — | — |
| son | 5 | 5 | 0/0 | — | — |
| toan | 7 | 6 | 0/10 | 0/7 | 0/7 |
| tuan | 6 | 2 | 0/0 | — | — |

### Anh

**Đại diện và thành viên**

- **M18** → M21 (0.8411)
- **M19** · đứng riêng

Điểm giữa các đại diện cùng lớp. M18–M19 `0.7080`


| Mẫu | Ngày | Tên gốc | Cùng lớp gần nhất khác ngày | Khác lớp gần nhất khác ngày | Margin |
|---|---|---|---|---|---:|
| M18 | 2026-12-02 | Anh_phongTai | — | M16 · 0.7666 | — |
| M19 | 2026-12-02 | Anh_phongTai | — | M06 · 0.9273 | — |
| M21 | 2026-12-02 | Anh_phongTai | — | M16 · 0.8344 | — |

### Dương

**Đại diện và thành viên**

- **M41** → M44 (0.8907)

| Mẫu | Ngày | Tên gốc | Cùng lớp gần nhất khác ngày | Khác lớp gần nhất khác ngày | Margin |
|---|---|---|---|---|---:|
| M41 | 2026-12-04 | Duong_dangky_01 | — | M05 · 0.9324 | — |
| M44 | 2026-12-04 | Duong_xacminh_01 | — | M05 · 0.8863 | — |

### Huy

**Đại diện và thành viên**

- **M34** → M35 (0.8305), M37 (0.9525), M38 (0.9024), M39 (0.8845), M40 (0.8771)
- **M36** · đứng riêng

Điểm giữa các đại diện cùng lớp. M34–M36 `0.7718`


| Mẫu | Ngày | Tên gốc | Cùng lớp gần nhất khác ngày | Khác lớp gần nhất khác ngày | Margin |
|---|---|---|---|---|---:|
| M34 | 2026-12-04 | Huy_phongTai | — | M09 · 0.9529 | — |
| M35 | 2026-12-04 | Huy_phongTai | — | M01 · 0.9214 | — |
| M36 | 2026-12-04 | Huy_phongTai | — | M05 · 0.8818 | — |
| M37 | 2026-12-04 | Huy_phongTai | — | M06 · 0.9341 | — |
| M38 | 2026-12-04 | Huy_phongTai | — | M29 · 0.9175 | — |
| M39 | 2026-12-04 | Huy_phongTai | — | M28 · 0.8746 | — |
| M40 | 2026-12-04 | Huy_phongTai | — | M28 · 0.9168 | — |

### Không khí

**Đại diện và thành viên**

- **M23** · đứng riêng
- **M32** · đứng riêng
- **M33** · đứng riêng

Điểm giữa các đại diện cùng lớp. M23–M32 `0.5752` · M23–M33 `0.5085` · M32–M33 `0.6261`


| Mẫu | Ngày | Tên gốc | Cùng lớp gần nhất khác ngày | Khác lớp gần nhất khác ngày | Margin |
|---|---|---|---|---|---:|
| M23 | 2026-12-03 | kk_phongTai | M32 · 0.5752 | — | — |
| M32 | 2026-12-04 | kk_phongTai | M23 · 0.5752 | — | — |
| M33 | 2026-12-04 | kk_phongTai | M23 · 0.5085 | — | — |

### Phúc

**Đại diện và thành viên**

- **M42** → M45 (0.9010)

| Mẫu | Ngày | Tên gốc | Cùng lớp gần nhất khác ngày | Khác lớp gần nhất khác ngày | Margin |
|---|---|---|---|---|---:|
| M42 | 2026-12-04 | Phuc_dangky_01 | — | M29 · 0.9396 | — |
| M45 | 2026-12-04 | Phuc_xacminh_01 | — | M29 · 0.8545 | — |

### Tài

**Đại diện và thành viên**

- **M11** · đứng riêng
- **M12** · đứng riêng
- **M30** · đứng riêng
- **M31** → M46 (0.8273), M47 (0.8532)
- **M43** · đứng riêng

Điểm giữa các đại diện cùng lớp. M11–M12 `0.6091` · M11–M30 `0.2137` · M11–M31 `0.2816` · M11–M43 `0.0657` · M12–M30 `0.1556` · M12–M31 `0.1553` · M12–M43 `-0.2676` · M30–M31 `-0.1503` · M30–M43 `0.0606` · M31–M43 `0.4548`


| Mẫu | Ngày | Tên gốc | Cùng lớp gần nhất khác ngày | Khác lớp gần nhất khác ngày | Margin |
|---|---|---|---|---|---:|
| M11 | 2026-12-01 | Tai_phongTai | M31 · 0.2816 | M27 · 0.5402 | -0.2586 |
| M12 | 2026-12-01 | Tai_phongTai | M30 · 0.1556 | M27 · 0.4997 | -0.3441 |
| M30 | 2026-12-03 | Tai_phongTai | M11 · 0.2137 | M14 · 0.5869 | -0.3731 |
| M31 | 2026-12-03 | Tai_phongTai | M47 · 0.8532 | M05 · 0.8734 | -0.0202 |
| M43 | 2026-12-04 | Tai_dangky_01 | M31 · 0.4548 | M28 · 0.7712 | -0.3164 |
| M46 | 2026-12-04 | Tai_xacminh_01 | M31 · 0.8273 | M06 · 0.8448 | -0.0175 |
| M47 | 2026-12-04 | Tai_xacminh_02 | M31 · 0.8532 | M19 · 0.8918 | -0.0386 |

### chau

**Đại diện và thành viên**

- **M06** → M09 (0.9591)
- **M07** · đứng riêng
- **M08** · đứng riêng
- **M10** · đứng riêng

Điểm giữa các đại diện cùng lớp. M06–M07 `-0.0756` · M06–M08 `0.5577` · M06–M10 `0.1395` · M07–M08 `0.2504` · M07–M10 `0.5437` · M08–M10 `0.4997`


| Mẫu | Ngày | Tên gốc | Cùng lớp gần nhất khác ngày | Khác lớp gần nhất khác ngày | Margin |
|---|---|---|---|---|---:|
| M06 | 2026-12-01 | Chau_phongTai | — | M34 · 0.9405 | — |
| M07 | 2026-12-01 | Chau_phongTai | — | M27 · 0.2753 | — |
| M08 | 2026-12-01 | Chau_phongTai | — | M21 · 0.7652 | — |
| M09 | 2026-12-01 | Chau_phongTai | — | M34 · 0.9529 | — |
| M10 | 2026-12-01 | Chau_phongTai | — | M27 · 0.6533 | — |

### son

**Đại diện và thành viên**

- **M13** · đứng riêng
- **M14** · đứng riêng
- **M15** · đứng riêng
- **M16** · đứng riêng
- **M17** · đứng riêng

Điểm giữa các đại diện cùng lớp. M13–M14 `0.6551` · M13–M15 `0.7656` · M13–M16 `0.7062` · M13–M17 `0.2474` · M14–M15 `0.6321` · M14–M16 `0.5249` · M14–M17 `0.5008` · M15–M16 `0.7975` · M15–M17 `0.2380` · M16–M17 `0.0541`


| Mẫu | Ngày | Tên gốc | Cùng lớp gần nhất khác ngày | Khác lớp gần nhất khác ngày | Margin |
|---|---|---|---|---|---:|
| M13 | 2026-12-01 | Son_phongTai | — | M27 · 0.7007 | — |
| M14 | 2026-12-01 | Son_phongTai | — | M30 · 0.5869 | — |
| M15 | 2026-12-01 | Son_phongTai | — | M27 · 0.7351 | — |
| M16 | 2026-12-01 | Son_phongTai | — | M25 · 0.8431 | — |
| M17 | 2026-12-01 | Son_phongTai | — | M27 · 0.3982 | — |

### toan

**Đại diện và thành viên**

- **M01** · đứng riêng
- **M02** · đứng riêng
- **M03** → M05 (0.8359)
- **M04** · đứng riêng
- **M20** · đứng riêng
- **M22** · đứng riêng

Điểm giữa các đại diện cùng lớp. M01–M02 `0.5653` · M01–M03 `0.7255` · M01–M04 `0.7787` · M01–M20 `0.7566` · M01–M22 `0.7422` · M02–M03 `0.5509` · M02–M04 `0.6017` · M02–M20 `0.6395` · M02–M22 `0.6749` · M03–M04 `0.5780` · M03–M20 `0.6747` · M03–M22 `0.6175` · M04–M20 `0.7897` · M04–M22 `0.6340` · M20–M22 `0.6820`


| Mẫu | Ngày | Tên gốc | Cùng lớp gần nhất khác ngày | Khác lớp gần nhất khác ngày | Margin |
|---|---|---|---|---|---:|
| M01 | 2026-12-01 | Toan_phongTai | M20 · 0.7566 | M35 · 0.9214 | -0.1648 |
| M02 | 2026-12-01 | Toan_phongTai | M22 · 0.6749 | M21 · 0.7897 | -0.1148 |
| M03 | 2026-12-01 | Toan_phongTai | M20 · 0.6747 | M27 · 0.8529 | -0.1782 |
| M04 | 2026-12-01 | Toan_phongTai | M20 · 0.7897 | M44 · 0.8599 | -0.0702 |
| M05 | 2026-12-01 | Toan_phongTai | M20 · 0.7924 | M41 · 0.9324 | -0.1400 |
| M20 | 2026-12-02 | Toan_phongTai | M05 · 0.7924 | M31 · 0.8490 | -0.0566 |
| M22 | 2026-12-02 | Toan_phongTai | M05 · 0.7876 | M37 · 0.8945 | -0.1069 |

### tuan

**Đại diện và thành viên**

- **M24** → M25 (0.8722), M27 (0.8191)
- **M26** → M28 (0.9365), M29 (0.8853)

Điểm giữa các đại diện cùng lớp. M24–M26 `0.5771`


| Mẫu | Ngày | Tên gốc | Cùng lớp gần nhất khác ngày | Khác lớp gần nhất khác ngày | Margin |
|---|---|---|---|---|---:|
| M24 | 2026-12-03 | Tuan_phongTai | — | M03 · 0.8020 | — |
| M25 | 2026-12-03 | Tuan_phongTai | — | M06 · 0.8857 | — |
| M26 | 2026-12-03 | Tuan_phongTai | — | M40 · 0.9092 | — |
| M27 | 2026-12-03 | Tuan_phongTai | — | M03 · 0.8529 | — |
| M28 | 2026-12-03 | Tuan_phongTai | — | M40 · 0.9168 | — |
| M29 | 2026-12-03 | Tuan_phongTai | — | M42 · 0.9396 | — |

## Lượt loại trước khi tính cosine

| Ngày | Tên | UUID | Lý do |
|---|---|---|---|
| 2026-12-01 | — | `ae1cc772-a17b-47dd-851a-ebec20450ff7` | Trạng thái HARDWARE/ABORTED |
| 2026-12-04 | Tai_phongTai | `295402c9-a4a8-43f4-b9c2-b19c48c73bc1` | Bản xuất chưa chốt |
| 2026-12-04 | — | `1f00ce92-dca2-43d8-b70b-bd4166657685` | Trạng thái HARDWARE/ERROR |

## Cách chạy lại

```powershell
& 'D:/PBL6/.venv/Scripts/python.exe' -B -m scripts.compare_december_web_v1
```
