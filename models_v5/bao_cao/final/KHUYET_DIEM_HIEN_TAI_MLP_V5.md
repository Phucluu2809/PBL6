# RoboNose — Khuyết điểm hiện tại của MLP V5

Ghi nhận ngày **05/12/2026** cho checkpoint `v5_median_light3`. File này lưu bối cảnh để lần thử sau có thể bắt đầu từ những lỗi đã quan sát. Kiến trúc, công thức và đồ thị đầy đủ nằm trong [báo cáo chính](BAO_CAO_MLP_V5_FINAL.md).

## 1. Kết quả kiểm tra theo từng bước

Các cấu hình dưới đây dùng cùng 13 lượt hardware, cùng ứng viên khác phiên và cùng ResCNN64. Mỗi hàng chỉ thay đổi bước xử lý tín hiệu hoặc bộ hiệu chỉnh được nạp.

| Đầu vào ResCNN64 | Top-1 | Phúc | Tài | MRR |
|---|---:|---:|---:|---:|
| Trừ nền và chuẩn hóa | 7/13 | 5/8 | 2/5 | 0,6692 |
| Thêm `light3` | 7/13 | 5/8 | 2/5 | 0,6821 |
| Thêm MLP V5 | 7/13 | 6/8 | 1/5 | 0,6949 |
| `light3` và checkpoint MLP V3 cũ | 8/13 | 6/8 | 2/5 | 0,7372 |

V5 cải thiện hạng trung bình so với chỉ dùng `light3`. Top-1 tổng giữ ở 7/13 vì Phúc tăng một lượt đúng và Tài giảm một lượt đúng. Trên đợt 1–4/12, checkpoint V5 cuối và V3 cùng đúng **3/18** khi đối sánh khác phiên, với MRR lần lượt **0,2942** và **0,3017**. Cả hai đúng **0/4** truy vấn của Tài trong phép thử đó. Bảng tháng 12 trong báo cáo chính trình bày đợt chạy trước với V5 chưa có `light3`. [Chỉ số chính và kết quả theo người](metrics.json)

## 2. Các khuyết điểm đã quan sát

### Đường bù có thể làm embedding đổi hướng mạnh

- Lượt Phúc `852e9296-b978-4f6c-bfb2-dd4cf778bbfb` từ đúng hạng 1 sau `light3` xuống hạng 4 sau MLP V5. Cosine giữa embedding trước và sau MLP của chính lượt này chỉ còn **0,101**. Mức bù tuyệt đối lớn nhất là **0,329** đơn vị chuẩn hóa, trong giới hạn **0,5**. [Đồ thị lượt Phúc](BAO_CAO_MLP_V5_FINAL.md#mau-07)
- Lượt Tài `56b6a5d4-af97-4447-a0b0-df674d9f133c` đứng đúng hạng 1 với `light3`. Khi bật MLP cho cả truy vấn và kho ứng viên, điểm của ứng viên cùng người tốt nhất tăng từ **0,291** lên **0,322**. Điểm của ứng viên khác người tốt nhất tăng từ **0,143** lên **0,467**, và lượt Phúc ở trên lên hạng 1. [Đồ thị lượt Tài](BAO_CAO_MLP_V5_FINAL.md#mau-06)
- Loss hiện phạt mức thay đổi trên **tín hiệu**, đồng thời dùng cross-entropy và contrastive khác ngày. Điều tra trên cho thấy một đường bù nằm trong giới hạn vẫn có thể làm thứ hạng đảo mạnh. [Mã huấn luyện và loss](../../../models_v2/improve.py#L79)

### Đặc trưng nền ở hardware lệch so với tập học

- Trong **36 đặc trưng trung vị theo cửa sổ** của mỗi lượt, tập học có **0/2.448** giá trị vượt ngưỡng chuẩn hóa `±4`, còn hardware có **150/468** giá trị vượt ngưỡng và bị chặn. Các vị trí vượt ngưỡng tập trung ở A0, A2 và A3.
- Cả **5 lượt hardware của Tài** đều có **18/36** đặc trưng cửa sổ bị chặn. V5 chỉ học từ **5 lượt Tài** ở phòng Tài và E205, còn các lượt hardware của Tài được thu ở E304 và F209. Khi nhiều giá trị cùng bị đưa về `−4` hoặc `+4`, MLP mất thông tin về độ lớn chênh lệch giữa những giá trị đó.
- Quan sát này xác nhận lệch phân phối ở đầu vào MLP. Mức đóng góp riêng của clipping vào số lượt nhận sai vẫn cần một phép thử có đối chứng. [Mã đặc trưng và nạp checkpoint](../../preprocessing.py) · [Chuẩn hóa và chặn đầu vào MLP](../../../models_v2/learned.py#L41)

### Dữ liệu và phép chấm còn hạn chế

- V5 học trên **68 lượt thuộc 9 nhãn**. Phúc có 4 lượt trong cùng một ngày và một phiên, nên loss contrastive khác ngày thiếu cặp dương cho nhãn này. Tài có 5 lượt từ ba phiên. Checkpoint V3 cũ fit trên **93 lượt**. Phép đối chiếu hai checkpoint phản ánh cả thiết kế bộ hiệu chỉnh lẫn tập học khác nhau.
- Validation giữ riêng từng ngày khi fit MLP. Một số ngày trong archive từng được dùng để học ResCNN64 gốc. Tập 13 lượt hardware cũng đã được xem qua nhiều vòng thử nghiệm. Các kết quả hiện tại phù hợp để so cấu hình và tìm ca lỗi. Cần phiên mới để xác nhận khả năng tổng quát.
- `data_clean` chỉ giữ các lượt V3 nhận diện đúng. Khi dùng để train lại, cần giữ riêng tập đánh giá **trước khi lọc** để tập đánh giá vẫn có cả lượt khó và các điều kiện thu mà V3 xử lý kém. [Báo cáo tập học V3](../../../models_v3/identity_report.json) · [Báo cáo lọc dữ liệu](../../../data_clean/BAO_CAO_LOC_DATA_V3.md)

## 3. Giả thuyết và phép kiểm chứng tiếp theo

**Hiệu chỉnh V5 và ResCNN64 đóng băng có thể chưa phối hợp tốt khi nền đổi phiên hoặc đổi phòng.** Hai bằng chứng trực tiếp là đặc trưng nền bị chặn nhiều trên hardware và một số embedding đổi hướng mạnh sau khi cộng đường bù. Vì V3 dùng cùng ResCNN64 và vẫn đạt 8/13, dữ liệu hiện tại chưa tách được lỗi riêng của CNN khỏi lỗi của MLP và lệch tập học.

Để kiểm tra, giữ chung dữ liệu, cách chia theo phiên/phòng và tiền xử lý V5. So ResCNN64 đóng băng với cấu hình chỉ mở khối cuối để fine-tune. Dùng cùng kho ứng viên khi chấm, báo Top-1 và MRR theo từng người, đồng thời lưu `margin = cosine cùng người cao nhất − cosine khác người cao nhất` cho từng lượt. Kiểm tra riêng hai UUID ở trên để xác định lỗi đến từ embedding truy vấn, kho ứng viên hay cả hai. Chốt cấu hình trên validation rồi kiểm tra ở phiên mới giữ riêng.
