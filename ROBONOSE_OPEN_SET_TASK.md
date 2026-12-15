# TASK — Cải tiến nhận diện người lạ trong RoboNose

## 1. Mục tiêu và phạm vi

Bổ sung tầng xác minh open-set sau tầng chọn ứng viên của RoboNose. Hệ thống chỉ xác nhận danh tính khi đủ bằng chứng; nếu không khớp thì từ chối, nếu bằng chứng chưa rõ hoặc chất lượng đo không đạt thì yêu cầu đo lại.

- Giữ nguyên checkpoint, tiền xử lý, scaler và logic chọn ứng viên của năm pipeline: Gallery Z + BME, Fixed Z + BME, V3, V4, Features36.
- Mỗi pipeline tự chọn ứng viên theo cách hiện có; verifier đánh giá đúng ứng viên đó, không tự đổi người trong các thí nghiệm Top-1.
- Đọc và tái sử dụng `scripts/benchmark_open_set_alternatives.py`, `scripts/benchmark_open_set_amev.py` và `scripts/benchmark_open_set_next.py` nếu có trong checkout local. Không ghi đè kết quả cũ hoặc thay đổi mặc định web.
- Mốc đối chiếu trên bài khác phiên: Fixed Z + BME / Gallery Z + BME + bán kính theo người = 4 đúng · 1 nhầm; Fixed Z + BME + F36 bỏ A1 = 4 · 1; V4 + capped = 3 · 0 (mỗi nhóm 11 lượt). Đây là kết quả khảo sát cũ, không phải ngưỡng vận hành.

## 2. Kiến trúc tổng thể

```mermaid
flowchart TD
    Q[Raw trial: 6 kênh, baseline và exposure] --> QC[Kiểm tra chất lượng và tương thích dữ liệu]
    QC -->|Không đạt| RETRY[INVALID / yêu cầu đo lại]
    QC -->|Đạt| PRE[Tiền xử lý hiện tại và gallery chung]
    PRE --> R[Selector: chọn một trong 5 pipeline]
    R --> C[Candidate identity i*]
    PRE --> E[Điểm gốc và residual từng kênh]
    C --> V[Verifier: chỉ xác minh i*]
    E --> V
    A[Tham số verifier đã fit và ngưỡng đã hiệu chuẩn] --> V
    V --> DEC{Quyết định open-set}
    DEC -->|Đủ bằng chứng| K[KNOWN: xác nhận tên]
    DEC -->|Không đủ khớp| U[UNKNOWN: không gán tên]
    DEC -->|Bằng chứng mâu thuẫn hoặc chưa rõ| RETRY2[UNCERTAIN: đo lại]
```

Lưu điểm gốc trước BME promote; điểm đã nâng hạng chỉ được sử dụng để chọn ứng viên. Không dùng softmax hoặc Gallery Z/min-max làm xác suất người quen. Khi chưa có calibration hợp lệ, chỉ trả `UNCALIBRATED` hoặc `RANKED_ONLY`, không xác nhận tên.

## 3. P0 — Tái lập baseline và chuẩn hóa dữ liệu

1. Đối chiếu hai benchmark local và cấu hình checkpoint, scaler, gallery, phiên đo và cách tính ngưỡng. Checkout ban đầu chưa có `benchmark_open_set_next.py`. Bản triển khai mới nằm ở file này.
2. Chạy lại các baseline trên đúng 11 query đủ điều kiện ngày 1–4/12; chấm riêng 4 query xác minh cùng phiên ngày 4/12.
3. Giữ hai tình huống trên từng query: `known` có mẫu đúng người; `pseudo_unknown` bỏ toàn bộ reference của danh tính thật rồi chạy lại selector trên gallery mới. Không chỉ bỏ mẫu Top-1.
4. So sánh kết quả và UUID với `runtime/ensemble/open_set_december/full_fpir_0.25.json` và `amev_fpir_0.25.json`. Nếu khác, tìm nguyên nhân trước khi so sánh phương pháp mới; không thay đổi protocol để khớp số liệu.
5. Loại reference trùng UUID/raw hash, kiểm soát ngày/phiên; mỗi fold ghi rõ query và gallery hữu hiệu. Không gán nhãn khi gallery trống hoặc selector không có ứng viên duy nhất theo quy tắc hiện hành.

### Hợp đồng bằng chứng dùng chung

Với query q, candidate i*, tập reference G_i của người i, Features36 đã chuẩn hóa z, tính:

```text
D_c(q,r) = sum_k (z[q,c,k] - z[r,c,k])^2    # 6 đặc trưng/kênh
D(q,r)   = sqrt(sum_c D_c(q,r))
d_i(q)   = min_{r in G_i} D(q,r)
S_i(q)   = -d_i(q)                           # điểm càng cao càng giống
M_i(q)   = S_i(q) - max_{j != i} S_j(q)      # signed margin theo danh tính
```

Dùng nhất quán chiều điểm lớn hơn = bằng chứng mạnh hơn khi quét ngưỡng. Margin có thể âm nếu selector chọn người khác với verifier. Nếu thiếu danh tính đối thủ, đánh dấu margin không khả dụng thay vì gán giá trị vô hạn thuận lợi.

## 4. P1 — Oracle Verification và chẩn đoán từng UUID

```mermaid
flowchart LR
    Q[Query người quen] --> S[Selector hiện tại]
    S --> P[Ứng viên dự đoán]
    Q --> O[Danh tính thật: chỉ dùng offline]
    P --> V1[Verifier với candidate dự đoán]
    O --> V2[Verifier với candidate thật]
    V1 --> C[So sánh lỗi ranking và verification]
    V2 --> C
    N[Query pseudo-unknown] --> NS[Selector chạy lại sau khi bỏ identity thật]
    NS --> V3[Verifier với ứng viên sai thực tế]
    V3 --> C
```

- Với known, chạy verifier hai lần: candidate thực tế và candidate thật. Giữ nguyên gallery, tham số và ngưỡng của fold; chỉ thay candidate trong phép oracle.
- Với pseudo-unknown, giữ ứng viên do selector thực sự đề xuất. Không đưa danh tính đã bị loại trở lại gallery.
- Chấm ít nhất F36 gốc, F36 bỏ A1, bán kính theo người, capped, và các verifier mới.
- Phân loại known thành 4 nhóm: chọn đúng + accept; chọn đúng + reject; chọn sai + reject; chọn sai + accept. Báo thêm no-candidate/invalid nếu có.
- Xuất từng UUID: day/session, scenario, true label (chỉ offline), candidate, reference IDs, điểm gốc, margin, BME promotion, D_c của reference được chọn, bán kính, ngưỡng, trạng thái, lý do loại. So sánh known/pseudo-unknown trên cùng raw query.

Oracle chỉ là công cụ chẩn đoán, không phải một model triển khai. Nếu oracle vẫn thấp, ưu tiên cải thiện cách biểu diễn hoặc khoảng cách; nếu oracle cao nhưng pipeline thực thấp, ưu tiên tầng chọn ứng viên hoặc kiểm tra nhiều ứng viên.

## 5. P2 — Joint Threshold Verification (OR/AND)

Hai verifier F36 bỏ A1 và bán kính theo người đã giữ được các lượt đúng khác nhau. Thử phối hợp trên **cùng candidate**, thay vì cộng điểm tùy ý hoặc lấy hai ngưỡng độc lập đã chốt.

```mermaid
flowchart TD
    C[Candidate i*] --> A[F36 bỏ A1: điểm sA]
    C --> B[Bán kính theo người: điểm sB]
    A --> TA{sA >= tA?}
    B --> TB{sB >= tB?}
    TA --> J[Quy tắc OR hoặc AND]
    TB --> J
    J --> D[Accept / Reject]
    CAL[Calibration: quét đồng thời tA và tB] --> TA
    CAL --> TB
```

```text
sA = -min_{r in G_i*} sqrt(sum_{c != A1} D_c(q,r))
sB = score bán kính theo người từ benchmark AMEV hiện tại
OR  = (sA >= tA) or  (sB >= tB)
AND = (sA >= tA) and (sB >= tB)
```

- Dùng score bán kính hiện có để tái lập đối chứng trước; không tự thay công thức cũ rồi gọi cùng tên.
- Quét cặp ngưỡng từ điểm trên calibration fold, có thêm lựa chọn từ chối toàn bộ. Chọn cặp tối đa TPIR với FPIR calibration không vượt mục tiêu; khi hòa ưu tiên ít gán sai known, ít false accept hơn và quy tắc tie-break cố định.
- Chạy OR/AND với ngưỡng độc lập cũ chỉ làm chẩn đoán overlap, sau đó chạy joint calibration để đánh giá chính sách mới.
- Báo tập UUID cả hai đúng, đúng riêng từng verifier và false accept trùng/khác nhau. Không suy ra hiệu năng OR/AND sau hiệu chuẩn từ tổng đếm cũ.

## 6. P3 — Adaptive Channel Radius

Thay vì dùng một bán kính chung cho cả 36 đặc trưng, ước lượng mức biến thiên của mỗi người theo từng cảm biến.

```mermaid
flowchart LR
    T[Archive: cặp cùng người khác ngày và phiên] --> X[Residual 6 kênh]
    X --> G[Bán kính chung từng kênh]
    X --> P[Bán kính riêng từng người từng kênh]
    G --> SH[Shrinkage khi ít mẫu]
    P --> SH
    SH --> RAD[Radius matrix: identity x 6]
    Q[Query và reference của candidate] --> D[Khoảng cách 6 kênh]
    RAD --> N[Chuẩn hóa residual theo radius]
    D --> N
    N --> S[Điểm xác minh]
```

Định nghĩa `e_c(q,r) = sqrt(D_c(q,r))`. Trong phần fit hợp lệ, tính bán kính thô `r_hat[i,c]` bằng thống kê robust (median hoặc quantile cố định trước) của khoảng cách cùng người khác ngày và phiên. Tính `r_global[c]` từ các cặp cùng người trong phần fit, cân bằng theo người/phiên để người có nhiều mẫu không áp đảo.

```text
w_i      = n_i / (n_i + lambda)
r[i,c]   = max(eps[c], w_i * r_hat[i,c] + (1-w_i) * r_global[c])
u_c(q,r) = e_c(q,r) / r[i,c]
s_radius = -min_{r in G_i*} sqrt(mean_c u_c(q,r)^2)
```

`n_i` là số lượt/phiên độc lập có bằng chứng hợp lệ, không phải số cặp có hướng được coi như quan sát độc lập. Khi không có cặp riêng thì dùng bán kính chung; nếu thiếu bán kính chung hợp lệ thì báo unavailable. Không fit từ query test. Giới hạn bán kính và các tham số shrinkage/quantile được xác định trên fit hoặc inner calibration; không chọn dựa trên ngày giữ riêng.

### P3b — Adaptive Radius + Capped

```text
s_radius_cap = -min_{r in G_i*} sqrt(mean_c min(u_c(q,r)^2, cap[c]))
```

Fit cap theo dữ liệu cho phép. Dùng cùng một reference trong tổng các kênh, không ghép kênh tốt nhất từ nhiều reference thành một mẫu giả. So với radius không cap, capped hiện tại và F36 bỏ A1. Kiểm tra số kênh bị cap; không xem distance giảm tự động là bằng chứng danh tính mạnh hơn.

### P3c — Absolute + Channel Radius

```text
accept = (s_radius >= t_radius) and (s_absolute >= t_abs)
s_absolute = -min_{r in G_i*} sqrt(sum_c D_c(q,r))
```

Quét đồng thời hai ngưỡng. Mục đích: ngăn một candidate có bán kính quá rộng vượt ngưỡng dù khoảng cách tuyệt đối lớn. Thử riêng absolute full và absolute bỏ A1 theo các biến thể đã khai báo trước.

## 7. P4 — Channel Support Vector

Không chỉ xem tổng Euclid; kiểm tra từng cảm biến có ủng hộ candidate hay không.

```mermaid
flowchart TD
    Q[Query và toàn gallery] --> D[Residual 6 kênh theo reference]
    D --> C[Điểm mỗi kênh theo identity]
    C --> M[Signed margin từng kênh: candidate vs identity khác]
    M --> F[Support count, median margin, sensor-family support]
    D --> A[Điểm tuyệt đối của candidate]
    F --> J[Joint verification]
    A --> J
    J --> R[Accept / Reject]
```

```text
S_c(i) = -min_{r in G_i} e_c(q,r)
m_c    = S_c(i*) - max_{j != i*} S_c(j)
N_pos  = count(m_c > tie_tolerance)
med_m  = median(m_c)
```

Các margin kênh có thể đến từ reference khác nhau; chỉ diễn giải là mức ủng hộ tương đối của từng kênh, không phải bằng chứng về một reference duy nhất. Bổ sung thống kê theo nhóm A0–A3, BME gas, RH; không giả định các nhóm độc lập thống kê. Nếu thiếu margin thì đánh dấu unavailable.

Thử `channel_support` đơn độc làm đối chứng, sau đó `absolute + channel_support` (điểm tuyệt đối vượt ngưỡng và support vượt ngưỡng). Chuẩn hóa margin bằng thống kê fit cố định nếu cần; không chuẩn hóa theo chính held-out query để biến thành xác suất. Hiệu chuẩn chung cả điều kiện absolute và support. Kiểm tra trường hợp candidate chỉ thắng rất mạnh ở một kênh nhưng thua nhiều kênh khác.

## 8. P5 — Dynamic Verifier Selection (chỉ sau P1–P4)

```mermaid
flowchart TD
    Q[Query + candidate] --> QC[Baseline noise/drift, near-valid, BME promotion]
    Q --> E[Điểm các verifier]
    QC --> G[Gate chọn verifier]
    E --> G
    G --> A[F36 bỏ A1]
    G --> B[Channel Radius]
    G --> C[Capped / Support]
    A --> D[Ngưỡng đã hiệu chuẩn cho chính sách gate]
    B --> D
    C --> D
    D --> R[Accept / Reject / Uncertain]
```

- Chỉ thử nếu phân tích UUID cho thấy verifier thực sự bổ trợ và có feature dự báo được lỗi. Ưu tiên gate quy tắc nhỏ hoặc tuyến tính regularized; không tăng CNN/MLP trước khi có bằng chứng.
- Gate nhận feature có sẵn khi inference: QC từng kênh, BME promotion, điểm/margin thô, mức bất đồng giữa verifier. Không dùng nhãn thật, UUID, tên người hoặc chọn verifier vì biết trước đáp án.
- Nếu fit gate, sinh dữ liệu candidate-level ngoài fold từ archive: known đúng/sai và pseudo-unknown sau khi chạy lại selector. Fit/hiệu chuẩn toàn bộ chính sách chọn verifier, không dùng ngưỡng độc lập của từng nhánh mà không kiểm tra FPIR chung.
- So với gate cố định và Joint OR/AND; dừng nếu không cải thiện hoặc thiếu dữ liệu fit độc lập.

## 9. P6 — Multi-Candidate Verification (thí nghiệm riêng)

```mermaid
flowchart TD
    R[Selector: danh sách xếp hạng UUID] --> I[Gộp thành top-K identity phân biệt]
    I --> V[Xác minh từng identity bằng cùng verifier]
    V --> A{Số identity vượt ngưỡng}
    A -->|0| U[Không khớp / đo lại]
    A -->|1 và đủ bằng chứng| K[Xác nhận identity duy nhất]
    A -->|Nhiều hơn 1| X[UNCERTAIN: không ép chọn]
```

So sánh Top-1 với Top-2/Top-3 identity; K là biến thể khảo sát, không phải ngưỡng vận hành. Giữ BME promotion đúng quy tắc selector. Nếu nhiều người cùng vượt ngưỡng thì không gán tên trừ khi một quy tắc phân giải đã được hiệu chuẩn độc lập. Hiệu chuẩn lại toàn bộ search 1:N cho mỗi K; FPIR tính theo query có bất kỳ tên sai nào được xác nhận, không tính trung bình theo cặp. Báo thêm candidate recall@K và các lượt được cứu từ lỗi ranking. Không trộn kết quả thí nghiệm này với verifier Top-1.

## 10. Giao thức fit, calibration và đánh giá

```mermaid
flowchart TD
    A[Archive tháng 11 và dữ liệu được phép fit] --> F[Fit scaler/radius/cap/gate]
    D[Ngày 1–4/12] --> SPLIT[Outer fold: giữ riêng ngày d]
    SPLIT --> C[Ngày còn lại: calibration]
    SPLIT --> T[Ngày d: test]
    F --> C
    C --> P[Chọn ngưỡng theo query-level FPIR]
    P --> Z[Freeze toàn bộ tham số và ngưỡng]
    F --> Z
    Z --> T
    T --> OUT[TPIR, FPIR, lỗi và trace UUID]
```

- Tái sử dụng chính xác protocol local. Khi tạo calibration gallery, loại mọi query/reference thuộc ngày và phiên test; không sử dụng raw, scaler, radius, cap, gate hoặc ngưỡng fit từ test. Test gallery chỉ chứa reference được phép theo protocol, không chứa chính query hoặc reference trùng hash.
- Fit hyperparameter/variant từ archive hoặc inner split của ngày được phép; nếu dữ liệu không đủ để nested selection thì cố định trước variant và đánh dấu kết quả exploratory. Không chọn variant tốt nhất trên outer test rồi gọi đó là independent test.
- Chạy tất cả verifier Top-1 trên 5 selector, tại ba mốc FPIR calibration 10%, 25%, 50%. Đây chỉ là operating points khảo sát theo bài cũ, không phải mục tiêu production.
- Chọn ngưỡng tối đa số known nhận đúng dưới giới hạn FPIR calibration; báo số lỗi known sai tên riêng. Nếu calibration thiếu known/unknown, đánh dấu fold không hiệu chuẩn được, không tự điền ngưỡng.
- Chấm riêng 4 lượt cùng phiên 4/12, dùng ngưỡng từ 1–3/12 theo protocol cũ; không gộp vào 11 lượt khác phiên.
- Báo TPIR = known đúng và accept / N_known; FPIR = pseudo-unknown bị gán bất kỳ tên / N_unknown; FNIR = 1 - TPIR (rank-1); known sai tên được accept, reject, uncertain, invalid và no-candidate riêng. Giữ mẫu số rõ ràng, không âm thầm bỏ các ca khó.
- Báo các điểm Pareto: nhiều known đúng hơn ở cùng hoặc thấp hơn số unknown nhầm; ưu tiên không tăng known sai tên. Không xem 0 · 0 là cải tiến hữu ích.
- Sau vòng khảo sát, khóa cấu hình rồi đánh giá trên phiên mới và người lạ thật chưa xuất hiện trong quá trình phát triển/huấn luyện. Không diễn giải 0/11 nhầm là không có rủi ro.

## 11. Deliverables và tiêu chí nghiệm thu

```text
scripts/benchmark_open_set_next.py          # mở rộng script hiện có nếu tương thích
# hoặc script mới tên riêng nếu chưa có / tránh ghi đè
scripts/benchmark_open_set_multicandidate.py # P6, chạy riêng
tests/test_open_set_next.py                  # unit tests
runtime/ensemble/open_set_december/next_verification.json
runtime/ensemble/open_set_december/next_verification.csv
runtime/ensemble/open_set_december/next_diagnostics.json
```

JSON/CSV phải có: selector, verifier, fold/day, calibration target, ngưỡng và tham số fit, known/unknown counts, known_correct, known_wrong_accept, unknown_false_accept, reject/uncertain/invalid, candidate recall, oracle results (nếu áp dụng) và từng UUID có trace bằng chứng. Ghi manifest checkpoint/scaler và cấu hình gallery để tái lập. Tên file mới phải tránh ghi đè kết quả trước.

Unit test tối thiểu: OR/AND và joint threshold đúng chiều; radius fallback và shrinkage; cap; signed margin theo identity; thiếu cạnh tranh; gallery trống/tie; trùng UUID/hash; pseudo-unknown bỏ toàn identity; fold không leakage; multi-candidate nhiều người pass; metrics theo query và no-candidate.

Thứ tự chạy bắt buộc: **P0 tái lập → P1 oracle → P2 joint thresholds → P3 radius → P4 channel support → P5 gate (nếu có bằng chứng) → P6 multi-candidate riêng → kiểm chứng độc lập.**

Chỉ báo số liệu đã chạy. Không hardcode ngưỡng, tên người, UUID hoặc sửa checkpoint để tối ưu 11 lượt test. Không bật production trước khi có ngưỡng và quy tắc quyết định được xác nhận trên dữ liệu độc lập.

## 12. Báo cáo triển khai và kết quả thực chạy

**Kết luận.** Trên bài khác phiên, chưa có cấu hình mới cải thiện đồng thời cả xác nhận đúng và tránh gán nhầm so với các mốc mạnh trước đó. Fixed Z + BME dùng F36 bỏ A1 hoặc bán kính một số theo người vẫn giữ **4 đúng · 1 nhầm** ở mốc hiệu chuẩn 25%. V4 + capped giữ **3 đúng · 0 nhầm**. Joint OR/AND và chiều bán kính kết hợp điểm tuyệt đối tăng số lượt đúng, nhưng số lượt người lạ bị gán tên cũng tăng rõ. Kết quả dùng để so sánh offline. Tích hợp quyết định open-set vào web chờ đánh giá trên người và phiên độc lập.

### P0 — Tái lập trước khi so sánh

- Đã chạy lại hai benchmark `full_fpir_0.25.json` và `amev_fpir_0.25.json` từ dữ liệu raw. Kết quả khớp toàn bộ metric, ngưỡng và trace từng UUID của **18 phương pháp cũ** và **17 phương pháp AMEV**, với 5 selector mỗi benchmark. Các artifact gốc được dùng làm đối chiếu.
- Đã đối chiếu riêng **100 tổ hợp fold/giao thức** của 4 verifier chuẩn ở P1 tại mốc 25%. Kết quả khác phiên khớp trạng thái và danh tính đã xác nhận của từng UUID. Bốn lượt cùng phiên ngày 4/12 khớp số nhận đúng, gán nhầm và gán sai tên người quen.
- Mỗi ngày có lần lượt **7, 2, 2, 0** query khác phiên đủ điều kiện. Các fold calibration có lần lượt **9, 11, 16, 11** query gốc, mỗi query có cả hai tình huống. Ngày 4/12 có **7 query Huy** bị loại khỏi bài khác phiên vì không còn reference Huy hợp lệ từ các ngày còn lại. Bốn query xác minh với gallery đăng ký cùng phiên được chấm riêng. Bộ nạp giữ kết quả kiểm tra đầu vào của pipeline cũ, ghi **3 lượt chưa hoàn chỉnh/chưa chốt và 3 lượt không khí hoặc thiếu nhãn** trong manifest. Các lượt ngoài giao thức không được tính thành `UNKNOWN` hoặc lẫn vào mẫu số. Trong 11 lượt/chế độ được chấm, các selector đều có ứng viên Top-1 duy nhất.
- Manifest lưu hash checkpoint nền và hai preset, scaler đóng băng, UUID gallery hữu hiệu và điều kiện loại. P3 fit bán kính và cap chỉ từ archive tháng 11. Riêng bán kính một số của P1/P2 tái sử dụng công thức cũ, ước lượng bằng reference có sẵn trong từng gallery và bán kính chung của archive.

### P1 — Oracle chỉ thay danh tính cần xác minh

Mốc hiệu chuẩn **25%**. Bốn nhóm cùng cộng thành **11 lượt người quen**. Cột oracle kiểm tra chính danh tính thật với cùng gallery, verifier và ngưỡng đã chốt của fold. Lượt chưa chắc được tính vào nhóm không xác nhận.

| Selector và verifier | Chọn đúng + xác nhận | Chọn đúng + loại/đo lại | Chọn sai + loại/đo lại | Chọn sai + xác nhận | Oracle nhận đúng |
| --- | ---: | ---: | ---: | ---: | ---: |
| Gallery Z + F36 bỏ A1 | 3 | 4 | 4 | 0 | 5/11 |
| Fixed Z + F36 bỏ A1 | 4 | 4 | 3 | 0 | 5/11 |
| Fixed Z + bán kính một số | 4 | 4 | 3 | 0 | 4/11 |
| V4 + capped | 3 | 3 | 5 | 0 | 5/11 |

**Nguyên nhân chưa đạt:** với Fixed Z + bỏ A1, đổi ứng viên sang người thật chỉ cứu thêm **1 trong 3** ca ranking sai. Bốn lượt đã chọn đúng nhưng bị verifier loại vẫn bị loại trong oracle vì bằng chứng và ngưỡng giữ nguyên. Với bán kính một số, oracle không cứu thêm ca nào. Với V4 + capped, oracle cứu thêm **2 trong 5** ca ranking sai, nhưng vẫn chỉ đạt 5/11. Cải thiện riêng tầng chọn ứng viên chưa giải quyết toàn bộ lỗi.

### P2–P4 — Kết quả đầy đủ ở mốc 25%

Mỗi ô ghi **lượt người quen xác nhận đúng · lượt người lạ mô phỏng bị gán tên · lượt người quen gán sai tên**. Mỗi nhóm có 11 lượt. JSON có đủ các mốc 10%/25%/50%, kể cả các trạng thái từ chối và đo lại.

| Verifier | Gallery Z + BME | Fixed Z + BME | V3 | V4 | Features36 |
| --- | ---: | ---: | ---: | ---: | ---: |
| F36 gốc + margin | 1 · 0 · 0 | 1 · 0 · 0 | 0 · 0 · 0 | 3 · 0 · 0 | 0 · 1 · 1 |
| F36 bỏ A1 + margin | 3 · 1 · 0 | 4 · 1 · 0 | 0 · 1 · 0 | 2 · 1 · 0 | 3 · 4 · 1 |
| Bán kính một số + margin | 4 · 1 · 0 | 4 · 1 · 0 | 0 · 1 · 0 | 3 · 0 · 0 | 0 · 1 · 1 |
| Capped cũ + margin | 2 · 0 · 0 | 2 · 0 · 0 | 0 · 0 · 0 | 3 · 0 · 0 | 0 · 1 · 1 |
| Joint OR | 5 · 5 · 0 | 5 · 5 · 0 | 0 · 4 · 3 | 3 · 2 · 0 | 4 · 4 · 1 |
| Joint AND | 5 · 5 · 0 | 5 · 5 · 0 | 0 · 4 · 3 | 3 · 2 · 1 | 4 · 4 · 1 |
| Bán kính theo từng kênh | 4 · 2 · 0 | 4 · 2 · 0 | 0 · 1 · 0 | 2 · 0 · 0 | 4 · 3 · 1 |
| Bán kính theo từng kênh + cap | 4 · 2 · 0 | 4 · 2 · 0 | 0 · 1 · 0 | 2 · 0 · 0 | 4 · 3 · 1 |
| Bán kính từng kênh + tuyệt đối đủ kênh | 6 · 5 · 0 | 6 · 5 · 0 | 1 · 4 · 3 | 3 · 3 · 1 | 3 · 3 · 1 |
| Bán kính từng kênh + tuyệt đối bỏ A1 | 5 · 5 · 0 | 5 · 5 · 0 | 0 · 4 · 3 | 3 · 2 · 1 | 3 · 3 · 1 |
| Số kênh ủng hộ | 0 · 3 · 1 | 0 · 3 · 1 | 0 · 0 · 0 | 0 · 0 · 0 | 0 · 0 · 0 |
| Điểm tuyệt đối + số kênh ủng hộ | 5 · 5 · 0 | 5 · 6 · 0 | 0 · 4 · 3 | 3 · 3 · 1 | 3 · 3 · 1 |

**P2.** Với Fixed Z ở mốc 25%, hai verifier cũ cùng nhận đúng `711de148` và `8a08f4ec`. Bỏ A1 nhận đúng riêng `1c4ca369` và `72e8f501`. Bán kính nhận đúng riêng `6eb8bd81` và `a7913a9a`. Cả hai cùng gán nhầm `6eb8bd81` khi bỏ đúng người khỏi gallery. Vì vậy, phép OR **dùng nguyên các quyết định đã hiệu chuẩn độc lập** cho 6 đúng · 1 nhầm, AND cho 2 đúng · 1 nhầm. Đây là phép chẩn đoán trên đúng các ca đó. Joint OR/AND theo công thức trong task dùng **hai ngưỡng điểm và fit lại**, bỏ điều kiện signed margin riêng của hai bản cũ, nên tập ca pass thay đổi. Cả hai đạt 5 đúng · 5 nhầm. Ví dụ fold 1/12: joint OR gán nhầm **2/9** ca calibration nhưng **3/7** ca giữ riêng. Ngoài `6eb8bd81`, các lỗi mới ở Fixed gồm `8a08f4ec`, `23a4ca54`, `a7913a9a` và `72e8f501`.

**P3.** Fit trung vị theo cặp phiên rồi cân bằng theo người. Shrinkage dùng **số phiên phân biệt** có bằng chứng. Archive cung cấp bán kính riêng cho **5 danh tính**, trong đó có người chỉ có **2 phiên** đủ điều kiện. Danh tính thiếu fit riêng dùng bán kính chung. Mốc 25% trên Fixed, bán kính từng kênh giữ 4 lượt đúng nhưng thêm ca nhầm `72e8f501` khi người đúng vắng mặt. Hai ca nhầm của bản cap ở mốc này có **0 kênh bị cap trên reference được chọn**, nên cap không thay đổi bằng chứng quyết định của chúng. Kết hợp thêm ngưỡng tuyệt đối giữ được 6 lượt đúng nhưng gán nhầm 5 lượt. Ở mốc 10%, bán kính từng kênh có điểm đánh đổi 2 đúng · 0 nhầm trên Fixed, trong khi V4 + capped cũ đạt 3 đúng · 0 nhầm.

**P4.** Signed margin được tính riêng theo từng kênh và có trace cho nhóm A0–A3, BME, RH. Các biến thể đã chạy dùng số kênh margin dương, hoặc ghép số đếm với ngưỡng tuyệt đối. Trên Fixed, số kênh ủng hộ đơn độc không xác nhận đúng lượt nào và gán nhầm 3 lượt. Khi kết hợp với điểm tuyệt đối, ngưỡng support được chọn bằng **0** ở hai fold có tập test khác phiên, nên số đếm thực tế không lọc thêm ở các fold này. Bảng trace giữ median margin và thống kê nhóm cảm biến để kiểm tra thêm.

**P5.** Chưa fit gate động. Sự bổ trợ có thật, nhưng bằng chứng để chọn nhánh trước khi biết nhãn còn ít. Trên Fixed, mỗi nhánh chỉ có **hai lượt đúng riêng** ở mốc 25%. Dấu BME promotion xuất hiện ở một lượt đúng riêng của bản bỏ A1 và một lượt cả hai cùng đúng. Lượt còn lại đúng riêng của bản bỏ A1 và hai lượt chỉ bán kính đúng đều không có promotion. Gán gate theo dấu này sẽ không giải thích được đầy đủ các ca bổ trợ. Chưa có kết quả held-out cho quy tắc gate dựa trên QC hay mô hình gate được fit ngoài fold.

### P6 — Xác minh Top-2 và Top-3 danh tính

Đã chạy riêng mỗi K, hiệu chuẩn lại ngưỡng cho cả chính sách và trả `UNCERTAIN` khi nhiều danh tính cùng pass. Bảng dưới ghi **đúng · lạ bị gán tên · quen sai tên** ở mốc 25%. Cột recall đếm số query người quen có danh tính đúng nằm trong danh sách trước khi xác minh.

| Selector và verifier | Recall Top-1 → Top-2 → Top-3 | Top-1 | Top-2 | Top-3 |
| --- | --- | ---: | ---: | ---: |
| Gallery Z + bán kính một số | 7 → 8 → 8 /11 | 4 · 1 · 0 | 0 · 2 · 0 | 3 · 3 · 0 |
| Fixed Z + F36 bỏ A1 | 8 → 8 → 8 /11 | 4 · 1 · 0 | 4 · 6 · 1 | 3 · 5 · 3 |
| V3 + capped | 1 → 1 → 2 /11 | 0 · 0 · 0 | 0 · 1 · 0 | 0 · 2 · 0 |
| V4 + capped | 6 → 7 → 7 /11 | 3 · 0 · 0 | 2 · 0 · 0 | 0 · 0 · 0 |
| Features36 + bán kính từng kênh | 6 → 7 → 8 /11 | 4 · 3 · 1 | 4 · 3 · 1 | 2 · 0 · 0 |

**Nguyên nhân chưa đạt:** tăng K tăng cơ hội thấy đúng người, đồng thời đưa thêm ứng viên sai vào bước xác minh. Ví dụ V4 + bán kính ở K=3 cứu được `711de148` từ tên đề xuất sai sang Tài, nhưng tổng lượt đúng vẫn **3/11**, còn người lạ bị gán tên tăng từ **0 lên 2**. Với Fixed + bỏ A1, recall giữ nguyên **8/11**, nhưng K=2 đã thêm **5** ca người lạ bị gán tên và **1** ca người quen sai tên. Ở bài cùng phiên 4/12, V4 + capped Top-1 giữ **1/4 đúng · 0/4 nhầm**, còn K=2 và K=3 đều **0/4 đúng · 0/4 nhầm**.

### Artifact và kiểm tra

- [Code P0–P4](scripts/benchmark_open_set_next.py) · [Code P6 riêng](scripts/benchmark_open_set_multicandidate.py) · [Unit tests](tests/test_open_set_next.py).
- [JSON Top-1 và oracle](runtime/ensemble/open_set_december/next_verification.json) · [CSV từng fold](runtime/ensemble/open_set_december/next_verification.csv) · [Trace gallery, UUID, residual và overlap](runtime/ensemble/open_set_december/next_diagnostics.json).
- [JSON Top-K](runtime/ensemble/open_set_december/next_multicandidate.json) · [CSV Top-K](runtime/ensemble/open_set_december/next_multicandidate.csv).
- Đã chạy **13 unit tests**, **900 hàng theo fold/giao thức cho P1–P4** và **900 hàng cho P6**. JSON có ngưỡng, số đúng/sai, tỷ lệ TPIR/FPIR/FNIR, số lượt thiếu ứng viên, calibration, thống kê oracle và các điểm Pareto theo từng model. CSV chứa số liệu theo fold và kết quả từng UUID trong cột JSON.
- Workspace hiện có dữ liệu người dùng tháng 12 đến **04/12**. Chưa có tập người lạ thật và phiên thu độc lập để đánh giá ngưỡng vận hành. Vì cả model nền và các thử nghiệm trước đã sử dụng dữ liệu liên quan, toàn bộ kết quả ở đây được đọc như kết quả phát triển phương pháp.

## 13. Những việc còn cần cải thiện

**Ưu tiên cứu những lượt đã chọn đúng người nhưng bị loại ở bước xác minh.** Giữ hai đối chứng khi làm tiếp là **Fixed Z + BME với F36 bỏ A1 hoặc bán kính một số** `4 đúng · 1 lạ bị gán tên · 0 quen sai tên` và **V4 + capped** `3 · 0 · 0`. Các mốc này là kết quả trên **11 lượt quen và 11 lượt lạ mô phỏng**, dùng để so trên cùng giao thức.

| Ưu tiên | Việc cần cải thiện | Phép kiểm tra khi làm tiếp |
| --- | --- | --- |
| **1. Tách lỗi thiếu điểm khỏi lỗi thua đối thủ** | Với Fixed + bỏ A1, hai lượt Toàn `6eb8bd81` và `a7913a9a` đủ điểm tuyệt đối nhưng margin âm nhẹ, lần lượt khoảng **−0,044** và **−0,159**. Toàn `23a4ca54` thiếu cả điểm lẫn margin. Tài `379c91a7` có margin dương nhưng điểm quá thấp. Hai loại lỗi cần xử lý riêng. | So phương án cho ca sát nút với phương án cải thiện điểm tuyệt đối. Theo dõi từng UUID và cả bản giả lập người lạ của chính lượt đó. Riêng `6eb8bd81`, mọi chính sách cứu lượt quen này đều phải được kiểm tra lại với tình huống bỏ Toàn khỏi gallery, vì hai verifier cũ cùng gán nhầm Tuấn ở tình huống đó. |
| **2. Phối hợp hai verifier và giữ điều kiện margin riêng** | Bỏ A1 và bán kính một số cứu được các lượt khác nhau. OR trên hai quyết định cũ quan sát được **6 · 1 · 0** trên bộ này. Joint OR chỉ dùng hai ngưỡng điểm đạt **5 · 5 · 0** sau khi fit lại. Cần thử phối hợp hai nhánh trong khi vẫn giữ signed margin, rồi hiệu chuẩn **cả chính sách** ở cấp truy vấn. | Chạy cùng fold, cùng gallery, cùng mốc FPIR. Báo ca hai nhánh cùng pass, ca chỉ một nhánh pass, số lần thêm tên sai và số lần cứu đúng. Khóa cấu hình trước khi chấm bộ mới. |
| **3. Rà độ ổn định theo phiên và theo kênh** | Bán kính riêng mới fit được cho **5 danh tính**, có người chỉ có hai phiên đủ điều kiện. Với các ca Fixed bị gán nhầm ở bản bán kính + cap, reference được chọn có **0 kênh bị cap**, nên tăng độ chặt của cap chưa xử lý được nguyên nhân đã thấy. | Thu thêm nhiều phiên cho cùng người. So bán kính chung, bán kính riêng và các mức shrinkage theo số **phiên độc lập**. Ghi residual theo kênh, tỷ lệ kênh thực sự bị cap và tác động lên từng cặp quen/lạ. Thử dùng độ lớn margin hoặc bằng chứng từng nhóm cảm biến trước khi dùng lại số kênh thắng đơn thuần. |
| **4. Chuẩn hóa hiệu chuẩn trên kho thực tế** | Thu thêm **người lạ thật** và lượt người quen khác ngày/phiên. Tách dữ liệu fit, dữ liệu chọn ngưỡng và dữ liệu test cuối. Giữ một giao thức theo quy mô gallery và số reference mỗi người dự kiến dùng. | So **TPIR tại cùng FPIR**, cùng lúc báo gán sai tên người quen, số lượt đo lại, số người/phiên và số ca bị loại vì chất lượng. Báo số lượt cùng tỷ lệ và độ bất định. Chỉ chọn ngưỡng vận hành sau khi đã khóa rồi chấm trên bộ độc lập. |
| **5. Chỉ mở rộng sang gate động hoặc Top-K khi đủ bằng chứng** | Gate P5 cần tín hiệu có sẵn lúc chạy, ví dụ drift baseline hoặc margin, dự báo được nhánh nào thắng trên phiên khác. Với Top-K, ưu tiên giải quyết xung đột giữa những danh tính cùng vượt ngưỡng. Tăng K đơn thuần đã làm Fixed + bỏ A1 đi từ **4 · 1 · 0** lên **4 · 6 · 1** ở Top-2. | Với gate, so với chọn verifier cố định và OR/AND ở cùng FPIR bằng dữ liệu ngoài fold. Với Top-K, báo recall@K, số ca cứu từ ranking, số ca nhiều người cùng pass và số tên sai sau khi hiệu chuẩn riêng từng K. |

**Tiêu chí cho vòng tiếp theo.** Trên benchmark hiện tại, cấu hình mới đáng đưa sang vòng kiểm chứng nếu nhận đúng thêm lượt người quen mà vẫn giữ hoặc giảm số người lạ bị gán tên và số người quen bị gán sai tên so với đối chứng cùng điều kiện. Báo riêng kết quả **khác phiên** và **cùng phiên**. Nếu tăng số lượt đúng bằng cách chấp nhận thêm tên sai, ghi rõ mức đánh đổi. Web chỉ dùng ngưỡng đã được kiểm chứng trên bộ độc lập.

[Trace điểm, margin và ngưỡng từng lượt](runtime/ensemble/open_set_december/next_verification.json) · [Đối chiếu ca quen/lạ và overlap](runtime/ensemble/open_set_december/next_diagnostics.json) · [Kết quả Top-K](runtime/ensemble/open_set_december/next_multicandidate.json).
