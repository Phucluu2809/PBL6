# RoboNose — One-shot Signal Repeatability & Pair Verification

> Thiết kế và kết quả thử nghiệm offline, tiếp nối `ROBONOSE_ONE_SHOT_OPEN_SET_CONTEXT.md`, mục 15–17. Mục 12 ghi phần đã triển khai và kết quả kiểm chứng trên dữ liệu hiện có.

## 1. Bài toán và giới hạn không được thay đổi

RoboNose đăng ký đúng ba người A/B/C, mỗi người một raw trial. Sau khi khóa gallery, một người đến đo một raw trial mới. Kết quả là A/B/C khi đủ bằng chứng hoặc không gán tên khi không đủ. Nội bộ phân biệt NO_MATCH, UNCERTAIN, INVALID và UNCALIBRATED; giao diện có thể trình bày “Người lạ” cho NO_MATCH hợp lệ, không coi mọi lỗi QC là người lạ. Không train lại theo A/B/C, không thêm reference từ query, không yêu cầu hai lượt đo trong bản chính. Một raw trial có thể bao gồm baseline, exposure và recovery; dùng recovery sẽ làm thời điểm có quyết định muộn hơn, cần đo latency riêng.

Dữ liệu danh nghĩa 1 Hz, sáu kênh A0–A3, BME gas, RH; baseline 60 điểm, exposure 120 điểm. Giữ phần cứng, protocol cũ và C0 V3/V4/F36 làm đối chứng. Chỉ thêm nhánh đặc trưng mới song song, chưa thay checkpoint hoặc web mặc định.

## 2. Kết quả hiện tại và nguyên nhân chọn hướng mới

Theo mục 15–17 của báo cáo mới nhất, cùng gallery Dương `24c5e36a`, Phúc `48024965`, Tài `09d5a2be`:

| Cấu hình | Top-1 demo /4 | Quen đúng /4 | Huy lọt /7 | Khác phiên (quen đúng · lạ lọt · quen sai) |
|---|---:|---:|---:|---:|
| Fixed Z trước BME → capped | 4 | 0 | 0 | 0 · 24 · 0 |
| Fixed Z trước BME → Soft-min β=3 | 4 | 0 | 0 | 0 · 0 · 0 |
| Fixed Z → capped bỏ A1 | 4 | 0 | 0 | 0 · 6 · 0 |
| Fixed Z → capped bỏ BME | 4 | 0 | 0 | 0 · 36 · 0 |
| Fixed Z → Exposure18 | 4 | 0 | 0 | 0 · 11 · 0 |
| Exposure18 xếp hạng trực tiếp | 1 | 0 | 0 | 0 · 10 · 0 |
| Pair Logistic F0 | 0 | 0 | 0 | 0 · 0 · 0 |

- Fixed Z raw có điểm bốn lượt quen 1,279–1,641, ngưỡng 1,784; Huy `d938cc62` có điểm 1,799 và margin 0,810, cao hơn cả bốn lượt quen trên hai trục. Với capped, Soft-min và Exposure18 cũng có impostor chi phối các điểm quen. Không có cặp ngưỡng absolute/margin kiểu đơn điệu cứu được bất kỳ lượt quen nào trong demo mà không để lọt ít nhất một lượt Huy ở những cấu hình này.
- Tài `031ec545`: khoảng cách bình phương A1 tới Tài 3,41, tới Dương 31,48; A3 tương ứng 31,49 và 11,52. Bỏ A1 làm cả hai lượt Tài xấu hơn. Không đặt A1 là kênh xấu cố định.
- Huy `214b8fbb` so với Dương gần hơn cặp Dương genuine ở 5/6 kênh; cả sáu khoảng cách Huy dưới cap. Capped không thể tự loại kiểu khớp sai đồng loạt.
- Exposure18 lấy hiệu ba cặp median liên tiếp, đã thử và không cải thiện. Không lặp lại đúng feature đó với tên mới.
- Pair Logistic đã học 1.822 cặp từ 68 raw trial, 9 người, 18 phiên tháng 11; 145 positive. Số cặp nhiều không thay thế số người/phiên độc lập. Không train MLP/CNN thêm ngay.
- Demo chỉ có 4 query quen, 7 query Huy cùng một người và được thu trước lúc gallery hoàn tất. Khác phiên: 20 tình huống quen đều từ hai raw trial Tài; 200 tình huống lạ từ 11 query tổng cộng, lặp gallery. Không gọi đây là test triển khai độc lập.

Mục tiêu không phải hạ ngưỡng để nhận được 4/4, mà tạo thêm bằng chứng làm thay đổi thứ tự genuine/hard impostor. Nếu tín hiệu không chứa thông tin phân biệt ổn định, không có verifier nào bảo đảm giải quyết chỉ bằng đổi công thức.

## 3. Kiến trúc cải tiến tổng thể

```mermaid
flowchart TD
    R[Reference A B C - mỗi người một trial] --> Q[QC và phân pha raw]
    T[Query mới - một trial] --> Q
    Q --> C[C0 đóng băng]
    C --> F[Fixed Z raw - selector đối chứng]
    Q --> B[Baseline noise và drift diagnostics]
    Q --> A[Amplitude features]
    Q --> S[Normalized response shape]
    Q --> H[Recovery features nếu hợp lệ]
    B --> V[Độ tin cậy và mask từng block]
    A --> V
    S --> V
    H --> V
    V --> P[Pair score cho cả A B C]
    F --> D[Đối chiếu selector và verifier]
    P --> D
    D --> J{Absolute và margin đã hiệu chuẩn}
    J -->|Đạt| K[A B C]
    J -->|Không đủ| N[NO MATCH hoặc UNCERTAIN]
```

Điểm mới nằm ở biểu diễn tín hiệu, không phải một gate mới trên điểm cũ. Các nhánh mới được thử riêng trước, chỉ ghép khi có ích trên development giữ riêng. Fixed Z vẫn là đối chứng ranking tốt nhất trên bốn query demo, không giả định tốt nhất cho mọi người/phiên.

## 4. Signal repeatability: đo trước khi sửa

### 4.1 Kiểm kê raw và QC

Đọc chính xác loader và manifest hiện tại. Xuất timestamp thực, phase, đơn vị, sensor status, flow/gas path nếu có, thứ tự trial, thời gian nghỉ, nhiệt độ nếu đo được, RH, thiết bị, coverage và saturation. Kiểm tra baseline, exposure và recovery đều có độ dài và đường khí phù hợp. Báo missing hoặc không kiểm chứng được, không suy ra từ nhãn người. Báo cáo trước đây có raw RECOVERY ở 125 lượt đã nạp; không mặc định mọi trial hoặc mọi recovery đều đủ và đồng nhất.

So các cặp raw: cùng người cùng phiên, cùng người khác phiên, khác người trong điều kiện tương đương. Dùng đúng reference/query UUID và hash. Vẽ raw và response ở cùng đơn vị cho Tài `031ec545`, `2c98945e`, Dương `ae4c9651`, Huy `214b8fbb`, `d938cc62`, cùng reference và đối thủ tương ứng. Đây là chẩn đoán, không dùng UUID trong luật inference.

### 4.2 Đo độ lặp và khả năng phân biệt

Với mỗi đặc trưng/block/kênh và cùng tập cặp hợp lệ:

```text
D_same_session  = khoảng cách genuine cùng phiên, khác trial
D_cross_session = khoảng cách genuine khác phiên
D_impostor      = khoảng cách khác người, ưu tiên điều kiện đo tương đương
rho             = median(D_cross_session) / max(median(D_impostor), eps)
sep(q)          = d_nearest_wrong(q) - d_true(q)
```

`rho` nhỏ hơn 1 là dấu hiệu thuận lợi ở mức trung vị, không đủ để kết luận. Báo phân vị, overlap, tỷ lệ sep > 0, pair ROC/AUC nếu đủ nhóm, và quan trọng nhất là TPIR tại cùng FPIR cấp gallery 3×1. Nếu khoảng genuine khác phiên chồng lấn impostor, không dùng block đó chỉ vì cùng phiên tốt. Cân bằng theo người/phiên/raw trial, không đếm các cặp dùng chung trial là độc lập. Nếu ngày và danh tính bị confound thì ghi không xác định được tác động riêng.

Với mỗi query known đề cử đúng, kiểm tra có bao nhiêu unknown có cả absolute và margin >= của nó. Tỷ lệ genuine không bị impostor chi phối là chẩn đoán khả năng phân tách hai ngưỡng; không dùng để tối ưu trên test. Chỉ chọn block trên archive/inner dev giữ riêng ngày/người phù hợp. 11 query tháng 12 cũ đã xem nhiều lần, chỉ để khảo sát/regression.

## 5. Nhánh tín hiệu mới — amplitude, shape và recovery tách riêng

### 5.1 Domain và mốc nền

Nhánh mới không thay front C0. Dùng domain có đơn vị rõ ràng:

```text
g_c(x) = ln(x) với BME gas dương hợp lệ; identity với A0–A3 và RH
b_c    = median(g_c(B_last30))
r_c(t) = g_c(E_c(t)) - b_c
n_c    = 1.4826 * MAD(g_c(B_last30))
noise_c = max(n_c, noise_floor_c)
```

Chỉ dùng last30 thuộc baseline cùng đường khí, kiểm tra coverage và timestamp; trường hợp pre-exposure khác path không thay tùy tiện. `noise_floor_c` lấy từ resolution/blank/fit archive theo đơn vị thật, không hardcode số tùy tiện. MAD ở đây chỉ phục vụ QC/reliability; không thay std trong C0, không chia toàn bộ exposure cho MAD như biến thể C1 đã thất bại. Lưu mean/median/noise/slope/floor hit để chẩn đoán. Không ngoại suy trừ slope baseline qua exposure nếu chưa có control xác nhận.

### 5.2 Block A — Amplitude (giữ biên độ thật)

Mỗi kênh 2 feature ban đầu, đơn vị domain g:

```text
a_early = median(r_c(t), 0–30 s)
a_late  = median(r_c(t), 90–120 s)
A       = [a_early, a_late] cho sáu kênh  # 12 chiều
```

Giữ dấu và biên độ, không z-score theo từng query, không chuẩn hóa tất cả kênh về cùng peak. Dùng scale robust theo từng feature fit từ archive; `scale_k=max(IQR_fit_k/1.349, floor_k)`; floor có đơn vị phù hợp và được ghi artifact. So với F36 C0 để kiểm tra lợi ích của việc không chia cho std baseline trong nhánh riêng. Đây là giả thuyết, không mặc định raw amplitude ổn định giữa các ngày. Nếu raw amplitude chủ yếu đo điều kiện lấy mẫu, block A có thể thất bại và phải bỏ.

### 5.3 Block S — Shape (tách hình dạng khỏi biên độ)

Chỉ dùng khi đáp ứng đủ vượt nhiễu và có coverage hợp lệ:

```text
amp_c = Q90(abs(r_c(t)))
snr_c = amp_c / noise_c
u_c(t) = r_c(t) / amp_c  # chỉ nếu amp_c > floor_amp_c và SNR đủ
S_c = median(u_c trong 4 cửa sổ 30 s)  # 4 giá trị mỗi kênh, 24 chiều nếu đủ 6 kênh
```

Không dùng hiệu M2−M1, M3−M2, M4−M3 như Exposure18. Shape mới chia theo biên độ robust của chính đáp ứng để khảo sát sự ổn định hình dạng khi gain thay đổi; giữ dấu. Lưu amplitude riêng ở block A để tránh làm mất thông tin mức đáp ứng. Không chia cho đáp ứng gần 0 hoặc dùng abs toàn bộ shape. Ngưỡng SNR và floor chọn từ blank/noise fit, không đặt theo Tài/Huy. Đáp ứng dưới sàn -> shape unavailable, không coi là khoảng cách 0. Kiểm tra thời điểm onset/phase alignment, không dùng DTW tùy ý để ép hai đường giống nhau.

### 5.4 Block R — Recovery (chỉ một chu trình, không đo lại)

Nếu recovery đã được ghi nhất quán và có đường khí phù hợp, so đáp ứng sau khi kết thúc exposure với mốc nền trước exposure. Đây có thể phản ánh động học cảm biến/khí, chưa biết có thông tin danh tính hay chỉ là carry-over.

```text
r_rec_c(t) = g_c(RECOVERY(t)) - b_c
R_early_c  = median(r_rec_c trong cửa sổ recovery sớm) / amp_c
R_late_c   = median(r_rec_c trong cửa sổ recovery muộn) / amp_c
R_c        = [R_early_c, R_late_c]  # 2/kênh, tối đa 12 chiều
```

Chọn hai cửa sổ thời gian chung từ độ dài/coverage thực của archive, khóa trước đánh giá; không lấy đoạn cuối tùy độ dài rồi so không cùng mốc. Giữ dấu, không giả định decay đơn điệu hay fit exponential nếu chưa có cơ sở. Có thể xuất time-to-half-recovery và tỷ lệ trở về noise band như chỉ số QC bổ sung; nếu không chạm ngưỡng thì censored/unavailable, không gán thời gian giả. Không dùng khi đổi path, exposure quá yếu, recovery không đủ coverage hoặc thời gian bị thiếu. Recovery có thể dùng QC sau đo, nhưng không được làm điều kiện bắt buộc để bản exposure-only ra quyết định trước recovery. So hai mode: A/S sau exposure và A/S/R sau recovery, báo thời gian thật. Reference và query của mode R phải có recovery hợp lệ.

### 5.5 Block C (chỉ sau A/S/R): relative response pattern

Nếu audit cho thấy một thành phần gain chung có thể giải thích lỗi, thử đúng một biến thể vector tỷ lệ tương đối sáu biên độ late:

```text
v_c = a_late_c / scale_c_fit
p_c = v_c / ||v||_2
```

Chỉ khi đủ kênh hợp lệ và norm vượt sàn; giữ dấu, không trộn trực tiếp V và RH/log BME khác đơn vị. C có thể loại phần biên độ chung hữu ích; không mặc định tốt hơn. Đây là ablation tùy điều kiện, không chạy đồng thời với thay nhiều thứ. Không fit normalization theo gallery test.

## 6. Pair verifier mới: block distance và reliability

Với từng block có tập feature cùng đơn vị/scale hợp lệ ở query và reference:

```text
D_b(q,r) = sqrt(mean_k(((x_qk - x_rk) / scale_bk)^2))
s_b(q,r) = -D_b(q,r)
```

Ban đầu so A, S, R độc lập với C0. Dùng full-block hợp lệ để score có thể so sánh giữa A/B/C. Nếu thiếu kênh, không cho cặp có ít kênh hơn lợi thế: hoặc dùng mask chung trên query và cả ba reference với ngưỡng/coverage đã hiệu chuẩn riêng, hoặc fallback về mode đầy đủ C0/UNCALIBRATED. Không dùng candidate-specific mask để tự tìm người có khoảng cách thấp nhất. Reliability dựa trên QC, noise và coverage của tín hiệu, không dựa vào identity thật hoặc thắng/thua trong gallery. Không giảm trọng số A1 mặc định.

Nếu có hai block bổ trợ có lợi trên inner validation, đưa score về cùng scale fit ngoài test và thử fusion đơn giản:

```text
z_b(q,r) = (s_b(q,r) - center_b_fit) / scale_score_b_fit
s_pair(q,r) = mean(z_b(q,r) for b in locked_valid_blocks)
```

Ưu tiên trọng số bằng nhau, hoặc chỉ một bộ trọng số nhỏ được khóa theo inner fit; không train six-channel attention/MLP ngay. Có thể thử fusion C0 Fixed Z raw + đúng một block mới đã đạt tiêu chí. Những block tương quan không phải quan sát độc lập, không nhân xác suất. Không sử dụng max/mean gallery z làm bằng chứng absolute. Chỉ fit scaler/score center trên archive/fit, không fit từ test query. Khi đổi block/mask phải đổi artifact và calibration phù hợp.

## 7. Hai cách đưa vào hệ thống

### F1 — Fixed Z selector + verifier mới (đối chiếu trực tiếp)

```mermaid
flowchart LR
    Q[Query C0] --> F[Fixed Z trước BME]
    F --> P[Ứng viên p]
    R[Query và 3 reference raw] --> B[Block pair scores A S R]
    B --> V[Absolute và signed margin của p]
    P --> V
    V --> D[Nhận p hoặc không tên]
```

Tính score mới cho cả ba người, giữ ứng viên p do Fixed Z raw đề cử. `margin = s_new(p) - max_{i!=p} s_new(i)`; có thể âm, không dùng abs(margin). Không thử người thứ hai sau reject. Tách đóng góp verifier khỏi ranking.

### F2 — Verify All trực tiếp

```text
s_A,s_B,s_C = cùng một pair metric mới
p = argmax(s_A,s_B,s_C)
abs_score = s_p
margin = s_p - second_best_score
accept = QC_valid AND artifact_valid AND unique_top1
         AND abs_score >= t_abs AND margin >= t_margin
```

F2 chỉ chọn một tên, không OR qua nhiều model, không thử lần lượt. Nếu score mới yếu ở ranking thì giữ F1 để chẩn đoán; nếu không có policy hữu ích, không chuyển production. Không nới threshold từ ca test. Không mặc định có BME promotion vì 3×1 raw Fixed Z đã có Top-1 4/4 trong demo.

## 8. Kiểm chứng cụ thể và tiêu chí dừng

| Cấu hình | Thay đổi duy nhất | Câu hỏi |
|---|---|---|
| B0 | Fixed Z raw → absolute + margin | Mốc ranking/verification |
| B1 | Fixed Z raw → capped/Soft-min cũ | Tái lập báo cáo 0/4 |
| N1 | Fixed Z → A | Biên độ không chia std có ích không? |
| N2 | Fixed Z → S | Shape chuẩn biên độ có ổn định không? |
| N3 | Fixed Z → R | Recovery chứa evidence bổ sung không? |
| N4 | Fixed Z → fusion hai block đã chứng minh ích | Hai block có bổ trợ không? |
| N5 | Metric tốt nhất → Verify All | Có sửa ranking không? |
| N6 | Fixed Z raw + một block tốt nhất, nếu có căn cứ | Có thêm khả năng phân biệt ngoài C0 không? |

Trước N1–N6, audit và khóa feature/floor/cửa sổ/scale trên archive; cùng manifest baseline. So trên dev holdout theo ngày/phiên, theo identity nếu đủ dữ liệu và provenance backbone. Hiệu chuẩn lại cả absolute/margin theo episode 3×1; unknown vẫn đối sánh đúng ba người. Giữ riêng same-session và cross-session; dùng ngưỡng chung nếu lúc chạy không biết chế độ. Mốc 10% calibration cũ chỉ để so sánh, không phải yêu cầu vận hành. Chọn target vận hành trước test mới. Báo counts, TPIR, FPIR, known wrong, no-name, uncalibrated, Top-1, oracle, overlap, coverage, latency, macro theo người/phiên, số trial độc lập. Không gọi reject-all là thành công.

Ưu tiên cấu hình tăng số quen đúng ở cùng hoặc thấp hơn FPIR, không tăng quen sai tên, có lợi ích trên nhiều người/phiên. Nếu không block nào cải thiện separation hoặc chỉ lợi ở một ca đã xem, dừng fusion và giữ C0 để nghiên cứu. Không dùng lại 11 query tháng 12 làm test độc lập. Không train model mới để cứu ca Tài/Huy. Pair classifier học chỉ xem xét sau khi có dữ liệu mới đủ người/phiên và cải thiện rõ ở feature-level; nếu không, ưu tiên sửa thu tín hiệu.

## 9. Thu dữ liệu thật và kiểm chứng giả thuyết phần cứng

### 9.1 Pilot 3×1 (đề xuất, không phải số đã có)

Một nhóm 6 người: 3 người đăng ký, 3 người ngoài gallery. Ngày 1 thu đúng 3 reference A/B/C rồi khóa gallery. Sau đó đo xen kẽ cả 6 người, 2 lượt riêng/người để đánh giá độ lặp (12 query; mỗi query vẫn là một quyết định độc lập, không fusion hai lượt). Ngày 2 giữ nguyên gallery, đo lại 12 query của cả 6 người. Tổng 27 trial người/nhóm, chưa tính blank/control. Nếu có thể dùng ít nhất hai nhóm 6 người không trùng identity, một nhóm development và một nhóm giữ riêng test; archive dùng fit. Đây chỉ là pilot để đánh giá xu hướng; không đủ chứng nhận FPIR thấp. Nếu thiếu người mới chưa từng xuất hiện trong backbone thì ghi đã thấy/không xác minh được provenance, không gọi unseen. Có thể thêm các phiên theo kế hoạch trước khi đánh giá cuối.

Mỗi trial lưu identity ẩn danh có đồng ý, session_id, trial_uuid/hash, timestamp, thiết bị, vị trí lấy mẫu, đường khí, khoảng nghỉ, sensor status, RH/nhiệt độ nếu có, raw baseline/exposure/recovery. Không dùng các ID làm feature. Luân phiên thứ tự known/unknown; không để tất cả người A đo trước, người lạ đo cuối. Không thêm query vào gallery. Đăng ký luôn trước query. Giữ riêng phiên calibration và test; không dùng chính nhóm test để sửa rồi chấm lại như độc lập. 0/12 lỗi unknown không chứng minh FPIR bằng 0; số lượt lặp cùng người không độc lập.

### 9.2 Kiểm tra nguồn sai lệch

- Blank không khí/đường khí chuẩn trước phiên và giữa các lượt theo protocol recovery; dùng cho QC và carry-over, không coi blank là người lạ. So baseline/recovery với blank trên cùng thiết bị và điều kiện. Nếu phần cứng có mẫu chuẩn đáp ứng ổn định đã kiểm chứng, thu đầu/cuối phiên để đo gain/drift; không suy gain từ mùi người.
- Giữ nhất quán vị trí, thời lượng exposure, đường khí/lưu lượng, thời gian warm-up và recovery theo thiết kế phần cứng. Ghi thực tế thay vì giả định. Không đưa tay/mẫu vào đường khí theo quy trình mới chưa kiểm tra an toàn. Không thay nhiều điều kiện cùng lúc.
- Chỉ nếu có bằng chứng sai lệch theo drift/carry-over/điều kiện, thử một điều chỉnh quy trình rồi thu lại tập development có đối chứng. Nếu không, không gọi các chênh lệch kênh là drift đã xác nhận.

## 10. Tổ chức code và artifact đề xuất

Tái sử dụng `scripts/benchmark_one_shot_open_set.py`, loader, C0 extractor, episode manifest, calibration adapter. Không sửa trực tiếp checkpoint hoặc ghi đè kết quả `fixed_selector`, `channel_ablation`, `exposure_shape`. Các tên sau chỉ là gợi ý theo cấu trúc repo, kiểm tra checkout trước khi thêm:

```text
scripts/audit_one_shot_signal_repeatability.py
scripts/benchmark_one_shot_signal_blocks.py
tests/test_one_shot_signal_blocks.py
runtime/ensemble/one_shot_open_set/signal_repeatability/
    dataset_manifest.json
    episode_manifest.json
    split_manifest.json
    signal_audit.csv
    pair_distances.csv
    separation_by_block.csv
    feature_artifact.json
    calibration.json
    results.csv
    diagnostics.json
    plots/
```

Mỗi trace ghi phase/coverage/noise/amp/shape/recovery/mask và fallback, raw feature/block score cho cả ba reference, Fixed Z p, score top-1 của block, margin, threshold, final status và ground truth offline. Lưu artifact hash/fit membership, window, floor, feature scale và score scale, timing. Test: ln domain, low amp không chia, window timestamps, recovery thiếu/khác path, mask chung, score hữu hạn và symmetry khi thích hợp, gallery 3×1, unknown giữ ba người, không leak raw/hash/identity, không tìm người thứ hai sau reject, replay baseline, thiếu calibration fail closed. Unit test chỉ chứng minh logic, không thay cho thực nghiệm.

## 11. Quyết định kiến trúc sau vòng này

- Giữ C0/Fixed Z raw làm đối chứng. Thử đúng ba nhóm tín hiệu A/S/R, ưu tiên kiểm chứng độ lặp và phân tách trước khi fusion.
- Không lặp lại MAD std, PCA, Triplet, Exposure18, bỏ kênh cố định, rescue threshold hoặc multi-reference trên tập cũ.
- Nếu không có block nào giúp giảm overlap genuine/impostor, ưu tiên chuẩn hóa lấy mẫu và thu pilot mới, không thêm model để làm đẹp kết quả. Nếu có block có ích, chọn đúng một cấu hình pair verifier 3×1 có ngưỡng riêng và test độc lập trước khi triển khai web.

Mục tiêu cuối vẫn là một mẫu đăng ký mỗi người và một lượt query.

## 12. Báo cáo triển khai và kiểm chứng ngày 16/12/2026

**Fixed Z trước BME → xác minh bằng biên độ nhận đúng 2/4 lượt quen trong demo, gồm cả hai lượt Tài. Cùng cấu hình gán nhầm 2/7 lượt Huy hồi cứu thành Tài và nhận đúng 0/20 tình huống quen khác phiên.** Đây là ứng viên nghiên cứu để kiểm tra tiếp. Chưa đủ bằng chứng để chọn cho web.

### 12.1 Quy trình và kiến trúc đã dùng

1. Tái sử dụng manifest one-shot, cùng UUID/raw hash và cùng gallery ba người cho mọi phương án. Demo 4/12 giữ một mẫu cho Dương, Phúc và Tài. Bốn lượt quen được thu sau đăng ký, bảy lượt Huy được chấm hồi cứu trên đúng ba mẫu đó. Nhóm khác phiên gồm 20 tình huống quen từ hai lượt Tài và 200 tình huống ngoài gallery từ tổng cộng 11 query riêng. Archive tháng 11 dùng để fit thang đo. Episode ngày 1–3/12 dùng để chọn ngưỡng. Ngày 4/12 dùng để kiểm tra. Tái lập **96 dòng đối chứng** cùng manifest.
2. Kiểm tra SHA-256, trạng thái cảm biến, lượng điểm, nhịp timestamps và đường khí được ghi trong raw. Baseline 60 và exposure 120 điểm dùng đường lấy mẫu. Recovery yêu cầu 60 điểm liên tục, đường khí lọc và nằm sau exposure. Mốc nền lấy median 30 điểm cuối baseline. A0–A3 dùng volt, RH dùng điểm phần trăm, BME gas dương chuyển sang ln. Audit ghi mốc nền, MAD, SNR, coverage, trạng thái, mã boot, rail ADC, nhiệt độ baseline nếu có và khoảng cách thời gian giữa các pha. Đường khí là giá trị điều khiển được ghi. Kho dữ liệu chưa có blank hay mẫu chuẩn được gắn nhãn cho phép tách ảnh hưởng của phần cứng.
3. **A, biên độ 12 chiều**, dùng median đáp ứng của đoạn exposure 0–30 s và 90–120 s cho mỗi kênh, giữ dấu và không chia cho độ nhiễu nền. **S, shape 24 chiều**, lấy median bốn đoạn exposure sau khi chia đáp ứng cho phân vị 90 của trị tuyệt đối. **R, recovery 12 chiều**, lấy median đáp ứng của 15 điểm đầu và cuối pha recovery, chia cho biên độ exposure. S và R yêu cầu đủ sáu kênh có biên độ vượt sàn và SNR ≥ 3. Mốc này là lựa chọn bảo thủ cho pilot từ độ phân giải và MAD nền. Chưa có blank để hiệu chuẩn SNR. Thang đo mỗi chiều là IQR archive chia 1,349 với sàn dương. Điểm cặp là âm RMS của sai khác sau khi chia thang đo.
4. Chạy **F1** với Fixed Z đề cử và điểm mới xác minh, và **F2** dùng điểm mới để xếp hạng lẫn xác minh. Cả ba cặp dùng cùng block và số chiều. Thiếu điểm ở bất kỳ cặp nào thì không gán tên. Fit ngưỡng tuyệt đối và margin theo chính sách chung của benchmark, với FPIR hiệu chuẩn ≤ 10% và 0 lượt quen sai tên. Chỉ xác nhận ứng viên duy nhất vượt cả hai ngưỡng. Chưa ghép block hoặc huấn luyện model mới vì chưa có lợi ích ổn định.

```mermaid
flowchart LR
    Q[Raw query và ba raw tham chiếu] --> C[QC, phase và đường khí]
    C --> F[C0 và Fixed Z chọn ứng viên F1]
    C --> B[Median nền và MAD]
    B --> A[Biên độ A]
    B --> S[Shape S hoặc recovery R khi đủ tín hiệu]
    A --> P[Chấm đủ ba cặp theo từng block]
    S --> P
    P --> V[Kiểm ứng viên F1 hoặc xếp hạng trực tiếp F2]
    F --> V
    V --> D{Đạt absolute và margin}
    D -->|Đạt| Y[A B hoặc C]
    D -->|Thiếu bằng chứng| X[Không gán tên]
```

### 12.2 Kết quả

Các bộ ba là **quen đúng · lạ bị gán tên · quen sai tên**. Hiệu chuẩn có 39 tình huống quen và 123 lạ. Demo có 4 lượt quen và 7 lượt Huy hồi cứu. Ký hiệu **—** nghĩa là block thiếu coverage cho cả gallery nên không có ngưỡng sử dụng.

| Cấu hình | Hiệu chuẩn | Top-1 quen demo | Demo và Huy | Khác phiên |
| --- | ---: | ---: | ---: | ---: |
| Fixed Z → capped | 4 · 5 · 0 | 4/4 | 0 · 0 · 0 | 0 · 24 · 0 |
| Fixed Z → Soft-min | 3 · 0 · 0 | 4/4 | 0 · 0 · 0 | 0 · 0 · 0 |
| Fixed Z → Exposure18 | 2 · 5 · 0 | 4/4 | 0 · 0 · 0 | 0 · 11 · 0 |
| **Fixed Z → A** | **3 · 11 · 0** | **4/4** | **2 · 2 · 0** | **0 · 22 · 0** |
| A xếp hạng và xác minh | 1 · 9 · 0 | 4/4 | 0 · 0 · 0 | 0 · 3 · 0 |
| S hoặc R, cả F1 và F2 | — | — | — | — |

| Block | Lượt có block /125 | Lượt fit /68 | Median khoảng cách cùng phiên | Median cùng người khác phiên | Median khác người khác phiên | ρ | AUC archive |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| A | 125 | 68 | 1,295 | 2,376 | 1,743 | 1,363 | 0,348 |
| S | 44 | 27 | 1,469 | 1,709 | 2,540 | 0,673 | 0,670 |
| R | 30 | 13 | 1,748 | 1,798 | 2,756 | 0,652 | 0,797 |

Khoảng cách và AUC được tính từ median của từng nhóm cặp người–phiên trên archive. AUC dùng cặp cùng người khác phiên và khác người khác phiên. Các nhóm vẫn dùng chung raw trial, thang đo được fit trên chính archive và ba block có tập cặp khả dụng khác nhau. AUC recovery chỉ có 11 nhóm cùng người khác phiên và 17 nhóm khác người khác phiên, nên chưa dùng để xếp hạng khả năng triển khai. Giá trị q10/q50/q90 và số cặp nằm trong artifact.

125/125 lượt có bản ghi recovery, nhưng chỉ **95** đủ đúng 60 điểm và điều kiện pha. Giao của recovery hợp lệ với shape đủ SNR còn **30** lượt. Thời gian từ điểm exposure cuối đến điểm recovery cuối có p10/p50/p90 là **62/67/109,8 giây** trên 95 lượt. Đây là thời gian chờ dữ liệu của chế độ recovery, chưa gồm thời gian xử lý ứng dụng.

### 12.3 Nhược điểm → nguyên nhân → cách giải quyết

| Nhược điểm | Nguyên nhân quan sát được | Cách giải quyết |
| --- | --- | --- |
| **A cứu hai lượt Tài, nhưng mở lỗi gán tên người lạ.** | Ngưỡng A với Fixed Z là absolute **−1,858**, margin **0,568**. Tài `031ec545` và `2c98945e` có margin **0,789 và 0,809** nên qua. Huy `d3c7658b` và `2909e155` cũng khớp Tài, với margin **1,177 và 1,206** và điểm tuyệt đối đủ cao. Hai lượt Huy từng khớp Dương bằng Fixed Z/capped `214b8fbb`, `d938cc62` bị A chặn do margin thấp. Ca Dương thật trượt margin **0,275**. Ca Phúc thật trượt cả absolute **−3,417** và margin **0,319**. | Giữ A làm ứng viên nghiên cứu và Fixed Z/capped làm đối chứng. Ưu tiên thu cặp Tài–người ngoài gallery trong điều kiện đối chứng, cùng nhiều người và phiên mới. Chọn ngưỡng trên dev, kiểm chứng trên test giữ riêng. |
| **Biên độ giảm độ lặp khác phiên.** | Median genuine khác phiên lớn hơn impostor (**ρ = 1,363**). A xếp đúng 4/4 demo nhưng chỉ 9/20 tình huống quen khác phiên; Fixed Z đề cử sai toàn bộ 20 tình huống đó. Ở nhánh F1, chấm thẳng danh tính thật offline cho thấy **4/20** có thể pass A, vì vậy có cả lỗi đề cử và lỗi kiểm chứng. | Chuẩn hóa cách lấy mẫu và thu blank hoặc mẫu chuẩn đầu/cuối phiên để kiểm tra thay đổi gain, điều kiện và carry-over. Đo lại separation trên cùng tập cặp hợp lệ trước khi ghép đặc trưng. Hiện chưa xác định nguyên nhân vật lý từ các số khoảng cách. |
| **S/R có tín hiệu trên archive nhưng chưa dùng được cho gallery hiện tại.** | A2 không đạt sàn biên độ hoặc SNR ở **65/125** lượt, A1 ở **35/125**. Khi yêu cầu đủ dữ liệu cho query và cả ba mẫu đăng ký, cả hai block có **0 episode-query hợp lệ** trên nhóm hiệu chuẩn và đánh giá. Một số raw recovery chỉ có 3, 5 hoặc 30 điểm. | Thu recovery đồng nhất và blank để hiệu chuẩn sàn nhiễu. Nếu thử mask chung, khóa trước tập kênh tối thiểu, dùng cùng mask cho cả ba ứng viên và hiệu chuẩn riêng cho cấu hình đó. Duy trì khả năng đánh giá sau exposure cho chế độ một lượt chính. |
| **Chưa có test độc lập đúng trình tự cho trường hợp người lạ.** | Bảy lượt Huy đều thuộc một người, thu trước khi khóa gallery. Các tình huống khác phiên dùng lại raw. | Ưu tiên pilot mục 9. Đăng ký một mẫu/người, khóa gallery, đo xen kẽ lượt quen và nhiều người lạ sau đăng ký. Mỗi query là một quyết định. Tách phiên và người lạ của nhóm test khỏi hiệu chuẩn. |

### 12.4 Tái lập và kiểm tra tín hiệu

```powershell
$env:OPENBLAS_NUM_THREADS = '1'
$env:OMP_NUM_THREADS = '1'
$env:MKL_NUM_THREADS = '1'
& 'D:/PBL6/.venv/Scripts/python.exe' -B -m scripts.benchmark_one_shot_open_set --signal-blocks
& 'D:/PBL6/.venv/Scripts/python.exe' -B -m unittest tests.test_one_shot_signal_blocks tests.test_one_shot_open_set tests.test_adaptive_candidate_rescue tests.test_multitrial_verification tests.test_primary_gallery_stability tests.test_conditional_radius_rescue
```

**23 kiểm thử đạt.** Các hình đặt raw và đáp ứng sau trừ nền cạnh nhau, dùng cùng trục thời gian tương đối với lúc bắt đầu exposure. [Hai lượt Tài và mẫu đối chiếu](runtime/ensemble/one_shot_open_set/signal_repeatability/plots/09d5a2be_comparison.png) · [Dương và hai lượt Huy dễ nhầm ở cấu hình cũ](runtime/ensemble/one_shot_open_set/signal_repeatability/plots/24c5e36a_comparison.png)

[Mã nhánh A/S/R](scripts/benchmark_one_shot_signal_blocks.py) · [Manifest episode](runtime/ensemble/one_shot_open_set/signal_repeatability/episode_manifest.json) · [Audit tín hiệu](runtime/ensemble/one_shot_open_set/signal_repeatability/signal_audit.json) · [Độ lặp và độ phủ](runtime/ensemble/one_shot_open_set/signal_repeatability/feature_artifact.json) · [Ngưỡng](runtime/ensemble/one_shot_open_set/signal_repeatability/calibration.json) · [Bảng kết quả](runtime/ensemble/one_shot_open_set/signal_repeatability/results.csv) · [Trace từng quyết định](runtime/ensemble/one_shot_open_set/signal_repeatability/results.json)
