# RoboNose — Kiến trúc One-shot Open-set Identification

> Thiết kế kỹ thuật và báo cáo thử nghiệm offline. Mục 15 ghi kết quả nền, mục 16 kiểm tra từng kênh, mục 17 kiểm tra diễn biến exposure và chốt cách xử lý.

## 1. Bài toán thực tế cần giải quyết

Quy trình sử dụng RoboNose được xác định lại như sau:

1. Đo một mẫu mùi của mỗi người trong ba người đăng ký, gán lần lượt lớp A, B, C.
2. Lưu ba mẫu tham chiếu (reference), mỗi danh tính đúng một mẫu. Đây là gallery 3-way 1-shot, không phải bộ train lại classifier ba lớp.
3. Một người bất kỳ đến đo một lượt mới. Hệ thống đối sánh với A/B/C.
4. Nếu đủ bằng chứng thuộc một người đã đăng ký, hiện A, B hoặc C. Nếu không đủ khớp với toàn gallery, hiện người lạ dự đoán. Nếu chất lượng đo không đạt hoặc các danh tính mâu thuẫn, không gán tên; có thể hiện chưa chắc chắn/đo lại.
5. Khi thay ba người đăng ký, chỉ thay reference và mapping lớp. Không train lại encoder hoặc tự học ngưỡng từ query đang nhận diện.

Giả định vận hành của tài liệu là đúng 3 danh tính × 1 raw trial đăng ký mỗi danh tính, ưu tiên 1 raw trial truy vấn mỗi lần. Đăng ký nhiều phiên và đo lại là biến thể nghiên cứu riêng, không được biến thành điều kiện bắt buộc của bản one-shot.

```mermaid
flowchart LR
    A[Mẫu đăng ký A] --> G[Gallery 3 x 1]
    B[Mẫu đăng ký B] --> G
    C[Mẫu đăng ký C] --> G
    Q[Một lượt đo mới] --> V[One-shot open-set identification]
    G --> V
    V -->|Khớp đủ bằng chứng| K[Lớp A B hoặc C]
    V -->|Không đủ khớp toàn kho| U[Người lạ dự đoán]
    V -->|Mâu thuẫn hoặc QC lỗi| X[Chưa chắc chắn hoặc đo lại]
```

Không đồng nhất 'người lạ dự đoán' với ground truth người lạ: người quen khác phiên cũng có thể không khớp. Nếu giao diện buộc có đúng bốn lựa chọn A/B/C/Người lạ, có thể ánh xạ NO_NAME hợp lệ thành nhãn Người lạ trên giao diện, nhưng nội bộ và benchmark vẫn giữ UNKNOWN, UNCERTAIN, INVALID, UNCALIBRATED riêng. Không hiển thị tên Top-1 như kết quả đã xác minh.

## 2. Bối cảnh và kết quả đã có

Các số dưới đây là kết quả khảo sát trên giao thức tháng 12 cũ, KHÔNG phải kết quả của gallery 3 × 1 mới.

| Phương pháp | Quen đúng · lạ bị gán tên · quen sai tên (11 cặp khác phiên, gallery gốc) |
|---|---:|
| V4 + capped + margin (B0) | 3 · 0 · 0 |
| Fixed Z + BME + Radius + Margin | 4 · 1 · 0 |
| Fixed + Radius + Soft-min beta=3 | 3 · 0 · 0 |
| V4 + BME Rescue (R1), không L/H | 4 · 0 · 0 |
| R1 + Gallery Stability | 4 · 0 · 0 |
| R1 + Conditional Radius có hiệu chuẩn | 4 · 0 · 0 |
| R1 + bỏ riêng margin Radius (chẩn đoán) | 5 · 0 · 0; có lỗi Huy ngoài gallery ở stress test |

- R1: V4 capped là primary; nếu reject hợp lệ, Fixed + BME thực sự đổi danh tính và ứng viên mới khác primary thì chấm cùng ứng viên bằng capped, radius, F36 bỏ A1; chỉ nhận nếu cả ba pass. R1 cứu Tài `711de148`. `72e8f501` chỉ trượt radius margin nhưng chưa có cohort hợp lệ để hiệu chuẩn dung sai.
- Gallery Stability bằng cách bỏ từng reference giảm 7/88 xuống 6/88 quyết định gán tên người lạ trong tám gallery thu gọn, giữ 20/88 lượt quen đúng. 88 là các tình huống tái sử dụng raw trial, không phải 88 lượt độc lập. Ca sai `1c4ca369` vẫn ổn định 100% khi bỏ reference. Các lỗi primary không được sửa bởi rescue sau reject.
- V4 chọn đúng 6/11, xác nhận đúng 3/11; oracle capped chỉ đạt 5/11 trên protocol cũ. Có cả lỗi xếp hạng và lỗi verifier.
- MAD, PCA, Triplet đường chéo, GMD, soft-min tuning, logistic trên Top-1 và các gate cũ chưa cải thiện đồng thời khả năng nhận đúng và loại người lạ. MAD trên V4 làm Top-1 6/11 → 1/11; PCA metric F36 6/11 → 3/11; Triplet F36 6/11 → 2/11. Không coi model phức tạp hơn tự động tốt hơn.
- Kho 201 metadata trial đã rà chưa có attempt_id nối hai lượt đo. Multi-trial mới có benchmark logic, chưa có kết quả thực nghiệm hai lượt.
- 11 cặp cũ đã được dùng nhiều vòng hình thành giả thuyết. Không dùng làm tập test cuối độc lập hoặc đặt ngưỡng từ UUID cụ thể.

Nguồn ngữ cảnh: `ROBONOSE_ADAPTIVE_CANDIDATE_RESCUE_ARCHITECTURE.md` mục 17–19, `ROBONOSE_CROSS_SESSION_IMPROVEMENT_TASK.md` mục 11–13, `ROBONOSE_METRIC_LEARNING_REPORT.md`, các báo cáo open-set/membership/soft-min/selective trước. Các file local có thể khác hậu tố upload. Đối chiếu code và trace thật trước khi tái lập; tài liệu không khẳng định đã chạy lại repo.

## 3. Những thành phần giữ nguyên và cần thay đổi

| Thành phần | Quyết định trong one-shot |
|---|---|
| Raw input | 6 kênh A0–A3, BME gas, RH; baseline 60 điểm, exposure 120 điểm ở 1 Hz theo pipeline hiện tại |
| QC | Giữ kiểm tra phase, sensor status, coverage, timing, domain log, đơn vị và tương thích artifact |
| Preprocessing C0 | Giữ nguyên riêng từng front V3/V4/F36; không ép chung normalization |
| Encoder V3 | ResCNN64 64D, đóng băng |
| Encoder V4 | 3 nhánh embedding 64D cùng backbone, ghép có trọng số 60/20/20 thành 192D; giữ đúng artifact |
| Features36 | 6 đặc trưng/kênh × 6 kênh; giữ extractor và scaler hiện tại |
| Fixed Z / Gallery Z / BME | Giữ logic cũ để benchmark; phân biệt điểm gốc với promotion chỉ dùng xếp hạng |
| Radius riêng người | Không thể ước lượng within-person radius từ 1 reference; chỉ dùng fallback pooled radius fit từ archive nếu hợp lệ |
| Gallery Stability | Không dùng làm verifier chính: bỏ reference duy nhất sẽ xóa cả danh tính; bỏ người cạnh tranh chỉ kiểm tra độ nhạy với distractor |
| Multi-reference / prototype | Không phù hợp với bản 1-shot |
| Calibration | Làm mới cho đúng 3-way 1-shot và loại phiên dự kiến sử dụng |
| Web | Chưa đổi mặc định; tách adapter thử nghiệm và artifact offline |

Các checkpoint, scaler, bridge, cap, trọng số ensemble và công thức BME phải lấy từ code/artifact thật, không hardcode các số đã làm tròn trong báo cáo. V3/V4 chia sẻ backbone, các distance F36/capped/noA1 liên quan chặt chẽ; không coi các nguồn này là các quan sát độc lập.

## 4. Giao thức đánh giá mới: Episodic 3-way 1-shot

### 4.1. Định nghĩa episode

Mỗi episode có gallery cố định `G = {A:rA, B:rB, C:rC}`, ba identity khác nhau, mỗi reference là một trial hợp lệ. Mapping A/B/C chỉ có ý nghĩa trong episode đó. Cùng gallery được dùng cho mọi query của episode, không thay theo nhãn query.

- Known query: một lượt khác của một trong ba người A/B/C, không trùng UUID/raw hash với reference.
- Gallery-unknown query: người có identity ngoài cả ba danh tính đã đăng ký; query có thể thuộc người từng xuất hiện trong train cũ, cần báo riêng.
- Unseen unknown query: người ngoài gallery và chưa xuất hiện ở bất kỳ dữ liệu huấn luyện/hiệu chỉnh/chọn mô hình nào (bao gồm backbone). Chỉ gọi unseen khi kiểm chứng manifest được.
- Không dùng không khí, cà phê, thiếu nhãn hoặc raw không hợp lệ làm đại diện người lạ thật. Các nhóm đó là bài QC/OOD khác.

Không áp dụng cách remove-identity làm gallery từ 3 xuống 2 rồi so trực tiếp với 3-way known. Unknown chính phải được chấm với gallery vẫn đúng 3 người × 1 mẫu. Có thể tạo episode đối chứng thay người đăng ký bằng một distractor khác để giữ 3-way, nhưng đó là gallery khác và phải ghi rõ.

### 4.2. Same-session và cross-session

| Giao thức | Quy tắc |
|---|---|
| Same-session | Enrollment và query cùng phiên, khác trial; ưu tiên reference đo trước query |
| Cross-session | Enrollment từ phiên khác, ưu tiên khác ngày và có trước query; không dùng reference của phiên query |
| Chronological replay | Gallery được khóa tại thời điểm đăng ký, mọi query đến sau thời điểm đó; gần nhất với demo thực |
| Unseen-identity | Cả người đăng ký mới và nhóm người lạ test độc lập với dữ liệu fit của model |

Nếu dữ liệu lịch sử chỉ hỗ trợ leave-day/session-out không đảm bảo thứ tự thời gian, báo riêng đó là retrospective benchmark, không gọi là chronological replay. Nếu thiếu episode hợp lệ thì báo thiếu dữ liệu, không nới protocol ngầm. Tách same-session và cross-session khi báo cáo; nếu triển khai dùng chung một ngưỡng thì phải kiểm chứng một ngưỡng chung, không dùng nhãn phiên oracle để chọn ngưỡng lúc chạy.

### 4.3. Tạo manifest, hạn chế leakage

```mermaid
flowchart TD
    D[Raw và metadata] --> S[Chia theo identity và phiên trước]
    S --> F[Fit model hoặc thống kê]
    S --> C[Calibration episodes 3 x 1]
    S --> T[Independent test episodes 3 x 1]
    F --> M[Khóa feature và model]
    M --> C
    C --> A[Chọn ngưỡng toàn hệ thống]
    A --> E[Khóa policy]
    T --> V[Đánh giá]
    E --> V
```

- Kiểm kê tất cả trial hợp lệ và số người, phiên, ngày, UUID/raw hash. Đối chiếu checkpoint train manifest; nếu backbone đã thấy identity test thì chỉ gọi là đánh giá trên identity đã thấy, dù head mới chưa thấy.
- Với fit model mới và mục tiêu unseen identity: nhóm người fit, calibration, test không giao nhau; chia nhóm trước khi sinh pairs/episodes. Với known identity đã thấy, dùng giao thức giữ riêng phiên/trial để nghiên cứu khác phiên; báo rõ giới hạn. Không chia random từng pair.
- Trong một episode, reference và query phải khác raw trial; không dùng query của test làm reference của calibration hoặc fit. Reference hợp lệ của test chỉ dùng enrollment/inference.
- Tạo gallery bằng quy tắc cố định trước, không chọn reference theo kết quả test. Có thể enumerate tổ hợp nhỏ, hoặc dùng seed cố định và giới hạn số episode cân bằng người/phiên khi tổ hợp quá lớn. Ghi rõ episode không đủ cả known và unknown, số lượt bị loại và lý do.
- Mọi model dùng cùng manifest, same gallery, same query, same splits. Không thay tập khó cho riêng một model. Các query xuất hiện ở nhiều episode là các tình huống tương quan; báo thêm số raw trial, người, phiên độc lập, không xem tổng episode/query là cỡ mẫu độc lập.

## 5. Benchmark lại trước khi học model mới

Mục đích là xác định model nào mạnh nhất trong điều kiện 3 × 1, không mặc định V4 sẽ đứng đầu vì gallery cũ.

| ID | Selector / metric | Cách xác minh |
|---|---|---|
| B0 | V3 cosine | Absolute + margin |
| B1 | V4 cosine | Absolute + margin |
| B2 | Features36 negative Euclid | Absolute + margin |
| B3 | Gallery Z + BME | Raw evidence verifier cũ tương thích 1-shot |
| B4 | Fixed Z + BME | Raw evidence verifier cũ tương thích 1-shot |
| B5 | V4 | Capped + margin |
| B6 | Fixed Z + BME | Pooled Radius + Margin; Soft-min là đối chứng nếu cần |
| B7 | R1 | V4 capped → BME đổi identity → ba verifier, với pooled radius |

Đầu tiên đo forced Top-1 accuracy cho known. Forced Top-1 luôn gán tên cho unknown, chỉ dùng làm mốc ranking. Sau đó hiệu chuẩn open-set theo 3-way. Gallery Z chỉ có ba điểm nên phải kiểm tra độ nhạy và zero-variance fallback; không xem z-score theo gallery là xác suất cùng người. BME promotion phải thực sự hoạt động theo code hiện tại với 3 reference; nếu không đủ điều kiện thì giữ fallback đã định nghĩa. R1 không được tuyên bố tương đương kết quả 4 · 0 · 0 cũ khi đổi radius/gallery.

Audit lỗi: đúng ứng viên + pass, đúng ứng viên + reject, sai ứng viên + reject, sai ứng viên + accept. Chạy oracle verifier với danh tính thật chỉ offline, báo Top-1 và oracle để định vị lỗi. Với unknown báo ứng viên bị gán nhầm và nguồn evidence. Giữ nguyên cả các trường hợp thiếu ngưỡng và fallback trong mẫu số phù hợp.

## 6. Kiến trúc mới: Verify All, Then Identify

Kiến trúc cũ chọn tên trước rồi mới xác minh. Khi selector chọn sai, verifier không thể cứu nếu không mở rescue. Kiến trúc mới chấm cả ba cặp query–reference bằng một hàm evidence chung, rồi xếp hạng và quyết định một lần.

```mermaid
flowchart TD
    Q[Query raw] --> QC{QC hợp lệ?}
    QC -->|Không| X[INVALID không gán tên]
    QC -->|Có| P[C0 và encoder đóng băng]
    G[Gallery 3 x 1 đã lưu feature] --> A[Pair score q A]
    G --> B[Pair score q B]
    G --> C[Pair score q C]
    P --> A
    P --> B
    P --> C
    A --> S[Vector điểm sA sB sC]
    B --> S
    C --> S
    S --> R[Top-1 và signed margin]
    R --> D{Absolute và margin cùng đạt?}
    D -->|Có| K[KNOWN A B hoặc C]
    D -->|Không có điểm đủ mạnh| U[NO_MATCH]
    D -->|Khớp mạnh nhưng mâu thuẫn| N[UNCERTAIN]
```

Khác Top-K rescue cũ: không lần lượt thử tên đến khi pass. Mọi người được chấm trên cùng một metric, cùng gallery, ngưỡng và quy tắc chung. Chỉ xác nhận người có điểm cao nhất và vượt điều kiện. Nếu top-1 fail không tìm người thứ hai để gán tên. Xét ba người vẫn có nguy cơ multiple comparisons, nên calibration phải theo max toàn gallery và quyết định cuối chứ không chỉ theo từng pair.

### 6.1. Verify All không học (ưu tiên trước)

Với `q` và `r_i`, tạo raw pair score từ những metric hiện tại:

```text
v3_i    = cosine(e3_q, e3_i)
v4_i    = cosine(e4_q, e4_i)
f36_i   = -euclidean(f36_q, f36_i)
cap_i   = old_capped_pair_score(q, r_i)   # giữ công thức thật
noa1_i  = old_noA1_pair_score(q, r_i)
```

Mọi score thống nhất chiều càng cao càng khớp. Thử một metric đơn, Fixed Z raw chưa promote, hoặc fusion hai nhóm CNN/F36 với scale fit ngoài test. Nếu thử soft-min, dùng cấu hình cố định đã có làm đối chứng, không sweep beta rộng. Các điểm phụ thuộc gallery như signed margin chỉ tính sau khi đã chấm cả ba. Bản đầu chỉ thay cách xếp hạng theo verifier, giữ các feature cũ. So sánh trực tiếp với capped làm selector (thay vì V4 selector rồi capped verifier) để đo đóng góp thực tế.

Công thức fusion minh họa:

```text
z_j(q,r) = (s_j(q,r) - mu_j) / max(scale_j, eps)
s_i = f(z_v3_i, z_v4_i, z_f36_i, ...)  # f cố định hoặc fit trên archive
```

Dùng `mu_j`, `scale_j` từ fit hợp lệ. Không lấy mean/std của ba ứng viên làm bằng chứng tuyệt đối. Trọng số Fixed Z hiện hữu là baseline, không tự tối ưu trên 11 lượt. Capped/noA1 dùng cùng F36 nên không cộng như nguồn độc lập. So từng ablation nhỏ và chọn variant bằng inner validation trước khi calibration cuối.

## 7. Pair Verification Model — nếu metric cố định còn hạn chế

Model học câu hỏi: **Hai raw trial này có thuộc cùng một người không?** Không học phân loại A/B/C hay tên thật của từng người. Model có thể áp dụng lên reference mới mà không train lại theo enrollment.

```mermaid
flowchart LR
    Q[Query] --> E1[C0 và frozen encoder]
    R[Reference] --> E2[C0 và frozen encoder]
    E1 --> F[Pair features]
    E2 --> F
    F --> L[Logistic L2 hoặc metric cố định]
    L --> S[Same-person evidence score]
```

### 7.1. Đầu vào và ablation

| Nhóm | Feature gợi ý |
|---|---|
| F0 | Cosine V3, cosine V4, negative Euclidean F36 |
| F1 | F0 + capped score, noA1 score (kiểm tra trùng lặp) |
| F2 | F0 hoặc F1 + sáu khoảng cách kênh từ F36 |
| F3 | Thêm chênh baseline/noise/shape có căn cứ qua inner validation, nếu đủ dữ liệu |

Với F36 chuẩn hóa, `d_c = sqrt(sum_k (f_q[c,k] - f_r[c,k])^2)`, 6 kênh × 6 đặc trưng. Có thể dùng thêm chênh lệch baseline dưới dạng trị tuyệt đối; không đưa ID, ngày, UUID, nhãn phiên, tên người hoặc thông tin có thể làm model học đường tắt. Feature bất đối xứng chỉ dùng nếu có lý do theo vai trò query/reference và được đánh giá đúng chiều. Mọi scaler fit trên tập fit, không fit theo gallery test. Ưu tiên feature đối xứng nếu hai vai trò tương đương.

### 7.2. Dữ liệu học

- Positive: hai trial cùng người, khác UUID/hash; ưu tiên khác phiên/ngày cho khả năng tổng quát hóa. Same-session có thể là nhóm bổ sung có trọng số riêng.
- Negative: hai trial khác người, gồm cả cặp dễ và hard negative có similarity cao theo model đóng băng. Hard negative chỉ mining trong fit; không chọn dựa vào những ca test tháng 12.
- Cân bằng identity/phiên và trial; không để người có nhiều lượt chi phối hàng trăm cặp. Ghi số người/phiên/raw trial thực, không chỉ số pairs.
- Tách split trước khi sinh pair. Không dùng cùng trial trong hai split. Kiểm tra identity overlap với backbone train, scaler train, fit head và calibration.
- Khi model chỉ có ít identity, positive/negative nghèo nàn hoặc không có inner split đáng tin, giữ metric cố định; không fit MLP chỉ để tăng số tham số.

### 7.3. Model đầu tiên

Logistic Regression L2 trên vector pair features (đã chuẩn hóa), score `s(q,r) = w^T x(q,r) + b` là logit. Đây là điểm evidence, không phải xác suất cùng người đã hiệu chuẩn trong gallery thực. Chọn regularization bằng inner grouped validation, dùng một grid nhỏ cố định trước nếu đủ dữ liệu. So sánh với frozen pair metrics bằng cùng episode. Không nhân xác suất ba nhánh hoặc tự diễn giải sigmoid thành confidence 90%.

Khác Logistic Top-1 đã thử: không học từ ứng viên duy nhất, không dùng margin/capped max của gallery làm feature chính, không lệ thuộc class A/B/C. Tuy nhiên cần rà benchmark learned ensemble, Siamese/Triplet và pair-level verifier trước đây; nếu đã có model tương đương, tái sử dụng và đối chiếu trên protocol 3 × 1 thay vì train lại cùng ý tưởng với tên mới.

MLP nhỏ, Siamese/Contrastive hoặc metric learning sâu chỉ xem xét nếu dữ liệu người/phiên độc lập mới cho thấy pair representation hiện tại chưa đủ và logistic có giới hạn rõ. Không retrain backbone ở vòng đầu.

## 8. Quy tắc open-set cuối cùng

Với `s_A, s_B, s_C` trên cùng thang đo:

```text
p = argmax_i s_i
A = s_p
M = s_p - max_{i != p} s_i
accept = valid_evidence AND unique_top1 AND A >= t_abs AND M >= t_margin
```

Điểm tuyệt đối trả lời 'có đủ khớp với một người đăng ký hay không'; margin trả lời 'người đó có nổi bật so với hai người còn lại hay không'. Không thể dùng margin đơn lẻ vì một người lạ vẫn có thể thắng tương đối trong gallery. Điểm cao + margin cao cũng chưa đảm bảo đúng; phải đo FPIR.

```python
def identify(query, gallery, artifact):
    if not qc_ok(query):
        return no_name('INVALID')
    if not exactly_three_distinct_identities_one_valid_ref_each(gallery):
        return no_name('INVALID_GALLERY')
    if not compatible_calibration(artifact, gallery):
        return no_name('UNCALIBRATED')
    q = extract_frozen_features(query)
    scores = {i: pair_score(q, ref.features, artifact)
              for i, ref in gallery.items()}
    if not all_finite(scores):
        return no_name('UNCERTAIN')
    p, second = top_two_distinct_identities(scores)
    a, m = scores[p], scores[p] - scores[second]
    if a >= artifact.t_abs and m >= artifact.t_margin and unique_top1(scores):
        return known(p)
    if a < artifact.t_abs:
        return no_name('NO_MATCH')
    return no_name('UNCERTAIN')
```

Pseudocode là contract đề xuất, không phải code đã chạy. Ngưỡng tuyệt đối thấp biểu thị không đủ evidence, không khẳng định chắc chắn người đo là người lạ. Tie/missing evidence không tự động nhận người đầu tiên. Ngưỡng chỉ hợp lệ với version model, score, preprocessing và gallery protocol phù hợp.

## 9. Hiệu chuẩn toàn quyết định, không chỉ phân loại pair

Fit model và scale từ archive/inner fit. Khóa trước khi chạy calibration episodes. Quét cặp ngưỡng absolute/margin từ các điểm quan sát được trên calibration, gồm biên reject-all. Chọn policy tối đa số known nhận đúng dưới FPIR mục tiêu và giới hạn known wrong đã khai báo; ưu tiên ít false accept và policy đơn giản khi hòa. Chỉ chọn trên calibration; không quét theo test. Nếu không có cả known và unknown phù hợp hoặc không có policy hữu ích, báo unavailable/uncalibrated, không công bố reject-all là model thành công.

Có thể dùng target 0/10/25/50% để so với nghiên cứu cũ, nhưng đó không phải mức lỗi chấp nhận cho ứng dụng thực tế. Chọn mục tiêu vận hành trước khi mở test cuối. Dùng calibration trên 3 × 1 episodes, không lấy ngưỡng gallery gốc, không tự chọn threshold cho từng người A/B/C từ một reference. Nếu cần calibration cùng phiên và khác phiên riêng, chỉ sử dụng khi chế độ được biết hợp lệ tại inference; báo thêm kết quả ngưỡng chung.

```text
TPIR = known_correct / N_known
FPIR = unknown_assigned_any_name / N_unknown
FNIR = 1 - TPIR
known_wrong_rate = known_wrong_name / N_known
known_no_name_rate = known_not_assigned / N_known
```

Báo Top-1, oracle, counts TPIR/FPIR, wrong-name, no-name, QC invalid, uncalibrated, per-person/per-session, latency. Báo theo same-session, cross-session, gallery-unknown đã thấy và unseen unknown. Báo cả micro trên query–episode và macro cân bằng người/phiên/episode; độ bất định phải tính đến raw trial lặp. 0/11 hoặc 0 lỗi trên nhiều episode tái sử dụng cùng query không chứng minh FPIR thực tế bằng 0.

## 10. Hai ngưỡng và đo lại — chỉ sau khi có baseline mới

Nếu Verify All có evidence phân biệt tốt, có thể thiết kế vùng thấp/vùng nhạy cảm/vùng cao. LOW cần điểm tuyệt đối toàn gallery thấp đã hiệu chuẩn; HIGH cần đủ absolute và margin, không bỏ verifier chỉ vì cosine cao. Nếu chưa kiểm chứng HIGH thì tắt. Vùng giữa có thể trả UNCERTAIN hoặc yêu cầu đo lại.

Multi-trial là chế độ riêng: lưu attempt_id, trial_index, UUID/hash, recovery từ tín hiệu, gallery/model version. Đo thật hai lượt sau phục hồi, cùng gallery; so M0 single-trial, M1 hai lượt cùng pass, M2 fusion điểm cùng identity với sàn evidence mỗi lượt, M3 retry có chọn lọc. Không ghép hai trial tùy ý để mô phỏng đo lại thực tế. Chấm theo attempt, kể cả người lạ lọt lượt đầu; không giả định hai lượt độc lập. Bản chuẩn demo vẫn phải được báo cáo riêng với đúng một lượt đo.

## 11. Thu dữ liệu bổ sung đúng quy trình

Một phiên thử thật: chọn ba người A/B/C, thu đúng một reference/người, khóa gallery, sau đó đo các lượt mới của A/B/C và những người khác chưa đăng ký. Xen kẽ thứ tự known/unknown để giảm confound theo thời gian, ghi trạng thái cảm biến và recovery. Lặp lại ở phiên mới, giữ gallery cũ cho cross-session; tạo gallery mới cho episode khác nhưng không chọn theo kết quả. Thu dữ liệu có đồng ý tham gia, mã hóa ID, không tự thêm query vào gallery.

Pilot nên có nhiều tổ hợp ba người, nhiều danh tính lạ độc lập và lượt người quen khác phiên. Số người/phiên cần xác định theo mục tiêu lỗi và độ tin cậy; không có con số nhỏ nào bảo đảm an toàn. Có thể thu nhiều trial để đánh giá, nhưng trong mỗi episode chỉ được sử dụng một reference/người. Nhóm người lạ dùng development/calibration và test cuối phải tách identity. Nếu chưa có unseen identity do checkpoint cũ đã học hết người hiện có, cần thu người mới trước khi kết luận generalization.

## 12. Trình tự phát triển kiến trúc

| Giai đoạn | Nội dung và quyết định |
|---|---|
| P0 | Kiểm kê raw, split, tạo manifest episodes 3 × 1; ghi số episode hợp lệ và các giới hạn |
| P1 | Replay năm selector + V4 capped + R1 với ngưỡng mới phù hợp 1-shot; xác định baseline mạnh |
| P2 | Audit ranking, oracle, genuine vs hard impostor; phân biệt thiếu absolute và thiếu margin |
| P3 | Verify All bằng metric đóng băng, nhất là capped trực tiếp và Fixed Z raw; hiệu chuẩn theo quyết định cuối |
| P4 | Pair Logistic L2 nếu có đủ dữ liệu và lợi ích ngoài fold; ablation F0–F3 |
| P5 | Chọn cấu hình đơn giản nhất có TPIR tốt tại cùng hoặc thấp hơn FPIR, wrong-name không tăng |
| P6 | Khóa model/ngưỡng, kiểm chứng trên người/phiên độc lập đúng quy trình demo |
| P7 | Chỉ sau đó xem xét hai ngưỡng hoặc multi-trial nếu có lợi ích thực |

Không lấy mục tiêu 5 · 0 · 0 của gallery cũ làm nghiệm thu của one-shot. Mục tiêu mới là cải thiện trên cùng manifest 3 × 1, không thay gallery/split để tăng số đúng. Nếu P3 không tốt hơn P1 hoặc P4 thiếu dữ liệu, giữ baseline mạnh nhất; dừng thêm model. Không dùng test cuối để sửa model rồi gọi kết quả sửa là test độc lập.

## 13. Tổ chức code và artifact (đề xuất)

Tái sử dụng loader, feature extraction và score adapter từ các benchmark hiện có: `scripts/benchmark_open_set_next.py`, `scripts/benchmark_cross_session_two_thresholds.py`, `scripts/benchmark_adaptive_candidate_rescue.py`, `scripts/benchmark_primary_gallery_stability.py`, `scripts/benchmark_multitrial_verification.py` và các benchmark learned ensemble/metric trước. Đường dẫn phải kiểm tra theo checkout thực tế. Không ghi đè artifact cũ.

```text
scripts/benchmark_one_shot_open_set.py
scripts/benchmark_one_shot_pair_verifier.py
tests/test_one_shot_open_set.py
runtime/ensemble/one_shot_open_set/
    dataset_manifest.json
    episode_manifest.json
    split_manifest.json
    baseline_results.csv
    verify_all_results.json
    pair_verifier_results.json
    calibration.json
    diagnostics.json
```

Trace mỗi query: episode_id, gallery hash, ba identity/reference UUID, mapping A/B/C, query UUID/hash, day/session, known/unknown (offline), QC, version model/scaler, raw pair scores theo cả ba identity, top-1, margin, thresholds, route, final status và predicted class. Lưu hash checkpoint, seed và split. Không xuất true identity trong inference.

Kiểm thử: đúng 3 identity × 1 reference; query/reference không trùng; unknown vẫn có đúng 3 người khác; split trước khi sinh pairs; mapping A/B/C đổi không làm đổi kết quả identity; score tie/NaN/missing không accept; không train lại khi enrollment; Verify All chỉ quyết định một lần, không thử người thứ hai; pooled radius fallback; calibration mismatch fail closed; no-name và lỗi QC được đếm đúng; không có ground truth trong inference.

## 14. Chốt thiết kế

**Kiến trúc ưu tiên nghiên cứu: C0 + frozen V3/V4/F36 → đối sánh từng cặp query–reference với ba người → một bảng điểm evidence A/B/C → absolute + margin đã hiệu chuẩn → lớp A/B/C hoặc không gán tên.**

Phải benchmark lại model cũ đúng 3 × 1 trước khi kết luận model mới cần thiết. Verify All bằng metric hiện có là thay đổi đầu tiên ở kiến trúc; pair verifier học là bước có điều kiện. R1 là đối chứng chuyển tiếp chứ không mặc định là kiến trúc tốt nhất. Gallery Stability nhiều reference, radius riêng từng người, PCA/Triplet/MAD và multi-reference không phải trọng tâm của one-shot hiện tại.

## 15. Kết quả triển khai và kiểm thử ngày 16/12/2026

**Chưa có cấu hình đủ tin cậy để nhận diện A/B/C hoặc người lạ trong một lượt đo.** Fixed Z trước BME xếp đúng 4/4 lượt quen cùng phiên, nhưng sau xác minh không nhận đúng lượt nào. Hai verifier bổ sung chặn được lượt Huy từng lọt qua Fixed Z, đồng thời vẫn từ chối cả bốn lượt quen. Benchmark chạy offline và web hiện chưa dùng chính sách này.

### 15.1 Kiến trúc đã chạy

```mermaid
flowchart LR
    R[Ba mẫu đăng ký A B C] --> P[QC và C0 từng mẫu]
    Q[Một lượt đo mới] --> P
    P --> E[V3 V4 và Features36 đóng băng]
    E --> S[Điểm cố định cho ba cặp]
    S --> F[Fixed Z trước BME chọn ứng viên]
    S --> V[Capped hoặc Soft-min chấm cả ba]
    F --> D{Ứng viên đạt absolute và margin?}
    V --> D
    D -->|Đạt| K[A B hoặc C]
    D -->|Thiếu bằng chứng| N[Không gán tên]
```

- **Tiền xử lý.** Loader kiểm tra chất lượng và giữ front C0 theo từng artifact. V3 và V4 cho điểm cosine từ embedding đã đóng băng. Features36 cho điểm Euclid âm trên 36 đặc trưng đã chuẩn hóa. Khi chạy R1, verifier Radius dùng bán kính chung đã fit từ archive tháng 11.
- **Xếp hạng và xác minh.** Với mỗi cặp, Fixed Z tính \(s_i=\sum_j w_j(x_{ij}-\mu_j)/\sigma_j\), lấy trọng số và scaler từ artifact. Hai biến thể mới giữ người đứng đầu của Fixed Z trước BME rồi xác minh bằng capped hoặc Soft-min β = 3. Capped dùng \(-\sqrt{\sum_c\min(d_c^2,\mathrm{cap}_c)}\) trên Features36. Soft-min gộp hai nhóm điểm đã chuẩn hóa từ archive là CNN (trung bình V3/V4) và Features36. Verifier dùng điểm ứng viên và chênh lệch với người cạnh tranh mạnh nhất. Nếu ứng viên trượt, kết quả không gán tên và không thử lần lượt các tên còn lại.
- **Hiệu chuẩn.** Dùng một cặp ngưỡng chung cho mỗi cấu hình, với FPIR hiệu chuẩn ≤ 10%, sai tên người quen bằng 0 và phải xác nhận đúng ít nhất một tình huống quen. R1 được kiểm lại trên quyết định hợp nhất vì dùng nhiều nhánh. Khi không đạt ràng buộc, benchmark trả `UNCALIBRATED`. Hai mô hình Pair Logistic L2 F0/F2 dùng 1.822 cặp khác phiên và khác ngày từ 68 lượt của 9 người trong 18 phiên tháng 11, gồm 145 cặp cùng người. F0 dùng V3/V4/F36, F2 thêm sáu khoảng cách theo kênh. Cả hai trả logit cho từng cặp.

### 15.2 Dữ liệu và kết quả

Loader giữ 44/50 lượt tháng 12. Ngày 1–3/12 có 24 episode hiệu chuẩn hồi cứu, gồm 39 tình huống quen và 123 tình huống lạ trên 24 query riêng. Ngày 4/12 dùng một mẫu đăng ký cho mỗi người **Dương `24c5e36a`, Phúc `48024965`, Tài `09d5a2be`**. Có bốn lượt quen đo sau đăng ký và bảy lượt Huy đo trước khi gallery hoàn tất. Vì vậy cột Huy là hồi cứu. Nhóm khác phiên gồm 20 gallery với 20 tình huống quen và 200 tình huống lạ, từ 11 query riêng. Hai lượt Tài tạo toàn bộ 20 tình huống quen. Các split không dùng chung UUID hoặc raw hash. Bốn phiên có cả lượt hiệu chuẩn và mẫu đăng ký của nhóm test khác phiên. Các số liệu dưới đây là kết quả phát triển, chưa có tập test độc lập hoàn toàn theo phiên và danh tính.

| Cấu hình | Top-1 quen demo /4 | Quen đúng demo /4 | Huy bị gán tên /7 | Khác phiên, quen đúng · lạ bị gán tên · quen sai tên |
| --- | ---: | ---: | ---: | ---: |
| V3 cosine | 1 | 0 | 0 | 0 · 9 · 1 |
| V4 cosine | 3 | — | — | — |
| Features36 | 2 | — | — | — |
| Gallery Z + BME → capped | 4 | 0 | 0 | 0 · 24 · 0 |
| Fixed Z + BME → capped | 4 | 0 | 0 | 0 · 24 · 0 |
| V4 → capped | 3 | 0 | 0 | 0 · 27 · 0 |
| Fixed Z + BME → Radius chung | 4 | 0 | 0 | 0 · 24 · 0 |
| R1 | 3 | 0 | 0 | 0 · 27 · 0 |
| Verify All capped | 2 | — | — | — |
| Verify All bỏ A1 | 2 | — | — | — |
| Verify All Fixed Z trước BME | 4 | 0 | 1 | 0 · 6 · 0 |
| Verify All Soft-min β = 3 | 2 | 0 | 0 | 0 · 0 · 0 |
| **Fixed Z trước BME → capped** | **4** | **0** | **0** | **0 · 24 · 0** |
| **Fixed Z trước BME → Soft-min β = 3** | **4** | **0** | **0** | **0 · 0 · 0** |
| Pair Logistic F0 | 0 | 0 | 0 | 0 · 0 · 0 |
| Pair Logistic F2 | 0 | 0, sai tên 1 | 0 | 0 · 0 · 0 |

`—` nghĩa là không tìm được ngưỡng hữu ích. Capped mới đạt 4/39 lượt quen và gán nhầm 5/123 khi hiệu chuẩn. Soft-min mới đạt 3/39 lượt quen và gán nhầm 0/123. Cả hai chuyển sang từ chối toàn bộ lượt quen trong demo. R1 của vòng trước nhận Dương 1/4 và gán nhầm Huy 3/7 khi dùng ngưỡng từ giao thức gallery cũ. R1 trong bảng này dùng ngưỡng hiệu chuẩn 3 × 1, nên cho 0/4 và 0/7 trên cùng gallery.

### 15.3 Nguyên nhân và hướng xử lý

1. **Điểm khớp của người lạ chồng lên người quen.** Fixed Z xếp đúng Phúc `ee5096a8` sau khi V4 đề cử Tài. Tuy nhiên bốn điểm quen chỉ đạt 1,279–1,641 so với ngưỡng 1,784. Huy `d938cc62` khớp Dương với điểm 1,799 và margin 0,810, cao hơn cả hai chỉ số của từng lượt quen. Với Fixed Z → capped, Huy `214b8fbb` cũng có cả hai trị số ít nhất bằng cả bốn lượt quen. Với Fixed Z → Soft-min, mỗi lượt quen có ít nhất một lượt Huy mạnh bằng hoặc hơn trên cả hai trục. Vì vậy với từng cấu hình này, hạ hai ngưỡng để cứu bất kỳ lượt quen nào trong demo sẽ kéo theo ít nhất một lượt Huy được gán tên. Đây là chẩn đoán từ điểm đã quan sát, không dùng để chọn ngưỡng mới.
2. **Tài còn có xung đột ngay giữa các loại đặc trưng.** Fixed Z xếp đúng cả hai lượt Tài, nhưng margin capped lần lượt khoảng −1,624 và −2,886. Soft-min cũng cho margin âm ở cả hai lượt. Cả hai verifier nghiêng về mẫu khác dù Fixed Z chọn đúng. Để tìm nguồn sai lệch, đối chiếu raw và C0 từng kênh giữa mẫu đăng ký, lượt Tài đo lại và các cặp Huy–Dương bị xếp cao. So sánh mức nền, biên độ exposure, độ lặp khi hồi phục và điều kiện lấy mẫu trên dữ liệu mới. Benchmark hiện chưa xác định được nguyên nhân vật lý.
3. **Hiệu chuẩn chưa đại diện quy trình thực.** Thiếu episode có cả người quen lẫn người lạ đo sau khi khóa gallery, và đánh giá lạ của demo chỉ có Huy. Ưu tiên thu episode 3 × 1 đúng trình tự, xen kẽ lượt quen/lạ sau đăng ký, sau đó lặp ở phiên khác với cùng gallery. Giữ riêng phiên hiệu chuẩn và kiểm tra, giữ riêng người lạ test, và đối chiếu manifest huấn luyện trước khi gọi một danh tính là unseen. Dùng Fixed Z trước BME làm đối chứng xếp hạng và V4–capped/R1 làm đối chứng xác minh. Chỉ chọn chính sách khi dữ liệu giữ riêng cho thấy tăng lượt quen đúng dưới giới hạn gán nhầm đã khóa. Một mẫu đăng ký và một lượt query vẫn là quy trình chính.

### 15.4 Chạy lại

```powershell
$env:OPENBLAS_NUM_THREADS = '1'
$env:OMP_NUM_THREADS = '1'
$env:MKL_NUM_THREADS = '1'
& 'D:/PBL6/.venv/Scripts/python.exe' -B -m scripts.benchmark_one_shot_open_set --output runtime/ensemble/one_shot_open_set/fixed_selector
& 'D:/PBL6/.venv/Scripts/python.exe' -B -m unittest tests.test_one_shot_open_set tests.test_adaptive_candidate_rescue tests.test_multitrial_verification tests.test_primary_gallery_stability tests.test_conditional_radius_rescue -v
```

18 kiểm thử đạt. [Mã benchmark](scripts/benchmark_one_shot_open_set.py) · [Bảng kết quả](runtime/ensemble/one_shot_open_set/fixed_selector/results.csv) · [Trace và kiểm tra chồng lấn ngưỡng](runtime/ensemble/one_shot_open_set/fixed_selector/results.json) · [Manifest episode](runtime/ensemble/one_shot_open_set/fixed_selector/episode_manifest.json) · [Ngưỡng và provenance](runtime/ensemble/one_shot_open_set/fixed_selector/calibration.json).

## 16. Nhược điểm, nguyên nhân và kiểm thử cách xử lý theo từng kênh

**Kết luận.** Fixed Z trước BME vẫn xếp đúng 4/4 lượt quen cùng phiên. Bỏ từng kênh ở khâu xác minh có thể giảm số tình huống lạ bị gán tên, nhưng cả sáu biến thể đều nhận đúng **0/4** lượt quen trong demo và **0/20** tình huống quen khác phiên. Chưa chọn được verifier để triển khai nhận diện A/B/C hoặc người lạ.

### 16.1 Quy trình và kiến trúc đã thử

1. **Khóa bài kiểm tra.** Dùng lại ba mẫu đăng ký Dương, Phúc, Tài, mỗi người một mẫu. Giữ nguyên các episode hiệu chuẩn 1–3/12 và các nhóm đánh giá 4/12 của mục 15. Huy hồi cứu vẫn được chấm với đúng ba người đăng ký.
2. **Tách lỗi theo kênh.** Với mỗi cặp query–reference, lưu khoảng cách bình phương của sáu nhóm Features36 trước khi chặn. So cặp đúng người với cặp đối thủ của cùng query và với các cặp Huy bị xếp cao.
3. **Thử xử lý.** Dùng C0 và các artifact V3, V4, F36 đóng băng. Fixed Z trước BME chấm ba cặp và đề cử một người. Verifier capped thử lần lượt bỏ một kênh trong sáu kênh, giữ cap đã fit từ archive cho năm kênh còn lại. Việc bỏ kênh chỉ tác động lên verifier; Fixed Z vẫn dùng các đầu vào ban đầu.
4. **Hiệu chuẩn rồi mới đánh giá.** Với mỗi biến thể, fit ngưỡng tuyệt đối và margin trên episode hiệu chuẩn, yêu cầu FPIR ≤ 10% và 0 lượt quen sai tên. Trong nhóm capped, ưu tiên cấu hình nhận đúng nhiều lượt quen nhất trên hiệu chuẩn, sau đó ít gán tên người lạ nhất. Tập 4/12 dùng để kiểm tra, không dùng để chọn kênh hay ngưỡng.

```text
d²_c(q,r) = tổng bình phương chênh lệch của 6 đặc trưng chuẩn hóa ở kênh c
s_bỏ-k(q,r) = −sqrt(tổng min(d²_c(q,r), cap_c) trên 5 kênh c ≠ k)
margin = điểm verifier của ứng viên Fixed Z − điểm verifier lớn nhất trong hai người còn lại
```

Chỉ xác nhận tên khi điểm ứng viên và margin cùng đạt. Bằng chứng không đạt thì không gán tên. Đây là benchmark offline, dữ liệu thu và cấu hình web giữ nguyên.

### 16.2 Kết quả cùng manifest

Mỗi ô ghi **quen đúng · lạ bị gán tên · quen sai tên**. Hiệu chuẩn có 39 tình huống quen và 123 lạ. Demo có 4 lượt quen sau đăng ký và 7 lượt Huy hồi cứu. Khác phiên có 20 tình huống quen và 200 lạ, tái sử dụng 11 query.

| Verifier sau Fixed Z trước BME | Hiệu chuẩn | Demo và Huy hồi cứu | Khác phiên |
| --- | ---: | ---: | ---: |
| Capped đủ 6 kênh | 4 · 5 · 0 | 0 · 0 · 0 | 0 · 24 · 0 |
| Bỏ A0 | 3 · 7 · 0 | 0 · 0 · 0 | 0 · 10 · 0 |
| Bỏ A1 | 3 · 3 · 0 | 0 · 0 · 0 | 0 · 6 · 0 |
| Bỏ A2 | 4 · 7 · 0 | 0 · 0 · 0 | 0 · 36 · 0 |
| Bỏ A3 | 6 · 9 · 0 | 0 · 0 · 0 | 0 · 29 · 0 |
| **Bỏ BME gas, được chọn trên hiệu chuẩn** | **6 · 4 · 0** | **0 · 0 · 0** | **0 · 36 · 0** |
| Bỏ RH | 6 · 5 · 0 | 0 · 0 · 0 | 0 · 36 · 0 |

Bỏ BME gas có kết quả hiệu chuẩn tốt nhất trong nhóm capped, nhưng khi sang nhóm khác phiên, số lạ bị gán tên tăng từ **24/200 lên 36/200**. Bỏ A1 giảm xuống **6/200** ở cùng nhóm, vẫn từ chối cả 20 tình huống quen. Đây là quan sát trên tập đánh giá, chưa đủ cơ sở để chọn bỏ A1 làm cấu hình vận hành.

### 16.3 Nhược điểm → nguyên nhân quan sát được → cách giải quyết

| Nhược điểm | Nguyên nhân quan sát được | Cách giải quyết và trạng thái |
| --- | --- | --- |
| **Tài xếp đúng nhưng vẫn trượt verifier.** | Hai lượt `031ec545` và `2c98945e` đều có khoảng cách A1 tới mẫu Tài thấp hơn tới Dương, nhưng A2, A3, BME gas và RH lại gần Dương hơn. Ví dụ ở `031ec545`, bình phương khoảng cách A1 tới Tài là **3,41** so với **31,48** tới Dương, còn A3 là **31,49** so với **11,52**. | Bỏ A1 làm margin của hai lượt Tài xấu thêm, từ **−1,624 → −3,202** và **−2,886 → −4,696**. Bỏ BME gas cải thiện thành **−0,821** và **−2,405**, vẫn trượt. Giữ A1 ở đối chứng và kiểm tra tín hiệu raw/C0 từng kênh trên các lượt khác phiên trước khi học lại trọng số. |
| **Huy có thể khớp nhầm Dương.** | Cặp Huy `214b8fbb`–Dương có toàn bộ sáu khoảng cách dưới cap. So với cặp Dương xác minh `ae4c9651`–Dương đăng ký, Huy có khoảng cách nhỏ hơn ở **5/6 kênh**. Chẳng hạn A2 là **4,59 so với 13,96**, RH là **5,09 so với 18,67**. | Capped có thể giảm ảnh hưởng của kênh có khoảng cách quá lớn. Ca này khớp cao trên nhiều kênh, và bỏ một kênh chưa giúp nhận người quen. Cần thu thêm người lạ thật đúng điều kiện lấy mẫu, đồng thời kiểm tra đặc trưng động như độ dốc exposure và recovery trên dữ liệu giữ riêng. |
| **Hiệu chuẩn tốt lên nhưng test khác phiên xấu đi.** | Cấu hình bỏ BME gas cải thiện trên tập hiệu chuẩn nhưng lỗi ngoài gallery tăng **6 điểm phần trăm** trên nhóm khác phiên. Demo chưa có người lạ được đo sau khi khóa gallery. Các lượt lạ ở nhiều episode cũng lặp UUID. | Giữ Fixed Z làm đối chứng xếp hạng. Thu các episode 3 × 1 có người quen và người lạ xen kẽ sau khi khóa gallery, giữ riêng phiên và người lạ cho test. Chỉ thay verifier khi số lượt quen đúng tăng dưới cùng giới hạn gán nhầm. |

Các khoảng cách trên tính trong không gian Features36 chuẩn hóa. Chưa xác định chênh lệch từng kênh đến từ sensor drift, điều kiện lấy mẫu hay đặc điểm thật của người đo. Phép bỏ kênh cũng chưa đo tác động nếu bỏ kênh ở tiền xử lý hoặc encoder.

### 16.4 Tái lập

Giữ giới hạn luồng như mục 15.4 và chạy:

```powershell
& 'D:/PBL6/.venv/Scripts/python.exe' -B -m scripts.benchmark_one_shot_open_set --output runtime/ensemble/one_shot_open_set/channel_ablation
```

19 kiểm thử đạt. [Kết quả](runtime/ensemble/one_shot_open_set/channel_ablation/results.csv) · [Trace khoảng cách từng kênh](runtime/ensemble/one_shot_open_set/channel_ablation/results.json) · [Ngưỡng và biến thể chọn trên hiệu chuẩn](runtime/ensemble/one_shot_open_set/channel_ablation/calibration.json).

## 17. Kiểm thử diễn biến exposure và chốt hướng xử lý

**Fixed Z trước BME vẫn là đối chứng xếp hạng tốt nhất trong demo 4/12 với 4/4 lượt quen.** Thêm điểm diễn biến exposure chưa xác nhận được lượt quen nào. Hiện chưa có cấu hình đủ bằng chứng để dùng làm quyết định A/B/C hoặc người lạ sau một lượt đo.

### Quy trình và kiến trúc đã dùng

1. Giữ nguyên manifest mục 16. Khóa đúng ba mẫu Dương `24c5e36a`, Phúc `48024965`, Tài `09d5a2be`; mỗi query chỉ dùng một raw trial khác. Cùng gallery dùng cho bốn lượt quen sau đăng ký và bảy lượt Huy hồi cứu. Nhóm khác phiên dùng 20 gallery, mỗi gallery cũng có đúng ba người và một mẫu mỗi người.
2. Giữ QC của loader và chạy Fixed Z trước BME từ các artifact C0, V3/V4/F36. Thêm nhánh điểm độc lập từ raw exposure. Mỗi kênh trong A0–A3, BME gas và RH lấy median của bốn đoạn liền nhau, mỗi đoạn 30 điểm ở nhịp danh nghĩa 1 Hz. Chuyển BME gas sang log trước khi tính median. Lấy hiệu giữa các median liên tiếp để được **18 đặc trưng**. Phép lấy hiệu loại độ lệch mức cộng cố định trên các kênh và hệ số nhân cố định của BME gas trên miền raw. Biến đổi nền theo thời gian vẫn có thể đi vào đặc trưng.
3. Chia mỗi đặc trưng cho IQR của 68 lượt archive tháng 11 với sàn dương theo đơn vị từng kênh. Điểm từng cặp là **âm khoảng cách Euclid** giữa hai vector 18 chiều. Thử hai cách dùng cùng một điểm cặp. Cách một giữ ứng viên Fixed Z rồi dùng điểm mới để xác minh. Cách hai dùng điểm mới để xếp hạng trực tiếp và xác minh. Cả hai yêu cầu điểm ứng viên và margin với đối thủ mạnh nhất cùng đạt.
4. Fit ngưỡng riêng cho mỗi cấu hình trên episode 1–3/12, với FPIR hiệu chuẩn ≤ 10% và 0 lượt quen sai tên. Chấm lại ngày 4/12 với ngưỡng đã khóa. Đây là replay offline, chưa đo người mới hoặc tích hợp web. Kiểm tra cho thấy manifest episode giống hệt vòng bỏ kênh và **88 dòng kết quả đối chứng** tái lập nguyên số liệu.

### Kết quả

Mỗi bộ ba là **quen đúng · lạ bị gán tên · quen sai tên**. Demo có 4 lượt quen, 7 lượt Huy hồi cứu. Khác phiên có 20 tình huống quen và 200 tình huống lạ từ 11 query riêng.

| Cấu hình | Hiệu chuẩn 39 quen, 123 lạ | Top-1 quen demo | Demo và Huy hồi cứu | Khác phiên |
| --- | ---: | ---: | ---: | ---: |
| Fixed Z → capped 6 kênh | 4 · 5 · 0 | 4/4 | 0 · 0 · 0 | 0 · 24 · 0 |
| Fixed Z → Soft-min β = 3 | 3 · 0 · 0 | 4/4 | 0 · 0 · 0 | 0 · 0 · 0 |
| **Fixed Z → diễn biến exposure** | **2 · 5 · 0** | **4/4** | **0 · 0 · 0** | **0 · 11 · 0** |
| **Diễn biến exposure để xếp hạng và xác minh** | **2 · 6 · 0** | **1/4** | **0 · 0 · 0** | **0 · 10 · 0** |

### Nhược điểm → nguyên nhân → cách giải quyết

| Nhược điểm | Nguyên nhân quan sát được | Cách giải quyết và tiêu chí kiểm chứng |
| --- | --- | --- |
| **Lượt quen xếp đúng nhưng vẫn bị từ chối.** | Với Fixed Z → diễn biến exposure, điểm tuyệt đối của bốn lượt quen nằm trong khoảng **−10,822 đến −7,546**, dưới ngưỡng **−4,952**. Margin của hai lượt Tài còn âm **−3,032** và **−2,635**, tức điểm diễn biến nghiêng về mẫu khác. Dùng riêng điểm diễn biến để xếp hạng thì ba lượt Dương/Tài đều đứng sau Phúc. | Giữ Fixed Z để đề cử. Nhánh diễn biến hiện chỉ dùng để phân tích. Vòng sau, rà dạng đáp ứng và độ lặp từng kênh trước khi thử phối hợp thêm đặc trưng. Chỉ nhận cấu hình mới nếu tăng tỷ lệ quen đúng trên phiên giữ riêng. |
| **Hạ ngưỡng để cứu lượt quen có thể làm lọt Huy.** | Trong nhánh Fixed Z → diễn biến exposure, cả bốn lượt quen được đề cử đúng đều có ít nhất một lượt Huy đạt cả điểm tuyệt đối và margin bằng hoặc cao hơn. Chẳng hạn Huy `2c413eba` có cả hai điểm ít nhất bằng từng lượt quen. Đây là giới hạn của hai ngưỡng hiện tại trên dữ liệu quan sát. | Ưu tiên tìm đặc trưng có thể tách các cặp nhầm trước khi chỉnh ngưỡng. Rà raw ở A2, A3, BME gas và RH, đồng thời dùng A1 làm đối chiếu cho hai lượt Tài. Với dữ liệu mới, ghi thêm điều kiện lấy mẫu, mức nền và tín hiệu hồi phục để kiểm tra giả thuyết về sai lệch giữa phiên. |
| **Kết quả hiện tại chưa đo được tỷ lệ nhận nhầm ở quy trình triển khai.** | Bảy lượt lạ trong demo đều thuộc Huy và đo trước thời điểm khóa gallery. Nhóm khác phiên có query lặp qua nhiều gallery. Chênh lệch tín hiệu đã quan sát chưa xác định được do drift, quy trình lấy mẫu hay khác biệt giữa người. | Thu episode mới theo thứ tự đăng ký 3 người → khóa gallery → đo xen kẽ người quen và nhiều người ngoài gallery. Giữ đúng một lượt query cho mỗi quyết định. Lặp ở phiên khác và giữ riêng cả phiên lẫn người lạ cho test. Báo riêng quen đúng, quen sai tên, lạ bị gán tên và lượt chưa chắc. |

Chạy với giới hạn luồng ở mục 15.4 và thêm `--output runtime/ensemble/one_shot_open_set/exposure_shape`. **20 kiểm thử đạt.** [Code benchmark](scripts/benchmark_one_shot_open_set.py) · [Bảng số liệu](runtime/ensemble/one_shot_open_set/exposure_shape/results.csv) · [Trace và các lượt chồng lấn](runtime/ensemble/one_shot_open_set/exposure_shape/results.json) · [Ngưỡng và IQR](runtime/ensemble/one_shot_open_set/exposure_shape/calibration.json).
