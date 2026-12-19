# RoboNose · Thử nghiệm 30 cấu hình trên 10 người

**Chưa có cấu hình đủ tin cậy để thay model hiện tại.** D1_KRR đứng đầu khi chọn nội bộ, nhưng trên 7 lượt quen ngoài tập học, nó xác nhận đúng 0, gọi sai tên 2 và từ chối 5. Nó cũng nhận nhầm 1/6 lượt lạ. D1_LRstrong đứng đầu về Top-1 nội bộ, nhưng xếp Tài đầu cả 7 lượt quen ngày 18/12. Hai lượt xác nhận đúng của nó đều là Tài. Một lượt Cúc bị nhận thành Phúc. Không cấu hình nào xác nhận đúng Dương hoặc Phúc.

## Cách đọc và phạm vi

- 146 lượt huấn luyện gồm 105 lượt tháng 11 và 41 lượt từ 01–04/12, 10 người, 15 ngày. Đây là bài toán nhiều mẫu mỗi người. Không so trực tiếp với DSRM một mẫu mỗi người.
- Mỗi lần giữ riêng một ngày. Chỉ dùng phần học để ước lượng tham số. Có 134/146 lượt có người cùng tên trong phần học. 12 lượt còn lại không tính vào Top-1 và số đúng tên nội bộ.
- Trước khi chấm ngoài, xếp theo số xác nhận đúng nội bộ giảm dần, số sai tên tăng dần, rồi Top-1 giảm dần và mã cấu hình. Tệp results/lock.json lưu thứ tự, ngưỡng, UUID và mã băm model. Đây là kết quả phát triển, có dùng cùng dự đoán ngoài fold để đặt ngưỡng và lựa chọn.
- Mỗi lượt nội bộ bỏ điểm của tên thật và lấy điểm cao nhất còn lại để mô phỏng người ngoài. Chọn ngưỡng sao cho tối đa 7/146 điểm này vượt ngưỡng. Đây là phép mô phỏng, tên thật vẫn có thể đã tham gia huấn luyện. Không đảm bảo tỷ lệ nhận nhầm dưới 5% trên người mới.
- 7 lượt quen ngày 18/12 gồm Dương 2, Phúc 3, Tài 2. 6 lượt lạ thuộc Quốc, Cúc, Anh vào các ngày khác. Hai mẫu không khí không tham gia. Không dùng 13 lượt này để fit, chọn cấu hình hoặc đặt ngưỡng. Đây là dữ liệu đã xem trong các vòng trước, chưa phải kiểm định mù. Người ngoài và người quen khác ngày nên điều kiện đo có thể ảnh hưởng kết quả.
- Top-1 là số lần người đúng đứng đầu trước ngưỡng. Đúng, sai tên và từ chối nhầm tính trên người quen sau ngưỡng. Cột cuối là số lượt lạ bị từ chối đúng. UNKNOWN chỉ có nghĩa là không chấp nhận tên.

## Xếp hạng đã khóa trước khi kiểm tra ngoài

| Hạng | Cấu hình | Top-1 /134 | Đúng /134 | Sai tên /134 | Top-1 /7 | Đúng /7 | Sai tên /7 | Từ chối nhầm /7 | Từ chối lạ /6 |
|---:|---|---:|---:|---:|---:|---:|---:|---:|---:|
| 1 | D1_KRR | 22 | 5 | 7 | 1 | 0 | 2 | 5 | 5 |
| 2 | D1_LRstrong | 32 | 3 | 5 | 2 | 2 | 0 | 5 | 5 |
| 3 | D1_LRall | 24 | 3 | 6 | 2 | 1 | 0 | 6 | 6 |
| 4 | D3_LRstrong | 27 | 2 | 5 | 2 | 0 | 2 | 5 | 4 |
| 5 | F2_DTW | 20 | 2 | 6 | 1 | 0 | 0 | 7 | 6 |
| 6 | D3_RMS | 15 | 1 | 5 | 0 | 0 | 0 | 7 | 6 |
| 7 | F2_RMS | 16 | 1 | 6 | 1 | 0 | 0 | 7 | 6 |
| 8 | F2_LRstrong | 28 | 1 | 7 | 2 | 1 | 0 | 6 | 6 |
| 9 | D3_LRall | 22 | 1 | 7 | 2 | 0 | 1 | 6 | 5 |
| 10 | D1_LRshape | 20 | 1 | 7 | 2 | 1 | 2 | 4 | 5 |
| 11 | D1_LRwin | 20 | 1 | 7 | 2 | 1 | 0 | 6 | 6 |
| 12 | D3_LRshape | 20 | 1 | 7 | 2 | 1 | 2 | 4 | 5 |
| 13 | F2_LRshape | 20 | 1 | 7 | 2 | 1 | 2 | 4 | 5 |
| 14 | F2_KRR | 17 | 1 | 7 | 2 | 0 | 2 | 5 | 6 |
| 15 | D3_LRwin | 25 | 0 | 5 | 2 | 0 | 1 | 6 | 5 |
| 16 | D1_RMS | 17 | 0 | 5 | 3 | 0 | 0 | 7 | 6 |
| 17 | D3_DTW | 17 | 0 | 5 | 0 | 0 | 0 | 7 | 6 |
| 18 | D1_LRwarp | 27 | 0 | 6 | 2 | 0 | 0 | 7 | 6 |
| 19 | D1_LR6 | 26 | 0 | 6 | 2 | 0 | 0 | 7 | 6 |
| 20 | D1_DTW | 17 | 0 | 6 | 3 | 0 | 0 | 7 | 6 |
| 21 | D1_Maha | 17 | 0 | 6 | 3 | 0 | 0 | 7 | 6 |
| 22 | D3_Maha | 16 | 0 | 6 | 0 | 0 | 0 | 7 | 6 |
| 23 | F2_LRall | 25 | 0 | 7 | 2 | 0 | 0 | 7 | 6 |
| 24 | F2_LRwin | 23 | 0 | 7 | 2 | 1 | 0 | 6 | 6 |
| 25 | D3_KRR | 19 | 0 | 7 | 1 | 0 | 1 | 6 | 6 |
| 26 | F2_Maha | 16 | 0 | 7 | 1 | 0 | 0 | 7 | 6 |
| 27 | D3_LR6 | 15 | 0 | 7 | 2 | 0 | 0 | 7 | 6 |
| 28 | D3_LRwarp | 15 | 0 | 7 | 2 | 0 | 0 | 7 | 6 |
| 29 | F2_LR6 | 11 | 0 | 7 | 1 | 0 | 0 | 7 | 6 |
| 30 | F2_LRwarp | 11 | 0 | 7 | 1 | 0 | 0 | 7 | 6 |

## Từng lượt, hiển thị ứng viên rồi đến quyết định

| Ngày giờ | Nhãn thật | D1_KRR | D1_LRstrong | D1_LRall |
|---|---|---|---|---|
| 2026-11-17 19:52 | Cúc | Dương / UNKNOWN | Tài / UNKNOWN | Toàn / UNKNOWN | 
| 2026-11-25 16:33 | Quốc | Tài / UNKNOWN | Tài / UNKNOWN | Dương / UNKNOWN | 
| 2026-11-30 16:37 | Cúc | Dương / UNKNOWN | Phúc / Phúc | Toàn / UNKNOWN | 
| 2026-12-02 09:39 | Anh | Tài / Tài | Tài / UNKNOWN | Tài / UNKNOWN | 
| 2026-12-02 09:49 | Anh | Toàn / UNKNOWN | Tài / UNKNOWN | Tài / UNKNOWN | 
| 2026-12-02 10:05 | Anh | Tài / UNKNOWN | Tài / UNKNOWN | Tài / UNKNOWN | 
| 2026-12-18 16:04 | Dương | Tài / Tài | Tài / UNKNOWN | Tài / UNKNOWN | 
| 2026-12-18 16:12 | Phúc | Tài / Tài | Tài / UNKNOWN | Tài / UNKNOWN | 
| 2026-12-18 16:21 | Phúc | Tài / UNKNOWN | Tài / UNKNOWN | Tài / UNKNOWN | 
| 2026-12-18 16:28 | Tài | Tài / UNKNOWN | Tài / Tài | Tài / Tài | 
| 2026-12-18 16:37 | Dương | Tài / UNKNOWN | Tài / UNKNOWN | Tài / UNKNOWN | 
| 2026-12-18 16:47 | Phúc | Tài / UNKNOWN | Tài / UNKNOWN | Tài / UNKNOWN | 
| 2026-12-18 16:54 | Tài | Toàn / UNKNOWN | Tài / Tài | Tài / UNKNOWN | 

## Kiến trúc

D1 lấy trung bình 30 điểm cuối nền. D3 lấy trung vị 30 điểm sát lúc tiếp xúc, thiếu thì dùng 30 điểm cuối nền. F2 lấy trung bình hai mốc. Cả ba dùng 6 kênh, log điện trở khí và 120 điểm tiếp xúc. Thử 10 cách chấm cho mỗi mốc. Các biến thể chỉ xét hình dạng sau khi trừ trung bình có thể tương đương giữa các mốc.

- RMS dùng khoảng cách toàn chuỗi. DTW căn riêng từng kênh trên 30 đoạn 4 giây, lệch tối đa 2 đoạn. Maha dùng hiệp phương sai OAS từ chênh lệch hai nửa nền. Ba cách này lấy điểm tốt nhất theo người. KRR dùng Kernel Ridge RBF đa lớp với độ rộng theo trung vị khoảng cách bình phương, hệ số 0,2. Các cách này tính lại scale IQR trên fold học.
- Sáu cấu hình Logistic Regression cân bằng hai lớp. Bản full dùng 878 cặp cùng người và 8.795 cặp khác người, tất cả đều khác ngày. Nhiều cặp dùng chung lượt. LR6 dùng RMS từng kênh, LRwarp dùng DTW, LRshape dùng RMS sau khi trừ trung bình chuỗi, LRwin dùng RMS bốn đoạn 30 giây. LRall ghép 42 đặc trưng. LRstrong dùng cùng 42 đặc trưng với C = 0,005 thay cho 0,1. Khoảng cách qua log1p và StandardScaler trên cặp học. Điểm mỗi người là điểm cao nhất của các mẫu người đó, có thể thiên về người có nhiều mẫu.
- Chỉ chấp nhận ứng viên duy nhất vượt ngưỡng. Đây là bộ thử nghiệm mới, không áp luật đồng thuận 3/4 của SessionMatcher. Không có bước bù nhiệt độ hay độ ẩm. Không tự động gán danh tính trong ứng dụng.

## Chạy lại trong workspace

Giải nén để thư mục dsrm_experiment nằm cạnh person_classifier_dec01_04. Dùng Python có NumPy 2.4.6, SciPy 1.17.1, scikit-learn 1.9.1 và joblib 1.6.0. Chỉ mở joblib từ nguồn tin cậy. Model có lưu tín hiệu đã trừ nền và nhãn người, cần giữ riêng tư. ZIP không kèm raw. Chạy train sẽ ghi lại model và thứ tự, nên dùng bản sao nếu cần giữ kết quả cũ.

```powershell
$ml = (Get-Content configs/paths.local.json -Raw | ConvertFrom-Json).web_model_python
& $ml -B dsrm_experiment/experiment.py train
& $ml -B dsrm_experiment/experiment.py test
& $ml -B dsrm_experiment/report.py
& $ml -B dsrm_experiment/predict.py "DUONG_DAN_THU_MUC_LUOT_DO" D1_LRstrong
```

results/cv.json chứa dự đoán theo ngày. results/test.json chứa kết quả 13 lượt của từng cấu hình. Lệnh test dùng nhãn và hash đã lưu của gói Delta cùng raw trong data/test và TEST_3_NGUOI. Lệnh predict đọc thư mục có raw.csv và metadata.json qua bộ đọc Delta.
