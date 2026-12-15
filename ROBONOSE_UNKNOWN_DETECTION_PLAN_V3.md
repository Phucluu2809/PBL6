# TASK — Phát hiện người lạ 

## 1. Mục tiêu và quyết định triển khai

Ưu tiên **không gán danh tính đã đăng ký cho người chưa đăng ký**, đồng thời không đạt FPIR thấp bằng cách từ chối tất cả người quen. Giữ nguyên năm selector và checkpoint hiện có. Vòng này thử một tầng **Gallery Membership Detector** (GMD) đánh giá query trên toàn bộ gallery, sau đó mới cho phép xác minh tên. GMD không được tự đổi ứng viên của selector.

Căn cứ để chọn task ([báo cáo open-set trước](ROBONOSE_OPEN_SET_TASK.md), mục 12–13):
- Fixed Z + BME với F36 bỏ A1 hoặc bán kính một số + margin: `4 · 1 · 0`; V4 + capped + margin: `3 · 0 · 0`.
- OR giữ nguyên quyết định hai verifier: `6 · 1 · 0` (chỉ là chẩn đoán overlap). Joint OR bỏ margin và fit lại: `5 · 5 · 0`. Phải giữ cấu trúc margin, nhưng không xem OR là giải pháp chính phát hiện người lạ.
- `6eb8bd81` vẫn bị cả hai verifier nhận nhầm thành Tuấn khi bỏ Toàn khỏi gallery. Cap không tác động lên hai ca nhầm ở biến thể radius + cap (0 kênh bị cap trên reference được chọn). Cần bằng chứng phân biệt **genuine và impostor**, không chỉ giảm khoảng cách.
- Oracle chỉ đạt 4–5/11; Fixed Z có recall Top-1/2/3 đều 8/11. Không ưu tiên mở rộng Top-K, gate động, thêm cap hoặc tăng kích thước CNN trong vòng này.
- Chưa có người lạ thật. Mọi kết quả hiện tại chỉ là development benchmark trên 11 query khác phiên (7/2/2/0 theo ngày), và 4 query cùng phiên được chấm riêng.

Ký hiệu kết quả: `known_correct · unknown_false_accept · known_wrong_accept`. Các mục 2–10 mô tả kế hoạch. Tình trạng áp dụng và số liệu thực chạy nằm ở mục 11.

## 2. Kiến trúc đề xuất: Membership Detector + Identity Verification

```mermaid
flowchart TD
    Q[Raw query: baseline 60, exposure 120, 6 kênh] --> QC{QC hợp lệ?}
    QC -->|Không| RETRY[INVALID / đo lại]
    QC -->|Có| PRE[Tiền xử lý và encoder đã đóng băng]
    PRE --> A[Đặc trưng query và toàn gallery]
    A --> R[Selector hiện tại: một trong 5 pipeline]
    A --> G[Gallery Membership Detector]
    R --> C[Candidate i_star và raw score]
    G --> H[Điểm membership từng identity]
    H --> J{Có bằng chứng thuộc gallery?}
    J -->|Không| U[UNKNOWN: không gán tên]
    J -->|Chưa rõ| X[UNCERTAIN: đo lại]
    J -->|Có| V[Verifier của candidate i_star]
    C --> V
    H --> V
    V --> D{Candidate đủ bằng chứng và nhất quán?}
    D -->|Có| K[KNOWN: xác nhận tên]
    D -->|Không| X
```

GMD trả `membership_scores` cho từng identity, `best_membership`, `supported_identities`, không chỉ một nhãn nhị phân. `best_membership = max_i S_GMD(q,i)` đo bằng chứng mạnh nhất trong gallery; điểm cao hơn = bằng chứng mạnh hơn. Membership pass không đồng nghĩa xác nhận tên. Candidate do selector chọn cũng phải được detector ủng hộ và verifier xác minh. Nếu detector ủng hộ người khác hoặc có nhiều vùng chấp nhận mâu thuẫn, trả UNCERTAIN; không tự rerank.

Giữ riêng QC, thiếu artifact/calibration (`UNCALIBRATED`), gallery trống (`EMPTY_GALLERY`) và thiếu bằng chứng. Không diễn giải mọi lần reject là người lạ thật. Khi thiếu dữ liệu/đối thủ để tính margin, fail closed hoặc yêu cầu đo lại; không tự gán điểm thuận lợi.

## 3. P0 — Dựng tập đánh giá người lạ đúng mục tiêu

Tái sử dụng `benchmark_open_set_alternatives.py`, `benchmark_open_set_amev.py`, `benchmark_open_set_next.py` và manifest local. Đọc `next_verification.json`, `next_diagnostics.json`, `next_multicandidate.json` để lấy điểm, ngưỡng, gallery, trace từng UUID.

```mermaid
flowchart LR
    A[Archive tháng 11] --> F[Fit detector và thống kê]
    D[Ngày 1-4/12] --> S[Outer fold giữ riêng ngày và phiên]
    S --> C[Calibration gallery hợp lệ]
    S --> T[Test gallery theo protocol cũ]
    C --> K[Known và pseudo-unknown]
    T --> L[Known và pseudo-unknown]
    F --> M[Detector đóng băng]
    K --> P[Hiệu chuẩn toàn chính sách]
    M --> P
    P --> Z[Chấm test đúng một lần mỗi variant]
    L --> Z
```

- Tái lập đúng 11 query paired: known có identity thật; pseudo-unknown bỏ toàn bộ reference của identity thật và chạy lại selector/detector. Cùng một query không phải hai lượt độc lập.
- Giữ riêng 4 query cùng phiên ngày 4/12, ngưỡng lấy từ 1–3/12 theo protocol cũ. Ghi số query calibration và test mỗi fold.
- Không đưa ngày/phiên test vào fit, scaler, cohort, calibration gallery hoặc lựa chọn hyperparameter. Dùng archive tháng 11 cho tham số mới, hoặc inner split hợp lệ. Các gallery enrollment test chỉ gồm reference được phép, không chứa query/UUID/hash trùng.
- **Bổ sung giao thức unknown-only riêng**: kiểm tra 7 query Huy ngày 4/12 bị loại khỏi bài known khác phiên vì thiếu reference đúng. Nếu raw/QC hợp lệ, gallery còn người khác, và không có Huy trong gallery, có thể chấm chúng như gallery-unknown. Không cần ép có mẫu known tương ứng. Không gộp vào mẫu số 11 và không đưa vào calibration ngày test. Xác minh trước khi sử dụng; nếu Huy từng có trong tập train thì vẫn là pseudo/gallery-unknown, không gọi là người lạ thật.
- Thu người lạ thật có đồng ý tham gia, không đăng ký vào gallery dùng để chấm; tách identity của nhóm unknown dùng phát triển/hiệu chuẩn khỏi nhóm unknown test cuối, và kiểm tra trùng với dữ liệu backbone. Thu thêm người quen ở nhiều phiên khác ngày, đặc biệt người thiếu reference chéo phiên. Không tự động đăng ký người lạ bị reject.

## 4. P1 — Khôi phục verifier hai nhánh có margin (đối chứng bắt buộc)

Mục đích: so GMD với một verifier kết hợp đúng cấu trúc, không lặp lỗi Joint OR bỏ margin.

```mermaid
flowchart LR
    C[Candidate cố định] --> A[F36 bỏ A1: score và signed margin]
    C --> B[Radius một số: score và signed margin]
    A --> RA[Minimum normalized slack A]
    B --> RB[Minimum normalized slack B]
    RA --> J[Max slack: OR]
    RB --> J
    J --> T[Ngưỡng chung đã calibration]
    T --> D[Accept / Reject]
```

Với mỗi nhánh b ∈ {A,B}, sử dụng **đúng score và signed margin cũ**:
```
M_b(q,i) = S_b(q,i) - max_{j != i} S_b(q,j)
h_b = min((S_b - t_b)/a_b, (M_b - m_b)/b_b)
h_OR = max(h_A, h_B)
h_AND = min(h_A, h_B)
```
`t_b,m_b` là ngưỡng gốc; `a_b,b_b > 0` là scale robust fit cố định (không phải theo query/gallery); kiểm tra sàn scale. `h_OR >= 0` tái lập OR quyết định cũ với cùng tie/missing policy. Các ngưỡng gốc phục vụ đối chứng overlap; khi fit chính sách mới, lấy ngưỡng gốc từ archive/inner split, sau đó chọn một ngưỡng chung `h_OR >= tau` trên calibration ngoài. Không quét tự do bốn ngưỡng trên 9–16 query calibration. Nếu thiếu inner split hợp lệ, dùng OR cũ làm diagnostic và đánh dấu chưa hiệu chuẩn chung. So với AND và từng nhánh. Báo riêng ca người lạ `6eb8bd81`, nhưng không dùng UUID để điều khiển inference.

## 5. P2 — Detector vùng thuộc gallery bằng prototype và covariance

Đây là hướng thử đầu tiên cho GMD, vì số phiên còn ít, không phù hợp fit covariance đầy đủ hoặc model lớn riêng từng người.

### P2a. Multi-prototype, cân bằng theo phiên

Dùng F36 đã chuẩn hóa (full và bỏ A1 là hai ablation riêng), V4 embedding nếu artifact hỗ trợ xuất embedding đúng phiên bản. Không ghép các embedding tùy ý. Mỗi danh tính i, mỗi phiên s tạo một prototype `p[i,s]` bằng mean/median các reference hợp lệ; dùng cùng quy tắc cho fit/cal/test. Với embedding cosine, L2-normalize prototype và dùng cosine. Nếu chỉ có score V4 thì giữ nguyên weighted cosine và không gọi đó là Mahalanobis embedding.

```
d_proto(q,i) = min_s distance(z_q, p[i,s])
S_proto(q,i) = -d_proto(q,i)
G_proto(q)   = max_i S_proto(q,i)
```
So với nearest reference hiện tại và single prototype. Prototype theo phiên giảm việc một người có nhiều lượt cùng phiên lấn át gallery; vẫn phải kiểm soát số phiên/reference và calibration theo gallery size. Không làm prototype từ query đang chấm.

### P2b. Shrinkage Mahalanobis theo biến thiên cùng người

Mục đích: xét tương quan giữa các đặc trưng thay vì chia riêng từng kênh như adaptive radius đã thử. Dùng F36 làm đầu vào trước.

```mermaid
flowchart TD
    F[Archive: reference và query khác phiên] --> E[Residual cùng người ngoài fold]
    E --> C[Covariance within-person gộp cân bằng theo người/phiên]
    C --> S[Shrinkage về diagonal và sàn eigenvalue]
    Q[Query] --> P[So với prototype từng identity]
    G[Gallery enrollment] --> P
    S --> M[Mahalanobis distance từng identity]
    P --> M
    M --> R[Membership score của toàn gallery]
```

Sinh residual ngoài fold `e = z_q - p_i` với prototype không chứa phiên của q. Ước lượng covariance gộp từ residual, cân bằng identity/phiên; không coi các cặp dùng chung query là độc lập. Dùng:
```
C_lambda = (1-lambda)*C_pool + lambda*diag(C_pool) + eps*I
d_M(q,i) = min_s sqrt((z_q-p[i,s])^T solve(C_lambda, z_q-p[i,s]))
S_M(q,i) = -d_M(q,i)
```
Ưu tiên diagonal và pooled shrinkage; full covariance riêng từng người chỉ thử nếu đủ phiên độc lập. Chọn lambda trên archive/inner validation, kiểm tra condition number và eigenvalue; dùng solve thay vì inverse trực tiếp. Nếu không đủ residual cross-session để fit, báo unavailable. So sánh nearest-reference và prototype với cùng metric để tách lợi ích covariance khỏi lợi ích aggregation.

Điểm membership chỉ là bằng chứng khoảng cách, chưa phải xác suất danh tính. Nếu hai người có vùng chồng lấn, prototype/Mahalanobis vẫn có thể nhận nhầm.

## 6. P3 — Impostor-aware Membership Detector (ưu tiên chính để chặn hard unknown)

Bán kính cũ học biến thiên cùng người nhưng chưa trực tiếp hỏi mức khớp đó có hiếm đối với người khác hay không. Tạo background/cohort khác người cho mỗi identity từ archive, dùng đúng quá trình enrollment và search.

```mermaid
flowchart TD
    A[Archive: leave-day/session-out] --> G[Genuine query và reference đúng người]
    A --> I[Pseudo-unknown: loại toàn identity thật, chạy search]
    I --> H[Hard impostor: các identity đạt điểm cao]
    G --> F[Thống kê genuine theo identity]
    H --> B[Thống kê impostor theo identity]
    F --> S[Shrinkage về thống kê chung]
    B --> S
    Q[Query và gallery hiện tại] --> D[Khoảng cách prototype / Mahalanobis]
    S --> E[Bằng chứng gần genuine và xa background]
    D --> E
    E --> M[Membership từng identity]
    M --> X[Max membership / candidate consistency]
```

### 6.1. Fit background

- Sinh query ngoài ngày/phiên trong archive. Với mỗi query, tạo gallery hợp lệ, sau đó chạy cả known và remove-identity pseudo-unknown. Mỗi identity giữ score khớp đến người đó; ghi thêm score của ứng viên mạnh nhất và candidate được selector chọn.
- Đối với identity i, genuine là score khi query đúng i, impostor là score khi query khác i. Ưu tiên thống kê hard impostor: identity i đứng đầu hoặc gần đầu theo score detector, dùng phân bố chung khi số query/phiên quá ít. Ghi riêng thống kê theo detector/selector khi phân bố khác nhau.
- Tách fit thống kê và chọn ngưỡng; không dùng nhãn true của query inference. Không lấy cohort từ ngày giữ riêng hoặc chỉ chọn impostor vì biết nó đã bị nhầm trong test tháng 12. Cân bằng theo query/identity/phiên; nhiều cặp không tương đương nhiều quan sát độc lập.

### 6.2. Điểm evidence

Dùng một metric distance đã fit ở P2 (F36 nearest reference cũng là đối chứng). `d_i` càng thấp càng giống.
```
Rg_i = d_i / max(r_genuine_i, eps)
Zi   = (mu_impostor_i - d_i) / max(scale_impostor_i, eps)
```
`r_genuine_i` là median/quantile khoảng cách genuine khác phiên; `mu_impostor_i` và `scale_impostor_i` là vị trí và độ phân tán robust của hard impostor. Shrink location/scale về mức chung theo số phiên/query độc lập; đặt sàn scale từ fit. Identity mới hoặc chưa đủ background dùng bản pooled, không tự nới ngưỡng. Lưu số mẫu hỗ trợ và cờ fallback.

Thử ba ablation cố định:
1. Chỉ `-d_i` (độ gần tuyệt đối).
2. `-Rg_i` (bán kính genuine) + điểm tuyệt đối.
3. `Zi` (độ nổi bật so với impostor) + điểm tuyệt đối + genuine compatibility.

Có thể dùng slack chuẩn hóa cho từng điều kiện (fit scale trước), lấy min của các slack để có điểm membership scalar rồi hiệu chuẩn một ngưỡng query-level. Ví dụ:
```
h_abs(i) = (-d_i - t_abs)/s_abs
h_gen(i) = (-Rg_i - t_gen)/s_gen
h_imp(i) = (Zi - t_imp)/s_imp
S_GMD(q,i) = min(h_abs(i), h_gen(i), h_imp(i))
G(q) = max_i S_GMD(q,i)
```
Các anchor `t_abs,t_gen,t_imp` và scale lấy từ fit/inner calibration hợp lệ; sau đó khóa, chỉ fit ngưỡng chung bên ngoài. Không coi các evidence là độc lập hoặc nhân xác suất. Nếu thiếu dữ liệu fit, giảm số feature/điều kiện hoặc báo unavailable, không fit bù bằng held-out day.

Đối với `6eb8bd81` và `72e8f501`, xuất score cả khi có và khi thiếu identity thật, xem mức nổi bật so với background có giảm ở tình huống unknown hay không. Nếu genuine và impostor vẫn chồng lấn, ghi rõ chưa giải quyết được; không hardcode theo người hay UUID.

## 7. P4 — Phối hợp detector và verifier, ưu tiên chống false accept

```mermaid
flowchart TD
    G[Điểm membership của mọi identity] --> C{Có identity vượt ngưỡng?}
    C -->|Không| U[UNKNOWN hoặc UNCERTAIN theo vùng điểm]
    C -->|Có| I{Candidate được ủng hộ duy nhất?}
    I -->|Không| X[UNCERTAIN]
    I -->|Có| V{Verifier score + margin pass?}
    V -->|Không| X
    V -->|Có| K[KNOWN: trả đúng candidate]
```

- Dùng GMD như veto trước quyết định gán tên. Chạy riêng GMD-only membership (known/unknown, không gán tên) để biết detector có phân biệt được người ngoài kho không; sau đó mới ghép verifier.
- So `Fixed + F36 bỏ A1`, `Fixed + radius`, `Fixed + Joint có margin` và `V4 + capped` với và không có GMD. Lặp lại theo năm selector nếu kết quả có triển vọng; giữ nguyên selector trong phép so sánh.
- Không dùng giá trị max membership để tự xác nhận tên; cần membership của chính candidate. Nếu detector ủng hộ nhiều identity hoặc khác tên selector, trả UNCERTAIN. Không chạy Top-K để tìm một tên bất kỳ vượt ngưỡng.
- Fit toàn bộ chính sách ở cấp query. Nếu GMD chỉ thêm veto lên verifier cũ và ngưỡng cũ giữ nguyên, TPIR không thể tăng; báo rõ số genuine mất thêm và impostor chặn được. Nếu thử hiệu chuẩn lại verifier dưới gate, đánh giá như một chính sách khác (fit cả pipeline, không so với ngưỡng cũ như thể giống nhau).
- Hai ngưỡng reject/accept để tạo vùng UNCERTAIN chỉ thử khi đủ calibration; trước mắt benchmark accept vs no-name. Retry là hành động đo lại, không coi retry là xác định đúng người lạ.

## 8. P5 — Hướng bổ sung có điều kiện

Chỉ chạy khi P2/P3 có dữ liệu đủ để fit và không cải thiện rõ:
- **One-class SVM**: học vùng novelty từ prototype/embedding enrollment từng identity; hyperparameter từ archive/inner split, không fit riêng khi quá ít phiên. Score không phải probability; max trên identity phải hiệu chuẩn ở cấp search. Tránh global one-class gộp tất cả người vì có thể tạo vùng chấp nhận giữa các identity.
- **Continuous channel conflict**: thay số kênh thắng bằng median margin đã scale cố định và mean phần margin âm. Chỉ làm ablation của evidence P3 có absolute gate; không lặp số đếm support đã thất bại.
- **Metric learning cross-session**: chỉ khi oracle và detector cho thấy overlap thật trên dữ liệu đủ lớn; đóng băng preprocessing, học metric nhỏ từ positive khác phiên và hard negative ngoài fold; so trước khi cân nhắc fine-tune CNN. Không học từ 11 query đang dùng để đánh giá.
- EVM/EVT, LOF, gate động: hoãn nếu không đủ dữ liệu độc lập để ước lượng tail/mật độ hoặc chọn nhánh. Không cần triển khai hàng loạt chỉ để tăng số phương pháp.

## 9. Kế hoạch chạy và tiêu chí chọn

| ID | Thử nghiệm | Câu hỏi |
|---|---|---|
| U0 | Các baseline cũ, đủ 5 selector | Tái lập kết quả và trace |
| U1 | Joint giữ score + margin, OR/AND | Tận dụng bổ trợ mà không bỏ điều kiện |
| U2 | Nearest reference và prototype membership | Query có thuộc vùng của bất kỳ identity nào? |
| U3 | Pooled shrinkage Mahalanobis membership | Covariance cross-session có tách unknown tốt hơn? |
| U4 | Genuine + hard-impostor background | Chặn được ca giống người quen nhưng sai identity không? |
| U5 | GMD + verifier cố định, thêm veto | Chặn được bao nhiêu false accept, mất bao nhiêu known? |
| U6 | GMD + verifier được hiệu chuẩn chung | Có tăng TPIR tại cùng hoặc thấp hơn FPIR không? |
| U7 | Unknown-only 4/12 (nếu hợp lệ) | Kiểm tra thêm gallery-unknown riêng |
| U8 | Freeze phương án và test trên người lạ thật, phiên mới | Kiểm chứng ngoài development |

Mốc calibration 10%, 25%, 50% giữ để đối chiếu, không phải mục tiêu production. Thêm đường TPIR–FPIR và các operating point có FPIR calibration thấp (kể cả 0 lỗi trên calibration); ghi rõ mẫu số nhỏ và bước rời rạc. Chọn ngưỡng tối đa TPIR với FPIR và known wrong accept không vượt giới hạn đã khai báo, tie-break ưu tiên ít tên sai; thêm reject-all làm đối chứng. Không công bố 0 lỗi = an toàn tuyệt đối.

```
FPIR = số unknown được gán bất kỳ tên / N_unknown
TPIR = số known được gán đúng tên / N_known
FNIR = 1 - TPIR
known_wrong_accept_rate = số known bị gán sai tên / N_known
```
Báo thêm membership false-pass (khác FPIR end-to-end), false-reject của detector, retry/uncertain/invalid, recall ranking, gallery size, số người/phiên và số reference mỗi người. Chấm theo query chứ không phải pair. Báo CI hoặc độ bất định theo lượt/identity/phiên phù hợp với mẫu nhỏ, không coi 22 tình huống paired là 22 người độc lập.

Mốc chọn phương án vòng phát triển:
- Đối chiếu `4 · 1 · 0` và `3 · 0 · 0` trên cùng giao thức; ưu tiên giảm unknown false accept và không tăng known sai tên, sau đó tối đa known đúng. Nếu chỉ giảm FPIR bằng từ chối gần hết known, không xem là thành công.
- Không chọn bằng cách xem test rồi quay lại nới/siết từng threshold; nếu nhiều variant đã dùng tháng 12 để hình thành giả thuyết, toàn bộ vòng đó là exploratory. Khóa pipeline trước test cuối.
- Stress test gallery size và số reference/phiên; mô phỏng thêm người bằng enrollment hợp lệ, hiệu chuẩn đúng quy mô. Không tạo raw giả để tuyên bố đã test người lạ thật.
- Không đưa vào web khi chưa có test độc lập với người lạ thật, tiêu chí FPIR/TPIR vận hành được thống nhất và đủ bằng chứng.

## 10. Deliverables

Tạo script mới, không ghi đè benchmark cũ:
```
scripts/benchmark_unknown_membership.py
tests/test_unknown_membership.py
runtime/ensemble/open_set_december/membership_results.json
runtime/ensemble/open_set_december/membership_diagnostics.json
runtime/ensemble/open_set_december/membership_results.csv
```

Tái sử dụng loader, matrices, fixed scaler/checkpoint và selector local. Cache feature matrices và prototype theo fold/gallery; không fit lại scaler trên test. Mỗi trace ghi query UUID, fold, gallery manifest, candidate, membership từng identity, prototype/reference ID, distance, genuine radius, impostor location/scale/count, fallback, raw score/margin, threshold, veto reason, final decision, true label chỉ offline. Ghi rõ source/hashes, tham số fit, calibration counts, score direction và protocol.

Unit tests: remove toàn identity và recompute ranking; chặn UUID/hash trùng; không fit từ held-out day/session; prototype không chứa query; covariance suy biến và fallback; hard-impostor không lấy từ test; gallery trống/một người/tie; max membership; candidate khác identity được detector ủng hộ; veto không tăng accept nếu giữ nguyên ngưỡng; unknown-only không lẫn mẫu số; metrics cấp query.

**Thứ tự triển khai:** U0 → U1 → U2 → U3 → U4 → U5/U6 → U7 nếu dữ liệu đủ điều kiện → U8. P5 chỉ mở khi các bước trước có căn cứ. Không tự đặt ngưỡng vận hành, không sửa checkpoint/web, không báo kết quả chưa chạy.

## 11. Tình trạng áp dụng và kết quả

**Đã chạy offline cho cả hệ thống.** GMD dùng chung cho **Gallery Z + BME, Fixed Z + BME, V3, V4 và Features36**. Ở đây gallery là kho đăng ký chung, còn Gallery Z là một trong năm selector. GMD chấm từng người trong kho. Hệ thống chỉ xác nhận tên khi GMD ủng hộ duy nhất người do selector chọn và verifier của người đó đạt ngưỡng.

### Cấu hình thực chạy

- **U0:** Ba verifier gốc bỏ A1, bán kính một số và capped khớp cả **90 đối chiếu** số đúng, nhầm người lạ và sai tên người quen với benchmark trước trên năm selector, ba mốc và hai giao thức. Giữ **11 query khác phiên** có cả tình huống quen/lạ, và **4 query xác minh cùng phiên ngày 4/12** chấm riêng.
- **U1:** OR/AND dùng minimum slack của **điểm và signed margin** ở từng nhánh. Anchor và IQR fit từ archive. Mỗi fold tháng 12 chỉ chọn ngưỡng slack chung. Phép OR cũ **6 · 1 · 0** vẫn là đối chứng chẩn đoán, tách khỏi bản fit mới.
- **U2–U4:** Thử 9 detector trên Features36 gồm nearest reference, prototype gộp đều theo phiên, prototype từng phiên, prototype bỏ A1, covariance diagonal, Mahalanobis nearest/reference và prototype, rồi hai bản thêm genuine/absolute và hard impostor. Covariance gộp fit từ **47 residual ngoài ngày/phiên**, thuộc **16 nhóm người–phiên**, với shrinkage **75% về diagonal** và sàn số học. Background có **76 nhóm ứng viên–phiên**, lấy tối đa ba đối thủ gần nhất sau khi bỏ người thật khỏi gallery archive. Danh tính thiếu thống kê riêng dùng pooled. Điều kiện số covariance diagonal và Mahalanobis lần lượt khoảng **5,30** và **11,30**. Đợt này detector dùng chung biểu diễn F36, còn V3/V4 vẫn được chấm riêng ở tầng selector.
- **U5–U7:** So detector đứng riêng, veto với verifier cũ giữ ngưỡng, và hiệu chuẩn chung với verifier. Quét mốc calibration **0%, 10%, 25%, 50%**, yêu cầu **0 lượt quen sai tên trên calibration** cho chính sách mới. Chấm thêm **7 lượt Huy ngoài gallery ngày 4/12** đã qua loader/QC, từng lượt có 30 reference từ các ngày còn lại và không có Huy. Nhóm này đứng riêng, không tăng mẫu số 11 và không dùng chọn ngưỡng. Chưa xác minh Huy có hoàn toàn vắng mặt trong dữ liệu học backbone.

### Kết quả chính

Tại mốc hiệu chuẩn **25%**, detector đứng riêng cho các kết quả sau. Đây là **lượt vượt ngưỡng membership**, chưa có bước gán tên.

| Detector | Khác phiên: quen pass | Khác phiên: lạ mô phỏng pass | Ngoài gallery 4/12: Huy pass |
| --- | ---: | ---: | ---: |
| Nearest reference | 5/11 | 4/11 | 4/7 |
| Prototype từng phiên | 4/11 | 4/11 | 0/7 |
| Mahalanobis nearest reference | 7/11 | 7/11 | 4/7 |
| Mahalanobis prototype | 5/11 | 5/11 | 2/7 |
| Mahalanobis + genuine/absolute + hard impostor | 5/11 | 5/11 | 2/7 |

Khi xét **kết quả gán tên** trên bài khác phiên, mỗi ô ghi **quen đúng · lạ bị gán tên · quen sai tên**, mẫu số mỗi nhóm là 11.

| Chính sách ở mốc 25% | Gallery Z + BME | Fixed Z + BME | V3 | V4 | Features36 |
| --- | ---: | ---: | ---: | ---: | ---: |
| Verifier đối chứng tương ứng: bán kính / bỏ A1 / capped / capped / bỏ A1 | 4 · 1 · 0 | **4 · 1 · 0** | 0 · 0 · 0 | **3 · 0 · 0** | 3 · 4 · 1 |
| OR giữ margin, hiệu chuẩn từ archive | 0 · 0 · 0 | 0 · 0 · 0 | 0 · 0 · 0 | 0 · 0 · 0 | 1 · 1 · 1 |
| AND giữ margin, hiệu chuẩn từ archive | 2 · 2 · 0 | 2 · 2 · 0 | 0 · 1 · 0 | 0 · 0 · 0 | 0 · 0 · 0 |
| Thêm impostor GMD làm veto cho verifier đối chứng | 0 · 0 · 0 | 0 · 0 · 0 | 0 · 0 · 0 | 0 · 0 · 0 | 0 · 0 · 0 |

Tại mốc 25%, **không có biến thể nào ghép GMD xác nhận đúng người quen** trên bài khác phiên. Hiệu chuẩn chung impostor GMD với Fixed + bỏ A1 còn cho **0 · 1 · 1**. Ở 4 lượt cùng phiên ngày 4/12, hai mốc cũ Fixed + bỏ A1 và V4 + capped lần lượt đạt **2 · 2 · 0** và **1 · 0 · 0**. Thêm veto impostor thì cả hai đạt **0 · 0 · 0**, cả 8 tình huống đều chuyển sang `UNCERTAIN`. Trong 7 lượt Huy ngoài gallery, hai mốc cũ đã gán nhầm **0/7** ở mốc 25%. Impostor GMD đứng riêng pass **2/7**, còn veto cuối không gán tên và trả `UNCERTAIN` **7/7**.

### Hạn chế và nguyên nhân

1. **Biểu diễn membership vẫn chồng lấn.** Ở `6eb8bd81`, impostor GMD có điểm cao nhất **0,523** cho Huy, giống hệt khi có Toàn trong gallery và khi bỏ Toàn. Với `72e8f501`, Anh vẫn đứng đầu ở **0,379** trong cả hai tình huống. Phần impostor không làm thay đổi các ca này vì điểm cuối bị giới hạn bởi độ gần tuyệt đối hoặc bán kính genuine, thay vì bởi thành phần impostor. Huy không có genuine hay background riêng trong archive của phép fit này và dùng pooled.
2. **Điều kiện ủng hộ duy nhất quá chặt trên cohort hiện tại.** Với Fixed + F36 bỏ A1, impostor veto chặn đúng ca nhận nhầm `6eb8bd81` nhưng bỏ cả bốn lượt đúng cũ. Ba lượt đúng chuyển sang `UNCERTAIN` vì detector ủng hộ người khác hoặc nhiều người. `1c4ca369` thành `UNKNOWN` do toàn bộ điểm dưới ngưỡng. Kết quả **0 nhầm** ở chính sách này đi cùng **0 lượt đúng**.
3. **Giữ margin trong OR vẫn cần phân bố hiệu chuẩn phù hợp.** Ngưỡng fit lại trên archive/calibration không giữ được hợp các lượt đúng đã thấy khi ghép hai quyết định cũ. Ở mốc 10%, OR mới giữ **1 · 0 · 0** trên Gallery và Fixed. Đây vẫn thấp hơn hai đối chứng ở khả năng giữ người quen.
4. **Chưa có dữ liệu để quyết định triển khai.** Bảy lượt gallery-unknown đều thuộc **một người, một ngày**, nên chỉ bổ sung một tình huống kiểm tra. Chưa chạy stress test thay đổi kích thước gallery và số reference, biến thể detector trên embedding V4, hay các hướng P5. U8 cần người lạ thật và phiên mới. Bản này là benchmark offline, checkpoint và mặc định web giữ nguyên.

Đã chạy **6 unit tests mới và 13 unit tests hồi quy**, xuất **11.616 dòng theo fold/giao thức** và **131 trace lượt tìm kiếm** gồm cả calibration. Đã kiểm tra các quyết định `KNOWN` của chế độ veto đều nằm trong tập chấp nhận của verifier đối chứng tương ứng.

[Code benchmark](scripts/benchmark_unknown_membership.py) · [Unit tests](tests/test_unknown_membership.py) · [JSON kết quả và đường membership](runtime/ensemble/open_set_december/membership_results.json) · [CSV tổng hợp](runtime/ensemble/open_set_december/membership_results.csv) · [Trace gallery, UUID và điểm từng người](runtime/ensemble/open_set_december/membership_diagnostics.json).

## 12. Vòng tiếp theo — Tách veto và dùng nhiều biểu diễn

**Đã chạy cho cả năm selector, giữ nguyên checkpoint, tiền xử lý và ngưỡng verifier.** Trên gallery gốc, dùng mốc hiệu chuẩn 10%, 25% và 50%. Phép giới hạn gallery được chạy riêng ở 25%. Cả hai giữ cách chia theo ngày, nhóm 11 lượt quen/lạ mô phỏng, 4 lượt cùng phiên và 7 lượt Huy ngoài gallery tách riêng.

### Kiến trúc và cấu hình thực chạy

```text
Raw đã kiểm tra → Selector hiện tại → ứng viên i*
              ↘ V3 64D / V4 192D / Features36
                → điểm từng danh tính → chuẩn hóa bằng archive → membership
                                    ↘ các điều kiện veto riêng
Ứng viên i* + verifier cũ đã pass  → veto đồng ý thì giữ tên, nếu vướng thì đo lại
```

- **V3/V4:** trích lại embedding với đúng pipeline cũ. V4 ghép ba embedding 64 chiều sau khi nhân căn trọng số 60/20/20. Đã kiểm tra tích vô hướng của cả hai embedding khớp ma trận điểm selector. Chạy so nearest reference và prototype theo phiên cho từng CNN.
- **Phối hợp cùng danh tính:** chuẩn hóa từng cột bằng mean/std từ cặp archive khác ngày và phiên. Lấy trung bình V3/V4 thành một điểm nhóm CNN. `multi_mean` lấy trung bình điểm nhóm CNN và điểm Features36. `multi_min` lấy điểm thấp hơn trong hai nhóm. Phép tính chỉ ghép điểm của **cùng một người**, sau đó mới lấy điểm lớn nhất trong kho để đo membership.
- **Tách veto:** với cùng ngưỡng detector ở mỗi fold, thử có bất kỳ người nào vượt ngưỡng, ứng viên vượt ngưỡng, và ứng viên vượt ngưỡng duy nhất. Bản hard-only chấm riêng bằng chứng impostor của ứng viên với ngưỡng riêng theo thang của nó. Gate chỉ giữ hoặc loại quyết định đã pass của verifier cũ. Ngưỡng detector được chọn ở cấp query trên tập calibration, trước khi ghép verifier.

### Kết quả chính

Ở mốc hiệu chuẩn **25%** trên gallery gốc, detector đứng riêng cho số lượt vượt ngưỡng như sau. Hai cột lần lượt là **quen/lạ mô phỏng**, mỗi nhóm 11 lượt.

| Biểu diễn / detector | Quen pass | Lạ pass |
| --- | ---: | ---: |
| V3 nearest hoặc prototype phiên | 2/11 | 2/11 |
| V4 nearest hoặc prototype phiên | 1/11 | 1/11 |
| Features36 nearest | 4/11 | 3/11 |
| Chỉ điểm hard impostor của F36 | 5/11 | 4/11 |
| Hard impostor kết hợp absolute và genuine, bản trước | 5/11 | 5/11 |
| **Multi-mean** | **3/11** | **1/11** |
| **Multi-min** | **4/11** | **2/11** |

**Điều kiện làm mất lượt đúng là yêu cầu detector ủng hộ đúng tên.** Ở Fixed Z + bỏ A1, cùng ngưỡng GMD đời trước, chỉ yêu cầu có người trong kho pass giữ **2 đúng · 1 nhầm · 0 sai tên quen**. Yêu cầu tên ứng viên pass giảm về **0 · 0 · 0**. Siết tiếp thành chỉ một người pass cho cùng kết quả. V4 + capped cũng từ **3 · 0 · 0** khi chỉ kiểm tra toàn kho xuống **0 · 0 · 0** khi buộc trùng tên. Điểm impostor đứng riêng, gắn vào Fixed + bỏ A1, cho **0 · 1 · 0**.

| Cấu hình hệ thống ở mốc 25% | Quen đúng | Lạ gán nhầm | Quen sai tên |
| --- | ---: | ---: | ---: |
| Fixed hoặc Gallery + bán kính, đối chứng | 4/11 | 1/11 | 0/11 |
| **Fixed hoặc Gallery + bán kính + multi-min kiểm tra ứng viên** | **3/11** | **0/11** | **0/11** |
| V4 + capped, đối chứng | 3/11 | 0/11 | 0/11 |
| V4 + capped + multi-min kiểm tra ứng viên | 3/11 | 0/11 | 0/11 |
| V3 + verifier, các biến thể mới | 0/11 | Tùy cấu hình | Tùy cấu hình |
| Features36 chọn ứng viên + bỏ A1, đối chứng | 3/11 | 4/11 | 1/11 |
| Features36 chọn ứng viên + bỏ A1 + multi-mean kiểm tra toàn kho | 2/11 | 0/11 | 0/11 |

**Ca đã tách được:** với `6eb8bd81`, multi-min ủng hộ Toàn khi có Toàn trong kho. Điểm khoảng **1,800**, vượt ngưỡng **1,718**. Khi bỏ Toàn, điểm cao nhất toàn kho còn **1,681**, dưới ngưỡng. Với `72e8f501`, multi-min vẫn loại cả ca quen lẫn ca lạ mô phỏng. Ở ca quen, Tài có điểm **1,762**, thấp hơn ngưỡng **1,873**. Vì vậy phối hợp biểu diễn cải thiện một số ca, nhưng vẫn loại người quen có bằng chứng yếu ở một nhóm.

### Hạn chế và nguyên nhân chưa đạt

- **Đổi gallery làm thay đổi kết quả.** Khi giới hạn còn hai reference mỗi người, hoặc tối đa bốn người và hai reference mỗi người, em chạy lại selector và hiệu chuẩn ngưỡng riêng. Fixed + bán kính + multi-min giảm từ **3 · 0 · 0** xuống **2 · 0 · 0** ở cả hai biến thể. Việc thay reference ảnh hưởng cả tên đề xuất và bằng chứng membership. Trên bài cùng phiên, cấu hình này vẫn **0/4 đúng và 0/4 nhầm**. Bảy lượt Huy ngoài gallery vẫn không bị gán tên, bằng mốc đối chứng đã đạt trước đó.
- **Điểm hard impostor riêng chưa đủ mạnh.** Nó giảm số lượt lạ pass từ 5 xuống 4 trong bài detector đứng riêng, nhưng vẫn giữ lại ca gán nhầm khi ghép với Fixed + bỏ A1. Hai CNN dùng chung backbone và detector CNN đứng riêng có số pass quen/lạ bằng nhau tại mốc 25%, nên kết quả hiện tại ủng hộ việc tiếp tục kiểm tra bằng chứng phối hợp thay vì coi số nhánh là số quan sát độc lập.
- **Chưa có dữ liệu độc lập để học metric mới hoặc chốt ngưỡng.** Cross-session metric learning và phép thử trên người lạ thật vẫn chờ dữ liệu mới. Web giữ pipeline đang dùng. Các số hiện tại chỉ dùng chọn ứng viên đem đi kiểm chứng tiếp.

Đã chạy **9 bài kiểm thử membership**, gồm **3 bài mới**, và xuất **11.250 hàng kết quả theo fold/giao thức**. [Code vòng nhiều biểu diễn](scripts/benchmark_unknown_membership_multirep.py) · [JSON kết quả và trace](runtime/ensemble/open_set_december/membership_multirep.json) · [CSV tổng hợp](runtime/ensemble/open_set_december/membership_multirep.csv).
