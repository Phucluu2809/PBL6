# TASK — RoboNose: Selective Verification bằng hai ngưỡng

## 1. Mục tiêu và phạm vi

Xây dựng cơ chế open-set **ba vùng điểm** sau khi Fixed Z + BME đề xuất ứng viên Top-1:

- Điểm quá thấp (`g < L`): không khớp, không gán tên.
- Điểm đủ cao (`g >= H`): xác nhận trực tiếp nếu đạt điều kiện xác minh tối thiểu đã hiệu chuẩn.
- Điểm ở giữa (`L <= g < H`): chạy verifier nâng cao Radius + Margin + Soft-min Membership (beta=3); chỉ xác nhận nếu verifier pass.

Đây là một chính sách **chọn đường xác minh**, không phải thêm một tầng veto bắt buộc cho toàn bộ lượt đo. Tầng chọn ứng viên giữ nguyên; mọi nhánh chỉ được xác nhận ứng viên ban đầu. Không mở rộng Top-K, không retrain CNN, không thay checkpoint/scaler/preprocessing, không sửa mặc định web trong vòng benchmark.

Mục tiêu chính: giảm người lạ bị gán nhầm tên, không đạt mục tiêu bằng cách từ chối tất cả người quen. Mốc đối chiếu khác phiên (11 quen/11 lạ mô phỏng, target 25%): Fixed + Radius `4 · 1 · 0`, Fixed + Radius + Soft-min beta=3 `3 · 0 · 0`, V4 + capped `3 · 0 · 0`. Ký hiệu: quen đúng · lạ bị gán tên · quen sai tên. Mục tiêu khảo sát `>=4 · 0 · 0`, chưa phải kết quả đã đạt.

Nguồn triển khai là mục 12 của [ROBONOSE_SOFTMIN_OPEN_SET_TASK.md](ROBONOSE_SOFTMIN_OPEN_SET_TASK.md), cùng code và trace từ các benchmark Soft-min, multi-representation và open-set. Các ngưỡng tháng 12 chỉ dùng cho benchmark.

## 2. Kiến trúc tổng thể

```mermaid
flowchart TD
    Q[Raw trial: 6 kênh, baseline 60, exposure 120] --> QC{QC hợp lệ?}
    QC -->|Không| INV[INVALID: đo lại]
    QC -->|Có| PRE[Tiền xử lý hiện tại]
    PRE --> F[V3 64D / V4 192D / F36]
    G[Gallery hợp lệ] --> R[Fixed Z + BME selector]
    F --> R
    R --> C[Ứng viên Top-1: i_star]
    F --> E[Điểm gốc trước BME và signed margin]
    G --> E
    C --> E
    E --> S[Confidence score g của ứng viên]
    S --> B{So sánh với L và H}
    B -->|g nhỏ hơn L| N[NO_NAME: không khớp]
    B -->|L đến dưới H| V[Advanced verifier]
    B -->|g từ H trở lên| A{Điều kiện xác minh tối thiểu đạt?}
    A -->|Có| K[KNOWN: xác nhận i_star]
    A -->|Không| V
    F --> V
    G --> V
    C --> V
    V --> D{Radius + Margin và Soft-min pass?}
    D -->|Có| K
    D -->|Không| X[NO_NAME / UNCERTAIN: đo lại]
    CAL[Artifact ngưỡng đã hiệu chuẩn offline] --> B
    CAL --> A
    CAL --> V
```

Trong inference, tên do selector đề xuất chỉ là **candidate nội bộ**, chưa phải kết quả nhận diện. Chỉ nhánh `KNOWN` được trả danh tính xác nhận. Nhánh thấp là từ chối open-set (có thể hiển thị “Không khớp với người đã đăng ký”), không phải bằng chứng chắc chắn người đang đo là người lạ thật. Nếu thấp vì margin mâu thuẫn nhưng toàn gallery có điểm tuyệt đối cao, trả `UNCERTAIN`, không khẳng định UNKNOWN. `INVALID`, `EMPTY_GALLERY`, `UNCALIBRATED` là trạng thái riêng.

## 3. Confidence Gate — định nghĩa điểm và hai ngưỡng

### 3.1. Tính điểm ứng viên từ Fixed Z trước BME

Dùng đúng điểm pair Fixed Z của code hiện có, trước khi BME promote; BME chỉ thay thứ hạng chọn ứng viên, không được làm tăng confidence.

```text
z_j(q,r) = (s_j(q,r) - mu_j) / max(sigma_j, eps_j)
S_fixed(q,r) = w3*z_3 + w4*z_4 + wF*z_F36
S_i = max_{r thuộc identity i} S_fixed(q,r)
i_star = identity do Fixed Z + BME chọn theo pipeline cũ
A = S_i_star
M = S_i_star - max_{j != i_star} S_j
A_gallery = max_i S_i
```

Dùng đúng weights, scaler và aggregation từ artifact local, không hardcode số làm tròn hay tự đổi công thức. Nếu implementation cũ khác pseudocode, giữ đúng score gốc đã xác minh. Margin tính theo **danh tính khác**, không phải reference thứ hai của cùng người; có thể âm nếu BME chọn ứng viên khác người có raw Fixed Z cao nhất.

### 3.2. Điểm gate chính: kết hợp absolute và margin

Dùng hai anchor và hai scale robust được fit từ dữ liệu archive/inner validation hợp lệ, không fit theo query/gallery test:

```text
h_abs = (A - a0) / sA
h_margin = (M - m0) / sM
g = min(h_abs, h_margin)
```

- `a0`, `m0`: anchor điểm tuyệt đối và signed margin của verifier tối thiểu; lấy từ calibration archive/inner split, theo quy tắc cố định trước (tối đa known đúng dưới giới hạn false accept và known sai tên). Không lấy từ ngày outer test.
- `sA`, `sM`: IQR (hoặc robust scale cố định) của evidence trên fit, có sàn dương chống chia 0.
- `g` càng cao thì cả hai bằng chứng càng mạnh; không phải xác suất người quen. `g >= 0` tương đương cả hai điều kiện anchor pass.
- Hai ngưỡng routing `L < H`, với `H >= 0` trong bản gate slack. Vì thế nhánh cao luôn đạt cả absolute và margin tối thiểu. Kiểm tra lại hữu hạn, tie/missing theo hợp đồng cũ trước khi xác nhận.
- `L` không bắt buộc dương. Mỗi ngưỡng là tham số cần hiệu chuẩn, không đặt tay theo các UUID test.

Lý do chọn hai evidence: báo cáo trước đã có người lạ đạt raw Fixed Z cao và margin lớn; một điểm cao đơn lẻ không đủ. Gate này vẫn có thể sai nếu hai evidence cùng cao, nên phải kiểm tra FPIR của nhánh cao riêng.

### 3.3. Ablation để biết chọn điểm nào hợp lý

| Gate | Confidence | Điều kiện nhánh cao |
|---|---|---|
| G0 | Raw Fixed Z absolute `A` | Absolute và margin anchor pass; nếu không thì chuyển sang middle |
| G1 (chính) | `min(h_abs, h_margin)` | `H >= 0`, cả hai anchor pass |
| G2 | Minimum normalized slack của Radius + Margin cũ | Cả hai radius anchor pass; chỉ khảo sát nếu G1 không đủ phân biệt |

G2 dùng đúng radius score và signed margin hiện hành, scale/anchor fit ngoài test; không dùng score BME promote. G2 là đối chứng cho cách định nghĩa gate, không phải một model mới. Chạy G0/G1 trước, chỉ mở G2 khi cần. Không thêm gate học sâu hoặc hàng loạt feature ở vòng này.

Nếu thiếu đối thủ để tính margin, score không hữu hạn, hoặc không có anchor/calibration hợp lệ: không vào nhánh xác nhận cao. Khi không đủ dữ liệu để verifier nâng cao quyết định thì trả `UNCALIBRATED` hoặc `UNCERTAIN`, không gán tên.

## 4. Advanced Verifier — chỉ chạy ở vùng giữa

```mermaid
flowchart LR
    C[Candidate i_star] --> R[Radius score và signed margin]
    F[Features36 hiện tại] --> R
    C --> M[Membership của cùng candidate]
    V3[V3 raw identity score] --> CNN[CNN mean sau Fixed Z chuẩn hóa]
    V4[V4 raw identity score] --> CNN
    CNN --> SM[Soft-min beta=3]
    F --> SM
    SM --> M
    R --> J{Cả hai pass?}
    M --> J
    J -->|Có| K[KNOWN: i_star]
    J -->|Không| N[NO_NAME / UNCERTAIN]
```

Tái sử dụng chính xác cấu hình T4 beta=3 của `scripts/benchmark_unknown_softmin.py`. Không quét beta mới trong task này.

```text
rscore_i = old_radius_score(q,i,G)
rmargin_i = old_radius_signed_margin(q,i,G)
R_pass = (rscore_i_star >= t_radius) AND (rmargin_i_star >= t_rmargin)

C_i = (Z3_i + Z4_i) / 2
F_i = ZF36_i
soft_i = -log(0.5*exp(-3*C_i) + 0.5*exp(-3*F_i)) / 3
S_pass = (soft_i_star >= t_soft)
Advanced_pass = R_pass AND S_pass
```

Tính Soft-min bằng logsumexp ổn định số học; giữ đúng thứ tự chuẩn hóa/aggregation từng identity của T4 đã thực nghiệm. V3 và V4 dùng chung backbone; không nhân các điểm thành xác suất độc lập. Không yêu cầu membership chỉ ủng hộ duy nhất một người. Không lấy điểm tốt nhất của hai người khác nhau để ghép thành evidence.

- Bản đầu giữ nguyên ngưỡng radius/margin/soft-min từ pipeline đã tái lập, cùng fold và target; không fit lại từng ngưỡng advanced khi quét L/H.
- Đối chứng tùy chọn: Radius + Margin đơn độc ở middle để đo chi phí của Soft-min. Nếu cần thử capped + margin, tính cho **cùng candidate Fixed**, không dùng tên V4 thay thế; phải hiệu chuẩn và đặt tên variant riêng, vì không đồng nhất với V4 selector + capped.
- Không chạy lại selector để tìm người khác pass. Advanced fail thì không gán tên.

## 5. Quy tắc quyết định chính xác

```python
def selective_verify(q, gallery, artifact):
    if not qc_ok(q):
        return no_name('INVALID')
    if not gallery:
        return no_name('EMPTY_GALLERY')
    if not compatible_calibration(artifact, gallery):
        return no_name('UNCALIBRATED')

    candidate = fixed_bme_select(q, gallery)
    if not valid_unique_candidate(candidate):
        return no_name('UNCERTAIN')

    abs_score, margin, gallery_max = raw_fixed_evidence(q, gallery, candidate)
    if not finite_evidence(abs_score, margin, gallery_max):
        return no_name('UNCERTAIN')
    g = gate_score(abs_score, margin, artifact)
    if not isfinite(g):
        return no_name('UNCERTAIN')

    if artifact.low_enabled and g < artifact.L:
        # Low score => no-match; ambiguity can be distinguished in the UI.
        return no_name('NO_MATCH', route='LOW')

    if (artifact.high_enabled and g >= artifact.H
            and minimum_absolute_margin_pass(abs_score, margin, artifact)):
        return known(candidate, route='HIGH')

    # L <= g < H, or high score with missing minimum support.
    if advanced_radius_softmin_pass(q, gallery, candidate, artifact):
        return known(candidate, route='MIDDLE')
    return no_name('UNCERTAIN', route='MIDDLE')
```

`NO_MATCH` có thể được ánh xạ thành `UNKNOWN` khi toàn kho thực sự thiếu bằng chứng theo quy tắc đã hiệu chuẩn riêng; không tự gán UNKNOWN nếu margin nhỏ là nguyên nhân duy nhất. Khi chưa có vùng UNKNOWN/UNCERTAIN được kiểm chứng, báo tất cả trường hợp không gán tên dưới `NO_NAME`, kèm lý do và hành động đo lại nếu cần. Điều kiện biên: `g == L` vào middle; `g == H` vào high nếu đạt điều kiện tối thiểu. Không đưa nhãn thật vào inference.

## 6. Hiệu chuẩn hai ngưỡng L/H — cấp toàn hệ thống

```mermaid
flowchart TD
    A[Archive hoặc inner fit] --> F[Anchor, robust scale, gate variant cố định]
    D[Outer fold: các ngày calibration] --> S[Known và remove-identity pseudo-unknown]
    F --> E[Tính gate score và kết quả advanced cho từng query]
    S --> E
    E --> GRID[Quét các cặp L nhỏ hơn H]
    GRID --> R[Route low / middle / high]
    R --> M[Đếm TPIR, FPIR, wrong known và false accept HIGH]
    M --> B[Chọn cặp đạt ràng buộc, tối đa known đúng]
    B --> Z[Freeze artifact]
    T[Ngày giữ riêng] --> TEST[Test chính sách đúng một lần]
    Z --> TEST
```

### 6.1. Tạo dữ liệu calibration

1. Tái lập ngưỡng verifier advanced của fold từ benchmark cũ. Anchor/scale gate mới phải đến từ archive/inner split hợp lệ; nếu thiếu dữ liệu thì báo unavailable, không lấy ngày test làm fit.
2. Với mỗi query calibration, tính `i_star`, gate score `g`, minimum-pass, advanced-pass và true label chỉ để chấm offline. Chạy lại selector và mọi score phụ thuộc gallery khi bỏ toàn identity thật trong tình huống lạ mô phỏng.
3. Trong quá trình benchmark có thể precompute advanced evidence của mọi query để quét routing nhanh, nhưng inference thực chỉ cần chạy logic verifier cho nhánh middle.

### 6.2. Quét cặp ngưỡng

Dùng các giá trị gate score quan sát được trong calibration và điểm biên hợp lệ. Tôn trọng `<`/`>=`, không bỏ qua tie. Có thêm hai lựa chọn cấu hình: tắt nhánh high (mọi mẫu đủ điểm vào verifier), tắt low (không loại nhanh). Dùng cờ boolean thay vì lưu Infinity/NaN trong JSON. Với G1/G2, ngưỡng high phải từ 0 trở lên. Nếu không có cặp hữu ích thỏa giới hạn thì giữ đối chứng hoặc tắt high; reject-all chỉ là đối chứng chẩn đoán, không xem là cấu hình thành công.

```text
FPIR_total = (FA_high + FA_middle) / N_unknown
TPIR_total = (TP_high + TP_middle) / N_known
WR_total = (wrong_known_high + wrong_known_middle) / N_known
```

Mỗi query chỉ thuộc một route, không đếm đôi. Tỷ lệ false accept trong high trên số unknown vào high cũng báo riêng; mẫu số 0 thì N/A, không ghi 0% thuận lợi.

- Chạy các target FPIR calibration 0%, 10%, 25%, 50% để đối chiếu. Bản chính yêu cầu **0 false accept ở nhánh high trên calibration** và **0 known sai tên toàn hệ thống trên calibration**; tổng FPIR không vượt target. Đây là ràng buộc khảo sát, không phải đảm bảo thực tế.
- Trong tập cặp hợp lệ, ưu tiên tối đa known đúng, sau đó ít unknown false accept toàn hệ thống, ít known sai tên, ít trường hợp high sai, rồi ngưỡng high chặt hơn. Nếu vẫn hòa, ưu tiên ít lượt known bị loại nhanh, sau đó ít lượt phải chạy advanced; dùng tie-break cố định và ghi lại.
- Báo cả số lượt high được xác nhận và các lỗi high. Không chọn H thấp chỉ để giảm số lượt chạy verifier. Không tối ưu riêng một UUID hoặc ngày test.
- Giữ cùng advanced thresholds trong lần quét đầu. Không đồng thời quét beta, anchor, scale, L/H và các ngưỡng advanced trên 9–16 query calibration. Nếu muốn fit lại advanced thì làm ablation riêng với inner split và khóa trước outer test; không bắt buộc ở task này.

### 6.3. Kiểm tra lợi ích thật của routing

So cùng query với chính sách advanced luôn chạy. Đếm:

```text
high_rescue = known đúng ở HIGH nhưng advanced cũ reject
high_leak = unknown hoặc known sai tên ở HIGH mà advanced cũ reject
low_sacrifice = known được advanced cũ nhận đúng nhưng bị LOW loại
middle_correct = known nhận đúng ở MIDDLE
```

So số rescue với số leak: nhánh high phải đem lại lợi ích mà không đánh đổi bằng thêm tên sai. Nếu g của người lạ thường cao hơn người quen, hoặc không có vùng high đủ an toàn, **không ép bật xác nhận nhanh**. Khi `high_enabled=false`, đây chỉ là lọc low và verifier ở phần còn lại, trần TPIR vẫn bị giới hạn bởi verifier cũ.

## 7. Kế hoạch thực nghiệm

| ID | Cấu hình | Mục đích |
|---|---|---|
| S0 | Fixed Z + BME luôn Top-1 | Đối chứng forced ranking (không phải open-set) |
| S1 | Fixed + Radius + Margin | Tái lập 4 · 1 · 0 ở target 25% |
| S2 | Fixed + Radius + Soft-min beta=3 cho mọi query | Tái lập 3 · 0 · 0 |
| S3 | V4 selector + capped + margin | Đối chứng 3 · 0 · 0, cùng phiên 1 · 0 · 0 |
| S4 | G0 raw absolute + L/H + S2 ở middle | Kiểm tra khả năng routing bằng score thô và margin guard |
| S5 | G1 absolute + margin slack + L/H + S2 ở middle | Kiến trúc chính |
| S6 | G1, giữ L/H policy nhưng middle chỉ Radius + Margin | Ablation giá trị Soft-min; hiệu chuẩn L/H riêng |
| S7 | G2 radius slack + L/H + S2 ở middle | Chỉ chạy nếu G1 chưa đủ căn cứ |
| S8 | Stress gallery và test độc lập | Đánh giá độ ổn định của cấu hình đã khóa |

Chạy S0–S5 trước. S6 giúp tách lợi ích verifier nâng cao, S7 có điều kiện. Không cần thêm classifier hoặc retrain. Giữ nguyên Fixed selector ở tất cả S4–S7. Không tự đổi sang V4 khi candidate Fixed bị từ chối.

## 8. Giao thức dữ liệu và kiểm thử

- Tái lập đúng 11 lượt khác phiên ngày 1–4/12; mỗi lượt có known và pseudo-unknown (loại toàn identity thật). Fold test phân bố 7/2/2/0 như benchmark cũ. Giữ riêng 4 cặp cùng phiên ngày 4/12 và 7 lượt Huy ngoài gallery; Huy chưa được xác nhận là người lạ thật chưa từng xuất hiện trong train. Không gộp mẫu số ba nhóm.
- Cùng checkpoint, preprocessing, scaler, gallery policy, UUID và raw hash với benchmark cũ. Kiểm tra các quyết định đối chứng trước khi đánh giá gate mới.
- Loại ngày/phiên test khỏi fit và calibration gallery theo protocol local; không fit gate bằng test. Không lấy query hoặc bản trùng hash làm enrollment. Không dùng nhãn thật để chọn route.
- Stress test: gallery gốc, tối đa 2 reference/người và tối đa 4 người x 2 reference/người; giữ seed/policy, chạy lại selector và hiệu chuẩn đúng quy mô từng gallery. Báo rõ identity thật còn trong gallery hay không.
- Kiểm tra riêng `6eb8bd81` pseudo-unknown (từng pass Radius + Margin, score cao) và `711de148` known (từng bị Soft-min loại), cùng `72e8f501`; chỉ dùng để phân tích trace, không điều chỉnh ngưỡng theo các ca này.
- Thu thêm người lạ thật và người quen khác phiên ngay khi có thể; tách danh tính unknown calibration và unknown test, kiểm tra trùng train/development. Có sự đồng ý của người tham gia. Không tự đăng ký người lạ. Khóa cấu hình trước khi chấm test độc lập.

## 9. Deliverables, chỉ số và nghiệm thu

```text
scripts/benchmark_selective_verification.py
tests/test_selective_verification.py
runtime/ensemble/open_set_december/selective_results.json
runtime/ensemble/open_set_december/selective_results.csv
runtime/ensemble/open_set_december/selective_diagnostics.json
```

Mỗi trace lưu query UUID, fold/session, scenario, gallery hash/reference IDs, candidate, raw Fixed absolute/margin, gallery max, BME promotion, gate anchors/scale/g, L/H, min-pass, route và lý do, advanced score/decision (nếu có), final status/name và true label chỉ offline. Lưu checkpoint/scaler hashes, fit/cal/test counts, variant, target và mọi ngưỡng. Trace precompute offline phải phân biệt với số lần advanced thực sự được gọi.

Báo kết quả theo từng fold và tổng, riêng từng nhóm đánh giá:

| Chỉ số | Nội dung |
|---|---|
| TPIR / FPIR / wrong-known rate | Đếm trên query; ghi cả số lượt và mẫu số |
| LOW | Số known/unknown bị loại nhanh, known bị mất so với S2 |
| MIDDLE | Số lượt chạy verifier, số đúng/sai/no-name |
| HIGH | Số xác nhận trực tiếp đúng/sai, false accept unknown và known sai tên |
| Rescue / leak | So quyết định từng UUID với S2 |
| Retry / invalid | Không đồng nhất với phát hiện đúng người lạ |
| Chi phí | Tỷ lệ gọi advanced; nếu đo latency thì báo thời gian thực, không suy ra từ số nhánh |

Unit tests tối thiểu: biên L/H, low/high disabled, minimum-pass guard, margin âm, không hữu hạn, gallery trống/thiếu đối thủ/tie, checkpoint/calibration không tương thích, middle pass/fail, không đổi candidate, pseudo-unknown bỏ toàn identity, không leakage, FPIR tính theo query, high leak/rescue, và tái lập baseline. Kiểm tra inference không gọi advanced ở nhánh low/high đủ điều kiện.

**Nghiệm thu:** chỉ đưa cấu hình mới sang kiểm chứng nếu có lợi ích so với S2/S3 ở cùng hoặc thấp hơn FPIR và không tăng known sai tên. Mục tiêu khảo sát `>=4 · 0 · 0` trên 11 cặp; nếu không đạt, giữ V4+capped làm đối chứng đơn giản và báo rõ nguyên nhân. Các kết quả `0/11` hoặc `0/7` không chứng minh FPIR thật bằng 0. Chỉ bật web khi có calibration và test độc lập trên người lạ thật, phiên đo mới và quy mô gallery vận hành; thống nhất giới hạn FPIR/TPIR trước khi chấm.

**Thứ tự:** tái lập S0–S3 → fit gate anchors/scale → S4/S5 quét L/H → phân tích high rescue/leak → S6/S7 nếu cần → stress gallery → khóa cấu hình và kiểm chứng độc lập.

## 10. Báo cáo triển khai

**G1 đạt `3 · 0 · 0` trên 11 cặp khác phiên, ngang S2 và V4 capped.** Nó giảm số lần đi qua verifier từ **22 xuống 19** và giữ nguyên 3 lượt nhận đúng. Cả bốn fold tắt xác nhận nhanh. Bản thử chưa đạt mốc `≥4 · 0 · 0`, nên giữ V4 capped làm mốc đối chứng. Chưa đưa ngưỡng vào web hoặc kiểm chứng độc lập trên người lạ thật.

### Kiến trúc và hiệu chuẩn đã chạy

```mermaid
flowchart LR
    R[Trial qua QC và tiền xử lý hiện tại] --> F[V3 64D, V4 192D, Features36]
    F --> Z[Fixed Z trước BME]
    Z --> B[BME đề cử ứng viên Top-1]
    B --> G[A và signed margin của ứng viên từ Fixed Z trước BME]
    G --> D{So g với L và H}
    D -->|LOW| X[Không trả tên]
    D -->|HIGH và đạt hai anchor| K[Trả tên ứng viên]
    D -->|MIDDLE hoặc HIGH trượt anchor| V[Radius + Margin rồi Soft-min β=3]
    V -->|Đạt cả hai| K
    V -->|Trượt| X
```

- Tái dùng checkpoint, scaler, tiền xử lý và cách BME đề cử của Fixed Z. Với từng danh tính, lấy điểm cao nhất trong các reference sau khi trộn điểm V3, V4 và Features36 đã chuẩn hóa bằng trọng số trong artifact. `A` là điểm của ứng viên được BME đề cử và `M = A − điểm cao nhất của danh tính khác`. BME có thể chọn ứng viên có `M < 0`. Confidence vẫn dùng điểm trước promote.
- G1 dùng `g = min((A − a0)/IQR_A, (M − m0)/IQR_M)`. Fit anchor trên archive tháng 11 ở cấp ứng viên, với 47 lượt quen và 47 lượt lạ giả lập ở gallery gốc. Chọn anchor đạt mục tiêu FPIR và 0 sai tên quen trên archive, rồi ưu tiên nhiều lượt quen đúng, ít lượt lạ lọt và anchor chặt hơn khi hòa. Ở target 25%, `a0 = 1,8308`, `m0 = 0,6493`, `IQR_A = 0,4043` và `IQR_M = 0,2413`.
- Với mỗi fold tháng 12, tái lập verifier S2 từ các ngày calibration còn lại. Sau đó quét cặp `L/H` trên chính calibration và khóa ngưỡng trước khi chấm ngày giữ lại. Quét cả phương án tắt từng nhánh. Khi các cặp cho cùng số đúng và lỗi, ưu tiên nhánh HIGH chặt hơn, ít lượt quen bị loại nhanh, ít lượt phải chạy verifier. Fallback về verifier luôn chạy chỉ khi calibration vẫn đạt điều kiện lỗi. Đo offline tính trước điểm verifier để quét ngưỡng. Cột lượt gọi verifier là số lần chính sách đi vào MIDDLE, chưa đo latency.
- Chạy S0–S7. S6 hiệu chuẩn lại L/H với MIDDLE chỉ dùng Radius + Margin. S7 dùng slack của Radius + Margin vì G1 chưa đạt mốc. Mỗi cấu hình stress tạo lại gallery và tái hiệu chuẩn. Các truy vấn quen giữ ít nhất một reference đúng danh tính. Các truy vấn lạ giả lập loại toàn bộ reference của danh tính thật. Cùng phiên và các lượt Huy ngoài gallery được chấm riêng.

### Kết quả khác phiên, gallery gốc

Mỗi ô là **quen đúng tên · lạ bị gán tên · quen bị gán sai tên**. Có 11 lượt quen và 11 lượt lạ giả lập. Các cột là **target trên calibration**. Số trong ô là số đếm trên test giữ lại.

| Cấu hình | Target 0% | Target 10% | Target 25% | Target 50% |
| --- | ---: | ---: | ---: | ---: |
| S0 Fixed Z + BME luôn trả Top-1 | 8 · 11 · 3 | 8 · 11 · 3 | 8 · 11 · 3 | 8 · 11 · 3 |
| S1 Fixed + Radius + Margin | 4 · 1 · 0 | 4 · 1 · 0 | 4 · 1 · 0 | 4 · 1 · 0 |
| S2 Fixed + Radius + Margin + Soft-min β=3 | 3 · 0 · 0 | 3 · 0 · 0 | 3 · 0 · 0 | 3 · 0 · 0 |
| S3 V4 + capped + margin | 3 · 0 · 0 | 3 · 0 · 0 | 3 · 0 · 0 | 3 · 0 · 0 |
| S4 G0 điểm tuyệt đối + S2 ở MIDDLE | 3 · 0 · 0 | 3 · 0 · 0 | 3 · 0 · 0 | 3 · 0 · 0 |
| S5 G1 điểm tuyệt đối và margin + S2 ở MIDDLE | 3 · 0 · 0 | 3 · 0 · 0 | 3 · 0 · 0 | 3 · 0 · 0 |
| S6 G1 + Radius + Margin ở MIDDLE | 4 · 1 · 0 | 4 · 1 · 0 | 4 · 1 · 0 | 4 · 1 · 0 |
| S7 G2 slack Radius + Margin + S2 ở MIDDLE | 3 · 0 · 0 | 3 · 0 · 0 | 3 · 0 · 0 | 3 · 0 · 0 |

S5 có TPIR **27,3%**, FPIR **0/11** và sai tên quen **0/11**. S6 có TPIR **36,4%**, FPIR **1/11 (9,1%)** và sai tên quen **0/11**. Các cấu hình giữ nguyên số tổng qua bốn target trên bộ test này. G1 có 19 lượt không được gán tên, gồm 17 `UNCERTAIN` và 2 `NO_MATCH`. Không có `INVALID` hoặc `UNCALIBRATED` trong 22 quyết định G1 ở nhóm này. Mẫu loại từ QC được lưu riêng.

| G1 ở target 25% | Cặp test | L | H | Quen đúng · lạ lọt · quen sai | Lượt qua MIDDLE |
| --- | ---: | ---: | --- | ---: | ---: |
| 1/12 | 7 | Tắt | Tắt | 2 · 0 · 0 | 14/14 |
| 2/12 | 2 | Tắt | Tắt | 1 · 0 · 0 | 4/4 |
| 3/12 | 2 | −2,6850 | Tắt | 0 · 0 · 0 | 1/4 |
| 4/12 | 0 | Tắt | Tắt | — | — |

Bảy truy vấn 4/12 thiếu reference hợp lệ của người đo sau khi bỏ ngày/phiên giữ lại. Fold này vẫn có kiểm thử cùng phiên và Huy ngoài gallery.

| Routing khác phiên, target 25% | LOW quen/lạ | MIDDLE quen/lạ | MIDDLE đúng/lạ lọt/sai tên | Số lần vào verifier | HIGH cứu đúng / làm lọt / LOW loại nhầm lượt S2 nhận đúng |
| --- | ---: | ---: | ---: | ---: | ---: |
| S4 | 1/1 | 10/10 | 3/0/0 | 20/22 | 0/0/0 |
| S5 | 2/1 | 9/10 | 3/0/0 | 19/22 | 0/0/0 |
| S6 | 3/3 | 8/8 | 4/1/0 | 16/22, chỉ Radius + Margin | 0/0/0 |
| S7 | 1/1 | 10/10 | 3/0/0 | 20/22 | 0/0/0 |

HIGH có 0 lượt quen và 0 lượt lạ đi vào ở cả bốn cấu hình. Tỷ lệ lọt riêng của HIGH là **N/A** vì mẫu số bằng 0. S2 dùng verifier cho 22/22 lượt, S5 dùng 19/22, giảm **13,6% số lượt gọi**.

### Kiểm tra cùng phiên, người ngoài gallery và stress gallery

| Cấu hình ở target 25% | Cùng phiên 4 cặp | Huy ngoài gallery, lượt bị gán tên | Khác phiên tối đa 2 ref/người | Khác phiên tối đa 4 người × 2 ref |
| --- | ---: | ---: | ---: | ---: |
| S0 | 4 · 4 · 0 | 7/7 | 3 · 11 · 8 | 6 · 11 · 5 |
| S1 | 0 · 0 · 0 | 0/7 | 2 · 0 · 0 | 2 · 0 · 1 |
| S2 | 0 · 0 · 0 | 0/7 | 2 · 0 · 0 | 2 · 0 · 0 |
| S3 | 1 · 0 · 0 | 0/7 | 2 · 0 · 0 | 3 · 1 · 0 |
| S4, S5, S6, S7 | 0 · 0 · 0 | 0/7 | 2 · 0 · 0 | 2 · 0 · 0 |

Ở cả hai gallery thu gọn, S0 trả đúng ít hơn rõ rệt so với `8/11` của gallery gốc. G1 giảm từ `3/11` xuống `2/11` lượt quen đúng. Bảy lượt Huy chỉ đại diện cho một danh tính ngoài gallery trong phép thử này. Kết quả 0/7 chưa đo được khả năng tổng quát hóa sang người lạ mới.

### Vì sao chưa đạt và ba mẫu chỉ định

1. **Anchor từ archive quá chặt so với điểm tháng 12 trong cấu hình này.** Ở target 25% của G1, mỗi fold có từ 9 đến 16 cặp calibration, và **không có ứng viên calibration nào đồng thời qua `a0` và `m0`**. Cơ chế quét ngưỡng không tìm được bằng chứng để dùng HIGH cứu thêm lượt quen. H tắt, nên trần nhận đúng vẫn do verifier S2 quyết định. Chênh lệch giữa archive và tháng 12 quan sát được ở điểm gate. Benchmark này chưa tách được đóng góp của drift cảm biến khỏi thay đổi ngày, phiên và gallery.
2. **`711de148`, Tài đã đăng ký.** BME chọn đúng Tài, nhưng `A = 0,4391`, `M = −0,7484`, `g = −5,7927`. Radius + Margin cho qua, Soft-min **1,2526** thấp hơn ngưỡng **1,8116** ngày 1/12, nên S5 giữ `UNCERTAIN`. Điểm âm cho thấy BME và thứ tự Fixed Z ban đầu bất đồng.
3. **`6eb8bd81`, lượt lạ giả lập.** Fixed đề cử Tuấn, `A = 1,3367`, `M = 0,0481`, `g = −2,4914`. Radius + Margin cho qua. S5 chặn ở Soft-min vì **1,6818 < 1,8116**. Khi S6 bỏ Soft-min ở MIDDLE, lượt này được gán nhầm Tuấn. Lượt lạ có cả `g` và Soft-min cao hơn ca Tài ở trên, nên hạ một ngưỡng chung trên một trong hai điểm để cứu ca Tài sẽ đưa lượt lạ qua trước trên chính thang điểm đó.
4. **`72e8f501`, Tài đã đăng ký.** BME chọn Tài dù `A = 1,3879` và `M = −0,6124`, trong khi ứng viên khác đạt điểm gallery **2,0003**. `g = −5,2291 < L` ở fold 3/12, nên S5 vào LOW và giữ `UNCERTAIN` vì gallery vẫn có bằng chứng tuyệt đối mạnh. Verifier S2 cũng từ chối trường hợp này. Bản lạ giả lập cùng UUID được đề cử Huy, vào MIDDLE và bị Radius + Margin chặn.

### Kiểm chứng và trạng thái bàn giao

Đã đối chiếu **666 quyết định từng query** của S1/S2/S3 với trace Soft-min trước, gồm ứng viên, trạng thái xác nhận, ngưỡng verifier và điểm Soft-min cho S2. Xuất 288 bản ghi theo fold, nhóm và cấu hình. Bảy unit test chuyên biệt đã qua. Mã xác minh dùng callback để chỉ gọi logic advanced khi vào MIDDLE. Chưa đo latency hoặc chạy tích hợp web. Để đánh giá thêm lợi ích của HIGH cần dữ liệu calibration gần phiên vận hành và test độc lập có người lạ thật, kèm reference khác phiên đủ cho người quen.

- [Benchmark](scripts/benchmark_selective_verification.py) và [unit tests](tests/test_selective_verification.py)
- [Bảng tổng hợp CSV](runtime/ensemble/open_set_december/selective_results.csv), [số liệu và cấu hình từng fold](runtime/ensemble/open_set_december/selective_results.json), [trace theo UUID và gallery](runtime/ensemble/open_set_december/selective_diagnostics.json)

## 11. Thử lại nhánh xác nhận nhanh

Kết quả vòng hai **vẫn là `3 · 0 · 0`** trên 11 cặp khác phiên. Các anchor mới cho phép nhiều lượt calibration được xét vào HIGH, nhưng chưa tìm được cấu hình cứu thêm lượt quen trên ngày giữ lại. Giữ V4 capped làm chuẩn đối chứng. Các dòng S0–S7 trong file kết quả vẫn dùng cấu hình vòng đầu.

### Cấu hình mới

Thay cách đặt anchor bằng **phân vị 25%** của từng điểm trên các lượt archive tháng 11 đã được Fixed Z + BME đề cử đúng người. Scale vẫn là IQR của các điểm ứng viên archive. Với hai điểm `x₁, x₂`, gate lấy `g = min((x₁ − Q25₁)/IQR₁, (x₂ − Q25₂)/IQR₂)`. Chặn lỗi ở cấp toàn hệ thống khi quét L/H trên các ngày calibration tháng 12, với target 0%, 10%, 25%, 50% và yêu cầu 0 lượt lạ lọt HIGH, 0 lượt quen sai tên trên calibration. MIDDLE giữ verifier S2. Bốn biến thể đều giữ nguyên ứng viên Fixed Z + BME.

| Biến thể | Điểm thứ nhất | Điểm thứ hai | Điều kiện thêm |
| --- | --- | --- | --- |
| R1 | Fixed Z tuyệt đối | Margin Fixed Z có dấu | — |
| R2 | Fixed Z tuyệt đối | Margin Radius có dấu | — |
| R3 | Radius tuyệt đối | Soft-min ứng viên trừ Soft-min cao nhất của danh tính khác | — |
| R4 | Radius tuyệt đối | Margin Radius có dấu | Tắt LOW. HIGH chỉ xét khi BME đã đổi ứng viên và Radius cũng xếp ứng viên đó đứng đầu với margin dương |

R4 được đề xuất sau khi xem kiểu bất đồng BME và Radius trong trace tháng 12. Kết quả của R4 là khảo sát phát triển. Ngưỡng từng fold được chọn từ calibration của fold đó.

### Kết quả

| Gallery gốc, khác phiên, target 25% | Quen đúng · lạ lọt · quen sai tên | Lượt vào MIDDLE trên 22 | HIGH cứu thêm lượt quen |
| --- | ---: | ---: | ---: |
| S2, chạy verifier mọi lượt | 3 · 0 · 0 | 22 | 0 |
| S5, G1 gốc | 3 · 0 · 0 | 19 | 0 |
| R1 | 3 · 0 · 0 | 19 | 0 |
| R2 | 3 · 0 · 0 | 20 | 0 |
| R3 | 3 · 0 · 0 | 18 | 0 |
| R4 | 3 · 0 · 0 | 22 | 0 |

- Bốn target cho cùng số lượt đúng và lỗi trên gallery gốc. Cả bốn biến thể nhận đúng `0/4` lượt quen cùng phiên và gán tên `0/7` lượt Huy ngoài gallery. Hai gallery thu gọn cùng đạt `2 · 0 · 0` trên nhóm khác phiên.
- R3 chuyển thêm một lượt từ MIDDLE sang LOW so với S5 ở target 25%. R3 phải tính Radius và Soft-min ngay tại gate, nên **18 lần vào MIDDLE chưa chứng minh tiết kiệm thời gian hay số lần tính hai điểm**.
- Ở fold giữ ngày **3/12**, R3 có 8 lượt quen đúng ứng viên đạt hai điều kiện tối thiểu trong calibration, gồm 5 lượt bị S2 từ chối. Cùng vùng đủ điều kiện còn có **5 lượt lạ** và **2 lượt quen có ứng viên sai**. Khi quét ngưỡng với ràng buộc lỗi, chính sách chọn tắt HIGH. Với ca Tài `711de148` và ca lạ `6eb8bd81`, R3 vẫn xếp lượt lạ cao hơn (`−0,4224` so với `0,1964`).
- R4 bật HIGH ở fold giữ ngày **2/12** tại target 25%. Nó cứu được 2 lượt đúng trên calibration, không gán nhầm ở HIGH trên calibration. Bốn lượt test của fold đều đi MIDDLE. Fold 1/12 chứa Tài `711de148` không có lượt calibration đủ điều kiện xét HIGH bằng quy tắc BME–Radius, nên ca này vẫn đi MIDDLE và bị S2 chặn.

Đã chạy lại benchmark và tái lập **666 quyết định đối chứng**, xuất **432 bản ghi** theo fold, nhóm và cấu hình. **9 unit test** đã qua. Nhánh HIGH vẫn thiếu bằng chứng tổng quát hóa, kể cả khi nới anchor hoặc đòi BME và Radius đồng thuận. Bước kiểm chứng có ích tiếp theo là bổ sung các lượt có BME đổi ứng viên và reference khác phiên cho người quen, cùng nhiều danh tính lạ độc lập, trước khi chọn lại ngưỡng. Chưa thay đổi mặc định web.
