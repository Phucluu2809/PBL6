# RoboNose — Multi-Anchor DSRM: vòng thử cuối và khóa kiến trúc

> Phần bổ sung có phạm vi giới hạn cho `ROBONOSE_DSRM_FINAL_ARCHITECTURE.md`. Giữ nguyên lịch sử và kết quả cũ. Chỉ mở thêm đúng hai biến thể toán học từ D1/D3, bên cạnh D7 đã đề xuất. Đây là đặc tả chưa chạy; chưa có báo cáo D7 trong ngữ cảnh hiện tại. Nếu checkout đã chạy D7, đọc và tái sử dụng kết quả, không chạy lại vô ích.

## 1. Mục tiêu và căn cứ chọn hướng

Contract giữ đúng 3 người A/B/C, một raw reference mỗi người, một raw query, gallery đã khóa. Sáu kênh A0–A3, BME gas, RH; baseline 60 điểm, exposure 120 điểm danh nghĩa 1 Hz. Mục tiêu là nhận đúng tên và không gán tên người ngoài gallery, không phải chỉ tăng Top-1. Không đổi phần cứng, không train theo A/B/C, không bắt buộc recovery/đo lại, không tự cập nhật gallery. Giữ web hiện tại, checkpoint, raw và artifact cũ.

Căn cứ: báo cáo `ROBONOSE_DSRM_OPEN_SET_ARCHITECTURE_TASK.md` mục 12, `ROBONOSE_DSRM_ANCHOR_DIAGNOSTICS_AND_PILOT.md` mục 8 và README tổng hợp ngày 16/12. Kiểm tra tên/hậu tố file trong checkout, không coi các số dưới đây là kết quả tái chạy ở vòng này.

| Metric | Dev OSCR | Demo OSCR | Cross OSCR | Ghi chú |
|---|---:|---:|---:|---|
| D1 M30 + 720 | .292 | .607 | .231 | demo Top-1 4/4; 2/4 correct tại 0/7 Huy |
| D2 M60 + 720 | .301 | .464 | .205 | dev control |
| D3 P30 + 720 | .222 | .429 | .395 | cross Top-1 11/20; 0/20 correct tại FPIR <=10% |
| D4 M30 + 36 | .284 | .571 | .119 | cùng hai UUID demo vượt Huy như D1 |
| D6 P30 + 36 | .190 | .214 | .309 | cross Top-1 11/20; OSCR kém D3 |
| Fixed Z | .184 | .500 | .000 | demo Top-1 4/4 nhưng 0/4 tại 0/7 Huy |
| D7 median30 BASELINE + 720 | chưa có | chưa có | chưa có | phép đối chứng mốc nền đã định nghĩa |

Dữ liệu cũ: dev 39 known + 123 unknown situations; demo 4 known + 7 Huy hồi cứu, chỉ một người ngoài gallery và đo trước khi khóa gallery; cross 20 known + 200 unknown situations từ 11 query riêng, toàn bộ known đến từ hai raw Tài thuộc một cụm người–phiên. Mọi cohort đã dùng nhiều vòng. Không gọi đây là final blind test, không suy ra xác suất thành công hoặc FPIR thực tế từ số tình huống lặp.

### Vì sao chọn D1/D3, không ghép mọi model?

- V3/V4/CNN, Fixed Z, nhiều kiểu ensemble, R1, capped, radius, logistic, triplet, GMD, PCA, soft-min đã có báo cáo thất bại/giới hạn. Không có lý do lặp lại bằng ensemble lớn hơn. Cùng tensor V4 đổi RMS sang cosine đã làm cross Top-1 9/20 xuống 0/20.
- D1 và D4 cứu cùng hai genuine UUID (Tài 031ec545, Dương ae4c9651); chưa có bằng chứng D4 bổ sung những genuine D1 bỏ sót. Nén 36D cũng giảm OSCR cross. Không thêm D1+D4 mặc định.
- Shape/Recovery, Pearson, DTW, tỷ lệ/gain chung không được ủng hộ trên dữ liệu hiện có; không nới mask hoặc bù gain. Không học trọng số kênh từ hai raw Tài hay Huy.
- D1 và D3 có đánh đổi rõ ràng; cùng domain, scale, grid, RMS. Audit 206 cặp UUID theo cohort xác nhận V bất biến khi đổi anchor (sai số ~6.66e-16), chỉ L đổi. Đây là cơ sở để kết hợp có kiểm soát, không coi hai nhánh là độc lập.

## 2. Kiến trúc đề xuất (không thêm model học)

```mermaid
flowchart TD
    R[Raw query và ba reference đã khóa] --> Q[QC và phase 60/120]
    Q --> G[Log BME; analog và RH tuyến tính]
    G --> A[Anchor D1: mean30 BASELINE]
    G --> B[Anchor D3: median30 preEXPOSE]
    G --> C[Anchor D7: median30 BASELINE]
    A --> X[Response720 + fixed scale]
    B --> Y[Response720 + fixed scale]
    C --> Z[D7 đối chứng]
    X --> J[F1: trung bình squared distances]
    Y --> J
    A --> K[F2: midpoint anchor]
    B --> K
    J --> S[3 scores A B C]
    K --> S
    Z --> S
    S --> O[OSCR, AUROC, CCR vùng FPIR thấp]
    O --> V{Có lợi ích bổ trợ nhất quán?}
    V -->|Có| P[Chọn tối đa một ứng viên fusion để pilot]
    V -->|Không| D[Giữ D1/D3; đóng vòng offline]
```

Sơ đồ là các nhánh nghiên cứu độc lập, không OR/max accept, không đưa ba nhánh cùng chạy ra ba quyết định. Mỗi cấu hình chấm đúng ba người bằng cùng một metric. Chỉ khóa một policy sau khi có bằng chứng dev và dữ liệu mới. Không tự chọn D1/D3 theo nhãn thật hay ca cụ thể.

## 3. Công thức và hai phép thử duy nhất mới

### 3.1 D7 — hoàn tất phép đối chứng đã cam kết

`g_c(v)=ln(v)` cho BME gas dương, identity cho A0–A3/RH. `b_7=median(g(B_last30))` lấy đúng 30 điểm cuối pha BASELINE hợp lệ, không lấy WAIT_EXPOSURE. `X_7=(g(E)-b_7)/s_c` với s_c cố định từ archive artifact DSRM. RMS âm trên 6×120. So D7 với D1 (mean/median), D2 (30/60), D3 (vị trí window). Không mở anchor mới ngoài D7 và midpoint F2. D7 chưa có kết quả trong báo cáo được cung cấp; nếu đã chạy ở checkout thì chỉ đọc artifact/kiểm hash.

### 3.2 F1 — Multi-Anchor Energy Matching (phương án fusion chính)

Với một trial j, hai tensor dùng chung scale, phase và grid:

```text
X_M(j,c,t) = (g(E_j(c,t))-b_M(j,c))/s_c
X_P(j,c,t) = (g(E_j(c,t))-b_P(j,c))/s_c
h(j,c)     = (b_P(j,c)-b_M(j,c))/s_c
X_P        = X_M - h[:,None]
```

M = D1; P = D3, fallback đúng implementation cũ nếu pre30 thiếu. Với một query q và reference r_i:

```text
D_M2 = mean_{c,t}((X_M(q)-X_M(r_i))^2)
D_P2 = mean_{c,t}((X_P(q)-X_P(r_i))^2)
D_F1 = sqrt(0.5*D_M2 + 0.5*D_P2)
s_F1 = -D_F1
```

D1/D3 score gốc `s_M=-sqrt(D_M2)`, `s_P=-sqrt(D_P2)`. Có thể tái sử dụng chính score đầy đủ chính xác từ artifact để tính F1 = `-sqrt((s_M**2+s_P**2)/2)` nếu xác minh đúng định nghĩa, chung scale, không dùng score đã z-normalize/promote. Không cộng score signed một cách nhầm dấu; không lấy min distance (mở cửa cho impostor chỉ khớp một anchor), không lấy max similarity, không quét trọng số. Trọng số 0.5/0.5 là đối chứng định trước, không phải tối ưu.

F1 cũng tương đương nối hai Response720 rồi lấy RMS trên 1440 chiều, nhưng không cần tạo tensor 1440; thông tin V lặp lại và không trở thành hai quan sát độc lập.

### 3.3 F2 — Midpoint Anchor (phép đối chứng mới, không phải ensemble lớn)

```text
b_mid = 0.5*(b_M+b_P)           # tính trong cùng miền g, cho từng trial/kênh
X_mid = (g(E)-b_mid[:,None])/s_c
      = 0.5*(X_M+X_P)
D_F2  = sqrt(mean_{c,t}((X_mid(q)-X_mid(r_i))^2))
s_F2  = -D_F2
```

Giữ hai anchor đối chứng nguyên vẹn. F2 cần tensor hoặc L/V và h per pair, không suy ra từ hai scalar score đơn thuần. Không fit offset theo từng candidate; midpoint cố định tại feature extraction, áp dụng như nhau với enrollment/query. Không gọi midpoint là baseline sạch: P30 đa số nằm WAIT_EXPOSURE, có khả năng chứa đáp ứng mùi. Đây là giả thuyết xử lý tín hiệu, không phải bù drift vật lý đã chứng minh.

### 3.4 Tại sao F1 và F2 là phép so có ý nghĩa?

Với `delta_M = X_M(q)-X_M(r)`; `a = h(q)-h(r)`; `delta_P=delta_M-a[:,None]`. Đặt `mu_M=mean_t(delta_M)`, `mu_P=mean_t(delta_P)`, `V=mean_c(var_t(delta_M))` (population variance, ddof=0). Khi đó:

```text
D_F1^2 = V + mean_c(0.5*mu_M^2 + 0.5*mu_P^2)
D_F2^2 = V + mean_c((0.5*mu_M+0.5*mu_P)^2)
D_F1^2 = D_F2^2 + 0.25*mean_c(a^2)
```

F1 giữ một phần phạt khi hai trial có thay đổi anchor khác nhau; F2 bỏ phần phạt bất đồng đó. Nếu P30 vô tình kéo impostor lại gần, F1 có thể giữ bằng chứng từ D1. Nếu hai anchor bị lệch mức theo hai hướng, midpoint F2 có thể giảm sai khác genuine, nhưng cũng có thể kéo impostor gần hơn. Phần phạt có thể phản ánh nhiễu điều kiện đo chứ không phải danh tính. Không gọi F1 chắc chắn tốt hơn, hoặc F2 bù drift. Cả hai không thay V, không tạo thông tin cảm biến mới.

### 3.5 Kiểm tra tính khả thi bằng số liệu đã báo cáo (không phải benchmark fusion)

Từ mục 8.2 báo cáo anchor audit, dùng số L/V đã làm tròn:

- Tài 031ec545 so với Tài thật: D1^2 ≈ .03191+.03810=.07001; D3^2 ≈ .00607+.03810=.04417. F1 score xấp xỉ -.239. Cặp với Dương: D1^2≈.19256+.01895=.21151, D3^2≈.01646+.01895=.03541; F1 score≈-.351. F1 giữ cặp thật trên Dương, trong khi D3 xếp Dương trên Tài. Chưa chứng minh giữ Top-1 trước ứng viên còn lại hoặc loại được Huy.
- Huy d938cc62–Toàn 8a08f4ec khác phiên: D1^2≈.11345+.02054=.13399; D3^2≈.00142+.02054=.02196. F1 score≈-.279, thấp hơn -.148 của D3. Có thể giảm khớp nhầm, nhưng chưa biết score genuine trên chính gallery tương ứng.
- **Giới hạn thực:** Tài 2c98945e so với Tài đăng ký: D1^2≈.08496+.02670=.11166, D3^2≈.00997+.02670=.03667; F1≈-.272. Huy 2909e155 so với cùng reference: D1^2≈.04485+.03315=.07800, D3^2≈.01668+.03315=.04983; F1≈-.253. Huy vẫn có score cao hơn genuine ở cặp này. Không kỳ vọng F1 giải quyết tất cả người lạ.
- Phúc thật với D3 thua Tài cả L lẫn V tổng hợp; đổi trọng số L/V không âm trên riêng D3 không thể đảo thứ tự. Không quét trọng số L/V hoặc kênh để cứu UUID cụ thể.

Các phép tính là suy luận từ số làm tròn của báo cáo, không phải kết quả chạy code, không phải điểm OSCR dự đoán. F2 không suy được từ các L/V tổng hợp thiếu dấu mu/h; phải lấy trace thật.

## 4. Cách kiểm chứng vòng cuối (chi phí thấp)

| ID | Cấu hình | Việc cần chạy |
|---|---|---|
| B1/B2/B3/B4/B6 | D1/D2/D3/D4/D6 | cache từ artifact đã khớp hash |
| B0 | Fixed Z raw | đối chứng cũ, cache |
| D7 | median30 BASELINE + 720 | tính thêm nếu chưa chạy |
| F1 | mean squared distances D1/D3 | tính từ pair scores đã lưu |
| F2 | midpoint anchor + 720 | tính từ tensors hoặc L/V/h đúng dấu |

Chỉ hai biến thể mới F1/F2 ngoài D7. Không thêm F1(D1,D7), F1(D3,D7), D4+D6, grid trọng số, max/min/gate, KNN/LLR, MLP, CNN, scaler mới, bỏ kênh. Không chạy lại 40 công đoạn hoặc 360 tổ hợp. Nếu F1/F2 không tốt hơn, không sinh thêm F3. Không sửa thiết kế dựa trên UUID tháng 12 đã xem.

1. Đọc manifest 46 episode, artifact scale và hash raw, `gallery_scores.csv`/`pair_traces.json`/`pair_distance_components.csv`, kiểm tên và cấu trúc thực tế. Reuse code DSRM. Tái tính đúng phần thiếu, không thay đổi cohort để được số đẹp. Dữ liệu fit và test không lẫn raw/hash; nếu holdout thật chưa dùng thì khóa ứng viên trước khi mở.
2. Kiểm s_M,s_P là âm RMS thô hữu hạn, đúng 720D, cùng scale, không được dùng bù gain/promotion. F1 yêu cầu đủ hai score cho cả ba người. F2 yêu cầu cùng anchor validity/fallback cho reference/query. Không fallback chọn riêng theo từng ứng viên. Nếu thiếu dữ liệu báo unavailable và coverage, không thay bằng 0. D3 fallback giữ theo hợp đồng cũ, báo riêng tỷ lệ.
3. Chấm mọi episode cùng 3 reference. Tính p=unique argmax, A=max(s_i), M=A-second_max, true-score và Sep chỉ offline. Unknown không có true-score. Không xuất nhãn verified, không export threshold. Không thử ứng viên thứ hai.
4. Báo cáo Top-1, Pair AUC dedup, Gallery AUROC, OSCR AUC, CCR ở FPIR quan sát 0/5/10%, counts known wrong, hard unknown max, dominance A/M trong cùng gallery, coverage, macro raw/identity/session nếu đủ. Dựng ROC/OSCR bằng các score quan sát phục vụ đánh giá, không tối ưu ngưỡng vận hành hoặc margin. Demo FPIR bước 1/7, 0/7 không chứng minh FPIR thấp. Không gọi điểm mô tả trên curve là quyết định triển khai.
5. Phân tích bổ trợ trên cùng query: số genuine D1/D3 đúng/sai đồng thời, số known được cả hai / chỉ một branch xếp đúng, genuine top1 vẫn sai cả hai; với unknown so max F1/F2 với max D1/D3 và phân bố chồng lấn. Báo macro theo hai raw Tài riêng, không coi 20 gallery là 20 lượt độc lập. Không dùng oracle chọn nhánh theo nhãn thật, chỉ báo giới hạn offline.
6. Kiểm toán algebra: `D_F1^2 - D_F2^2 - 0.25*mean(a^2)` gần 0 theo tolerance; V bất biến. Check scale, QC, anchor domain và timestamps nếu không khớp. Unit tests: đối sánh đối xứng, hoán vị A/B/C, same raw score 0, invariant common scale, ties/missing, OSCR denominator, unknown giữ đủ 3 refs, không leak raw/label, không xuất policy threshold. Không tạo dữ liệu pilot giả.

## 5. Tiêu chí chốt — không tối ưu lại trên dữ liệu cũ

- Ưu tiên **CCR vùng FPIR thấp**, sau đó OSCR/Gallery AUROC, Top-1 và coverage; không chọn vì OSCR tổng tăng nhưng CCR thấp giảm hoặc vì một query lặp nhiều gallery. So cùng cohort và ghi rõ đánh đổi same-session/cross-session. D1 demo 2/4 ở 0/7 Huy là mốc tham khảo hồi cứu; cross 0/20 tại 0–10% là điểm nghẽn. Không dùng trực tiếp chúng làm điều kiện chứng nhận production.
- Nếu D7/F1/F2 cải thiện nhất quán trên dev có nhóm giữ riêng và không phá cohort khác: thêm tối đa một ứng viên mới vào pilot cùng D1/D3. Nếu chỉ cải thiện 1 UUID cũ, hoặc không đủ split hỗ trợ, ghi exploratory, không chọn làm mặc định. Nếu F1 và F2 tương đương, ưu tiên cấu hình đơn giản hơn (F2 một tensor) nhưng phải xem sự khác biệt và provenance P30; không tự nhận lợi ích.
- Nếu không có cải thiện hữu ích: giữ D1 ứng viên demo, D3 ứng viên khác phiên, D4/D2 đối chứng. Đóng vòng offline, không thêm thuật toán. D1/D3 không phải hai production mode đã xác minh.
- Nếu chưa có pilot thật, trả `RESEARCH_ONLY/UNCALIBRATED`, không bật web. P0–P3 audit/host/CLI đã hoàn tất (34+41 tests báo cáo; Qt thiếu PySide6). P4 BLOCKED_REAL_ACQUISITION. Người vận hành thu blank/control và pilot đúng 3×1, nhiều người ngoài gallery sau đăng ký, giữ gallery qua phiên; dùng plan/bind/check hiện hữu. Một nhóm 27 raw người + 6 blank theo plan, hai nhóm không trùng identity nếu khả thi. Hai query/người là thử độ lặp, không phải bắt đo hai lần để quyết định. Tách dev/calibration/test thực sự. Không tự mở COM, sửa PWM/firmware, giả lập kết quả vật lý.
- Sau pilot đủ hỗ trợ, khóa đúng một metric/anchor/policy, xác định FPIR target trước final test, hiệu chuẩn riêng absolute/margin, kiểm TPIR/FPIR/FNIR/wrong name/coverage/latency. Không coi reject-all hay lỗi QC là phát hiện người lạ. Không dùng hệ thống chưa kiểm chứng như biện pháp xác thực duy nhất.

## 6. Bàn giao và báo cáo cuối

Tái sử dụng `scripts/benchmark_one_shot_dsrm.py`, `scripts/audit_dsrm_anchor_components.py` và manifest hiện hữu; nếu cần, tạo script nhỏ `scripts/benchmark_dsrm_multi_anchor.py` và `tests/test_dsrm_multi_anchor.py` (tên gợi ý, kiểm checkout). Lưu output riêng `runtime/ensemble/one_shot_open_set/dsrm_multi_anchor/` gồm manifest/hash, gallery_scores.csv, metrics/curves, paired_complementarity.csv, identity_check.json, diagnostics và timing. Không ghi đè artifact hay đổi production.

Append mục báo cáo thực nghiệm vào file này, cập nhật `README_START_HERE.md` và tóm tắt quyết định vào `ROBONOSE_DSRM_FINAL_ARCHITECTURE.md`. Ghi kiến trúc đã chạy, công thức, kết quả theo cohort, nhược điểm–nguyên nhân quan sát được–cách xử lý–trạng thái, trace và lệnh chạy/test, phần chưa có pilot. Nếu D7 đã có kết quả thì trích nguồn và tái sử dụng. Báo cụ thể những gì không thể tính từ artifact và phần phải tái trích tensor. Không đánh dấu hoàn thành pilot nếu mới viết code/fixture.

**Chốt phạm vi:** D7 + F1 năng lượng hai anchor + F2 midpoint. Không thêm biến thể sau ba phép thử này trên archive. Mục tiêu của vòng cuối là kiểm chứng xem D1/D3 có bổ trợ thật ở vùng nhận diện người lạ hay chỉ thay đổi mức khớp chung. Nếu không, kết luận trung thực rằng giới hạn hiện tại cần kiểm chứng thu tín hiệu, không phải thiếu thêm model.

## 7. Kết quả thực nghiệm vòng cuối ngày 16/12/2026

**Giữ D1/D3 làm ứng viên nghiên cứu, không thêm D7/F1/F2 vào shortlist.** F2 nâng OSCR demo từ **0,607 lên 0,643** so với D1, nhưng không thêm lượt quen đúng tại FPIR thấp và mất lợi thế đó khi đổi phiên. F1/F2 cùng tăng Top-1 khác phiên lên **12/20**, hơn D3 một tình huống, nhưng đều giảm OSCR và Gallery AUROC so với D3. Cả ba cách mới vẫn **0/20 quen đúng** ở các mốc FPIR khác phiên 0%, 5% và 10%. D7 dẫn đầu OSCR development trong nhóm này nhưng thua ở các nhóm kiểm tra. [Quyết định khóa kiến trúc](ROBONOSE_DSRM_FINAL_ARCHITECTURE.md)

### 7.1 Kiến trúc và kiểm toán công thức

```mermaid
flowchart LR
    A[Artifact D1 D3 và audit L V h] --> Q[Khớp SHA256, UUID và gallery]
    R[44 raw đã qua QC] --> Q
    Q --> D[D7 median30 cuối BASELINE, Response720]
    Q --> F[F1 trung bình năng lượng D1 D3]
    Q --> M[F2 midpoint, bỏ phạt bất đồng anchor]
    D --> S[Ba điểm RMS âm trên cùng A B C]
    F --> S
    M --> S
    S --> O[Top-1, Pair AUC, Gallery AUROC, OSCR, CCR]
```

- Khớp SHA-256 của các artifact nguồn và setting/checkpoint đã khai báo. Kiểm lại raw/metadata của **68 lượt archive fit**, SHA-256 của **44 raw đánh giá** và đúng **46 episode**. Giữ nguyên thứ tự reference, query và cohort. Tái sử dụng sáu đối chứng **Fixed Z, D1, D2, D3, D4, D6** từ trace/metrics. Dừng ở 3 × 1, một lượt query. Không dựng lại 40 công đoạn hay chạy lại lưới.
- **D7** chưa có kết quả DSRM trong checkout trước vòng này. Lượt đầu đọc lại 44 raw qua loader cũ, lấy median trên **30 điểm cuối BASELINE** sau khi log BME, dùng scaler cố định và âm RMS trên **6 × 120**. So D1/D7 cô lập mean/median; D2/D7 cô lập 60/30 điểm trong BASELINE; D3/D7 cô lập vị trí cửa sổ median. Lượt xác minh lại đọc D7 từ cache có dấu vân tay provenance.
- **F1** tái sử dụng điểm âm RMS đầy đủ của D1/D3, với \(E_1=(s_{D1}^2+s_{D3}^2)/2\), \(s_{F1}=-\sqrt{E_1}\). Tương đương RMS trên 1.440 chiều ghép hai tensor, nhưng tính từ hai scalar. **F2** tính \(E_2=E_1-\frac14\operatorname{mean}_c[(h_q-h_r)^2]\), \(s_{F2}=-\sqrt{E_2}\), tương đương một tensor 720 chiều với baseline midpoint trong miền log BME. Dùng h từ audit từng cặp, cùng scale/grid. Không dùng điểm đã chuẩn hóa theo gallery, promotion hay trọng số học. D3 có **0/44 fallback** trong cohort đã chấm.
- Trên **206 dòng cặp UUID sau khử lặp theo cohort**, sai số tối đa của đẳng thức \(E_1-E_2=\frac14\operatorname{mean}(h_q-h_r)^2\) là **2,22 × 10⁻¹⁶**, sai số so F1 với L/V là **1,28 × 10⁻¹⁵**. Khi trích tensor cho D7, tính độc lập midpoint trực tiếp để đối chứng F2, sai khác tối đa **1,26 × 10⁻¹⁴**. V bất biến trong **6,66 × 10⁻¹⁶**. Lần chạy cache giữ lại kiểm tra midpoint trực tiếp từ lần đầu nếu provenance trùng.

### 7.2 So sánh trên cùng cohort

Mỗi ô là **Top-1 quen · Pair AUC · Gallery AUROC · OSCR AUC**. Mẫu số Top-1 lần lượt là **39, 4 và 20**. Đủ ba điểm cho mọi query được nhận vào manifest.

| Cấu hình | Development 39 quen / 123 lạ | Demo 4 quen / 7 Huy hồi cứu | Khác phiên 20 quen / 200 lạ |
| --- | ---: | ---: | ---: |
| Fixed Z trước BME | 16 · .569 · .525 · .184 | 4 · .845 · .500 · .500 | 0 · .125 · .278 · .000 |
| **D1 M30 + 720** | 20 · .677 · .518 · .292 | 4 · .802 · .607 · .607 | 9 · .703 · .537 · .231 |
| D2 M60 + 720 | 20 · .687 · .545 · .301 | 4 · .767 · .464 · .464 | 9 · .672 · .468 · .205 |
| **D3 P30 + 720** | 19 · .577 · .480 · .222 | 2 · .647 · .643 · .429 | 11 · .695 · **.679 · .395** |
| D4 M30 + 36 | 19 · .669 · .518 · .284 | 4 · .802 · .571 · .571 | 6 · .648 · .489 · .119 |
| D6 P30 + 36 | 19 · .561 · .456 · .190 | 3 · .526 · .393 · .214 | 11 · .648 · .609 · .309 |
| **D7 median30 BASELINE** | **23 · .685 · .522 · .356** | 4 · .784 · .571 · .571 | 6 · .688 · .552 · .140 |
| **F1 energy** | 19 · .671 · .541 · .295 | 4 · .793 · .607 · .607 | 12 · .734 · .546 · .317 |
| **F2 midpoint** | 19 · .651 · .542 · .277 | **4 · .767 · .643 · .643** | 12 · .781 · .646 · .378 |

| Phương pháp | Quen đúng · lạ lọt ở FPIR khảo sát 0% / 5% / 10%, development | Demo | Khác phiên |
| --- | --- | --- | --- |
| D1 | 3·0 / 3·0 / 6·9 | 2·0 / 2·0 / 2·0 | 0·0 / 0·0 / 0·0 |
| D3 | 0·0 / 6·3 / 6·3 | 0·0 / 0·0 / 0·0 | 0·0 / 0·0 / 0·0 |
| D7 | 3·0 / 3·0 / 3·0 | 2·0 / 2·0 / 2·0 | 0·0 / 0·0 / 0·0 |
| F1 | 3·0 / 6·3 / 6·3 | 2·0 / 2·0 / 2·0 | 0·0 / 0·0 / 0·0 |
| F2 | 0·0 / 6·3 / 6·3 | 2·0 / 2·0 / 2·0 | 0·0 / 0·0 / 0·0 |

Đây là các điểm **mô tả đường cong**. D1/D7/F1/F2 cùng có hai lượt demo đứng trước cả bảy Huy, là Dương và Tài `031ec545`. FPIR demo có bước **1/7** vì chỉ có bảy query lạ từ một người, đo trước khi khóa gallery. Khác phiên có 20 tình huống quen từ **hai raw Tài**, cùng một cụm người–phiên. OSCR macro cân bằng theo raw lần lượt **.451/.404/.377** cho D7/F1/F2 ở development, và **.140/.317/.378** khác phiên. Ở mốc FPIR 10% development, CCR raw cân bằng là **1/9, 2/9, 2/9** tương ứng. Không có ước lượng độ tin cậy độc lập từ các gallery lặp.

### 7.3 Bổ trợ và các cặp khó

- **Top-1 D1/D3.** Development có **17 cả hai đúng, 3 chỉ D1, 2 chỉ D3, 17 cả hai sai**. F1/F2 đúng 19, mất cả ba tình huống chỉ D1 đúng và giữ hai ca chỉ D3 đúng. Demo có **2 cả hai đúng, 2 chỉ D1**, cả ba cấu hình mới đều khôi phục đúng bốn tên. Khác phiên có **6 cả hai đúng, 3 chỉ D1, 5 chỉ D3, 6 cả hai sai**. F1/F2 giữ sáu và ba ca đầu, mất cả năm ca chỉ D3, đồng thời xếp đúng ba ca hai nhánh từng sai. Kết quả riêng theo raw là **6/10 + 6/10** cho mỗi fusion, so với **1/10 + 10/10** của D3. Đây là bổ trợ xếp hạng, chưa chuyển thành thêm lượt quen đúng ở vùng FPIR thấp.
- **Tài `031ec545` và Phúc `ee5096a8` demo.** F1/F2 khôi phục đúng tên mà D3 đã xếp sai. Tài với reference thật đạt **−0,238943 / −0,213347**. Phúc thật lần lượt **−0,5594 / −0,5280**, vẫn dưới lượt Huy mạnh nhất. Cặp Phúc có sai khác mức lớn ở A0/A3 theo audit L/V trước.
- **Huy `2909e155` so Tài và Tài thật `2c98945e`.** Cùng reference Tài, F1 cho Huy **−0,252804**, cao hơn Tài thật **−0,272324**. F2 kéo cả hai lên và vẫn xếp Huy trên, **−0,244009 so với −0,244068**. Phần phạt bỏ đi của Tài thật **0,01459** lớn hơn của Huy **0,00437**, nên F2 thu hẹp chênh lệch, nhưng vẫn chưa đảo được thứ tự. Huy này cũng có margin cao hơn Tài ở F1 và F2.
- **Huy `d938cc62`–Toàn `8a08f4ec` khác phiên.** F1 hạ điểm cặp từ **−0,14817 của D3 xuống −0,27923**; F2 cho **−0,23340**. Tuy vậy, max người lạ mạnh nhất của cả F1 và F2 chuyển sang lượt Huy `ae433ea9` với Châu, lần lượt **−0,20839 và −0,15627**. Chặn độ khớp của một hard impostor đã biết chưa đủ cải thiện cả đường cong vùng lỗi thấp.
- **Dominance trong cùng gallery.** Số tình huống quen khác phiên xếp đúng nhưng vẫn có ít nhất một người lạ bằng hoặc cao hơn cả max và margin là D7 **3/6**, F1 **9/12**, F2 **7/12**, D3 **8/11**. Ở demo, mỗi cách mới vẫn có **2/4** lượt xếp đúng bị chi phối. Không dùng kết quả này để fit margin, bỏ kênh hay viết ngoại lệ theo UUID.

### 7.4 Nhược điểm – nguyên nhân – cách giải quyết – trạng thái

| Nhược điểm | Nguyên nhân quan sát được | Cách giải quyết | Trạng thái |
| --- | --- | --- | --- |
| D7 tăng OSCR development nhưng giảm khác phiên | Chỉ đổi mean/median tại cùng 30 điểm BASELINE khiến Top-1 khác phiên **9/20 → 6/20** và OSCR **.231 → .140** so với D1 | Giữ D7 làm đối chứng đã chấm. D1 giữ vị trí ứng viên cùng phiên. | Đã chạy và kiểm cache; không chọn D7. |
| F1 giữ thêm bằng chứng từ D1 nhưng hard impostor đổi ca | Trung bình năng lượng hạ điểm Huy–Toàn, nhưng một lượt Huy khác vẫn dẫn đầu và không tăng CCR vùng FPIR thấp | Dùng trace để kiểm tra overlap trên tập giữ riêng nếu có. Khóa công thức, dừng thử trên kho cũ. | Đã kiểm số và algebra; không chọn F1. |
| F2 cải thiện demo nhưng không vượt D3 khác phiên | Bỏ phần phạt bất đồng anchor kéo cả genuine lẫn impostor lại gần. OSCR demo **.607 → .643** so D1 mà CCR thấp giữ 2/4. Khác phiên **.378 < .395** của D3 | Giữ D1/D3 cho nghiên cứu. Dùng tiêu chí CCR thấp và cohort độc lập nếu có dữ liệu để kiểm chứng tiếp. | Đã chạy; không chọn F2. |
| Nhóm hiện có thiếu tính độc lập | Demo chỉ một người lạ hồi cứu; nhóm quen khác phiên có hai raw Tài lặp qua nhiều gallery | Dùng dữ liệu độc lập đúng 3 × 1 nếu có. Quy trình đo thuộc phần vận hành, ngoài phạm vi vòng xử lý data này. | Chưa có pilot; không mở hiệu chuẩn người lạ. |

### 7.5 Chạy lại và artifact

```powershell
& 'D:/PBL6/.venv/Scripts/python.exe' -B -m scripts.benchmark_dsrm_multi_anchor
& 'D:/PBL6/.venv/Scripts/python.exe' -B -m unittest tests.test_dsrm_multi_anchor tests.test_dsrm_anchor_components tests.test_one_shot_dsrm tests.test_one_shot_open_set tests.test_one_shot_quality_aware tests.test_one_shot_signal_blocks tests.test_adaptive_candidate_rescue tests.test_multitrial_verification tests.test_primary_gallery_stability tests.test_conditional_radius_rescue
```

**38 unit test benchmark/audit đã qua.** Chạy thật một lượt trích D7 và đối chiếu F2 với tensor trực tiếp, rồi chạy lại dùng cache D7. Các kết quả dùng raw cũ; chưa có thử nghiệm độc lập hoặc thu pilot thật. [Code benchmark](scripts/benchmark_dsrm_multi_anchor.py) · [Unit tests](tests/test_dsrm_multi_anchor.py) · [Manifest](runtime/ensemble/one_shot_open_set/dsrm_multi_anchor/manifest.json) · [Kiểm toán công thức](runtime/ensemble/one_shot_open_set/dsrm_multi_anchor/identity_check.json) · [Metrics và điểm FPIR thấp](runtime/ensemble/one_shot_open_set/dsrm_multi_anchor/open_set_metrics.json) · [OSCR](runtime/ensemble/one_shot_open_set/dsrm_multi_anchor/open_set_curves.csv) · [Gallery ROC](runtime/ensemble/one_shot_open_set/dsrm_multi_anchor/gallery_roc.csv) · [Điểm từng gallery](runtime/ensemble/one_shot_open_set/dsrm_multi_anchor/gallery_scores.csv) · [Bổ trợ từng ca](runtime/ensemble/one_shot_open_set/dsrm_multi_anchor/paired_complementarity.csv) · [Năng lượng/phần phạt mỗi cặp](runtime/ensemble/one_shot_open_set/dsrm_multi_anchor/pair_components.csv)
