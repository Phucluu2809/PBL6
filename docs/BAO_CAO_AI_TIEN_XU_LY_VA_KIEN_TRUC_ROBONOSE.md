# Tiền xử lý dữ liệu và kiến trúc mô hình AI của RoboNose

**Báo cáo kỹ thuật PBL6  ·  20/12/2026**

RoboNose đo cách các cảm biến phản ứng với một mẫu khí theo thời gian. Bài toán chính là dùng đường đáp ứng để nhận diện một người trong nhóm đã đăng ký. Một nhánh riêng phát hiện cà phê. Hai bài toán dùng chung dữ liệu đo nhưng khác nhãn, đặc trưng và tiêu chí đánh giá.

**Kết quả nổi bật.** Trong ba phiên tháng 12, J3 với bộ chọn mẫu chuẩn L2 nhận diện đúng 8/10 lượt, so với 6/10 khi lấy chuẩn đầu tiên trên cùng mười lượt. Cả hai lượt cải thiện đều thuộc ngày 19/12. Chưa có phiên độc lập để xác nhận mức 80% sau khi chọn cấu hình.

![Hình 1. Ba cách sử dụng cùng một lượt đo. Nhánh J3 minh họa cấu hình 55 đoạn.](ai_robonose_20261220/luong.png)

## Ba câu hỏi cần phân biệt

| Câu hỏi | Đầu ra | Cách đánh giá |
| --- | --- | --- |
| Trong nhóm đăng ký, ai có tín hiệu gần nhất? | Một nhãn hoặc danh sách xếp hạng | Tỷ lệ đúng hạng nhất (Top-1), kết quả từng người và từng phiên |
| Người đo có thuộc nhóm đã đăng ký? | Chấp nhận tên hoặc từ chối | Tỷ lệ xác nhận đúng người quen tại mức chấp nhận nhầm người lạ đã chọn |
| Mẫu có dấu hiệu cà phê? | Có, không hoặc cần kiểm tra lại | Tỷ lệ phát hiện mẫu dương và tỷ lệ báo nhầm trên từng nhóm đối chứng |

Báo cáo đi từ cách tạo tín hiệu đầu vào đến mạng tích chập, phương pháp đối sánh và kiểm nghiệm J3. Ký hiệu D, P, T đại diện cho ba người. Số sau chữ cái biểu thị thứ tự lượt đo của người đó trong từng phiên.

---

# Dữ liệu đầu vào và kiểm tra chất lượng

Một lượt đo được lưu trong `raw.csv` kèm `metadata.json`. Tệp đầu giữ chuỗi số đo, mốc thời gian, pha và cờ cảm biến. Tệp thứ hai mô tả phiên, mã lượt và trạng thái xuất. Một lượt hoàn tất quy trình vẫn có thể chứa điểm lỗi hoặc đáp ứng yếu.

## Từ năm cảm biến đến sáu kênh tín hiệu

| Nguồn | Đại lượng trong dữ liệu gốc | ResCNN64 | J3 bàn giao |
| --- | --- | --- | --- |
| A0 · TGS2602 | Điện áp đầu ra (V) | V | mV |
| A1 · MQ3 số 1 | Điện áp đầu ra (V) | V | mV |
| A2 · MQ135 số 2 | Điện áp đầu ra (V) | V | mV |
| A3 · MQ3 số 2 | Điện áp đầu ra (V) | V | mV |
| BME688 · Gas | Điện trở khí R (Ω) | ln(R/R₀) | 100 × ln(R/R₀) |
| BME688 · RH | Độ ẩm tương đối (%) | Có | Không |

BME688 cung cấp cả điện trở khí và độ ẩm nên mạng CNN có sáu kênh. Nhiệt độ và áp suất giúp đối chiếu điều kiện đo. Các mô hình trên không dùng hai đại lượng này làm đầu vào. TGS2602 chỉ cung cấp điện áp, chưa có cơ sở quy đổi sang nồng độ ppm.

## Điều kiện để J3 nhận một lượt

**Đúng nguồn.** Bộ đọc yêu cầu dữ liệu S3 phiên bản 1, chế độ HARDWARE, trạng thái COMPLETE và đã xuất xong. Mã lượt, mã phiên và số dòng phải khớp. Tất cả dòng phải thuộc cùng một lần khởi động thiết bị.

**Đúng pha.** Cho mỗi kênh, lấy 60 điểm nền (BASELINE) và 120 điểm phơi mẫu (EXPOSURE) ở 1 Hz. Khoảng cách hai điểm liên tiếp trong mỗi pha được phép lệch tối đa 0,101 giây so với 1 giây. Hai pha phải theo đúng thứ tự, cùng đường lấy mẫu, PWM 80% và cấu hình BME688 300 °C trong 100 ms, T2/H2/P4.

**Đủ tín hiệu.** J3 kiểm tra cờ hợp lệ, độ mới của dữ liệu, giới hạn bộ chuyển đổi ADC, điện trở dương và kênh phẳng suốt pha phơi mẫu. Lượt vi phạm bị từ chối. Các khoảng chờ và hồi phục vẫn còn trong dữ liệu gốc nhưng không đi vào vector J3.

> Phân biệt lỗi dữ liệu và tín hiệu yếu. Một kênh mất dữ liệu có thể khiến cả lượt bị từ chối. Một lượt hợp lệ có đáp ứng yếu vẫn được tính khi đánh giá nhận diện.

---

# Trừ nền và chuẩn hóa đáp ứng

Điện áp tuyệt đối có thể thay đổi giữa hai lần đo của cùng người. Để so sánh phần thay đổi khi đưa mẫu vào, mỗi lượt cần một mốc nền riêng. Gọi B là pha nền, E là pha phơi mẫu, c là kênh và t là chỉ số thời gian tính từ đầu pha phơi mẫu.

## Một ví dụ từ kênh A3 ngày 19 tháng 12

![Hình 2. Ba lượt của người D. Sau khi trừ nền, hai đường D2 và D3 gần nhau hơn ở cuối pha.](ai_robonose_20261220/a3.png)

| Lượt | Trung vị 30 điểm cuối nền | Trung vị 30 điểm cuối phơi mẫu | Chênh lệch |
| --- | --- | --- | --- |
| D1 | 2.018,06 mV | 2.025,75 mV | +7,69 mV |
| D2 | 2.027,81 mV | 2.055,56 mV | +27,75 mV |
| D3 | 1.963,13 mV | 1.989,75 mV | +26,63 mV |

Nền D2 và D3 lệch 64,69 mV. Sau trừ nền, đáp ứng cuối pha của hai lượt chỉ lệch 1,13 mV theo số liệu chưa làm tròn. D1 vẫn khác cả hai. Vì vậy, trừ nền giúp giảm sai khác ban đầu nhưng chưa bảo đảm lượt đầu đại diện cho cả phiên.

## Chọn mốc nào cho mỗi mô hình

Với ResCNN64 gốc và J3, b là trung vị 30 điểm cuối nền của từng kênh. ResCNN64 tính E − b cho điện áp và độ ẩm, tính ln(E/b) cho điện trở khí, rồi trừ tâm và chia thang đo lưu cùng mạng. J3 đổi điện áp sang mV và nhân log tỷ số khí với 100 trước khi chia đoạn.

Một số thí nghiệm lấy trung vị 30 giây ngay trước pha phơi mẫu, gọi là pre30. Cửa sổ này có thể chứa dòng chờ. Cần kiểm tra đường khí và tối thiểu 24 điểm hợp lệ. Nếu mẫu đã tác động trong lúc chờ, phép trừ có thể làm mất một phần đáp ứng.

> Trong khảo sát 360 tổ hợp, pre30 kết hợp chia độ lệch chuẩn nền và tắt lọc cho 6/18 ở cả năm mô hình V1–V5. Kết quả được dùng để chọn cách xử lý nên cần kiểm tra lại trên dữ liệu mới.

---

# Mạng tích chập ResCNN64

ResCNN64 học cách biểu diễn một lượt đo bằng 64 số. Mỗi phép tích chập một chiều trượt dọc trục thời gian và kết hợp thông tin giữa các kênh. Hai lượt đo đi qua cùng bộ mã hóa cho hai vector có thể so sánh trực tiếp.

## Kích thước qua từng lớp

| Khối | Phép biến đổi chính | Đầu ra |
| --- | --- | --- |
| Đầu vào | Sáu chuỗi đã trừ nền và chuẩn hóa | 6 × 120 |
| Tích chập đầu | Conv1D 6 → 32, nhân 7, GroupNorm 8 nhóm, GELU | 32 × 120 |
| Khối dư 1 | Hai tích chập nhân 5, bước 1, nhánh tắt giữ nguyên | 32 × 120 |
| Khối dư 2 | Nhân 5, bước 2 ở lớp đầu, nhánh tắt chiếu 1 × 1 | 64 × 60 |
| Khối dư 3 | Nhân 3, bước 2 ở lớp đầu, nhánh tắt chiếu 1 × 1 | 128 × 30 |
| Gộp theo thời gian | Ghép trung bình và cực đại của mỗi kênh | 256 |
| Đầu mã hóa | Tuyến tính 256 → 128, GELU, dropout 0,2, tuyến tính 128 → 64, chuẩn hóa độ dài | 64 |
| Đầu huấn luyện | So cosine với chín vector lớp và nhân 12 | 9 điểm |

Trong mỗi khối dư, hai lớp tích chập có chuẩn hóa theo nhóm. Mạng cộng đầu ra của nhánh chính với nhánh tắt rồi áp dụng GELU. Khi độ dài giảm một nửa, nhánh tắt cũng đổi kích thước để hai tensor cộng được với nhau.

## Từ biểu diễn đến quyết định

Gọi h là đầu ra lớp tuyến tính cuối. Mạng chuẩn hóa h thành vector e có độ dài bằng 1. Với một lượt thử q và một chuẩn j, điểm tương đồng là tích vô hướng của hai vector.

```text
e = h / ‖h‖₂                 s(q,j) = Σᵢ eᵢ(q) × eᵢ(j)
```

Điểm càng cao, hai hướng càng gần nhau. Khi xếp hạng, hệ thống tìm chuẩn có điểm lớn nhất sau khi loại lượt trùng. Một người ngoài nhóm vẫn có thể đứng gần một chuẩn. Muốn xác thực cần kiểm nghiệm thêm quy tắc từ chối.

**Kiểm tra kiến trúc.** Khởi tạo mạng với chín lớp cho 168.960 tham số, tính cả đầu phân lớp. Một đầu vào mô phỏng kích thước 1 × 6 × 120 trả về vector 1 × 64 qua hàm encode. Phép kiểm tra này xác nhận kích thước tính toán.

---

# Các phiên bản từ V1 đến V5

Các phiên bản này chủ yếu thay đổi cách đưa tín hiệu vào ResCNN64 và cách kết hợp đầu ra. Bộ hiệu chỉnh là một mạng nơ-ron truyền thẳng nhiều lớp (MLP). Mạng học từ diễn biến pha nền để ước lượng phần cần bù cho pha phơi mẫu.

## V1 đến V4 dùng chung bộ mã hóa

| Bản | Xử lý trước khi so sánh | Đầu ra đối sánh |
| --- | --- | --- |
| V1 | Trừ nền, biến đổi log cho khí và chuẩn hóa bằng tham số đã lưu | Vector 64 chiều |
| V2 | Lấy trung bình từng đoạn 10 giây trên 6 kênh nền. Mạng MLP 36 → 16 → 12 dự báo 6 độ lệch và 6 độ dốc. | Vector 64 chiều sau bù |
| V3 | Lọc nhẹ chuỗi phơi mẫu đã chuẩn hóa rồi dùng MLP được huấn luyện lại. Hai điểm biên được giữ nguyên. | Vector 64 chiều sau lọc và bù |
| V4 | Mã hóa ba nhánh trực tiếp, có bù, có lọc và bù. Nhân từng vector với căn bậc hai trọng số trước khi ghép. | 192 chiều, tương đương gộp cosine theo 60%, 20%, 20% |

Bộ lọc light3 tại điểm t lấy (Xₜ₋₁ + 6Xₜ + Xₜ₊₁)/8. Với bộ bù đã lưu, đầu vào MLP được chuẩn hóa rồi giới hạn trong [−4, 4]. MLP dùng tanh để giới hạn độ lệch o và độ dốc s. Trên trục thời gian u từ −1 đến 1, mỗi kênh nhận hiệu chỉnh 0,5 × (o + s × u). Lớp đầu ra được khởi tạo bằng 0, vì vậy lúc bắt đầu học, đường bù chưa làm thay đổi tín hiệu.

## V5 giới hạn ảnh hưởng của đường bù

V5 thay 36 trung bình bằng 36 trung vị, thêm 6 độ dốc Theil–Sen và 6 độ lệch tuyệt đối trung vị (MAD) của phần dư sau khi loại xu hướng. MLP 48 → 16 → 12 nhận cả mức nền, xu hướng và mức dao động. Độ dốc Theil–Sen là trung vị độ dốc giữa các cặp điểm nền.

Bản frozen_guard giữ cố định CNN. Với mỗi kênh sau lọc S, mức bù tối đa bằng 2 × MAD(S), giới hạn từ 0,02 đến 0,5 theo thang chuẩn hóa. Nếu đỉnh đường bù vượt giới hạn, hệ thống thu nhỏ toàn bộ đường bù của kênh theo cùng một tỷ lệ.

**Cách học.** Dữ liệu huấn luyện V5 gồm 68 lượt của 9 người trong 7 ngày tháng 11. Trong 20 vòng học, hàm mất mát cộng sai số phân lớp, mức phạt thay đổi tín hiệu với hệ số 0,25 và mất mát tương phản khác ngày với hệ số 0,5. Khi giữ riêng từng ngày để đánh giá, giới hạn mức bù nâng số đúng từ 38/47 lên 39/47.

---

# Học khoảng cách và kết hợp mô hình

## Đặc trưng thống kê và đối sánh theo cặp

Features36 tóm tắt mỗi kênh phơi mẫu bằng bốn trung vị liên tiếp, mỗi đoạn 30 giây, khoảng phân vị P90 − P10 và độ dốc. Sáu kênh tạo 36 số. Các số này mô tả đáp ứng khi có mẫu, khác với 36 trung bình nền đầu vào MLP V2.

Trong thí nghiệm học khoảng cách, mỗi tọa độ được nhân với căn của một trọng số dương. Hai lượt dùng chung bộ trọng số. Siamese kéo các cặp cùng người lại gần và phạt các cặp khác người có khoảng cách dưới 0,9. Triplet yêu cầu khoảng cách bình phương tới mẫu cùng người nhỏ hơn tới mẫu khác người ít nhất 0,2 theo thang của thí nghiệm.

Trên 18 truy vấn khác phiên của phép so sánh này, Euclid đúng 8, Siamese đúng 5 và Triplet đúng 4. Việc học thêm trọng số chưa cải thiện so với Euclid trong phép thử đó.

## Ghép điểm của V3, V4 và Features36

Hai nhánh CNN trả về cosine. Features36 trả về số đối của khoảng cách Euclid. Vì ba thang điểm khác nhau, hệ thống chuẩn hóa từng nguồn trước khi tính tổng có trọng số. Bộ mẫu đăng ký dùng làm đối chứng được gọi là gallery.

| Cách ghép | Nguồn trung bình và độ lệch chuẩn | V3 | V4 | F36 |
| --- | --- | --- | --- | --- |
| Gallery Z | Điểm của các ứng viên hiện có với từng lượt thử | 15% | 57% | 28% |
| Fixed Z | Thống kê cố định từ dữ liệu tháng 11 | 8% | 66% | 26% |

Thêm ứng viên có thể đổi điểm Gallery Z của một cặp cũ. Với Fixed Z, điểm chuẩn hóa của cặp đó giữ nguyên. Trong bản ghép điểm đã đánh giá, V3 dùng trung bình 30 điểm nền cuối, V4 dùng trung vị 60 điểm và Features36 ưu tiên pre30. Bộ lọc của hai nhánh CNN được tắt trong cấu hình này.

**Kiểm tra chéo BME.** Khi đủ dữ liệu sát pha phơi mẫu, hệ thống xét ứng viên đứng đầu theo CNN trực tiếp và Features36. Nếu cả hai cùng chọn duy nhất một chuẩn nhưng bỏ kênh khí làm Features36 chuyển sang chuẩn khác duy nhất, quy tắc sẽ đưa chuẩn đồng thuận lên đầu.

> Trên 18 lượt tháng 12, bước này đưa Gallery Z từ 9 lên 11 lượt đúng và Fixed Z từ 10 lên 12. Quy tắc được xây dựng sau khi xem các lỗi trong chính nhóm này. Đây là kết quả khảo sát.

---

# Nhận diện khi thay đổi phiên đo

## Đánh giá V1 đến V5 theo từng tập

| Phép chấm Top-1 | V1 | V2 | V3 | V4 | V5 |
| --- | --- | --- | --- | --- | --- |
| Khác ngày, kho tháng 11 | 48/76 | 50/76 | 47/76 | 54/76 | — |
| Khác phiên, 13 lượt tháng 11 | 7/13 | 8/13 | 8/13 | 7/13 | — |
| Khác phiên, 01–04/12 | 2/18 | 3/18 | 3/18 | 3/18 | 3/18 |
| Bộ đăng ký ngày 04/12 | 2/4 | 2/4 | 2/4 | 2/4 | 2/4 |

Kho tháng 11 đã tham gia chọn cấu hình. Dấu gạch thể hiện V5 có phép đánh giá riêng trên 47 truy vấn, nên không điền kết quả đó vào cột có mẫu số khác. Thứ hạng V4 trên kho tháng 11 không lặp lại trên 18 lượt tháng 12.

## Một thí nghiệm với chín người

Một nhánh khác dùng mẫu gần nhất của từng người sau khi chuẩn hóa đặc trưng. M15 gồm 40 giá trị mức tín hiệu và 8 đặc trưng thay đổi của hai kênh MQ3. M25 dùng 40 giá trị mức và 48 đặc trưng đã trừ nền, với trọng số hai nhóm lần lượt là 75% và 25%.

| Cách tách dữ liệu từ 44 lượt | M15 | M25 | Điều kiện đánh giá |
| --- | --- | --- | --- |
| Giữ lại từng lượt | 37/44 | 38/44 | Có thể còn mẫu cùng phiên, gần nhau về thời gian |
| Giữ 10 lượt cuối theo người | 6/10 | 7/10 | M25 được đề xuất sau khi xem lỗi của M15 |
| Giữ riêng cả phiên | 6/21 | 4/21 | Chỉ chấm người có mẫu đối chiếu ngoài phiên |
| Giữ riêng cả ngày | 0/14 | 0/14 | Chỉ chấm người còn mẫu học ở ngày khác |

**Vì sao cách chia quan trọng?** Khi nhiều lượt của một người chỉ xuất hiện trong một buổi, mô hình có thể dựa vào điều kiện của buổi đó. Chia từng lượt vẫn để lại những mẫu có nền tương tự. Tách cả ngày làm giảm số người đủ điều kiện chấm, đồng thời đặt ra yêu cầu khó hơn về độ lặp lại.

> Kết quả 38/44 và 0/14 cùng thuộc M25. Hai con số trả lời hai câu hỏi khác nhau. Nếu mục tiêu là nhận diện vào ngày mới, cần dành trọn ngày đo cho tập kiểm tra.

---

# Xác minh người lạ bằng DSRM

Trong bài toán tập mở, người đưa mẫu có thể vắng mặt trong nhóm đã đăng ký. Hệ thống trước hết tìm người gần nhất, sau đó xét bằng chứng có đủ để xác nhận tên đó hay không. Hai bước này có thể thất bại độc lập.

## So toàn bộ đường đáp ứng

DSRM biểu diễn một lượt bằng 6 kênh × 120 điểm, tức 720 giá trị. Bốn kênh điện áp và độ ẩm giữ thang tuyến tính, điện trở khí dùng log tự nhiên. Mỗi kênh được trừ mốc riêng và chia cho thang đo đã cố định từ dữ liệu lịch sử.

| Biến thể | Mốc và cách chấm | Kết quả lưu trong dự án |
| --- | --- | --- |
| D1 | Trung bình 30 điểm nền cuối. Xếp hạng bằng số đối của căn trung bình bình phương sai khác. | Cùng phiên đúng hạng đầu 4/4. Chỉ 2/4 cao hơn cả 7 lượt lạ hồi cứu. |
| D3 | Trung vị 30 điểm sát pha phơi mẫu. Nếu thiếu điều kiện, dùng trung vị 30 điểm nền cuối. | Khác phiên đúng hạng đầu 11/20. OSCR đạt 0,395. |
| DSRM V2 | Xếp hạng bằng D3, sau đó kiểm tra ứng viên đứng đầu theo khoảng cách Mahalanobis. | OSCR đạt 0,478. Ở ngưỡng đã khóa, xác nhận đúng 0/20 và để lọt 0/200. |

Mahalanobis xét cả độ biến thiên và tương quan giữa các kênh. Từ 68 lượt lịch sử, hệ thống tính chênh lệch trung bình hai nửa pha nền trên sáu kênh. Ma trận hiệp phương sai được điều chỉnh bằng OAS với hệ số khoảng 0,167. Phép biến đổi này giảm ảnh hưởng của một số hướng dao động nền thường gặp.

## Đọc chỉ số tập mở

**FPIR** là tỷ lệ trường hợp người ngoài nhóm bị gán tên. **CCR** là tỷ lệ trường hợp người trong nhóm vừa được chấp nhận vừa đúng tên. **OSCR** là diện tích dưới đường cong CCR theo FPIR khi quét ngưỡng. OSCR cao hơn vẫn có thể đi cùng CCR thấp ở ngưỡng sử dụng.

Trong phép chấm V2, ngưỡng chọn trên tập phát triển nhằm giữ FPIR không quá 5% đã từ chối cả 20 trường hợp quen. Hai mươi trường hợp này lặp lại từ hai lượt gốc của một người qua nhiều bộ chuẩn. Cần có thêm người và phiên mới để đánh giá xác minh.

Nhánh DSRM V3 còn đối chiếu ba tập huấn luyện gồm dữ liệu tháng 12, dữ liệu trộn tháng 11 và 12, và dữ liệu trộn giới hạn cùng tám người. Trong phép thử lưu ở dsrm_v3, không cấu hình nào xác nhận đúng quá 2/7 lượt. Đây là phép thử riêng với bảy lượt.

---

# Chọn mẫu chuẩn trong phiên bằng L2

Trong thử nghiệm J3, mỗi người có đúng một mẫu làm chuẩn khi nhận diện. Người vận hành có thể đo nhiều lượt đăng ký trước đó. Bộ chọn L2 tìm một tổ hợp chuẩn dễ phân biệt, sau đó khóa tổ hợp cho cả phiên. Tên L2 ở đây chỉ quy tắc chọn chuẩn.

## Đo độ nổi tín hiệu

L2 dùng bốn kênh điện áp theo mV và kênh khí theo 100 × ln(R). Với mỗi kênh, lấy trung vị 30 điểm cuối nền làm mốc và chia 120 điểm phơi mẫu thành 12 đoạn liên tiếp, mỗi đoạn 10 điểm. Gọi a là trung vị của một đoạn sau trừ mốc.

```text
σc = max(độ lệch chuẩn mẫu của 60 điểm nền, sàn của kênh)
Qc = trung vị của 12 giá trị |a| / σc
Q  = trung vị của 5 giá trị Qc
```

Sàn bằng 0,375 mV cho bốn kênh điện áp và 0,1 cho khí trên thang log đã nhân 100. Khi Q ≥ 2, ít nhất ba kênh có đáp ứng điển hình đạt hai lần mức dao động đã áp sàn. L2 giữ những ứng viên đạt ngưỡng của mỗi người. Nếu mọi lượt của một người đều dưới ngưỡng, L2 giữ lượt có Q cao nhất và gắn cờ yếu.

## Chọn bộ ba ít giống nhau

L2 chia từng kênh cho trung vị độ lệch chuẩn nền của các ứng viên đăng ký. Từ ma trận 12 × 5, thuật toán tạo một bản giữ mức đáp ứng và một bản đã trừ trung bình theo thời gian từng kênh. Mỗi bản qua hàm asinh để giảm ảnh hưởng các đỉnh lớn rồi được chuẩn hóa về độ dài một.

Độ giống giữa hai lượt bằng trung bình hai tích vô hướng tương ứng. Với mỗi bộ ba, L2 tìm độ giống lớn nhất trong ba cặp. L2 chọn bộ ba có giá trị đó nhỏ nhất. Nếu hòa, xét độ giống trung bình rồi mã băm để kết quả lặp lại được.

| Phiên | Các lượt tham gia chọn chuẩn | Chuẩn đã khóa | Quan sát |
| --- | --- | --- | --- |
| 04/12 | D1, P1, T1 | D1, P1, T1 | Mỗi người chỉ có một lựa chọn |
| 18/12 | D1, P1, P2, T1 | D1, P1, T1 | P1 và P2 đều yếu |
| 19/12 | D1, P1, T1, D2, P2, P3 | D2, P2, T1 | T1 là chuẩn duy nhất của T và có Q dưới 2 |

Không dùng lại bất kỳ ứng viên đăng ký nào làm truy vấn trong cùng phép chấm, kể cả P3 ngày 19/12. Mẫu thử phải bắt đầu sau khi tất cả ứng viên đã đo xong.

---

# Mã hóa và đối sánh bằng J3

J3 đầy đủ dùng 120 đặc trưng gồm 40 đặc trưng biên độ, 30 giá trị theo thời gian, 30 giá trị động học và 20 quan hệ liên kênh. Phiên bản bàn giao only_time chỉ giữ các trung vị theo thời gian, với số đoạn N có thể đổi từ 6 đến 120. Hai phiên bản cần được ghi riêng khi báo cáo kết quả.

## Từ 120 điểm đến 275 đặc trưng

J3 trừ trung vị 30 điểm nền cuối đối với điện áp. Với khí, J3 lấy trung vị điện trở gốc R₀ trước khi tính 100 × ln(R/R₀). Bước này khác thứ tự tính của L2. Các biên đoạn là dãy 0 đến 120 cách đều theo 120/N, làm tròn về số nguyên bằng numpy.rint.

![Hình 3. Lượt D3 ngày 19/12. Mỗi bậc là trung vị của một đoạn. Sáu đoạn giữ xu thế dài, 55 đoạn bám sát biến động ngắn.](ai_robonose_20261220/doan.png)

Với N = 55, mỗi kênh có 45 đoạn hai điểm và 10 đoạn ba điểm. Ghép lần lượt A0, A1, A2, A3 và Gas tạo 5 × 55 = 275 số. Mọi điểm chỉ thuộc một đoạn. Số đoạn của L2 vẫn là 12.

## Hiệu chuẩn bằng dữ liệu phát triển

Trên 30 lượt ngày 01–03/12, thuật toán tính trung vị và khoảng tứ phân vị (IQR) của từng đặc trưng. Khi nhận diện, giá trị chuẩn hóa là z = (x − trung vị)/IQR. Nếu IQR quá nhỏ, thuật toán thử 1,4826 × MAD. Cột hằng hoặc có dưới năm giá trị dùng được sẽ bị loại khỏi phép so. Cả 275 cột của bản 55 đều dùng IQR.

Để ước lượng độ tin cậy r, hệ thống xét các cặp trong từng phiên phát triển. Với mỗi đặc trưng, lấy trung vị khoảng cách tuyệt đối theo từng cặp danh tính, rồi lấy trung vị riêng cho nhóm cùng người và nhóm khác người. Một đặc trưng có khoảng cách khác người lớn hơn thường nhận trọng số cao hơn.

```text
rₛ = d_khác / (d_cùng + d_khác + ε)
r  = (m × trung vị các rₛ + 1,5) / (m + 3)
```

Với m phiên có tỷ số hợp lệ, công thức kéo r về 0,5 khi ít phiên. Nếu m = 0 thì r = 0,5. Trong tệp tham số 55 đoạn, r nằm trong khoảng 0,446 đến 0,614.

---

# Cách J3 bỏ phiếu và phân tích ca sai

Với hai chuẩn đã chuẩn hóa A và B, thuật toán ưu tiên đặc trưng vừa có độ tin cậy lịch sử cao vừa phân biệt được hai chuẩn trong phiên. Mỗi cặp có trọng số riêng. Gọi x là vector của lượt thử và i là chỉ số đặc trưng.

```text
sᵢ = |Aᵢ − Bᵢ|                 gᵢ = sᵢ / (sᵢ + 0,5)
uᵢ = rᵢ × (0,2 + 0,8gᵢ)       wᵢ = uᵢ / Σⱼ uⱼ
dA = Σᵢ wᵢ |xᵢ − Aᵢ|          dB = Σᵢ wᵢ |xᵢ − Bᵢ|
M  = (dB − dA) / (dA + dB + 10⁻¹²)
```

Điểm biên M dương cho A một phiếu, âm cho B một phiếu. Nếu độ lớn không vượt 10⁻¹², mỗi bên được nửa phiếu. Ba cặp D/P, D/T và P/T bỏ phiếu độc lập. Nếu hòa tổng phiếu, xét tổng điểm biên có dấu, khoảng cách dùng trọng số chung rồi mã băm.

## Hai lượt ngày 19 tháng 12

![Hình 4. Đóng góp từng kênh vào điểm biên. Giá trị dương nghiêng về người đứng trước trong cặp, giá trị âm nghiêng về người đứng sau.](ai_robonose_20261220/bien.png)

**P4 được nhận đúng với cách biệt rất nhỏ.** Khoảng cách tới P là 0,8905 và tới T là 0,8982. A1 và A3 nghiêng về P, còn Gas và A0 nghiêng về T. Cộng đóng góp của năm kênh cho M = +0,004316. P thắng T sát nút và cũng thắng D. Lượt này có Q = 1,541.

**T2 có tín hiệu rõ nhưng bị gán cho D.** Khoảng cách tới D là 0,9378 và tới T là 1,6342. Kênh Gas nghiêng về T nhưng bốn kênh điện áp cùng nghiêng về D. Điểm biên D/T đạt +0,270737. Q của T2 là 6,850, còn chuẩn T1 chỉ đạt 1,914.

> Q mô tả độ nổi của tín hiệu so với nền. Phiếu bầu phản ánh thứ tự gần xa giữa các chuẩn. Cả hai đều chưa được hiệu chuẩn thành xác suất đúng danh tính.

---

# Kết quả nhận diện trong cùng phiên

Bộ hiệu chuẩn sử dụng 30 lượt của ngày 01–03/12/2026. Ba phiên đánh giá ngày 04, 18 và 19/12 có lần lượt 7, 7 và 9 lượt của D, P, T. Mỗi phiên đăng ký lại từ đầu. Mẫu lạ và cà phê nằm ngoài phép chấm ba người.

## So sánh theo từng cách đăng ký

| Mô hình và cách chọn chuẩn | 04/12 | 18/12 | 19/12 | Tổng |
| --- | --- | --- | --- | --- |
| Gallery Z + BME, chuẩn đầu | 4/4 | 1/3 | 2/6 | 7/13 |
| V4, chuẩn đầu | 3/4 | 1/3 | 3/6 | 7/13 |
| J3 đầy đủ, chuẩn đầu | 3/4 | 2/3 | 0/6 | 5/13 |
| J3 55 đoạn, chuẩn đầu | 4/4 | 2/3 | 0/6 | 6/13 |
| J3 55 đoạn, chuẩn đầu trên 10 lượt | 4/4 | 2/3 | 0/3 | 6/10 |
| J3 55 đoạn, chuẩn L2 trên 10 lượt | 4/4 | 2/3 | 2/3 | 8/10 |

Bốn dòng đầu chấm mọi lượt sau khi có đủ ba chuẩn đầu tiên. Hai dòng cuối giữ nguyên mười truy vấn sau mốc khóa L2. Ngày 19/12, ba lượt D2, P2, P3 đã tham gia chọn chuẩn nên được bỏ khỏi cả hai dòng cuối. Hai ca cải thiện là D3 và P4.

## Mười dự đoán của J3 với L2

| Ngày | Lượt thử theo thời gian | Nhãn dự đoán tương ứng | Kết quả |
| --- | --- | --- | --- |
| 04/12 | D2, P2, T2, T3 | D, P, T, T | 4/4 |
| 18/12 | D2, P3, T2 | P, P, T | 2/3 |
| 19/12 | D3, P4, T2 | D, P, D | 2/3 |

Theo người, D đúng 2/3, P đúng 3/3 và T đúng 3/4. Tỷ lệ đúng chung là 80%. Trung bình tỷ lệ đúng của ba người là 80,6%. Nếu chỉ lấy lượt cuối của mỗi người trong mỗi phiên, kết quả còn 7/9. Chỉ ngày 04/12 nhận đúng toàn bộ truy vấn.

**Ca sai còn lại.** D2 ngày 18/12 có Q = 1,453 và thua cả P lẫn T. Điểm biên D/P bằng −0,178674. Hệ thống chọn P. Trong hai truy vấn có Q dưới 2, một lượt đúng và một lượt sai. Bỏ cả hai sẽ thay đổi tập đánh giá.

---

# Ảnh hưởng của số đoạn và mẫu chuẩn

Số đoạn quyết định độ phân giải theo thời gian. Với sáu đoạn, mỗi đặc trưng tóm tắt 20 giây. Với 120 đoạn, mỗi đặc trưng chỉ giữ một điểm. Để đo tác động của lựa chọn này, mỗi cấu hình được chấm trên cùng các phiên, cùng mẫu chuẩn và cùng danh sách truy vấn.

![Hình 5. Kết quả của 115 cấu hình khi L2 chọn chuẩn. Màu cam đánh dấu năm cấu hình cùng đạt 8/10 và 24/61.](ai_robonose_20261220/quet.png)

Có 25 cấu hình đúng 8/10, 88 cấu hình đúng 7/10 và 2 cấu hình đúng 6/10. Năm số đoạn 55, 56, 57, 59 và 65 cùng đạt kết quả cao nhất trên cả mười lượt và phép thay chuẩn theo thời gian. Bản 55 có số chiều thấp nhất trong nhóm năm bản đó.

| Phép thử | 6 đoạn | 55 đoạn | Ý nghĩa |
| --- | --- | --- | --- |
| Một bộ chuẩn L2 mỗi phiên | 8/10 | 8/10 | Trùng cả mười dự đoán |
| Đổi chuẩn, yêu cầu chuẩn đo trước | 22/61 | 24/61 | Cùng lượt có thể xuất hiện nhiều lần |
| Đổi chuẩn, bỏ ràng buộc thời gian | 100/240 | 97/240 | Phân tích hồi cứu có thể dùng chuẩn đo sau |

Hai trường hợp tăng ròng trong 61 tổ hợp đều liên quan đến T3 ngày 04/12 dưới hai bộ chuẩn. Ngày 19/12, bản 55 sửa một trường hợp D3 nhưng làm mất một trường hợp P4. Khi cho phép sử dụng chuẩn đo sau, thứ tự giữa hai bản đảo chiều.

**Kết luận về cấu hình.** Việc đổi từ 6 sang 55 đoạn chưa làm tăng số đúng trên 10 truy vấn chính. Việc chọn chuẩn L2 đã giúp thêm hai lượt trong một phiên. Cả 115 cấu hình đều đã được xem trên ba phiên này, nên chưa thể dùng 8/10 để dự báo độ chính xác ở buổi tiếp theo.

> Khi kiểm nghiệm tiếp, giữ bản 55 làm cấu hình đã chọn và bản 6 làm đối chứng. Không đổi số đoạn theo từng người hoặc chọn lại sau khi biết nhãn thật.

---

# Nhánh phát hiện cà phê

Bộ phân loại cà phê dự đoán sự hiện diện của cà phê trong một lượt đo. Nhãn dương gồm mẫu cà phê riêng và mẫu người có cà phê. Nhãn âm gồm không khí đối chứng và các lượt mang tên người theo quy ước của bộ dữ liệu.

## Hai cách xây dựng đặc trưng

**Nhánh giao diện.** Logistic Regression, Random Forest và SVM nhân RBF dùng 15 đặc trưng. Với mỗi kênh A1, A2, A3, hệ thống tính phần trăm thay đổi so với trung vị nền, sau đó lấy trung bình toàn pha, trung bình từ giây 40 đến 80, hai phân vị 10% và 90% cùng độ dốc.

**Nhánh bàn giao V6A.** Bộ trích đặc trưng dùng cả bốn điện áp và điện trở khí. Điện áp dùng phần trăm thay đổi, khí dùng 100 × ln(R/R₀). Sáu cửa sổ liên tiếp có biên tại các giây 0, 15, 35, 55, 75, 95 và 115.

V6A giữ năm đáp ứng trung vị mạnh nhất theo hướng tăng của điện áp và giảm của khí. Tại cửa sổ A3 tăng và khí giảm đồng thuận nhất sau chuẩn hóa, thuật toán thêm hai đặc trưng max(0, 0,5 × A0 − A3) và max(0, 1,5 × A0 + Gas). Bảy đặc trưng qua bộ chuẩn hóa rồi đến hồi quy logistic có điều chuẩn L2. Mô hình tính điểm bằng tổng có trọng số cộng hệ số chặn. Ở chế độ nhị phân, điểm lớn hơn 0 cho kết quả dương.

## Kết quả khi giữ riêng từng ngày

| Mô hình | Phát hiện cà phê | Báo dương trên nhóm người | Độ chính xác cân bằng |
| --- | --- | --- | --- |
| Logistic trên giao diện | 7/13 | 7/68 | 72,4% |
| Cà phê V4 | 10/13 | 1/68 | 87,8% |
| Cà phê V5 | 11/13 | 3/68 | 90,4% |
| Cà phê V6A | 11/13 | 1/68 | 91,7% |

Các dòng đều có 0/9 báo dương trên không khí. Với V6A, độ chính xác cân bằng là trung bình của 11/13 ở lớp dương và 76/77 ở lớp âm. Bảng dùng chế độ nhị phân. Chế độ có rà soát còn cho phép trả về chưa chắc chắn khi điểm âm nhưng hai kênh có đáp ứng mạnh.

**Giới hạn.** Trên chín lượt dương ngày 07/11 nằm ngoài kho chấm trên, V6A chỉ phát hiện 1/9. Nhóm 68 lượt mang tên người chưa được xác nhận đầy đủ về tình trạng cà phê. Cần kiểm chứng bằng nhãn độc lập trước khi dùng kết quả này ngoài thí nghiệm.

---

# Kết luận và kế hoạch kiểm chứng

**Kết luận chính.** Trong thử nghiệm ba người, chất lượng và tính đại diện của chuẩn cần được kiểm tra trước khi tăng số đặc trưng. Chọn chuẩn L2 giúp J3 sửa hai dự đoán trong một phiên. Tăng từ 30 lên 275 đặc trưng vẫn giữ nguyên mười đáp án. Phép thử khác ngày và kết quả từ chối người lạ cho thấy giới hạn khi dùng hệ thống để xác thực.

## Thiết kế một phép thử mới

**1. Khóa cấu hình trước buổi đo.** Giữ J3 55 và 6 đoạn, cùng điều kiện dữ liệu và cùng danh sách truy vấn. Ghi trước số vòng đăng ký, quy tắc đo lại khi Q thấp và cách xử lý lượt lỗi. Giữ thêm phương án lấy chuẩn đầu để tách tác động của L2.

**2. Tách đăng ký khỏi nhận diện.** Đo hai vòng đăng ký đủ ba người, đổi thứ tự giữa hai vòng. Lưu mã ứng viên và chuẩn L2 đã chọn. Sau khi khóa, đo thêm hai vòng thử độc lập. Ghi dự đoán trước khi đối chiếu nhãn. Thực hiện lại vào nhiều ngày.

**3. Báo cáo theo phiên.** Giữ mọi truy vấn hợp lệ kể cả Q thấp. Báo số đúng lần đầu, số lượt đo lại, số lỗi đầu vào và số vòng đúng đủ ba người. Với nhận diện khác ngày, dành nguyên ngày kiểm tra. Với xác minh người lạ, giữ riêng người ngoài nhóm và khóa ngưỡng bằng dữ liệu phát triển.

## Kiểm tra đã thực hiện khi lập báo cáo

| Hạng mục | Kết quả và phạm vi |
| --- | --- |
| Kiến trúc CNN | Đối chiếu kích thước mạng, số tham số và cấu hình đã lưu của V2–V5. Không huấn luyện lại các mạng. |
| Kiểm thử J3 | 10 kiểm thử mã nghiên cứu, 7 kiểm thử gói ba người và 12 kiểm thử gói mở rộng đều đạt. |
| Chạy lại dữ liệu S3 | Đọc 23 lượt gốc. Cả 115 × (13 + 10) = 2.645 dự đoán khớp bảng lưu. Hai danh sách có dùng lại lượt. |
| Đổi mẫu chuẩn | Khớp 61 trường hợp theo thời gian cho mỗi bản 6 và 55. Bảng dự đoán, phiếu và điểm biên của bản 55 khớp tệp bàn giao. |
| Nhánh cà phê | 34 tệp trong gói Top 3 khớp danh mục kiểm tra. Chỉ số phân loại lấy từ đánh giá đã lưu. |

Các kiểm tra trên chạy ngoại tuyến. Kết quả V1–V5, ghép điểm, DSRM và cà phê được tổng hợp từ các thí nghiệm có sẵn. Chưa có phép đo phần cứng mới trong đợt đối chiếu này.

---

# Phụ lục đối chiếu mã nguồn

Các đường dẫn dưới đây tính từ thư mục gốc dự án. Mỗi nhóm chỉ rõ nơi triển khai thuật toán và nơi có thể kiểm tra số liệu. Các phiên bản có cùng tên trong những nhánh khác nhau có thể dùng tham số và cách xử lý khác nhau.

## Ba cách chạy J3 trong kho

| Thành phần | Cấu hình và cách diễn giải |
| --- | --- |
| RoboNose_J3_BanGiao | Đọc SO_DOAN từ CAU_HINH.json. Có 115 bộ tham số riêng. Yêu cầu đúng ba người, cùng phiên, cùng lần khởi động và truy vấn sau đăng ký. |
| RoboNose_J3_55 | Đặt SO_DOAN ở đầu run.py. Tạo tham số từ các khoảng trong model/J3.json. Hỗ trợ từ hai người. Điểm 8/10 chỉ thuộc phép thử ba người. |
| Trang L2 trên web | Dùng gói RoboNose_J3_55. Giao diện cho chọn một chuẩn mỗi người. Bộ xử lý cho phép chấm hồi cứu và đánh dấu mẫu đo trước mốc khóa. |

## Tệp triển khai và bằng chứng thực nghiệm

| Nội dung | Tệp hoặc thư mục cần đối chiếu |
| --- | --- |
| Dữ liệu và CNN | robonose_s3/signals.py, robonose_s3/rescnn64.py, configs/run.json |
| Bù nền và lọc | models_v2/learned.py, models_v3/smoothing.py, models_v4/identity.py, models_v5/preprocessing.py |
| Kết quả CNN | BAO_CAO_AI_ROBONOSE.md, models_v5/bao_cao/final/metrics.json |
| Đặc trưng và gộp điểm | models_v5/benchmark_head_features.py, robonose_s3/ensemble.py, KIEN_TRUC_GALLERY_Z_VA_FIXED_Z_BME.md |
| Phân loại và tập mở | person_classifier_dec01_04/BAO_CAO.md, ROBONOSE_DSRM_FINAL_ARCHITECTURE.md, BAO_CAO_DSRM_V2.md, dsrm_v3/README.md |
| J3 và L2 | scripts/oneshot_j3/calibration.py, experiments/j3_windows/build.py, delivery/RoboNose_J3_BanGiao/j3/ |
| Bảng chấm J3 | delivery/J3_6_120/scores.json, delivery/RoboNose_J3_BanGiao/results/cases55.json, docs/BAO_CAO_ONE_SHOT_J3.md |
| Web và cà phê | robonose_s3/l2_web.py, robonose_s3/web/l2.js, coffee/handover_top3/README.md, coffee/features_v6.py |

Hình 2 và 3 tính từ A3 của phiên 19/12. Hình 4 phân rã điểm biên theo kênh bằng chính bộ so cặp đã khóa. Hình 5 dùng bảng điểm của 115 cấu hình. Các giá trị trình bày đã làm tròn sau khi tính.

