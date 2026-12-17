# RoboNose — Quality-aware One-shot Identification và chuẩn hóa thu tín hiệu

> Thiết kế và kết quả kiểm thử offline, tiếp nối báo cáo [Signal Repeatability](ROBONOSE_ONE_SHOT_SIGNAL_REPEATABILITY_ARCHITECTURE.md). Mục 12 ghi phần đã triển khai, kết quả, nhược điểm và hướng xử lý.

## 1. Bài toán vận hành cố định

- Ba người đăng ký A/B/C, mỗi người đúng một raw trial. Một query mới đối sánh đúng ba reference đã khóa. Không train lại model mỗi lần đăng ký, không cập nhật gallery bằng query, không dùng ground truth trong inference.
- Kết quả xác nhận A/B/C hoặc không tên. Nội bộ phân biệt NO_MATCH, UNCERTAIN, INVALID, UNCALIBRATED; giao diện có thể hiển thị Người lạ cho NO_MATCH hợp lệ nhưng không biến lỗi QC thành người lạ thật.
- Một lượt đo danh nghĩa 1 Hz, 6 kênh A0–A3, BME gas và RH; baseline 60 điểm, exposure 120 điểm. Recovery chỉ dùng nếu cùng chu trình có dữ liệu hợp lệ, và phải báo thời gian chờ thêm. Không bắt buộc query thứ hai hoặc reference thứ hai.
- Ưu tiên đánh giá demo cùng phiên đúng trình tự đăng ký rồi nhận diện. Cross-session là mục tiêu tổng quát hóa riêng, phải báo cả hai; không dùng ngưỡng cùng phiên nếu runtime không biết chế độ hợp lệ.

## 2. Những gì đã biết sau toàn bộ các hướng thử

| Hướng | Kết quả quan sát và quyết định |
|---|---|
| V3/V4, ResCNN64 đóng băng, F36 | Giữ feature/checkpoint làm baseline; không train lại trên tập nhỏ |
| Fixed Z / Gallery Z | Giữ cả hai baseline; Fixed Z trước BME tốt ở 4 query demo, không mặc định mạnh khác phiên |
| Capped, Radius, soft-min, membership/GMD | Không giải quyết được overlap; không quét tiếp ngưỡng trên cùng dữ liệu |
| R1 BME rescue, L/H, learned rescue | Gallery cũ đạt 4·0·0 trên 11 cặp, không chuyển kết quả sang 3×1; thiếu cohort để mở rộng |
| Leave-one-reference-out | Không thích hợp làm verifier chính với một reference/người |
| MAD thay std, PCA, diagonal Triplet | Đã thất bại trong các vòng tương ứng; không đổi lại dưới tên khác |
| Logistic Top-1, Pair Logistic F0/F2 | Chưa chứng minh lợi ích; không fit thêm MLP/CNN bằng cách nhân số cặp |
| Bỏ từng kênh, Exposure18 | Không cứu query quen trong 3×1; không mặc định A1 xấu |
| Amplitude12 A | Cứu 2/4 demo nhưng 2/7 Huy lọt; khác phiên 0·22·0 khi dùng Fixed Z đề cử |
| Shape24 S và Recovery12 R | Chưa đánh giá được ở cấp gallery vì full-six-channel coverage bằng 0; ưu tiên kiểm tra khả dụng đúng cách |
| Multi-trial | Không có attempt_id liên kết thật; ngoài phạm vi mặc định one-shot |

Nguồn: `ROBONOSE_ADAPTIVE_CANDIDATE_RESCUE_ARCHITECTURE(2).md` mục 17–19; `ROBONOSE_CROSS_SESSION_IMPROVEMENT_TASK(1).md` mục 11–13; `ROBONOSE_ONE_SHOT_OPEN_SET_CONTEXT(1).md` mục 15–17; báo cáo Signal Repeatability mục 12. Các hậu tố upload có thể khác trong checkout. Đối chiếu code và JSON trước khi gọi kết quả tái lập.

### 2.1 Các con số quyết định hướng mới

| Block | Có block /125 | Fit /68 | rho khác phiên | AUC archive |
|---|---:|---:|---:|---:|
| A | 125 | 68 | 1.363 | 0.348 |
| S | 44 | 27 | 0.673 | 0.670 |
| R | 30 | 13 | 0.652 | 0.797 |

R chỉ có 11 nhóm genuine khác phiên và 17 nhóm impostor khác phiên. Các AUC là chẩn đoán trên archive, có raw lặp, scaler fit cùng archive và cohort khả dụng khác nhau. Không gọi R tốt hơn S/A từ bảng này. 95/125 raw có recovery 60 điểm hợp lệ; chỉ 30 có cả recovery và đủ điều kiện SNR sáu kênh. S/R có 0 episode-query hợp lệ trong calibration/evaluation hiện tại. A2 trượt sàn biên độ hoặc SNR ở 65/125, A1 ở 35/125. Chưa có blank hoặc standard hợp lệ để xác nhận sàn nhiễu.

Fixed Z raw chọn đúng 4/4 demo, nhưng chọn sai cả 20 tình huống genuine khác phiên (chỉ từ hai raw của Tài). A trực tiếp chọn đúng 9/20; oracle chấm tên thật bằng A pass 4/20 theo ngưỡng F1. Không tiếp tục cố định Fixed Z thành selector mặc định cho mọi chế độ. So trực tiếp F1 (Fixed Z đề cử) và F2 (cùng metric chấm cả ba và chọn tên).

Hai ca Tài `031ec545`,`2c98945e` qua A với margin 0.789/0.809; Huy `d3c7658b`,`2909e155` cũng qua A, margin 1.177/1.206. Không kết luận hạ/tăng ngưỡng A sẽ giải quyết. Huy khớp Dương ở metric cũ lại bị A chặn: có khả năng evidence bổ trợ, nhưng chưa đủ cơ sở OR/AND fusion. Không viết rule theo tên hoặc UUID.

## 3. Kiến trúc hướng tới: Quality-aware Pair Verification

```mermaid
flowchart TD
    E[Ba reference A B C] --> Q[QC và tách pha]
    T[Query một lượt] --> Q
    Q --> C[C0 V3 V4 F36 / Fixed Z baseline]
    Q --> D[Noise amp coverage theo kênh]
    D --> A[Amplitude12 giữ dấu]
    D --> S[Shape từng kênh với validity mask]
    D --> R[Recovery từng kênh nếu hợp lệ]
    S --> M[Mask chung query và cả ba reference]
    R --> M
    A --> P[Điểm cặp cho cả ba người]
    M --> P
    C --> P
    P --> K{Mode và calibration có hợp lệ?}
    K -->|Không| U[UNCALIBRATED hoặc baseline đã kiểm chứng riêng]
    K -->|Có| F[Top1 và absolute margin]
    F -->|Pass| Y[A B C]
    F -->|Fail| N[NO MATCH hoặc UNCERTAIN]
```

Điểm mới: giữ đặc trưng ở cấp từng kênh thay vì loại toàn block khi một kênh không đủ biên độ. Đồng thời cải thiện thu tín hiệu, không chỉ sửa phần mềm. Không bắt buộc trộn mọi feature; chỉ chọn một metric có ích trên development giữ riêng. Chưa có baseline nhận diện đủ tin cậy để tự động bật fallback trong web.

## 4. Q1 — Sửa điều kiện khả dụng của Shape/Recovery

### 4.1. Tách QC cứng khỏi tín hiệu yếu

- QC cứng: sensor status, timestamp, coverage, path, đơn vị/domain log, rail/saturation được xác nhận, phase. Thiếu hoặc sai dữ liệu thì feature không hợp lệ.
- Tín hiệu yếu: đáp ứng dưới sàn hoặc SNR thấp. Điều này làm phép chia shape/recovery không đáng tin, nhưng không tự chứng minh sensor hỏng hoặc raw trial không hợp lệ. A vẫn có thể dùng đáp ứng nhỏ đã đo hợp lệ. Không xem missing là 0, cũng không xem kênh không đáp ứng là cùng người.
- SNR=3 là lựa chọn pilot cũ, chưa hiệu chuẩn từ blank. Giữ nó trong ablation đầu để tách tác động mask khỏi thay ngưỡng; không hạ SNR để cứu mẫu test. Chỉ sửa khi có control noise hợp lệ và benchmark riêng.

Giữ công thức từ báo cáo: g=ln cho BME gas dương, linear cho A0–A3/RH. b=median 30 baseline cuối cùng đường khí; r(t)=g(E(t))-b; amp=Q90(abs(r)); noise=max(1.4826*MAD nền, floor theo đơn vị). S_c = bốn median của r/amp; R_c = hai median recovery 15 điểm đầu/cuối của 60 điểm chung, chia amp. R yêu cầu recovery đúng path, coverage/timestamp và điều kiện amp/SNR của kênh đó; không cắt tùy tiện pha thiếu.

Mỗi trial xuất:

```text
A: shape [6,2], valid_A[6]
S: shape [6,4], valid_S[6]
R: shape [6,2], valid_R[6]
quality[c]: amp, noise, snr, coverage, path, reason_invalid
```

Không bắt mọi S_c/R_c phải hợp lệ trước khi lưu block. Nếu không hợp lệ, lưu null và mask false. Không đưa lý do missing hay tên/ngày làm identity feature. Bảo toàn bản full6 cũ để tái lập.

### 4.2. Mask chung cho đúng bốn trial

Với block b, tạo mask ở cấp episode-query:

```text
M_b = valid_b(q) AND valid_b(r_A) AND valid_b(r_B) AND valid_b(r_C)
```

Cả ba ứng viên được chấm trên cùng kênh, cùng số chiều, cùng scaler. Tuyệt đối không dùng mask riêng cho từng cặp vì ứng viên có ít chiều hoặc chỉ có chiều thuận lợi có thể được lợi. M_b phụ thuộc QC/availability, không phụ thuộc điểm thắng/thua hoặc nhãn thật. Tính độc lập S và R.

Ví dụ minh họa: query hợp lệ A0/A1/A3/BME/RH; một reference thiếu A1, các reference còn lại đủ; mask chung là A0/A3/BME/RH nếu các kênh này đều hợp lệ. Không loại A1 vĩnh viễn khỏi hệ thống. Khi query/reference khác đủ tín hiệu A1, A1 vẫn được sử dụng.

### 4.3. Distance đúng thang đo

```text
D_b(q,r_i | M) = sqrt( sum_{c in M,k} ((x_qck-x_ick)/scale_bck)^2 / (|M|*K_b) )
s_b = -D_b
```

K_b=4 cho S, 2 cho R hoặc A. Scale từng chiều từ archive hợp lệ của chính kênh đó (IQR/1.349 có sàn theo đơn vị); không fit theo query/gallery test. Thiếu dữ liệu fit/scaler hoặc zero finite scale chưa xử lý => kênh không được dùng. Báo số raw trial/identity/phiên fit từng kênh, không tính mọi cặp là độc lập.

Số kênh tối thiểu không phải hằng số vật lý đã biết. Đề xuất khảo sát một cấu hình >=4/6 kênh được khóa trước, so với full6. Đây là lựa chọn kỹ thuật thử nghiệm, không tuyên bố đủ nhận diện. Nếu <4 hoặc mask không có calibration phù hợp => no-name. Không hạ min xuống 1–2 hoặc quét mọi tập con để tìm kết quả đẹp.

### 4.4. Hai cách hiệu chuẩn để tránh nổ số mode

Q1a: một tập kênh lõi cố định chọn chỉ từ archive/inner dev dựa vào coverage và separation, yêu cầu đủ các kênh lõi. Dùng ngưỡng của tập lõi này. Không chọn bằng kết quả tháng 12. Báo kênh bị bỏ và hiệu quả khi bỏ A1/A2, không mặc định chúng xấu.

Q1b: mask chung động >=4/6. Trước tiên audit số lượng/cohort từng bitmask. Chỉ dùng calibration cho mask có hỗ trợ genuine và impostor ở nhiều trial/phiên. Có thể thử một policy chung trên các mask nếu inner dev chứng minh tương thích thang điểm và báo kết quả riêng từng mask; không suy ra RMS làm mọi mask tương đương. Nếu không đủ, Q1a là phương án đơn giản hơn; mask chưa hiệu chuẩn trả UNCALIBRATED. Không tìm mask khác sau khi ứng viên đã fail.

### 4.5. Kiểm tra lợi ích thực

Trước khi gọi S/R tốt hơn A, so trên cùng tập query, reference, cặp và split có block tương ứng; ví dụ A vs S trên cohort S, A vs R trên cohort R, S vs R trên cohort giao. Báo thêm coverage tổng trên toàn manifest, không chỉ TPIR conditional trên mẫu có feature. Rerun fit từ training hợp lệ trong từng fold để tránh AUC in-sample. Nếu không có episode đủ, báo không đánh giá được, không thay data test. So cả same-session/cross-session và genuine/hard impostor. Mục tiêu Q1 là có coverage hữu ích và evidence mới, không phải buộc ra tên.

## 5. Q2 — Đánh giá lại selector, không mặc định Fixed Z

```mermaid
flowchart LR
    A[Ba cặp q-r] --> B[Fixed Z trước BME]
    A --> C[Masked Shape hoặc Recovery]
    B --> D[F1: Fixed Z đề cử, metric mới xác minh]
    C --> D
    C --> E[F2: metric mới xếp hạng và xác minh]
    D --> F[So TPIR FPIR Top1 oracle]
    E --> F
```

F1 tái lập nguyên logic: ứng viên p từ Fixed Z raw; absolute/margin của metric mới trên p, margin có thể âm. F2 dùng một metric chung cho cả ba, argmax rồi kiểm tra ngưỡng. Không thử người thứ hai sau fail, không OR nhiều selector. Báo Top1 trên toàn known và riêng cohort hợp lệ, oracle chấm danh tính thật offline. Nếu selector sai cả 20/20, không thể cứu qua verifier F1; cần F2 hoặc metric khác, nhưng số 20 chỉ từ hai raw Tài nên không kết luận Fixed Z yếu toàn cục.

Giữ đối chứng V3/V4 cosine, F36, Fixed Z raw, Fixed→capped, Fixed→soft-min, A-F1/F2. Chỉ chạy S/R mới theo hai cách trên cùng manifest. Ngưỡng absolute và margin hiệu chuẩn 3×1 theo policy cuối; target 10% cũ chỉ dùng so sánh nghiên cứu, không mặc định chấp nhận 10% người lạ lọt khi vận hành. Không chọn model dựa vào 4 query/7 Huy cũ.

## 6. Q3 — Relative response pattern (một giả thuyết tùy điều kiện)

Chỉ thử nếu control/audit mới cho thấy biến thiên gain chung hoặc biên độ lấy mẫu đáng kể. Amplitude thô có rho=1.363 và AUC 0.348, nên không dùng A làm đặc trưng khác phiên mặc định. Có thể khảo sát vector pattern tương đối trên cùng sáu kênh (hoặc mask chung đã khóa):

```text
v_c = a_late_c / scale_c_fit
p = v / ||v||2
s_pattern(q,r) = -RMS(p_q-p_r)
```

Giữ dấu, dùng scale phù hợp đơn vị; norm dưới sàn => unavailable. Không chia từng kênh cho kênh khác gần 0, không trộn volt/RH/ln BME trực tiếp. Chuẩn hóa này chỉ giảm thành phần nhân dương chung trong vector đã scale; không hiệu chỉnh drift từng kênh, nonlinear response hoặc nồng độ nếu chưa có bằng chứng. Không tuyên bố bất biến với nồng độ thật. So A và pattern trên cùng cohort, khóa variant trước test. Nếu không cải thiện, dừng. Đây là block C đã nêu ở mục 5.5 báo cáo trước, chưa chạy, không phải ý tưởng đã được xác minh.

## 7. Q4 — Đổi trọng tâm sang đo lường và kiểm soát điều kiện lấy mẫu

### 7.1. Phân biệt ba nguyên nhân có thể

- Lỗi acquisition: warm-up chưa đủ, tín hiệu nền/khí tồn dư, đường khí/lưu lượng, nhiệt độ/RH, thời lượng hoặc vị trí lấy mẫu thay đổi. Chưa xác định đây là nguyên nhân thật từ báo cáo hiện có.
- Lỗi biểu diễn: normalization làm mất biên độ hữu ích hoặc shape chia nhiễu; full6 gate loại cả trial. Q1–Q3 kiểm tra phần này.
- Giới hạn tín hiệu: ngay cả cùng điều kiện, người khác vẫn có đáp ứng tương tự trong sáu kênh. Nếu kiểm soát acquisition tốt mà overlap vẫn cao, phải xem lại khả năng phân biệt của phần cứng/kiểu mẫu hoặc mục tiêu ứng dụng; không hứa thuật toán có thể khắc phục.

### 7.2. Control trước khi sửa model

```mermaid
flowchart TD
    A[Warm-up theo quy trình thiết bị] --> B[Blank cùng đường lấy mẫu]
    B --> C{Nền và trạng thái đạt tiêu chí đã kiểm chứng?}
    C -->|Không| D[Chưa thu mẫu người, kiểm tra thiết bị]
    C -->|Có| E[Đo một trial theo protocol cố định]
    E --> F[Recovery đủ và ghi raw]
    F --> G{Phục hồi đạt tiêu chí control?}
    G -->|Không| H[Ghi lý do, tiếp tục phục hồi theo quy trình an toàn]
    H --> G
    G -->|Có| I[Đến lượt người tiếp theo]
```

Blank phải có metadata xác nhận, cùng path và điều kiện; không giả định baseline khi người đã ở vị trí lấy mẫu là blank. Thu đầu/cuối phiên và giữa lượt theo protocol; lưu thời gian, mã boot, flow/path, RH/nhiệt độ nếu có, thời gian warm-up/recovery, thứ tự mẫu. Nếu có mẫu chuẩn ổn định và quy trình an toàn đã được kiểm chứng, đo đầu/cuối để kiểm tra gain/response; không tự chế chất chuẩn hoặc suy gain từ người. Không đổi phần cứng/điều kiện an toàn nếu chưa có xác nhận kỹ thuật.

Từ control, tính noise floor và drift nền trong cùng miền g, tỷ lệ excursion blank vượt sàn, slope nền, mức residual cuối recovery. Khóa recovery criterion từ dữ liệu dev/control và yêu cầu thiết bị; không hardcode giây hay ngưỡng vì báo cáo chỉ có thời gian chờ thực tế 62/67/109.8 s ở p10/p50/p90. Nếu không đủ sensor feedback/blank, ghi recovery chưa xác minh thay vì tự set true. Không kéo dài exposure/recovery bất chấp giới hạn thiết bị.

Chỉ thử correction gain/drift khi có standard/control hợp lệ cho thấy sai lệch có thể định lượng, và kiểm tra trên phiên giữ riêng. Không áp dụng MAD thay std, slope extrapolation hay affine correction từ chính mùi người lần nữa.

### 7.3. Pilot thực tế đúng A/B/C

Một nhóm 6 người, 3 enrolled + 3 gallery-unknown. Có đồng ý tham gia và ID mã hóa.

| Thời điểm | Số trial người | Cách dùng |
|---|---:|---|
| Ngày 1, đăng ký | 3 | 1 mẫu/người A/B/C, khóa gallery |
| Ngày 1, sau đăng ký | 12 | 6 known và 6 unknown, mỗi người 2 lượt riêng |
| Ngày 2, gallery giữ nguyên | 12 | 6 known và 6 unknown, mỗi người 2 lượt riêng |
| Tổng một nhóm | 27 | Chưa tính blank/control |

Xen kẽ/ngẫu nhiên hóa thứ tự known/unknown bằng quy tắc cố định trước. Hai lượt mỗi người phục vụ đo repeatability, không ghép vào một quyết định. Mỗi query vẫn đối sánh đúng ba reference duy nhất. Thu recovery nhất quán nếu phần cứng/protocol cho phép. Không sửa gallery giữa lần nhận diện.

Ít nhất hai nhóm 6 người không trùng nhau nếu khả thi: một nhóm dev (fit/chọn mode/calibration theo các split không trùng raw; có thể cần thêm phiên hoặc nhóm calibration riêng), một nhóm test khóa kín. Tổng pilot hai nhóm 54 trial người + control; đây là đề xuất tiết kiệm, không phải cỡ mẫu đủ chứng nhận FPIR thấp. Nếu không có đủ dữ liệu dev cho mask/threshold, tiếp tục thu trước khi mở test. Lý tưởng nhóm fit/calibration/test riêng theo người và phiên, bổ sung phiên thứ ba nếu cần. Kiểm tra manifest backbone/scaler để gọi unseen; ngoài gallery không đồng nghĩa chưa từng train. Không dùng test để chọn kênh, SNR, ngưỡng hay trọng số.

Nếu thời gian đồ án chỉ đủ một nhóm, báo pilot exploratory, ưu tiên same-session chronological thật; không tuyên bố validation độc lập. Cross-session test sau ngày khác giữ gallery. Đo điều kiện như thực tế, không tối ưu bằng việc chọn riêng người dễ phân biệt.

## 8. Q5 — Fusion chỉ sau khi có evidence thật

Chỉ khi Q1/Q2 có coverage tốt và metric bổ sung cải thiện TPIR tại FPIR tương đương trên dev giữ riêng, thử một fusion nhỏ: z-score score block từ fit ngoài calibration/test, mean hai nhóm đã chọn trước. Không trộn A+S+R+V3+V4+F36 cùng lúc. Không nhân xác suất, không coi S và R độc lập (cùng exposure normalization), không dùng BME promotion score nhân tạo làm confidence. So C0 vs block tốt vs fusion trên cùng tập đủ feature; báo toàn manifest. Nếu A yếu khác phiên không bắt buộc đưa vào fusion. Có thể dùng A như một baseline riêng cho demo cùng phiên nếu mode được biết và hiệu chuẩn hợp lệ; chưa được chọn từ số 2/4 cũ.

Nếu recovery cần chờ, benchmark hai mode: exposure-only (không recovery) và end-of-cycle (có recovery). Quyết định mode trước khi đối sánh, không thử nhiều mode đến khi có tên. Báo tổng latency từ bắt đầu đo và thời gian xử lý; mode recovery không được tuyên bố quyết định ngay khi exposure kết thúc.

## 9. Giao thức đánh giá và tiêu chí dừng

1. Replay nguyên baseline và 96 dòng đối chứng cũ. Kiểm tra 125/44/30 coverage và lý do trước khi sửa. Không thay checkpoint/raw/manifest cũ; lưu output version mới.
2. Q1 audit mask, coverage, cùng cohort distances/AUC/rho, fit scale từng kênh ngoài test. Nếu không đủ mask calibration, kết thúc là chưa đủ dữ liệu; không tiếp tục mở gate.
3. Q2 F1/F2 trên cùng episode 3×1. Ghi raw Top1, oracle, absolute/margin, coverage và final status. Q3 chỉ khi có lý do gain chung. Q5 chỉ khi Q1–Q3 có lợi ích.
4. Làm Q4 song song, ưu tiên thời gian thu dữ liệu hơn sweep model. Freeze acquisition protocol, metric, mask, threshold, mode, gallery policy trước khi test mới.
5. Báo TPIR=correct/N_known, FPIR=unknown assigned/N_unknown, known-wrong, known-no-name, invalid, uncalibrated, coverage, latency, macro theo người/phiên. Báo cả conditional trên evidence hợp lệ và overall trên query hợp lệ, không lược no-name ra mẫu số. Với QC invalid có báo end-to-end toàn attempt riêng. 20/200 tình huống cũ có raw lặp, không tính confidence interval như 220 độc lập. 0/7 Huy không phải FPIR 0% thực.

Tiêu chí chọn: cải thiện known correct dưới cùng hoặc thấp hơn FPIR target đã khóa, không tăng wrong-name, có lợi ích trên nhiều người/phiên, đủ coverage để dùng và không lệ thuộc một UUID. Target FPIR vận hành phải xác định trước test; mốc 10% cũ là so sánh nghiên cứu. Không gọi reject-all thành công. Nếu không có model đạt, giữ research-only và báo hạn chế. Nếu control tốt, feature mới vẫn overlap và không có lợi ích trên pilot giữ riêng, dừng tối ưu software trên archive. Khi đó ưu tiên đánh giá thiết kế đo/sensor hoặc giới hạn demo cùng phiên, không giả lập khả năng nhận diện thực tế.

## 10. Gợi ý tổ chức code và trace

Tái sử dụng `scripts/benchmark_one_shot_open_set.py` và `scripts/benchmark_one_shot_signal_blocks.py` (tên đã báo cáo), loader/QC, episode manifest và adapter ngưỡng. Đọc implementation thật trước khi sửa. Không đổi artifact baseline/web mặc định. Gợi ý output, chưa xác nhận tồn tại:

```text
runtime/ensemble/one_shot_open_set/quality_aware/
    manifest.json
    channel_validity.csv
    mask_coverage.csv
    matched_cohort_separation.csv
    feature_scales.json
    mode_calibration.json
    results.csv
    diagnostics.json
    acquisition_control_manifest.json
```

Trace: query/reference UUID/hash, gallery hash, sensor validity per-channel, SNR/floor/amp/noise/phase/path, mask bits và cardinality, mode, feature scaler provenance, ba score, selector, absolute/margin, thresholds, route/status, reason unavailable, latency. Offline mới có true identity. Control metadata không được dùng làm nhãn identity. Test: replay full6; low amp không chia; missing null không score 0; mask intersection không phụ thuộc candidate; cùng mask/scale cho 3 score; mask chưa hiệu chuẩn không accept; không xóa người khỏi gallery; ties/NaN fail; không leak split; không đổi mode sau fail; recovery đúng timestamp/path; baseline fallback chỉ khi policy đã hiệu chuẩn; mapping A/B/C bất biến theo hoán vị.

## 11. Quyết định cuối

Ưu tiên quality-aware S/R và kiểm soát quá trình đo. Khóa tiêu chí chọn cấu hình trước khi mở tập dữ liệu mới. Các kết quả bằng raw lưu trữ ở mục sau là kiểm thử hồi cứu.

## 12. Triển khai và kết quả ngày 16/12/2026

**Mask chung tăng độ phủ từ 0 lên 11/11 lượt demo hồi cứu, gồm 4 lượt quen và 7 lượt Huy. Chưa cấu hình nào có ngưỡng xác minh đủ điều kiện, nên cả 11 lượt vẫn trả `UNCALIBRATED`.** Đây là cải tiến ở khả năng tính điểm, chưa cải thiện khả năng nhận diện người lạ.

### 12.1 Kiến trúc và quy trình đã chạy

1. **Tái lập dữ liệu và đối chứng.** Giữ gallery một mẫu/người cho Dương, Phúc và Tài. Mỗi query dùng đúng một raw trial và đối sánh cả ba reference. Đối chiếu UUID và SHA-256 từ manifest, khóa archive tháng 11 để fit scaler, dùng ngày 1–3/12 hiệu chuẩn và ngày 4/12 kiểm tra. Tái lập **120 dòng** của benchmark Signal Repeatability, gồm **96 dòng** đối chứng cũ và 24 dòng A/S/R. Độ phủ full6 vẫn là A 125/125, S 44/125, R 30/125. Bảy lượt Huy được đo trước khi khóa gallery, nên phần lạ của demo là hồi cứu.
2. **Lưu riêng feature và validity từng kênh.** Giữ QC pha, timestamps, đường khí, sensor status và miền log. Nhánh S dùng bốn median exposure chuẩn theo biên độ. Nhánh R dùng hai median recovery và cùng biên độ exposure. Giữ SNR ≥ 3 và sàn hiện có để cô lập tác động của mask. Kênh yếu trả `null` ở S/R và biên độ hợp lệ vẫn được lưu. Lỗi đọc pha/đường khí loại block tương ứng ở cấp trial. Chế độ này chưa khôi phục các kênh hợp lệ khi raw có lỗi QC cứng trong một pha.
3. **Q1a, lõi cố định.** Chọn bốn kênh có nhiều raw hợp lệ nhất trên archive. Cả S và R chọn **A0, A3, BME gas, RH**. Đây là lựa chọn theo độ phủ, chưa phải bằng chứng loại A1/A2 có lợi cho độ chính xác. **Q1b, mask động.** Lấy giao của query và cả ba reference, yêu cầu tối thiểu bốn kênh. A1 có mặt ở ba trong bốn lượt quen demo với mask động. Điểm của cả ba ứng viên lấy âm RMS của sai khác chia scale IQR/1,349, với sàn dương và scaler theo từng kênh fit trên archive. Đối chứng A ghép cùng query, reference và mask để so độ phân tách.
4. **Q2, F1 và F2.** F1 dùng Fixed Z trước BME đề cử và xác minh bằng điểm S/R. F2 dùng S/R xếp hạng và xác minh. Không thay ứng viên sau reject. Hiệu chuẩn riêng từng mask, yêu cầu mỗi nhóm quen/lạ có ít nhất hai raw query, hai phiên và hai người. Đây là sàn hỗ trợ kỹ thuật để tránh fit từ một người. Sau đó vẫn phải đạt FPIR ≤ 10%, 0 lượt quen sai tên và nhận đúng ít nhất một lượt quen trên calibration. Mask thiếu ngưỡng trả `UNCALIBRATED`. Thời gian thêm do cần recovery ở benchmark cũ có p10/p50/p90 **62/67/109,8 giây** từ cuối exposure đến cuối recovery hợp lệ. Artifact mới có thời gian tính điểm offline, chưa đo latency ứng dụng từ đầu lượt đo.

```mermaid
flowchart LR
    Q[Query và ba reference đã khóa] --> C[QC và validity từng kênh]
    C --> S[Shape hoặc recovery]
    S --> M[Giao kênh hợp lệ của cả bốn raw]
    M --> P[Ba điểm trên cùng mask và scaler archive]
    P --> F[F1 dùng đề cử Fixed Z hoặc F2 theo điểm block]
    F --> D{Có ngưỡng của mask và đủ điểm}
    D -->|Đạt| A[A B hoặc C]
    D -->|Thiếu ngưỡng| U[UNCALIBRATED]
    D -->|Trượt xác minh| N[Không gán tên]
```

### 12.2 Kết quả

Các số dưới đây là **số tình huống có đủ điểm cho cả ba cặp**, chưa qua xác minh. Hai block S/R có cùng độ phủ trong các episode đánh giá này.

| Cách chọn kênh S/R | Hiệu chuẩn, 39 quen + 123 lạ | Demo, 4 quen + 7 Huy | Khác phiên, 20 quen + 200 lạ |
| --- | ---: | ---: | ---: |
| Full6 | 0 + 0 | 0 + 0 | 0 + 0 |
| Lõi cố định | 4 + 10 | 4 + 4 | 0 + 8 |
| Mask chung động ≥4 | **6 + 12** | **4 + 7** | **0 + 21** |

| Cấu hình | Top-1 quen demo | Xác minh demo | Ghi chú |
| --- | ---: | --- | --- |
| Fixed Z → A đủ sáu kênh, đối chứng | 4/4 | 2/4 quen đúng, 2/7 Huy bị gán tên | Khác phiên 0 quen đúng, 22 lạ gán tên, 0 quen sai tên |
| F1 dùng S hoặc R, lõi hoặc mask động | 4/4 | 4 quen và 7 Huy chưa hiệu chuẩn | 4/4 là đề cử của Fixed Z |
| F2 dùng S, lõi hoặc mask động | 0/4 | Chưa hiệu chuẩn | Shape trực tiếp xếp sai cả bốn lượt quen |
| F2 dùng R, lõi / mask động | 2/4 / 1/4 | Chưa hiệu chuẩn | Thay kênh làm đổi thứ hạng |
| A xếp hạng trên cùng mask động S/R | 4/4 | Chưa hiệu chuẩn | Cùng 4 query, 3 reference và từng mask |

Ở đúng cohort demo mask động, AUC mô tả của **S / R / A trên cùng mask** là **0,438 / 0,250 / 0,875**, từ 4 cặp genuine và 8 cặp khác người trong gallery. AUC này dùng điểm của nhiều mask và cặp chia sẻ raw, nên chỉ hỗ trợ phân tích. Nó không thay kiểm thử quyết định cấp gallery. Ở lõi cố định, AUC recovery trên tập hiệu chuẩn là **0,730**, nhưng F2 chỉ đặt đúng danh tính ở **1/4** tình huống quen có điểm và vẫn không fit được ngưỡng.

### 12.3 Nhược điểm → nguyên nhân quan sát được → cách giải quyết

| Nhược điểm | Nguyên nhân quan sát được | Cách giải quyết |
| --- | --- | --- |
| **Có đủ điểm demo nhưng chưa thể trả tên.** | Hai mask có dữ liệu hiệu chuẩn. `A0+A1+A3+BME` chỉ có hai lượt quen và hai lượt lạ, mỗi nhóm thuộc một người và một phiên. `A0+A3+BME+RH` qua sàn số người/phiên nhưng thiếu điểm tách. Với F2, mỗi ca quen xếp đúng có ít nhất **5/10** lượt lạ bằng hoặc cao hơn ở cả điểm tuyệt đối lẫn margin. | Giữ ngưỡng riêng mỗi mask và trạng thái chưa hiệu chuẩn. Bổ sung lượt quen/lạ qua nhiều phiên sau khi khóa gallery. Ưu tiên đánh giá lại lõi cố định trước khi mở thêm mask. |
| **Khác phiên không có lượt quen nào đủ bốn kênh.** | 20 tình huống quen từ hai raw Tài chỉ còn 12 tình huống có ba kênh chung và 8 có hai kênh chung. Trong archive, A2 cũng có ít lượt đạt điều kiện hơn các kênh khác, 33/68 với S và 18/68 với R. | Giữ mức bốn kênh trong pilot. Ghi raw và kiểm tra SNR theo kênh trên các lượt cùng người khác phiên, thu blank để xác định sàn nhiễu, thu đủ recovery theo quy trình. |
| **Có thêm coverage nhưng xếp hạng vẫn yếu.** | S xếp đúng 0/4, R động 1/4, trong khi A cùng mask động xếp đúng 4/4. Chuẩn biên độ làm thay đổi thông tin mà khoảng cách nhìn thấy; dữ liệu hiện tại chưa chứng minh phần hình dạng tách người tốt hơn A. | Giữ A và Fixed Z làm đối chứng. Ưu tiên kiểm tra độ lặp từng kênh và cohort tương ứng trên phiên giữ riêng. Chỉ thử ghép điểm sau khi có lợi ích đo được ở cấp gallery. |
| **Chưa xác minh nguyên nhân vật lý.** | Audit không có blank hay mẫu chuẩn được gắn nhãn. Các lượt Huy của demo thuộc một người và đo trước khi chốt gallery. Dữ liệu chưa tách được drift cảm biến, carry-over, điều kiện lấy mẫu và tương đồng thật giữa người. | Thực hiện Q4 theo pilot 3 × 1, đo xen kẽ người quen và nhiều người lạ sau đăng ký, giữ gallery sang phiên khác và giữ riêng người/phiên cho test. Q3 và Q5 để sau khi có bằng chứng về gain chung hoặc điểm bổ trợ. |

### 12.4 Tái lập và artifact

```powershell
$env:OPENBLAS_NUM_THREADS = '1'
$env:OMP_NUM_THREADS = '1'
$env:MKL_NUM_THREADS = '1'
& 'D:/PBL6/.venv/Scripts/python.exe' -B -m scripts.benchmark_one_shot_open_set --signal-blocks --output runtime/ensemble/one_shot_open_set/quality_aware/baseline
& 'D:/PBL6/.venv/Scripts/python.exe' -B -m scripts.benchmark_one_shot_quality_aware
& 'D:/PBL6/.venv/Scripts/python.exe' -B -m unittest tests.test_one_shot_quality_aware tests.test_one_shot_signal_blocks tests.test_one_shot_open_set tests.test_adaptive_candidate_rescue tests.test_multitrial_verification tests.test_primary_gallery_stability tests.test_conditional_radius_rescue
```

**26 kiểm thử đạt.** [Mã benchmark](scripts/benchmark_one_shot_quality_aware.py) · [Kết quả](runtime/ensemble/one_shot_open_set/quality_aware/results.csv) · [Độ phủ từng mask](runtime/ensemble/one_shot_open_set/quality_aware/mask_coverage.csv) · [Hiệu chuẩn](runtime/ensemble/one_shot_open_set/quality_aware/mode_calibration.json) · [Trace từng lượt và đối chứng cùng cohort](runtime/ensemble/one_shot_open_set/quality_aware/diagnostics.json) · [Audit từng kênh](runtime/ensemble/one_shot_open_set/quality_aware/baseline/signal_audit.json)

## 13. Audit tiền xử lý, biểu diễn tín hiệu và quy trình thu

**Dừng tối ưu quyết định open-set.** Vòng này chấm từng cặp và đo khả năng phân biệt, giữ một mẫu đăng ký/người và một lượt query. Trên các cặp giữ riêng ngày 4/12, bước biến đổi của V3 và V4 làm giảm separation khác phiên. Bước encoder làm mất thêm thứ hạng genuine, rõ nhất ở V4. Với Features36, bước trích đặc trưng cải thiện AUC khác phiên so với tensor đầu vào, rồi scaler 36 chiều giảm phần cải thiện đó. Đây là chẩn đoán hồi cứu trên dữ liệu đã dùng nhiều vòng.

### 13.1 Kiến trúc kiểm thử

```mermaid
flowchart LR
    R[Raw và ba mẫu đăng ký cố định] --> B[Log BME và trừ từng mốc baseline]
    B --> N[Log ratio hoặc chia std, bridge và scaler]
    N --> C[V3/V4: đối chứng smoothing, MLP, Guard và CNN]
    N --> F[Features36 và scaler]
    B --> A[Amplitude12 và kiểm tra gain chung]
    C --> S[Top-1, AUC, separation, độ lặp]
    F --> S
    A --> S
```

- **V3 one-shot.** Mốc mean30. A0/A2/A3 và BME dùng log-ratio ở front chính, A1 và RH dùng hiệu. **V4 one-shot.** Mốc median60, dùng hiệu và log-ratio BME rồi chia std baseline từng kênh có sàn. **Features36.** Dùng cùng kiểu chia std nhưng mốc pre30 trước exposure, về median30 nếu cửa sổ không đạt. Cả ba front được ánh xạ về median/IQR miền native bằng thống kê archive, rồi qua center/scale của encoder. Audit cố định từng mốc để so bước trừ nền với bước log/chuẩn hóa. Các tensor raw và sub dùng cùng thang đo theo kênh fit từ archive. Đầu ra biến đổi có đơn vị mới, nên đọc AUC, Top-1 và dấu separation khi so qua các không gian.
- **V3/V4 và MLP Guard.** So tensor trước/sau smoothing `light3 = [1,6,1]/8`, MLP, và embedding cosine sau mỗi biến thể. MLP dùng 36 giá trị từ sáu cửa sổ baseline của sáu kênh, qua Dense 16 với tanh rồi Dense 12 tạo offset và slope cho từng kênh. V4 hợp nhất cosine ba nhánh theo 60/20/20. Bản benchmark one-shot tái lập V3/V4 chưa đưa filter vào nhánh tương ứng, trong khi web dùng front native median30 và filter. MLP Guard là ablation chèn quy tắc V5 vào điều chỉnh hiện có, giữ nguyên trọng số và context V3/V4. Công thức `budget = clip(2 × MAD(exposure_scaled), 0.02, 0.5)`, sau đó nhân điều chỉnh với `min(1, budget/max|adjustment|)` theo kênh. Đây là thử tác động của giới hạn hiệu chỉnh.
- **Features36.** Bốn median cửa sổ 30 điểm, spread Q90−Q10 và slope theo trục thời gian −1 đến 1, tổng 36 chiều. Đối sánh bằng Euclid âm trước và sau robust scaler đã lưu. Nhánh này không có smoothing, MLP hoặc CNN trong baseline đang được tái lập.
- **Encoder đóng băng.** ResCNN64 nhận tensor 6 × 120, chạy Conv1D 6→32 kernel 7, rồi ba residual block 32→32, 32→64 và 64→128 với stride 1/2/2. Các block dùng GroupNorm và GELU. Ghép mean pooling và max pooling thành 256 chiều, qua head 256→128→64, rồi chuẩn L2. So cosine ở lớp 64 chiều. Không dùng classifier danh tính của checkpoint để chấm ba mẫu đăng ký. [Định nghĩa encoder](robonose_s3/rescnn64.py#L218)
- **Metric.** Điểm càng cao càng khớp. Tensor dùng RMS âm, embedding dùng cosine, Features36 dùng Euclid âm. Separation của query quen là `s_genuine − max(s_impostor)`. Pair AUC tính trên cặp UUID query–reference đã khử lặp trong từng cohort. AUC trong gallery tính tỷ lệ genuine thắng ứng viên sai của cùng query, hòa tính 0,5. Độ lặp tính phân vị sau khi lấy median theo nhóm người–phiên. Không đổi CNN, ngưỡng hoặc gallery trong phép thử.

### 13.2 Kết quả 40 công đoạn trên cùng cohort

Demo quen có **4 query, 4 cặp genuine và 8 cặp đối thủ**. Bảy lượt Huy hồi cứu có trace riêng, chỉ có impostor nên không tính AUC cho nhóm đó. Khác phiên có **20 tình huống quen** nhưng chỉ **2 cặp genuine UUID**, và **64 cặp impostor UUID** được dùng lại trên các gallery. Bảng là **Top-1 · Pair AUC**, AUC càng cao càng phân tách tốt.

| Công đoạn | Hiệu chuẩn 39 quen | Demo 4 quen | Khác phiên 20 tình huống quen |
| --- | ---: | ---: | ---: |
| Raw, chuyển BME sang log | 0/39 · 0,498 | 2/4 · 0,625 | 13/20 · 0,773 |
| V3, trừ nền mean30 | 20/39 · 0,677 | 4/4 · 0,875 | 9/20 · 0,703 |
| V3, thêm log-ratio chọn kênh | 11/39 · 0,525 | 3/4 · 0,906 | 6/20 · 0,469 |
| V3, bridge archive | 8/39 · 0,469 | 2/4 · 0,812 | 6/20 · 0,461 |
| V3, scaler encoder | 11/39 · 0,579 | 3/4 · 0,875 | 6/20 · 0,508 |
| V3, CNN trực tiếp | 13/39 · 0,645 | 1/4 · 0,406 | 1/20 · 0,508 |
| V3, smoothing + MLP + CNN | 15/39 · 0,627 | 1/4 · 0,406 | 1/20 · 0,477 |
| V3, thêm Guard trước CNN | 15/39 · 0,637 | 1/4 · 0,438 | 1/20 · 0,477 |
| **V3 one-shot tái lập** | 14/39 · 0,643 | 1/4 · 0,406 | 0/20 · 0,477 |
| V4, trừ nền median60 | 20/39 · 0,687 | 4/4 · 0,875 | 9/20 · 0,672 |
| V4, chia std baseline | 9/39 · 0,546 | 2/4 · 0,812 | 6/20 · 0,383 |
| V4, bridge và scaler encoder | 16/39 · 0,573 | 2/4 · 0,812 | 9/20 · 0,383 |
| V4, CNN trực tiếp | 11/39 · 0,565 | 3/4 · 0,812 | 0/20 · 0,078 |
| V4, nhánh smoothing + MLP + CNN | 12/39 · 0,580 | 3/4 · 0,812 | 0/20 · 0,094 |
| V4, thêm Guard ở nhánh đó | 12/39 · 0,580 | 3/4 · 0,812 | 0/20 · 0,086 |
| **V4 fusion one-shot tái lập** | 11/39 · 0,574 | 3/4 · 0,812 | 0/20 · 0,078 |
| F36, trừ nền pre30 | 19/39 · 0,577 | 2/4 · 0,688 | 11/20 · 0,695 |
| F36, chia std baseline | 17/39 · 0,619 | 1/4 · 0,656 | 10/20 · 0,500 |
| F36, bridge và scaler encoder | 20/39 · 0,607 | 1/4 · 0,719 | 10/20 · 0,555 |
| F36, trích 36 đặc trưng | 19/39 · 0,549 | 1/4 · 0,719 | 10/20 · 0,633 |
| **F36 sau scaler tái lập** | 21/39 · 0,541 | 2/4 · 0,750 | 10/20 · 0,531 |
| V3 web tái lập | 12/39 · 0,661 | 2/4 · 0,594 | 0/20 · 0,133 |
| V4 web tái lập | 11/39 · 0,671 | 2/4 · 0,562 | 0/20 · 0,148 |

Ba điểm cuối one-shot khớp ma trận đã lưu trong sai số **2 × 10⁻⁵**. Với V4, AUC xếp hạng trong từng gallery khác phiên giảm **0,700 → 0,000** khi chuyển từ tensor đã scale sang CNN trực tiếp. Với V3, hai lượt Tài demo `031ec545` và `2c98945e` chuyển từ đúng Tài sau trừ nền sang Dương ở embedding cuối. Với F36, median separation khác phiên đổi **+0,382 → −0,084** sau robust scaling. Trọng số theo chiều thay đổi thứ hạng dù Top-1 tổng vẫn 10/20. Trên cùng tập raw được đánh giá, median cosine V4 của nhóm genuine cùng phiên/khác phiên là **0,795/0,251**, còn impostor cùng phiên/khác phiên **0,529/0,400**. Các trung vị độ lặp tính theo nhóm người–phiên, khác mẫu số với thống kê cặp gallery bên dưới.

| Điểm cuối khác phiên | Genuine q10 / q50 / q90 | Impostor q10 / q50 / q90 |
| --- | ---: | ---: |
| V3 cosine | 0,424 / 0,465 / 0,507 | 0,190 / 0,473 / 0,800 |
| V4 cosine hợp nhất | −0,220 / −0,174 / −0,128 | −0,111 / 0,332 / 0,642 |
| Features36 Euclid âm | −7,066 / −6,232 / −5,399 | −9,890 / −6,420 / −4,353 |

Guard hạn chế hiệu chỉnh ở khoảng **25,2%** cặp kênh–trial V3 và **20,1%** ở nhánh lọc V4. Smoothing và Guard thay đổi ít thứ hạng trong dữ liệu này. AUC raw khác phiên cao hơn nhiều bước xử lý, nhưng raw đạt **0/39** Top-1 ở nhóm hiệu chuẩn và chứa mức nền tuyệt đối theo phiên. Giữ raw và trừ nền đơn giản làm đối chứng trên dữ liệu giữ riêng trước khi xem xét thay front.

Ở bước chia std, số lượt chạm sàn trên A0/A1/A2/A3/BME/RH lần lượt là **65/37/94/12/0/81 trên 125 lượt**. Sàn theo kênh giữ mẫu số dương và tạo thay đổi hệ số tương đối giữa các kênh. Kết quả chưa cho phép quy mức giảm AUC về một kênh riêng. Phép đối chứng tiếp theo nên khóa cùng anchor và metric, rồi so chia std theo trial với scale cố định từ archive trên dữ liệu giữ riêng.

### 13.3 Amplitude12 và giả thuyết gain chung

Với mỗi kênh, lấy median đầu và cuối exposure sau trừ median30, giữ dấu và chuyển BME sang log. Chia 12 tọa độ cho scale IQR fit từ archive có sàn theo đơn vị. Với vector query \(a\) và reference \(b\), thử giả thuyết \(a \approx g b\) bằng \(g=\max(0,a^\top b/\lVert b\rVert^2)\) và residual \(\lVert a-gb\rVert/\lVert a\rVert\). Audit cũng lưu số tọa độ đảo dấu khi cả hai biên độ qua sàn và L1 giữa tỷ phần độ lớn của các tọa độ. Residual gần 1 nghĩa là một hệ số nhân dương chung giải thích rất ít sai khác.

| Cohort | Cặp UUID | Median tỷ lệ norm query/ref | Median residual sau fit gain | Median tọa độ đảo dấu qua sàn |
| --- | ---: | ---: | ---: | ---: |
| Demo genuine cùng phiên | 4 | 0,674 | 0,623 | 1,5 |
| Demo impostor cùng phiên | 8 | 0,577 | 0,863 | 1,5 |
| Huy hồi cứu với ba reference | 21 | 0,534 | 0,640 | 2 |
| Genuine khác phiên | 2 | 4,231 | 0,999 | 5 |
| Impostor khác phiên | 64 | 1,539 | 0,943 | 4 |

Hai lượt Tài so với `711de148` cho tỷ lệ norm đầu/cuối **5,50/3,59** và **5,18/3,36**. BME log-response chuyển từ dương ở cả hai cửa sổ đăng ký sang âm ở hai cửa sổ truy vấn. A3 đầu exposure đổi từ khoảng **−1,31 mV** lên **+22 mV** ở hai lượt. Một gain dương chung không giải thích được các đảo dấu này. Residual của Huy cũng chồng lấn với nhóm quen cùng phiên. **Chưa có căn cứ để thử Relative Response Pattern làm metric nhận diện**. Nồng độ, vị trí lấy mẫu, khí tồn dư, điều kiện môi trường và đáp ứng cảm biến đều là giả thuyết cần đối chứng.

### 13.4 Rà firmware, state machine, ứng dụng và logger

| Hạng mục | Bằng chứng từ code và raw | Cách xử lý |
| --- | --- | --- |
| **Warm-up và preflight** | Host gửi BEGIN sau khi log preflight đã sync, firmware bật bơm 80% và vào MONITOR. START được phép từ MONITOR. Host ghi cảnh báo quality khác STABLE sau khi START đã được nhận. Trên 29 phiên, từ frame MONITOR đầu ở PWM 80 đến frame baseline đầu có min/median/max **204/1.026/2.145 s**. Log toàn phiên có **171** sự kiện bắt đầu khi quality chưa báo STABLE, gồm cả UNCONFIGURED và các lượt ngoài benchmark. | **Phần mềm:** gắn quality và lý do tại thời điểm gửi START vào metadata từng trial, phân biệt UNCONFIGURED với WARN do tín hiệu. **Thiết bị thật:** xác minh tiêu chí warm-up bằng blank cùng đường khí qua nhiều lần boot. [Host](robonose_s3/hardware.py#L233) · [Engine](firmware/RoboNose_Dataset_S3/trial_engine.cpp#L109) |
| **Mốc nền và thời điểm đặt mẫu** | 125/125 lượt đủ 60 điểm baseline và 120 exposure. WAIT_EXPOSURE từ **17,516 đến 527,335 s**, median **114,781 s**. Baseline, WAIT_EXPOSURE và exposure đều có đường khí lệnh SAMPLE ở 80%. Chênh pre30 và baseline30 có median tuyệt đối **8,53 mV ở A3**, **0,0152 ở log BME**, **0,337 điểm %RH**. | **Phần mềm:** xuất cả hai mốc nền và khoảng chờ vào provenance, ghi marker đặt mẫu và thời gian marker–EXPOSE, đồng bộ quy tắc giữa web và benchmark. **Thiết bị thật:** đo thời điểm khí thực tới chamber. Route lệnh không xác nhận mẫu đã tới cảm biến. [Chuyển pha](firmware/RoboNose_Dataset_S3/trial_engine.cpp#L143) · [Loader web](robonose_s3/rescnn64.py#L144) |
| **Scan sát biên pha** | Firmware gắn context lúc lập scan và đánh dấu straddled nếu epoch đã đổi lúc phát kết quả. Raw có **22 frame baseline**, **14 exposure**, **24 recovery** được đánh dấu. Đối chiếu segment và biên hiệu dụng cho **21/7.500** scan baseline và **14/15.000** scan exposure kết thúc muộn hơn biên (>1 ms). Loader web cảnh báo cho exposure straddled rồi vẫn tạo tensor. Front benchmark không lọc cờ này. | **Phần mềm:** dùng timestamp từng cảm biến và biên MCU để tạo validity nhất quán, giữ raw và chạy ablation theo cờ với coverage báo rõ trước khi đổi contract 60/120. Một scan kết thúc muộn chưa chứng minh mọi kênh đều được đọc ở pha sau. [Firmware sample](firmware/RoboNose_Dataset_S3/runtime.cpp#L124) · [Front benchmark](scripts/benchmark_baseline_v5.py#L28) |
| **Recovery và khí tồn dư** | WAIT_RECOVERY dùng SAMPLE tới lệnh RECOVER. Median **6,832 s**, p90 **40,168 s**, max **208,073 s**. Recovery có **95 lượt 60 điểm**, **17 lượt 3 điểm**, **12 lượt 5 điểm**, **1 lượt 30 điểm**. Thời lượng theo event tương ứng với số điểm. Không có bằng chứng logger cắt đuôi 30 lượt ngắn này. COMPLETE là trạng thái quy trình. | **Phần mềm:** lưu profile thời lượng và khoảng chờ trong manifest, phân nhóm recovery và xuất residual cuối pha. **Thiết bị thật:** dùng blank sau recovery để kiểm tra trở về nền. Kho hiện không có blank hoặc mẫu chuẩn được gắn nhãn. [Engine](firmware/RoboNose_Dataset_S3/trial_engine.cpp#L146) · [Host interval](robonose_s3/hardware.py#L145) |
| **Bơm và đường khí** | Các pha đã quan sát ghi PWM 80% và route lệnh nhất quán. Firmware xuất `HARDWARE;COMMAND_STATE_ONLY`. Mọi lượt thuộc profile `s3_bringup_300_100_t2h2p4.v1`. Dữ liệu không có đo lưu lượng hay hồi tiếp vị trí van. | **Thiết bị thật:** kiểm tra lưu lượng thực, trễ chuyển route và độ lặp. Không suy lưu lượng hoặc độ sạch đường ống từ PWM hoặc GPIO. [Output](firmware/RoboNose_Dataset_S3/output_hardware.cpp#L20) · [Telemetry](firmware/RoboNose_Dataset_S3/runtime.cpp#L124) |
| **Độ bền export** | Host chờ `barrier_seq` rồi yêu cầu finalize. Writer công bố `export_finalized=true` trước khi flush/fsync/close CSV. Nếu mất điện giữa hai thao tác, metadata có thể đi trước raw bền vững. Loader web kiểm COMPLETE và đủ số điểm nhưng không kiểm cờ finalize trong `prepare_trial`. Không phát hiện thiếu baseline/exposure ở 125 lượt đã chọn. | **Phần mềm:** ghi cờ finalized sau fsync và đóng raw, kiểm cờ ở inference với adapter cho dữ liệu cũ, đối chiếu seq/hash khi có session export. Test mô phỏng lỗi trước khi sửa recorder. [Barrier](robonose_s3/hardware.py#L224) · [Recorder](robonose_s3/recorder.py#L147) · [Loader](robonose_s3/rescnn64.py#L117) |

### 13.5 Ưu tiên và tái lập

1. Khóa tên front và nguồn artifact khi báo kết quả. Đưa raw, trừ nền đơn giản và F36 trước/sau scaler vào đối chứng trên phiên giữ riêng. Kiểm soát mức nền theo phiên trước khi diễn giải lợi thế của raw.
2. Cập nhật provenance QC, dấu đặt mẫu và thứ tự finalize trước khi thu vòng mới. Chấm riêng tác động của frame sát biên sau khi thống nhất quy tắc với loader. Vòng audit chưa sửa app, firmware hoặc logic điều khiển tải.
3. Làm pilot một lượt query trên gallery 3 × 1, với blank/control và quy trình warm-up/recovery nhất quán. Chỉ quay lại hiệu chuẩn open-set sau khi biểu diễn cho separation, AUC và Top-1 tốt hơn trên tập giữ riêng có nhiều người và phiên.

```powershell
$env:OPENBLAS_NUM_THREADS = '1'
$env:OMP_NUM_THREADS = '1'
$env:MKL_NUM_THREADS = '1'
& 'D:/PBL6/.venv/Scripts/python.exe' -B -m scripts.audit_one_shot_signal_pipeline
```

**40 công đoạn × 4 cohort trên 125 raw trial, 26 kiểm thử liên quan đã qua.** [Code audit](scripts/audit_one_shot_signal_pipeline.py) · [Bảng công đoạn](runtime/ensemble/one_shot_open_set/signal_pipeline_audit/stage_metrics.csv) · [Trace từng cặp](runtime/ensemble/one_shot_open_set/signal_pipeline_audit/pair_traces.json) · [Độ lặp](runtime/ensemble/one_shot_open_set/signal_pipeline_audit/repeatability.json) · [Kiểm tra gain chung](runtime/ensemble/one_shot_open_set/signal_pipeline_audit/gain_diagnostics.json) · [Audit thu dữ liệu](runtime/ensemble/one_shot_open_set/signal_pipeline_audit/acquisition.json)
