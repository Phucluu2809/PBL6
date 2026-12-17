# RoboNose — Direct Sensor Response Matching cho nhận diện người lạ (3-way 1-shot)

> Ngữ cảnh kỹ thuật và đặc tả triển khai cho Codex, 16/12/2026. Đây là hướng nghiên cứu mới dựa trên audit 40 công đoạn, không phải kết quả DSRM đã chạy. Ưu tiên phát hiện người ngoài gallery, không chỉ tăng Top-1. Tài liệu gồm lý do, kiến trúc, công thức, task, đầu ra và điều kiện dừng; không yêu cầu tối ưu ngưỡng trên dataset cũ.

## 1. Bài toán và contract vận hành

RoboNose nhận đúng ba mẫu đăng ký từ ba người, gán A/B/C. Mỗi người đúng một raw trial. Khóa gallery rồi nhận một raw trial mới. Nếu đủ bằng chứng cùng người với một mẫu đã đăng ký, trả A/B/C; nếu không khớp toàn gallery, trả Người lạ dự đoán. Người quen bị từ chối vẫn là lỗi FNIR; không coi mọi lượt không trả tên là người lạ thật. Giữ riêng `NO_MATCH`, `UNCERTAIN`, `INVALID`, `UNCALIBRATED` trong nội bộ. Không đưa tên Top-1 chưa xác minh lên giao diện như kết quả cuối.

- Một lượt gồm baseline 60 điểm và exposure 120 điểm danh nghĩa 1 Hz, sáu kênh A0–A3, BME gas, RH. Nhánh mới chỉ cần đến cuối exposure; recovery dùng QC/thu dữ liệu, không bắt buộc để ra score.
- Không train lại khi đổi A/B/C, không thêm query vào gallery, không yêu cầu reference thứ hai, không bắt buộc đo query lần hai.
- Ưu tiên demo cùng phiên đúng thứ tự thời gian; khác phiên là mục tiêu riêng phải báo cáo. Không sử dụng nhãn thật hoặc chế độ phiên suy từ ground truth trong inference.
- DSRM là pipeline song song offline; giữ C0/checkpoint/scaler/web mặc định để tái lập. Không dùng nhận diện mùi làm yếu tố xác thực duy nhất khi chưa được kiểm chứng.

```mermaid
flowchart LR
    A[Reference A] --> G[Gallery cố định 3 x 1]
    B[Reference B] --> G
    C[Reference C] --> G
    Q[Query một trial] --> P[QC và DSRM]
    G --> P
    P --> S[Ba điểm evidence sA sB sC]
    S --> O[Open-set verifier đã kiểm chứng]
    O -->|Đủ khớp và đúng ứng viên| K[A B hoặc C]
    O -->|Không đủ khớp toàn kho| U[Người lạ dự đoán]
    O -->|Mâu thuẫn hoặc thiếu dữ liệu| X[Không tên hoặc đo lại]
```

## 2. Căn cứ đổi hướng — dữ liệu hiện có

Nguồn chính: `ROBONOSE_ONE_SHOT_QUALITY_AWARE_SIGNAL_ARCHITECTURE.md` mục 13 (bản upload `(2)`); `ROBONOSE_ONE_SHOT_SIGNAL_REPEATABILITY_ARCHITECTURE.md` mục 12; `ROBONOSE_ONE_SHOT_OPEN_SET_CONTEXT.md` mục 15–17. Kiểm tra hậu tố tên file theo checkout. README bản hiện có chưa cập nhật audit 40 công đoạn. Báo cáo này không trực tiếp chạy lại raw/source.

### 2.1 Kết quả audit, chưa phải kết quả phát hiện người lạ

| Biểu diễn | Top-1 dev 39 tình huống | Top-1 demo 4 lượt | Top-1 khác phiên 20 tình huống | Pair AUC khác phiên |
|---|---:|---:|---:|---:|
| Raw log BME + scale kênh | 0/39 | 2/4 | 13/20 | 0.773 |
| Trừ nền V3 mean30 | 20/39 | 4/4 | 9/20 | 0.703 |
| V3 thêm log-ratio chọn kênh | 11/39 | 3/4 | 6/20 | 0.469 |
| V3 one-shot cuối | 14/39 | 1/4 | 0/20 | 0.477 |
| Trừ nền V4 median60 | 20/39 | 4/4 | 9/20 | 0.672 |
| V4 chia std baseline theo trial | 9/39 | 2/4 | 6/20 | 0.383 |
| V4 bridge + encoder scaler | 16/39 | 2/4 | 9/20 | 0.383 |
| V4 CNN trực tiếp / fusion cuối | 11/39 | 3/4 | 0/20 | 0.078 |
| F36 trừ nền pre30 | 19/39 | 2/4 | 11/20 | 0.695 |
| F36 trước scaler 36D | 19/39 | 1/4 | 10/20 | 0.633 |
| F36 sau scaler 36D | 21/39 | 2/4 | 10/20 | 0.531 |
| V3 web / V4 web | 12/39 / 11/39 | 2/4 / 2/4 | 0/20 / 0/20 | 0.133 / 0.148 |

- Raw khác phiên cao nhưng dev 0/39, dễ mang thông tin mức nền/phiên; không chọn raw làm pipeline chính chỉ từ 13/20.
- Chia std baseline có số trial chạm floor A0/A1/A2/A3/BME/RH = 65/37/94/12/0/81 trên 125 trial. Việc mỗi trial có một mẫu số khác nhau có thể làm đổi tỷ trọng và biên độ đáp ứng giữa các kênh. Chưa xác định kênh nào gây toàn bộ mức giảm. Cần so sánh trực tiếp khi giữ nguyên anchor, domain, metric và cohort.
- V4 tensor → CNN làm AUC trong-gallery khác phiên 0.700 → 0.000. Tuy nhiên metric cũng đổi RMS → cosine; chưa chứng minh CNN một mình gây giảm. Không cần bỏ checkpoint; chỉ bỏ bắt buộc CNN trong pipeline thử nghiệm mới.
- F36 trước/sau scaler có Top-1 bằng nhau, nhưng AUC 0.633 → 0.531 và median separation +0.382 → −0.084. Cần đánh giá cách biểu diễn và trọng số theo chiều, không mặc định bỏ mọi scaling vì các đơn vị cảm biến khác nhau.
- Guard/smoothing ít đổi ranking trên cohort này. V3/V4 web khác benchmark ở front/filter; phải ghi version thật, không gom dưới cùng tên.

### 2.2 Những gì đã thất bại ở tầng người lạ

| Policy cũ 3×1 | Quen đúng demo /4 | Huy bị gán tên /7 | Khác phiên: quen đúng · lạ lọt · quen sai (20/200) |
|---|---:|---:|---:|
| Fixed Z → capped | 0 | 0 | 0 · 24 · 0 |
| Fixed Z → Soft-min | 0 | 0 | 0 · 0 · 0 |
| Fixed Z → Amplitude12 | 2 | 2 | 0 · 22 · 0 |
| Fixed Z → Exposure18 | 0 | 0 | 0 · 11 · 0 |

Fixed Z Top-1 demo 4/4 nhưng cả bốn điểm quen chỉ 1.279–1.641, Huy `d938cc62` đạt 1.799 và margin 0.810, cao hơn cả bốn lượt quen. Với nhiều metric cũ, impostor chi phối genuine trên cả absolute và margin. Điều này không thể sửa chỉ bằng hạ ngưỡng. Soft-min không lọt người lạ nhưng không nhận được người quen, không phải thành công.

Shape/Recovery full6 có 0 coverage; mask động tăng lên 11/11 demo nhưng Shape Top-1 0/4, Recovery 1/4, A cùng mask 4/4, tất cả chưa hiệu chuẩn; 0/20 genuine khác phiên đủ bốn kênh. Tạm dừng mở thêm mask/recovery verifier. Q3 gain chung cũng không được ủng hộ: median residual 0.999 trên hai cặp genuine khác phiên, BME và A3 có đảo dấu. Không áp dụng vector tỷ lệ như một correction mặc định.

R1, BME rescue, Gallery Stability, MAD, PCA, diagonal Triplet, GMD, logistic Top-1/pair, bỏ kênh và multi-trial đã khảo sát; không chạy lại sweep hay ghép toàn bộ. Các kết quả R1 4·0·0 gallery cũ không chuyển sang one-shot. Gallery Stability không kiểm tra được khi bỏ reference duy nhất của ứng viên. Pair Logistic 1.822 pairs chỉ từ 68 raw/9 người, không đủ lý do tăng độ phức tạp.

### 2.3 Giới hạn dữ liệu bắt buộc ghi trong mọi kết quả

- Audit 125 raw, archive fit tháng 11: 68 trial/9 người/18 phiên theo báo cáo; tháng 12 giữ 44/50. Kiểm kê lại danh sách thực tế trước chạy.
- 24 episode dev hồi cứu ngày 1–3/12: 39 known + 123 unknown situations trên 24 query riêng. Gallery demo Dương `24c5e36a`, Phúc `48024965`, Tài `09d5a2be`: bốn known sau đăng ký, bảy Huy trước khi khóa gallery (hồi cứu, một người).
- Cross-session 20 gallery, 20 known + 200 unknown situations từ 11 query riêng; toàn bộ known chỉ hai genuine query/reference UUID pairs của Tài; 64 impostor pair UUID sau khử lặp. Không gọi 220 tình huống là 220 đo độc lập.
- Các dữ liệu này đã dùng nhiều vòng để hình thành giả thuyết, chỉ là regression/development. Không gọi ngày 4/12 là final blind test mới. Một số phiên có cả calibration query và enrollment của nhóm cross-session. Nếu thiếu provenance backbone/scaler không gọi unseen identity.

## 3. Kiến trúc DSRM: giữ đáp ứng vật lý, bỏ biến đổi chưa có lợi

```mermaid
flowchart TD
    R[Raw reference và query] --> Q[QC, phase, timestamp, đơn vị]
    Q --> L[Log BME, analog và RH tuyến tính]
    L --> B[Trừ nền theo anchor đã khóa]
    B --> S[Scale cố định theo kênh từ fit archive]
    S --> D[Response720: 6 x 120]
    S --> F[Response36: 6 x 6]
    D --> M[Pair metric âm RMS]
    F --> M
    M --> T[Vector sA sB sC]
    T --> E[Top1, true score, max gallery, margin]
    E --> V[Đánh giá separation và open-set curve offline]
    V -->|Có lợi trên dev giữ riêng| H[Khóa metric, thu test mới, sau đó hiệu chuẩn]
    V -->|Không có lợi| X[Dừng mở model, kiểm tra acquisition]
```

Giữ C0, V3/V4/F36, Fixed Z và Amplitude12 như các baseline đã có. DSRM không dùng log analog, chia std theo trial, affine bridge, encoder scaler, MLP guard, CNN, BME promote hoặc radius trong bản đầu. Đây là lựa chọn nghiên cứu, chưa xác nhận chúng luôn có hại. Không ghép 720D và 36D ngay.

### 3.1 QC và miền tín hiệu

Chỉ dùng dữ liệu qua QC cứng: trạng thái sensor, timestamp/coverage, đơn vị, phase, path, domain BME dương, duplicate UUID/hash. Giữ raw bất biến. Ở bản replay dùng loader hiện hành và manifest cố định; phép xử lý frame straddled là ablation riêng, không lặng lẽ đổi số điểm hoặc loại những trial khó. Nếu cần resampling, áp dụng cùng quy tắc đã khóa trên timestamp thực; không nội suy mất đoạn dài và không giả định sample lỗi bằng 0. Giữ 60/120 contract và ghi lý do thiếu dữ liệu.

```text
g_c(v) = ln(v) if c == BME gas else v
r_c(t) = g_c(E_c(t)) - b_c
```

Mọi anchor tính trong cùng miền g cho so sánh DSRM. Đối với replay audit, dùng đúng implementation/đơn vị/anchor của audit nếu khác, không tự gọi biến thể mới là replay.

### 3.2 Ba mốc nền (đối chứng có kiểm soát)

| Anchor | Định nghĩa | Lý do |
|---|---|---|
| M30 | mean 30 điểm cuối BASELINE | V3 subtraction 4/4 demo, 20/39 dev |
| M60 | median 60 điểm BASELINE | V4 subtraction 4/4 demo, 20/39 dev; robust mức nền |
| P30 | median 30 điểm hợp lệ ngay trước EXPOSE, nếu đúng path/time; fallback median30 baseline đã định nghĩa | F36 subtraction 11/20 cross; có thể giảm sai lệch thời gian nhưng có nguy cơ đã chứa mùi |

P30 phải lưu nguồn window, số điểm, timestamp, khoảng chờ, path, fallback. Không giả định SAMPLE route hay WAIT_EXPOSURE là không khí sạch. Với control mới xác định marker đặt mẫu và trễ khí đến chamber. Không chọn anchor riêng theo người thắng. Nếu muốn phân biệt mean vs median và độ dài window, chỉ thêm ablation sau khi ba mốc có giá trị rõ.

### 3.3 Scale cố định theo kênh — không chia std theo lượt

Mỗi anchor có artifact scale riêng, fit trên trial train/archive không giao query test. Dùng thang đo cố định cho cả query và ba reference. Bản đầu tái sử dụng chính scale theo kênh đã có trong audit để xác nhận D1–D3; nếu không thể tái lập, ghi khác biệt. Một biến thể minh bạch nếu cần tính mới:

```text
u_jc = median_t(abs(r_jc(t)))         # mỗi raw trial j trong fit có một thống kê
s_c = max(median_j(u_jc), floor_c)     # cùng đơn vị domain g
x_c(t) = r_c(t) / s_c
```

Đây là một lựa chọn fixed response scale đề xuất, không phải công thức audit đã xác minh. Chỉ dùng nếu scale fit hữu hạn và có đủ trial/người/phiên; floor dương dựa vào resolution/control/fit hợp lệ, ghi rõ provenance. Không dùng giá trị 0 tùy tiện. Cân bằng raw/identity/session nếu một người nhiều trial; không dùng tên trong inference. Scale chỉ đưa kênh về thang đo chung, không phải ước lượng độ tin cậy danh tính.

Đối chứng normalization Nstd vs Nfixed: cùng anchor, cùng domain, cùng feature, cùng metric; Nstd chia `max(std(g(B)), eps_c)` như implementation đã xác nhận, Nfixed dùng `s_c` archive. Cả hai giữ cùng quy tắc fit thang đo bổ sung nếu cần so đơn vị; ghi phép scaling thực tế, không đổi thêm bridge/CNN. Có thể giữ `noise/std/MAD` cho QC, không dùng để nhân toàn exposure theo trial ở nhánh mới. Không thử MAD thay std lần nữa.

### 3.4 Hai biểu diễn

**Response720**: tensor `X ∈ R^(6×120)` từ x sau trừ nền + scale cố định. Không flatten trộn thứ tự kênh. Không thêm smoothing ở bản đầu. So trên cùng grid timestamp và phase alignment hợp lệ. Giữ dấu và biên độ, không chia peak từng trial.

**Response36**: trên mỗi kênh của X, lấy 4 median cửa sổ [0,30),[30,60),[60,90),[90,120) giây danh nghĩa, spread Q90−Q10, slope least-squares theo trục thời gian chuẩn hóa [-1,1]. Ghép 6×6 =36. Kiểm tra implementation slope/window theo extractor F36 hiện hữu. Giữ thứ tự feature. Bản đầu không thêm robust scaler 36D, vì kênh đã được scale; so thêm scaler 36D fit riêng trên archive như ablation, không dùng scaler C0 cho feature mới. Slope/spread có phân bố khác median, phải báo mức đóng góp từng loại feature; không mặc định raw 36D sẽ tốt hơn.

## 4. Tầng đối sánh: một metric cho cả ba người

```text
D720(q,r) = sqrt(mean_{c,t} ((X_q[c,t] - X_r[c,t])^2))
D36(q,r)  = sqrt(mean_{c,k} ((F_q[c,k] - F_r[c,k])^2))
s(q,r) = -D(q,r)    # càng cao càng khớp
```

RMS so với Euclid chỉ khác hệ số cố định trong cùng số chiều; không trộn trực tiếp điểm 720 và 36. Dùng đầy đủ sáu kênh nếu QC hợp lệ; không dùng mask thuận lợi riêng từng ứng viên. Không có fallback bỏ kênh trong vòng đầu. Nếu cần kiểm tra tác động metric ở CNN, so tensor cosine/RMS trên cùng tensor và embedding cosine/Euclid trên cùng L2 embedding (Euclid và cosine thứ hạng tương đương khi L2 chuẩn); không quy kết mọi thay đổi cho encoder. Tensor cosine chỉ là ablation bỏ thông tin norm, không dùng mặc định.

Mỗi episode ghi bảng ba điểm trên một thang đo, một quyết định duy nhất. Không chọn người thứ hai sau fail, không boost tên theo BME, không thử nhiều metric cho đến khi có tên. Điểm pair không phải xác suất.

```text
scores = [s(q,r_A), s(q,r_B), s(q,r_C)]
p = argmax(scores)                  # ứng viên, chưa phải danh tính xác minh
A = max(scores)                     # evidence khớp toàn gallery
M = A - second_max(scores)          # margin top-1 so với hạng 2 khác người
T = s(q,r_true)                     # offline only, nếu known
Sep = T - max_{i != true} s(q,r_i)  # signed separation, offline only
```

Tie/missing score không được xác nhận. Unknown không có T/Sep genuine. Lưu max unknown với danh tính argmax để audit các hard impostor. Không dùng ground truth trong runtime.

## 5. Trọng tâm: đo khả năng phát hiện người lạ, không tối ưu Top-1 đơn độc

```mermaid
flowchart LR
    K[Known query] --> S[Chấm cả ba reference]
    U[Unknown query] --> S
    S --> P[Pair scores và top1]
    P --> A[Max score toàn gallery]
    P --> B[True score và signed separation offline]
    P --> M[Top1 margin]
    A --> C[ROC known vs unknown]
    A --> O[OSCR: correct known vs unknown accept]
    B --> O
    M --> H[Overlap và Pareto dominance audit]
    B --> H
```

### 5.1 Metrics bắt buộc (không chọn ngưỡng vận hành)

| Chỉ số | Cách tính | Lý do |
|---|---|---|
| Top-1 known | p == true / N_known | Chọn đúng lớp, không đo loại unknown |
| Pair AUC | AUROC của s trên genuine và impostor pairs, cùng cohort, dedup UUID pairs | Đánh giá cặp, vẫn có thể bỏ sót max impostor |
| Gallery-known/unknown AUROC | AUROC của A=max_i s_i, known là positive, gallery-unknown là negative | Đánh giá khả năng phân biệt người lạ theo đúng 3 phép thử |
| OSCR curve | trục x FPIR(t), trục y CCR(t), định nghĩa dưới đây | Kết hợp nhận đúng tên và từ chối unknown; ưu tiên hơn chỉ AUROC |
| Genuine separation | phân bố Sep, tỷ lệ >0 | Xếp đúng người, độ tách khỏi đối thủ |
| Hard impostor overlap | max unknown vs true scores/correct-known max; dominance theo A,M | Phát hiện lý do không thể đặt ngưỡng đơn điệu |
| Coverage | đủ ba điểm / tổng query phù hợp QC; báo invalid riêng | Không lược bỏ lượt khó |

Định nghĩa OSCR theo score A (higher better), không có margin gate trong curve cơ sở:

```text
CCR(t) = count_known(p == true AND A >= t) / N_known
FPIR(t) = count_unknown(A >= t) / N_unknown
```

Tính curve trên các giá trị score quan sát được và hai biên, báo các điểm đạt CCR tại FPIR khảo sát 0%, 5%, 10% nếu đủ dữ liệu, kèm counts và giới hạn độ phân giải mẫu. Có thể báo diện tích OSCR và partial area ở vùng FPIR thấp, ghi rõ phương pháp nội suy/chuẩn hóa. Đây là mô tả khả năng phân biệt, KHÔNG phải search/chọn ngưỡng production. Không xuất threshold mới để chạy web. Không tối ưu margin, không sweep hai ngưỡng, không dùng test để chọn policy. Với thiếu scores, không bỏ khỏi denominator end-to-end; báo curve conditional trên đủ evidence bên cạnh coverage và end-to-end, trạng thái unavailable không coi là evidence của unknown. AUROC khi thiếu nhóm trả N/A.

Với known đúng Top-1, đếm số unknown có A >= A_known và M >= M_known. Nếu có thì bất kỳ gate đơn điệu absolute+margin nhận lượt known đó cũng nhận ít nhất một unknown ấy. Tính trên cùng metric/mode/gallery hoặc cohort tương thích, không trộn thang score. Báo tỷ lệ known đúng không bị unknown chi phối, worst unknown score, quantile genuine/impostor; không dựng rule theo UUID. Demo 7 Huy chỉ một identity, FPIR quan sát thay đổi theo bước 1/7, không thể kết luận 5% thực tế. AUROC max score cũng không chứng minh đúng tên; OSCR kiểm tra điều đó.

### 5.2 Manifest và đánh giá công bằng

Replay đúng episode 3×1 của audit; cùng gallery cho cả known/unknown, unknown vẫn có ba người khác. Không loại identity thật làm gallery còn 2. Không dùng không khí/cà phê/invalid làm người lạ. Fit scale/feature trên archive, chọn kiến trúc qua grouped dev split ngày/phiên và identity nếu đủ. Tách split trước tạo pairs/episodes; hash raw không giao fit/calibration/test. Đối với unseen phải audit toàn bộ backbone/scaler/model provenance.

Báo riêng dev 39/123, same-session 4 known + 7 Huy hồi cứu, cross-session 20/200. Nếu metric unavailable, báo mẫu số rõ. Dùng cả micro query–episode và macro theo raw query, identity, phiên hoặc gallery; pair AUC dedup. Không cộng ba nhóm thành số phần trăm duy nhất, không bootstrap từng pair như độc lập. Nếu có đủ nhóm độc lập thì bootstrap theo identity/session hoặc cluster phù hợp; nếu không, báo giới hạn thay vì CI giả chính xác.

## 6. Task triển khai phần mềm — phạm vi khóa rõ

| Task | Nội dung cụ thể | Đầu ra / điều kiện hoàn thành |
|---|---|---|
| T0 — Reproduce | Đọc `scripts/audit_one_shot_signal_pipeline.py`, loader, stage_metrics, pair_traces; khóa manifest và artifact hash | Tái lập bảng audit, score/metric tolerance của code cũ; ghi mismatch, không sửa số liệu |
| T1 — DSRM front | Adapter raw QC, g_c, 3 anchor, fixed scale, provenance, không sửa C0 | Tensor 6×120, feature 6×6, scaler artifact; unit test domain, windows, fallback, units |
| T2 — Six variants | D1/D2/D3 = M30/M60/P30 + Response720; D4/D5/D6 = M30/M60/P30 + Response36 | Cùng episode; D1–D3 replay nếu đúng công thức cũ; D4–D6 biến thể mới |
| T3 — Causal ablation | Nstd vs Nfixed cùng anchor/feature/metric; R36 trước/sau scaler 36D; metric check tensor RMS/cosine nếu cần | Chênh Top1, AUC, OSCR, Sep theo cùng raw/query; không thay nhiều yếu tố cùng lúc |
| T4 — Open-set audit | Ba score, max/margin, true score offline, ROC/OSCR và dominance; baseline V3/V4/F36/Fixed Z/A12/capped/soft-min nếu raw score có sẵn | Bảng chung, traces, curves, phân nhóm unknown; không fit threshold |
| T5 — Acquisition fixes | Audit code và sửa provenance/logger trước thu, như mục 7; không tự thay tải/phần cứng | Unit test state/log finalize, ghi hạn chế sensor feedback; bench acquisition chưa có control thì báo blocker |
| T6 — Pilot | Người vận hành thu blank/control và episode mới đúng trình tự, dev/test tách | Dataset manifest thật, không sinh dữ liệu giả hay claim đã thu |
| T7 — Gate review | Chọn ứng viên bằng dev giữ riêng, khóa metric; chỉ nếu đủ evidence mới mở bước hiệu chuẩn riêng | Quyết định keep/stop có căn cứ; test cuối không dùng chọn model |

T0–T4 là phần có thể chạy offline trên raw hiện có. T5 chỉ thực hiện các sửa code có bằng chứng và test, tách commit; T6 cần người/thiết bị thật. T7 chưa được bật chỉ vì DSRM có Top1 4/4 hoặc hơn 13/20 ở nhóm nhỏ. Không tự train model, không quét threshold, không mở rescue, không thay web mặc định.

### 6.1 Cấu hình nghiên cứu khóa trước

| ID | Anchor | Representation | Scale | Metric |
|---|---|---|---|---|
| D1 | M30 | 720 | fixed | RMS |
| D2 | M60 | 720 | fixed | RMS |
| D3 | P30 | 720 | fixed | RMS |
| D4 | M30 | 36 | fixed | RMS |
| D5 | M60 | 36 | fixed | RMS |
| D6 | P30 | 36 | fixed | RMS |

Raw là control, không enrollment raw mode mặc định. Không quét tổ hợp trọng số/kênh. Chạy ablation std và scaler chỉ đủ để định vị lỗi; không mở hàng chục biến thể. Nếu một representation tốt ở Top1 nhưng không cải thiện unknown AUROC/OSCR vùng lỗi thấp thì không chọn làm open-set chính. Fusion hai score chỉ là nghiên cứu sau khi có ích bổ sung trên dev giữ riêng và đủ cohort, chuẩn hóa score bằng fit ngoài test, một bộ trọng số cố định trước; không OR hai accept.

## 7. Task acquisition: sửa nguồn dữ liệu song song

Căn cứ mục 13.4 báo cáo quality-aware:

| Vấn đề | Bằng chứng đã ghi | Sửa phần mềm / kiểm chứng thực tế |
|---|---|---|
| Warm-up/preflight | 29 phiên MONITOR→baseline 204/1026/2145 s min/median/max; 171 START khi quality chưa STABLE, gồm UNCONFIGURED và ngoài benchmark | Ghi quality snapshot trước START, reason/config version; phân biệt chưa cấu hình và warning thật. Chưa chặn cứng toàn bộ khi tiêu chí chưa được control xác nhận |
| WAIT_EXPOSURE | 17.516–527.335 s, median 114.781; chênh pre30/baseline30 A3 median abs 8.53 mV | Ghi sample placement marker, timestamp host/MCU, route/PWM, thời gian marker→EXPOSE; đo trễ khí thực đến chamber; không coi lệnh route là feedback |
| Scan straddled | 22 baseline, 14 exposure, 24 recovery frame đánh dấu; 21/7500 baseline và 14/15000 exposure kết thúc sau biên >1ms | Audit timestamp sensor nếu có và phase epoch; một scan muộn không chứng minh mọi kênh thuộc pha sau. Thống nhất web/benchmark QC, ablation riêng trước khi thay 60/120 contract |
| Recovery ngắn | 95×60, 17×3, 12×5, 1×30 điểm; phù hợp event duration | Ghi profile và duration, residual, không quy lỗi cắt CSV khi chưa có bằng chứng. COMPLETE không có nghĩa đã phục hồi vật lý |
| Bơm/đường khí | PWM 80%, command state only, thiếu hồi tiếp lưu lượng/van | Kiểm tra vật lý theo protocol an toàn; không tự sửa PWM/van hoặc tuyên bố lưu lượng ổn định |
| Export finalize | Theo audit, cờ finalized trước flush/fsync/close; web loader chưa check finalized | Xác minh source rồi sửa thứ tự commit metadata sau raw bền vững; dùng atomic replace phù hợp filesystem, giữ barrier/seq/hash; test lỗi flush/close/crash và adapter legacy rõ ràng |

Đường dẫn cần kiểm tra theo checkout: `robonose_s3/hardware.py`, `robonose_s3/recorder.py`, `robonose_s3/rescnn64.py`, `firmware/RoboNose_Dataset_S3/trial_engine.cpp`, `runtime.cpp`, `output_hardware.cpp`. Không khẳng định code mới đã sửa chỉ vì mô tả ở báo cáo. Không thay firmware tải thật trước review/test. Không thiết kế threshold sinh học từ baseline noise.

Control: blank cùng đường lấy mẫu xác nhận bằng metadata, trước/sau phiên và sau recovery theo protocol; nếu có standard ổn định đã kiểm chứng an toàn thì đo đầu/cuối để định lượng drift/gain. Không coi baseline bất kỳ là blank. Ghi boot, session, marker, route, PWM, temperature/RH nếu có, recovery, timestamps, raw, hash, sensor QC. Chỉ thay warm-up/criteria hồi phục khi control cho căn cứ; không tự chế chất chuẩn hoặc suy gain từ người. Chưa có blank/standard gắn nhãn trong kho cũ, không tuyên bố nguyên nhân vật lý đã được xác định.

## 8. Thu pilot đúng quy trình, không đổi yêu cầu one-shot

Một nhóm 6 người (A/B/C đăng ký, D/E/F không đăng ký), có đồng ý tham gia, ID mã hóa. Ngày 1 thu 3 reference rồi khóa; 12 query xen kẽ cả sáu người (2 raw riêng/người). Ngày 2 giữ gallery, thêm 12 query tương tự. Tổng 27 trial người/nhóm + control. Mỗi query một quyết định; hai lượt chỉ để đánh giá repeatability. Nếu có hai nhóm không trùng identity (54 trial + control), dùng một dev và một test giữ riêng; tốt hơn có thêm nhóm/phiên calibration tách fit/dev/test. Nếu dev/calibration thiếu unknown độc lập, tiếp tục thu trước khi mở test; pilot không đủ chứng nhận FPIR thấp. Cố định thứ tự/seed trước, không chọn người dễ tách. Người ngoài gallery không đồng nghĩa chưa từng train; kiểm tra provenance.

```mermaid
flowchart TD
    A[Blank và warm-up có metadata] --> B[Đăng ký 3 reference]
    B --> G[Khóa gallery]
    G --> Q[Query known và unknown xen kẽ]
    Q --> R[Recovery và ghi control]
    R --> N[Query tiếp theo]
    N --> Q
    G --> D[Giữ gallery sang phiên khác]
```

## 9. Khi nào mới quay lại ngưỡng nhận diện người lạ?

Chọn DSRM hay baseline dựa trên dev giữ riêng: đủ coverage, Top1 không suy giảm nghiêm trọng, separation và gallery AUROC tốt hơn, đặc biệt CCR/OSCR tại FPIR thấp tăng, không do một raw lặp hoặc một người. So trên cùng cohort, báo kết quả trái chiều. Nếu không đủ dữ liệu hoặc lợi ích chỉ trên hai raw Tài đã xem, giữ research-only; không chọn theo highest Top1. Nếu tất cả yếu dù control ổn định, xem xét giới hạn thiết bị/kiểu mẫu; không tiếp tục vòng lặp thêm model.

Sau khi có representation tốt và calibration độc lập đủ hỗ trợ, mở pha riêng: khóa metric/scale/anchor, định nghĩa FPIR vận hành trước final test, hiệu chuẩn `t_abs`, `t_margin` trên calibration 3×1, kiểm tra quyết định toàn gallery và known wrong. Khi A >= t_abs và M >= t_margin, unique top1 và QC/artifact hợp lệ mới xác nhận p. A thấp -> NO_MATCH; A cao nhưng margin thấp -> UNCERTAIN. Không có ngưỡng hợp lệ -> UNCALIBRATED. Có thể dùng ngưỡng margin bằng 0 như một đối chứng đã định nghĩa, không suy ra an toàn. Kiểm tra TPIR/FPIR/FNIR, wrong-name, no-name, coverage và latency trên test mới khóa kín. Không chọn ngưỡng bằng các UUID Huy/Tài hoặc bằng test. Không bật web từ kết quả hồi cứu.

## 10. Tổ chức code, artifact và kiểm thử

Tên file đề xuất, điều chỉnh theo checkout; tái sử dụng loader/manifest/score adapter và audit hiện hữu, không ghi đè artifact cũ.

```text
scripts/benchmark_one_shot_dsrm.py
scripts/audit_one_shot_open_set_separation.py
# có thể tách core thuần để reuse cho enrollment/inference về sau
robonose_s3/dsrm.py
tests/test_one_shot_dsrm.py
tests/test_one_shot_open_set_separation.py
runtime/ensemble/one_shot_open_set/dsrm/
    manifest.json
    episode_manifest.json
    split_manifest.json
    feature_artifacts.json
    stage_metrics.csv
    pair_traces.json
    gallery_scores.csv
    open_set_metrics.json
    open_set_curves.csv
    dominance_audit.csv
    repeatability.json
    acquisition_audit.json
    plots/
```

Trace gồm raw UUID/hash, episode/gallery hash, refs A/B/C, anchor/source/fallback, timestamp/path/QC, feature version/scale fit provenance, score per identity, top1/tie, A/M, true score/Sep/known-unknown offline, coverage và timing. Không chứa ngưỡng production trong artifact nghiên cứu. Báo rõ `RESEARCH_ONLY` / `UNCALIBRATED` nếu cần state. Vẽ score max known/unknown, true score, separation và OSCR, không chỉ vẽ Top1. Đếm hard impostor theo raw/identity/gallery, ghi UUID lặp. Đo timing preprocessing/scoring offline, không gọi latency end-to-end nếu chưa đo trên thiết bị.

Unit tests: g log chỉ BME và kiểm domain; anchor M30/M60/P30/fallback; fixed scale không đổi theo query; feature shape và signed response; slope/window; không NaN/Inf; same raw pair symmetry khi metric tương đương; score permutation A/B/C bất biến; đúng 3 ref distinct; unknown giữ 3; không leak labels/splits; dedup pairs; tie/missing fail closed; max score và signed Sep đúng; OSCR đếm known sai tên không phải correct; denominator và reject-all; không có fit threshold hoặc ghi web mặc định. Thêm tests acquisition tách riêng (flush/close trước finalize, lỗi export, provenance, timestamp) nếu sửa source. Unit tests không thay bằng chứng thực nghiệm.

## 11. Báo cáo bàn giao cuối vòng

Cập nhật README và một mục mới trong báo cáo DSRM: kiến trúc thực chạy khác gì đề xuất, bảng 6 cấu hình + đối chứng, metrics cấp pair và gallery, split/coverage, số raw/identity/session độc lập, phân tích ca known/unknown, nguyên nhân quan sát được vs giả thuyết vật lý, sửa acquisition đã test/chưa thể làm, lệnh chạy lại và artifact. Ghi rõ chưa hiệu chuẩn và chưa triển khai web. Không chỉ báo số unit tests hoặc ngưỡng không tìm được. Nếu T0/T1–T4 có blocker, nêu lý do và kết quả đã có, không tự thay manifest để ra số đẹp. T6 cần người vận hành thu thật; không đánh dấu hoàn thành từ code hoặc pilot mô phỏng.

**Quyết định hiện tại:** xây DSRM như một pipeline đơn giản có kiểm soát để tìm representation thực sự phân biệt người ngoài gallery; đánh giá ở cấp quyết định 3×1 bằng max score + OSCR và Top1, không chạy thêm vòng tìm ngưỡng. Song song sửa provenance thu tín hiệu và chuẩn bị pilot mới. Chỉ sau bằng chứng trên dữ liệu giữ riêng mới quay lại calibration open-set.

## 12. Triển khai và kiểm chứng ngày 16/12/2026

**Giữ D1 và D3 làm ứng viên nghiên cứu. Chưa mở hiệu chuẩn open-set.** D1 (mean30 + Response720) tăng OSCR từ **0,500 lên 0,607** so với Fixed Z trong demo hồi cứu và đặt hai lượt quen trên cả bảy lượt Huy. D3 (pre30 + Response720) cải thiện OSCR khác phiên từ **0,000 lên 0,395** so với Fixed Z, nhưng cả 20 tình huống quen vẫn có điểm thật thấp hơn lượt lạ mạnh nhất. Tại FPIR quan sát 0%, 5% và 10%, D3 nhận đúng **0/20**. Hai kết quả là bằng chứng trên dữ liệu đã được khảo sát, chưa đủ chọn cấu hình đưa vào web.

### 12.1 Kiến trúc thực chạy và đối chứng

```mermaid
flowchart LR
    R[Raw query và ba raw đăng ký] --> Q[Hash, QC, pha và nhịp đo]
    Q --> G[6 x 60 nền và 6 x 120 exposure]
    G --> B[Log BME rồi trừ M30 M60 hoặc P30]
    B --> S[Scale cố định sáu kênh từ archive]
    S --> X[Response720: 6 x 120]
    S --> F[Response36: 6 x 6]
    X --> D[Âm RMS cho ba cặp]
    F --> D
    D --> V[Top-1, max, margin và separation offline]
    V --> A[Pair AUC, Gallery ROC, OSCR và chồng lấn]
```

- **QC và splits.** Dùng loader đã chọn 125 raw trial, xác minh hash, đúng 60/120 điểm, nhịp và route lệnh SAMPLE. Giữ frame sát biên theo contract replay và lưu số cờ trong manifest. Khóa manifest **46 episode** và thứ tự A/B/C. Fit scale từ 68 raw archive tháng 11. Tập development ngày 1–3/12 gồm 39 tình huống quen và 123 lạ trên 24 query riêng. Demo ngày 4/12 có Dương, Phúc, Tài, bốn query quen sau đăng ký và bảy query Huy hồi cứu trước khi khóa gallery. Nhóm khác phiên có 20 quen và 200 lạ, từ 11 query riêng, với **hai cặp genuine UUID và 64 cặp impostor UUID** sau khử lặp. Archive, development và evaluation không giao raw. Một số phiên có cả query development và mẫu đăng ký test. Chưa có dữ liệu giữ kín mới hoặc xác nhận mọi người lạ chưa từng xuất hiện trong backbone.
- **Front.** Tính \(r_c(t)=g_c(E(t))-b_c\), với \(g_c\) là ln cho BME gas, tuyến tính cho A0–A3 và RH. M30 lấy trung bình 30 điểm baseline cuối, M60 lấy median 60 điểm, P30 lấy median 30 điểm hợp lệ ngay trước exposure cùng route và cadence. P30 có fallback median30 baseline để dùng khi cửa sổ không đạt. Trong 125 lượt, P30 đủ điểm toàn bộ, với **124 cửa sổ hoàn toàn ở WAIT_EXPOSURE và một cửa sổ 13 baseline + 17 WAIT_EXPOSURE**. Route không cho biết khí đã sạch hay người đã đặt mẫu.
- **Scale và representation.** Chia mỗi kênh cho đúng scale audit archive **IQR/1,349** của raw trong miền g, có sàn theo đơn vị. Dùng chung scale cho ba anchor để tách ảnh hưởng của mốc nền. Response720 giữ cả 120 điểm × 6 kênh. Response36 dùng bốn median 30 điểm, Q90−Q10 và slope least-squares theo thời gian chuẩn hóa −1 đến 1. Mỗi metric chấm ba cặp với \(s(q,r)=-\sqrt{\operatorname{mean}((x_q-x_r)^2)}\). Raw, V3/V4/F36 và điểm cặp Fixed Z, capped, Soft-min, Amplitude12 cũ làm đối chứng. Capped/Soft-min trong bảng dùng chính điểm đó để xếp hạng và dựng đường cong, khác với policy Fixed Z đề cử rồi qua gate.
- **Tái lập trước khi đánh giá.** Audit chạy lại vào thư mục mới. Đủ **160 dòng metric của 40 công đoạn × 4 cohort** và trace cặp trùng dữ liệu đã lưu. D1/D2/D3 xây lại trên cùng raw có độ lệch điểm tối đa lần lượt khoảng **2,15 × 10⁻⁵**, **3,17 × 10⁻⁷** và **2,76 × 10⁻⁷** so với stage subtraction tương ứng. Sai khác D1 chủ yếu do lấy trung bình trong miền log thay vì lấy log sau trung bình. Các cấu hình DSRM bỏ chia std theo trial, bridge, scaler đầu vào CNN, smoothing, MLP, Guard, encoder, Radius và promotion ở đường chính. Std theo trial, scaler 36 chiều và cosine tensor V4 chỉ chạy trong ablation để cô lập nguyên nhân.
- **Open-set.** Pair AUC khử lặp UUID cặp. Gallery AUROC dùng max ba điểm cho mỗi query-gallery. OSCR dùng đúng người quen Top-1 trong tử số CCR; điểm hòa vào cùng một nấc, thiếu bằng chứng không được nhận. Báo cả diện tích, điểm mô tả tại FPIR 0/5/10%, overlap genuine–impostor và kết quả cân bằng theo raw query. Sweep phục vụ dựng đường cong. Artifact không chứa ngưỡng vận hành.

### 12.2 Kết quả trước và sau

Mỗi ô theo thứ tự **Top-1 quen · Pair AUC · Gallery AUROC · OSCR AUC**. Mẫu số Top-1 lần lượt **39, 4, 20**. Cả 18 cách đủ ba điểm cho mọi tình huống đã qua QC. Bảy lượt Huy thuộc một danh tính, nên FPIR demo thay đổi theo bước **1/7**.

| Phương pháp | Development | Demo quen và Huy hồi cứu | Khác phiên |
| --- | ---: | ---: | ---: |
| Raw, log BME và scale kênh | 0 · .498 · .597 · .000 | 2 · .612 · .571 · .250 | 13 · .773 · .486 · .310 |
| V3 one-shot | 14 · .643 · .565 · .197 | 1 · .319 · .286 · .107 | 0 · .477 · .610 · .000 |
| V4 one-shot | 11 · .574 · .512 · .142 | 3 · .871 · .679 · .429 | 0 · .078 · .218 · .000 |
| Features36 trước đây | 21 · .541 · .451 · .223 | 2 · .552 · .464 · .179 | 10 · .531 · .399 · .237 |
| Fixed Z trước BME | 16 · .569 · .525 · .184 | 4 · .845 · .500 · .500 | 0 · .125 · .278 · .000 |
| Capped trực tiếp | 21 · .537 · .453 · .218 | 2 · .466 · .464 · .179 | 10 · .531 · .399 · .237 |
| Soft-min β=3 trực tiếp | 19 · .627 · .572 · .273 | 2 · .552 · .464 · .179 | 0 · .172 · .398 · .000 |
| Amplitude12 trực tiếp | 17 · .659 · .537 · .208 | 4 · .733 · .429 · .429 | 9 · .656 · .504 · .174 |
| **D1 M30 + 720** | 20 · .677 · .518 · .292 | **4 · .802 · .607 · .607** | 9 · .703 · .537 · .231 |
| D2 M60 + 720 | 20 · .687 · .545 · .301 | 4 · .767 · .464 · .464 | 9 · .672 · .468 · .205 |
| **D3 P30 + 720** | 19 · .577 · .480 · .222 | 2 · .647 · .643 · .429 | **11 · .695 · .679 · .395** |
| D4 M30 + 36 | 19 · .669 · .518 · .284 | 4 · .802 · .571 · .571 | 6 · .648 · .489 · .119 |
| D5 M60 + 36 | 19 · .663 · .520 · .285 | 4 · .776 · .464 · .464 | 9 · .656 · .454 · .191 |
| D6 P30 + 36 | 19 · .561 · .456 · .190 | 3 · .526 · .393 · .214 | 11 · .648 · .609 · .309 |
| D2 chia std từng trial | 9 · .546 · .587 · .106 | 2 · .672 · .250 · .179 | 6 · .383 · .345 · .099 |
| D5 thêm robust scaler 36D | 18 · .634 · .517 · .240 | 4 · .664 · .214 · .214 | 9 · .547 · .389 · .174 |
| Tensor đầu vào V4, RMS âm | 16 · .573 · .574 · .226 | 2 · .672 · .250 · .179 | 9 · .383 · .353 · .187 |
| Cùng tensor V4, cosine | 19 · .573 · .493 · .244 | 3 · .724 · .500 · .250 | 0 · .281 · .391 · .000 |

**Vùng FPIR thấp.** Ở 0/5/10%, D1 và D4 đều cho **2/4 quen đúng với 0/7 Huy** trong demo; Amplitude12 và V4 đạt **1/4**; Fixed Z đạt **0/4**. Trong development D1 có **3/3/6 lượt quen đúng** ở ba mốc trên, D4 có **3/3/3**. Trên khác phiên, **cả 18 cách đạt 0/20 ở cả ba mốc**. Đặc biệt, V3 khác phiên có Gallery AUROC 0,610 dù Top-1 và OSCR bằng 0. Điểm max có thể tách nhóm ở mức nào đó trong khi danh tính được gợi ý vẫn sai.

| Độ lặp và chồng lấn | Median điểm genuine cùng/khác phiên | Median impostor cùng/khác phiên | Median separation khác phiên |
| --- | ---: | ---: | ---: |
| Raw | −2,646 / −2,744 | −2,298 / −4,087 | +0,258 |
| D1 | −0,265 / −0,337 | −0,584 / −0,400 | −0,018 |
| D3 | −0,191 / −0,197 | −0,223 / −0,216 | +0,004 |
| D4 | −0,211 / −0,267 | −0,470 / −0,334 | −0,011 |
| V4 cosine | 0,795 / 0,251 | 0,529 / 0,400 | −0,478 |

Median độ lặp tính theo nhóm người–phiên trên các lượt đánh giá; median separation tính theo tình huống gallery. Ở D1 demo, q10/q50/q90 genuine score là **−0,577/−0,301/−0,266**, còn max của Huy là **−0,361/−0,327/−0,280**. Ở D3 khác phiên, genuine là **−0,194/−0,175/−0,156**, còn max impostor là **−0,267/−0,167/−0,153**. Artifact có AUROC và OSCR macro cân bằng theo raw query cùng phân bố của từng phương án.

### 12.3 Phân tích theo lượt đo và biến đổi

- **Dương `ae4c9651` và Tài `031ec545`.** D1 khớp đúng với điểm **−0,268** và **−0,265**, trước lượt Huy cao nhất **−0,279**. Đây là hai lượt tạo CCR 0,5 ở FPIR quan sát 0 của demo. Với D3, lượt Tài này xếp thành Dương. Sai khác bình phương đã scale ở A0 và A1 nhỏ hơn trên cặp Tài thật, còn A2/A3/BME/RH đều nhỏ hơn trên cặp Dương, khiến separation thành **−0,022**.
- **Tài `2c98945e` và Phúc `ee5096a8`.** D1 đề cử đúng cả hai, với separation lần lượt **+0,205** và **+0,077**, nhưng absolute **−0,334** và **−0,682** vẫn dưới lượt Huy mạnh nhất. A0 và A3 chiếm khoảng **86%** sai khác bình phương ở cặp Phúc đúng. Khi đổi sang P30, A0 của cặp với Tài nhỏ hơn cặp với Phúc (**0,490 so với 0,556**); cùng với A3/BME/RH dễ khớp hơn, Phúc tụt sau Tài, separation **−0,017**. Đây là bằng chứng từ các vector sau scale. Chưa xác định phần biến thiên đến từ đặt mẫu, khí tồn dư hay cảm biến.
- **Huy `d938cc62`, `214b8fbb`, `2909e155` và `a4dbe1ea`.** Fixed Z đặt `d938cc62` và `214b8fbb` lên Dương với max 1,799 và 1,749, cao hơn cả bốn lượt quen. D1 làm `d938cc62` chuyển sang Tài với margin chỉ **0,006**, nhưng `2909e155` và `a4dbe1ea` lại lên trước hai lượt quen yếu, với max **−0,279** và **−0,280**. Cặp `2909e155`–Tài có sai khác A1 **0,0008** và BME **0,0134**, thấp hơn cặp Tài thật `2c98945e` ở hai kênh đó. D1 thay đổi ca lạ khó nhất và vẫn còn chồng lấn.
- **Khác phiên.** D3 có **10/10** tình huống đúng từ `2c98945e`, nhưng chỉ **1/10** từ `031ec545`. Cùng lượt Huy `d938cc62` đạt **−0,148** với một reference Toàn và xuất hiện ở nhiều gallery. Đây là một lượt raw mạnh lặp qua gallery. Nó giúp giải thích vì sao OSCR chung tăng, trong khi CCR quan sát tại FPIR ≤ 10% vẫn bằng 0.
- **Đối chứng nhân quả có kiểm soát.** Trên cùng M60 và Response720, thay scale archive bằng std từng trial làm Pair AUC khác phiên **0,672 → 0,383**, Gallery AUROC **0,468 → 0,345**, OSCR **0,205 → 0,099**. Thêm scaler 36D vào D5 làm OSCR demo **0,464 → 0,214** dù Top-1 giữ 4/4. Đổi riêng tensor V4 từ RMS sang cosine đã làm Top-1 khác phiên **9/20 → 0/20** và OSCR **0,187 → 0,000** trước khi qua CNN. Encoder có thể làm đổi thứ hạng thêm. Riêng bước đổi metric đã đủ tạo ra phần suy giảm này.

### 12.4 Nhược điểm – Nguyên nhân – Cách giải quyết – Trạng thái xử lý

| Nhược điểm | Nguyên nhân có bằng chứng | Cách giải quyết | Trạng thái |
| --- | --- | --- | --- |
| D1 bỏ sót genuine yếu, D3 còn lỗi khác phiên | Max của Huy và các lượt lạ vượt nhiều điểm thật. Lợi ích D3 tập trung vào một trong hai raw Tài. | Khoá D1/D3 cho một pilot có nhiều người ngoài gallery đo sau đăng ký; kiểm chứng CCR ở FPIR thấp trên phiên giữ kín. | Đã đo hồi cứu; thiếu pilot mới. |
| P30 nhạy với thời điểm lấy mẫu | 124/125 cửa sổ P30 nằm hoàn toàn trong WAIT_EXPOSURE. Các ca Tài/Phúc đổi thứ hạng khi chỉ đổi mốc nền. | Đã thêm `mark sample_placed` ở WAIT_EXPOSURE. Khi MCU ACK, host ghi timestamp MCU, PWM, đường khí và khoảng thời gian đến EXPOSE. Dùng blank/control đo trễ đến chamber. | Code và kiểm thử emulator đã qua. Trễ khí thật chưa đo. |
| Warm-up thiếu provenance ở thời điểm quyết định START | Host cũ dùng cảnh báo sau ACK. Chưa có tiêu chí blank đủ căn cứ để buộc một ngưỡng ổn định. | Lưu snapshot quality, version, host timestamp và ước lượng MCU ngay trước khi gửi START; gắn vào metadata theo UUID/req ID. Giữ chính sách thao tác và PWM. | Đã sửa, đã kiểm thử metadata hồi đọc. Chưa đặt tiêu chí warm-up mới. |
| Scan sát biên có thể mang dữ liệu hai pha | Raw audit đếm 21/7.500 scan baseline và 14/15.000 scan exposure kết thúc sau biên hiệu dụng. | DSRM ghi cờ và giữ cùng manifest. Khi có pilot mới, đối chiếu timestamp từng sensor và thử cùng cohort trước khi thay quy tắc 60/120. | Đã audit. Chưa đổi QC mặc định. |
| Recovery và route chỉ phản ánh lệnh | 30 lượt recovery cũ ngắn, phù hợp event đã ghi; thiếu blank và hồi tiếp lưu lượng/van. | DSRM chấm tới cuối exposure. Đo blank sau recovery và kiểm tra route/lưu lượng vật lý trước khi đặt điều kiện mới. | Chưa có control thật. Bơm, van và firmware tải giữ nguyên. |
| Cờ export có thể xuất hiện trước khi raw bền vững | Writer cũ công bố finalized trước flush/fsync/close. | Dời atomic publish metadata sau khi raw đã sync và đóng, giữ nguyên barrier/seq. Nếu sync lỗi, metadata trước đó vẫn chưa finalized. Web và loader legacy giữ cách đọc cũ cho đến khi có migration hoặc adapter rõ ràng. | Đã sửa và kiểm thử cả trường hợp thành công lẫn lỗi sync. |

### 12.5 Tái lập, kiểm thử và quyết định

```powershell
$env:OPENBLAS_NUM_THREADS = '1'
$env:OMP_NUM_THREADS = '1'
$env:MKL_NUM_THREADS = '1'
& 'D:/PBL6/.venv/Scripts/python.exe' -B -m scripts.audit_one_shot_signal_pipeline --output runtime/ensemble/one_shot_open_set/dsrm/baseline_replay
& 'D:/PBL6/.venv/Scripts/python.exe' -B -m scripts.benchmark_one_shot_dsrm
& 'D:/PBL6/.venv/Scripts/python.exe' -B -m unittest tests.test_one_shot_dsrm tests.test_one_shot_open_set tests.test_one_shot_quality_aware tests.test_one_shot_signal_blocks tests.test_adaptive_candidate_rescue tests.test_multitrial_verification tests.test_primary_gallery_stability tests.test_conditional_radius_rescue
& 'C:/msys64/ucrt64/bin/python.exe' -B -m pytest -q tests/test_dataset.py tests/test_storage_layout.py tests/test_serial_session.py -k 'not existing_qt'
```

**30 kiểm thử benchmark và 41 kiểm thử acquisition/storage/serial đã qua.** Một kiểm thử giao diện Qt chưa chạy thành công vì môi trường pytest hiện có thiếu PySide6. Kiểm thử acquisition dùng emulator hoặc fixture, chưa mở COM hay thu mẫu trên thiết bị thật. Không ghi đè checkpoint, dữ liệu và artifact đối chứng, không đổi model web mặc định. [Benchmark DSRM](scripts/benchmark_one_shot_dsrm.py) · [Recorder](robonose_s3/recorder.py) · [Host hardware](robonose_s3/hardware.py) · [Test DSRM](tests/test_one_shot_dsrm.py) · [Test storage](tests/test_storage_layout.py) · [Test serial](tests/test_serial_session.py)

- **Giữ cho vòng kiểm chứng:** D1 cho demo cùng phiên và D3 cho khác phiên. Giữ C0/Fixed Z và raw làm đối chứng. D4 có thể dùng làm đối chứng nén Response36 ở demo; OSCR thấp hơn D1 và giảm mạnh khi khác phiên.
- **Dừng mở rộng trên kho này:** chia std theo trial, scaler 36D bổ sung và cosine tensor ở cấu hình đã thử. D2/D5/D6 giữ làm ablation đã đo. Không thêm Rescue, fusion hoặc CNN khi chưa có bằng chứng bổ trợ trên dữ liệu mới.
- **Cần làm trên thiết bị:** thu pilot có blank/control, nhiều người ngoài gallery sau đăng ký, giữ cùng gallery qua phiên và khóa dữ liệu theo người/phiên. Chỉ xem lại hiệu chuẩn khi biểu diễn có kết quả CCR ở FPIR thấp tốt hơn trên tập độc lập.

[Manifest](runtime/ensemble/one_shot_open_set/dsrm/manifest.json) · [Episode cố định](runtime/ensemble/one_shot_open_set/dsrm/episode_manifest.json) · [Scaler và sai số tái lập](runtime/ensemble/one_shot_open_set/dsrm/feature_artifacts.json) · [Bảng so sánh](runtime/ensemble/one_shot_open_set/dsrm/stage_metrics.csv) · [Kết quả và counts FPIR thấp](runtime/ensemble/one_shot_open_set/dsrm/open_set_metrics.json) · [Gallery ROC](runtime/ensemble/one_shot_open_set/dsrm/gallery_roc.csv) · [OSCR](runtime/ensemble/one_shot_open_set/dsrm/open_set_curves.csv) · [Trace và sai khác từng kênh](runtime/ensemble/one_shot_open_set/dsrm/pair_traces.json) · [Độ lặp](runtime/ensemble/one_shot_open_set/dsrm/repeatability.json) · [Chồng lấn theo gallery](runtime/ensemble/one_shot_open_set/dsrm/dominance_audit.csv) · [Audit acquisition](runtime/ensemble/one_shot_open_set/dsrm/baseline_replay/acquisition.json)

![OSCR, phân bố điểm tối đa và genuine separation](runtime/ensemble/one_shot_open_set/dsrm/open_set_audit.png)
