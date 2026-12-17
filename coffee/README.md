# Phát hiện cà phê trên RoboNose S3

**Gói bàn giao Top 3:** [Tải ZIP](robonose_coffee_top3.zip) hoặc mở [hướng dẫn gói](handover_top3/README.md). Gói có V6A, V5 và V4, kèm code, trọng số, bảng xếp hạng, chỉ số chi tiết và lệnh chạy độc lập.

**Bản bàn giao hiện có:** [V1 gồm 8 model](models/README.md), [V2 trả chưa chắc trên mẫu yếu](models_v2/README.md), [V3 ưu tiên giảm báo dương nhầm](models_v3/README.md), [V4 chấm độ chênh giữa các cảm biến](models_v4/README.md), [V5 ưu tiên recall](models_v5/README.md) và [V6A kết hợp cảm biến theo cửa sổ](models_v6/README.md). Mục 20 ghi kết quả mới nhất.

## Chạy model cố định cho một mẫu

Để bàn giao hoặc so nhiều model trên cùng một lượt, sao chép nguyên thư mục [`coffee/models`](models/README.md). Gói có tám model với trọng số cố định, lệnh chọn model và kiểm tra SHA-256. Model mặc định của gói là M1.

Từ thư mục gốc của repo, đưa vào `raw.csv` của một lượt thu hardware.

```powershell
.\.venv\Scripts\python.exe -m coffee.predict "D:\du-lieu\luot-mau\raw.csv"
```

`has_coffee: true` nghĩa là model dự đoán có cà phê. `false` nghĩa là model dự đoán không có cà phê. `UNAVAILABLE` đi kèm `has_coffee: null` và lý do, ví dụ thiếu dữ liệu pha, sai profile hoặc CSV chứa nhiều `trial_id`. Model dùng BME profile `s3_bringup_300_100_t2h2p4.v1`, PWM 80%, vùng đo `BASELINE` và `EXPOSURE`. Logit là điểm quyết định, chưa được hiệu chuẩn thành xác suất.

**Artifact `coffee-fixed-m1-v1`** lưu thứ tự nhóm đặc trưng, 18 giá trị trung bình và độ lệch chuẩn, 18 trọng số, bias và ngưỡng logit `0`. Suy luận dùng thư viện chuẩn Python và đọc duy nhất CSV đầu vào cùng artifact. Việc đổi tên mẫu hoặc đổi tên file CSV không tác động tới dự đoán. [Artifact cố định](fixed_model.json) · [CLI](predict.py)

Rà soát và thử nghiệm offline ngày 16/12/2026. Đây là báo cáo duy nhất của task cà phê. Mục 1–7 ghi vòng khảo sát ban đầu. Mục 8–12 ghi thử nghiệm M0–M8, phân tích ca sai và quyết định đóng gói model cố định.

## 1. Hệ thống đang chạy thế nào

- Dashboard chạy Logistic Regression, Random Forest và SVM RBF trên các lượt hardware `COMPLETE` đã lưu hoàn chỉnh. Nếu gọi API mà bỏ qua tên model, backend dùng Logistic V2. Luồng cà phê xử lý `raw.csv` riêng với luồng đối sánh người dùng ResCNN64. [Dashboard](../robonose_s3/web/app.js) · [API](../robonose_s3/web_server.py) · [Bộ suy luận mặc định](../robonose_s3/coffee_detection/__init__.py)
- Ba model trên dashboard dùng 15 đặc trưng từ A1 MQ3 #1, A2 MQ135 #2 và A3 MQ3 #2. Mỗi kênh lấy trung vị `BASELINE` làm mốc, rồi tính trung bình toàn pha `EXPOSURE`, trung bình giây 40–80, hai phân vị 10% và 90%, và độ dốc theo thời gian. Bộ trích đặc trưng kiểm tra cờ hợp lệ, độ phủ và khoảng trống lấy mẫu. V3 đã thử làm mịn, V4 đã thử kết hợp các nhánh có và không có BME688. [Script huấn luyện](../robonose_s3/coffee_detection/train_ml.py) · [Báo cáo V3](../models_v3/coffee_report.json) · [Báo cáo V4](../models_v4/coffee_report.json)
- Suy luận offline chạy thành công trên 189 lượt đã lưu. Nhãn dự đoán của cả ba model và Logistic V2 mặc định trùng với bản ghi đánh giá lại. Đây là kiểm tra tính nhất quán của đầu ra. [Bản ghi đánh giá lại](../runtime/coffee_retest_20261216.json)

## 2. Mốc kết quả để đối chiếu

Phép đánh giá lại ngày 16/12 giữ riêng từng ngày trên 90 lượt archive thuộc 7 ngày trong khoảng 09–20/11/2026. Tập có 13 lượt gắn nhãn cà phê theo tên, 9 lượt không khí và 68 lượt mang tên người dùng làm nhãn âm quy ước. Balanced accuracy là trung bình của tỷ lệ bắt đúng lớp dương và tỷ lệ nhận đúng lớp âm.

| Model | Bắt đúng cà phê | Báo nhầm trên 9 lượt không khí | Báo dương trên 68 lượt mang tên người | Balanced accuracy trên 90 lượt |
| --- | ---: | ---: | ---: | ---: |
| Logistic Regression | 7/13 | 0/9 | 7/68 | 72,4% |
| Random Forest | 6/13 | 0/9 | 5/68 | 69,8% |
| SVM RBF | 2/13 | 0/9 | 6/68 | 53,8% |

Trên ngày 07/11, ngoài khoảng ngày huấn luyện, các artifact Logistic V2, Logistic trên dashboard, Random Forest, SVM, V3 và V4 đều chỉ bắt đúng **1/9** lượt có nhãn dương. Tập chấm 07/11 gồm toàn mẫu dương, nên chỉ đo được tỷ lệ bắt đúng cà phê. Báo cáo đánh giá lại còn ghi nhận **47 lượt tháng 12** chưa có nhãn cà phê để chấm. [Đánh giá lại ngày 16/12](../runtime/coffee_retest_20261216.json)

## 3. Danh sách vấn đề cần làm rõ

| Vấn đề | Bằng chứng và ảnh hưởng | Câu hỏi cần trả lời |
| --- | --- | --- |
| **1. Nhãn train và nhãn chấm trên web khác nhau** | Web gán dương khi tên chứa `CF` và gán âm cho mọi tên còn lại. Bộ train nhận thêm từ khóa như `coffee`, `cà phê`, nhận mẫu không khí theo quy ước riêng và chỉ dùng một số tên người làm nhãn âm thay thế. Vì vậy, điểm trên web có thể tính cả lượt chưa rõ nhãn như lượt âm. [Chấm trên web](../robonose_s3/web/app.js#L499) · [Gán nhãn train](../models_v2/train_coffee.py#L24) | Theo từng UUID, lượt nào đã xác nhận có cà phê, không cà phê hoặc chưa rõ? Mẫu cà phê riêng, cà phê trên người và không khí có mùi cà phê được tính vào nhóm nào? |
| **2. Bỏ sót nhiều khi đổi ngày** | Logistic bắt 7/13 trong phép giữ riêng từng ngày ở archive. Các artifact bắt 1/9 vào 07/11. Đây là hai phép chấm khác nhau và đều cho thấy có nhiều lượt dương bị bỏ sót. | Bỏ sót tập trung vào cà phê riêng, cà phê trên người, một ngày đo hay một dạng đáp ứng cảm biến cụ thể? |
| **3. Loại mẫu âm ảnh hưởng mạnh đến số báo nhầm** | Cả ba model đều cho 0/9 ở nhóm không khí, nhưng cho 5–7/68 kết quả dương ở nhóm mang tên người. Tên người chỉ là nhãn âm quy ước. Accuracy của Random Forest trên 90 lượt vẫn cao hơn Logistic dù bắt ít lượt dương hơn. [Ma trận nhầm lẫn](../runtime/coffee_retest_20261216.json) | Bao nhiêu lượt trong nhóm mang tên người thực sự đã được xác nhận không có cà phê? Mức báo nhầm cần theo dõi riêng cho nhóm người và nhóm không khí là bao nhiêu? |
| **4. Tín hiệu cà phê có thể lẫn với thứ tự đo hoặc nền thay đổi** | Khảo sát 07/11 ghi nhận các lượt không cà phê được đo trước các lượt có cà phê. Drift cảm biến, mùi còn sót từ lượt trước và điều kiện buồng đo là các giả thuyết cần tách ra. Bộ đặc trưng hiện dùng `BASELINE` và `EXPOSURE`, nên chưa có kết quả từ pha `RECOVERY` để đối chiếu hiện tượng mùi còn sót. [Khảo sát 07/11](../BAO_CAO_AI_ROBONOSE.md#L3008) · [Bộ trích đặc trưng](../robonose_s3/coffee_detection/__init__.py#L19) | Tín hiệu nào lặp lại khi đổi ngày, đổi thứ tự lượt đo hoặc thay nền? Tín hiệu nào chỉ xuất hiện sau một mẫu cà phê trước đó? |
| **5. Kết quả thử BME và cách áp ngưỡng chưa khớp** | Phép giữ riêng ngày có bước chọn cấu hình và ngưỡng bên trong ghi nhận 9/13 dương đúng, 15/77 âm bị báo dương, balanced accuracy 74,9%. So với Logistic, số dương đúng tăng 2 và số báo dương trên nhóm âm tăng 8. Artifact được chọn dùng BME688 gas và đặc trưng động học, lưu ngưỡng `−0,25`. Bộ suy luận Logistic hiện so điểm với `0`. Khi chạy lại artifact này trên 9 mẫu dương ngày 07/11, hai ngưỡng cho lần lượt 1/9 và 0/9. [Kết quả thử](../runtime/coffee_reweight_results.json) · [Artifact](../runtime/coffee_reweight_candidate.json) · [Luật quyết định hiện tại](../robonose_s3/coffee_detection/__init__.py#L85) | Ngưỡng nào đã dùng trong từng bảng? BME688 bắt thêm được bao nhiêu lượt dương ở cùng mức báo nhầm với Logistic A1–A3? |
| **6. Khó tái lập cùng một phép chấm giữa các đợt** | Báo cáo gốc ghi 141 lượt trên 10 ngày, đánh giá lại ghi 90 lượt trên 7 ngày. Các JSON đánh giá lại trong `runtime/` là file cục bộ, chưa được Git theo dõi. Ở lần rà soát này, `.venv` suy luận được từ artifact có sẵn nhưng thiếu `numpy` khi import mã huấn luyện. [Báo cáo gốc](../robonose_s3/coffee_detection/ml_report.json) · [Đánh giá lại](../runtime/coffee_retest_20261216.json) · [Quy tắc Git](../.gitignore#L31) | Danh sách lượt theo UUID và hash, nhãn, cách chia ngày, phiên bản artifact và môi trường nào cần ghi lại để hai lần chạy dùng đúng cùng một mốc? |

## 4. Thứ tự chẩn đoán đề xuất

1. Đối chiếu nhãn theo lượt và khóa bộ mẫu dùng để so sánh, nhất là nhóm mang tên người và 47 lượt tháng 12.
2. Tách các ca bỏ sót và báo dương theo ngày, phiên, loại mẫu và thứ tự đo để kiểm tra dấu hiệu trôi nền hoặc mùi còn sót.
3. Đối chiếu ngưỡng, artifact và kết quả offline với cách backend thực sự ra quyết định. Khi các mốc đã khớp, dùng cùng một phép chấm để so các hướng cải tiến.

## 5. Kiểm kê toàn bộ dữ liệu hiện có

- `data/` có **404 metadata kèm 404 raw**, gồm 131 metadata cấp phiên và 273 metadata cấp lượt. Trong 273 bản ghi lượt có 257 bản `COMPLETE` đã lưu hoàn chỉnh, 1 bản `COMPLETE` chưa finalize, 12 `ABORTED` và 3 `ERROR`. Sau đối chiếu UUID và SHA-256 của raw, còn **189 lượt hardware hoàn chỉnh duy nhất** từ 15 ngày. Không thấy UUID trỏ tới hai raw có hash khác nhau trong `data/`. Trong `data_clean/`, cả **62 lượt** đều trùng UUID và raw hash với `data/`, nên không cộng thêm vào mẫu số. [Cấu trúc kho dữ liệu](../data/README.md)
- Chạy lại **sáu artifact hiện có** trên 189 lượt duy nhất. Logistic V2 mặc định, Logistic dashboard, Random Forest, SVM, V3 và V4 đều trả dự đoán cho 189/189 lượt. Danh sách UUID kiểm kê độc lập trùng bản ghi đánh giá lại ngày 16/12. Các nghiên cứu cũ về SVM, LDA, Extra Trees, CNN, học cặp và tinh chỉnh ngưỡng được đối chiếu từ báo cáo gốc. CNN từng bắt 4/8 trên tập dương 07/11 cũ, nhưng báo cáo không kích hoạt model này và phép chia archive của CNN A1–A3 chỉ đạt balanced accuracy 61,9%. V3 làm mịn cho điểm tương đương V2 và V4 không vượt V2 trong phép so trên archive 141 lượt. [Đánh giá lại](../runtime/coffee_retest_20261216.json) · [ML](../models_v2/coffee_ml_report.json) · [CNN](../models_v2/coffee_cnn_report.json) · [Học cặp](../models_v2/coffee_pairs_report.json) · [Tinh chỉnh Logistic](../models_v2/coffee_logistic_tuned_report.json) · [V3](../models_v3/coffee_report.json) · [V4](../models_v4/coffee_report.json)

| Phạm vi | Lượt duy nhất | Nhãn có thể dùng để chẩn đoán |
| --- | ---: | --- |
| 07/11 | 16 | 5 lượt tên `CF`, 4 lượt tên người kèm cà phê, 1 lượt ghi rõ không khí có mùi cà phê, 6 lượt chưa xác nhận |
| Archive 09–20/11 | 99 | 13 dương theo tên, 9 không khí, 68 âm quy ước và 9 lượt chưa rõ. Chấm 90 lượt đầu, thuộc 19 phiên. Mẫu dương chỉ xuất hiện ở 3 ngày và 5 phiên |
| Sau 20/11 | 74 | Không có lượt dương hoặc đối chứng không khí theo quy tắc đã dùng. Có 46 lượt tên người và 28 lượt chưa phân nhóm. Trong 47 lượt tháng 12, các số tương ứng là 27 và 20 |

Trong 13 lượt dương archive, **8** mang tên cà phê riêng (`CF_KTX`, `CF_phongTai`) và **5** mang tên người kèm cà phê. Đây là phân nhóm theo tên metadata. Chưa có biên bản xác nhận nguồn mùi cho từng UUID. Cả 189 lượt đều ghi `s3_bringup_300_100_t2h2p4.v1` và PWM `80` ở `EXPOSURE`. Mã profile và PWM ghi trong raw giống nhau giữa đợt 07/11 và archive. Chưa có số đo độc lập về lưu lượng, lượng cà phê hoặc tình trạng buồng đo của từng lượt.

## 6. Kế hoạch thử offline và kết quả

### Cách thử

1. Giữ Logistic A1–A3 làm mốc. Thử lần lượt thêm gas BME688, thêm đặc trưng động học, dùng BME riêng, thêm A0 TGS2602 và đổi cách lấy mốc nền. Thử riêng một đối chứng chỉ nhìn `BASELINE` để kiểm tra lượng thông tin có sẵn trước `EXPOSURE`.
2. Dùng cùng 90 lượt cho mọi cấu hình. Giữ riêng từng ngày để đánh giá. Chạy thêm phép giữ riêng từng phiên ở ngưỡng 0 để kiểm tra độ nhạy với cách chia, vì các phiên cùng ngày có thể giống nhau. Trong phép thử ngưỡng lồng, chỉ dùng dự đoán ngoài fold của các ngày huấn luyện để chọn ngưỡng. Chọn điểm bắt đúng nhiều nhất với số báo dương ở từng nhóm âm không vượt mốc A1–A3 ngưỡng 0 trên các fold trong. Khi bằng số bắt đúng, ưu tiên ít báo dương hơn ở nhóm không khí, rồi nhóm âm quy ước, rồi ngưỡng gần 0 hơn.
3. Fit trên archive và chấm riêng ngày 07/11, không dùng ngày này để fit hoặc chọn ngưỡng. Vì ngày 07/11 đã được xem qua trong các vòng nghiên cứu, dùng nó như phép chẩn đoán lịch sử. Giữ ngày và phiên thu mới cho kiểm tra cuối. Các lượt sau 20/11 chỉ được dùng để kiểm độ phủ đầu vào khi chưa có nhãn xác nhận.

Mọi cấu hình trong bảng dùng Logistic Regression điều chuẩn L2 `C=0,1`, cân bằng hai lớp theo số mẫu huấn luyện, chuẩn hóa từng đặc trưng bằng trung bình và độ lệch chuẩn chỉ trên fold train. Fit bằng Newton với NumPy có sẵn trong Python runtime, tái lập đúng số đếm của đường mốc A1–A3 ở mục 2. Ba log-tỷ số BME tính `100 × ln(trung vị cửa sổ exposure / trung vị toàn baseline)` tại các cửa sổ 5–30, 40–80 và 85–105 giây. Biến thể lấy nền cuối 30 giây áp dụng công thức đó cho cả A1–A3 và BME. Đối chứng chỉ nhìn nền dùng trung vị và mức thay đổi tương đối giữa đầu và cuối `BASELINE` trên bốn tín hiệu. Tám cấu hình trích được đặc trưng cho cả **180 lượt đưa vào phép thử đặc trưng** (90 archive, 16 ngày 07/11, 74 sau 20/11). Chín lượt chưa rõ nhãn trong archive đã nằm trong lần chạy sáu artifact ở mục 5.

### Kết quả

Trong ba cột archive, mỗi ô ghi **dương bắt đúng / 13 · báo dương trên nhóm mang tên người / 68**. Cột không khí ghi riêng các lượt báo dương khi giữ ngày ở ngưỡng 0. Cột cuối ghi số bắt đúng trong 9 lượt dương ngày 07/11, theo thứ tự **ngưỡng 0 → ngưỡng chọn từ archive**.

| Đặc trưng | Giữ ngày, ngưỡng 0 | Không khí, ngưỡng 0 | Giữ ngày, chọn ngưỡng lồng | Giữ phiên, ngưỡng 0 | 07/11 |
| --- | ---: | ---: | ---: | ---: | ---: |
| Logistic A1–A3 | 7 · 7 | 0/9 | 6 · 6 | 8 · 11 | 1 → 1 |
| A1–A3 + BME, bộ đặc trưng gốc | 10 · 5 | 0/9 | 9 · 5 | 9 · 5 | 1 → 1 |
| A1–A3 + BME, thêm động học | 9 · 5 | 0/9 | 10 · 5 | 9 · 5 | 1 → 1 |
| BME động học riêng | 8 · 9 | 0/9 | 7 · 5 | 10 · 10 | 0 → 0 |
| A1–A3 + BME, log-tỷ số với nền cuối 30 giây | 9 · 6 | 0/9 | 9 · 6 | 9 · 8 | 1 → 2 |
| Chỉ nhìn `BASELINE` | 4 · 37 | 3/9 | 0 · 1 | 2 · 24 | 4 → 0 |
| A0–A3 + BME, bộ đặc trưng gốc | 9 · 4 | 0/9 | 9 · 5 | 9 · 5 | 1 → 1 |
| **A1–A3 + ba log-tỷ số BME** | **10 · 4** | **0/9** | **10 · 4** | **10 · 5** | **1 → 1** |

Ở phép chọn ngưỡng lồng, đối chứng chỉ nhìn nền báo dương 1/9 lượt không khí. Bảy cấu hình còn lại đều 0/9. Với ba log-tỷ số BME, ngưỡng chọn trên toàn archive là khoảng `+0,140` và ở ngưỡng đó ngày 07/11 vẫn chỉ bắt 1/9. Với log-tỷ số dùng nền cuối 30 giây, ngưỡng khoảng `−0,313` bắt thêm một lượt cà phê riêng vào ngày 07/11 nhưng bỏ sót cả bốn lượt tên người kèm cà phê. Những ngưỡng này phục vụ phép thử offline.

### Điều rút ra từ các ca đúng và sai

- **BME bổ sung có ích trên archive.** A1–A3 + ba log-tỷ số BME có balanced accuracy **85,9%**, so với **72,4%** của A1–A3 tại ngưỡng 0. Số đúng tăng từ **6/8 lên 7/8** ở cà phê riêng và **1/5 lên 3/5** ở nhóm tên người kèm cà phê. Theo ngày có mẫu dương, kết quả A1–A3 → thêm log BME lần lượt là **5/6 → 6/6** ngày 10/11, **1/3 → 1/3** ngày 17/11 và **1/4 → 3/4** ngày 18/11. Thêm A0 giảm một lượt báo dương ở ngưỡng 0 so với A1–A3 + BME gốc, đồng thời mất một lượt dương đúng. BME riêng không cho lợi thế ổn định giữa các phép chia.
- **Biên độ ngày 07/11 thấp hơn ngay ở tín hiệu đầu vào.** Ở nhóm cà phê riêng, trung vị mức thay đổi trung bình pha `EXPOSURE` của A3 và BME lần lượt là **+12,37% và −16,35%** ngày 10/11, so với **+1,23% và −1,35%** ngày 07/11. Đáp ứng ngày 17/11 cũng nhỏ hơn ngày 10/11, với **+1,35% và −3,54%** trên hai lượt cà phê riêng. Kết quả phù hợp với quan sát model bỏ sót nhiều ở các ngày tín hiệu yếu. Chưa tách được tác động của liều mẫu, quy trình đặt mẫu, drift hoặc mùi còn sót. Đối chứng chỉ dùng nền bắt 4/9 ngày 07/11 tại ngưỡng 0 nhưng báo dương 37/68 lượt mang tên người trên archive. Điều này cho thấy mức bắt đúng của một ngày đơn lẻ có thể đi kèm chi phí báo nhầm lớn.
- **Bỏ nhóm tên người khỏi train ngay lúc này khiến model dễ báo dương trên người.** Khi chỉ học từ cà phê và không khí rồi vẫn chấm đủ 90 lượt ở ngưỡng 0, A1–A3 bắt **10/13**, nhưng báo dương **31/68** lượt mang tên người và **1/9** lượt không khí. Với A1–A3 + BME gốc, các số tương ứng là **11/13**, **30/68** và **1/9**. Cần mẫu âm trên người có nhãn xác nhận để phân biệt hơi người bình thường với hơi người có cà phê.

## 7. Hướng xử lý đề xuất

| Thứ tự | Việc làm | Bằng chứng để quyết định tiếp |
| --- | --- | --- |
| **1. Khóa nhãn và tập kiểm tra** | Dùng UUID và hash raw làm khóa. Đối chiếu nhật ký thu để xác nhận cà phê riêng, người có cà phê, người không cà phê, không khí đối chứng và không khí có mùi cà phê. Lượt chưa rõ giữ riêng. Chốt trước cách tính mẫu không khí có mùi cà phê theo mục tiêu sử dụng. | Có số đếm theo loại mẫu, ngày và phiên. Không trùng UUID hoặc raw hash giữa train, hiệu chuẩn và test. |
| **2. So hai Logistic trên dữ liệu mới** | Giữ A1–A3 làm đối chứng và ba log-tỷ số BME làm ứng viên chính. Dùng cùng pipeline QC, cùng lượt đo và khóa ngưỡng trên tập hiệu chuẩn. Ghi rõ điểm, ngưỡng và kết quả của mỗi lượt để đối chiếu offline với backend. | Cân nhắc thay model nếu ứng viên bắt thêm lượt cà phê, nhất là cà phê trên người, ở cùng hoặc thấp hơn số báo nhầm trên từng nhóm âm tại các ngày giữ riêng. Báo cả mẫu không dự đoán được, độ phủ và số lỗi theo ngày. |
| **3. Thu pilot để tách hiệu ứng ngày và mùi còn sót** | Đề xuất ít nhất ba ngày thu, mỗi ngày có mẫu của cùng người trước và sau cà phê, mẫu cà phê riêng và lượt không khí đối chứng giữa các block. Đảo thứ tự các block giữa ngày, có kiểm tra nền trước lượt âm đi sau lượt dương. Ghi nguồn mẫu, lượng hoặc cách chuẩn bị, thời gian từ lúc đặt mẫu đến `expose`, BME profile, PWM, nhiệt độ, RH và thứ tự lượt. Có mẫu phản ứng yếu và mạnh để kiểm tra khoảng biên độ đang thiếu. Dành ít nhất một ngày nguyên vẹn để kiểm tra sau khi khóa ứng viên và ngưỡng, rồi xác nhận lại ở các ngày độc lập nếu kết quả đạt. | Tách số bỏ sót theo nguồn mẫu, mức đáp ứng và thứ tự đo. Nếu khác biệt giữa các ngày vẫn lớn, kiểm tra ảnh hưởng nền và chất lượng pha trước khi tăng độ phức tạp của model. |

**Kết luận của vòng khảo sát ban đầu:** A1–A3 + log BME là ứng viên cho pilot. Biến thể nền cuối 30 giây là đối chứng phụ cho tín hiệu yếu. Logistic của dashboard vẫn là mốc vận hành.

## 8. Kiến trúc thử nghiệm cho tín hiệu yếu

Tập phát triển được khóa bằng [manifest UUID và SHA-256](manifest.json). Có 90 lượt archive với 13 nhãn dương, 9 đối chứng không khí và 68 nhãn âm quy ước theo tên người. Tập 07/11 gồm 16 lượt riêng để chẩn đoán, trong đó 9 lượt dương theo tên. Tập này chỉ được chấm sau khi khóa cấu hình, trọng số và ngưỡng. Các lượt chưa xác nhận và mẫu không khí có mùi cà phê giữ nhãn riêng. Script kiểm tra UUID, hash raw và metadata trước khi chạy.

| Mã | Thiết kế |
| --- | --- |
| M0 | Logistic dùng 15 đặc trưng A1–A3, cùng front-end với model đang chạy. |
| M1 | M0 cộng 3 log-tỷ số điện trở khí BME dùng trung vị tại các cửa sổ giây 5–30, 40–80 và 85–105 của `EXPOSURE`, chia cho trung vị `BASELINE`. |
| M2 | M1 cộng `log1p(SNR*)` riêng từng kênh. `SNR*` lấy độ lớn đáp ứng trung vị chia cho nhiễu nền robust. |
| M3 | M1 cộng ba mức đáp ứng đầu/giữa/cuối, AUC chia độ dài cửa sổ, dốc, thời gian vượt nửa mức cuối và cosine với một ramp cố định. Các đặc trưng lấy từ đáp ứng có dấu chia cho `max(P95(|đáp ứng|), 3 × nhiễu nền)`. |
| M4, M5 | M1 cộng tương tác A3–BME hoặc A2–A3 gồm chênh lệch đáp ứng giữa pha sau chuẩn hóa, log tỷ lệ biên độ có sàn, tương quan trên các dòng đo chung thời điểm, chênh lệch dốc và thời gian đáp ứng. |
| M6 | M1 cộng các mức đáp ứng sau khi ngoại suy nền bằng dốc trung vị các cặp điểm cách nhau ít nhất 10 giây. Mức ngoại suy giới hạn trong ±3 lần nhiễu nền. |
| M7 | M1 hiệu chỉnh theo nền và độ thay đổi của RH/T. Hồi quy ridge học quan hệ giữa đặc trưng M1 và RH/T từ các lượt âm của fold train. |
| M8 | Trong mỗi fold ngoài, chọn M1, một nhóm bổ sung hoặc tối đa hai nhóm M2–M7 bằng các fold trong. Đây là phép thử một quy trình chọn đặc trưng. |

Mọi model dùng Logistic L2 `C=0,1` và cân bằng lớp. Scaler, hệ số RH/T, model và ngưỡng chỉ được fit trong phần train tương ứng. Nhiễu nền là `max(1,4826 × MAD, sàn)`, với sàn tương đương 2 count ADS (0,375 mV), `0,001` log-tỷ số BME, 0,05 điểm %RH hoặc 0,05 °C. Ở chế độ chọn ngưỡng lồng, chọn ngưỡng có TP cao nhất trong giới hạn số báo dương của M1 ngưỡng 0 trên từng nhóm âm ở các fold trong. Số báo dương ở fold ngoài có thể vượt giới hạn quan sát trong fold hiệu chuẩn. [Mã đặc trưng](features.py) · [Mã benchmark và export](benchmark.py)

## 9. Benchmark và vai trò từng cảm biến

| Cấu hình | Giữ ngày, ngưỡng 0 TP/FN/FP/TN | BA | Precision | Recall | Giữ ngày, ngưỡng lồng TP/FP | Giữ phiên, ngưỡng 0 TP/FP | Giữ phiên, ngưỡng lồng TP/FP | 07/11, ngưỡng 0 / lồng |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| M0 | 7/6/7/70 | 72,4% | 50,0% | 53,8% | 6/4 | 8/11 | 7/3 | 1/1 |
| **M1** | **10/3/4/73** | **85,9%** | **71,4%** | **76,9%** | **10/4** | **10/5** | **9/5** | **1/1** |
| M2 | 9/4/6/71 | 80,7% | 60,0% | 69,2% | 8/5 | 10/7 | 9/6 | 1/1 |
| M3 | 9/4/5/72 | 81,4% | 64,3% | 69,2% | 7/3 | 10/4 | 9/3 | 1/1 |
| M4 | 10/3/5/72 | 85,2% | 66,7% | 76,9% | 9/4 | 10/7 | 9/5 | 0/0 |
| M5 | 9/4/7/70 | 80,1% | 56,3% | 69,2% | 8/3 | 10/6 | 9/3 | 2/1 |
| M6 | 10/3/6/71 | 84,6% | 62,5% | 76,9% | 10/6 | 10/9 | 10/5 | 1/1 |
| M7 | 10/3/6/71 | 84,6% | 62,5% | 76,9% | 10/5 | 10/4 | 9/3 | 1/1 |
| M8 | 9/4/4/73 | 82,0% | 69,2% | 69,2% | 9/6 | 10/6 | 10/4 | 1/1 |

BA là balanced accuracy. Độ phủ của các cấu hình là 90/90 trên archive và 16/16 ở 07/11. Cột cuối chỉ đếm TP trong 9 mẫu dương của 07/11, với ngưỡng lồng được chọn từ archive. Ở bảng trên, M7 báo dương một mẫu không khí khi giữ ngày ở cả hai chế độ. M8 báo dương một mẫu không khí khi giữ ngày với ngưỡng lồng. Mọi FP còn lại nằm trong nhóm mang tên người. [`benchmark_results.json`](benchmark_results.json) có đủ các chỉ số, nhóm âm, ngưỡng từng fold và điểm từng UUID.

| Kênh giữ lại trong M1 | Giữ ngày, ngưỡng 0 TP/FP | Giữ ngày, ngưỡng lồng TP/FP | Giữ phiên, ngưỡng 0 TP/FP | Giữ phiên, ngưỡng lồng TP/FP | 07/11 ở ngưỡng 0 |
| --- | ---: | ---: | ---: | ---: | ---: |
| A2 + A3 + BME (bỏ A1) | 10/3 | 10/3 | 10/4 | 10/4 | 1/9 |
| A1 + A3 + BME (bỏ A2) | 9/9 | 5/3 | 8/10 | 7/5 | 1/9 |
| A1 + A2 + BME (bỏ A3) | 10/6 | 9/5 | 10/7 | 8/4 | 1/9 |
| A1 + A2 + A3 (bỏ BME) | 7/7 | 6/4 | 8/11 | 7/3 | 1/9 |
| A3 + BME | 9/11 | 6/5 | 9/10 | 7/6 | 1/9 |
| A2 + BME | 10/5 | 9/5 | 10/6 | 9/5 | 0/9 |
| BME | 9/10 | 8/5 | 9/10 | 8/7 | 0/9 |

Mọi FP của bảng ablation nằm ở nhóm mang tên người. Bỏ BME làm giảm 3 TP và tăng 3 FP ở ngưỡng cố định. Bỏ A2 tăng FP rõ rệt, dù riêng A2 thường có đáp ứng nhỏ. Bỏ A1 cải thiện 1 FP trên archive và giữ nguyên recall ngày 07/11. M5 bắt thêm một lượt 07/11 ở ngưỡng 0, đổi lại archive có thêm ba FP và mất một TP. Giữ M1 làm cấu hình duy nhất được đóng gói vì tiêu chí chọn yêu cầu tăng số bắt đúng trên archive ở ngưỡng cố định mà vẫn giữ mức báo dương theo nhóm trên cả hai cách chia. Ngày 07/11 đứng ngoài quyết định này. Phương án bỏ A1 đáng giữ làm đối chứng cho pilot, với mục tiêu kiểm tra lợi ích giảm báo nhầm trên người đã xác nhận nhãn.

## 10. Tín hiệu yếu, hình dạng và tồn dư

Mỗi ô dưới đây ghi trung vị **đáp ứng exposure / SNR*** theo loại mẫu và ngày. Đáp ứng là trung vị `EXPOSURE` sau khi chuẩn hóa theo trung vị `BASELINE`. Đơn vị là % cho A0–A3, `100 × ln(E/B)` cho BME, điểm %RH và °C cho hai cột cuối. SNR* là tỷ số đáp ứng trên dao động nền thực nghiệm. Các cột baseline median, MAD, dốc, noise và residual cuối `RECOVERY` cho từng UUID có trong JSON. Residual thiếu đủ 10 điểm được ghi `null`.

| Ngày, nhóm (n) | A0 | A1 | A2 | A3 | BME | RH | T |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 07/11 cà phê riêng (5) | 3,77/13,83 | 0,43/4,00 | 0,07/0,50 | 1,21/11,87 | −1,24/8,38 | 0,37/6,43 | −0,14/2,83 |
| 07/11 người + cà phê (4) | 3,08/9,87 | 0,57/5,25 | 0,23/1,75 | 1,10/4,97 | −1,67/7,76 | 0,43/7,02 | −0,01/0,66 |
| 10/11 cà phê riêng (5) | 3,92/15,50 | 1,59/14,50 | −0,07/2,50 | 11,84/85,91 | −17,31/50,41 | 0,12/8,27 | 0,06/3,09 |
| 10/11 người + cà phê (1) | 4,21/17,25 | 1,38/16,50 | 0,00/0,00 | 2,61/30,52 | −6,24/14,18 | −0,04/0,70 | 0,18/3,67 |
| 10/11 không khí (5) | 0,26/1,69 | −0,12/3,37 | 0,00/0,50 | 0,24/3,61 | 0,15/1,48 | −0,01/0,95 | −0,04/1,00 |
| 10/11 tên người (4) | 7,26/19,73 | 1,08/8,43 | 0,40/3,00 | 1,35/4,91 | −7,21/24,87 | 0,11/4,65 | 0,21/4,24 |
| 17/11 cà phê riêng (2) | 1,18/3,75 | 0,15/2,25 | 0,03/0,25 | 1,42/10,58 | −4,08/7,59 | 0,12/1,12 | 0,03/0,51 |
| 17/11 người + cà phê (1) | 1,55/5,00 | 0,33/2,75 | 0,10/0,67 | 0,62/2,64 | −1,44/3,23 | 0,64/3,51 | −0,07/1,43 |
| 17/11 tên người (23) | 1,23/3,75 | 0,34/3,00 | 0,20/1,50 | 0,90/12,25 | −1,06/3,80 | 0,23/5,24 | 0,03/0,87 |
| 18/11 cà phê riêng (1) | 1,19/3,25 | 0,19/2,00 | 0,00/0,00 | 3,66/14,96 | −6,20/20,45 | 0,24/4,72 | 0,00/0,00 |
| 18/11 người + cà phê (3) | 3,55/10,00 | 0,99/10,00 | 0,61/4,50 | 5,91/24,96 | −7,20/14,82 | 0,89/17,74 | −0,01/0,36 |
| 18/11 tên người (12) | 1,71/4,50 | 0,31/5,70 | 0,44/3,25 | 2,71/6,36 | −2,67/5,33 | 0,57/9,16 | 0,10/1,91 |

![Raw và đáp ứng chuẩn hóa của A3 và BME trên bốn ngày](traces.png)

- **Biên độ yếu vẫn có thể cao hơn nền.** Nhóm cà phê riêng 07/11 có SNR* trung vị **11,87 ở A3 và 8,38 ở BME**. Tuy vậy, nhóm tên người 17/11 có SNR* A3 trung vị **12,25**. Vì thế, SNR* cho biết cảm biến đã phản ứng so với nền của lượt đó, nhưng chưa đủ tách cà phê khỏi các mùi khác. Điều này phù hợp với việc M2 giảm TP và tăng FP.
- **Hướng đáp ứng A3 tăng, BME giảm còn giữ được ở các trung vị nhóm cà phê.** Sau chuẩn hóa, cà phê riêng ngày 07/11 giảm dần biên độ về cuối, với ba mức A3 `0,92 / 0,67 / 0,47` và BME `−0,76 / −0,64 / −0,43`. Ngày 10/11, mức giữa pha mạnh hơn: A3 `0,84 / 0,91 / 0,79`, BME `−0,78 / −0,90 / −0,71`. Sự khác nhau về hình dạng giải thích vì sao chuẩn hóa biên độ chưa đưa các ngày về cùng một mẫu đáp ứng. Mẫu 07/11 `0500f321` còn có A3 gần như phẳng với SNR* 0,45.
- **Thứ tự thu chưa đủ để định lượng tồn dư.** Trong manifest, khi xếp theo giờ trong từng phiên, chỉ có một lần lượt cà phê đứng ngay trước một lượt không thuộc nhóm dương đã ghi. Lượt `aeba65a8` đứng trước `a730e8b7`, được đặt tên là không khí phòng có mùi cà phê. Manifest loại các lượt archive chưa rõ nhãn, nên đây chỉ là kiểm tra trên chuỗi lượt có trong tập. Một số lượt còn lệch nền cuối `RECOVERY`, ví dụ BME của `265a41c2` còn −6,01 điểm log. `RECOVERY` đo qua khí lọc, nên residual có thể gồm ảnh hưởng chuyển đường khí và drift. Thử nghiệm tiếp theo cần mẫu không khí trước và sau cà phê trong cùng phiên để kiểm chứng tồn dư.

## 11. Ca sai và thay đổi theo UUID

Các UUID trong bảng dùng 8 ký tự đầu. [Kết quả đầy đủ](benchmark_results.json) lưu UUID, điểm, cảm biến, ngày và phiên.

| Nhóm ca của M1 | UUID và nhận xét |
| --- | --- |
| Bỏ sót archive (3) | `619aa027` (17/11, người + cà phê, logit −1,689) có A3/BME SNR* 2,64/3,23. `a0a71a45` (17/11, cà phê riêng, −1,879) có A3 +0,44% và BME −1,44 điểm log. `71b6fde2` (18/11, người + cà phê, −2,136) có A3 +5,62% nhưng SNR* chỉ 4,63, nên biên độ A3 riêng chưa giải thích được quyết định. |
| Báo dương archive (4) | `2c4cf4d2`, `e20df718`, `6209dffd`, `fbe083f7`. Cả bốn có A3 tăng và BME giảm. Riêng `6209dffd` có BME −8,33 điểm log, gần vùng một số mẫu dương. `e20df718` nằm sát ngưỡng (+0,140), bỏ A1 đưa lượt này về âm, còn ba lượt kia giữ nguyên. Cần xác nhận các nhãn âm trước khi hiệu chỉnh ngưỡng dựa trên những ca này. |
| 07/11 | M1 bắt đúng `aa150e05`, có A3 +6,31% và BME −3,98 điểm log. Bỏ sót `aeba65a8`, `0500f321`, `23ca2bb5`, `104fd3f0`, `2ab3b414`, `8240f075`, `b7d8323e`, `7ab1c386`. Một số lượt vẫn vượt nền rõ ở từng kênh, ví dụ `2ab3b414` có SNR* A3 20,01 nhưng BME chỉ giảm −1,10 điểm log. Bốn lượt tên người kèm cà phê đều bị bỏ sót. |

So với M1 ở phép giữ ngày và ngưỡng 0:

| Bản thử | Sửa được | Làm sai thêm |
| --- | --- | --- |
| M2 | — | `a3d739c7`, `92fe16cf`, `a831857e` |
| M3 | `e20df718` | `f5a4e2a8`, `896e8214`, `a831857e` |
| M4 | — | `92fe16cf` |
| M5 | `e20df718` | `fe95129a`, `f5a4e2a8`, `976f08b4`, `92fe16cf`, `a831857e` |
| M6 | — | `1c580a4f`, `fe95129a` |
| M7 | `2c4cf4d2` | `b75789c9` (không khí), `a3d739c7`, `92fe16cf` |
| M8 | — | `a831857e` |
| Bỏ A1 | `e20df718` | — |

Ưu tiên xử lý sai lệch bằng phép đo trên cùng người, có và không cà phê, ở nhiều mức lượng mẫu và nhiều ngày. Ghi rõ cách chuẩn bị, thời gian đưa mẫu, thứ tự, RH/T và mẫu không khí trước/sau block. Nếu các lượt yếu vẫn có mẫu đáp ứng liên cảm biến ổn định trên pilot, thử lại đặc trưng hình dạng với mục tiêu định trước là tăng recall ở cùng mức FP từng nhóm. Nếu nhóm yếu chồng lấn với người âm đã xác nhận, ưu tiên kiểm tra lượng mẫu tới buồng, trạng thái nền và mùi còn sót. Kết quả hiện tại chưa định lượng được nguyên nhân vật lý nào đóng góp nhiều nhất.

## 12. Tái lập

Chạy từ thư mục gốc. Python suy luận chỉ cần thư viện chuẩn. Benchmark cần NumPy và công cụ vẽ cần Pillow. Trong workspace này, `.venv` chạy suy luận và `unittest`, còn benchmark và hình dùng Python runtime có sẵn NumPy/Pillow.

```powershell
python -m coffee.benchmark --data-root data --output coffee
python -m coffee.plot
.\.venv\Scripts\python.exe -m unittest coffee.test_predict -v
```

Benchmark xuất [artifact cố định](fixed_model.json) và [kết quả đầy đủ](benchmark_results.json) từ [manifest đã khóa](manifest.json). Khi fit lại trên toàn bộ 90 lượt archive, model có thể cho đầu ra trên các UUID đó khác kết quả từng fold trong bảng. Bảng benchmark dùng trọng số riêng của từng fold để đánh giá khả năng tổng quát hóa. Artifact xuất cuối dùng một bộ trọng số duy nhất cho mọi lượt đầu vào. CLI, benchmark, artifact, hình và README nằm riêng trong `coffee/`. Các thử nghiệm dùng dữ liệu có sẵn, không mở COM; dashboard, firmware và raw giữ nguyên.

Kiểm tra sau đóng gói: 3/3 test `unittest` đạt. Chạy lại toàn bộ benchmark cho cùng SHA-256 của artifact và JSON kết quả. Đường suy luận cố định trả được dự đoán cho 106/106 raw trong manifest và tái lập logit lịch sử cho 16 lượt 07/11. Chạy CLI thật trên `aa150e05` trả `has_coffee: true`, logit `+0,896`. Lượt dương khó `0500f321` trả `false`, logit `−1,606`. File không tồn tại trả `UNAVAILABLE` và exit code 2.

## 13. Xếp hạng 8 model trong gói bàn giao

Chạy từng artifact cố định trên cùng 90 lượt archive. Xếp theo balanced accuracy. Cả 8 model trả dự đoán cho 90/90 lượt và không báo dương trên 9 lượt không khí. Cột cuối chấm riêng 9 lượt dương ngày 07/11 và không tham gia xếp hạng archive.

| Hạng | Model | Balanced accuracy archive | Bắt đúng cà phê | Báo dương trên nhóm tên người | Bắt đúng ngày 07/11 |
| ---: | --- | ---: | ---: | ---: | ---: |
| 1 | `random_forest` | 96,8% | 13/13 | 5/68 | 1/9 |
| 2 | `fixed_m1` | 85,9% | 10/13 | 4/68 | 1/9 |
| 3 | `fusion_v4` | 82,0% | 10/13 | 10/68 | 1/9 |
| 4 đồng hạng | `legacy_v2`, `logistic`, `svm`, `smoothed_v3` | 78,1% | 9/13 | 10/68 | 1/9 |
| 8 | `legacy_v1` | 70,4% | 8/13 | 16/68 | 3/9 |

Artifact đã được fit trên archive có thể gặp lại dữ liệu đã học, nên bảng trên mô tả đầu ra của gói trên bộ mẫu hiện có. Trên phép **giữ riêng từng ngày rồi huấn luyện lại** trên cùng 90 lượt, thứ hạng của bốn cấu hình có số liệu đối chiếu là **M1 85,9% (10/13 dương, 4/68 báo dương tên người)**, **Logistic 72,4% (7/13, 7/68)**, **Random Forest 69,8% (6/13, 5/68)** và **SVM 53,8% (2/13, 6/68)**. M1 tiếp tục là lựa chọn mặc định khi chấm một lượt ngày khác. V1 bắt thêm hai mẫu dương ngày 07/11, nhưng báo dương trên 16/68 lượt mang tên người trong archive. [Benchmark M1](benchmark_results.json) · [Đánh giá lại ba model dashboard](../runtime/coffee_retest_20261216.json)

## 14. V2 — giảm báo nhầm và trả chưa chắc khi tín hiệu mâu thuẫn

Gói đã bàn giao trước đó là **V1**, với M1 làm mặc định và Random Forest nằm trong cùng gói để đối chiếu. V2 là một gói portable riêng, vẫn nhận đúng một `raw.csv`, giữ scaler, trọng số và ngưỡng cố định. Thư mục V1 và luồng dashboard giữ nguyên. [Gói V2](models_v2/README.md)

### Kiến trúc và cách chấm

1. Logistic V2 dùng **13 đặc trưng** gồm 5 đặc trưng A2, 5 đặc trưng A3 và 3 log-tỷ số BME688. Thử nghiệm bỏ A1 ở vòng trước cho thấy giảm một ca báo dương trên nhóm tên người, ở cùng số bắt đúng cà phê. V2 fit lại scaler và Logistic L2 `C=0,1` cân bằng hai lớp. Logit `> 0` cho kết quả có cà phê.
2. Với logit `≤ 0`, V2 kiểm tra xem A0 có tăng và điện trở khí BME có giảm so với nền hay không. Nếu **cả hai** cùng đạt ngưỡng SNR* theo đúng hướng, hệ thống trả `UNCERTAIN`. Nếu A0 thiếu dữ liệu hợp lệ ở nhánh này, trả `UNAVAILABLE`. A0 không góp trọng số vào Logistic. Ngưỡng cố định xuất cuối là **6**.
3. Mỗi fold ngoài học trên phần còn lại. Chọn ngưỡng SNR* bằng dự đoán giữ riêng ngày trong phần train, thử `2, 4, 6, 8, 10, 12` và tắt lớp kiểm lại. Ưu tiên chuyển những lượt dương bị chấm âm sang `UNCERTAIN`, với ít nhất **85%** lượt trong tập hiệu chuẩn vẫn nhận được kết luận nhị phân. Nếu hòa, ưu tiên giữ được nhiều kết luận nhị phân hơn. Sau khi đánh giá, fit lại trên toàn bộ 90 lượt và cố định một ngưỡng từ archive. Các ca 07/11 đã được xem trong các vòng xây dựng giả thuyết về tín hiệu yếu. Quy trình hiệu chuẩn trong mã chỉ dùng archive và kết quả 07/11 mang tính chẩn đoán lịch sử. [Benchmark V2](benchmark_v2.py) · [Kết quả từng fold và từng UUID](benchmark_v2_results.json)

### Kết quả

| Phép chấm | Cấu hình | Dương đúng | Dương bị chấm âm | Báo dương trên nhóm 68 lượt tên người | Chưa chắc | Có kết luận nhị phân |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| Giữ ngày | V1 mặc định | 10/13 | 3/13 | 4/68 | 0 | 90/90 |
| Giữ ngày | V2 Logistic | 10/13 | 3/13 | 3/68 | 0 | 90/90 |
| Giữ ngày | V2 có nhánh chưa chắc | 10/13 | 3/13 | 3/68 | 5 lượt tên người | 85/90 |
| Giữ phiên | V1 mặc định | 10/13 | 3/13 | 5/68 | 0 | 90/90 |
| Giữ phiên | V2 Logistic | 10/13 | 3/13 | 4/68 | 0 | 90/90 |
| Giữ phiên | V2 có nhánh chưa chắc | 10/13 | 3/13 | 4/68 | 9 lượt tên người | 81/90 |

Tất cả các phép chấm archive trên bảng đều báo dương **0/9** lượt không khí. Với kết luận nhị phân đầy đủ, balanced accuracy theo ngày tăng từ **85,9% lên 86,5%**. Ca đổi từ dương sang âm do bỏ A1 là `e20df718` trong phép giữ ngày (logit `+0,140 → −0,065`) và `92fe16cf` trong phép giữ phiên (`+0,266 → −0,401`). Cả hai đều được nhánh kiểm lại của V2 đưa vào `UNCERTAIN` ở fold tương ứng. Nhãn âm của chúng đến từ tên người, vẫn cần xác nhận điều kiện thu.

Trên **9 lượt dương ngày 07/11**, V1 xác nhận **1** và chấm âm **8**. V2 xác nhận **1**, chấm âm **2** và chuyển **6** sang `UNCERTAIN`. Nhánh kiểm lại giảm số kết luận âm chắc chắn, còn số mẫu bắt đúng vẫn là **1/9**. Hai ca V2 vẫn bỏ sót là `0500f321` và `b7d8323e`. Cả hai có A0 SNR* trên 6 nhưng BME SNR* chỉ khoảng **3,03** và **3,81**. Trong đủ 16 lượt của ngày này, độ phủ kết luận nhị phân là **10/16**. Bảy lượt chưa xác nhận nhãn nhị phân không được dùng để tính báo nhầm.

### Sử dụng và tái lập

Từ repo gốc, chạy `.\.venv\Scripts\python.exe -m coffee.predict_v2 "D:\du-lieu\raw.csv"`. Khi chuyển máy, sao chép nguyên [`coffee/models_v2`](models_v2/README.md), rồi chạy `python -B predict.py "D:\du-lieu\raw.csv"` từ thư mục đó. `UNCERTAIN` trả `has_coffee: null` và exit code `3` để bên gọi có thể tách riêng khỏi dự đoán âm và lỗi đầu vào.

Tái lập bằng `python -m coffee.benchmark_v2` trong môi trường có NumPy, rồi `python -m coffee.export_models_v2` để tạo snapshot bàn giao. Chạy lại benchmark đã cho cùng SHA-256 của artifact và JSON kết quả. Test `unittest` của cả hai phiên bản đạt 5/5. Bản sao portable ngoài repo xử lý 106/106 lượt và khớp trạng thái, nhãn và logit trên cả 16 lượt 07/11. Gói portable chỉ cần Python 3.11 và thư viện chuẩn. Mọi thử nghiệm chạy offline, dùng raw đã lưu.

## 15. V3 — rà soát cả kết luận dương và âm

| Nhược điểm quan sát ở V2 | Dấu hiệu và nguyên nhân có thể | Cải tiến đã thử |
| --- | --- | --- |
| Báo có cà phê cho `2c4cf4d2` và `6209dffd` | A0 tăng rõ và BME giảm khiến đáp ứng giống cà phê. Mức tăng A3 chỉ bằng 0,44 và 0,41 lần A0. V2 trả dương ngay khi logit vượt 0. Hai lượt thuộc nhóm âm theo tên người, chưa có nhãn xác nhận. | Kiểm tra tỷ số A3/A0 cả ở nhánh dương. Khi hai tín hiệu không đủ đồng thuận theo ngưỡng, trả `UNCERTAIN`. |
| Một số ca biên thay đổi khi giữ riêng phiên | A2 có thể tăng hoặc giảm. Đặc trưng có dấu đo hai hướng khác nhau, còn độ lớn dao động có thể mang thông tin bổ sung. | Thêm trị tuyệt đối của trung vị đáp ứng A2 vào Logistic. Phần Logistic riêng giữ 10/13 dương và giảm 4 xuống 3 báo dương theo phiên. Các biến thể thăm dò gồm tỷ số A3/A0, chuẩn hóa cả vector hoặc chỉ dùng tỷ số kênh không cho cải thiện đều ở ngưỡng 0. |
| Vẫn bỏ sót 2/9 lượt dương yếu ngày 07/11 | `0500f321` và `b7d8323e` có BME SNR* khoảng 3,03 và 3,81, dưới ngưỡng 6. Dữ liệu hiện tại chưa phân biệt được đáp ứng yếu do lượng mẫu tới buồng, nền thay đổi hay nguồn mùi. | Thử các ngưỡng A0 và BME khác nhau cùng điều kiện trên độ lớn A2. Thử thêm thu nhỏ đặc trưng A3/BME của các lượt dương trong train để mô phỏng mùi yếu. Phép thăm dò mô phỏng làm tăng báo dương ở đánh giá giữ phiên và bị loại. Cấu hình cố định vẫn chọn ngưỡng A0 và BME bằng 6, nên hai lượt này vẫn bị chấm âm. |

**Kiến trúc cố định.** Logistic L2 `C=0,1` dùng 14 đặc trưng gồm 13 đặc trưng V2 và độ lớn đáp ứng A2. Logit `> 0` đi qua phép kiểm `max(0, đáp ứng A3) / max(0,5%, |đáp ứng A0|) ≥ 0,5`. Logit `≤ 0` đi qua phép kiểm SNR* như V2. Cả hai nhánh có thể trả `UNCERTAIN`. Mỗi fold ngoài huấn luyện scaler và Logistic mới. Ngưỡng kiểm tra được chọn từ 35 chính sách bằng dự đoán giữ ngày bên trong fold, với độ phủ nhị phân tối thiểu 85% và yêu cầu giữ số dương đúng trên chính tập hiệu chuẩn. Xếp theo số báo dương giảm được, số ca dương đưa sang kiểm lại, rồi độ phủ. Sau đó fit một artifact từ 90 lượt. Ngày 07/11 nằm ngoài fit và hiệu chuẩn, nhưng đã được xem ở các vòng khảo sát trước. [Mã benchmark](benchmark_v3.py) · [Artifact](fixed_model_v3.json)

| Phép chấm | Bản | Dương đúng / 13 | Dương kết luận âm / 13 | Báo dương trên 68 lượt tên người | Chưa chắc | Có kết luận nhị phân |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| Giữ ngày | V2 | 10 | 3 | 3 | 5 | 85/90 |
| Giữ ngày | V3 Logistic riêng | 10 | 3 | 3 | 0 | 90/90 |
| Giữ ngày | V3 có kiểm lại | 9 | 3 | 1 | 9 | 81/90 |
| Giữ phiên | V2 | 10 | 3 | 4 | 9 | 81/90 |
| Giữ phiên | V3 Logistic riêng | 10 | 3 | 3 | 0 | 90/90 |
| Giữ phiên | V3 có kiểm lại | 9 | 3 | 1 | 12 | 78/90 |

Mọi cấu hình báo dương 0/9 ở nhóm không khí. V3 chuyển `2c4cf4d2` và `6209dffd` từ dương sang chưa chắc, trong khi `fbe083f7` vẫn dương. Lượt dương `ac2cf6e1` có tỷ số 0,62, bị chuyển sang chưa chắc vì fold giữ riêng chọn ngưỡng 0,8. Ngưỡng cuối khi fit toàn bộ archive là 0,5. Đây là ví dụ cụ thể về độ nhạy với cách chia tập, nên bảng dùng ngưỡng lồng từng fold. Ở 9 lượt dương 07/11, V2 và V3 đều xác nhận 1, chấm âm 2 và đưa 6 lượt sang kiểm lại. [Kết quả và điểm từng UUID](benchmark_v3_results.json)

**Cách sử dụng kết quả.** V3 phù hợp khi một kết luận dương sai gây phiền hơn việc kiểm tra lại. Nếu quy trình cần xác nhận được nhiều mẫu hơn ngay lượt đầu, V2 giữ thêm 1 lượt dương trên archive. Vòng tiếp theo cần dữ liệu người không cà phê đã xác nhận, mẫu cà phê yếu và các lượt người có cà phê với tỷ số A3/A0 thấp. Dùng chúng để kiểm tra tỷ số có thực sự phân biệt được mùi cà phê hay chỉ phản ánh điều kiện thu. Giữ nguyên một ngày chưa xem để chấm sau khi khóa trọng số và ngưỡng.

**Tái lập và test.** Chạy `python -m coffee.benchmark_v3` trong môi trường NumPy và `python -m coffee.export_models_v3` để đóng gói. Chạy benchmark hai lần thu được cùng hash artifact và JSON. Gói V3 bên ngoài repo chấm 106/106 lượt, tái lập 16/16 kết quả lịch sử và kiểm đủ exit code 0, 2, 3. Các test V1–V3 đạt 7/7. [Hướng dẫn bàn giao](models_v3/README.md)

## 16. V4 — đưa tương tác cảm biến vào model

V3 giảm báo dương nhưng điều kiện tỷ số cứng cũng chuyển mẫu dương `ac2cf6e1` sang chưa chắc ở cả hai phép chia. V4 cho Logistic tự học mức ảnh hưởng của hai độ chênh, thay cho việc loại kết luận dương bằng một ngưỡng tỷ số. Model có 16 đặc trưng, gồm 14 đặc trưng nhị phân của V3 và `max(0, 0,5 × A0 − A3)`, `max(0, 1,5 × A0 + BME)`. A0/A3 là đáp ứng trung vị tương đối theo phần trăm, còn BME là `100 × ln(E/B)`. Các hệ số 0,5 và 1,5 là lựa chọn thăm dò trên archive cùng đơn vị biến đổi, chưa phải tỷ số vật lý phổ quát. Mọi fold fit lại trọng số và scaler. Ngưỡng logit là 0. Nhánh kiểm tra lại chiều âm dùng SNR* được chọn trên các fold ngày bên trong, như V2. Artifact cuối có ngưỡng SNR* là 6. [Mã suy luận](predict_v4.py) · [Artifact](fixed_model_v4.json)

| Phép chia | Bản | Dương xác nhận / 13 | Báo dương / 68 lượt tên người | Chưa chắc / 90 |
| --- | --- | ---: | ---: | ---: |
| Giữ ngày | V2 | 10 | 3 | 5 |
| Giữ ngày | V3 | 9 | 1 | 9 |
| Giữ ngày | V4 nhị phân | 10 | 1 | 0 |
| Giữ ngày | V4 có kiểm lại | 10 | 1 | 8 |
| Giữ phiên | V2 | 10 | 4 | 9 |
| Giữ phiên | V3 | 9 | 1 | 12 |
| Giữ phiên | V4 nhị phân | 10 | 3 | 0 |
| Giữ phiên | V4 có kiểm lại | 10 | 3 | 11 |

Cả bốn cấu hình trong bảng có 0/9 báo dương trên không khí. So với V2, V4 giữ số ca dương đúng, giảm hai ca báo dương theo ngày và một ca theo phiên, còn số lượt chưa chắc tăng khi bật kiểm lại. So với V3, V4 khôi phục `ac2cf6e1`, nhưng theo phiên có thêm hai báo dương. Balanced accuracy của V4 nhị phân là **87,8% theo ngày** và **86,5% theo phiên**. Bỏ riêng độ chênh A3 làm mức báo dương theo ngày tăng từ 1 lên 2. Bỏ riêng độ chênh BME làm mức đó tăng lên 3 và báo dương theo phiên tăng từ 3 lên 4. [Benchmark và quyết định theo UUID](benchmark_v4_results.json)

**Các hướng đã thử tiếp.** Khảo sát offline đặc trưng quanh thời điểm bắt đầu exposure, bộ phân loại kernel RBF, láng giềng gần, Gaussian với phương sai co về phương sai gộp, các đầu Logistic tách cà phê riêng và cà phê trên người, cùng tái cân bằng theo ngày và loại mẫu. Đặc trưng đầu pha kết hợp RBF/A3–BME thêm hai dự đoán dương đúng lịch sử (`8240f075`, `b7d8323e`) so với Logistic 14 đặc trưng, đồng thời gán dương hai lượt 07/11 chưa có nhãn xác nhận. Nếu chỉ dùng RBF để cứu các lượt Logistic chấm âm, trên archive điều này thêm 2 báo dương nhóm tên người khi giữ ngày và 4 khi giữ phiên, không thêm lượt dương đúng nào. Giữ các hướng này ngoài gói V4.

**Giới hạn tìm thấy khi thử mạnh hơn.** Archive chỉ có ba ngày mang mẫu dương. Khi giữ cùng lúc ngày 17/11 và 18/11, tức chỉ học mẫu dương ngày 10/11, V4 nhị phân xác nhận **0/7** lượt dương giữ lại. Với hai cặp ngày dương còn lại, V4 xác nhận **6/9** và **7/10**. Ở nhóm yếu 07/11, V4 vẫn xác nhận 1/9, đưa 6/9 sang kiểm lại và chấm âm 2/9. Các kết quả này xác định giới hạn dữ liệu phát triển. Để tiếp tục đánh giá khả năng tổng quát hóa, cần ngày đo mới chưa dùng phát triển có người không cà phê được xác nhận, cà phê riêng và cà phê trên người với lượng mẫu khác nhau. Chốt trước số bao nhiêu lượt cần quyết định ngay và mức báo nhầm chấp nhận được, sau đó khóa artifact trước khi chấm ngày giữ riêng. [Kết quả stress test](benchmark_v4_results.json)

**Tái lập.** Chạy `python -m coffee.benchmark_v4` với NumPy rồi `python -m coffee.export_models_v3 --version 4`. Artifact và JSON benchmark có cùng hash sau hai lần chạy. Gói đặt ngoài repo xử lý đủ 106 lượt ở cả hai chế độ, khớp logit và quyết định ở cả 16 lượt lịch sử và trả đúng exit code 0, 2, 3. [Gói V4](models_v4/README.md)

## 17. Kiểm tra bàn giao ngày 17/12/2026

**Sẵn sàng bàn giao thử nghiệm.** Rà lại kho có 189 lượt hardware hoàn chỉnh theo UUID. Trong 83 lượt ngoài manifest 106 mẫu, metadata tên và ghi chú chưa cho thấy lượt dương cà phê có thể xác nhận. Kho hiện có dữ liệu đến 04/12. Vì vậy recall **76,9% (10/13)** theo ngày/phiên archive vẫn là kết quả phát triển, và recall trên ngày thu mới chưa có số liệu. Các lượt dương yếu 07/11 vẫn là hạn chế đã biết.

Gói V4 giữ nguyên artifact và bổ sung `verify.py` kiểm SHA-256 của 15 file, cùng `coffee.evaluate_v4` để chấm dữ liệu mới có nhãn từ điều kiện thu. Công cụ kiểm trùng UUID hoặc hash raw trong tập chấm và với manifest phát triển, yêu cầu có cả hai lớp và tính recall trên toàn bộ lượt dương, kể cả lượt chưa chắc hoặc lỗi. Bản sao ngoài repo đã chạy suy luận, chấm một bộ fixture có cả hai nhãn ở hai chế độ, phát hiện file bị sửa và từ chối tập chấm có mẫu trùng, mẫu phát triển hoặc một lớp. Bảy test hồi quy V1–V3 hiện có đều đạt. Kết quả fixture chỉ kiểm phần mềm. [Hướng dẫn bàn giao và chấm tập mới](models_v4/README.md)

## 18. Vòng tối ưu ưu tiên recall

Tiêu chí chính là số lượt xác nhận có cà phê chia cho **toàn bộ lượt dương**, kể cả `UNCERTAIN` và lỗi đầu vào. Cần theo dõi recall riêng cho cà phê nhẹ và cà phê trên người, cùng số báo dương ở nhóm đứng cạnh mục tiêu thu. Mục tiêu ban đầu là 70–80% recall khi đổi ngày, dùng một artifact cố định cho một lượt.

| Kiểm tra | Giữ ngày, TP / báo dương tên người / không khí | Giữ phiên, TP / báo dương tên người / không khí | Dương 07/11 bắt được |
| --- | ---: | ---: | ---: |
| V4 ngưỡng 0 | 10/13 · 1/68 · 0/9 | 10/13 · 3/68 · 0/9 | 1/9 |
| V4 ngưỡng −1,50 | 11/13 · 36/68 · 8/9 | 10/13 · 39/68 · 8/9 | 1/9 |
| V4 ngưỡng −2,10 | 12/13 · 52/68 · 9/9 | 13/13 · 52/68 · 9/9 | 5/9 |
| Cứu ca âm với nhiều cảm biến, ngân sách hiệu chuẩn 15% | 10/13 · 8/68 · 0/9 | 10/13 · 16/68 · 0/9 | 3/9 |

Các ngưỡng cố định trong bảng là điểm khảo sát. Phép cứu ca âm thử kết hợp logit, A0/BME SNR*, độ lớn A2 và tỷ lệ A3/A0. Mỗi fold ngoài chọn điều kiện trong các ngày train, ưu tiên thêm TP và giữ FP theo ngân sách trong fold trong. Các mức ngân sách 5–30% đều giữ 10/13 TP ở cả hai phép chia. Mức 15% có thể lên 3/9 ở ngày lịch sử 07/11 sau khi fit trên cả archive, nhưng báo dương nhiều hơn khi giữ riêng ngày/phiên. Ngưỡng −2,10 cũng gán dương hai lượt 07/11 chưa xác nhận nhãn nhị phân. [Script tái lập](benchmark_recall.py) · [Kết quả đầy đủ](benchmark_recall_results.json)

**Thử bổ sung tín hiệu yếu trong train.** Sàng lọc Logistic với thêm A0/A1, RH/T, đặc trưng mức nhiễu, đáp ứng đầu/cuối pha và thay đổi điều chuẩn L2. Các cấu hình này không vượt 10/13 ở cả hai phép chia. Khi bổ sung bản mô phỏng có biên độ bằng 25% của mẫu dương trong train, kết hợp ngưỡng −0,35, phép giữ ngày đạt 11/13 nhưng báo dương 14/68 lượt tên người và 5/9 lượt không khí. Phép giữ phiên vẫn 10/13 và ca dương lịch sử 07/11 vẫn 1/9 tại ngưỡng 0. Mô phỏng này làm thay đổi đồng thời các đặc trưng, nên chưa thay thế được mẫu yếu đo thật.

**Quyết định.** Giữ V4 ở ngưỡng 0 để làm mốc đối chiếu. Thử nghiệm cho thấy các ca bỏ sót nằm sâu trong vùng điểm của mẫu âm. Hạ ngưỡng đơn thuần làm số kết luận dương tăng nhanh hơn số bắt đúng. Để nâng recall, ưu tiên thu thêm cà phê nhẹ và cà phê trên người ở nhiều ngày, thu kèm mẫu âm đã xác nhận cùng người và điều kiện đo. Tách trước ngày nghiệm thu khỏi train và hiệu chuẩn, lưu nhãn theo UUID, rồi dùng `coffee.evaluate_v4` chấm V4 làm mốc trên chính bộ mẫu đó. Khi so bản mới, dùng recall của nhóm yếu làm tiêu chí chính và báo kèm FP, số không chấm được và độ phủ. Kho hiện tại chưa có dữ liệu mới đã xác nhận để xác minh mức cải thiện trên ngày độc lập.

## 19. V5 — dùng đáp ứng mạnh nhất trong cửa sổ exposure

**Nhược điểm và nguyên nhân giả định.** V4 bỏ sót `71b6fde2` ở cả hai cách chia. Với lượt này, trung vị toàn exposure của A3 tăng **5,62%** và BME giảm **4,57 điểm log**. Trong cửa sổ mạnh nhất, A3 tăng **7,46%** và BME giảm **9,09 điểm log**. Điều này phù hợp với giả thuyết thống kê toàn pha làm mờ các đoạn đáp ứng ngắn. Trên `619aa027` và `a0a71a45`, mức giảm mạnh nhất của BME chỉ khoảng **2,08** và **1,95** điểm log. Hai lượt vẫn bị bỏ sót. Dữ liệu chưa cho biết nguồn gốc vật lý của tín hiệu yếu.

**Cải tiến.** Logistic V5 dùng 5 đặc trưng A0, A1, A2, A3 và BME. Với mỗi kênh, lấy đáp ứng so với trung vị baseline, rồi lấy trung vị trong sáu cửa sổ từ 0 đến 115 giây. Model dùng giá trị lớn nhất của sáu trung vị sau khi chọn dấu tăng cho analog và dấu giảm cho BME. Cách này giảm ảnh hưởng của một điểm đột biến so với lấy cực đại từng điểm. Mỗi cửa sổ cần ít nhất 80% số điểm kỳ vọng ở 1 Hz. Trọng số, scaler và ngưỡng 0 được fit lại trong các fold và cố định khi bàn giao. Chế độ mặc định giữ quy tắc rà lại ca âm A0/BME SNR* ≥ 6 của V4. [Mã model](predict_v5.py) · [Artifact](fixed_model_v5.json)

| Cấu hình | Giữ ngày, dương đúng | Báo dương tên người | Giữ phiên, dương đúng | Báo dương tên người |
| --- | ---: | ---: | ---: | ---: |
| V4 nhị phân | 10/13 | 1/68 | 10/13 | 3/68 |
| **V5 nhị phân** | **11/13** | **3/68** | **11/13** | **4/68** |
| Trung bình logit V4/V5 | 10/13 | 2/68 | 10/13 | 2/68 |
| Một trong hai model báo dương | 11/13 | 3/68 | 11/13 | 6/68 |

Mọi hàng cho 0/9 báo dương trên không khí. V5 tăng recall archive từ **76,9% lên 84,6%**. Riêng nhóm người kèm cà phê tăng từ **3/5 lên 4/5** ở cả hai cách chia, còn cà phê riêng giữ **7/8**. Logit `71b6fde2` tăng từ `−2,434` lên `+0,143` khi giữ ngày và `−2,001` lên `+0,213` khi giữ phiên. V5 báo dương thêm `2c4cf4d2` và `6209dffd` trong phép giữ ngày. Hai lượt mang tên người này có đoạn A3 tăng **4,73%** và **5,82%** cùng BME giảm mạnh, cho thấy đặc trưng V5 vẫn phản ứng với dấu hiệu cũng gặp ở nhóm âm quy ước. Giữ phiên còn có ba lượt báo dương mới và hai lượt từ dương thành âm, nên số báo dương ròng tăng một. [Điểm từng lượt và các phép hợp nhất](benchmark_v5_results.json)

**Hai hướng chưa đạt.** Trung bình logit V4/V5 kéo ca `71b6fde2` xuống dưới 0. Quy tắc một trong hai model báo dương giữ được ca này, nhưng không bắt thêm ca nào so với V5 và báo dương nhiều hơn khi giữ phiên. Với biến thể dùng 12 đặc trưng từ điểm đầu/cuối recovery và dùng V4 cho mẫu thiếu pha, chỉ **57/90** lượt archive đủ ít nhất 25 điểm hợp lệ mỗi kênh ở recovery. Khi thêm tín hiệu recovery vào V4 cho các lượt đủ điều kiện, số dương đúng giảm còn **6/13** ở cả hai cách chia. Khác biệt đường khí từ exposure sang recovery và số lượt đủ pha ít là hai yếu tố cần kiểm chứng trước khi dùng tín hiệu này trong bộ phân loại.

**Giới hạn và lựa chọn bản test.** Khi giữ cùng lúc hai ngày dương, V5 bắt **7/9**, **9/10** và **3/7** theo từng cặp, so với V4 **6/9**, **7/10** và **0/7**. Trên 07/11, cả hai bản vẫn xác nhận 1/9, chuyển 6/9 sang chưa chắc và chấm âm 2/9. V5 phù hợp để thử khi ưu tiên thêm lượt dương. V4 vẫn hữu ích khi ưu tiên ít báo dương trên người. Việc chọn đặc trưng V5 dựa trên archive đã xem nhiều lần, nên 84,6% cần được xác nhận trên ngày thu mới. Nên chấm chính các mẫu dương yếu và người kèm cà phê, với cùng mẫu âm đã xác nhận của từng người, trước khi thay model vận hành.

**Kiểm chứng.** `python -m coffee.benchmark_v5` tái lập artifact và JSON với cùng SHA-256. `python -m coffee.export_models_v5` tạo gói chạy bằng thư viện chuẩn. Gói đặt ngoài repo đã chấm 106/106 lượt ở cả hai chế độ, khớp 16/16 lượt lịch sử và trả đúng exit code 0, 2, 3. Kiểm checksum 12 file và 7 test hồi quy hiện có đều đạt. [Hướng dẫn chạy V5](models_v5/README.md)

## 20. V6 — Temporal Sensor Fusion

**Chọn V6A làm ứng viên test tiếp.** V6A giữ **11/13 lượt dương đúng (84,6%)** của V5 và giảm báo dương trên các lượt mang tên người từ **3 xuống 1 khi giữ ngày**, **4 xuống 2 khi giữ phiên**. Mẫu yếu 07/11 vẫn chỉ xác nhận **1/9**. Archive đã được dùng để phát triển qua nhiều vòng. Kết quả này cho phép ưu tiên V6A trong pilot và giữ V5 làm đối chứng. [Gói V6A](models_v6/README.md)

### Kiến trúc và cách chọn

V6 giữ sáu cửa sổ và năm peak trung vị của V5. Từ các đáp ứng đã chuẩn hóa theo nền, V6A dùng `min(A3 tăng / scale_A3, BME giảm / scale_BME)` sau khi chặn mỗi đáp ứng ở 0 để tìm cửa sổ có tín hiệu đồng thuận mạnh nhất. Hai scale chỉ tính trên train của fold với sàn 0,5. Sau đó thêm hai độ chênh từ V4, `max(0, 0,5 × A0 − A3)` và `max(0, 1,5 × A0 + BME)` tại cửa sổ đó. Logistic L2 `C=0,1` học ảnh hưởng của **7 đặc trưng**. SNR* thấp được ghi nhận như dấu hiệu khó chấm. QC từ chối thiếu dữ liệu, sai profile hoặc PWM. Ngưỡng logit 0 và quy tắc rà lại chiều âm SNR* ≥ 6 được giữ cho phép so sánh. Các lượt chưa chắc và lỗi đều nằm trong mẫu số recall. RH và nhiệt độ dùng để phân tích, chưa đưa vào bộ đặc trưng V6A. [Sơ đồ và công thức](experiments/v6/01_ARCHITECTURE.txt) · [Tiền xử lý](experiments/v6/02_PREPROCESSING.txt)

| Cấu hình nhị phân | Giữ ngày, TP/13 · báo dương/68 | Giữ phiên, TP/13 · báo dương/68 | 07/11 TP/9 |
| --- | ---: | ---: | ---: |
| V4 | 10 · 1 | 10 · 3 | 1 |
| V5 | 11 · 3 | 11 · 4 | 1 |
| **V6A, hai độ chênh cửa sổ đồng thuận** | **11 · 1** | **11 · 2** | **1** |
| V6B, thêm A2 hai chiều | 11 · 1 | 11 · 2 | 1 |
| V6C, V6B bỏ peak A1 | 10 · 1 | 11 · 1 | 1 |
| V6D, gộp hai cửa sổ liền kề cho peak A3/BME | 11 · 2 | 11 · 3 | 1 |
| V6E, cho phép lệch một cửa sổ | 11 · 1 | 11 · 2 | 1 |
| V6F, chọn cấu hình ở fold trong | 11 · 2 | 11 · 2 | 1 |

Tất cả hàng trong bảng có **0/9** báo dương trên đối chứng không khí. V6A giữ **7/8** cà phê riêng và **4/5** cà phê trên người ở cả hai phép chia. Balanced accuracy nhị phân là **91,7% theo ngày** và **91,0% theo phiên**. Khi bật kiểm lại, V6A chuyển lần lượt 12 và 11 lượt sang chưa chắc. V5 chuyển 10 và 9 lượt. Số dương xác nhận giữ nguyên. Trên 07/11, V6A xác nhận 1, chưa chắc 6 và chấm âm 2 lượt trong nhóm dương. V6F chọn V6A ở 3/7 fold ngày và 12/19 fold phiên. Chọn một cấu hình từ toàn bộ dự đoán giữ riêng ngày trên phần phát triển cho kết quả V6A. Phép nested V6F là ước lượng cho quy trình chọn đó. Phép so tại cùng số FP từ các điểm ngoài fold chỉ dùng để chẩn đoán thứ hạng. Với mức tối đa 1 báo dương theo ngày của V4, V6A giữ 11 TP, V5 đạt 9 TP. [Bảng metric](experiments/v6/03_BENCHMARK_RESULTS.csv) · [Fold, logit và đường so FP](experiments/v6/04_DETAILED_RESULTS.json)

### Kênh và đặc trưng nào có tác dụng

- **Giữ A2, A3 và BME.** Bỏ A2 ở S2 làm báo dương tăng từ 1/2 lên **8/10** theo ngày/phiên. Bỏ A3 hoặc BME làm giảm TP và tăng báo dương so với S0. BME riêng vẫn bắt 11/13 trên archive nhưng báo dương **8/7**, và bắt **0/9** vào 07/11. Giá trị của BME đến từ kết hợp với các kênh analog trong dữ liệu này. Bỏ A0 đồng thời mất các tương tác, nên chênh lệch của S5 phản ánh cả hai thay đổi. Bỏ A1 giảm một báo dương khi giữ phiên, nhưng mất một TP khi giữ ngày. Giữ A1 trong bản ưu tiên recall. [Ablation cảm biến](experiments/v6/05_SENSOR_ABLATION.csv)
- **D2 tại cửa sổ đồng thuận tạo lợi ích rõ nhất.** Chuyển cả hai độ chênh về toàn pha cho **2/3** báo dương, cố định ở W3 cho **2/4**, còn V6A là **1/2**. Bỏ D2 quay về **3/4**. Bỏ D1 cho cùng số đếm với V6A, nhưng thử nghiệm chỉ cho thấy D1 chưa có lợi ích tăng thêm trên archive. Giữ hợp đồng 7 đặc trưng V6A đã được bộ chọn thử. Thêm A2 hai chiều, thêm điểm đồng thuận trực tiếp và cho trễ một cửa sổ đều hòa V6A về số bắt đúng và báo dương. Gộp đáp ứng theo hai cửa sổ làm tăng báo dương. Bỏ toàn bộ peak gây **28/32** báo dương trên nhóm tên người và **5/9** trên không khí ở cả hai phép chia. [Ablation đặc trưng](experiments/v6/06_FEATURE_ABLATION.csv)

### Ca sửa được, ca còn sai và hướng xử lý

| Lượt | Kết quả và dấu hiệu trên raw | Hướng kiểm chứng |
| --- | --- | --- |
| `2c4cf4d2`, `6209dffd` | V5 báo dương, V6A chuyển sang chưa chắc ở hai cách chia. D2 theo ngày lần lượt **2,77** và **7,56**. Logit ngày của `2c4cf4d2` còn sát ngưỡng, **−0,036**. | Xác minh hai nhãn âm quy ước theo điều kiện thu, rồi lặp lại trên cùng người. |
| `fbe083f7` | V4, V5 và V6A đều báo dương. A3 và BME cùng mạnh ở W5, hai độ chênh bằng 0. Dữ liệu phù hợp với cả cách giải thích mùi người chồng lấn và cách giải thích nhãn chưa chính xác. | Thêm cặp người có/không cà phê và blank trước/sau lượt. |
| `71b6fde2` | V6A giữ ca V5 đã khôi phục, trong khi V4 chấm âm. A3 và BME cùng có cửa sổ mạnh nhất ở W6. | Kiểm tra thêm mẫu có đáp ứng muộn ở nhiều ngày. |
| `619aa027`, `a0a71a45` | V6A vẫn bỏ sót cả hai. A3 trung vị chỉ **0,62%** và **0,44%**, BME cùng khoảng **−1,44** điểm log. Ở `a0a71a45`, A3 đạt peak W6 còn BME W1. | Đo lặp ở lượng mẫu thấp có kiểm soát và ghi giờ đặt mẫu để tách đáp ứng yếu khỏi lệch thời điểm. |
| `0500f321`, `b7d8323e` | Cả hai vẫn kết luận âm trong ngày 07/11. BME SNR* lần lượt **3,03** và **3,81**. A3 của `0500f321` gần phẳng, SNR* **0,45**. | Kiểm tra mức phát hiện của hệ thu bằng nhiều liều và blank ghép cặp trước khi thay ngưỡng. |

Ở ngưỡng 0, V6A **không thêm ca sai nào so với V5** trên hai phép chia, và giữ nguyên các ca dương đúng. `265a41c2` vẫn dương nhưng sát ngưỡng, logit **+0,164 theo ngày** và **+0,238 theo phiên**. Cách chia stress giữ hai ngày dương cho **7/9, 9/10 và 3/7**, bằng V5 về recall. Khi chỉ còn một ngày có mẫu dương để học, kết quả 3/7 cho thấy mô hình vẫn phụ thuộc điều kiện thu. Ngày 07/11 có **8/9** mẫu dương trong nhóm yếu theo tiêu chí mô tả `A3 < 2%` hoặc BME giảm dưới 3 điểm log. A3 SNR* trung vị vẫn **7,19**, BME **8,18**, nên phản ứng yếu có thể vượt nền nhưng chưa đủ đặc hiệu cho cà phê. Độ ẩm, nhiệt độ, lượng mẫu và tồn dư cần thí nghiệm có đối chứng để tách nguyên nhân. [Phân tích từng UUID](experiments/v6/07_ERROR_ANALYSIS.txt) · [Danh sách sai và chưa chắc](experiments/v6/08_MISCLASSIFIED_SAMPLES.csv) · [So sánh tín hiệu yếu theo ngày](experiments/v6/09_WEAK_SIGNAL_ANALYSIS.txt)

**Bàn giao.** Model V6A cố định nhận một `raw.csv`. Kiểm kê và chấm offline phủ **189/189 lượt hardware hoàn chỉnh duy nhất**, với 68 bản ghi trùng được gộp. Các lượt ngoài manifest chỉ dùng để kiểm tương thích đầu vào. Để nâng recall trên mẫu yếu, vòng tiếp theo cần giữ ngày mới ngoài cả train lẫn hiệu chuẩn, thu cùng người có/không cà phê ở nhiều liều, và xác nhận điều kiện bằng nhật ký thu. Giữ V4/V5 để đối chiếu trên đúng tập đó. [Manifest](experiments/v6/11_DATA_MANIFEST.json) · [Cách tái lập](experiments/v6/12_REPRODUCE.txt)

Chạy bản sao ngoài repo đã chấm **189/189** lượt ở cả hai chế độ, khớp logit và quyết định của 16 lượt 07/11 và trả đúng exit code 0, 2, 3. Chín test hồi quy đạt, 14 checksum gói khớp. Chạy lại benchmark cho cùng SHA-256 của artifact và JSON chi tiết.
