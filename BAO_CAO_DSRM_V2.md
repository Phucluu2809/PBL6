# RoboNose DSRM V2 · Xác minh người lạ qua nhiều phiên đo

**18/12/2026 · Kết quả thử nghiệm offline · RESEARCH_ONLY_UNCALIBRATED**

**Cập nhật cho kịch bản demo cùng phiên.** Nhánh `match-session` chọn đúng ứng viên 4/4, xác minh đúng 3/4 và trả về chưa chắc chắn cho Phúc. Nhánh này cần thêm mẫu người ngoài bộ đăng ký để đặt ngưỡng. [Phép thử, giới hạn và cách chạy ở mục 8](#8-demo-cùng-phiên).

**Chưa đủ bằng chứng để tự động gán tên hoặc kết luận người lạ.** Khi dùng ngưỡng đã khóa từ tập phát triển với mục tiêu lọt lạ tối đa 5%, D3 + Mahalanobis xác nhận đúng **0/20** tình huống quen khác phiên và gán tên cho **0/200** tình huống lạ. Cả 20 tình huống quen đều bị trả về `UNKNOWN`. Đây là lỗi từ chối người quen nghiêm trọng. Chỉ số tổng hợp OSCR khác phiên tăng từ 0,395 lên 0,478. Kết quả này đủ để giữ nhánh Mahalanobis làm ứng viên kiểm chứng bằng dữ liệu mới.

## 1. Kiến trúc đã triển khai

Mỗi lần đối sánh nhận một query và ba mẫu đăng ký A, B, C, mỗi người một lượt. Đầu vào là bốn thư mục có `metadata.json` và `raw.csv`. Gói dùng thư viện chuẩn Python, chạy offline. Chương trình thu, firmware và web nằm ngoài đường chạy này.

```mermaid
flowchart TD
    A["Query + ba mẫu đăng ký"] --> B["Kiểm tra UUID, raw, pha, nhịp lấy mẫu và cờ hợp lệ"]
    B --> C["D3 / Pre30 → Response720"]
    C --> D["Trừ blank nếu có hồ sơ pilot hợp lệ"]
    D --> E["RMS trên ba cặp → ứng viên đứng đầu"]
    F["68 baseline lịch sử"] --> G["Hiệp phương sai OAS và Cholesky"]
    G --> H["Mahalanobis cho cặp đã chọn"]
    E --> H
    E --> I["Tùy chọn khớp đường cong động học"]
    G --> I
    H --> J["Điểm xác minh và kiểm tra chất lượng"]
    I --> J
    J --> K["Kết quả nghiên cứu KNOWN, UNKNOWN hoặc UNCERTAIN"]
```

### 1.1. Đầu vào và xếp hạng

- Bộ đọc yêu cầu schema dataset v1, trạng thái COMPLETE, UUID khớp giữa metadata và từng dòng raw, đúng 60 dòng BASELINE và 120 dòng EXPOSURE, đường SAMPLE, nhịp 1 Hz với sai số 0,1 giây. Kiểm hash nếu metadata có khai báo. Benchmark kiểm thêm SHA-256 theo manifest cho toàn bộ lượt. Cặp trùng UUID hoặc hash bị từ chối.
- Sáu kênh theo thứ tự A0 TGS2602, A1 MQ3, A2 MQ135, A3 MQ3, log tự nhiên của điện trở khí BME688 và độ ẩm tương đối. D3 trừ trung vị 30 điểm ngay trước EXPOSURE, sau đó chia scale cố định của Response720. Nếu cửa sổ thiếu điều kiện, dùng trung vị 30 điểm cuối BASELINE và ghi lý do.
- Với mỗi cặp, điểm xếp hạng là âm căn trung bình bình phương của hiệu hai tensor 6 × 120. V2 chỉ xác minh ứng viên đứng đầu. Nếu D3 chọn sai, bước xác minh có thể từ chối nhưng không chuyển sang người xếp thứ hai.

### 1.2. Mahalanobis và động học

Với mỗi lượt trong 68 mẫu lịch sử, tính vector sáu chiều bằng trung bình 30 điểm cuối BASELINE trừ trung bình 30 điểm đầu, rồi chia scale cố định theo kênh. Từ 68 vector này, tính hiệp phương sai cực đại hợp lý C và co về ma trận đơn vị theo OAS. Hệ số co đo được là **0,167108**.

```text
Σ = (1 − λ) C + λ tr(C)/6 I = L Lᵀ
d(t) = phản ứng query tại t − phản ứng reference tại t
S_M = −sqrt(Σ_t ||L⁻¹ d(t)||² / 720)
```

Ma trận L được lưu trong [model V2](BAN_GIAO_ROBONOSE_DSRM/models/v2.json). Phương pháp này xét mức dao động chung giữa các kênh ở baseline. Giả thuyết nghiên cứu là hướng biến thiên thường gặp ở nền mang ít bằng chứng về danh tính. Dữ liệu hiện tại chưa xác nhận giả thuyết này cho mọi phiên đo. [Công thức OAS](https://scikit-learn.org/stable/modules/generated/oas-function.html)

Nhánh động học khớp riêng mỗi kênh theo hàm A × (1 − exp(−max(0, t − t₀)/τ)). Các giá trị t₀ là 0, 5, 10, 20, 30 giây và τ là 5, 10, 20, 40, 80 giây. Ước lượng biên độ có dấu bằng bình phương tối thiểu, chọn đường cong có sai số nhỏ nhất. Tính điểm Mahalanobis trên hai đường đã khớp rồi kết hợp với điểm trên tín hiệu gốc bằng âm căn trung bình hai bình phương. Đây là lựa chọn thử nghiệm với trọng số đều, chưa tối ưu theo nhãn. CLI trả thêm MAD, độ dốc nền, diện tích có dấu theo thời gian và tỷ lệ năng lượng được đường cong giải thích. Mốc khởi phát là ước lượng tương đối so với EXPOSURE.

### 1.3. Blank, chất lượng và quyết định

- Với pilot, lấy blank gần nhất đứng trước từng mẫu trong cùng phiên, theo thứ tự slot đã kiểm tra. Đối chiếu UUID, hash, session và thời gian. Trừ từng điểm Response720 của blank trước khi xếp hạng và xác minh. Khi hai mẫu dùng cùng một blank, phần trừ chung triệt tiêu trong hiệu tuyến tính. Hiệu quả cần được đo ở các cặp dùng blank khác nhau. Chưa có mô hình hồi quy bù nhiệt độ hoặc độ ẩm.
- Báo tín hiệu yếu nếu năng lượng đáp ứng trung bình không vượt phương sai nền trung bình sau chuẩn hóa. Đây là quy tắc thăm dò. Nếu một trong bốn lượt yếu, hòa điểm hoặc phải dùng mốc dự phòng, trả `UNCERTAIN`. Dữ liệu vi phạm schema và cờ bắt buộc bị từ chối ngay khi đọc.
- Hai ngưỡng nghiên cứu được chọn trên 123 tình huống lạ của tập phát triển. Sắp giảm dần điểm ngoài gallery, lấy giá trị liền trên điểm đầu tiên vượt ngân sách lỗi để loại cả nhóm đồng điểm. Điểm đạt ngưỡng 5% cho `KNOWN_A/B/C`. Điểm thấp hơn ngưỡng 10% cho `UNKNOWN`. Khoảng giữa cho `UNCERTAIN`. Các tỷ lệ là mục tiêu trên tập phát triển, chưa phải cam kết trên phiên mới.
- CLI xuất `candidate` cho xếp hạng, `research_decision` cho quy tắc thử nghiệm và `decision: null` cho kết luận vận hành. Khi trừ blank, CLI trả `UNCERTAIN` kèm `BLANK_THRESHOLD_UNAVAILABLE` vì chưa có ngưỡng riêng cho nhánh đó. Benchmark pilot có thể ước lượng ngưỡng riêng từ nhóm development rồi chấm holdout.

## 2. Dữ liệu và cách đánh giá

| Nhóm | Tình huống quen | Tình huống lạ | Giới hạn |
|---|---:|---:|---|
| Ước lượng dao động nền | — | — | 68 raw, 18 phiên. Tách UUID và hash khỏi tập đánh giá |
| Phát triển | 39 | 123 | 9 raw quen, mỗi raw có thể xuất hiện với nhiều bộ đăng ký |
| Demo hồi cứu | 4 | 7 | 7 lượt lạ đều của Huy, thu trước lúc khóa bộ đăng ký |
| Khác phiên | 20 | 200 | 2 raw quen của Tài trong cùng một phiên, mỗi raw lặp ở 10 bộ đăng ký |

Tổng cộng có **44 raw đánh giá, 46 episode và 393 tình huống cho mỗi phương pháp**. Demo và nhóm khác phiên dùng chung 11 query với bộ đăng ký khác nhau. Các tình huống dùng lại raw không độc lập. Tập này đã được khảo sát nhiều lần. Các con số mô tả kho cũ và chưa định lượng khả năng tổng quát sang người mới.

Top-1 đếm trường hợp đứng đầu đúng tên. CCR đếm lượt vừa đứng đầu đúng vừa vượt ngưỡng trên tổng số lượt quen. FPIR đếm lượt ngoài bộ đăng ký được chấp nhận dưới bất kỳ tên nào trên tổng số lượt lạ. OSCR là diện tích dưới đường CCR theo FPIR khi quét ngưỡng, đồng điểm được tính nửa trọng số. Báo riêng lỗi người quen bị gán sai tên.

## 3. Kết quả đo được

### 3.1. Xếp hạng và diện tích OSCR trước khi áp dụng quy tắc chất lượng

| Phương pháp | Top-1 demo | Top-1 khác phiên | OSCR phát triển | OSCR demo | OSCR khác phiên |
|---|---:|---:|---:|---:|---:|
| D1 | 4/4 | 9/20 | 0,292 | 0,607 | 0,231 |
| D3 | 2/4 | 11/20 | 0,222 | 0,429 | 0,395 |
| F2 | 4/4 | 12/20 | 0,277 | 0,643 | 0,378 |
| **D3 + Mahalanobis** | 2/4 | 11/20 | 0,186 | 0,500 | **0,478** |
| D3 + Mahalanobis + động học, chưa trừ blank | 2/4 | 11/20 | 0,194 | 0,429 | 0,427 |

Khi bỏ lần lượt từng phiên trong 18 phiên dùng ước lượng hiệp phương sai và giữ scale D3 cố định, OSCR khác phiên của Mahalanobis dao động **0,462–0,510**. Cả 18 lần đều có 0 lượt quen đúng ở ba ngưỡng chuyển từ tập phát triển. Phép kiểm tra này đo độ nhạy với tập ước lượng nền, cùng một tập query được dùng trong mọi lần.

### 3.2. Khóa ngưỡng trước rồi chấm khác phiên

Mỗi ô lần lượt là **quen đúng / quen sai tên / lạ lọt**, với 20 tình huống quen và 200 tình huống lạ. Bảng dùng một ngưỡng điểm mỗi cột, trước quy tắc ba trạng thái.

| Phương pháp | Mục tiêu FPIR 0% | Mục tiêu 5% | Mục tiêu 10% |
|---|---:|---:|---:|
| D1 | 0 / 0 / 0 | 0 / 0 / 0 | 0 / 0 / 0 |
| D3 | 0 / 0 / 0 | 0 / 0 / 10 | 0 / 0 / 10 |
| F2 | 0 / 0 / 0 | 0 / 0 / 0 | 0 / 0 / 10 |
| D3 + Mahalanobis | 0 / 0 / 0 | 0 / 0 / 0 | 0 / 0 / 10 |
| Thêm động học | 0 / 0 / 0 | 0 / 3 / 13 | 0 / 3 / 13 |

Áp đầy đủ quy tắc ba trạng thái của V2 mặc định, **20/20 quen bị kết luận UNKNOWN**, 190/200 lạ bị từ chối và 10/200 lạ nhận UNCERTAIN. Khi thêm động học, 17/20 quen bị kết luận UNKNOWN, 3/20 quen bị gọi sai tên, 13/200 lạ bị gán tên. Nhánh động học hiện chỉ phù hợp để phân tích.

### 3.3. Kiểm tra hồi cứu để giải thích lỗi

Chọn riêng cho từng phương pháp điểm cắt vừa đủ nhận lượt quen đúng có điểm cao nhất **sau khi xem nhãn khác phiên**. Đây là chẩn đoán về độ chồng lấn, không dùng để đặt ngưỡng vận hành.

| Phương pháp | Quen đúng | Quen sai tên | Lạ lọt | Số raw quen đúng khác nhau |
|---|---:|---:|---:|---:|
| D3 | 10/20 | 0/20 | 46/200 | 1 |
| D3 + Mahalanobis | 10/20 | 3/20 | 13/200 | 1 |
| Thêm động học | 10/20 | 7/20 | 35/200 | 1 |

Cả 10 lần đúng đều từ raw Tài `2c98945e`. Ở nhánh Mahalanobis, 10/13 lượt lạ lọt thuộc raw Huy `d938cc62`, ba lượt còn lại là Tài `031ec545` trong các bộ đăng ký thiếu Tài. Khi bộ đăng ký có Tài, cùng raw thứ hai còn bị gọi sai tên ở ba tình huống. Nhãn quen/lạ phụ thuộc thành phần của từng bộ đăng ký.

## 4. Vì sao hệ thống chưa đạt và cách xử lý

| Điểm yếu | Bằng chứng | Hướng xử lý và phép kiểm tra |
|---|---|---|
| Điểm không chuyển được giữa các phiên | Ngưỡng Mahalanobis 5% là −2,81947 và 10% là −2,92314. Cặp quen đúng tốt nhất chỉ đạt −3,00642, còn một cặp sai tên đạt −3,00472 và cặp lạ mạnh nhất đạt −2,90556 | Thu blank có marker và kiểm cùng cấu hình trên hai ngày. So phân bố điểm trước/sau trừ blank, giữ ngưỡng được chọn trước trên nhóm riêng |
| Ứng viên đầu sai | D3 đúng 1/10 bộ đăng ký trên một raw Tài và 10/10 trên raw còn lại | Theo dõi cả lỗi xếp hạng và xác minh. Kiểm lại D1, D3 và F2 trên cùng lượt mới trước khi chọn bộ xếp hạng |
| Chất lượng mốc nền chưa rõ | 43/44 cửa sổ Pre30 nằm hoàn toàn trong WAIT_EXPOSURE, thiếu marker đặt mẫu trên cả 44 lượt. Không có fallback | Ghi `mark sample_placed`, chờ ACK, cố định thời gian tới expose. Đối chiếu Pre30 với cửa sổ trước marker. Chưa đủ cơ sở quy lỗi cho khí tồn dư, độ ẩm hay trễ đường ống |
| Mô hình động học khớp kém ở một số kênh | Trung vị phần năng lượng khớp trên A0/A1/A2/A3/BME/RH lần lượt là 75,8% / 63,4% / **6,5%** / 85,2% / 64,5% / 93,1%. Thêm động học kéo OSCR khác phiên xuống 0,427 | Kiểm đường cong A2, thời điểm đáp ứng và sai số theo phiên. Chỉ đưa thành phần động học vào xác minh khi tăng CCR ở ngưỡng đã khóa mà không tăng lỗi sai tên |
| Quy tắc QC quá nhạy với reference yếu | 4/44 lượt bị gắn cờ yếu. Trên development, Mahalanobis trả UNCERTAIN cho 28/39 quen và 107/123 lạ. Một reference yếu tác động mọi query trong bộ đó | Kiểm QC ngay lúc đăng ký, đo độ lặp với blank, khóa tiêu chí chấp nhận reference trước khi chấm. Báo tỷ lệ phải thu lại và độ phủ |
| Thiếu mẫu độc lập và đối chứng | Chỉ có hai raw quen khác phiên từ một người, chưa tìm thấy blank gắn vai trò xác nhận | Thu pilot có nhóm phát triển và nhóm giữ riêng khác người. Giữ kết quả theo người, ngày, UUID. Mở rộng số người lạ trước khi kết luận về FPIR thấp |

## 5. Kiểm thử phần mềm

| Hạng mục | Kết quả |
|---|---|
| 10 kiểm thử V2 mới | **10/10 đạt**. So D3 trên 11 query demo, hoán vị, trùng mẫu, điểm hòa, tín hiệu yếu, ngưỡng, OAS, đường cong, blank sai phiên/thời gian/hash và luồng pilot mô phỏng |
| Bộ hồi quy liên quan | **48/48 đạt** gồm 10 kiểm thử mới và 38 kiểm thử DSRM, one-shot, audit và verifier cũ |
| Demo D1/D3/F2 | **99/99 điểm cặp khớp**, sai lệch tối đa 2,87 × 10⁻¹⁴ |
| Replay D3 trên 393 tình huống | Cùng ứng viên, sai lệch tối đa 1,50 × 10⁻¹⁵ trên 1.179 điểm cặp |
| Đối chiếu OAS với scikit-learn | Sai khác hệ số co bằng 0, sai số tuyệt đối cực đại của ma trận 8,67 × 10⁻¹⁹ |
| Artifact | Nội dung JSON tái tạo khớp model đóng gói |
| Pilot có blank | Kiểm thử đường đi dữ liệu bằng fixture có UUID, vai trò và phiên giả lập. **Chưa có kết quả vật lý** cho M4, M5, M6 |

Các lệnh chạy hoàn toàn offline. Chưa mở serial, nạp firmware hay bật bơm/van. Phạm vi hồi quy là các module nêu trên.

## 6. Chạy lại

Từ thư mục gốc dự án trên Windows, chạy ví dụ bằng model đã đóng gói. Thêm `--kinetic` để thử nhánh động học.

```powershell
$pkg = 'BAN_GIAO_ROBONOSE_DSRM'
.\.venv\Scripts\python.exe -B "$pkg/run.py" match-v2 --query "$pkg/demo/query_03" --a "$pkg/demo/A" --b "$pkg/demo/B" --c "$pkg/demo/C"
.\.venv\Scripts\python.exe -B "$pkg/run.py" demo
.\.venv\Scripts\python.exe -B -m unittest tests.test_dsrm_v2
.\.venv\Scripts\python.exe -B -m scripts.benchmark_dsrm_v2
```

Ví dụ `query_03` có nhãn C, D3 chọn A và V2 trả UNKNOWN. Đây là một ca bỏ sót người quen. Benchmark cần thư mục `data` cục bộ và các manifest, trace cũ trong `runtime/ensemble/one_shot_open_set`. CLI đóng gói có thể chạy với bốn thư mục mẫu và model đi kèm. Kết quả benchmark nằm trong [metrics.json](runtime/ensemble/one_shot_open_set/dsrm_v2/metrics.json), [scores.json](runtime/ensemble/one_shot_open_set/dsrm_v2/scores.json) và [v2.json tái tạo](runtime/ensemble/one_shot_open_set/dsrm_v2/v2.json). Thư mục kết quả này thuộc danh sách Git bỏ qua.

Bộ hồi quy dùng Python ML đã có trong cấu hình máy để nạp NumPy, PyTorch, SciPy và scikit-learn.

```powershell
$mlPython = (Get-Content -Raw configs/paths.local.json | ConvertFrom-Json).web_model_python
& $mlPython -B -m unittest tests.test_dsrm_v2 tests.test_dsrm_multi_anchor tests.test_dsrm_anchor_components tests.test_one_shot_dsrm tests.test_one_shot_open_set tests.test_one_shot_quality_aware tests.test_one_shot_signal_blocks tests.test_adaptive_candidate_rescue tests.test_multitrial_verification tests.test_primary_gallery_stability tests.test_conditional_radius_rescue
```

## 7. Pilot tiếp theo

Dùng [quy trình pilot hiện có](docs/ROBONOSE_DSRM_PILOT_COLLECTION_PROTOCOL.md). Mỗi nhóm có ba reference ngày đầu, 24 query trong hai ngày và sáu blank, tổng 33 lượt. Hai nhóm độc lập cần **66 lượt**. Dùng lại ba reference ngày 1 cho ngày 2. Kiểm tra danh sách mã người tham gia giữa hai nhóm vì mã khác nhau vẫn có thể chỉ cùng một người. Giữ 60/120/60 giây, cùng vị trí lấy mẫu, đánh dấu đặt mẫu và ghi sai lệch thao tác.

Sau khi có hai file `COLLECTION_VALIDATED`, chạy lệnh dưới đây với đường dẫn tương ứng. Khi đối sánh một query có blank, thêm `--pilot-check <file kiểm tra của nhóm> --data data/hardware` vào `match-v2`.

```powershell
$pilot = 'runtime/ensemble/one_shot_open_set/dsrm_anchor_audit'
.\.venv\Scripts\python.exe -B -m scripts.benchmark_dsrm_v2 --pilot-dev "$pilot/DEV01.collection_check.json" --pilot-holdout "$pilot/HOLD01.collection_check.json"
```

Benchmark pilot đánh giá RMS, Mahalanobis và điểm kết hợp trên tín hiệu gốc lẫn tín hiệu trừ blank. Chọn ngưỡng riêng từng nhánh trên development rồi báo holdout ngày 1 và ngày 2. Ưu tiên CCR khác ngày ở cùng ngân sách lọt lạ, kèm số sai tên, số từ chối nhầm và tỷ lệ UNCERTAIN. Với sáu query lạ mỗi ngày trên một nhóm, một lỗi làm FPIR ngày đó tăng 16,7 điểm phần trăm. Cần nhiều nhóm độc lập hơn để đánh giá mức 5%.

**Mã triển khai** · [Bộ xác minh](BAN_GIAO_ROBONOSE_DSRM/dsrm/v2.py) · [CLI](BAN_GIAO_ROBONOSE_DSRM/run.py) · [Benchmark](scripts/benchmark_dsrm_v2.py) · [Kiểm thử](tests/test_dsrm_v2.py)

## 8. Demo cùng phiên

### 8.1. Chọn mẫu và ngưỡng

Ngày 04/12, A là Dương, B là Phúc và C là Tài. Ba lượt đăng ký bắt đầu lúc 15:44, 15:52 và 16:00. Giữ cả bốn lượt xác minh từ 16:11 đến 16:39 trong cùng phiên. Huy có ba lượt từ 12:24 đến 12:39 và bốn lượt từ 13:00 đến 13:24. Hai phiên Huy đều diễn ra trước khi khóa bộ đăng ký. Chỉ các lượt quen được đo trong phiên đăng ký.

Chế độ mới vẫn dùng một mẫu cho mỗi người A/B/C và một lượt query. Để xác minh, nó còn cần các lượt đối chứng ngoài bộ đăng ký. Mỗi lần chấm, dùng một phiên Huy để tính điểm cao nhất của từng phương pháp trên cả ba reference. Phiên còn lại dùng để thử từ chối người lạ. Không tính các lượt hiệu chuẩn vào mẫu số kiểm tra của chính lượt chạy đó. Quy tắc kết hợp và kiểm tra theo thời gian được thiết kế sau khi đã xem các ca này. Đây là kết quả hồi cứu, cần một phiên độc lập để xác định hiệu quả trên dữ liệu mới.

1. F2 chọn ứng viên duy nhất. D1 và Mahalanobis trên Pre30 đều kiểm tra chính người đó. Nếu thiếu đối chứng, tín hiệu yếu, mốc nền dự phòng hoặc F2 hòa điểm, hệ thống trả `UNCERTAIN`.
2. Chấp nhận sơ bộ nếu D1 cũng chọn ứng viên F2 và cả hai điểm vượt ngưỡng riêng, hoặc Mahalanobis chọn cùng người và vượt ngưỡng của nó. Dùng phép so sánh lớn hơn nghiêm ngặt. Với phiên hiệu chuẩn đầu, ngưỡng F2, D1, Mahalanobis lần lượt là −0,218250, −0,280241 và −3,692611.
3. Chia 120 giây EXPOSURE thành bốn đoạn 30 giây. Một lần chấp nhận sơ bộ chỉ được giữ khi F2 và D1 cùng chọn ứng viên đó trong ít nhất ba đoạn. Nếu thiếu đa số, trả `UNCERTAIN`. Khi không nhánh nào đủ điểm, trả `UNKNOWN` nếu ba phương pháp chọn cùng ứng viên và `UNCERTAIN` nếu bất đồng.

### 8.2. Kết quả từng lượt

| Lượt | Ứng viên F2 | Số đoạn F2 và D1 cùng chọn ứng viên | Kết luận nghiên cứu ở cả hai chiều |
|---|---|---:|---|
| Dương · query_01 | A | 3/4 | Đúng A, cả hai nhánh xác minh hỗ trợ |
| Phúc · query_02 | B | 3/4 | Chưa chắc chắn. D1 và F2 chọn B nhưng điểm thấp, Mahalanobis chọn C |
| Tài · query_03 | C | 4/4 | Đúng C nhờ F2 và D1 |
| Tài · query_04 | C | 4/4 | Đúng C nhờ Mahalanobis |

| Hiệu chuẩn | Huy dùng để chấm | Từ chối đúng | Chưa chắc chắn | Gán nhầm tên |
|---|---|---:|---:|---:|
| query_05–07 | query_08–11 | 4/4 | 0/4 | 0/4 |
| query_08–11 | query_05–07 | 1/3 | 2/3 | 0/3 |

Hai chiều dùng lại bốn query quen. Với Huy, mỗi lượt được chấm một lần ngoài phiên hiệu chuẩn, tổng cộng 5/7 bị từ chối và 2/7 chưa chắc chắn. Trước khi thêm kiểm tra bốn đoạn, query_06 bị nhận thành Tài ở chiều đảo. Chỉ 2/4 đoạn cùng ủng hộ Tài nên lượt này chuyển thành chưa chắc chắn. Query_07 có bất đồng giữa các phương pháp. Cả bảy lượt thuộc một người. Trên query_04, điểm Mahalanobis −3,66589 chỉ cao hơn ngưỡng phiên đầu khoảng 0,02672.

**Kiểm tra thêm trên người khác.** Dùng lại cùng bộ A/B/C và 21 UUID query duy nhất của nhóm development trước ngày 04/12 có nhãn ngoài bộ đăng ký (Toàn, Châu, Sơn, Tuấn và Anh). Đối chiếu raw theo hash ở manifest cũ. Khi hiệu chuẩn bằng query_05–07, hệ thống từ chối 7 lượt, chưa chắc chắn 10 lượt và gán nhầm tên 4 lượt. Khi hiệu chuẩn bằng query_08–11, các con số lần lượt là 7, 9 và 5. Phép thử khác ngày này phản ánh giới hạn khi chỉ dùng Huy để ước lượng ngưỡng. Không dùng danh tính, tên thư mục hay ngày đo làm đầu vào quyết định.

### 8.3. Cách chạy và kiểm thử

```powershell
$pkg = 'BAN_GIAO_ROBONOSE_DSRM'
.\.venv\Scripts\python.exe -B "$pkg/run.py" demo-session
.\.venv\Scripts\python.exe -B "$pkg/run.py" match-session --query "$pkg/demo/query_04" --a "$pkg/demo/A" --b "$pkg/demo/B" --c "$pkg/demo/C" --outside "$pkg/demo/query_05" "$pkg/demo/query_06" "$pkg/demo/query_07"
.\.venv\Scripts\python.exe -B -m unittest tests.test_dsrm_session_match tests.test_dsrm_v2
```

Khi dùng mẫu khác, thay các đường dẫn bằng thư mục lượt đo tương ứng. Chỉ truyền vào `--outside` các mẫu đã biết thuộc người ngoài bộ đăng ký và tách khỏi query. Nếu bỏ tham số này, CLI vẫn xếp hạng và trả `UNCERTAIN`. Trường `research_decision` ghi kết luận thử nghiệm, `decision` vẫn để trống. CLI chặn dùng lại cùng UUID hoặc hash. Người vận hành chịu trách nhiệm xác nhận ba người đăng ký khác nhau và vai trò thật của các mẫu đối chứng.

Bộ kiểm thử hiện đạt **54/54** gồm 6 kiểm thử mới và 48 kiểm thử ở mục 5. Riêng 16 kiểm thử V2 và cùng phiên chạy được bằng Python trong workspace. Demo gốc vẫn khớp 99/99 điểm. [Mã đối sánh cùng phiên](BAN_GIAO_ROBONOSE_DSRM/dsrm/session_match.py) · [Kiểm thử](tests/test_dsrm_session_match.py)
