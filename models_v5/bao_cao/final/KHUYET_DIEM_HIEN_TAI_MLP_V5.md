# RoboNose — Khuyết điểm hiện tại của MLP V5 và model

Ghi nhận ngày **05/12/2026**. Checkpoint hiện tại là `frozen_guard`, gồm V5 median + `light3`, MLP giới hạn đường bù bằng MAD theo từng kênh và ResCNN64 đóng băng. Các phần sau tách kết quả mới khỏi chẩn đoán của checkpoint V5 trước khi thêm `guard`. Kiến trúc, công thức và 10 đồ thị test nằm trong [báo cáo chính](BAO_CAO_MLP_V5_FINAL.md).

## 1. Kết quả thử model mới

Chọn cấu hình trên validation tháng 11. Cả bốn ngày 1–4/12 chỉ dùng sau khi chốt. `frozen_guard` đạt **39/47**, Macro Recall **80,18%**, so với **38/47** và **78,18%** của V5 cũ. Trên test tháng 12, cả hai đạt **3/18** khác phiên. MRR tăng từ **0,2942** lên **0,3191**. Kịch bản đăng ký–xác minh ngày 4/12 giữ **2/4**.

- Mở **Residual 3 và embedding head** đã cập nhật **123.584/168.960 tham số** của ResCNN64. Nhánh fine-tune với `guard` đạt **38/47** trên validation và **3/18** tháng 12. MRR tháng 12 **0,3273** cao hơn `frozen_guard`, nhưng kết quả này được xem sau khi chọn, nên checkpoint vẫn giữ encoder đóng băng. Nhánh fine-tune không `guard` đạt **2/18** trên tháng 12. Trên mốc hardware tháng 11, hai nhánh fine-tune đạt **4/13** và **5/13**, trong khi `frozen_guard` đạt **7/13**.
- Kết quả khác phiên của `frozen_guard` chỉ đúng ở nhóm **Huy 3/7**. Tài **0/4** và Toàn **0/7**. Hai lượt xác minh đúng ngày 4/12 là Dương và Phúc. Cả hai lượt Tài đều sai. Model hiện chưa có ngưỡng từ chối người lạ đã hiệu chuẩn.
- Mức bù trên lượt Phúc `852e9296` giảm từ **0,329** xuống **0,210**. Cosine embedding so với trước MLP tăng từ **0,101** lên **0,431**, nhưng lượt đúng vẫn đứng hạng 4. Lượt Tài `56b6a5d4` có margin cải thiện từ **−0,145** lên **−0,125** và vẫn sai Top-1. `guard` giảm mức biến dạng ở ca Phúc, chưa giải quyết thứ hạng của hai ca lỗi.
- Trong 44 lượt hợp lệ của tháng 12, **792/1.584** giá trị trung vị cửa sổ vượt miền `±4` khi dùng thống kê tháng 11. `guard` giới hạn đầu ra MLP. Vấn đề lệch phân phối ở đầu vào vẫn còn.

[Bảng đánh giá mới](BAO_CAO_MLP_V5_FINAL.md#test-và-đánh-giá) · [Kết quả chi tiết theo UUID](metrics.json)

## 2. Kết quả kiểm tra theo từng bước trước khi thêm guard

Các cấu hình dưới đây dùng cùng 13 lượt hardware, cùng ứng viên khác phiên và cùng ResCNN64. Mỗi hàng chỉ thay đổi bước xử lý tín hiệu hoặc bộ hiệu chỉnh được nạp.

| Đầu vào ResCNN64 | Top-1 | Phúc | Tài | MRR |
|---|---:|---:|---:|---:|
| Trừ nền và chuẩn hóa | 7/13 | 5/8 | 2/5 | 0,6692 |
| Thêm `light3` | 7/13 | 5/8 | 2/5 | 0,6821 |
| Thêm MLP V5 | 7/13 | 6/8 | 1/5 | 0,6949 |
| `light3` và checkpoint MLP V3 cũ | 8/13 | 6/8 | 2/5 | 0,7372 |

V5 cải thiện hạng trung bình so với chỉ dùng `light3`. Top-1 tổng giữ ở 7/13 vì Phúc tăng một lượt đúng và Tài giảm một lượt đúng. Trên đợt 1–4/12, checkpoint V5 cuối và V3 cùng đúng **3/18** khi đối sánh khác phiên, với MRR lần lượt **0,2942** và **0,3017**. Cả hai đúng **0/4** truy vấn của Tài trong phép thử đó. Bảng tháng 12 trong báo cáo chính trình bày đợt chạy trước với V5 chưa có `light3`. [Chỉ số chính và kết quả theo người](metrics.json)

## 3. Các khuyết điểm đã quan sát trước khi thêm guard

### Đường bù có thể làm embedding đổi hướng mạnh

- Lượt Phúc `852e9296-b978-4f6c-bfb2-dd4cf778bbfb` từ đúng hạng 1 sau `light3` xuống hạng 4 sau MLP V5. Cosine giữa embedding trước và sau MLP của chính lượt này chỉ còn **0,101**. Mức bù tuyệt đối lớn nhất là **0,329** đơn vị chuẩn hóa, trong giới hạn **0,5**. [Danh sách lượt Phúc tháng 11](../../../BAO_CAO_AI_ROBONOSE.md#53-đối-sánh-cùng-người--tài-phúc-và-dương-trong-hardware)
- Lượt Tài `56b6a5d4-af97-4447-a0b0-df674d9f133c` đứng đúng hạng 1 với `light3`. Khi bật MLP cho cả truy vấn và kho ứng viên, điểm của ứng viên cùng người tốt nhất tăng từ **0,291** lên **0,322**. Điểm của ứng viên khác người tốt nhất tăng từ **0,143** lên **0,467**, và lượt Phúc ở trên lên hạng 1. [Danh sách lượt Tài tháng 11](../../../BAO_CAO_AI_ROBONOSE.md#53-đối-sánh-cùng-người--tài-phúc-và-dương-trong-hardware)
- Loss hiện phạt mức thay đổi trên **tín hiệu**, đồng thời dùng cross-entropy và contrastive khác ngày. Điều tra trên cho thấy một đường bù nằm trong giới hạn vẫn có thể làm thứ hạng đảo mạnh. [Mã huấn luyện và loss](../../../models_v2/improve.py#L79)

### Đặc trưng nền ở hardware lệch so với tập học

- Trong **36 đặc trưng trung vị theo cửa sổ** của mỗi lượt, tập học có **0/2.448** giá trị vượt ngưỡng chuẩn hóa `±4`, còn hardware có **150/468** giá trị vượt ngưỡng và bị chặn. Các vị trí vượt ngưỡng tập trung ở A0, A2 và A3.
- Cả **5 lượt hardware của Tài** đều có **18/36** đặc trưng cửa sổ bị chặn. V5 chỉ học từ **5 lượt Tài** ở phòng Tài và E205, còn các lượt hardware của Tài được thu ở E304 và F209. Khi nhiều giá trị cùng bị đưa về `−4` hoặc `+4`, MLP mất thông tin về độ lớn chênh lệch giữa những giá trị đó.
- Quan sát này xác nhận lệch phân phối ở đầu vào MLP. Mức đóng góp riêng của clipping vào số lượt nhận sai vẫn cần một phép thử có đối chứng. [Mã đặc trưng và nạp checkpoint](../../preprocessing.py) · [Chuẩn hóa và chặn đầu vào MLP](../../../models_v2/learned.py#L41)

### Dữ liệu và phép chấm còn hạn chế

- V5 học trên **68 lượt thuộc 9 nhãn**. Phúc có 4 lượt trong cùng một ngày và một phiên, nên loss contrastive khác ngày thiếu cặp dương cho nhãn này. Tài có 5 lượt từ ba phiên. Checkpoint V3 cũ fit trên **93 lượt**. Phép đối chiếu hai checkpoint phản ánh cả thiết kế bộ hiệu chỉnh lẫn tập học khác nhau.
- Validation giữ riêng từng ngày khi fit MLP. Một số ngày trong archive từng được dùng để học ResCNN64 gốc. Tập 13 lượt hardware cũng đã được xem qua nhiều vòng thử nghiệm. Các kết quả hiện tại phù hợp để so cấu hình và tìm ca lỗi. Cần phiên mới để xác nhận khả năng tổng quát.
- `data_clean` chỉ giữ các lượt V3 nhận diện đúng. Khi dùng để train lại, cần giữ riêng tập đánh giá **trước khi lọc** để tập đánh giá vẫn có cả lượt khó và các điều kiện thu mà V3 xử lý kém. [Báo cáo tập học V3](../../../models_v3/identity_report.json) · [Báo cáo lọc dữ liệu](../../../data_clean/BAO_CAO_LOC_DATA_V3.md)

## 4. Những điều còn cần kiểm chứng

**Hiệu chỉnh V5 và ResCNN64 đóng băng có thể chưa phối hợp tốt khi nền đổi phiên hoặc đổi phòng.** Hai bằng chứng trực tiếp là đặc trưng nền bị chặn nhiều trên hardware và một số embedding đổi hướng mạnh sau khi cộng đường bù. Vì V3 dùng cùng ResCNN64 và vẫn đạt 8/13, dữ liệu hiện tại chưa tách được lỗi riêng của CNN khỏi lỗi của MLP và lệch tập học.

Thử nghiệm đã so encoder đóng băng và mở khối cuối trên cùng dữ liệu. Kết quả chưa cho thấy nên mở khóa encoder với cấu hình fine-tune hiện tại. Để tách lỗi do lệch nền khỏi lỗi của encoder, có thể kiểm tra lại scaler đầu vào MLP theo phiên/phòng với CNN cố định, rồi so với phương án chỉ mở embedding head. Cần các phiên mới có cùng người ở nhiều phòng và người khác nhau trong cùng điều kiện thu. Báo riêng Top-1, MRR theo người và `margin = cosine cùng người cao nhất − cosine khác người cao nhất`, đặc biệt cho Tài và Toàn. [Mã fine-tune model](../../encoder.py) · [Mã giữ riêng ngày 1–4/12](../../december.py)

## 5. Bổ sung sau benchmark head-only và 36 đặc trưng

- Chỉ mở embedding head đã cập nhật **41.152 tham số**. So sánh tensor xác nhận mọi lớp bên ngoài head giữ nguyên. Head-only mất một lượt đúng của Toàn trên validation, từ **5/7 xuống 4/7**. Trên tháng 12, MRR khác phiên tăng từ **0,3191** lên **0,3442**, với cùng **3/18 UUID đúng**.
- Ranking loss có **356/544 lượt đi qua batch đủ cặp khác phiên** ở lần fit toàn archive. Với Tài, tỷ lệ là **29/40**. Phúc có **0/32** vì toàn bộ lượt train của nhãn này nằm trong một phiên. Kết quả theo fold và theo nhãn nằm trong `integrity_checks.json` của benchmark.
- Bộ 36 đặc trưng đạt **6/18** khác phiên tháng 12, gồm **Huy 5/7**, **Tài 1/4**, **Toàn 0/7**. Validation tháng 11 chỉ đạt **8/47**. Chênh lệch giữa hai tập và phần giao với kho tham chiếu CNN gốc khiến việc chọn model theo một bảng duy nhất dễ thiên lệch.
- Checkpoint chính vẫn là `frozen_guard`. Bộ 36 đặc trưng là ứng viên để đối chiếu trong đợt thu mới với các người đã biết qua nhiều phòng. [Bảng kết quả đầy đủ](BAO_CAO_MLP_V5_FINAL.md#benchmark-head-only-và-36-đặc-trưng) · [Mã benchmark](../../benchmark_head_features.py)
