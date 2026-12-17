# RoboNose — DSRM: chẩn đoán mốc nền, phân rã khoảng cách và kiểm chứng open-set thực tế

> Ngữ cảnh kỹ thuật nối tiếp `ROBONOSE_DSRM_OPEN_SET_ARCHITECTURE_TASK.md` mục 12 (bản gửi ngày 16/12/2026). Đây là kiến trúc và quy trình đề xuất cho vòng kế tiếp, chưa có thực nghiệm mới. Mục tiêu: nhận đúng A/B/C và không gán tên người ngoài gallery. Không mở lại vòng quét ngưỡng trên kho tháng 12 cũ.

## 1. Quyết định sau vòng DSRM

Giữ đúng 3 người × 1 raw reference/người, khóa gallery, mỗi query là một raw trial. Sáu kênh A0–A3, BME gas, RH; baseline 60 điểm, exposure 120 điểm danh nghĩa 1 Hz. Không yêu cầu đo lại, không tự bổ sung reference, không train theo A/B/C. DSRM chấm đến cuối exposure. QC failure, thiếu evidence, chưa hiệu chuẩn và dự đoán người lạ là các trạng thái riêng. Web hiện hành không được thay mặc định từ kết quả hồi cứu.

| Phương pháp | OSCR dev (39/123) | OSCR demo (4/7) | OSCR khác phiên (20/200) |
|---|---:|---:|---:|
| Fixed Z raw | .184 | .500 | .000 |
| D1 mean30 + Response720 | .292 | .607 | .231 |
| D2 median60 + Response720 | .301 | .464 | .205 |
| D3 pre30 + Response720 | .222 | .429 | .395 |
| D4 mean30 + Response36 | .284 | .571 | .119 |
| D6 pre30 + Response36 | .190 | .214 | .309 |
| Raw log BME + fixed scale | .000 | .250 | .310 |

- D1 và D4 có 2/4 known đúng tại điểm khảo sát 0/7 Huy lọt; không mặc định cùng hai UUID nếu chưa đối chiếu trace. D1 dev CCR counts 3/3/6 tại FPIR khảo sát 0/5/10%, D4 3/3/3. D2 có OSCR dev nhỉnh hơn D1; không gọi D1 tốt nhất mọi tập.
- D3 khác phiên Top-1 11/20, Gallery AUROC .679, OSCR .395; 10/10 từ query `2c98945e`, 1/10 từ `031ec545`. Tất cả 18 cấu hình đạt 0/20 correct tại FPIR khảo sát 0–10%. Không chọn D3 làm production cross-session.
- D1 demo đúng Dương `ae4c9651` −.268 và Tài `031ec545` −.265, Huy max −.279. Tài `2c98945e` −.334, margin +.205; Phúc `ee5096a8` −.682, margin +.077. A0/A3 chiếm khoảng 86% squared mismatch của cặp Phúc thật. Huy `2909e155` −.279 và `a4dbe1ea` −.280. Huy `d938cc62` margin D1 .006, khác phiên D3 max −.148 với reference Toàn trong một gallery. Các UUID chỉ phục vụ truy vết offline.
- Cùng M60/R720, std theo trial làm OSCR cross .205→.099; D5 thêm robust scaler 36D làm OSCR demo .464→.214; đổi riêng metric tensor V4 từ RMS sang cosine làm OSCR cross .187→0. Không mặc định lỗi do CNN một mình. Dừng sweep std, scaler, cosine, mask, recovery, gain chung, R1, logistic và các nhánh đã thất bại.
- 125 raw, archive fit 68 raw; 46 episode. 39 known dev từ 24 query chung với unknown; 4 known + 7 Huy hồi cứu demo; 20 known cross chỉ hai genuine pair UUID, 200 unknown situations lặp qua gallery. Tất cả đã dùng nhiều vòng. Không coi đây là final test.
- Đã sửa host lưu quality snapshot trước START, marker `mark sample_placed` khi WAIT_EXPOSURE và lưu MCU ACK/time/path/PWM, recorder publish finalized sau sync/close raw. 30 benchmark tests + 41 acquisition/storage/serial tests qua; một Qt test chưa chạy thành công do thiếu PySide6. Chưa mở COM/chạy thiết bị thật, chưa kiểm trễ khí, recovery, blank, flow. Không làm lại T5 từ đầu.

## 2. Kiến trúc vòng tiếp theo: kiểm soát mốc nền + giữ DSRM đóng băng

```mermaid
flowchart TD
    A[Raw và provenance] --> B[QC / phase / timestamp]
    B --> C[Log BME, analog và RH tuyến tính]
    C --> D[M30 - D1 frozen]
    C --> E[P30 - D3 frozen]
    D --> F[Fixed archive scale / Response720]
    E --> F
    F --> G[Ba khoảng cách RMS A B C]
    G --> H[OSCR / CCR tại FPIR thấp / Top1]
    F --> I[Phân rã lệch mức và diễn biến offline]
    I --> J[Kiểm chứng giả thuyết anchor]
    K[Blank, marker, recovery và pilot mới] --> J
    J --> L[Chọn đúng một front trên dev giữ riêng]
    H --> L
    L --> M{Đủ evidence độc lập?}
    M -->|Không| N[Research-only / cải thiện thu tín hiệu]
    M -->|Có| O[Hiệu chuẩn riêng và test khóa kín]
```

Hai front tính song song chỉ để nghiên cứu; không OR hai quyết định, không chọn điểm cao hơn giữa hai front, không tự chọn D1 cho cùng phiên/D3 cho khác phiên bằng nhãn thật. Nếu có mode runtime biết được từ metadata và muốn dùng hai policy, phải chứng minh riêng; vòng này ưu tiên một front dùng chung.

## 3. Phân tích mốc nền và khoảng cách — phần offline có thể làm ngay

D1/D3 cùng miền g và cùng scale cố định `s_c` (IQR/1.349 raw archive, có floor). D1 lấy mean30 BASELINE cuối; D3 median30 ngay trước EXPOSE, fallback theo implementation. Trong 125 trial, 124 cửa sổ P30 hoàn toàn nằm WAIT_EXPOSURE, một gồm 13 baseline +17 WAIT. Route SAMPLE không chứng minh nền sạch. Đổi anchor là đổi mức cộng, không trực tiếp đổi hình dạng thời gian của exposure.

```text
x_M[c,t] = (g(E[c,t]) - b_M[c]) / s_c
x_P[c,t] = (g(E[c,t]) - b_P[c]) / s_c
h[c]     = (b_P[c] - b_M[c]) / s_c
x_P[c,t] = x_M[c,t] - h[c]
```

Đối với mỗi cặp q,r (cùng grid/timestamps và đủ 120 điểm):

```text
delta_M[c,t] = x_M(q)[c,t] - x_M(r)[c,t]
delta_P[c,t] = delta_M[c,t] - (h_q[c] - h_r[c])
mu_c = mean_t(delta[c,t])
L_c  = mu_c^2
V_c  = mean_t((delta[c,t] - mu_c)^2)
D^2  = mean_c(L_c + V_c)
s    = -sqrt(D^2)
```

`L_c` là sai khác mức đáp ứng trung bình, `V_c` là sai khác diễn biến quanh mức trung bình. Đây là đẳng thức toán học cho RMS bình phương, không phải decomposition sinh học và không tự chứng minh drift. Với M/P dùng cùng scale/grid, `V_c` phải bằng nhau trong tolerance; mọi khác biệt D1/D3 là ở `L_c`. Nếu sai kiểm tra lại domain, grid, scale, floor và fallback. Đừng dùng centered trace một mình làm metric production: bỏ mức có thể xóa thông tin danh tính. Không nhầm với Shape24 đã chia biên độ; decomposition này chỉ dùng chẩn đoán, giữ nguyên metric.

### 3.1 Output cần có

Đọc `runtime/ensemble/one_shot_open_set/dsrm/pair_traces.json`, `dominance_audit.csv`, `open_set_metrics.json`, artifact scale và loader thực tế. Tái sử dụng output, không chạy lại 40 công đoạn nếu hash không đổi. Nếu trace thiếu tensor thì trích lại riêng D1/D3 trên manifest cũ.

- Mỗi query-reference: anchor, h của q/r, L_c, V_c, D^2, reconstruction error, s và đóng góp từng kênh. Báo cả genuine và hard impostor, không chỉ ca sai. Chia theo cohort; dedup UUID pair, báo cluster người/phiên.
- Với Phúc `ee5096a8`, định lượng 86% A0/A3 chủ yếu là L hay V; đối chiếu với genuine khác và hard impostor. Với hai lượt Tài và Huy kể trên, kiểm tra thay đổi L giữa D1/D3 có lợi hay hại. Không loại/tăng trọng số kênh từ các UUID này.
- Vẽ raw baseline/WAIT/exposure và scaled response chung đơn vị/trục thời gian; marker nếu có. P30 cũ chưa có marker xác nhận thì ghi unknown placement. Xuất bảng chênh h và liên hệ WAIT duration/quality/boot/session ở mức mô tả; không suy nhân quả khi confound theo người/phiên.
- Tổng hợp dominance A/M từ artifact cho D1/D3: known đúng top1 bị bao nhiêu unknown vượt cả max và margin; có hay không trường hợp chưa bị chi phối. Mục đích là biết giới hạn của score hiện có, KHÔNG fit/sweep ngưỡng, KHÔNG mở gate. Hai genuine yếu có margin dương nhưng chưa chứng minh margin loại được mọi Huy.
- So macro raw-query OSCR/CCR với micro gallery situations; D3 phải ghi 10/10 vs 1/10 riêng từng Tài; nếu không có nhóm độc lập đủ, không báo CI giả.

### 3.2 Điều kiện cho phép nghiên cứu front tiếp

Nếu L chi phối lỗi và control thật xác nhận P30 bị nhiễm mùi hoặc offset phụ thuộc placement, sửa acquisition/anchor sạch; không trừ một offset riêng để ép query giống từng candidate. Nếu V chi phối và marker/control chứng minh có lệch onset/time, mới thử alignment theo mốc vật lý chung trước khi lấy feature, áp dụng cho query và ref như nhau, không chọn lag tối ưu riêng từng danh tính, không dùng DTW sweep. Nếu cả L/V overlap sau control, dừng mở metric trên kho cũ; không cap A0/A3 riêng hay fit trọng số từ các ca Phúc/Tài. Bất kỳ correction mới nào phải có control, nhóm dev giữ riêng và ablation đúng một yếu tố. Giữ D1/D3 nguyên vẹn làm đối chứng.

## 4. Kiểm chứng acquisition trên thiết bị thật

Mục tiêu phân biệt các nguồn sai lệch: mức nền, thời điểm mẫu tới chamber, carry-over, điều kiện môi trường, và mức đáp ứng thật của người. Không tự thay PWM, tải, firmware hay mẫu chuẩn nếu chưa xác nhận an toàn. Route/PWM command không thay thế feedback.

```mermaid
flowchart LR
    W[Warm-up theo thiết bị] --> B[Blank cùng path có nhãn]
    B --> E[Baseline theo protocol 60 điểm]
    E --> M[Đặt mẫu và mark sample_placed]
    M --> X[EXPOSE theo quy trình đã xác minh]
    X --> S[120 điểm / DSRM score offline]
    X --> R[Recovery và blank check]
    R --> N[Lượt tiếp theo khi đạt điều kiện control]
```

1. Kiểm tra bản host mới đọc được quality snapshot và marker ACK gắn đúng trial UUID, timestamp và path. Test Qt bằng môi trường có PySide6 nếu có; không sửa model để giải quyết lỗi môi trường. Xác minh recorder finalized sau raw sync/close trên dữ liệu thu mới. Giữ raw/hash/events.
2. Thu blank có metadata rõ, đúng đường lấy mẫu và quy trình thiết bị, đầu/cuối phiên và sau recovery theo protocol. Đo mức nền, noise, slope, residual và thời gian đáp ứng control. Blank không phải unknown human. Nếu có chuẩn ổn định được xác minh an toàn, đo lặp đầu/cuối để kiểm gain/response; không suy gain từ mùi người. Không tự đặt tiêu chí ổn định từ 7 Huy hoặc số liệu test.
3. Ghi marker đặt mẫu, EXPOSE time và nếu có feedback trễ khí tới chamber. Định nghĩa cùng một thao tác/vị trí/thời lượng cho mọi người. Không mặc định mốc pre30 sạch; nếu control cho thấy nó nằm sau onset thì không dùng như baseline sạch trong biến thể mới. Khóa điều kiện trước khi thu pilot test. Không tùy tiện kéo dài thời gian hoặc đổi điều khiển thiết bị ngoài thiết kế an toàn.
4. Thu đủ recovery đồng nhất nếu protocol cho phép, lưu profile/thời lượng và lý do thiếu; không dùng recovery bắt buộc để nhận diện trong DSRM exposure-only. Đánh dấu các scan sát biên; không lặng lẽ đổi contract 60/120. Nếu cần lọc/align, tạo ablation riêng cùng cohort và báo mất coverage.

## 5. Pilot 3×1 thật, không thêm reference hay bắt đo hai lần

Một nhóm sáu người có đồng ý tham gia, ID mã hóa: A/B/C đăng ký, D/E/F ngoài gallery. Ngày 1 thu đúng 3 reference, khóa gallery rồi đo xen kẽ/ngẫu nhiên hóa known và unknown. Mỗi query quyết định độc lập; hai raw mỗi người phục vụ đánh giá độ lặp. Ngày 2 giữ nguyên gallery, lặp query cả sáu người. Ghi thứ tự đã khóa/seed, session/boot, thời gian, quality, marker, route/PWM, nhiệt độ/RH nếu có, recovery, raw/hash và consent metadata phù hợp. Không gán tên thử nghiệm thật trên web từ điểm chưa hiệu chuẩn.

| Giai đoạn | Reference | Query known | Query unknown | Tổng |
|---|---:|---:|---:|---:|
| Ngày 1 | 3 | 6 | 6 | 15 |
| Ngày 2 | 0 | 6 | 6 | 12 |
| Tổng | 3 | 12 | 12 | 27 |

Chưa tính blank/control. Nếu có thể thu ít nhất hai nhóm sáu người không trùng identity (54 trial người + control), một dev để chọn front và một holdout để kiểm chứng; nếu cần hiệu chuẩn quyết định thì bổ sung cohort/phiên calibration riêng trước final test, không dùng holdout chọn threshold rồi gọi là test. Nếu chỉ đủ một nhóm, báo exploratory; ưu tiên cùng phiên theo thứ tự thật. Nếu chỉ có 3 enrolled và 1 unknown, kết quả không đủ kiểm chứng nhiều người lạ. Ngoài gallery không đồng nghĩa chưa từng train/scaler fit; kiểm provenance. Pilot nhỏ không chứng minh FPIR thấp; báo counts theo người/phiên.

### 5.1 Benchmark khóa trước

Giữ D1, D3, D4, D2 (dev control), Fixed Z cũ và raw control. So cùng gallery và raw, không thêm hàng chục biến thể. Scale/checkpoint từ archive cũ đóng băng cho vòng kiểm chứng đầu. Đo same-session/cross-session riêng, Gallery AUROC, OSCR AUC, CCR tại FPIR khảo sát 0/5/10% và counts, Top1, coverage, separation, pair AUC dedup; báo macro theo query/identity/session khi đủ. Điểm đường cong chỉ đánh giá, không export threshold. Không đổi front tùy ground truth/known-vs-unknown. Không chọn theo OSCR diện tích toàn vùng nếu CCR FPIR thấp không cải thiện.

Nếu có lợi ích ổn định qua nhiều người/phiên ở dev và cohort giữ riêng, khóa một metric và policy, đặt mục tiêu FPIR phù hợp trước test; hiệu chuẩn trên tập riêng đủ hỗ trợ, kiểm known wrong/no-name/invalid/uncalibrated và test độc lập. Không có evidence thì giữ research-only, không đưa vào web. Nếu thiết bị được kiểm soát mà signal genuine/impostor vẫn overlap, xem lại giới hạn cảm biến và kiểu lấy mẫu, không hứa thuật toán chắc chắn phân biệt được.

## 6. Task bàn giao Codex — phạm vi gọn

| Task | Nội dung | Điều kiện hoàn thành |
|---|---|---|
| P0 | Kiểm artifact/hash và báo cáo DSRM mới | Không tái chạy toàn bộ nếu đã khớp |
| P1 | Anchor delta + L/V decomposition D1/D3 | Reconstruction đúng, bảng genuine/hard impostor, plot, cohort rõ |
| P2 | Tóm tắt dominance và macro từ artifact có sẵn | Biết giới hạn max/margin, không fit ngưỡng |
| P3 | Kiểm tra host/recorder/marker mới và chuẩn bị lệnh/manifest thu | Không tự mở COM, thay điều khiển hay giả lập kết quả vật lý |
| P4 | Người vận hành thu blank/pilot thật | Dữ liệu thật, marker/control, gallery 3×1, split khóa |
| P5 | Replay D1/D3/D4/D2/Fixed/raw trên pilot | OSCR + CCR FPIR thấp, counts, báo cáo hạn chế |
| P6 | Chọn front hoặc dừng; hiệu chuẩn chỉ khi đạt điều kiện | Không tự mở thêm model/threshold trên archive |

P0–P3 là phần Codex làm offline được ngay. P4 cần thiết bị và người thật; nếu chưa có, báo `BLOCKED_REAL_ACQUISITION`, chuẩn bị đúng hướng dẫn thu và dừng vòng sweep. P5–P6 chưa làm nếu thiếu pilot; không tạo dữ liệu giả hoặc tự gọi data cũ là holdout mới. Giữ web mặc định và mọi artifact cũ.

## 7. Artifact và kiểm thử đề xuất

```text
scripts/audit_dsrm_anchor_components.py
# tái sử dụng scripts/benchmark_one_shot_dsrm.py và loader thật
runtime/ensemble/one_shot_open_set/dsrm_anchor_audit/
    manifest.json
    anchor_delta.csv
    pair_distance_components.csv
    dominance_summary.json
    cohort_summary.json
    plots/
    pilot_collection_protocol.md
    pilot_manifest_template.json
```

Tên file là gợi ý; kiểm repo trước khi tạo, không ghi đè artifact DSRM. Test reconstruction D^2=L+V, invariance V với anchor shift, common scale/grid, permutation A/B/C, không leak identity, missing/invalid fail closed, P30 fallback provenance, marker/UUID integrity, finalized sync failure. Test tổng hợp OSCR chỉ đếm known đúng tên, ties đúng quy tắc, mẫu số và cluster rõ. Không thêm threshold production.

Cập nhật cuối `ROBONOSE_DSRM_ANCHOR_DIAGNOSTICS_AND_PILOT.md` và README_START_HERE.md. Báo: kiến trúc thực dùng, công thức và metric, bảng nhược điểm–nguyên nhân có bằng chứng–cách xử lý–trạng thái, file code/artifact/lệnh chạy/tests, phần chưa thể làm trên thiết bị. Phân biệt quan sát với giả thuyết. Không báo thực nghiệm nếu chỉ viết code/fixture. Không chạy lại các hướng cũ nếu không có dữ liệu/giả thuyết mới.

**Quyết định:** ưu tiên kiểm chứng D1/D3 bằng acquisition mới. Chẩn đoán L/V là một phép audit có mục tiêu, không phải một verifier mới. Dừng nghiên cứu phần mềm trên kho cũ sau phép audit này nếu chưa có control/pilot mới.

## 8. Báo cáo thực hiện P0–P3 ngày 16/12/2026

**Đổi D1 → D3 chỉ thay phần lệch mức trung bình.** Sai khác diễn biến của từng cặp giữ nguyên trong sai số số học. P30 kéo các cặp thật khác phiên lại gần hơn, đồng thời kéo một số người lạ lại gần gần bằng hoặc hơn. Kết quả chưa đủ để chọn D1 hay D3 làm bộ nhận diện người lạ.

### 8.1 Kiến trúc thực chạy và kiểm tra P0

```mermaid
flowchart LR
    A[Manifest và artifact DSRM đã khóa] --> B[Đối chiếu hash và ba reference]
    B --> C[Đọc lại 44 raw qua loader DSRM]
    C --> D[M30 và P30 trên cùng domain, scale, grid]
    D --> E[Delta 6 x 120 cho từng cặp]
    E --> F[L và V trên sáu kênh, đối chiếu RMS lưu sẵn]
    F --> G[Phân tích genuine và hard impostor]
    A --> H[Dominance và OSCR cũ, cân lại theo raw]
```

- Kiểm SHA-256 của các checkpoint/setting đã khai báo, 68 raw và metadata archive dùng fit, 44 raw được đối chiếu, và tham chiếu của 46 episode. Dùng lại artifact xác nhận 160 dòng replay trước đó. Chỉ trích lại Response720 của D1/D3, giữ nguyên scale, thời gian, fallback và nhãn offline.
- Với mỗi cặp, tính \(h_c=(b_{P,c}-b_{M,c})/s_c\), \(\delta_P=\delta_M-(h_q-h_r)\). Phân rã \(L_c=\operatorname{mean}_t(\delta_c)^2\), \(V_c=\operatorname{mean}_t[(\delta_c-\operatorname{mean}_t\delta_c)^2]\), rồi kiểm \(D^2=\operatorname{mean}_c(L_c+V_c)\) và \(s=-\sqrt{D^2}\). Hai vector L, một vector V và hai vector h đều có sáu tọa độ. Không dùng L hoặc V riêng để quyết định danh tính.
- Khớp score và MSE từng kênh đã lưu trên **206 dòng cặp UUID sau khử lặp theo cohort**, gồm 107 development, 33 demo và 66 khác phiên. Sai số tái tạo tối đa **8,88 × 10⁻¹⁶**, sai khác V tối đa **6,66 × 10⁻¹⁶**, so tolerance **10⁻¹⁰**. Cùng cặp xuất hiện ở nhiều gallery chỉ làm tăng số tình huống, không tăng số lượt đo. Cột hard-outside trong bảng là hợp các cặp đạt max trong ít nhất một gallery ở D1 hoặc D3.

### 8.2 P1 – mức đáp ứng, diễn biến và từng ca sai

Số liệu dưới đây là **median của từng thành phần bình phương**, đã lấy trung bình sáu kênh trong mỗi cặp. Median từng cột được tính riêng. Hai cặp genuine khác phiên đều từ hai lượt Tài so với cùng reference, thuộc **một cụm người–phiên**.

| Cohort và nhóm cặp | Cặp UUID | Cụm người–phiên | L D1 | L D3 | V chung |
| --- | ---: | ---: | ---: | ---: | ---: |
| Development genuine | 9 | 4 | 0,01664 | 0,00889 | 0,02344 |
| Development hard-outside | 60 | 26 | 0,07248 | 0,01490 | 0,01859 |
| Demo genuine | 4 | 3 | 0,07010 | 0,01573 | 0,03240 |
| Demo hard-outside | 9 | 4 | 0,08751 | 0,01668 | 0,02685 |
| Khác phiên genuine | 2 | 1 | 0,08491 | 0,01270 | 0,01836 |
| Khác phiên hard-outside | 56 | 26 | 0,10978 | 0,01647 | 0,01995 |

| Ca | Phân rã và lý do đổi thứ hạng |
| --- | --- |
| **Phúc `ee5096a8` → Phúc `48024965`** | Ở D1, \(L=0,39807\), \(V=0,06638\). **85,7%** tổng squared mismatch là L. A0/A3 chiếm khoảng **86%** tổng mismatch; riêng hai kênh này có **95,1%** sai khác đến từ L. P30 hạ L cặp thật xuống **0,09515**, nhưng cặp với Tài có **L = 0,09314 và V = 0,05505**, thấp hơn cặp Phúc thật trên cả hai thành phần. D3 chuyển sang đề cử Tài. |
| **Tài `031ec545` → Tài `09d5a2be`** | D1: L **0,03191**, V **0,03810**, score **−0,265**. D3 hạ L cặp thật còn **0,00607**, nhưng hạ L cặp với Dương từ **0,19256 xuống 0,01646**. V của cặp Dương chỉ **0,01895**. D3 xếp Dương **−0,188** trên Tài **−0,210** dù chính cặp Tài cũng được cải thiện. |
| **Tài `2c98945e` và Huy `2909e155` → Tài `09d5a2be`** | D1 có L **0,08496** cho Tài thật và **0,04485** cho Huy. V của Tài thật tốt hơn, **0,02670 so với 0,03315**. Chênh L đủ lớn để Huy thắng về score. Với D3, L lần lượt còn **0,00997** và **0,01668** nên cặp Tài vượt cặp Huy này. Huy `d938cc62` vẫn đứng cao hơn Tài với điểm **−0,175**, so với **−0,191**. |
| **Huy `d938cc62` → Toàn `8a08f4ec` khác phiên** | P30 hạ L **0,11345 → 0,00142**, giữ V **0,02054**. Điểm tăng **−0,366 → −0,148**. Hai cặp Tài thật khác phiên chỉ đạt **−0,194** và **−0,156** với D3. Cặp Huy–Toàn lặp qua nhiều gallery, nên không diễn giải như nhiều người lạ độc lập. |

Trên 44 raw, median \(|h|\) theo A0/A1/A2/A3/BME/RH là **0,341 / 0,014 / 0,157 / 0,111 / 0,191 / 0,123** đơn vị đã scale. Tương quan hạng giữa độ dài WAIT và \(|h|\) nằm khoảng **−0,300 đến +0,020**, chưa cho thấy quan hệ mạnh nhất quán. Có 37 raw nối được với cảnh báo **UNCONFIGURED** sau ACK bằng timestamp MCU, 7 raw không có snapshot khớp. Không raw nào có marker placement. Cùng route lệnh SAMPLE chưa chứng minh P30 sạch hoặc đã chứa mẫu. Chưa xác định drift, thời điểm khí đến buồng hay khí tồn dư. [Phúc](runtime/ensemble/one_shot_open_set/dsrm_anchor_audit/plots/phuc.png) · [Tài](runtime/ensemble/one_shot_open_set/dsrm_anchor_audit/plots/tai.png) · [Huy](runtime/ensemble/one_shot_open_set/dsrm_anchor_audit/plots/huy.png)

### 8.3 P2 – giới hạn max/margin và mẫu số thực

Dominance chỉ so trong **cùng gallery**. Một lượt lạ chi phối khi có cả max và margin ít nhất bằng lượt quen đã xếp đúng. Kết quả được so lại với toàn bộ dòng D1/D3 trong artifact dominance. CCR cân bằng theo raw query dùng **chính điểm đã công bố** ở mỗi mốc khảo sát cũ. Không đặt lại điểm cắt cho macro.

| Cohort | D1 OSCR micro / macro raw | D3 OSCR micro / macro raw | D1 / D3 xếp đúng bị ít nhất một mẫu lạ chi phối |
| --- | ---: | ---: | ---: |
| Development | 0,292 / 0,406 | 0,222 / 0,307 | 15/20 / 17/19 |
| Demo hồi cứu | 0,607 / 0,607 | 0,429 / 0,429 | 2/4 / 0/2 |
| Khác phiên | 0,231 / 0,231 | 0,395 / 0,395 | 6/9 / 8/11 |

- **D1 demo:** Phúc bị cả **5 UUID Huy** chi phối; Tài `2c98945e` bị **1 UUID Huy** chi phối. Dương `ae4c9651` và Tài `031ec545` có max cao hơn toàn bộ 7 lượt Huy; kiểm tra lại D4 và xác nhận **cùng hai UUID**. D3 có 0/2 ca xếp đúng bị chi phối trên cả hai trục, nhưng cả hai vẫn có absolute thấp hơn max của Huy. Do đó CCR tại FPIR 0% vẫn **0/4** ở D3.
- **Development:** ở mốc FPIR khảo sát 0/5/10%, CCR micro D1 là **3/39, 3/39, 6/39**, cân bằng raw thành **1/9, 1/9, 2/9** tại đúng các điểm đó. D3 lần lượt **0/39, 6/39, 6/39**, cân bằng raw thành **0/9, 2/9, 2/9**.
- **Khác phiên:** D1 xếp đúng **3/10 và 6/10** cho hai raw Tài `031ec545`, `2c98945e`. D3 xếp đúng **1/10 và 10/10**. Ở các điểm FPIR khảo sát đến 10%, CCR của cả hai vẫn **0/20** theo tình huống và **0/2** khi cân bằng theo raw. Không tính khoảng tin cậy từ các gallery lặp.

### 8.4 P3, nhược điểm và trạng thái xử lý

| Nhược điểm | Nguyên nhân quan sát được | Cách giải quyết | Trạng thái |
| --- | --- | --- | --- |
| Phúc và một lượt Tài yếu ở D1/D3 | Sai khác mức chi phối cặp Phúc. P30 làm cả cặp thật và ứng viên sai gần hơn, dẫn đến đảo thứ hạng. | Giữ D1/D3 làm đối chứng, kiểm tra vị trí và thời điểm đặt mẫu với marker và blank. Chưa có căn cứ bỏ A0/A3 hoặc fit trọng số theo ca này. | Phân rã xong; nguyên nhân vật lý chưa xác nhận. |
| Hard impostor vẫn có điểm cao | P30 giảm L ở Huy–Toàn mà không thay V. Một số cặp ngoài gallery còn có V thấp ngang genuine. | Thu người lạ thật sau đăng ký và giữ gallery qua phiên. Đo thêm control để tách mức nền và carry-over khỏi đáp ứng của người. | Audit offline xong; chưa có pilot thật. |
| Mốc P30 và quality lúc START của raw cũ thiếu provenance | Không có marker trong 44 raw. Các cảnh báo UNCONFIGURED cũ không phải phép đo mức ổn định. | Dùng host hiện hành với snapshot START, `mark sample_placed`, đối chiếu ACK và `EXPOSE` qua UUID; thu blank cùng đường khí. | Test host/recorder bằng emulator/fixture qua; chưa xác minh tại chamber. |
| Có khả năng lẫn lượt hoặc thay lịch pilot | Gallery phải giữ đúng ba UUID và các query phải đo sau khi khóa đăng ký. | CLI khóa plan theo hash, ràng buộc UUID/raw SHA-256, chronology, hai phiên, marker, consent và finalized. Lịch có 27 lượt người và 6 blank mỗi nhóm. Đối chiếu người khác nhau giữa hai nhóm bằng bảng mã của người vận hành. | Đã sinh lịch, đã chạy validator rỗng. **BLOCKED_REAL_ACQUISITION**. |

**P0–P3 đã hoàn tất offline.** P4 cần người vận hành và thiết bị. P5/P6 đợi dữ liệu thật. Web, firmware, checkpoint và ngưỡng giữ nguyên. Xem [quy trình thu và lệnh plan/bind/check](docs/ROBONOSE_DSRM_PILOT_COLLECTION_PROTOCOL.md), [lịch mẫu](runtime/ensemble/one_shot_open_set/dsrm_anchor_audit/pilot_manifest_template.json) và [trạng thái pilot](runtime/ensemble/one_shot_open_set/dsrm_anchor_audit/pilot_status.json).

### 8.5 Code, artifact và kiểm thử

```powershell
$pilotPython = 'D:/PBL6/.venv/Scripts/python.exe'
& $pilotPython -B -m scripts.audit_dsrm_anchor_components
& $pilotPython -B -m unittest tests.test_dsrm_anchor_components tests.test_one_shot_dsrm tests.test_one_shot_open_set tests.test_one_shot_quality_aware tests.test_one_shot_signal_blocks tests.test_adaptive_candidate_rescue tests.test_multitrial_verification tests.test_primary_gallery_stability tests.test_conditional_radius_rescue
& 'C:/msys64/ucrt64/bin/python.exe' -B -m pytest -q tests/test_dataset.py tests/test_storage_layout.py tests/test_serial_session.py -k 'not existing_qt'
```

**34 test benchmark/audit và 41 test acquisition/serial/storage qua.** Test GUI Qt được loại khỏi lệnh vì môi trường pytest không có PySide6. Không mở COM hoặc thu giả lập làm dữ liệu pilot. [Code audit](scripts/audit_dsrm_anchor_components.py) · [CLI pilot](scripts/prepare_dsrm_pilot.py) · [Tests](tests/test_dsrm_anchor_components.py) · [Provenance](runtime/ensemble/one_shot_open_set/dsrm_anchor_audit/manifest.json) · [Anchor delta](runtime/ensemble/one_shot_open_set/dsrm_anchor_audit/anchor_delta.csv) · [L/V từng cặp](runtime/ensemble/one_shot_open_set/dsrm_anchor_audit/pair_distance_components.csv) · [Tổng hợp theo cohort](runtime/ensemble/one_shot_open_set/dsrm_anchor_audit/cohort_summary.json) · [Dominance và macro](runtime/ensemble/one_shot_open_set/dsrm_anchor_audit/dominance_summary.json)
