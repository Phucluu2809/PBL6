# TASK — RoboNose: Cross-session Signal Correction + Open-set Verification

## 1. Mục tiêu và phạm vi

- Ưu tiên không gán danh tính đã đăng ký cho người ngoài gallery; tăng khả năng nhận đúng người quen khác phiên mà không đánh đổi bằng lỗi gán tên.
- Chuyển trọng tâm từ chỉnh ngưỡng/hậu xử lý sang kiểm tra và cải thiện thông tin đầu vào: **tiền xử lý giảm biến thiên khác phiên → đăng ký nhiều phiên → xác minh bằng lượt đo mới có chọn lọc**.
- Giữ nguyên checkpoint ResCNN64, kiến trúc V3/V4, Features36 và logic selector trong vòng đầu. Không retrain CNN, không thêm Triplet, Mahalanobis, Top-K hay gate học sâu. Không thay mặc định web.
- Các cơ chế hiệu chỉnh dưới đây là giả thuyết cần benchmark, không phải nguyên nhân drift đã được xác nhận.
- Đọc code/manifest và artifact local tương ứng với 5 báo cáo open-set, unknown membership, soft-min, selective verification, metric learning trước khi sửa. Không ghi đè kết quả cũ.

## 2. Kiến trúc đích

```mermaid
flowchart TD
    Q[Raw trial 6 kênh: baseline 60, exposure 120] --> QC{QC và phục hồi đạt?}
    QC -->|Không| I[INVALID: phục hồi và đo lại]
    QC -->|Có| F[Baseline diagnostics và trạng thái cảm biến]
    F --> P[Cross-session signal correction đã fit]
    P --> E[V3 64D / V4 192D / Features36]
    G[Gallery đăng ký nhiều phiên] --> R[Selector V4 hoặc Fixed Z + BME]
    E --> R
    E --> V[Verifier tương ứng]
    G --> V
    R --> C[Ứng viên nội bộ]
    C --> V
    V --> D{Bằng chứng open-set}
    D -->|Đủ khớp| K[KNOWN: xác nhận tên]
    D -->|Không khớp rõ| U[NO_MATCH: không tên]
    D -->|Chưa rõ| T[Phục hồi cảm biến rồi thu trial thứ hai]
    T --> F2[Cùng pipeline tiền xử lý và gallery]
    F2 --> M[Multi-trial verification]
    C --> M
    V --> M
    M -->|Đủ bằng chứng cùng identity| K
    M -->|Không đủ hoặc xung đột| X[NO_NAME / UNCERTAIN]
    A[Artifact fit và ngưỡng offline] --> P
    A --> V
    A --> M
```

Bản đầu chạy verifier cho mọi trial hợp lệ. Confidence Gate hai ngưỡng chỉ được bật lại sau khi điểm mới có khả năng phân biệt trên dữ liệu độc lập. Không bypass verifier để đạt TPIR cao hơn. UNKNOWN/NO_MATCH không đồng nghĩa đã chứng minh người đo là người lạ; giữ riêng UNCERTAIN, INVALID, EMPTY_GALLERY và UNCALIBRATED.

## 3. P0 — Khóa đối chứng và protocol

| ID | Pipeline | Khác phiên, target calibration 25% |
|---|---|---|
| B0 | V4 + capped + margin | 3 · 0 · 0 |
| B1 | Fixed Z + BME + Radius + Margin | 4 · 1 · 0 |
| B2 | Fixed Z + BME + Radius + Soft-min beta=3 | 3 · 0 · 0 |
| B3 | Selective G1 | 3 · 0 · 0; 19/22 vào MIDDLE, HIGH không hoạt động |

Ký hiệu: quen đúng · lạ bị gán tên · quen sai tên. Mỗi nhóm khác phiên có 11 tình huống; 4 cặp cùng phiên và 7 lượt Huy ngoài gallery chấm riêng. B0/B2 nhận đúng cùng ba lượt theo bảng tổng hợp người dùng. B0 là đối chứng chính, B2 kiểm tra độ ổn định khi gallery thay đổi. B1 là đối chứng để thấy trade-off; B3 chỉ tham chiếu routing.

- Tái lập từng UUID, candidate, ngưỡng, điểm và trạng thái từ `next_verification.json`, `membership_multirep.json`, `softmin_results.json`, `selective_results.json`, `metric_learning_results.json` trong `runtime/ensemble/open_set_december/` (đối chiếu đường dẫn thực tế). Ghi hash checkpoint/scaler, phiên bản preprocessing, gallery và điều kiện loại mẫu.
- Giữ leave-one-day/session-out đúng protocol cũ; mỗi raw query chạy known và pseudo-unknown bằng cách bỏ toàn bộ identity thật, chạy lại search. Không đổi cohort để làm đẹp số liệu. Fold test có 7/2/2/0 query khác phiên theo ngày 1–4/12; ghi rõ fold không có mẫu.
- Khi thay preprocessing, tái tạo feature của **cả query và reference** theo cùng version. Không đối sánh embedding cũ với embedding mới. Fit thống kê chỉ bằng archive/inner split hợp lệ; hiệu chuẩn ngưỡng trên calibration fold, không dùng held-out query/reference để fit tham số toàn cục. Enrollment hợp lệ là ngoại lệ cho việc xây gallery, không phải dữ liệu train ngầm.

## 4. P1 — Chẩn đoán raw signal, chưa sửa model

```mermaid
flowchart LR
    R[Raw và metadata] --> B[Baseline / pre-exposure]
    R --> E[Exposure]
    B --> F[QC và nuisance features]
    E --> D[Response features]
    F --> C[Phân tầng theo identity, ngày, phiên, kênh]
    D --> C
    C --> S[So cùng người cùng phiên / khác phiên / khác người]
    S --> H[Giả thuyết cần kiểm chứng]
    H --> A[Chọn đúng một hiệu chỉnh đầu tiên]
```

### 4.1. Manifest và thống kê mỗi trial

- Đọc timestamps, raw phase, sensor status, sample coverage, đơn vị, đường khí, session/day, thứ tự lượt đo, khoảng nghỉ, môi trường và thiết bị nếu metadata có. Không suy diễn trường thiếu. Kiểm tra clipping, missing, flatline, bất thường thời gian và carry-over giữa các trial có thứ tự xác thực.
- Với từng kênh A0–A3, BME gas, RH: baseline median/mean, MAD, std, robust slope, chênh hai nửa baseline, chênh pre30 với mốc baseline cũ, noise ngắn hạn, tỷ lệ chạm floor. BME dùng log khi giá trị hợp lệ. Nếu có WAIT_EXPOSURE, kiểm tra đường khí và coverage; nếu không có recovery phase thì ghi unavailable, không suy diễn phục hồi từ exposure.
- Exposure: median 4 đoạn 30 điểm, Q90−Q10, slope, peak, early/late mean, độ ổn định hình dạng. So trên raw-response và sau từng tầng chuẩn hóa. RH có thể là biến môi trường lẫn tín hiệu mang thông tin; không loại RH hoặc BME theo giả định.
- Xuất plot từng kênh của các ca khó `711de148`, `6eb8bd81`, `72e8f501`, `23a4ca54`, `379c91a7` cùng reference thật và impostor gần nhất; trace cả known/pseudo-unknown. Các UUID chỉ phục vụ chẩn đoán, không dùng điều khiển inference.

### 4.2. Đo khả năng phân biệt thực sự

Tại mỗi tầng (raw response, sau baseline/std, sau affine bridge, F36, V3, V4), tính khoảng cách cùng người và khác người trên đúng metric của tầng, giữ cùng cặp đối chiếu.

```text
D_same_session  = khoảng cách cùng người, khác trial, cùng phiên
D_cross_session = khoảng cách cùng người, khác ngày/phiên
D_other_matched = khoảng cách khác người, ưu tiên điều kiện đo tương đương
rho             = median(D_cross_session) / max(median(D_other_matched), eps)
sep(q)          = d_nearest_wrong_identity(q) - d_true_identity(q)
```

Với cosine dùng `d=1-cosine` cho chẩn đoán. Báo cả phân bố, phân vị, tỷ lệ sep>0, Top-1, oracle verifier và độ chồng lấn genuine/hard impostor; không kết luận từ trung vị đơn lẻ. Cân bằng theo identity/phiên; không coi cặp dùng chung trial là quan sát độc lập. Nếu identity và ngày bị confound (không có người chéo ngày hoặc nhiều người cùng ngày), ghi không định danh được hiệu ứng phiên thay vì fit session correction tùy ý.

Kiểm tra association giữa baseline level/noise/slope/RH/thứ tự đo và sai lệch `sep` trên archive/inner validation. Chỉ chọn correction nếu có bằng chứng ngoài fold; so đối chứng negative-control (không correction) và loại phiên/kênh theo lý do QC đã khai báo, không loại ca khó theo nhãn.

## 5. P2 — Cross-session Signal Correction (ưu tiên chính)

### 5.1. Hợp đồng đầu vào và thứ tự

Tái lập đúng các front hiện hành, không ép V3/V4/F36 dùng cùng công thức. Với F36 `pre30/std_base` và các nhánh có std normalization, công thức chẩn đoán điển hình:

```text
g_c(x) = log(x) với BME gas hợp lệ; identity với analog/RH
b_c    = median(g_c(pre30 hợp lệ cùng đường khí)); fallback theo front cũ
sigma_c = std(g_c(BASELINE))
r_c(t)  = g_c(E_c(t)) - b_c
u_c(t)  = r_c(t) / max(sigma_c, floor_c)
```

Sàn F36 theo báo cáo metric: analog 0,000375 V; log BME 0,001; RH 0,05 điểm phần trăm. Không dùng công thức này thay cho V3/V4 nếu code khác. Kiểm tra baseline, affine map median/IQR, scaler encoder và scaler F36 đúng phiên bản. Giữ 6 kênh × 120 exposure và thứ tự kênh.

```mermaid
flowchart TD
    Q[Raw hợp lệ] --> B[Front cũ: baseline và domain log/linear]
    B --> C[Correction có điều kiện, một biến thể mỗi lần]
    C --> N[Chuẩn hóa response phù hợp front]
    N --> A[Affine bridge fit trên archive]
    A --> S[Scaler tương thích checkpoint]
    S --> V[V3 / V4 / F36 đóng băng]
    V --> M[Recompute gallery và raw score]
    M --> K[Recalibrate verifier và benchmark]
```

### 5.2. Các biến thể nhỏ cần thử

**C0 — Original:** chạy nguyên front cũ. Kiểm tra tái lập điểm trước khi sửa.

**C1 — Robust baseline noise scale:** chỉ khi P1 cho thấy std bị lệch do spike/noise hoặc chạm floor thường xuyên. Thử trên front có std normalization; giữ mốc b và mọi bước khác.

```text
sigma_robust_c = 1.4826 * median(abs(g_c(B) - median(g_c(B))))
u_C1_c(t)      = r_c(t) / max(sigma_robust_c, floor_c)
```

So robust scale với std cũ; MAD bằng 0 không được chia 0. Fit/kiểm tra floor và bridge trên archive; không tự nới floor theo từng query để cứu người. C1 có thể làm tăng biên độ nhiễu hoặc thay đổi đặc trưng danh tính, phải kiểm tra.

**C2 — Baseline drift guard:** chỉ khi P1 xác nhận baseline slope dự báo được nuisance ở exposure. Ước lượng slope robust trên baseline hợp lệ với thời gian thực, không fit slope trên exposure rồi trừ luôn đáp ứng mùi.

```text
v_c       = robust_slope(g_c(BASELINE), timestamps)
pred_c(t) = clip(v_c * (t - t_anchor), -cap_c, cap_c)
r_C2_c(t) = r_c(t) - gamma * pred_c(t)
```

`cap_c`, khoảng extrapolation tối đa và gamma fit/chọn trước từ archive/inner hoặc blank/standard đã thu; ngoài vùng đã xác nhận thì fallback C0 hoặc QC retry. So gamma=0 với một gamma đã khóa; không ngoại suy 120 s không giới hạn. Không chồng correction lên MLP guard sẵn có một cách mù quáng: chạy MLP cũ làm đối chứng, kiểm tra bỏ correction/MLP riêng và vị trí correction để tránh bù drift hai lần. Không có control hoặc bằng chứng dự báo drift thì hoãn C2.

**C3 — Reference-standard transfer:** chỉ khi có blank hoặc mẫu chuẩn ổn định thu trước trial, cùng thiết bị/đường khí và phiên đo. Blank dùng kiểm tra nền/carry-over; mẫu chuẩn có đáp ứng khác 0 mới dùng ước lượng gain.

```text
k_c(s)     = robust_response_of_standard_in_session_s
k_ref_c    = robust_response_of_standard_in_fit_sessions
gain_c(s)  = clip(k_ref_c / k_c(s), lower_c, upper_c)
r_C3_c(t)  = gain_c(s) * r_c(t)
```

Chỉ dùng tỷ số khi đơn vị, dấu, biên độ và QC mẫu chuẩn hợp lệ; gain cap và mức sai số fit bằng control, không dùng query test để tự chuẩn hóa theo cohort. Nếu không có control hợp lệ, C3 unavailable. Không suy ra gain từ mùi người hoặc từ cả batch query test.

**C4 — Kết hợp có điều kiện:** chỉ ghép C1 với C2 hoặc C3 nếu từng biến thể riêng có lợi ích ngoài fold và không tăng FPIR. Không quét tổ hợp hàng loạt.

### 5.3. Tương thích encoder và ablation

- Với mỗi front đã sửa, tái fit affine bridge đưa response về miền đầu vào encoder cũ bằng archive hợp lệ, giữ scaler/checkpoint encoder đóng băng; nếu F36 cần scaler mới thì là variant versioned riêng, fit archive, kiểm tra thứ tự. Không reuse normalization/radius/cap/soft-min scale đã lệch distribution mà không đánh giá.
- Báo hai phép so: (a) giữ nguyên tham số/ngưỡng cũ để đo tác động trực tiếp nếu đơn vị còn tương thích; (b) fit lại artifact khoảng cách/normalization cần thiết và calibration verifier theo đúng protocol để đo chính sách mới. Không so threshold số học giữa hai miền điểm khác nhau.
- Thứ tự chạy: C0 → C1 nếu có căn cứ → C2 nếu có căn cứ → C3 khi có control → C4 nếu cần. Mỗi lần một thay đổi. Dừng khi hiệu chỉnh giảm cả genuine lẫn impostor mà không cải thiện separation/TPIR tại cùng FPIR.

## 6. P3 — Thu dữ liệu và Multi-session Enrollment

```mermaid
flowchart LR
    A[Identity có đồng ý tham gia] --> S1[Enrollment phiên 1]
    A --> S2[Enrollment phiên 2 khác ngày]
    A --> S3[Enrollment phiên 3 khác ngày]
    S1 --> G[Gallery versioned]
    S2 --> G
    S3 --> G
    Q[Query phiên mới không dùng đăng ký] --> V[Search và verifier]
    G --> V
    U[Người ngoài gallery độc lập] --> V
```

Kế hoạch pilot đề xuất (không phải dữ liệu đã có): ưu tiên các danh tính hiện có thiếu reference khác phiên; mỗi người thu 3 phiên enrollment khác ngày × 2 trial hợp lệ, sau đó ít nhất 2 phiên query khác ngày × 2 trial. Thu thêm người ngoài gallery, ban đầu 10–20 danh tính, tách theo người thành nhóm development/calibration và nhóm test cuối; mỗi người đo ít nhất 2 phiên nếu khả thi. Pilot chỉ để phát hiện xu hướng, không đủ chứng nhận FPIR thấp. Thống nhất quy mô test cuối theo mức lỗi và độ tin cậy yêu cầu trước khi thu.

- Cùng thời lượng/đường khí/vị trí lấy mẫu theo protocol; có blank đầu phiên và giữa các lượt theo quy trình recovery, lưu timestamps, trạng thái thiết bị, RH và các biến môi trường nếu đo được. Luân phiên thứ tự người đo; không để tất cả người A đo ngày A và tất cả người B ngày B. Không ép người tham gia thay đổi sinh hoạt bất thường; ghi điều kiện nếu được đồng ý. Không lưu danh tính thật không cần thiết; dùng mã ID.
- Cố định số reference/identity khi so E0 (2 mẫu cùng phiên) với E1 (2 mẫu từ 2 phiên). E2 dùng 6 mẫu từ 3 phiên, so với 6 mẫu cùng phiên nếu có dữ liệu hợp lệ; tách hiệu ứng số lượng khỏi đa dạng phiên. Chạy nhiều selection seed cố định trước, không chọn gallery theo kết quả test. Không tự động thêm query được nhận diện vào kho.
- Mỗi cấu hình tạo lại selector, artifact radius/cap nếu cần, calibration và test trên đúng quy mô. Ghi identity coverage, session coverage, số reference và các query mất reference thật. Không gộp 7 lượt Huy của một ngày thành 7 danh tính độc lập.

## 7. P4 — Multi-Trial Verification cho vùng nhạy cảm

Mục tiêu: thu thêm bằng chứng từ người đang đo, không phải tính lại nhiều model trên cùng raw. Chỉ chạy khi có trial thực sự khác nhau của cùng một attempt/phiên có ghi thời gian, recovery và ground truth offline. Không ghép hai query tùy ý rồi gọi đó là đo lại thực tế.

```mermaid
flowchart TD
    Q1[Trial 1 qua QC] --> B[Baseline V4 capped hoặc Fixed Soft-min]
    B -->|Pass| K[KNOWN]
    B -->|Không khớp rõ đã hiệu chuẩn| U[NO_MATCH]
    B -->|Chưa rõ| R[Recovery và trial 2]
    R --> QC{QC trial 2 hợp lệ?}
    QC -->|Không| X[UNCERTAIN]
    QC -->|Có| C[Chấm cùng candidate của trial 1]
    C --> J{Candidate nhất quán và combined evidence đủ?}
    J -->|Có| K
    J -->|Không| X
```

- M0: một trial, verifier B0/B2. M1: hai trial đều pass cùng danh tính (đối chứng chặt, có thể làm giảm TPIR). M2: chỉ retry vùng chưa rõ; thử combined evidence để cứu ca trial 1 yếu nhưng trial 2 đủ bằng chứng. M3: nếu test độc lập cho thấy first-pass có người lạ lọt, thử hai trial bắt buộc cho mọi ca accept; không tuyên bố retry chỉ cho ca yếu sẽ chặn người lạ điểm cao.
- M2 giữ candidate i* từ trial 1; trial 2 selector phải ủng hộ cùng i*, nếu khác tên hoặc thiếu QC thì không gán tên. Tính absolute score và signed margin cho chính i* ở cả hai trial, dùng robust scale fit cố định. Với B2 bổ sung slack Soft-min, không dùng điểm BME promote.

```text
h_k = min(normalized_absolute_slack_k, normalized_margin_slack_k,
          normalized_membership_slack_k nếu B2)
H_pair = (h_1 + h_2)/2
accept_pair = same_candidate AND finite_valid_evidence
              AND min(h_1,h_2) >= t_floor AND H_pair >= t_pair
```

Anchor/scale và cặp ngưỡng lấy từ fit/calibration attempt-level; nếu ít dữ liệu thì cố định một sàn từ inner fit và chỉ hiệu chuẩn t_pair, hoặc báo unavailable. Không lấy max để chỉ cần một trial pass, không nhân xác suất vì hai lượt có tương quan. Trial 2 không được xuất tên mới khác trial 1. Giới hạn một lần retry trong pilot; hết lượt vẫn UNCERTAIN/NO_NAME. Không làm giả kết quả nếu chưa có dữ liệu pair.

Chấm theo attempt (một người sử dụng hệ thống gồm một hoặc hai trial), FPIR là tỷ lệ attempt unknown được gán bất kỳ tên; báo số lần retry, thời gian thật, invalid, known được cứu, false accept ở lượt đầu và sau retry, người/phiên độc lập. So M0/M1/M2 trên cùng tập attempt. Không đánh đồng số lần vào verifier với thời gian xử lý.

## 8. P5 — Khôi phục Selective Verification hai ngưỡng (có điều kiện)

Chỉ mở sau khi front/score mới có bằng chứng phân biệt tốt hơn. Giữ ý tưởng LOW / MIDDLE / HIGH, không ép HIGH hoạt động.

```text
A = absolute score của candidate trước promote
M = signed margin so với identity khác
h = min((A-a0)/sA, (M-m0)/sM)
if h < L:           NO_NAME (NO_MATCH nếu đã kiểm chứng riêng)
elif h >= H and high_enabled and minimum_verifier_pass: KNOWN
else:              verifier chính; nếu chưa rõ thì P4 retry
```

Các anchor a0,m0, scale dương sA,sM và L/H fit/hiệu chuẩn offline theo version mới. Trường hợp margin yếu nhưng toàn kho có mức khớp mạnh phải UNCERTAIN, không khẳng định UNKNOWN. Thiếu margin, tie, gallery không tương thích hoặc artifact thiếu thì fail closed. Nhánh HIGH phải giữ điều kiện absolute + margin tối thiểu, chứng minh có coverage và không tăng lỗi trên test độc lập; trước đó `high_enabled=false`. Kiểm tra FPIR toàn chính sách và số unknown lọt HIGH riêng, không suy ra an toàn từ 0 lượt đi HIGH.

## 9. Giao thức và tiêu chí nghiệm thu

```mermaid
flowchart TD
    A[Archive / control development] --> F[Fit correction, bridge, scaler cần thiết]
    A --> I[Inner validation: chọn variant trước]
    F --> Z[Freeze transform và model]
    I --> Z
    C[Calibration ngày/identity hợp lệ] --> T[Chọn ngưỡng theo query hoặc attempt]
    Z --> T
    T --> V[Freeze toàn policy]
    H[Held-out day development hoặc test độc lập đã khóa] --> R[Đánh giá]
    V --> R
    R --> O[TPIR FPIR FNIR, ranking, retry, trace]
```

| Test | Nội dung | Điều kiện |
|---|---|---|
| T0 | Tái lập B0–B3 | Bắt buộc trước sửa |
| T1 | Audit raw, QC, per-channel và separation | Bắt buộc |
| T2 | C1 với B0/B1/B2 | Có căn cứ noise scale |
| T3 | C2 với B0/B1/B2 | Có căn cứ drift, giới hạn extrapolation |
| T4 | C3, hoặc C4 nếu thích hợp | Có control/ablation riêng tốt |
| T5 | E0/E1/E2 enrollment | Cùng số mẫu khi so đa dạng phiên |
| T6 | M0/M1/M2 multi-trial | Có attempt thực, calibration riêng |
| T7 | Selective Verification score mới | Chỉ nếu có bằng chứng phân biệt |
| T8 | Freeze và test cuối trên người lạ thật | Bắt buộc trước web |

- Với development cũ, giữ target calibration 0/10/25/50% để so; đây không phải tiêu chuẩn vận hành. Dùng TPIR tại cùng hoặc thấp hơn FPIR, known sai tên không tăng, báo counts theo fold và từng nhóm. Ghi Top-1, oracle verifier, TPIR, FPIR, FNIR, abstain, invalid, coverage và retry; không bỏ query khó khỏi mẫu số mà không báo lý do. Với test cuối, thống nhất target trước; người lạ chưa từng train/development, tách nhóm calibration/test theo identity; người quen query khác phiên enrollment, không trùng UUID/raw hash.
- Mốc khảo sát: vượt `3 · 0 · 0`, hướng tới `>=4 · 0 · 0` trên 11 cặp cũ. Không tối ưu riêng UUID; mọi kết quả trên tập tháng 12 đã dùng nhiều vòng là exploratory. Nếu không vượt, giữ B0/B2, báo không cải thiện. Không chọn reject-all hoặc UNCALIBRATED làm thành công.
- 0/11 không chứng minh FPIR=0. Ví dụ nếu các attempt thực sự độc lập, 0 lỗi trên n attempt cho cận trên một phía 95% `1-0.05^(1/n)`; khoảng 299 attempt độc lập không lỗi mới có cận trên dưới 1%. Các lượt cùng người/phiên thường tương quan, cần thiết kế và báo độ bất định theo identity/phiên, không dùng công thức độc lập một cách máy móc.
- Không đưa vào web trước khi test độc lập đạt FPIR/TPIR/coverage đã thống nhất. Nếu mục đích là kiểm soát truy cập, không dùng mùi làm yếu tố xác thực duy nhất khi chưa được kiểm chứng.

## 10. Deliverables và kiểm thử

```text
scripts/audit_cross_session_signal.py
scripts/benchmark_cross_session_preprocessing.py
scripts/benchmark_multisession_enrollment.py
scripts/benchmark_multitrial_verification.py
tests/test_cross_session_preprocessing.py
tests/test_multitrial_verification.py
runtime/ensemble/cross_session_next/
  manifest.json
  signal_audit.csv
  separation_by_fold.csv
  correction_artifact.json
  preprocessing_results.json
  preprocessing_results.csv
  enrollment_results.json
  multitrial_results.json
  diagnostics.json
  plots/
```

Nếu code local đã có chức năng tương đương thì tái sử dụng, đặt tên adapter mới rõ ràng. Trace mỗi query/attempt: UUID, phiên, identity chỉ offline, gallery/reference IDs, raw QC, baseline/floor/slope/standard, correction và fallback, model/scaler hash, candidate, raw điểm từng nhánh, margin, threshold, route và lý do reject/accept. Lưu cả fit/cal/test manifest và seed. Không tạo số liệu cho biến thể chưa chạy; trạng thái `NOT_RUN` hoặc `UNAVAILABLE` phải có lý do.

Unit tests: tái lập C0; log domain hợp lệ; MAD zero/floor; slope cap và fallback; standard thiếu/sai dấu; shape 6×120; không leak day/session/query; feature version compatibility; remove toàn identity; enrollment cân bằng phiên; trial 2 trùng UUID hoặc sai candidate bị chặn; attempt metrics; thiếu artifact/gate HIGH tắt; không gán tên sai khi QC hoặc evidence unavailable.

**Thứ tự bắt buộc:** P0 → P1 → P2 theo bằng chứng → P3 song song thu dữ liệu → P4 khi có attempt thật → P5 có điều kiện → test độc lập. Chỉ mở metric learning mới nếu sau các bước trên còn overlap và có đủ dữ liệu độc lập. Không retrain chỉ để cải thiện bộ 11 lượt cũ.

## 11. Báo cáo triển khai

**C1 dùng MAD không cải thiện nhận diện khác phiên.** Bản chỉ đổi Features36 là biến thể C1 tốt nhất khi ưu tiên tránh gán tên sai, đạt **`2 · 0 · 0`**. B0 V4 capped giữ **`3 · 0 · 0`**. Khi đổi MAD trên front của V4, Top-1 tụt từ **6/11 xuống 1/11**, kể cả khi giữ Features36 cũ. Giữ **B0** làm mốc chính và **B2** làm mốc đối chiếu. Các số dưới đây là kết quả offline trên bộ tháng 12 đã dùng để phát triển.

### P0 — Tái lập và khóa dữ liệu

- Tái lập C0 trên cùng raw, gallery, ngày/phiên, scaler và checkpoint. Khớp **444 quyết định/điểm verifier** của B0–B2 trong `softmin_results.json` ở bốn target, **60 lượt** đối chiếu bổ sung với `next_verification.json`, **37 lượt V4** với benchmark metric, **37 bộ điểm Multi-min** với trace membership, và **37 quyết định G1** gồm cả route với trace Selective Verification.
- Giữ 11 lượt quen khác phiên, với tình huống lạ giả lập ghép theo từng UUID bằng cách bỏ toàn bộ danh tính thật. Fold 1–4/12 có lần lượt **7/2/2/0** lượt. Riêng 4/12 có **4 cặp cùng phiên** và **7 lượt Huy ngoài gallery**, báo riêng. UUID, hash raw, reference và những lượt loại bởi QC lưu trong manifest/diagnostics. Không dùng nhóm test để fit correction, bridge hay ngưỡng.

### P1 — Audit raw và tín hiệu trước khi sửa

- Audit **125 lượt × 6 kênh** đã qua loader. Tất cả có pre30 hợp lệ và raw RECOVERY. Trong số này, 91 lượt có thể liên kết với lượt ngay trước qua thứ tự metadata và đồng hồ cùng phiên, đủ để lưu khoảng nghỉ giữa các export. Raw audit không thấy timestamp không tăng, baseline phẳng hoàn toàn hay chạm rail số ADS trong các lượt đã nạp. Kiểm tra rail số chỉ phát hiện giá trị count ở biên, nên chưa kết luận được về bão hòa analog của module. Mức cuối recovery được ghi theo kênh để đối chiếu với baseline. Chưa có blank xác thực hoặc dấu attempt liên kết để kết luận về carry-over và hiệu quả phục hồi cho retry.
- Tín hiệu để thử C1 là độ lệch chuẩn hay chạm sàn trong tập **68 lượt fit tháng 11**. TGS2602 chạm sàn **60/68**, MQ135 #2 **67/68**, MQ3 #1 **34/68** và RH **45/68**. Trong 44 lượt đã nạp tháng 12, TGS2602 chạm sàn **0/44**, MQ135 #2 **20/44** và RH **30/44**. Sự khác nhau này cho phép khảo sát tác động của noise scale, chưa xác định được nguyên nhân vật lý của chênh lệch giữa tháng.
- Association giữa baseline và độ tách người được chấm mô tả trên **16 nhóm người–phiên** trong archive. Tín hiệu slope lớn nhất có `|Spearman| ≈ 0,42` cho MQ3 #2. Phân tích này chưa xác nhận slope baseline dự báo được phần drift riêng trong exposure trên phiên mới, vì exposure còn chứa đáp ứng mùi. Các bảng phân vị và độ tách lưu theo từng tầng, dùng cùng gallery ứng viên, so reference đúng gần nhất với người khác gần nhất. Số tổng hợp khoảng cách gộp lặp theo người–phiên, còn số lượt có gap dương đếm trên 11 query.

### P2 — Cấu hình thực chạy

```mermaid
flowchart LR
    A[Raw query và reference] --> B[Front V3 mean30/log_a023 nguyên bản]
    A --> C[Front V4 median60/std_base]
    A --> D[Front F36 pre30/std_base]
    C --> E[C1 thay std bằng MAD có sàn, giữ median60]
    D --> F[C1 thay std bằng MAD có sàn, giữ pre30]
    E --> G[Affine bridge từ archive]
    F --> G
    B --> H[Checkpoint và scaler encoder đóng băng]
    G --> H
    H --> I[Tạo lại feature của query và reference]
    I --> J[B0 capped / B1 Radius / B2 Soft-min]
```

- C1 giữ mốc baseline, domain log/linear và sàn, thay `std` bằng `1,4826 × MAD` đúng trên hai front std. Bridge fit ở phần archive sớm theo mốc hiện có. Bộ trích xuất V3 được đối chiếu bằng ma trận điểm y hệt C0. Mọi phép thay front dựng lại đặc trưng cho cả query lẫn reference.
- `C1_frozen` dùng MAD ở cả hai front, fit lại bridge để tương thích encoder và giữ scaler Features36, Z, cap, bán kính chung, scale membership và ngưỡng quyết định cũ. Bán kính theo danh tính vẫn dựng từ gallery theo công thức cũ. Đây là phép kiểm tra độ nhạy của hệ thống với front mới. `C1_refit` dùng cùng MAD nhưng fit lại scaler Features36 và các tham số phụ thuộc phân bố từ archive, rồi hiệu chuẩn verifier từng fold. Hai phép tách front `C1_v4_only` và `C1_f36_only` dùng cùng cách refit. Ma trận điểm selector của các front nằm ngoài phép tách được kiểm tra bằng so sánh chính xác.

| Gallery gốc khác phiên, target 25% | B0 V4 capped | B1 Fixed + Radius | B2 Fixed + Soft-min | Top-1 V4 / Fixed |
| --- | ---: | ---: | ---: | ---: |
| C0 front cũ | **3 · 0 · 0** | 4 · 1 · 0 | **3 · 0 · 0** | 6/11 · 8/11 |
| C1 cả hai front, giữ ngưỡng | 0 · 1 · 1 | 0 · 0 · 0 | 0 · 0 · 0 | 1/11 · 0/11 |
| C1 cả hai front, fit lại | 0 · 1 · 1 | 0 · 0 · 0 | 0 · 0 · 0 | 1/11 · 0/11 |
| C1 chỉ V4, fit lại | 0 · 1 · 0 | 1 · 0 · 0 | 0 · 0 · 0 | 1/11 · 2/11 |
| C1 chỉ Features36, fit lại | 2 · 0 · 0 | 2 · 0 · 0 | 2 · 0 · 0 | 6/11 · 6/11 |

Thứ tự mỗi ô là **quen đúng · lạ bị gán tên · quen sai tên**. Các target 0%, 10%, 25%, 50% đều đã chạy. Với B0 C1 refit cả hai front, ở 0%/10% số lỗi giảm về 0 nhưng vẫn **0 lượt quen đúng**. C1 chỉ V4 cũng chặn được lỗi B0 ở hai target thấp mà vẫn **0 lượt quen đúng**. C1 chỉ Features36 giữ `2 · 0 · 0` ở cả bốn target. Kết quả theo ngày, `TPIR/FPIR/FNIR`, số từ chối, oracle, margin, ngưỡng và lý do theo UUID nằm trong JSON/CSV.

| Kiểm tra 4/12 ở target 25%, B0 | Quen cùng phiên đúng | Lạ giả lập cùng phiên bị gán tên | Huy ngoài gallery bị gán tên |
| --- | ---: | ---: | ---: |
| C0 | 1/4 | 0/4 | 0/7 |
| C1 cả hai front, giữ ngưỡng | 0/4 | 0/4 | 1/7 |
| C1 cả hai front, fit lại | 0/4 | 0/4 | 0/7 |
| C1 chỉ V4 | 0/4 | 0/4 | 1/7 |
| C1 chỉ Features36 | 1/4 | 0/4 | 0/7 |

### Vì sao C1 chưa đạt

1. **Đổi scale trên front V4 làm yếu ngay khâu xếp hạng.** Số query có người đúng gần hơn đối thủ theo cosine V4 giảm **6/11 → 1/11**. Trung vị gap sau khi gộp theo bốn nhóm người–phiên chuyển từ **−0,012 sang −0,184**. Giữ Features36 cũ vẫn cho Top-1 V4 1/11, nên kết quả này đã xuất hiện trước bước xác minh bằng Features36.
2. **Điểm trung vị tốt hơn trên Features36 chưa đủ.** Khi C1 refit, gap trung vị theo nhóm của Features36 tăng từ **−0,511 lên −0,198** nhưng số query có gap dương giảm **6/11 → 4/11**. Ở phép chỉ sửa F36, V4 vẫn chọn đúng **6/11** như cũ. Oracle capped giảm **5/11 → 3/11** và xác nhận thực giảm **3/11 → 2/11**. Lượt bị mất là Toàn `6eb8bd81` khi có Toàn trong gallery.
3. **Ca Tài vẫn khó và xuất hiện lỗi mới.** Với MAD chỉ trên V4, B1 cứu Tài `711de148`, nhưng tổng B1 chỉ **1/11 đúng**. B0 khi thay cả hai front gán `72e8f501` của Tài thành Châu ở cả bản quen và bản lạ giả lập, kể cả sau khi fit lại tại target 25%. `23a4ca54` cũng đổi từ đề cử đúng Toàn sang Dương, và `379c91a7` đổi từ Tài sang Toàn trong B0. Đây là thay đổi ở điểm và thứ hạng, nên tinh chỉnh ngưỡng đơn thuần không khôi phục được toàn bộ ca đã mất.

Đồ thị đặt cùng ba raw trial cho mỗi UUID, gồm query, reference đúng và impostor gần nhất theo Features36 C0 trong gallery. Mỗi hình có sáu kênh trước và sau khi thay std bằng MAD, hiển thị response sau affine bridge. [Tài 711de148](runtime/ensemble/cross_session_next/plots/711de148.png) · [Toàn 6eb8bd81](runtime/ensemble/cross_session_next/plots/6eb8bd81.png) · [Tài 72e8f501](runtime/ensemble/cross_session_next/plots/72e8f501.png) · [Toàn 23a4ca54](runtime/ensemble/cross_session_next/plots/23a4ca54.png) · [Tài 379c91a7](runtime/ensemble/cross_session_next/plots/379c91a7.png)

### P3–P5 và trạng thái các nhánh có điều kiện

| Nhánh | Tình trạng và lý do |
| --- | --- |
| C2 baseline slope | Chưa chạy. Audit chỉ có tương quan mô tả, thiếu kiểm chứng slope dự báo drift trong exposure. Vì vậy chưa chốt gamma, cap hay chân trời ngoại suy. |
| C3 transfer / C4 kết hợp | Kho hiện có 201 metadata trial duy nhất, không có mẫu chuẩn đáp ứng khác 0 được định danh có cấu trúc và kiểm chứng. C3 chưa đủ dữ liệu. C4 chưa đủ điều kiện. |
| E0/E1 enrollment | Đã kiểm tra ba seed cố định, cùng số mẫu và cùng tập danh tính cho mỗi cặp thiết kế. Với 2 mẫu/người, chỉ **2 lượt test ngày 3/12** đủ gallery ghép so sánh, nhưng fold này có **0 lượt calibration** đủ gallery tương ứng. Không có fold nào chấm được một so sánh đã hiệu chuẩn. |
| E2 enrollment | Không có query test đủ cả hai gallery 6 reference/người theo thiết kế, gồm đối chứng 6 lượt cùng phiên và 2 lượt × 3 phiên. Chưa thu pilot mới. |
| M0/M1/M2 multi-trial | Có đối chứng một lượt B0/B2 trên giao thức tháng 12. Có mã kiểm tra điều kiện cặp M2 cho cùng candidate và recovery đã xác thực. Metadata không có `attempt_id` liên kết hai lượt đo. Chưa có ngưỡng attempt-level hoặc số liệu M0/M1/M2 trên cùng tập attempt. |
| P5 gate HIGH và test độc lập | Chưa bật HIGH với front mới. Chưa có tập người lạ thật độc lập hoặc dữ liệu mới để chọn cấu hình thay B0. |

**Kết luận triển khai.** Dừng C1 ở kết quả khảo sát, giữ B0 và B2. Ưu tiên thu reference chéo phiên và ghi attempt/recovery có liên kết. Nếu muốn mở C2/C3, bổ sung blank và mẫu chuẩn có đáp ứng đã biết để đo phần biến thiên ngoài danh tính. Giữ số reference cố định khi so đa dạng phiên, rồi khóa cấu hình trước bài test riêng với người lạ mới. Không đổi mặc định web hay nạp firmware.

### Mã, số liệu và kiểm thử

- [Audit tín hiệu](scripts/audit_cross_session_signal.py) · [Benchmark correction](scripts/benchmark_cross_session_preprocessing.py) · [Kiểm tra enrollment](scripts/benchmark_multisession_enrollment.py) · [Kiểm tra multi-trial](scripts/benchmark_multitrial_verification.py)
- [Manifest và hash](runtime/ensemble/cross_session_next/manifest.json) · [CSV raw audit](runtime/ensemble/cross_session_next/signal_audit.csv) · [Phân tách theo fold và tầng](runtime/ensemble/cross_session_next/separation_by_fold.csv) · [Trace và giao thức](runtime/ensemble/cross_session_next/diagnostics.json)
- [Artifact correction](runtime/ensemble/cross_session_next/correction_artifact.json) · [JSON kết quả theo UUID](runtime/ensemble/cross_session_next/preprocessing_results.json) · [CSV tổng hợp](runtime/ensemble/cross_session_next/preprocessing_results.csv) · [Enrollment](runtime/ensemble/cross_session_next/enrollment_results.json) · [Multi-trial](runtime/ensemble/cross_session_next/multitrial_results.json)
- Chạy Python `D:/PBL6/.venv/Scripts/python.exe` vì môi trường `.venv` của workspace thiếu PyTorch. Ba bài test mới kiểm tra MAD, log và floor, ghép gallery cân bằng, cùng retry có ràng buộc identity/UUID/hash/QC/recovery. Tái lập C0 và kiểm tra ma trận front đóng băng chạy trực tiếp trong benchmark.

## 12. Làm lại theo hai ngưỡng và bộ lọc ở giữa

**Cấu hình tốt nhất vòng này đạt `4 · 0 · 0` trên 11 cặp khác phiên với gallery gốc**, tăng từ `3 · 0 · 0` của V4 capped. Lượt được cứu là Tài `711de148`. Lợi ích đến từ xác minh ứng viên thay thế ở vùng giữa. Vòng này dùng **tín hiệu gốc C0**, vì MAD đã làm giảm Top-1 ở mục 11. Ca Tài được dùng để hình thành giả thuyết về BME, nên kết quả dưới đây là khảo sát phát triển. Cần chốt quy tắc trước khi test độc lập.

### Kiến trúc và hiệu chuẩn

```mermaid
flowchart TD
    A[Raw qua QC và front C0] --> B[Ứng viên V4 và điểm capped cho mọi người]
    B --> C{g so với L và H}
    C -->|g nhỏ hơn L| U[Người lạ dự đoán, không trả tên]
    C -->|g từ H và V4 đồng thuận capped| K[Xác nhận tên V4]
    C -->|Vùng giữa hoặc thiếu đồng thuận| M[V4 capped + margin]
    M -->|Pass| K
    M -->|Từ chối| R{BME đổi danh tính và cả ba verifier xác nhận cùng ứng viên?}
    R -->|Có| F[Xác nhận ứng viên Fixed Z + BME]
    R -->|Không| X[UNCERTAIN, không trả tên]
```

- `g = max_i S_capped(q,i)` là điểm capped cao nhất trong toàn gallery. Điểm càng cao càng khớp. Dùng toàn gallery để quyết định LOW nhằm tránh gán người lạ chỉ vì ứng viên V4 hiện tại yếu trong khi một người khác vẫn khớp mạnh. `g < L` trả **người lạ dự đoán** và ghi riêng người quen bị đưa nhầm vào LOW. `g == L` vào MIDDLE. `g >= H` xét xác nhận trực tiếp. Bản HIGH có bảo vệ yêu cầu V4 cũng đứng đầu theo capped với margin dương. Thiếu đồng thuận sẽ chuyển qua MIDDLE.
- MIDDLE thử V4 capped như cũ. Khi V4 từ chối, nhánh cứu được phép kiểm tra **một ứng viên khác** do Fixed Z + BME đề cử. Bản tốt nhất chỉ dùng nhánh này khi BME thực sự đổi **danh tính** so với Fixed trước promote. Cả **capped + margin**, **Radius + Margin** và **Features36 bỏ A1 + margin** phải xác nhận cùng danh tính mới. Không cộng xác suất hay mượn điểm của người khác.
- Quét `L < H` theo điểm các ngày calibration còn lại. Yêu cầu 0 known vào LOW, 0 người lạ bị xác nhận ở HIGH, 0 sai tên người quen và FPIR toàn hệ thống trong target trên calibration. Mỗi vùng cần ít nhất một lượt calibration hỗ trợ để bật. Nếu không tìm được policy nhận đúng ít nhất một lượt và vẫn đạt điều kiện, dùng B0 cho fold đó. Khi vùng thiếu căn cứ, ngưỡng của vùng đó được tắt. Các cấu hình fallback vẫn được tính vào số test. Các nhánh được tính trước trong benchmark để chấm routing. Chưa đo thời gian inference.

### Kết quả gallery gốc ngày 1–4/12

| Cấu hình, target calibration 25% | Quen đúng / 11 | Lạ bị gán tên / 11 | Quen sai tên / 11 | Quen đi nhầm LOW / 11 | Quen đúng cùng phiên / 4 | Huy ngoài gallery bị gán tên / 7 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| B0 V4 capped | 3 | 0 | 0 | — | 1 | 0 |
| Hai ngưỡng, HIGH dùng tên V4 trực tiếp | 3 | 0 | 0 | 0 | 1 | 2 |
| Hai ngưỡng, HIGH có đồng thuận capped | 3 | 0 | 0 | 0 | 1 | 0 |
| HIGH có đồng thuận, MIDDLE cho Fixed qua capped và Radius **hoặc** bỏ A1 | 4 | 1 | 0 | 0 | 1 | 0 |
| HIGH có đồng thuận, MIDDLE cho Fixed qua cả ba verifier | 4 | 1 | 0 | 0 | 1 | 0 |
| **HIGH có đồng thuận, MIDDLE yêu cầu thêm BME đổi danh tính** | **4** | **0** | **0** | **0** | **1** | **0** |

| Fold test, bản BME tốt nhất tại target 25% | L | H | Kết quả khác phiên | Diễn biến |
| --- | ---: | ---: | ---: | --- |
| 1/12 | Tắt | −3,8613 | 3 · 0 · 0 | HIGH xác nhận 2 lượt Toàn. MIDDLE cứu Tài `711de148` |
| 2/12 | Tắt | Tắt | 1 · 0 · 0 | Dùng B0 vì policy mới không đạt điều kiện calibration |
| 3/12 | Tắt | Tắt | 0 · 0 · 0 | Dùng B0 vì policy mới không đạt điều kiện calibration |
| 4/12 | Tắt | −9,2161 | — | Không có cặp khác phiên. HIGH xác nhận Dương cùng phiên, 0/7 lượt Huy bị gán tên |

Bản BME đạt `4 · 0 · 0` ở cả bốn target trên nhóm khác phiên. **Số quen bị đưa vào LOW vẫn khác nhau**. Tại target 0%, fold 3/12 bật `L = −9,2161` và đẩy cả bản quen lẫn bản lạ của Tài `379c91a7` xuống LOW vì cả hai có `g ≈ −11,553`. B0 đã bỏ cả hai lượt này, nhưng LOW đổi quyết định từ bỏ tên sang dự đoán người lạ. Với target 10%, 25% và 50%, nhóm test khác phiên không có lượt quen vào LOW. Ở target 25%, cấu hình tốt nhất giữ **TPIR 4/11 = 36,4%**, **FNIR 7/11 = 63,6%**, **FPIR 0/11**, với 2 lượt đúng ở HIGH và 2 lượt đúng qua verifier MIDDLE hoặc B0 fallback. Một trong hai lượt sau là ca cứu thêm.

### Vì sao cứu được Tài và phạm vi hiệu quả

- **Tài `711de148`.** `g = −3,6580` vượt H, nhưng V4 đề cử Tuấn trong khi capped xếp Tài cao nhất, nên lượt này đi vào MIDDLE. BME đổi ứng viên Fixed từ Tuấn sang Tài. Cả ba verifier đều xác nhận Tài, với signed margin capped **+0,6354**, Radius **+0,0882**, và bỏ A1 **+1,1117**.
- **Lượt lạ `6eb8bd81` khi bỏ Toàn khỏi gallery.** Fixed đề cử Tuấn và cả ba verifier cũng cho qua Tuấn. Nếu chỉ ghép các verifier, lượt này bị gán sai. Kiểm tra trước và sau promote cho thấy Fixed đã đề cử Tuấn từ đầu, nên điều kiện BME đổi danh tính chặn việc thay ứng viên ở MIDDLE. Lượt Toàn thật cùng UUID vẫn được V4 xác nhận.
- **Gallery thay đổi.** Tối đa 2 reference/người, bản BME hòa V4 **`2 · 0 · 0`**. Tối đa 4 người × 2 reference, cả hai cùng **`3 · 1 · 0`**. Lỗi có sẵn của V4 ở gallery nhỏ là `1c4ca369` lạ giả lập bị gán Châu, cả hai đi theo B0 trong fold đó. Vì thế mức tăng từ 3 lên 4 đúng chỉ xuất hiện với gallery gốc hiện tại. Rule mới đáng mang đi kiểm chứng, chưa có căn cứ để chọn làm mặc định web.

Benchmark tái lập **222 quyết định V4** và xuất **216 bản ghi** theo fold, gallery, nhóm và target. **11 unit test liên quan đã qua**, gồm kiểm tra biên L/H, LOW, guard HIGH, xác minh chéo và ca BME thiếu điều kiện. Có thể chạy lại bằng `python -B -m scripts.benchmark_cross_session_two_thresholds` trong môi trường có PyTorch.

- [Mã benchmark hai ngưỡng](scripts/benchmark_cross_session_two_thresholds.py) · [Unit tests](tests/test_cross_session_two_thresholds.py)
- [CSV kết quả](runtime/ensemble/cross_session_next/two_threshold_results.csv) · [JSON ngưỡng, quyết định theo UUID và stress test](runtime/ensemble/cross_session_next/two_threshold_results.json)

## 13. Verifier học hai ngưỡng trên cả năm selector và thử PCA

**Đã chạy Gallery Z + BME, Fixed Z + BME, V3, V4 và Features36.** Các verifier học được chưa cứu thêm lượt quen nào trên gallery gốc. Biến thể chặn ở MIDDLE giúp Gallery Z giảm từ **`4 · 1 · 0` xuống `3 · 0 · 0`**, nhưng đồng thời mất một lượt đúng và đưa nhầm một lượt quen vào vùng lạ. Bản hai ngưỡng có quy tắc đổi ứng viên BME ở mục 12 vẫn có kết quả cao nhất trên gallery gốc tại **`4 · 0 · 0`**. Kết quả đó chưa lặp lại khi đổi gallery.

### Model và cách chia dữ liệu

1. Dùng front C0, giữ nguyên thứ hạng của từng selector. Với ứng viên Top-1, tạo vector gồm điểm tuyệt đối và signed margin từ capped, Radius, Features36 bỏ A1, V3, V4 và Features36. Thêm điểm capped cao nhất toàn gallery và dấu BME có đổi reference. Margin được tính giữa các danh tính phân biệt. Mỗi selector có **một logistic regression L2** (`C=0,3`) học phân biệt ứng viên đúng với ứng viên sai, gồm cả lạ giả lập. Fit chuẩn hóa và hệ số trên archive tháng 11, cân bằng trọng số theo người–phiên và theo hai lớp. Điểm đầu ra là điểm xếp hạng độ tin cậy, chưa hiệu chuẩn thành xác suất thực tế.
2. **PCA trên phần biến thiên cùng người.** Với mỗi người, lấy centroid Features36 mỗi phiên, rồi lấy hiệu giữa các centroid khác ngày. Chia mỗi nhóm hiệu cho căn số cặp của người đó để giảm ưu thế của người có nhiều phiên. Fit SVD trên **25 cặp phiên của 5 người**. Ba trục đầu chiếm **75,5%** năng lượng của các hiệu. Giảm một nửa biên độ dọc theo ba trục, giữ các chiều trực giao. Sau đó thêm hai feature là độ gần tuyệt đối và margin của chính ứng viên trên khoảng cách PCA đã giảm trục. Chạy thêm chẩn đoán xếp hạng riêng bằng metric PCA để thấy tác động nếu đưa PCA lên tầng chọn người.
3. Chọn hai ngưỡng **L/H** từ các ngày calibration còn lại trong từng fold tháng 12. LOW chỉ dự đoán lạ khi score học dưới L **và** điểm capped tốt nhất toàn gallery dưới ngưỡng tuyệt đối. HIGH chỉ có thể xác nhận ứng viên hiện tại nếu score đạt H và ứng viên đạt điều kiện tuyệt đối capped. MIDDLE mặc định chạy verifier cũ của selector. Biến thể **chặn MIDDLE** dùng thêm L để trả `UNCERTAIN` nếu verifier cũ pass nhưng score học còn thấp. Không có chuyển tên giữa các selector trong vòng này.
4. Calibration yêu cầu 0 lượt quen bị đẩy vào LOW, 0 lạ lọt HIGH, 0 quen sai tên và giới hạn FPIR toàn luồng. Nếu vùng không có lượt hỗ trợ thì tắt vùng đó. Nếu cả policy không khả thi thì dùng lại selector + verifier cũ và vẫn tính số lỗi của fallback. Giá trị 0% trên calibration không bảo đảm cùng tỷ lệ trên ngày test.

### Kết quả gallery gốc ngày 1–4/12

Mốc calibration 25%. Mỗi ô theo thứ tự **quen đúng · lạ bị gán tên · quen sai tên** trên **11 cặp khác phiên**.

| Selector và verifier chính | Verifier cũ | Học hai ngưỡng | Học + PCA | Học + chặn MIDDLE | Học + PCA + chặn MIDDLE |
| --- | ---: | ---: | ---: | ---: | ---: |
| Gallery Z + BME / Radius + Margin | 4 · 1 · 0 | 4 · 1 · 0 | 4 · 1 · 0 | **3 · 0 · 0** | **3 · 0 · 0** |
| Fixed Z + BME / Radius + Margin | 4 · 1 · 0 | 4 · 1 · 0 | 4 · 1 · 0 | 2 · 1 · 0 | 1 · 0 · 0 |
| V3 / capped + margin | 0 · 0 · 0 | 0 · 0 · 0 | 0 · 0 · 0 | 0 · 0 · 0 | 0 · 0 · 0 |
| V4 / capped + margin | **3 · 0 · 0** | 3 · 0 · 0 | 3 · 0 · 0 | 3 · 0 · 0 | 3 · 0 · 0 |
| Features36 / bỏ A1 + margin | 3 · 4 · 1 | 3 · 4 · 1 | 3 · 4 · 1 | 3 · 4 · 1 | 3 · 4 · 1 |

- **Gallery Z.** Hai bản chặn MIDDLE đều chặn được lượt lạ `6eb8bd81` nhưng cũng chặn lượt Tài `711de148` mà chính Radius trước đó nhận đúng. Toàn `35cef7b6` bị đưa nhầm vào LOW. Gallery giữ `3 · 0 · 0` ở cả bốn target, nhưng đã nhận mất một lượt so với Radius cũ.
- **Fixed Z.** Bản chặn MIDDLE không PCA nhận đúng 2 lượt. Ở target 25%, nó chặn được ca lạ cũ `6eb8bd81` nhưng làm lọt ca khác `72e8f501` lạ giả lập, được gán Huy ở HIGH. Thêm PCA chặn cả hai lượt lạ đó và chỉ còn **1/11 quen đúng**. Cả hai bản đưa **3/11 lượt quen** vào LOW. Bản không PCA đạt `2 · 0 · 0` ở target 0% và 10%.
- **V4 và V3.** V4 giữ 3 lượt đúng, nhưng bản chặn MIDDLE còn đưa nhầm Tài `379c91a7` vào LOW. V3 chỉ đề cử đúng **1/11** ở gallery gốc. Verifier chỉ kiểm tra tên hiện tại nên không sửa được ca V3 đã xếp sai người. Features36 ở target 25% dùng lại verifier cũ cho cả 22 lượt vì không chọn được cấu hình học thỏa điều kiện.
- **Nhóm cùng phiên / ngoài gallery.** Ở target 25%, V4 vẫn đúng **1/4** người quen cùng phiên. Bốn selector còn lại đúng **0/4**. Features36 gán tên **1/7** lượt Huy ngoài gallery, bốn selector kia **0/7**. Số đếm này giữ nguyên giữa verifier cũ và bản có PCA, chặn MIDDLE.

### Giá trị của PCA và độ nhạy khi đổi gallery

- Nếu dùng riêng khoảng cách sau PCA để chọn người, Top-1 trên 11 lượt quen từ **6/11 của Features36 Euclid xuống 3/11**. Thêm PCA vào model xác minh cũng không làm tăng số người quen được xác nhận ở bất kỳ selector nào tại target 25% trên gallery gốc. Điểm học của Gallery tiếp tục cho ca lạ `6eb8bd81` cao hơn ca Tài `711de148`, khoảng **0,166 so với 0,081** sau khi thêm PCA. Ba trục trong archive có thể chứa cả khác biệt hữu ích để nhận diện, nên giảm biên độ trên các trục này chưa tách được hai ca khó.
- **Tối đa 2 reference/người**, Gallery, Fixed và V4 đều đạt `2 · 0 · 0` với verifier cũ và bản chặn MIDDLE. **Tối đa 4 người × 2 reference**, bản chặn MIDDLE làm Gallery giảm từ `2 · 0 · 0` xuống `0 · 0 · 0`, và V4 từ `3 · 1 · 0` xuống `0 · 1 · 0`. Với Features36 ở gallery nhỏ này, thêm PCA cùng chặn MIDDLE cho `0 · 3 · 3`, so với `0 · 0 · 0` ở verifier cũ. Kết quả ủng hộ giữ đối chứng V4 và kiểm chứng nhánh đổi ứng viên ở mục 12 trước khi chọn model học mới.

### Kiểm thử và artifact

Đã chạy **900 bản ghi theo fold/nhóm/selector**, đối chiếu **450 quyết định baseline** với trace Open-set trước, gồm trạng thái và danh tính đã xác nhận. **14 unit test liên quan đã qua**, gồm PCA chỉ lấy thay đổi cùng người trong archive, điều kiện tuyệt đối của LOW/HIGH và cách chặn MIDDLE mà vẫn trả `UNCERTAIN`. Các hệ số logistic, PCA, L/H, trạng thái fallback và trace theo UUID có trong JSON. Không thay mặc định web.

- [Benchmark tất cả selector](scripts/benchmark_cross_session_learned_verifier.py) · [Unit tests](tests/test_cross_session_learned_verifier.py)
- [CSV tổng hợp](runtime/ensemble/cross_session_next/learned_verifier_results.csv) · [Model, fold và trace kết quả](runtime/ensemble/cross_session_next/learned_verifier_results.json)
