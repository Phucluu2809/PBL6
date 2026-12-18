# Thiết kế đánh giá trước khi huấn luyện

- Dự đoán 1 trong 9 người từ **một lượt**. Không có lớp người lạ. Chỉ dùng dữ liệu 01–04/12/2026 tại bốn thư mục ngày trong data. Không dùng checkpoint, gallery hoặc scaler của các tháng khác.
- Chọn bản xuất HARDWARE, COMPLETE, đã chốt, có nhãn người. Loại mẫu không khí. Không tách cửa sổ từ cùng lượt sang các tập khác nhau. Dừng nếu trùng UUID hoặc SHA-256. Các lỗi tín hiệu phải được báo.
- Giữ riêng lượt cuối của từng người và mọi lượt xacminh. Như vậy đã bao gồm cả hai lượt xác minh Tài ngày 04/12. Dùng phần này một lần sau khi khóa ứng viên. Đây là chia theo thứ tự từng người, không phải mốc thời gian chung. Dữ liệu từng được phân tích ở dự án cũ.
- Phát triển trên phần còn lại. Leave-one-trial-out (LOO) trên các lớp có ít nhất hai lượt trong tập phát triển, giữ các lớp chỉ có một lượt trong train. Xếp hạng theo số đúng Top-1, sau đó recall trung bình theo lớp có query và Top-2. Báo thêm F1. Cập nhật bảng sau mỗi ứng viên.
- So sánh đáp ứng đã trừ nền với tín hiệu có giữ mức tuyệt đối, đo riêng khả năng đoán bằng nền. Không đưa tên, ngày giờ, vị trí file, mã phiên, UUID, độ dài WAIT, thứ tự hoặc thông tin thao tác vào vector. Chỉ dùng cảm biến. Đặc trưng đã trừ nền cũng có thể còn ảnh hưởng môi trường.
- Chỉ tiêu chính trên 10 lượt để riêng là Top-1 > 80% (ít nhất 9/10). Báo thêm LOO 44 lượt, giữ nguyên phiên hoặc ngày và chỉ chấm những query còn người đó trong train. Phải báo mẫu số, lớp vắng, các ca sai và nguy cơ phụ thuộc phiên. Không bỏ người, đổi cách chia hoặc dùng Top-2 để đạt mục tiêu.
- Nếu cần phát triển tiếp sau khi mở 10 lượt, giữ nguyên báo cáo lần đầu. Mọi cải tiến hậu kiểm phải đánh dấu thăm dò và kiểm tra bằng đánh giá lồng nhau. Không xem lần thử lại trên cùng tập là độc lập.
