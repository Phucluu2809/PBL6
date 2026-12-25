# RoboNose · Lời trình bày khoảng 3 phút

## Mở đầu · Trang 1

Trong lượt đo ngày 4 tháng 12, nhóm em đã biết mẫu P2 thuộc về người P. Khi đưa cùng lượt này qua ba phương pháp, V3 chọn D, V4 chọn T, còn Features36 chọn P. Nếu bỏ phiếu, mỗi người được đúng một phiếu. Vậy hệ thống dựa vào đâu để cuối cùng chọn đúng P?

## Từ tín hiệu đến đầu vào · Trang 3–4

Trước hết, nhóm em lấy sáu kênh tín hiệu ở tần số một lần mỗi giây. Mỗi kênh có 60 điểm nền và 120 điểm tiếp xúc. Trên biểu đồ trang 4, cùng một điện áp đầu pha nhưng nếu so với nền của V4, mức tăng là khoảng 46 milivôn. Nếu so với 30 giây sát lúc tiếp xúc theo Features36, mức tăng chỉ còn khoảng 2,6 milivôn. Như vậy, ngay từ bước chọn mốc, ba phương pháp đã nhìn thấy những mức thay đổi khác nhau.

## Ba cách biểu diễn · Trang 7–10

V3 và V4 cùng sử dụng ResCNN64. Mạng này học các dạng biến thiên theo thời gian trên sáu kênh rồi nén mỗi đầu vào thành 64 giá trị.

Ở V3, nhóm em dùng thêm một mạng nhỏ để đọc diễn biến trong pha nền. Mạng dự đoán hai hệ số cho mỗi kênh, một hệ số dịch mức tín hiệu và một hệ số thay đổi độ dốc. Sau khi hiệu chỉnh, V3 mã hóa tín hiệu một lần.

Nếu phần hiệu chỉnh vô tình làm yếu thông tin cần nhận diện thì sao? Mời thầy cô nhìn vào ba nhánh ở trang 9. V4 giữ một đường trực tiếp và hai đường có hiệu chỉnh. Ba đường cùng dùng một bộ trọng số ResCNN64. Khi so khớp, đường trực tiếp chiếm 60%, còn hai đường kia mỗi đường chiếm 20%.

Phương pháp thứ ba là Features36. Trên mỗi kênh, nhóm em lấy bốn trung vị theo thời gian, độ rộng phân bố và độ dốc. Sáu đặc trưng nhân với sáu kênh tạo thành 36 giá trị. Hai mẫu càng gần nhau theo khoảng cách Euclid thì càng được xếp cao.

## Vì sao P đứng đầu? · Trang 12–13

Quay lại lượt P2. Trên biểu đồ trang 13, P1 là mẫu duy nhất có cả ba thanh nằm bên phải mốc 0. P1 đứng thứ hai ở V3 và V4, đồng thời đứng đầu ở Features36. Sau khi chuẩn hóa và nhân trọng số, ba phần đóng góp cộng lại thành khoảng 0,853 điểm. T1 chỉ đạt khoảng 0,090 điểm. Nhờ giữ lại mức chênh lệch giữa các ứng viên, hệ thống xếp P1 đầu tiên dù không có đa số phiếu.

## Kết quả và giới hạn · Trang 15–19

Qua ba phiên, nhóm em có 13 lượt thử sau khi đăng ký đủ ba người. V4 và Gallery Z+BME cùng đúng 7 lượt. Ngày 4 tháng 12, ghép điểm sửa được một lỗi của V4. Ngày 19 tháng 12, điều ngược lại xảy ra. Vì vậy, kết quả hiện tại giúp nhóm giải thích từng quyết định, nhưng chưa chứng minh ghép điểm làm tăng độ chính xác trên phiên mới.

Ứng dụng trả về danh sách người gần nhất. Để xác minh người ngoài danh sách, nhóm còn cần lượt thử của người chưa đăng ký. Riêng tác vụ cà phê sử dụng bảy đặc trưng và hồi quy logistic để phân loại một lượt đo, nên không cần đăng ký mẫu của từng người.

---

## Câu hỏi khi bảo vệ

**Vì sao vẫn giữ ba phương pháp nếu kết quả bằng V4?**  
Ba phương pháp cho phép kiểm tra một quyết định từ tín hiệu đã bù, tín hiệu qua nhiều nhánh và từng thống kê theo kênh. Trên 13 lượt, ghép điểm và V4 có cùng số lượt đúng. Nếu mục tiêu chỉ là độ chính xác, dữ liệu hiện tại chưa đủ để kết luận nên chọn hệ kết hợp.

**V4 có phải là ba mạng CNN độc lập?**  
V4 gọi cùng một bộ mã hóa ba lần trên ba đầu vào. Hai bộ bù MLP có trọng số riêng. Vì thế số lần tính tăng lên, còn trọng số ResCNN64 vẫn được dùng chung.

**Vì sao lại có hai bộ trọng số?**  
60% – 20% – 20% là tỷ trọng của ba nhánh bên trong V4. Sau đó Gallery Z+BME kết hợp điểm đã chuẩn hóa của V3, V4 và Features36 với tỷ trọng 15% – 57% – 28%. Đây là các hệ số trong cấu hình đang khảo sát. Chưa có căn cứ để gọi chúng là tối ưu cho mọi phiên.

**Vì sao nhân vector với căn bậc hai của trọng số?**  
Vector truy vấn và vector tham chiếu cùng được nhân với căn trọng số. Khi lấy tích vô hướng, hai hệ số nhân với nhau tạo đúng trọng số cần dùng.

**Điểm 0,853 có phải là xác suất 85,3%?**  
Đây là tổng các điểm chuẩn hóa có trọng số trong tập mẫu đang xét. Điểm có thể âm hoặc lớn hơn 1. Để diễn giải thành xác suất cần một bước hiệu chuẩn riêng.

**Vì sao 23 lượt đo chỉ còn 13 lượt thử?**  
Mỗi phiên dùng ba lượt đầu của ba người làm chuẩn, tổng cộng chín lượt. Một lượt khác diễn ra trước khi có đủ cả ba chuẩn. Vì thế còn 23 − 9 − 1 = 13 lượt thử.

**Kênh Gas có giúp hệ thống đổi người đứng đầu không?**  
Kênh Gas đã tham gia tính các điểm cơ sở. Riêng quy tắc nâng hạng bổ sung không kích hoạt ở cả 13 lượt. Chưa thể quy kết trường hợp P2 đúng cho bước nâng hạng.
