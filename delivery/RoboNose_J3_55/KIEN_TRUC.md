# Kiến trúc J3 only_time và bộ chọn chuẩn L2

[Hướng dẫn vận hành](README.md) · [Kết quả thực nghiệm](KIEM_NGHIEM.md)

![Hai bước của hệ thống](images/kien_truc.png)

## 1. Bài toán và đầu vào

Trong một phiên, K người (K ≥ 2) cung cấp các lượt đăng ký có nhãn. L2 chọn đúng một lượt thật cho mỗi người. J3 so từng mẫu mới với K chuẩn đã khóa. Đầu ra là một trong K nhãn. Giả định người được thử nằm trong nhóm đã đăng ký. Không có lớp người lạ, không có cập nhật dựa trên đáp án thử.

| Kênh | Cảm biến | Trường trong raw.csv | Đại lượng đầu vào J3 |
|---|---|---|---|
| A0 | TGS2602 | tgs2602_voltage_v | Điện áp nhân 1.000 thành mV |
| A1 | MQ3 số 1 | mq3_1_voltage_v | mV |
| A2 | MQ135 số 2 | mq135_2_voltage_v | mV |
| A3 | MQ3 số 2 | mq3_2_voltage_v | mV |
| Gas | BME688 | gas_resistance_ohm | Điện trở dương theo Ω |

Năm kênh lấy đồng bộ theo các dòng BASELINE và EXPOSURE đã xuất. Thời gian và UUID chỉ dùng kiểm tra tính hợp lệ. Độ ẩm, nhiệt độ, tên thư mục, giờ trong ngày, thứ tự người và các dòng WAIT/RECOVERY không nằm trong vector nhận diện. Không quy đổi TGS2602 sang ppm. Không dùng dữ liệu Pi với cấu hình cảm biến khác.

## 2. Tham số được học từ đâu?

Dữ liệu hiệu chuẩn gồm 30 lượt phát triển ngày 01–03/12/2026. Một tệp [model/J3.json](model/J3.json) giữ các thống kê đã hiệu chuẩn cho 753 khoảng thời gian khác nhau trên 5 kênh. Mỗi khoảng chỉ lưu một lần. [j3/parameters.py](j3/parameters.py) lấy đúng những khoảng ứng với SO_DOAN ở dòng đầu run.py để tạo vector tham số. Đây là bộ đối sánh thống kê. Không cần tệp trọng số neural hay quá trình huấn luyện khi sử dụng. Chức năng `enroll` chỉ tạo trạng thái mới theo mẫu đăng ký của buổi hiện tại.

Mỗi đặc trưng có tâm là trung vị và thang đo là khoảng tứ phân vị trên các lượt phát triển. Nếu khoảng này quá nhỏ, dùng 1,4826 lần độ lệch tuyệt đối trung vị khi có thể. Các cột không khả dụng được bỏ khỏi phép tính khoảng cách. Bảng sau khi trích xuất gồm `center`, `scale`, `method`, `columns` và `r`.

Độ tin cậy lịch sử `r` dùng các cặp trong cùng phiên. Sau chuẩn hóa, nhóm theo cặp danh tính, lấy trung vị khoảng cách tuyệt đối từng nhóm, rồi lấy trung vị các nhóm cùng người và khác người. Một phiên có đủ hai nhóm cho tỷ số `r_s = d_khác / (d_cùng + d_khác + ε)`. Với m phiên có tỷ số hợp lệ, `r = (m × median(r_s) + 1,5) / (m + 3)`. Nếu không có phiên phù hợp, dùng 0,5. Cách tính này kéo ước lượng về 0,5 khi ít dữ liệu.

## 3. L2 chọn chuẩn trước khi nhận diện

1. Lấy trung vị 30 giây cuối nền cho mỗi kênh. L2 biến đổi gas thành `100 × ln(R)` trước khi trừ nền. Chia EXPOSURE thành **12 đoạn cố định, mỗi đoạn 10 giây**. Lấy trung vị từng đoạn rồi trừ nền để có ma trận 12 × 5.
2. Mỗi kênh có tỷ số bằng trung vị độ lớn của 12 giá trị chia cho độ lệch chuẩn mẫu của 60 điểm nền. Sàn mẫu số là 0,375 mV ở A0–A3 và 0,1 ở gas. Q là trung vị năm tỷ số. Q ≥ 2 yêu cầu ít nhất ba kênh có đáp ứng điển hình đạt hai lần dao động nền đã áp sàn.
3. Giữ các ứng viên Q ≥ 2 của từng người. Nếu một người không có lượt đạt, dùng lượt Q lớn nhất và đánh dấu yếu. Không loại truy vấn vì Q thấp.
4. Chia tín hiệu theo trung vị độ lệch chuẩn nền từng kênh của toàn bộ ứng viên đăng ký. Tạo hai ma trận gồm mức đáp ứng và phần biến thiên sau khi trừ trung bình theo thời gian từng kênh. Áp dụng asinh và chuẩn hóa độ dài mỗi ma trận. Độ giống của hai ứng viên là trung bình hai tích vô hướng.
5. Mỗi bộ chuẩn gồm một ứng viên mỗi người. Chọn bộ có mức giống nhau lớn nhất giữa hai người thấp nhất. Phá hòa bằng mức giống trung bình rồi bằng mã băm mẫu. Khi mỗi người có một chuẩn, kết quả chọn giữ nguyên các chuẩn đó.
6. Số tổ hợp là tích số ứng viên còn lại từng người. Với tối đa 50.000 tổ hợp, L2 xét toàn bộ (`exact`). Trên mức này, L2 khởi tạo bằng lượt Q cao nhất mỗi người, lần lượt tối ưu lựa chọn của một người trong khi cố định những người còn lại (`coordinate`). Thứ tự dựa trên mã băm chuẩn ban đầu. Dừng khi không còn thay đổi hoặc sau 5 vòng. Cách này giới hạn thời gian tìm kiếm nhưng có thể bỏ lỡ bộ chuẩn tối ưu.

Q mô tả độ nổi tín hiệu so với nền. L2 ưu tiên các chuẩn dễ phân biệt, chưa bảo đảm từng chuẩn đại diện tốt cho các lần đo sau. Biến `SO_DOAN` chỉ điều khiển J3. L2 luôn dùng 12 đoạn để việc đổi số đoạn J3 không đồng thời đổi bộ chuẩn.

## 4. J3 mã hóa một mẫu

- Với mỗi kênh analog, lấy điện áp từng điểm EXPOSURE trừ trung vị 30 điểm cuối BASELINE.
- Với gas, đặt R₀ bằng trung vị điện trở của 30 điểm cuối nền rồi tính `100 × ln(R / R₀)`. Thứ tự lấy trung vị và log ở J3 được giữ theo code gốc.
- Tạo N + 1 biên bằng cách làm tròn dãy từ 0 đến 120, cách nhau 120/N, theo `numpy.rint`. Mỗi điểm thuộc đúng một đoạn, không chồng lấn hoặc bỏ điểm. Tính trung vị từng đoạn của từng kênh. Ghép theo thứ tự A0, A1, A2, A3, gas. Kích thước vector là 5N.
- Với N = 55, có 45 đoạn hai điểm và 10 đoạn ba điểm. Trung vị của hai điểm là trung bình hai giá trị. Với N = 6, mỗi đoạn gồm 20 điểm. Với N = 120, mỗi đoạn chỉ có một điểm. Đoạn càng ngắn càng giữ nhiều dao động tức thời.
- Chuẩn hóa mỗi đặc trưng theo `z = (x − center) / scale`. Mức đáp ứng vẫn mang thông tin biên độ, kể cả khi nồng độ thay đổi. Bản only_time chỉ dùng mức đáp ứng theo thời gian, không thêm độ dốc hay tương quan như J3 đầy đủ.

## 5. So cặp và quyết định

Với hai chuẩn A, B đã chuẩn hóa, tính độ tách từng đặc trưng `s = |A − B|`. Đặt `g = s / (s + 0,5)`, `u = r × (0,2 + 0,8 × g)`. Chuẩn hóa các u hợp lệ thành trọng số w có tổng 1. Mỗi cặp có bộ w riêng. J3 cũng lưu trọng số chung từ độ tách nhỏ nhất trên toàn bộ các cặp để phá hòa.

Với truy vấn x, tính `d_A = Σ wᵢ |xᵢ − Aᵢ|` và tương tự cho B. Điểm biên là `(d_B − d_A) / (d_A + d_B + 10⁻¹²)`. Điểm dương cho A một phiếu, âm cho B, gần 0 trong sai số 10⁻¹² thì mỗi bên nửa phiếu.

So tất cả K(K−1)/2 cặp, mỗi cặp đúng một lần. Nhóm 2, 3, 4, 5 người lần lượt có 1, 3, 6, 10 cặp. Dung lượng bảng trọng số và số phép so mỗi lượt tăng theo số cặp. Người có tổng phiếu cao nhất thắng. Nếu bằng phiếu, xét tổng điểm biên có dấu, khoảng cách chung, cuối cùng mã băm để có thứ tự xác định. Phá hòa bằng mã băm không bổ sung bằng chứng cảm biến. Kiểm tra lại mẫu nếu gặp trường hợp này.

## 6. Khóa phiên và kiểm tra dữ liệu

`j3/session.py` kiểm tra trạng thái xuất, số dòng, UUID, boot ID, pha, thời gian, đường khí, PWM, profile, cờ hợp lệ và giới hạn ADC. Mẫu lỗi bị từ chối, không nội suy hoặc điền 0. Tệp phiên giữ đặc trưng chuẩn hóa, trọng số so cặp, dấu vết các ứng viên, mã băm và thời điểm kết thúc đăng ký. Không lưu ma trận raw trong tệp phiên.

`predict` từ chối khác phiên, khác boot, trùng UUID, trùng raw hoặc trùng chính ma trận tín hiệu của ứng viên đã đăng ký. Mỗi lượt mới phải bắt đầu sau khi **tất cả** ứng viên đăng ký đã kết thúc, kể cả ứng viên L2 không chọn. Kiểm tra mã băm giúp phát hiện thay đổi tệp, không thay thế kiểm soát truy cập. Không chỉnh file phiên bằng tay.

### Xem lại cả buổi trên web

Trang /l2 của dự án dùng một chuẩn do người vận hành chọn cho mỗi người. Mọi lượt còn lại được thử riêng, kể cả mẫu đối chứng. Web gọi predict với retrospective=True để xem lại mẫu đo trước khi đủ chuẩn và đánh dấu “Đo trước”. Vẫn kiểm tra phiên, lần khởi động và trùng mẫu. CLI mặc định vẫn yêu cầu mẫu thử đo sau đăng ký. Không so trực tiếp kết quả xem lại cả buổi với điểm L2 tự chọn chuẩn theo thời gian.
