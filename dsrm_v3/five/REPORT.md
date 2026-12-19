# DSRM · Kiểm tra ngày 18/12

Mỗi ô ghi cấu hình được chọn theo Top-1 kiểm định chéo theo ngày trên dữ liệu đến 04/12 và kết quả Top-1 trên 7 lượt ngày 18/12. Có 99 cấu hình dùng lại và 9 Siamese CNN mới. Các lần thử trước đã xem ngày 18/12.

| Họ | T11+12, 146 mẫu | T12, 41 mẫu | T11+12, 126 mẫu cùng 8 người |
|---|---|---|---|
| RMS V3 | D1 3/7 | D3 1/7 | D1 3/7 |
| DTW | F2 1/7 | D3 0/7 | D1 3/7 |
| Kernel Ridge | D1 1/7 | D3 1/7 | D1 1/7 |
| Logistic Regression | D1_LRstrong 2/7 | D3_LRwin 1/7 | F2_LRstrong 2/7 |
| Cửa sổ không bù | D1 1/7 | D1 1/7 | D1 1/7 |
| Bù nhiệt độ và độ ẩm | D1 2/7 | D1 0/7 | D1 2/7 |
| Siamese CNN | D1 0/7 | D1 0/7 | D1 0/7 |

## Xác minh trên bộ gộp 146 mẫu

| Cấu hình | CV Top-1 | Đúng tên | Sai tên | Từ chối quen | Từ chối lạ | Từ chối khí |
|---|---|---|---|---|---|---|
| D1_RMS | 17/134 | 0 | 0 | 7 | 6/6 | 2/2 |
| F2_DTW | 20/134 | 0 | 0 | 7 | 6/6 | 2/2 |
| D1_KRR | 22/134 | 0 | 2 | 5 | 5/6 | 2/2 |
| D1_LRstrong | 32/134 | 2 | 0 | 5 | 5/6 | 2/2 |
| D1_window | 24/134 | 0 | 0 | 7 | 6/6 | 2/2 |
| D1_env | 20/134 | 0 | 0 | 7 | 6/6 | 2/2 |
| D1_CNN | 24/134 | 0 | 0 | 7 | 6/6 | 2/2 |

CV chỉ tính các lượt có người tương ứng trong phần học từng vòng. Sáu lượt lạ của Quốc, Cúc, Anh thuộc các ngày khác. Hai mẫu khí được chấm riêng. Ngưỡng lấy từ điểm sai danh tính trong CV.

D1_LRstrong xếp Tài đầu cả 7 lượt. D1_env xếp Dương đầu cả 7 lượt. D3_CNN đạt 3/7 ở bộ 126 mẫu nhưng chỉ 13/119 trong CV, so với 24/119 của D1_CNN. Đây là quan sát sau test. Chưa đủ bằng chứng để thay RMS hoặc triển khai xác minh.

Xem lock.json để tra cấu hình và ngưỡng, results.json để tra từng dự đoán. Chạy dsrm_v3/five.py trong dự án gốc với Python ML. CNN dùng hai nhánh chung trọng số, vector 16 chiều, cosine, cặp khác ngày, 24 epoch và một seed.
