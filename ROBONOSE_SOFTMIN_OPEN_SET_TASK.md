# TASK — Cải tiến phát hiện người lạ bằng Soft-min Membership

## 1. Mục tiêu và phạm vi

- Ưu tiên không gán tên người đã đăng ký cho người ngoài gallery; đồng thời giữ khả năng nhận đúng người quen.
- Pipeline nghiên cứu chính: **Fixed Z + BME → Radius + Margin → Multi-min / Soft-min Membership → quyết định open-set**.
- Giữ nguyên checkpoint, scaler, preprocessing, trọng số ensemble và BME promotion của pipeline hiện tại. Không retrain CNN, không mở rộng Top-K danh tính, không đổi tên ứng viên trong verifier.
- Tái sử dụng code và trace từ `scripts/benchmark_unknown_membership_multirep.py`, `scripts/benchmark_unknown_membership.py`, `scripts/benchmark_open_set_next.py` và các artifact local liên quan. Không ghi đè benchmark cũ hoặc sửa mặc định web.
- Mốc so sánh ở calibration FPIR 25%, khác phiên, mỗi nhóm 11 lượt: Fixed + radius + margin `4 · 1 · 0`; Fixed + radius + multi-min candidate veto `3 · 0 · 0`; V4 + capped + margin `3 · 0 · 0`. Mục tiêu khảo sát là ít nhất `4 · 0 · 0`, **không phải kết quả cam kết**. V4 + capped là đối chứng đơn giản để đưa sang kiểm chứng độc lập.
- Không dùng các UUID test hoặc nhãn thật để chọn quy tắc inference. Không lặp lại GMD buộc ứng viên được ủng hộ duy nhất, vì điều kiện này đã loại cả các lượt đúng. Không thêm Mahalanobis, EVM, gate động hoặc hard impostor trong task này.

## 2. Kiến trúc tổng thể

```mermaid
flowchart TD
    Q[Raw trial: baseline 60 và exposure 120, 6 kênh] --> QC{QC hợp lệ?}
    QC -->|Không| INV[INVALID: đo lại]
    QC -->|Có| P[Tiền xử lý và encoder đóng băng]
    P --> V3[V3 embedding 64D]
    P --> V4[V4 embedding 192D]
    P --> F[Features36]
    V3 --> R[Fixed Z + BME selector]
    V4 --> R
    F --> R
    R --> C[Candidate identity i_star]
    C --> RV[Radius + signed margin verifier cũ]
    F --> RV
    V3 --> E[Điểm từng identity, chuẩn hóa cố định]
    V4 --> E
    F --> E
    G[Gallery đăng ký hợp lệ] --> E
    G --> R
    G --> RV
    E --> M[Multi-min hoặc Soft-min cùng identity]
    M --> D[Membership của candidate và toàn gallery]
    RV --> J[Quyết định kết hợp]
    D --> J
    CAL[Ngưỡng đã hiệu chuẩn end-to-end offline] --> J
    J -->|Cả hai pass| K[KNOWN: xác nhận candidate]
    J -->|Toàn kho thiếu bằng chứng| U[UNKNOWN hoặc no-match]
    J -->|Bằng chứng yếu hoặc mâu thuẫn| X[UNCERTAIN: đo lại]
```

Calibration là bước offline, không phải tầng tự học ngưỡng trong lúc inference. QC, gallery trống và thiếu calibration phải có trạng thái riêng. Benchmark trước hết chấm `KNOWN` so với `NO_NAME`; không tự diễn giải mọi reject thành người lạ thật. Chỉ tách UNKNOWN/UNCERTAIN bằng vùng điểm đã hiệu chuẩn độc lập nếu dữ liệu đủ.

## 3. P0 — Tái lập đúng pipeline và baseline

1. Đọc manifest và trace của `membership_multirep.json`, `next_verification.json`, `amev_fpir_0.25.json`; xác định chính xác hàm score radius, signed margin, aggregation theo identity, chuẩn hóa archive và ngưỡng cũ của từng fold.
2. Tái lập ba baseline nêu ở mục 1 trên đúng 11 query paired khác phiên, 4 query cùng phiên ngày 4/12 và 7 query Huy ngoài gallery ngày 4/12. Chấm ba nhóm riêng biệt.
3. Đối chiếu từng UUID, candidate, gallery, score, margin, membership và quyết định. Nếu không khớp thì tìm nguyên nhân trước khi so sánh hướng mới. Không thay protocol để ép khớp số liệu.
4. Đối chiếu khác biệt F36 nearest ở hai vòng GMD (5·4 và 4·3 lượt pass ở calibration 25%) nếu ảnh hưởng đến adapter. Không gộp hai cách calibration thành cùng một baseline.

## 4. Hợp đồng điểm số

Với query `q`, gallery `G`, mỗi danh tính `i` có tập reference `G_i`. Dùng đúng score aggregation của vòng multi-representation đã chạy. Đối chứng nearest-reference dùng điểm tốt nhất trên reference hợp lệ của từng identity. Không dùng score đã BME promote làm confidence.

```text
S3(q,i) = identity score V3 theo pipeline cũ
S4(q,i) = identity score V4 theo pipeline cũ
SF(q,i) = identity score F36 theo pipeline cũ (điểm cao = gần)
Zj(q,i) = (Sj(q,i) - mu_j) / max(sigma_j, eps_j)
C_i     = (Z3(q,i) + Z4(q,i)) / 2
F_i     = ZF(q,i)
Mmin_i  = min(C_i, F_i)
Mmean_i = (C_i + F_i) / 2
```

`mu_j`, `sigma_j` và sàn scale lấy từ archive/fit hợp lệ, đóng băng theo protocol hiện hành. Nếu code chuẩn hóa ở cấp pair trước khi aggregation thì giữ đúng thứ tự cũ để tái lập. Không z-score theo query/gallery test. Xác minh tích vô hướng của embedding V3/V4 khớp selector cũ; V4 ghép 3 embedding 64D nhân căn trọng số 60/20/20. V3 và V4 cùng backbone nên được gộp thành một nhóm CNN, không coi là hai bằng chứng độc lập.

Radius verifier dùng đúng công thức một số hiện hành và ngưỡng đã tái lập:

```text
rscore_i = old_radius_score(q,i,G)
rmargin_i = rscore_i - max_{j != i} rscore_j
V(q,i) = (rscore_i >= t_radius) AND (rmargin_i >= t_margin)
```

Nếu code cũ định nghĩa signed margin khác, giữ chính xác hàm cũ thay cho công thức minh họa; không tái định nghĩa baseline. `i_star` luôn do Fixed Z + BME đề xuất. Thiếu score, tie hoặc margin không khả dụng được xử lý theo hợp đồng cũ/fail closed.

## 5. P1 — Hiệu chuẩn Multi-min theo quyết định cuối (ưu tiên chạy đầu tiên)

Giữ nguyên Radius + Margin và mọi điểm Multi-min hiện tại. Thay đổi duy nhất là cách chọn ngưỡng membership: thay vì tối ưu số lượt membership pass của detector đứng riêng, tối ưu số lượt hệ thống thực sự gán đúng tên dưới giới hạn FPIR.

```mermaid
flowchart LR
    C[Calibration query và gallery] --> V[Radius + Margin cố định]
    C --> M[Multi-min score của candidate]
    V --> A[Mask verifier pass]
    M --> T[Quét ngưỡng membership tau]
    A --> D[Accept nếu cả hai pass]
    T --> D
    D --> E[TPIR, FPIR, known wrong accept]
    E --> B[Chọn tau và đóng băng]
    B --> H[Held-out test]
```

```text
G(q) = max_i Mmin_i(q)
Accept(q,tau) = V(q,i_star) AND (Mmin_i_star(q) >= tau)
```

Điều kiện membership của candidate đã bao hàm việc có ít nhất một người trong gallery pass; không thêm điều kiện unique pass. `G(q)` được lưu để phân tích membership-only và lý do từ chối, không dùng để tự đổi ứng viên.

- Dùng các ngưỡng quan sát trên calibration candidate scores (bao gồm các điểm biên accept-all-membership/reject-all và quy tắc tie cố định).
- So với Multi-min cũ dùng ngưỡng detector-only, giữ nguyên toàn bộ score và verifier. Chọn ngưỡng tối đa số known nhận đúng với FPIR calibration không vượt target và 0 known wrong accept trên calibration (như vòng mới). Khi hòa ưu tiên ít false accept hơn, rồi ngưỡng chặt hơn.
- Thử các target 0%, 10%, 25%, 50% để đối chiếu; không xem đó là tiêu chuẩn production. Với calibration không đủ known/unknown, báo unavailable.
- P1 giữ ngưỡng verifier cũ nên chỉ có thể giữ hoặc loại một quyết định verifier đã pass. Không thể cứu query bị radius verifier loại; TPIR tối đa không vượt baseline radius của chính fold. Không hạ ngưỡng verifier ở bước này.

Pseudocode:

```python
for fold in existing_protocol:
    cal, test = build_disjoint_cases(fold)
    verifier = reproduce_old_verifier(fold, cal)
    cal_rows = score_cases(cal, verifier, frozen_multimin)
    tau = calibrate_final_accept(cal_rows, target_fpir,
                                 max_known_wrong_accept=0)
    freeze(verifier, tau)
    test_rows = score_cases(test, verifier, frozen_multimin)
    evaluate(test_rows, tau)
```

## 6. P2 — Soft-min Membership

Chỉ thay phép min cứng bằng soft-min để hạn chế một nhóm đặc trưng yếu làm mất toàn bộ bằng chứng. Không thay score gốc, selector hoặc radius verifier trong ablation đầu.

```mermaid
flowchart TD
    V3[Z V3 của identity i] --> C[CNN mean]
    V4[Z V4 của identity i] --> C
    F[Z F36 của identity i] --> S[Weighted Soft-min]
    C --> S
    S --> I[Membership score của identity i]
    I --> G[Max qua gallery để chẩn đoán]
    I --> V[Score của candidate cố định]
    V --> A[Radius verifier AND membership]
    T[Ngưỡng end-to-end đã khóa] --> A
```

Với `beta > 0` và trọng số dương tổng bằng 1:

```text
Msoft_i = -log(wC * exp(-beta*C_i) + wF * exp(-beta*F_i)) / beta
```

Tính ổn định số học bằng `logsumexp`:

```python
from scipy.special import logsumexp
import numpy as np

def softmin(cnn, f36, beta, w_c=0.5):
    assert 0 < w_c < 1 and beta >= 0
    w_f = 1.0 - w_c
    if beta == 0:
        return w_c * cnn + w_f * f36
    return -logsumexp([np.log(w_c) - beta * cnn,
                       np.log(w_f) - beta * f36]) / beta
```

- Với beta → 0, tiến tới weighted mean; beta → vô cùng, tiến tới min cứng. Soft-min hữu hạn nằm giữa min và weighted mean, **không tự bảo đảm giảm FPIR**; phải hiệu chuẩn lại ngưỡng.
- Bản chính ban đầu giữ `wC = wF = 0.5`. Khảo sát nhỏ `beta ∈ {1, 3}` cùng hai đối chứng min và mean. Đây là cấu hình thử, không phải tham số đã xác nhận. Chọn beta trên archive/inner validation rồi khóa trước outer calibration. Nếu không đủ inner data, công bố từng variant cố định như khảo sát, không chọn theo test.
- Không cho điểm CNN của người A bù F36 của người B. Tính soft-min riêng từng danh tính rồi mới lấy max toàn kho hoặc score của candidate.
- Dùng chính quy tắc calibration end-to-end ở P1; giữ cùng ngưỡng Radius + Margin khi so P1/P2. Báo thêm chênh lệch `C_i - F_i`, membership trước/sau và nguyên nhân pass/reject.
- Theo dõi cả known và pseudo-unknown của `6eb8bd81`, `72e8f501` để kiểm tra liệu giảm độ nghiêm ngặt có làm lọt lại người lạ. Chỉ dùng UUID làm chẩn đoán offline. Không chọn beta/ngưỡng bằng các ca này.

## 7. P3 — Nhiều reference cùng danh tính (chỉ khi P1/P2 chưa đủ)

Mục tiêu: hạn chế việc một reference tình cờ rất giống người lạ tạo điểm membership cao. Không mở rộng Top-K danh tính; chỉ xét các reference của từng identity. Dùng điểm pair đã chuẩn hóa cố định như P0.

```mermaid
flowchart LR
    Q[Query] --> P[Điểm V3 V4 F36 tới từng reference]
    G[Reference theo identity và session] --> P
    P --> F[Soft-min cùng reference]
    F --> S[Gộp điểm trong từng session]
    S --> B[Session tốt nhất]
    S --> A[Trung bình điểm các session]
    B --> H[Membership nhiều reference]
    A --> H
    H --> V[Candidate membership AND radius verifier]
```

Đầu tiên thêm ablation **same-reference fusion** để tách hiệu quả khỏi việc nhiều session. Tính `C(q,r)`, `F(q,r)` theo từng reference `r`, sau đó `m(q,r)=softmin(C(q,r),F(q,r))`. So với baseline fusion ở cấp identity (các nhánh có thể lấy reference tốt nhất khác nhau của cùng một người).

Tiếp theo gộp theo session:

```text
s_i,s = max_{r thuộc identity i và session s} m(q,r)
best_i = max_s s_i,s
avg_i = mean_s s_i,s
Mmulti_i = (1-alpha)*best_i + alpha*avg_i
```

- So alpha=0 (same-reference best) với alpha=0.5 (khảo sát cố định); chọn trên archive/inner split nếu có. Ghi số session, số reference từng session, best/mean/spread. Không đưa query vào reference của chính nó.
- Nếu chỉ có một session, `best_i = avg_i`, fallback tự nhiên về same-reference best; báo cờ thiếu bằng chứng chéo phiên, không giả lập session mới. Tập enrollment ít mẫu không được tự hạ ngưỡng.
- Session có nhiều reference không được tính nhiều lần ở phép trung bình qua session. Stress test số reference để xem tác động của max trong session.
- Hiệu chuẩn lại toàn bộ policy như P1, không tái dùng ngưỡng soft-min của aggregation khác. Dừng nếu không có lợi ích tại cùng FPIR hoặc mất nhiều known.

## 8. Giao thức đánh giá và chống leakage

```mermaid
flowchart TD
    A[Archive tháng 11] --> F[Fit scale và chọn variant bằng inner validation]
    D[Tháng 12: outer fold giữ riêng ngày và phiên] --> C[Calibration các ngày còn lại]
    D --> T[Held-out test]
    F --> P[Chọn ngưỡng final decision trên calibration]
    C --> P
    P --> Z[Freeze tham số và ngưỡng]
    Z --> R[Chấm test]
    T --> R
    R --> O[Metrics và trace theo UUID]
```

- Giữ đúng 11 query khác phiên, mỗi query chạy known (identity thật có trong gallery) và pseudo-unknown (loại toàn identity thật rồi chạy lại selector và tất cả score phụ thuộc gallery). Giữ cùng UUID và gallery policy để đối chiếu. Các tình huống paired không phải người độc lập.
- Ngày test không xuất hiện trong fit/calibration gallery hoặc lựa chọn hyperparameter; loại trùng UUID/hash, session test khỏi calibration. Enrollment gallery test theo đúng protocol cũ. Không fit scaler từ test. Không tái sử dụng threshold của outer test.
- Bốn query cùng phiên 4/12 được chấm riêng, hiệu chuẩn từ 1–3/12. Bảy lượt Huy ngoài gallery 4/12 chấm riêng với gallery đã xác minh không chứa Huy; không dùng chọn ngưỡng, không gọi là người lạ thật nếu chưa kiểm tra train backbone.
- Stress test gallery gốc, tối đa 2 reference/người, và tối đa 4 người × 2 reference/người theo quy tắc đã chạy; dùng cùng selection seed/policy cho các phương pháp. Chạy lại selector, hiệu chuẩn riêng cho mỗi chế độ; báo rõ query nào không còn true identity và mẫu số. Không coi thiếu reference đúng do giới hạn gallery là known nhận sai.
- Chỉ khi P1–P3 cho bằng chứng khả quan mới thử mở rộng sang Gallery Z + BME hoặc các selector còn lại (đánh giá riêng); V4 + capped luôn giữ làm đối chứng. Không quét tất cả tổ hợp nếu không cần thiết.
- Nếu cần điều chỉnh ngưỡng Radius + Margin để vượt trần TPIR của verifier cũ, mở **P4 riêng**: giữ cấu trúc score+margin, chuẩn hóa slack từ fit, chọn một tham số chung cho verifier và membership trên inner/calibration; đánh giá full policy ở cấp query. Không trộn với ablation giữ verifier cố định. Chỉ làm nếu P1–P3 có cơ sở, và không hạ ngưỡng tùy ca test.

## 9. Thứ tự thực nghiệm và nghiệm thu

| ID | Cấu hình | Câu hỏi cần trả lời |
|---|---|---|
| T0 | V4 + capped + margin | Đối chứng ít false accept |
| T1 | Fixed + radius + margin | Đối chứng verifier không gate |
| T2 | Fixed + radius + Multi-min cũ | Tái lập 3·0·0 ở mốc 25% |
| T3 | T2 + end-to-end membership calibration | Thay cách calibration có giữ thêm known? |
| T4 | T3 thay Multi-min bằng Soft-min | Bù trừ có kiểm soát có tốt hơn min? |
| T5 | T4 same-reference fusion | Hai nhóm cùng khớp một reference có hữu ích? |
| T6 | T5 + nhiều session reference | Có giảm tình cờ khớp người lạ? |
| T7 | Hiệu chuẩn lại cả verifier và membership (có điều kiện) | Có vượt trần verifier cũ mà không tăng false accept? |
| T8 | Stress test gallery và kiểm chứng độc lập | Có ổn định ngoài bộ khảo sát? |

Chạy T0–T4 trước, T5/T6 nếu cần, T7 chỉ có điều kiện. Không ghép đồng thời tất cả thay đổi rồi mới đo.

```text
TPIR = known_correct / N_known
FPIR = unknown_false_accept / N_unknown
known_wrong_accept_rate = known_wrong_accept / N_known
FNIR = 1 - TPIR
```

Báo từng fold và tổng, counts thay vì chỉ tỷ lệ, calibration target và FPIR test thực tế. Tách membership-only false-pass khỏi FPIR gán tên, báo known rejected, retry/uncertain, invalid, no-candidate. Các query ngoài protocol phải ghi lý do loại. Xuất trade-off TPIR–FPIR cùng số known sai tên; không chọn reject-all vì 0 lỗi.

Tiêu chí development: ưu tiên không tăng unknown false accept và known wrong accept, giữ hoặc tăng known đúng so với T0/T2. Mục tiêu `>=4 · 0 · 0` trên 11 paired chỉ là mốc để khảo sát, không dùng tối ưu riêng từng UUID. Nếu không vượt được, giữ baseline đơn giản hơn và báo thất bại rõ ràng. 0/11 không chứng minh FPIR bằng 0 ngoài thực tế.

## 10. Kiểm chứng thực tế và tích hợp

- Khóa pipeline và quy tắc hiệu chuẩn trước khi thu/chấm test độc lập. Thu người lạ thật chưa từng xuất hiện trong dữ liệu train/development và người quen ở nhiều ngày/phiên; có sự đồng ý của người tham gia. Tách danh tính unknown calibration và unknown test, kiểm tra trùng raw/UUID/identity. Không tự động đăng ký người lạ.
- Thu các reference enrollment theo quy mô dự kiến vận hành, kiểm tra nhiều phiên và số mẫu mỗi người. Thống nhất yêu cầu FPIR, TPIR, tỷ lệ đo lại trước khi test cuối. Báo độ bất định theo người/phiên; nhiều lượt cùng người không phải nhiều người độc lập.
- Chỉ tích hợp web khi có kết quả độc lập đạt tiêu chí đã thống nhất. Khi không đủ bằng chứng thì không hiển thị tên xác nhận; không gọi `UNCERTAIN` hoặc `INVALID` là người lạ đã được nhận diện chính xác. Không có calibration/artifact hợp lệ thì `UNCALIBRATED`/`RANKED_ONLY`.

## 11. Deliverables

```text
scripts/benchmark_unknown_softmin.py
tests/test_unknown_softmin.py
runtime/ensemble/open_set_december/softmin_results.json
runtime/ensemble/open_set_december/softmin_results.csv
runtime/ensemble/open_set_december/softmin_diagnostics.json
```

Mỗi trace ghi protocol, fold, query UUID, gallery manifest/reference/session IDs, candidate, raw score V3/V4/F36, fixed normalized score, CNN mean, min/mean/soft-min, beta/weights, radius/margin và ngưỡng, membership threshold, pass/reject từng tầng, final decision, true label chỉ offline. Ghi hash artifact, fit/cal/test counts, fallback, config và seed.

Unit tests tối thiểu: soft-min ổn định với score lớn; giới hạn beta=0 và min; monotonicity; ghép đúng identity/reference; session fallback; không leak query/held-out; pseudo-unknown bỏ toàn identity; ngưỡng end-to-end tính theo query; veto không tăng số accept khi giữ verifier; tie/missing/empty gallery; tái lập baseline và không trộn ba nhóm đánh giá.

**Thứ tự bắt buộc: tái lập → calibration end-to-end Multi-min → Soft-min → nhiều reference nếu cần → kiểm chứng độc lập. Không sửa production hoặc báo số liệu chưa chạy.**

## 12. Kết quả triển khai

**Soft-min β=3 đạt `3 · 0 · 0`, ngang V4 capped và Multi-min cũ ở target 25%. Chưa có cấu hình nào đạt `≥4 · 0 · 0`.** Giữ V4 capped làm mốc đối chứng. Kết quả là benchmark offline của tầng xác minh open-set, dùng ba nguồn điểm V3, V4 và Features36 với Fixed Z + BME đề cử ứng viên.

### Cấu hình đã chạy

1. Tái dùng model và chuẩn hóa Z đã lưu. Fixed Z + BME đề cử Top-1, sau đó Radius + Margin quyết định ứng viên có đủ điều kiện đi tiếp. Các nhánh membership chỉ có quyền chặn tên đó.
2. Lấy trung bình Z của V3/V4 thành nhóm CNN. Ghép CNN và Features36 với trọng số 0,5 mỗi nhóm. T3 dùng min, T4 dùng mean hoặc Soft-min `−log((exp(−β·CNN) + exp(−β·F36))/2)/β`, với β bằng 1 hoặc 3. T5 tính Soft-min trên cùng reference rồi lấy điểm cao nhất. T6 lấy điểm tốt nhất trong từng phiên, sau đó trộn 50% điểm phiên cao nhất với 50% trung bình giữa các phiên.
3. Hiệu chuẩn T3–T6 trên điểm của ứng viên ở các ngày còn lại. Chọn ngưỡng giữ nhiều lượt quen đúng nhất, giữ FPIR calibration trong target và có 0 lượt quen bị gán sai tên trên calibration. Nếu hòa, ưu tiên ít lượt lạ lọt hơn rồi ưu tiên ngưỡng chặt hơn. T2 dùng lại phép hiệu chuẩn chỉ theo detector của benchmark cũ.
4. Giữ riêng các lượt khác phiên, lượt cùng phiên ngày 4/12 và 7 lượt Huy ngoài gallery. Các lượt lạ giả lập trong nhóm ghép cặp được tạo bằng cách bỏ toàn bộ reference của danh tính truy vấn. Trong nhóm khác phiên, reference ngày và phiên giữ lại bị loại. Bảy truy vấn ngày 4/12 thiếu reference hợp lệ của chính người đó sau khi lọc, nên fold này có 0 cặp khác phiên. Lý do loại và UUID được lưu trong diagnostics.

### Kết quả khác phiên ngày 1–4/12/2026

Mỗi ô là **lượt quen đúng tên · lượt lạ bị gán tên · lượt quen bị gán sai tên**. Mẫu số lần lượt là 11, 11 và 11. Target ở đầu cột là FPIR tối đa trên calibration. Bảng hiển thị số lượt thực đo trên fold giữ lại.

| Cấu hình | Target 0% | Target 10% | Target 25% | Target 50% |
| --- | ---: | ---: | ---: | ---: |
| T0 V4 capped | 3 · 0 · 0 | 3 · 0 · 0 | 3 · 0 · 0 | 3 · 0 · 0 |
| T1 Fixed Z + BME, Radius + Margin | 4 · 1 · 0 | 4 · 1 · 0 | 4 · 1 · 0 | 4 · 1 · 0 |
| T2 Multi-min, calibration detector | 1 · 0 · 0 | 1 · 0 · 0 | 3 · 0 · 0 | 3 · 1 · 0 |
| T3 Multi-min, calibration cả luồng | 3 · 1 · 0 | 3 · 1 · 0 | 3 · 1 · 0 | 3 · 1 · 0 |
| T4 Mean | 1 · 0 · 0 | 2 · 0 · 0 | 2 · 0 · 0 | 2 · 0 · 0 |
| T4 Soft-min β=1 | 2 · 0 · 0 | 2 · 0 · 0 | 2 · 0 · 0 | 2 · 0 · 0 |
| T4 Soft-min β=3 | 3 · 0 · 0 | 3 · 0 · 0 | 3 · 0 · 0 | 3 · 0 · 0 |
| T5/T6 Cùng reference, β=1 | 2 · 0 · 0 | 2 · 0 · 0 | 2 · 0 · 0 | 2 · 0 · 0 |
| T5/T6 Cùng reference, β=3 | 3 · 0 · 0 | 3 · 0 · 0 | 3 · 0 · 0 | 3 · 0 · 0 |

T5 và T6 trùng nhau theo từng β ở bảng này. Với Soft-min β=3, TPIR thực đo là **27,3%**, FNIR **72,7%** và FPIR **0/11**. Riêng cổng membership có 3/11 lượt lạ qua ngưỡng trên điểm ứng viên. Radius + Margin chặn cả ba trong quyết định cuối. Trong 19 lượt không được gán tên, 6 dừng ở `UNCERTAIN`, 11 dừng ở `UNKNOWN` của verifier và 2 bị chặn bởi membership.

| Ngày giữ lại, target 25% | Cặp khác phiên | T0 V4 capped | T1 Fixed radius | T2 Multi-min cũ | T3 Multi-min cả luồng | T4 Soft-min β=3 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 1/12 | 7 | 2 · 0 · 0 | 3 · 1 · 0 | 2 · 0 · 0 | 2 · 1 · 0 | 2 · 0 · 0 |
| 2/12 | 2 | 1 · 0 · 0 | 1 · 0 · 0 | 1 · 0 · 0 | 1 · 0 · 0 | 1 · 0 · 0 |
| 3/12 | 2 | 0 · 0 · 0 | 0 · 0 · 0 | 0 · 0 · 0 | 0 · 0 · 0 | 0 · 0 · 0 |
| 4/12 | 0 | — | — | — | — | — |

### Cùng phiên và stress test gallery

| Nhóm ở target 25% | V4 capped | Fixed radius | Multi-min cũ | Soft-min β=3 |
| --- | ---: | ---: | ---: | ---: |
| Cùng phiên, 4 cặp ngày 4/12 | 1 · 0 · 0 | 0 · 0 · 0 | 0 · 0 · 0 | 0 · 0 · 0 |
| 7 lượt Huy ngoài gallery ngày 4/12, lượt bị gán tên | 0/7 | 0/7 | 0/7 | 0/7 |
| Khác phiên, tối đa 2 reference/người | 2 · 0 · 0 | 2 · 0 · 0 | 2 · 0 · 0 | 2 · 0 · 0 |
| Khác phiên, tối đa 4 người × 2 reference/người | 3 · 1 · 0 | 2 · 0 · 1 | 2 · 0 · 0 | 2 · 0 · 0 |

### Vì sao chưa đạt

- Cổng Radius + Margin xác nhận đúng tối đa 4 lượt quen khác phiên trong gallery gốc. Membership chỉ có quyền chặn, nên 7 lượt quen còn lại nằm ngoài khả năng cứu của T2–T6 với verifier này.
- Cặp gây xung đột cùng fold 1/12 là `711de148` (Tài, đã đăng ký) và `6eb8bd81` (lạ giả lập, được Fixed đề cử Tuấn). Cả hai qua Radius + Margin. Với Soft-min β=3, điểm lần lượt là **1,2526** và **1,6818**, ngưỡng là **1,8116**. Hạ ngưỡng đủ để nhận Tài sẽ cho ca lạ qua trước. Thứ tự điểm vẫn vậy với min, mean, Soft-min β=1 và các cấu hình ghép cùng reference đã thử.
- T3 cho thấy lỗi chuyển từ calibration sang test ngay ở target 0%. Ở fold 1/12, ngưỡng min hạ từ **1,7182** xuống **1,6057**, nên ca lạ điểm **1,6290** qua còn Tài điểm **1,0599** vẫn bị chặn. Tổng lượt quen đúng giữ ở 3/11.
- Chưa chạy T7 vì T4–T6 chưa tạo được khoảng điểm tách hai ca khó để làm căn cứ hiệu chỉnh verifier. T8 đã chạy hai cấu hình thu gọn gallery, còn test độc lập với người lạ mới chưa có. Kết quả `0/11` và `0/7` chỉ mô tả các lượt đã chạy. Cần thêm lượt khác phiên có reference hợp lệ, nhiều danh tính ngoài gallery và tập kiểm thử độc lập trước khi đánh giá để tích hợp.

Benchmark xuất 396 bản ghi theo fold/nhóm. Kết quả khớp 7 tổ hợp số tổng đã lưu. Kiểm tra thêm ở target 25% đối chiếu 60 quyết định ứng viên và xác nhận của V4/Fixed với benchmark trước, 37 điểm ứng viên/ngưỡng Multi-min với bản lưu, và xác nhận trên 2.442 dòng trace rằng tên chỉ được trả khi verifier cho qua. Ba unit test chuyên biệt đã qua.

- [Script benchmark](scripts/benchmark_unknown_softmin.py) và [unit test](tests/test_unknown_softmin.py)
- [Kết quả tổng hợp CSV](runtime/ensemble/open_set_december/softmin_results.csv), [kết quả từng fold, từng mẫu và đường quét ngưỡng](runtime/ensemble/open_set_december/softmin_results.json), [diagnostics điểm thô, Z và reference](runtime/ensemble/open_set_december/softmin_diagnostics.json)
