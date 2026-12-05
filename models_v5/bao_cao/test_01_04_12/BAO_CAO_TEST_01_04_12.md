# Test RoboNose trên dữ liệu 1–4/12/2026

Test offline với checkpoint đã lưu. V4 là mốc cũ có Top-1 validation cao nhất (54/76). V3 là mốc cũ có MRR hardware cao nhất. V5 mean và median dùng cùng ResCNN64 đóng băng. Mỗi model chấm cùng truy vấn và danh sách ứng viên trong từng giao thức.

Có **44 lượt người đủ điều kiện**, 6 lượt loại trước suy luận và 19 lượt hợp lệ nhưng thiếu điều kiện đối sánh.

## Kết quả Top-1

**Khác phiên.** Mỗi lượt thông thường đối sánh với các lượt thông thường và các mẫu đăng ký khác phiên trong bốn ngày. Nhãn lấy theo tên lượt. Truy vấn cần có ứng viên cùng người và ít nhất một nhãn khác. Điểm là xếp hạng cosine, chưa áp ngưỡng xác nhận danh tính.

| Ngày | ResCNN64 gốc | V3 | V4 | V5 mean | V5 median |
|---|---:|---:|---:|---:|---:|
| 2026-12-01 | 0/7 | 0/7 | 0/7 | 0/7 | 0/7 |
| 2026-12-02 | 0/2 | 0/2 | 0/2 | 0/2 | 0/2 |
| 2026-12-03 | 0/2 | 0/2 | 0/2 | 0/2 | 0/2 |
| 2026-12-04 | 2/7 | 3/7 | 3/7 | 3/7 | 3/7 |
| Tổng | 2/18 | 3/18 | 3/18 | 3/18 | 3/18 |

**Đăng ký–xác minh 4/12.** Chấm các lượt `xacminh` với ba lượt `dangky` cùng phiên ngày 4/12. Đây là phép xếp hạng trong kịch bản đăng ký, báo riêng với kết quả khác phiên.

| Model | Top-1 khác phiên | MRR khác phiên | Top-1 đăng ký–xác minh |
|---|---:|---:|---:|
| ResCNN64 gốc | 2/18 | 0.2751 | 2/4 |
| V3 | 3/18 | 0.3017 | 2/4 |
| V4 | 3/18 | 0.3013 | 2/4 |
| V5 mean | 3/18 | 0.2919 | 2/4 |
| V5 median | 3/18 | 0.2860 | 2/4 |

[Kết quả từng lượt](ket_qua_tung_luot.csv) · [Các lượt không chấm và lý do](luot_khong_cham.csv)

## Ảnh trước và sau tiền xử lý

Mỗi ngày chọn lượt người có drift nền lớn nhất trong các lượt đủ điều kiện. Cột trái vẽ raw theo pha. Cột giữa chồng exposure chuẩn hóa trước MLP và các tensor sau MLP. Cột phải là hiệu `sau − trước` trên cùng trục thời gian. V4 kết hợp điểm cosine của ba nhánh, vì vậy hình hiển thị riêng hai tensor có MLP của V4.

[CSV trước và sau tiền xử lý của các lượt trong hình](tin_hieu_truoc_sau.csv)

### 2026-12-01 · toan

Lượt `8a08f4ec-1276-4b72-9432-3767bb799f26`, drift nền lớn nhất **2.20%**.

![Raw và tín hiệu trước/sau MLP ngày 2026-12-01](2026-12-01_8a08f4ec.png)

### 2026-12-02 · Anh

Lượt `60bffe0e-24fd-4833-8a65-8c9b888f40c9`, drift nền lớn nhất **2.54%**.

![Raw và tín hiệu trước/sau MLP ngày 2026-12-02](2026-12-02_60bffe0e.png)

### 2026-12-03 · Tài

Lượt `72e8f501-2b55-417f-b153-3fdd58e655b7`, drift nền lớn nhất **1.66%**.

![Raw và tín hiệu trước/sau MLP ngày 2026-12-03](2026-12-03_72e8f501.png)

### 2026-12-04 · Tài

Lượt `031ec545-959e-47c8-8818-896de6b7893a`, drift nền lớn nhất **5.74%**.

![Raw và tín hiệu trước/sau MLP ngày 2026-12-04](2026-12-04_031ec545.png)

## Chạy lại

```powershell
& 'D:/PBL6/.venv/Scripts/python.exe' -B -m models_v5.evaluate_december
```
