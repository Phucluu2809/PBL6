# RoboNose — Kiến trúc cải tiến Adaptive Candidate Rescue

## 1. Ý tưởng và lý do thay đổi

RoboNose hiện có năm selector (Gallery Z + BME, Fixed Z + BME, V3, V4, Features36). Selector làm nhiệm vụ xếp hạng người trong gallery; verifier quyết định có đủ bằng chứng để xác nhận danh tính hay không. Phần cần cải tiến là mối quan hệ giữa hai tầng này: verifier chỉ kiểm tra tên được selector đề cử nên không sửa được trường hợp selector đã chọn sai người. Mặt khác, thử lần lượt nhiều người cho đến khi có người pass dễ làm tăng lỗi gán tên người lạ.

Hướng đề xuất là **V4 Primary Verification + Adaptive Candidate Rescue**: giữ V4 làm luồng chính, chỉ khi luồng chính không xác nhận được mới xem xét một ứng viên thay thế có căn cứ rõ ràng. BME-guided Rescue là cơ chế ưu tiên; đánh giá chênh lệch bằng chứng giữa ứng viên cũ và mới là hướng mở rộng tiếp theo. Đây là thiết kế đề xuất, không phải kiến trúc đã được kiểm chứng hoàn chỉnh.

### Căn cứ thực nghiệm

Các số dưới đây lấy từ [ROBONOSE_CROSS_SESSION_IMPROVEMENT_TASK.md](ROBONOSE_CROSS_SESSION_IMPROVEMENT_TASK.md), mục 11–13, cùng các báo cáo open-set trước. Ký hiệu `a · b · c` lần lượt là số quen đúng · lạ bị gán tên · quen sai tên trên 11 cặp khác phiên, tại target calibration 25%.

| Kiến trúc đã chạy | Gallery gốc | Nhận xét |
|---|---:|---|
| V4 + capped + margin (B0) | 3 · 0 · 0 | Đối chứng chính |
| Fixed Z + BME + Radius + Margin | 4 · 1 · 0 | Có thêm một lượt đúng nhưng lọt người lạ |
| Fixed + Radius + Soft-min β=3 | 3 · 0 · 0 | Không vượt B0 |
| V4 hai ngưỡng + cứu Fixed khi cả ba verifier pass | 4 · 1 · 0 | Mở rescue thiếu điều kiện BME gây lỗi |
| V4 hai ngưỡng + BME đổi identity + ba verifier | 4 · 0 · 0 | Ứng viên nghiên cứu mạnh nhất trên gallery gốc |
| Gallery Z + logistic + lọc MIDDLE | 3 · 0 · 0 | Mất một lượt đúng của Radius |
| Fixed + logistic + PCA + lọc MIDDLE | 1 · 0 · 0 | Không nên ưu tiên |

Với kiến trúc BME tốt nhất, TPIR tăng từ 3/11 lên 4/11; 0/11 người lạ mô phỏng bị gán tên. Vòng này cứu Tài `711de148` nhưng lợi ích chưa xuất hiện khi gallery thu gọn. Hai fold 2/12 và 3/12 dùng fallback B0. Quy tắc được hình thành sau khi quan sát ca Tài, vì vậy 4 · 0 · 0 chỉ là kết quả phát triển, chưa phải bằng chứng tổng quát hóa.

Việc đổi std sang MAD làm Top-1 V4 giảm 6/11 xuống 1/11. PCA giảm Top-1 Features36 từ 6/11 xuống 3/11; Triplet đường chéo trước đó còn 2/11. Do đó thiết kế này giữ front C0, checkpoint, scaler và các phép đối sánh đã có; không thêm một mạng mới hoặc thay tiền xử lý ở vòng đầu.

## 2. Kiến trúc tổng thể

```mermaid
flowchart TD
    Q[Raw trial 6 kênh] --> QC{QC và artifact hợp lệ?}
    QC -->|Không| I[Không trả tên: INVALID hoặc UNCALIBRATED]
    QC -->|Có| P[Tiền xử lý C0 đóng băng]
    P --> E[V3 64D / V4 192D / Features36]
    G[Gallery đăng ký hợp lệ] --> S[V4 Primary Selector]
    E --> S
    S --> V[Ứng viên V4 + capped và signed margin]
    E --> V
    G --> V
    V --> D{Primary pass?}
    D -->|Có| K[KNOWN_PRIMARY: tên V4]
    D -->|Không| R[Phân tích lý do từ chối quan sát được]
    E --> B[Fixed Z trước và sau BME]
    G --> B
    B --> A[Ứng viên thay thế và BME identity change]
    R --> H{Có ứng viên thay thế đủ điều kiện?}
    A --> H
    H -->|Không| N[NO_NAME hoặc UNCERTAIN]
    H -->|Có| T[Capped + Radius + bỏ A1 trên cùng ứng viên]
    T --> J{Ba verifier và rescue guard pass?}
    J -->|Có| KR[KNOWN_RESCUED: tên thay thế]
    J -->|Không| N
    C[Artifact hiệu chuẩn offline] --> V
    C --> J
```

Sơ đồ trên là **bản lõi không dùng L/H**, cần đối chiếu với bản hai ngưỡng đã chạy. Việc bỏ L/H nhằm tách đóng góp của rescue, không phải tuyên bố bỏ ngưỡng sẽ tốt hơn. Capped + margin vẫn là verifier bắt buộc ở primary; không nhận trực tiếp chỉ vì V4 có Top-1.

Mỗi query chỉ có tối đa một ứng viên thay thế được đưa vào nhánh rescue trong bản chính. Không chạy Top-K tuần tự để tìm bất kỳ ai pass. Khi primary đã xác nhận, rescue không được ghi đè. Nếu primary bị thiếu QC, thiếu artifact, gallery rỗng hoặc không đủ đối thủ để tính margin, không xem đó là cơ hội bỏ qua verifier.

## 3. Phần giữ nguyên và phần sửa

| Thành phần | Giữ nguyên | Thay đổi đề xuất |
|---|---|---|
| Raw và preprocessing | C0 của từng front, 60 baseline / 120 exposure, 6 kênh | Không đổi |
| V3/V4/F36 | Checkpoint, embedding, scaler, feature extraction | Không train lại |
| V4 selector | Quy tắc xếp hạng gốc | Là selector chính |
| Fixed Z + BME | Fixed scaler, trọng số, logic promotion | Xuất cả danh tính trước và sau BME, bằng chứng chưa promote |
| Capped/Radius/bỏ A1 | Công thức và signed margin đã tái lập | Cho phép gọi verifier trên ứng viên thay thế cố định |
| Quyết định | KNOWN / NO_NAME / UNCERTAIN và QC | Thêm route PRIMARY/RESCUE và lý do |
| Hiệu chuẩn | Tách archive, calibration, held-out | Hiệu chuẩn cấp query cho policy kết hợp, có thể tắt rescue |
| Web | Mặc định đang dùng | Chưa thay đổi trong giai đoạn benchmark |

Nơi tích hợp hợp lý là sau khi có bảng điểm theo identity từ selector, trước khi trả kết quả xác nhận. Không sửa encoder hoặc thay cách BME chọn người chỉ để tạo thêm ca cứu. Tên module đề xuất là `candidate_rescue.py`; tên cụ thể phải phù hợp cấu trúc checkout thực tế.

## 4. Hợp đồng dữ liệu và điểm số

Với query `q`, gallery `G`, danh tính `i`, mỗi selector tạo điểm trên các reference hợp lệ rồi gộp về identity theo đúng implementation cũ. Ký hiệu:

```text
p = identity Top-1 của V4
f0 = identity Top-1 của Fixed Z trước BME
f1 = identity Top-1 của Fixed Z + BME sau promotion
g0 = identity Top-1 của Gallery Z + BME (chỉ dùng khi mở R3)
changed_identity = (f0 != f1)
changed_reference = (ref_before != ref_after)
```

`changed_reference` không tương đương `changed_identity`. BME có thể thay reference nhưng vẫn cùng người; bản BME rescue đã thực nghiệm yêu cầu đổi danh tính thực sự. Candidate thay thế `a = f1` phải khác `p`, tồn tại trong gallery và có Top-1 hợp lệ. Không dùng giá trị được cộng nhân tạo sau promote làm độ tin cậy.

Với mỗi verifier `j` trong `{cap, radius, noA1}`, sử dụng điểm gốc đã thống nhất chiều lớn hơn là giống hơn:

```text
S_j(q,i) = score của identity i theo verifier j
M_j(q,i) = S_j(q,i) - max_{k != i} S_j(q,k)
P_j(q,i) = (S_j(q,i) >= t_j) AND (M_j(q,i) >= m_j)
```

Margin là so với **danh tính khác**, không phải reference thứ hai của cùng người. Nếu code hiện có dùng cách tính riêng, adapter phải gọi chính xác hàm cũ để tái lập, không tự thay định nghĩa. Với score khoảng cách, đổi dấu nhất quán trước khi áp dụng công thức trên. Ngưỡng `t_j,m_j` lấy từ artifact hợp lệ của từng fold; không hardcode các số ở tháng 12.

Ba verifier đánh giá cùng một danh tính; mỗi verifier có thể chọn reference riêng theo quy tắc cũ. Không trộn kênh hoặc điểm của các người khác thành mẫu giả. Các verifier dùng thông tin có liên quan nên ba lần pass không phải ba phép xác thực độc lập.

## 5. Luồng chính: V4 + capped + margin

V4 xếp hạng danh tính trên toàn bộ gallery và đưa ra `p`. Primary verifier chấm `p` bằng capped score và signed margin như B0.

```text
Primary(q) = valid(p) AND P_cap(q,p)
```

Nếu pass, bản lõi trả `KNOWN_PRIMARY(p)`. Nếu không pass nhưng dữ liệu và artifact vẫn hợp lệ, mới xem xét rescue. Không xác nhận tên V4 trước rồi sửa tên sau trên giao diện; selector chỉ cung cấp ứng viên nội bộ.

### Phân tích reject

Ở thời điểm inference không biết tên thật, nên không thể trực tiếp phân loại “chọn đúng” hoặc “chọn sai”. Các loại dưới đây dựa trên điểm quan sát được; phân loại đúng/sai chỉ dùng offline.

| Lý do quan sát | Ý nghĩa có thể có | Xử lý trong kiến trúc |
|---|---|---|
| QC/compatibility/margin unavailable | Không đủ dữ liệu để xác minh | Không rescue, đo lại hoặc uncalibrated |
| Absolute fail, margin pass | Ứng viên nổi trội tương đối nhưng khớp yếu | Không nới absolute tùy ý; đo lại nếu cần |
| Absolute pass, margin fail | Ứng viên khớp nhưng thua hoặc sát đối thủ | Kiểm tra ứng viên thay thế nếu có guard hợp lệ |
| Absolute fail, margin fail | Bằng chứng yếu hoặc ứng viên sai | Chỉ rescue nếu người thay thế tự đạt đủ cả ba verifier |
| V4 và capped khác identity Top-1 | Mâu thuẫn xếp hạng | Dấu hiệu chẩn đoán, không tự xác nhận capped Top-1 |

Offline ghi bốn nhóm của mỗi selector: chọn đúng + pass; chọn đúng + reject; chọn sai + reject; chọn sai + pass. Thêm oracle dùng danh tính thật nhưng giữ nguyên verifier/ngưỡng để đo phần lỗi do ranking. Không dùng oracle trong inference.

## 6. R1 — BME-guided Candidate Rescue

R1 là bản lõi dựa vào quy tắc đã có, nhưng **không dùng hai ngưỡng**. Bản có L/H của mục 12 đạt 4 · 0 · 0; R1 chưa được chạy riêng trong báo cáo.

```mermaid
flowchart TD
    V[V4 capped không pass] --> F[Fixed Z trước BME: f0]
    F --> B[Fixed Z + BME: f1]
    B --> C{f1 khác f0 và khác V4?}
    C -->|Không| X[Không cứu]
    C -->|Có| A[Chấm f1 bằng ba verifier]
    A --> J{Capped AND Radius AND bỏ A1 pass?}
    J -->|Có| K[KNOWN_RESCUED f1]
    J -->|Không| X
```

Quy tắc:

```text
Eligible_R1 = primary_rejected AND valid_alternative
              AND changed_identity AND (f1 != p)
Rescue_R1 = Eligible_R1 AND P_cap(q,f1)
            AND P_radius(q,f1) AND P_noA1(q,f1)
```

Bản đối chiếu giữ ngưỡng verifier cũ theo fold và chạy riêng R1. Nếu cần thêm ngưỡng rescue đặc thù, đó là cấu hình mới, không gộp với R1. Các ca không đủ dữ liệu trả NO_NAME/UNCERTAIN.

### Ví dụ thực nghiệm giải thích lựa chọn

- Tài `711de148`: V4 đề cử Tuấn, Fixed trước BME cũng là Tuấn, sau BME đổi sang Tài. Capped, Radius và bỏ A1 có signed margin lần lượt +0,6354; +0,0882; +1,1117 và cả ba pass trong policy hai ngưỡng đã chạy. Do V4 không đồng thuận capped, lượt này vào MIDDLE rồi được rescue.
- Toàn `6eb8bd81` khi bỏ Toàn khỏi gallery: Fixed trước và sau BME đều đề cử Tuấn; ba verifier vẫn pass Tuấn. Điều kiện đổi identity chặn nhánh rescue. Khi có Toàn trong gallery, lượt quen cùng UUID được V4 xác nhận.

Hai UUID chỉ là ví dụ phân tích. Không xây logic dựa vào tên/UUID, không chọn ngưỡng để vừa khít hai ví dụ này.

## 7. R2 — Evidence-based BME Rescue

Điểm yếu của R1 là dấu đổi danh tính chỉ có hai giá trị và phụ thuộc gallery. R2 vẫn giữ điều kiện BME đổi identity, nhưng mô tả rõ *ứng viên thay thế tốt hơn ở đâu, tốt hơn bao nhiêu*. Không dùng delta thay cho yêu cầu khớp tuyệt đối.

### 7.1. Bằng chứng cần giữ riêng

| Nhóm | Dữ liệu |
|---|---|
| BME | f0, f1, reference trước/sau, promotion reason, nhánh near-exposure, mức thay đổi raw rank/margin nếu có |
| Primary | p, S_cap(p), M_cap(p), absolute_pass, margin_pass |
| Alternative | S_cap(f1), M_cap(f1), S_radius(f1), M_radius(f1), S_noA1(f1), M_noA1(f1) |
| So sánh | Chênh điểm từng verifier giữa f1 và p; giữa f1 và f0 |
| Reliability | QC, BME valid, số reference/phiên, fallback radius, tie hoặc missing |

Nếu code BME không có một điểm similarity/margin BME độc lập thì không tự đặt ra một thang điểm mới. Có thể xuất bằng chứng thực tế của promotion: raw near-CNN score, F36 score, kết quả bỏ BME, các ứng viên/rank trước và sau. Tên trường phải tương ứng đúng với logic thực tế, không coi mức boost nhân tạo là bằng chứng nhận diện.

### 7.2. Độ cải thiện ứng viên

```text
Delta_primary_j = S_j(q,a) - S_j(q,p)
Delta_fixed_j   = S_j(q,a) - S_j(q,f0)
```

Hai đối thủ `p` và `f0` có thể khác nhau; lưu riêng. Khi `p == f0`, hai vector delta trùng nhau, không đếm như hai bằng chứng độc lập.

Chuẩn hóa theo scale robust từ archive/inner fit, không chuẩn hóa theo held-out query:

```text
h_abs_j(a) = (S_j(q,a) - t_j) / scale_abs_j
h_mar_j(a) = (M_j(q,a) - m_j) / scale_margin_j
u_j(a)     = min(h_abs_j(a), h_mar_j(a))
DeltaZ_j   = Delta_primary_j / scale_delta_j
R_base     = min(u_cap(a), u_radius(a), u_noA1(a))
D          = median(DeltaZ_cap, DeltaZ_radius, DeltaZ_noA1)
```

Mọi scale phải dương, hữu hạn, có sàn và fit ngoài test. `R_base >= 0` tương đương ba verifier pass nếu dùng đúng quy tắc biên. `D` chỉ là chỉ số mức cải thiện tương đối, không phải xác suất.

**Lưu ý về tính dư thừa:** nếu cả ba signed margin đã dương, ứng viên mới đã vượt tất cả danh tính khác theo cả ba verifier, nên delta dương đối với ứng viên cũ có thể là hệ quả tất yếu. Không chỉ thêm điều kiện `Delta > 0` rồi gọi là cải tiến. Audit tương quan, phân bố và giá trị tăng thêm của độ lớn delta trước khi dùng. Nếu không có bằng chứng bổ sung, giữ R1.

### 7.3. Hai cấu hình thử đơn giản

```text
R2a = R1 AND (R_base >= tau_rescue)
R2b = R1 AND (D >= tau_delta)
```

R2a yêu cầu ứng viên thay thế vượt ngưỡng cũ với một khoảng an toàn chung; R2b kiểm tra mức cải thiện đủ lớn. Chỉ thử một ngưỡng bổ sung mỗi lần, fit/calibrate ngoài test. Không quét đồng thời nhiều delta, nhiều trọng số và nhiều ngưỡng trên số lượt ít.

Vì R2a/R2b thêm veto vào R1, nếu giữ nguyên primary và ngưỡng cũ, chúng chỉ có thể giữ hoặc loại ca R1 đã cứu, **không thể tự cứu thêm người quen**. Giá trị của R2 là kiểm tra độ an toàn của rescue và tạo căn cứ để cân nhắc mở rộng R3 hoặc hiệu chuẩn rescue riêng. Nếu R1 không phát sinh false accept trên tập khảo sát, không tuyên bố R2 tốt hơn chỉ vì vẫn 0 lỗi; cần tập độc lập và báo coverage.

## 8. R3 — Cross-selector Rescue có điều kiện

R3 mở rộng khả năng đề cử một ứng viên thay thế khi BME không đổi danh tính, bởi Fixed hoặc Gallery Z có thể tìm được người đúng mà V4 bỏ sót. Đây là biến thể rủi ro cao hơn, không phải mặc định. Báo cáo đã cho thấy bỏ guard BME trong policy trước làm kết quả từ 4 · 0 · 0 thành 4 · 1 · 0.

```mermaid
flowchart TD
    A[Primary reject hợp lệ] --> B{R1 có đủ điều kiện?}
    B -->|Có| C[Chỉ xét f1 bằng R1 hoặc R2]
    B -->|Không| D[Fixed Z + BME và Gallery Z + BME]
    D --> E{Hai selector cùng một identity khác V4?}
    E -->|Không| X[NO_NAME]
    E -->|Có| F[Một candidate thay thế duy nhất]
    F --> G[Ba verifier + điều kiện rescue riêng]
    G -->|Pass| K[KNOWN_RESCUED]
    G -->|Fail| X
    C -->|Pass| K
    C -->|Fail| X
```

Bản đầu chỉ xét trường hợp Fixed sau BME và Gallery sau BME đồng thuận một danh tính khác V4 khi R1 không đủ điều kiện. Không chuyển sang Gallery để thử thêm sau khi R1 đã xét một người và fail. Hai selector cùng dùng các biểu diễn liên quan nên sự đồng thuận không phải bằng chứng độc lập và không đủ để xác nhận.

Ứng viên R3 phải tự pass cả ba verifier; thêm một ngưỡng rescue chung được fit trên cohort R3 đủ điều kiện, nếu có bằng chứng phân biệt. Không tự sử dụng lại ngưỡng R2 cho R3 mà chưa kiểm tra. Nếu calibration không có cả genuine rescue và impostor phù hợp hoặc không tìm được ngưỡng có ích, tắt R3. Đối chiếu trực tiếp ca `6eb8bd81` và `1c4ca369` lạ giả lập để phát hiện lỗi tái xuất hiện, nhưng không điều chỉnh theo UUID.

V3 và Features36 vẫn là nguồn điểm/đối chứng, không mở quyền tự đề cử thêm người trong kiến trúc chính: V3 chỉ đạt Top-1 1/11 ở báo cáo mới; F36 verifier cũ đạt 3 · 4 · 1. Chỉ khi có dữ liệu ngoài fold chứng minh lợi ích mới cân nhắc mở nguồn candidate khác.

## 9. R4 — Adaptive Rescue và model học có điều kiện

Adaptive Rescue là lớp chọn policy theo lý do reject và loại bằng chứng sẵn có, không phải một tầng classifier bắt buộc cho mọi query. R1 là tuyến ưu tiên. R2/R3 chỉ tham gia nếu chứng minh được lợi ích trên dữ liệu ngoài fit và không tăng lỗi gán tên. Trường hợp không có ứng viên đủ căn cứ kết thúc ở NO_NAME/UNCERTAIN; có thể đo lại nếu dữ liệu attempt thật hỗ trợ.

Nếu muốn dùng model học, thay mục tiêu logistic cũ “ứng viên của selector có đúng không?” bằng mục tiêu **“trong những lượt primary đã từ chối và policy đề cử được một ứng viên thay thế, ứng viên này có thực sự là người cần xác nhận không?”**. Model này không có quyền tự tìm người khác.

```mermaid
flowchart LR
    A[Archive: search và primary reject ngoài phiên] --> B[Candidate rescue theo rule cố định]
    B --> C[Vector evidence của p, a và delta]
    C --> D[Logistic L2 nhỏ nếu đủ cohort]
    D --> E[Rescue score chưa phải xác suất thực tế]
    E --> F[Ngưỡng cứu offline theo FPIR toàn policy]
    F --> G[Chỉ chặn hoặc cho phép candidate đã qua guard]
```

Dữ liệu train gồm rescue đúng, rescue sai với known, rescue nhầm ở pseudo-unknown và khi có thì người lạ thật thuộc nhóm development. Sinh các trường hợp bằng chính quá trình search của policy, chỉ dùng các query đủ điều kiện rescue; không trộn tất cả cặp dễ để tăng số lượng giả tạo. Nhãn dương là candidate thay thế bằng true identity còn trong gallery; các candidate khác là âm. Nhãn chỉ dùng offline.

Đầu vào ưu tiên ít biến: `R_base`, delta chuẩn hóa, BME identity change/valid, loại reject và thông tin reference support đã kiểm tra. Chỉ thêm biến nếu inner validation chứng minh có ích; không lặp lại vector rộng của logistic cũ một cách mặc định. Cân bằng người/phiên, chia theo nhóm, fit scaler/model trên archive/inner split, không dùng ngày giữ riêng. Nếu không đủ trường hợp dương/âm theo nhiều người và phiên, không fit. Model output không phải xác suất đã hiệu chuẩn; ngưỡng chọn ở cấp query cuối cùng. Không retrain CNN trong thiết kế này.

## 10. Hai ngưỡng L/H đặt ở đâu?

Bản lõi dùng primary + rescue không L/H để xác định tác dụng thực sự của rescue. Bản đã thực nghiệm có hai ngưỡng vẫn là đối chứng riêng, giữ chính xác route và fallback của mục 12.

Nếu nhánh hai ngưỡng được giữ, dùng điểm capped tốt nhất toàn gallery như bản đã chạy:

```text
g(q) = max_i S_cap(q,i)
LOW:    g < L (nếu LOW được bật)
HIGH:   g >= H và V4 đồng thuận capped + margin guard đã hiệu chuẩn
MIDDLE: các trường hợp còn lại; chạy primary, rồi rescue khi reject
```

LOW dựa trên toàn gallery thay vì điểm của V4 đơn lẻ. Trạng thái không đủ khớp không đồng nghĩa đã xác minh người lạ; ghi riêng known bị đẩy LOW. HIGH cần coverage đủ và đánh giá lỗi trên dữ liệu độc lập; phương án HIGH chỉ dựa vào V4 đã gán nhầm 2/7 lượt Huy ngoài gallery trong báo cáo, nên không bỏ guard. Điều kiện margin dương của HIGH lịch sử không tự tương đương toàn bộ verifier B0; nếu yêu cầu thêm B0 pass thì phải đánh giá như biến thể mới. H và L được hiệu chuẩn riêng cho version gallery; không lấy số −3,8613 hoặc −9,2161 làm ngưỡng vận hành.

```mermaid
flowchart TD
    A[QC + C0 + điểm capped toàn gallery] --> G{Routing L/H đã hiệu chuẩn?}
    G -->|LOW| U[NO_MATCH / không tên]
    G -->|HIGH và guard pass| K[KNOWN_PRIMARY]
    G -->|MIDDLE hoặc HIGH không đạt guard| V[V4 capped + margin]
    V -->|Pass| K
    V -->|Reject hợp lệ| R[Candidate Rescue]
    R -->|Pass| B[KNOWN_RESCUED]
    R -->|Fail| N[UNCERTAIN]
```

Nếu không đủ căn cứ để bật L/H, dùng bản lõi hoặc B0 theo cấu hình fallback đã khóa; không thay fallback sau khi nhìn test. Một policy có HIGH tắt không chứng minh HIGH an toàn; báo N/A khi không có lượt đi vào.

## 11. Pseudocode cho kiến trúc lõi

```python
def recognize(query, gallery, artifact):
    if not qc_ok(query):
        return no_name('INVALID')
    if not gallery:
        return no_name('EMPTY_GALLERY')
    if not compatible_and_calibrated(artifact, gallery):
        return no_name('UNCALIBRATED')

    # C0, score adapter và các selector dùng implementation hiện hành.
    ev = build_evidence(query, gallery, artifact)
    p = ev.v4_identity
    if not ev.primary_evidence_valid(p):
        return no_name('UNCERTAIN')
    if ev.cap_pass(p):
        return known(p, route='PRIMARY')

    if not artifact.rescue_enabled:
        return no_name('UNCERTAIN', reason='RESCUE_DISABLED')

    f0, f1 = ev.fixed_before_bme, ev.fixed_after_bme
    a = None
    mode = None
    if ev.valid_bme_promotion and f0 != f1 and f1 != p:
        a, mode = f1, 'BME'
    elif artifact.cross_selector_enabled:
        g0 = ev.gallery_after_bme
        if ev.valid_identity(f1) and f1 == g0 and f1 != p:
            a, mode = f1, 'CROSS_SELECTOR'

    if a is None or not ev.all_verifier_evidence_valid(a):
        return no_name('UNCERTAIN', reason='NO_ELIGIBLE_ALTERNATIVE')
    if not (ev.cap_pass(a) and ev.radius_pass(a) and ev.noa1_pass(a)):
        return no_name('UNCERTAIN', reason='ALTERNATIVE_VERIFY_FAIL')
    if not rescue_guard_pass(ev, p, a, mode, artifact):
        return no_name('UNCERTAIN', reason='RESCUE_GUARD_FAIL')
    return known(a, route='RESCUE', rescue_mode=mode)
```

Pseudocode mô tả contract, không phải mã nguồn đã chạy. Ở R1, `rescue_guard_pass` chỉ kiểm tra điều kiện BME và tính hợp lệ đã nêu; ở R2/R3 có ngưỡng riêng đã hiệu chuẩn. Không coi thiếu bằng chứng là pass. Nếu điểm BME không hợp lệ thì không dùng R1; R3 chỉ có thể chạy với policy riêng hợp lệ. Không thêm vòng lặp trên candidate.

## 12. Cách hiệu chuẩn và đánh giá đóng góp thật sự

```mermaid
flowchart TD
    F[Archive tháng 11 và inner split] --> A[Fit scale / chọn variant nếu đủ dữ liệu]
    C[Ngày calibration còn lại] --> B[Search known và remove-identity unknown]
    A --> B
    B --> P[Tính primary và điều kiện rescue cho từng query]
    P --> H[Chọn ngưỡng rescue theo quyết định cuối]
    H --> Z[Khóa policy, ngưỡng và fallback]
    T[Ngày giữ riêng] --> E[Chấm toàn policy]
    Z --> E
    E --> M[TPIR, FPIR, wrong name, route và rescue coverage]
```

Giữ nguyên 11 query khác phiên (7/2/2/0 theo ngày 1–4/12), mỗi query có known và pseudo-unknown bằng cách loại toàn bộ reference của người thật và chạy lại tất cả selector/score phụ thuộc gallery. Chấm riêng 4 cặp cùng phiên ngày 4/12, 7 lượt Huy ngoài gallery. Không gọi nhóm Huy là bảy người lạ độc lập. Loại trùng UUID/raw hash và kiểm soát ngày/phiên theo protocol cũ. Archive fit, calibration và held-out test không lẫn query; gallery enrollment hợp lệ không được dùng ngầm để fit toàn cục.

Bản R1 giữ ngưỡng B0 và ba verifier cũ để đo đúng tác dụng của routing. Với R2/R3 chọn ngưỡng trên calibration theo **số tên thực sự được gán ở cuối pipeline**, không tối ưu riêng độ chính xác của rescue classifier. Target 0/10/25/50% là mốc nghiên cứu, không phải tiêu chuẩn production. Yêu cầu 0 quen sai tên trên calibration và ưu tiên giảm false accept; tối đa số quen đúng trong số cấu hình khả thi. Khi hòa chọn ít tên sai hơn và policy đơn giản hơn theo quy tắc xác định trước. Nếu rescue không có mẫu hỗ trợ hoặc không đạt ràng buộc, tắt rescue. Báo cả lỗi của fallback.

Primary cố định có đặc tính: rescue chỉ bổ sung các lượt đã bị primary từ chối. Vì vậy nó không thể tự chặn lỗi false accept có sẵn của B0. Cụ thể trong gallery 4 người × 2 mẫu, B0 gán `1c4ca369` lạ giả lập thành Châu; nhánh rescue sau reject không sửa được lỗi này. Muốn xử lý lỗi primary cần kiểm tra primary policy riêng hoặc thêm lượt đo mới với calibration riêng, không gộp với thí nghiệm cải thiện rescue.

## 13. Các cấu hình so sánh và trình tự triển khai hợp lý

Đây là lộ trình đánh giá kiến trúc, không phải danh sách yêu cầu thực hiện tất cả biến thể cùng lúc.

| Cấu hình | Mô tả | Ý nghĩa |
|---|---|---|
| B0 | V4 + capped + margin | Đối chứng 3 · 0 · 0 |
| B1 | V4 + L/H + BME rescue bản mục 12 | Tái lập 4 · 0 · 0 |
| R1 | V4 primary + BME rescue không L/H | Tách hiệu quả rescue khỏi routing |
| R2a | R1 + rescue slack chung | Độ an toàn của ba verifier |
| R2b | R1 + độ cải thiện ứng viên | Giá trị tăng thêm của delta |
| R3 | Mở một alternative Fixed/Gallery khi R1 không eligible | Có thể tăng coverage, cần kiểm tra lỗi mới |
| R4 | Routing thích nghi hoặc learned rescue gate | Chỉ khi cohort và kết quả đủ căn cứ |

Trước tiên tái lập B0/B1 đến từng UUID và kiểm tra R1. Nếu R1 giữ được lợi ích của B1, ưu tiên bản đơn giản khi kết quả các nhóm khác không xấu hơn; nếu không, xem khác biệt do HIGH, LOW, fallback hay candidate. Sau đó audit toàn bộ ca BME đổi identity (known đúng/sai và unknown) trên archive, calibration và held-out tách biệt. R2 có ý nghĩa khi delta/slack có thêm khả năng phân biệt; R3 chỉ mở khi có bằng chứng selector bổ trợ ngoài guard BME. Không chọn tổ hợp theo số đúng cao nhất trên 11 lượt đã dùng nhiều vòng.

### Chỉ số theo từng nhánh

```text
TPIR = known_correct / N_known
FPIR = unknown_assigned_name / N_unknown
known_wrong_rate = known_wrong_name / N_known
FNIR = 1 - TPIR
rescue_gain = số known baseline reject nhưng policy mới xác nhận đúng
rescue_false = số unknown baseline reject nhưng rescue gán tên
```

Ghi thêm số lượt primary reject, BME đổi reference/identity, alternative eligible, đúng candidate trong tập eligible, số qua từng verifier, số pass rescue, số known sai tên do rescue, số baseline đúng bị mất nếu thay routing, số LOW nhầm known, tỷ lệ fallback, coverage và thời gian thật nếu đo. Báo cả mẫu số theo route; 0 lượt vào route không phải bằng chứng 0% lỗi.

## 14. Độ ổn định gallery và dữ liệu mới

| Gallery đã chạy | V4 B0 | BME Rescue có L/H |
|---|---:|---:|
| Gốc | 3 · 0 · 0 | 4 · 0 · 0 |
| Tối đa 2 reference/người | 2 · 0 · 0 | 2 · 0 · 0 |
| Tối đa 4 người × 2 reference | 3 · 1 · 0 | 3 · 1 · 0 |

Gallery thay đổi có thể đổi cả `p`, `f0`, `f1`, margin và bán kính theo người. Vì vậy mỗi chế độ phải chạy lại search, fit/calibrate phù hợp và ghi seed/policy chọn reference. Dùng nhiều seed được khóa trước, không chọn gallery tốt nhất sau khi nhìn test; báo cả trường hợp không còn reference đúng người. Khi so đa dạng phiên, giữ số reference mỗi người như nhau.

Dữ liệu mới ưu tiên người quen có nhiều phiên khác ngày, người lạ thật có đồng ý tham gia và các lượt BME đổi danh tính tự nhiên. Nhóm người lạ dùng chọn ngưỡng và nhóm test cuối tách theo identity; kiểm tra train/development và hash raw. Nếu có đo lại, ghi attempt_id, thứ tự, recovery và đánh giá theo attempt, không giả lập các cặp độc lập từ trial tùy ý. Không tự thêm mẫu vừa xác nhận vào gallery.

Mục tiêu khảo sát có thể hướng tới ≥5 · 0 · 0 trên cohort cũ, nhưng đây không phải tiêu chí đủ để chọn production. Mốc 4 · 0 · 0 hiện tại cũng chỉ là exploratory. 0/11 không chứng minh FPIR thực tế bằng 0. Cần khóa policy trước test độc lập, thống nhất yêu cầu FPIR, TPIR, tỷ lệ abstain/retry và báo độ bất định theo người/phiên. Không dùng nhận diện mùi làm yếu tố xác thực truy cập duy nhất khi chưa được kiểm chứng.

## 15. Tổ chức code và artifact

Các đường dẫn đã có theo báo cáo:

- `scripts/benchmark_cross_session_two_thresholds.py`
- `tests/test_cross_session_two_thresholds.py`
- `scripts/benchmark_cross_session_learned_verifier.py`
- `runtime/ensemble/cross_session_next/two_threshold_results.json`
- `runtime/ensemble/cross_session_next/learned_verifier_results.json`

Tái sử dụng loader, selector, score adapter và verifier từ các benchmark trên. Có thể tách adapter chung để nhận identity chỉ định mà không tự chạy lại chọn người. Không viết lại toàn bộ pipeline. Các tên file sau là gợi ý tổ chức mới, chưa có trong checkout được xác minh:

```text
scripts/benchmark_adaptive_candidate_rescue.py
tests/test_adaptive_candidate_rescue.py
runtime/ensemble/candidate_rescue_next/
    manifest.json
    rescue_results.json
    rescue_results.csv
    rescue_diagnostics.json
    rescue_cohort.csv
    calibration.json
```

Trace nên có: UUID, protocol, fold, gallery hash, reference/session IDs, QC, p/f0/f1/g0, reference change/identity change, promotion reason, raw score và signed margin của p/a/f0, verifier thresholds/pass, delta/slack, guard, route, fallback, final status/name; true identity chỉ offline. Lưu hash checkpoint/scaler và version policy.

Các bất biến cần kiểm thử: primary pass không bị đổi tên; QC fail không rescue; thiếu margin/threshold không accept; BME đổi reference nhưng không đổi identity không đủ điều kiện R1; alternative khác primary; ba verifier cùng chấm một người; không thử người thứ hai sau alternative fail; R2 veto không tạo thêm accept so với R1 giữ ngưỡng; tái lập B0/B1; pseudo-unknown bỏ toàn identity; fallback và lỗi vẫn được đếm; không dùng nhãn thật hoặc UUID đặc biệt trong inference.

## 16. Kiến trúc nên hướng tới

Bản đơn giản nhất có căn cứ hiện tại để nghiên cứu là **V4 + capped + margin → chỉ khi reject hợp lệ mới BME-guided Candidate Rescue → ba verifier xác nhận cùng ứng viên → quyết định cuối**. Hai ngưỡng được giữ làm biến thể đối chiếu và chỉ giữ lại nếu chứng minh lợi ích thực. Evidence-based Rescue giúp kiểm tra việc đổi ứng viên có đáng tin hay không; Cross-selector Rescue và model học chỉ mở khi có đủ dữ liệu phù hợp.

Các mục 1–16 mô tả thiết kế và căn cứ trước khi chạy. Mục 17 ghi cấu hình đã triển khai, kết quả, nhánh bị tắt và giới hạn của phép thử.

## 17. Báo cáo triển khai

**R1 không dùng hai ngưỡng vẫn đạt `4 · 0 · 0` trên gallery gốc**, ngang bản B1 có L/H và hơn V4 capped B0 đúng một lượt. Cả hai cứu cùng lượt **Tài `711de148`**. Lợi ích đã quan sát đến từ việc kiểm tra ứng viên thay thế sau khi V4 từ chối. Trong vòng khảo sát này L/H không tạo thêm lượt đúng. R1 là cấu hình đơn giản hơn để khóa và đưa sang kiểm chứng độc lập.

### Kiến trúc thực chạy

```mermaid
flowchart LR
    A[Trial hợp lệ qua front C0] --> B[V4 đề cử p]
    B --> C{Capped + margin của p đạt?}
    C -->|Đạt| P[PRIMARY trả p]
    C -->|Reject hợp lệ| D[Fixed trước và sau BME]
    D --> E{BME đổi danh tính và ứng viên mới khác p?}
    E -->|Có| F[Capped, Radius, bỏ A1 trên một ứng viên]
    F -->|Cả ba đạt| R[RESCUE trả ứng viên Fixed]
    F -->|Có verifier trượt| X[Không trả tên]
    E -->|Không| X
```

- R1 giữ front C0, checkpoint/scaler, selector V4, selector Fixed và ngưỡng verifier đã có của từng fold. Primary luôn có quyền ưu tiên. Khi từ chối hợp lệ, R1 chấm đúng một ứng viên Fixed sau BME. Đổi reference trong cùng một người chưa đủ điều kiện rescue. QC lỗi, thiếu artifact, gallery trống hay thiếu bằng chứng primary đều trả trạng thái tương ứng. Không mở Top-K hoặc thử người thứ hai sau một lần fail.
- R2a dùng `R_base` là minimum slack chuẩn hóa của ba verifier. R2b dùng trung vị delta chuẩn hóa so với ứng viên V4. Fit IQR từng score, margin và delta trên các dự đoán archive giữ riêng ngày/phiên. Fit lại bên archive cho mỗi gallery stress. Bảng trace còn lưu delta so với Fixed trước BME để so sự trùng lặp giữa hai đối thủ. Chỉ quét thêm một ngưỡng ở mỗi ablation và chấm theo kết quả cuối của cả policy.
- R3 ưu tiên R1. Chỉ xét đồng thuận Fixed–Gallery khi R1 chưa chọn alternative. Nếu calibration chưa chứng minh được một ngưỡng có ích, nhánh đồng thuận tắt và hệ thống tiếp tục dùng R1. B0 và B1 được replay riêng để kiểm tra chính xác tác động của việc bỏ L/H.

### Kết quả ngày 1–4/12/2026

Mỗi ô là **quen đúng · lạ bị gán tên · quen sai tên**. Bài khác phiên có 11 cặp quen/lạ giả lập ở gallery gốc, phân bố **7/2/2/0** theo ngày. Nhóm cùng phiên 4/12 có 4 cặp. Bảy lượt Huy ngoài gallery chấm riêng.

| Policy ở target calibration 25% | Khác phiên, gallery gốc | Cùng phiên ngày 4/12 | Huy ngoài gallery bị gán tên | Lượt khác phiên vào rescue / xác nhận |
| --- | ---: | ---: | ---: | ---: |
| B0 V4 + capped + margin | 3 · 0 · 0 | 1 · 0 · 0 | 0/7 | 0/0 |
| B1 hai ngưỡng + BME | **4 · 0 · 0** | 1 · 0 · 0 | 0/7 | 1/1 |
| **R1 BME, không L/H** | **4 · 0 · 0** | **1 · 0 · 0** | **0/7** | **2/1** |
| R2a thêm slack | 3 · 0 · 0 | 1 · 0 · 0 | 0/7 | 2/0, thiếu ngưỡng rescue |
| R2b thêm delta | 3 · 0 · 0 | 1 · 0 · 0 | 0/7 | 2/0, thiếu ngưỡng rescue |
| R3 thêm nhánh Fixed–Gallery | 4 · 0 · 0 | 1 · 0 · 0 | 0/7 | 7/1, lượt xác nhận từ R1 |

R1 giữ `4 · 0 · 0` qua bốn target 0%, 10%, 25% và 50%. TPIR khác phiên **4/11 = 36,4%**, FNIR **7/11 = 63,6%**, FPIR **0/11**. R1 giữ nguyên cả ba lượt quen B0 đã xác nhận. Ở target 0%, B1 đẩy một lượt quen bị từ chối xuống LOW, còn R1 giữ trạng thái chưa chắc. Ở target 25%, R1 chủ động xét thêm `72e8f501` mà B1 bỏ qua do fallback, nhưng vẫn từ chối vì Radius không đạt.

| Selector + verifier ở target 25%, 11 lượt quen | Đề cử đúng, xác nhận | Đề cử đúng, từ chối | Đề cử sai, từ chối | Đề cử sai, xác nhận | Oracle xác nhận đúng |
| --- | ---: | ---: | ---: | ---: | ---: |
| Gallery Z + Radius | 4 | 3 | 4 | 0 | 4 |
| Fixed Z + Radius | 4 | 4 | 3 | 0 | 4 |
| V3 + capped | 0 | 1 | 10 | 0 | 2 |
| V4 + capped | 3 | 3 | 5 | 0 | 5 |
| Features36 + bỏ A1 | 3 | 3 | 4 | 1 | 4 |

Bảng nhóm lỗi là baseline selector từ trace Open-set cùng giao thức. Oracle chỉ chẩn đoán bằng cách chấm tên thật với verifier/ngưỡng cũ. Với V4, oracle cứu tối đa hai trong năm ca đề cử sai. R1 đã cứu một ca trong hai ca đó, còn các ca đúng người nhưng bằng chứng không đạt vẫn chưa có cách xác nhận. [Trace baseline và oracle](runtime/ensemble/open_set_december/next_verification.json)

### Ca cứu được và lý do chưa mở rộng

- **`711de148` — Tài.** V4 đề cử Tuấn và trượt cả capped tuyệt đối lẫn margin. Fixed trước BME cũng chọn Tuấn, sau BME đổi sang Tài. Ba signed margin của Tài lần lượt là **+0,6354**, **+0,0882**, **+1,1117**. R1 xác nhận Tài với slack chuẩn hóa nhỏ nhất **+0,0592** và delta chuẩn hóa trung vị **+0,2709**. Đây là lượt khác phiên duy nhất R1 cứu thêm. Các giá trị slack và delta là số đo chẩn đoán, chưa dùng làm ngưỡng nhận mới.
- **`72e8f501` — Tài.** R1 xét Tài sau BME. Capped và bỏ A1 pass, nhưng Radius margin **−0,0173** trượt, khiến slack nhỏ nhất **−0,0954**. Delta trung vị vẫn **+0,1595**, cho thấy ứng viên mới cải thiện điểm so với tên cũ nhưng chưa đạt mức xác minh tối thiểu.
- **`6eb8bd81` — bản lạ giả lập.** Fixed trước và sau BME đều chọn Tuấn. R1 chặn ở điều kiện đổi danh tính. Ứng viên Fixed và Gallery có thể đồng thuận trong những ca sai, nên R3 cần một ngưỡng riêng. Trong 48 tổ hợp gallery/fold/target, R3 có **42** tổ hợp thiếu đủ hai loại ca sau ba verifier và **6** tổ hợp còn lại không có ngưỡng tăng lượt đúng dưới các ràng buộc. R3 chỉ bổ sung số lượt xét, không xác nhận thêm ca nào ngoài R1.
- **R2a/R2b.** Tất cả **48** tổ hợp thiếu đồng thời positive và negative đã pass ba verifier trong cohort BME. Hai ablation tắt rescue ở các tổ hợp này và quay về kết quả B0. Kết quả thấp hơn R1 phản ánh thiếu cơ sở đặt ngưỡng chứ chưa đo được lợi ích của delta/slack ở ngưỡng hợp lệ.
- **R4 học gate.** Audit archive giữ riêng ngày/phiên có **4 lượt ứng viên thay thế đúng và 22 lượt ứng viên sai** trước bộ ba verifier. Sau bộ ba chỉ còn **1 lượt đúng, 0 lượt sai**, và không có ca R1 đổi danh tính BME đủ điều kiện trong archive nội bộ. Chưa fit model R4 vì cohort đúng với điểm đặt gate thiếu ví dụ âm. Không dùng 11 lượt tháng 12 để bù vào tập train.

### Độ nhạy theo gallery

| Gallery khác phiên, target 25% | B0 | B1 | R1 |
| --- | ---: | ---: | ---: |
| Gốc | 3 · 0 · 0 | 4 · 0 · 0 | **4 · 0 · 0** |
| Tối đa 2 reference, cách lấy cũ | 2 · 0 · 0 | 2 · 0 · 0 | 2 · 0 · 0 |
| Tối đa 4 người × 2 reference, cách lấy cũ | 3 · 1 · 0 | 3 · 1 · 0 | 3 · 1 · 0 |
| Tối đa 2 reference, seed 11 / 29 / 47 | 3 · 0 · 0 / 2 · 0 · 0 / 2 · 1 · 0 | Cùng B0 | Cùng B0 |
| Tối đa 4 người × 2 reference, seed 11 / 29 / 47 | 4 · 3 · 0 / 2 · 2 · 0 / 2 · 0 · 0 | Cùng B0 | Cùng B0 |

Các seed ưu tiên reference khác phiên, sau đó xếp theo hash của seed và UUID. Không dùng kết quả test để chọn seed. Giữ danh tính thật trong gallery của lượt quen khi giới hạn số người. Các ca sai ở gallery thu gọn xuất phát từ primary, gồm `1c4ca369` bản lạ giả lập bị gán Châu trong cấu hình 4 người × 2 mẫu cũ. R1 chỉ hoạt động sau primary reject, nên lỗi primary đã xác nhận cần được đánh giá và xử lý riêng.

### Kiểm thử và bàn giao

Đã tái lập **222 quyết định B0 và 222 quyết định B1**, đối chiếu B0 đến score/margin và B1 đến ngưỡng L/H, ứng viên, route và lý do. Benchmark xuất **432 bản ghi** theo fold, nhóm và policy. **15 unit test liên quan đã qua**, gồm 4 test mới về primary/QC, chỉ một alternative, tập con R2, và loại toàn danh tính trong gallery đánh giá. Chưa triển khai web, chưa đo latency và chưa có test độc lập với người lạ mới.

- [Mã benchmark](scripts/benchmark_adaptive_candidate_rescue.py) · [Kiểm thử](tests/test_adaptive_candidate_rescue.py)
- [Manifest và hash](runtime/ensemble/candidate_rescue_next/manifest.json) · [Kết quả CSV](runtime/ensemble/candidate_rescue_next/rescue_results.csv) · [Kết quả theo fold](runtime/ensemble/candidate_rescue_next/rescue_results.json)
- [Trace từng lượt và gallery](runtime/ensemble/candidate_rescue_next/rescue_diagnostics.json) · [Cohort rescue](runtime/ensemble/candidate_rescue_next/rescue_cohort.csv) · [Hiệu chuẩn và archive scales](runtime/ensemble/candidate_rescue_next/calibration.json)

## 18. Kiểm chứng nới có điều kiện riêng margin Radius

**Bản có hiệu chuẩn giữ `4 · 0 · 0`, bằng R1.** Trace xác nhận **Tài `72e8f501` chỉ trượt margin Radius** trong gallery gốc ở target 25% và 50%. Phép chẩn đoán bỏ riêng điều kiện margin, giữ tất cả các điều kiện khác, cứu được Tài và đạt **`5 · 0 · 0`**. Con số này cho thấy có một lượt còn khả năng cứu, chưa có dữ liệu hiệu chuẩn để biến nó thành chính sách nhận diện.

### Thay đổi đã thử

```mermaid
flowchart LR
    A[V4 capped từ chối hợp lệ] --> B[BME đổi sang danh tính khác]
    B --> C[Capped và bỏ A1 đều đạt với ứng viên mới]
    C --> D{Radius absolute đạt?}
    D -->|Không| X[Không trả tên]
    D -->|Có| E{Margin Radius đạt?}
    E -->|Có| K[Giữ quyết định R1]
    E -->|Không| F{Có dung sai được hiệu chuẩn và đủ bù phần thiếu?}
    F -->|Có| R[Trả ứng viên của BME]
    F -->|Không| X
```

Giữ front C0, V4 primary, ứng viên Fixed sau BME, và toàn bộ ngưỡng verifier R1. Chỉ xét lượt mà R1 đã đi vào nhánh BME, capped và bỏ A1 pass, điểm Radius tuyệt đối pass, còn margin Radius trượt. Phần thiếu là `Δ = ngưỡng margin Radius − margin của ứng viên`. Khi tập calibration có cả người quen đúng ứng viên lẫn ứng viên sai/lạ thuộc cùng nhóm **chỉ trượt margin**, quét các giá trị Δ quan sát được để nhận thêm nhiều lượt quen nhất với **0 tên sai phát sinh**. Chọn dung sai nhỏ nhất giữ được số lượt đúng đó. Nếu thiếu một trong hai nhóm, tiếp tục dùng R1. Không dùng điểm của `72e8f501` để chọn ngưỡng. Phép chẩn đoán bỏ margin chấm riêng, không dùng ngưỡng đã chọn từ test.

### Kiểm tra bảy lượt R1 chưa nhận

| Lượt quen | V4 đề cử | Vị trí lỗi đã xác minh | Có thể cứu bằng nới margin Radius? |
| --- | --- | --- | --- |
| `5ff2a5fd` — Tài, 1/12 | Toàn | V4 trượt cả điểm tuyệt đối và margin. Fixed vẫn đề cử Toàn, BME không đổi tên. | Không |
| `35cef7b6` — Toàn, 1/12 | Huy | V4 trượt cả hai điều kiện. Fixed cũng đề cử Huy. | Không |
| `23a4ca54` — Toàn, 1/12 | Toàn | V4 chọn đúng nhưng capped tuyệt đối và margin đều trượt. Fixed giữ Toàn. | Không |
| `95a43bb9` — Toàn, 1/12 | Dương | V4 trượt cả hai điều kiện. Fixed đề cử Huy và BME không đổi tên. | Không |
| `1c4ca369` — Toàn, 2/12 | Toàn | V4 chọn đúng, margin dương nhưng điểm tuyệt đối trượt. | Không |
| `379c91a7` — Tài, 3/12 | Tài | V4 chọn đúng nhưng capped tuyệt đối và margin đều trượt. Fixed + BME không đổi danh tính. | Không |
| **`72e8f501` — Tài, 3/12** | Huy | BME đổi Huy → Tài. Capped và bỏ A1 pass. Radius có điểm tuyệt đối **−0,3520 ≥ −0,4102**, còn margin **−0,01730 < 0**. | **Có trong phép chẩn đoán** |

Trong bảy lượt này, ba lượt đã chọn đúng nhưng verifier từ chối, ba lượt chọn sai và chưa có ứng viên BME thay thế hợp lệ, một lượt là `72e8f501`. Chẩn đoán oracle capped chấp nhận Tài `72e8f501` khi trực tiếp chấm danh tính thật. Đây cũng là lượt duy nhất trong bảy lượt mà oracle V4 còn chấp nhận.

### Kết quả, hiệu chuẩn và lỗi primary

| Khác phiên, gallery gốc | R1 | Nới có hiệu chuẩn | Bỏ margin Radius có điều kiện, chỉ để chẩn đoán |
| --- | ---: | ---: | ---: |
| Target 0% hoặc 10% | 4 · 0 · 0 | 4 · 0 · 0 | 4 · 0 · 0 |
| Target 25% hoặc 50% | 4 · 0 · 0 | 4 · 0 · 0 | **5 · 0 · 0** |

Trên gallery gốc, **0 lượt calibration** đáp ứng nhóm chỉ trượt margin ở cả bốn fold và cả bốn target. Kiểm tra thêm **94 tình huống** archive tháng 11 theo holdout ngày/phiên cũng cho **0 lượt** đủ điều kiện. Trong **48 tổ hợp gallery × fold × target**, **45** tổ hợp không có lượt nào đủ điều kiện, **3** tổ hợp còn lại chỉ có lượt sai hoặc lượt lạ. Vì thế không kích hoạt dung sai ở tổ hợp nào. Ở nhóm riêng ngày 4/12, cả ba bản vẫn nhận đúng **1/4** lượt quen cùng phiên và gán tên **0/7** lượt Huy ngoài gallery.

| Gallery thu gọn, target 25% | R1 và nới có hiệu chuẩn | Chẩn đoán bỏ margin | Lượt lạ đã bị primary gán tên |
| --- | ---: | ---: | --- |
| Tối đa 2 mẫu/người, cách lấy cũ | 2 · 0 · 0 | 2 · 0 · 0 | — |
| Tối đa 4 người × 2 mẫu, cách lấy cũ | 3 · 1 · 0 | 3 · 1 · 0 | `1c4ca369` → Châu |
| Tối đa 2 mẫu/người, seed 11 | 3 · 0 · 0 | 4 · 0 · 0 | — |
| Tối đa 2 mẫu/người, seed 29 | 2 · 0 · 0 | 2 · 0 · 0 | — |
| Tối đa 2 mẫu/người, seed 47 | 2 · 1 · 0 | 2 · 1 · 0 | `8a08f4ec` → Tuấn |
| Tối đa 4 người × 2 mẫu, seed 11 | 4 · 3 · 0 | 5 · 3 · 0 | `8a08f4ec` → Tuấn, `23a4ca54` → Tuấn, `6eb8bd81` → Anh |
| Tối đa 4 người × 2 mẫu, seed 29 | 2 · 2 · 0 | 2 · 2 · 0 | `5ff2a5fd` → Toàn, `72e8f501` → Huy |
| Tối đa 4 người × 2 mẫu, seed 47 | 2 · 0 · 0 | 2 · 0 · 0 | — |

Hai stress test seed 11 cũng chỉ cứu thêm **cùng lượt `72e8f501`** trong nhóm khác phiên của phép chẩn đoán, với phần thiếu margin lần lượt **0,05072** và **0,03489**, so với **0,01730** của gallery gốc. Cùng một người và raw trial có thể cần dung sai khác khi thay gallery. Toàn bộ **7 lượt lạ bị gán tên** trong nhóm khác phiên của bảng do primary xác nhận trước khi rescue chạy. Đây là số quyết định trên các gallery, có UUID lặp giữa cấu hình. Nhánh nới Radius không thay đổi các lỗi này.

Trong nhóm **Huy ngoài gallery** với tối đa 2 mẫu/người, seed 11, phép chẩn đoán bỏ margin còn gán nhầm `214b8fbb` thành **Châu** qua nhánh BME. Phần thiếu margin của lượt này là **0,07468**. R1 và bản có hiệu chuẩn đều giữ **0/7** lượt Huy bị gán tên ở cấu hình này, còn phép bỏ margin có **1/7**. Đây là một lỗi mới do rescue khi bỏ điều kiện margin, tách khỏi 7 lỗi primary khác phiên nêu trên.

**Kết luận.** Giữ R1 làm cấu hình nghiên cứu. Dừng chỉnh dung sai trên bộ 11 lượt hiện tại. Cần thu thêm người quen và người lạ có dạng chỉ trượt Radius margin, nhiều phiên đăng ký hợp lệ và danh tính lạ độc lập để chọn rồi kiểm chứng dung sai. Lỗi primary khi đổi gallery cần một bài kiểm thử riêng. Không train model mới trong vòng này.

Đã dựng lại feature từ raw bằng pipeline C0, chạy lại search cho các gallery và tái lập **444 quyết định R1** theo UUID, gallery hash, route và trạng thái. Xuất **216 bản ghi** theo fold. **15 bài test liên quan đã qua**, gồm kiểm tra chỉ nới margin, biên dung sai, thiếu nhóm calibration và giữ R1 khi dung sai tắt.

- [Benchmark Conditional Radius](scripts/benchmark_conditional_radius_rescue.py) · [Unit tests](tests/test_conditional_radius_rescue.py)
- [CSV kết quả](runtime/ensemble/candidate_rescue_next/conditional_radius_results.csv) · [JSON theo fold, audit bảy lượt và trace lỗi](runtime/ensemble/candidate_rescue_next/conditional_radius_results.json)

## 19. Kiểm tra V4 primary khi thay mẫu đăng ký

**Kiểm tra độ ổn định khi lần lượt bỏ một reference giảm số lượt lạ bị gán tên từ 7 xuống 6 trong nhóm gallery thu gọn**, giữ nguyên 20 lượt quen đúng. Trên gallery gốc, kết quả giữ `4 · 0 · 0`. Mức giảm đến từ một lượt lạ giả lập ở một gallery. Các nhóm cùng phiên và Huy ngoài gallery giữ nguyên số lỗi. R1 vẫn là cấu hình đối chứng khi kiểm chứng tiếp.

### Điểm nghẽn từ trace

Trong 7 tình huống khác phiên bị gán tên ở nhóm stress, **tất cả đều được V4 primary xác nhận trước khi R1 chạy**. Điểm cosine V4 cao nhất tới danh tính bị gán nhầm nằm trong khoảng **0,4858–0,8096**. Khoảng của các lượt quen được primary xác nhận đúng là **0,4172–0,8198**. Hai khoảng chồng lấn trên bộ thử hiện tại. Với gallery 4 người × 2 mẫu, seed 29, bản lạ giả lập `72e8f501` được gán Huy dù có điểm V4 **0,8096** và signed margin capped **+2,7612**. Trong gallery 4 người × 2 mẫu cách lấy cũ, `1c4ca369` được gán Châu với capped tuyệt đối **−9,8987** và margin **+0,3949**. Một ca nhầm có độ tương đồng cao, ca kia thắng tương đối trong gallery dù điểm tuyệt đối thấp.

### Cấu hình đã chạy

Giữ ngưỡng V4 capped và nhánh BME Rescue của R1. Các phép kiểm tra mới chỉ xét lượt **primary đã chuẩn bị trả tên**. Khi bị chặn, kết quả thành `UNCERTAIN`. Lượt được R1 cứu vẫn đi theo luồng cứu cũ. Các nhánh thử gồm điểm tuyệt đối V4, capped, bỏ A1, điểm V4 và Features36 cùng reference, điểm của reference tốt thứ hai, và kiểm tra lần lượt bỏ một reference.

Với phép bỏ reference, mỗi lần bỏ đúng một mẫu đăng ký. Chỉ đếm các lần vẫn còn danh tính đang xét và ít nhất một danh tính cạnh tranh. Một lần được tính là ổn định khi **V4 vẫn xếp người đó đầu và capped + margin vẫn qua ngưỡng của fold**. Điểm ổn định là số lần đạt chia tổng số lần đếm được. Nếu gallery quá ít reference để tính, nhánh này dùng lại quyết định R1.

Mỗi ngày giữ riêng có một ngưỡng lọc chung cho tất cả cấu hình gallery. Fit ngưỡng trên các ngày calibration, ưu tiên chặn lỗi và giữ lượt quen đúng. Bản chặt yêu cầu không mất lượt quen ở mọi gallery calibration. Bản đánh đổi cho phép mất tối đa một lượt quen trên từng gallery thu gọn của calibration, đồng thời giữ các lượt quen đúng trên gallery gốc. Nếu không chặn được lỗi nào trong ràng buộc đã chọn thì tắt nhánh. Mốc FPIR calibration của bộ verifier giữ ở 25% để tái lập stress test trước. Các mẫu test không tham gia chọn ngưỡng.

### Kết quả

| Cấu hình | Gallery gốc, 11 cặp | Tám gallery thu gọn, 88 tình huống mỗi nhóm |
| --- | ---: | ---: |
| R1 | 4 · 0 · 0 | 20 · 7 · 0 |
| Điểm tuyệt đối V4, capped hoặc bỏ A1, cấu hình chặt | 4 · 0 · 0 | 20 · 7 · 0 |
| V4 + Features36 cùng reference, cho phép đánh đổi | 4 · 0 · 0 | 19 · 6 · 0 |
| Yêu cầu reference thứ hai, cấu hình chặt | 2 · 0 · 0 | 3 · 2 · 0 |
| Yêu cầu reference thứ hai, cho phép đánh đổi | 2 · 0 · 0 | 2 · 1 · 0 |
| Bỏ từng reference, cấu hình chặt | 4 · 0 · 0 | 20 · 7 · 0 |
| **Bỏ từng reference, cho phép đánh đổi** | **4 · 0 · 0** | **20 · 6 · 0** |

Thứ tự là **quen đúng · lạ bị gán tên · quen sai tên**. 88 tình huống mỗi nhóm là các lượt cũ được chạy lại qua tám gallery, có raw trial lặp. Hai nhóm cùng phiên và Huy ngoài gallery được chấm riêng. Bản bỏ từng reference có đánh đổi giữ nguyên kết quả các nhóm này. Trong tám gallery thu gọn, có 2 lượt lạ cùng phiên trên 32 tình huống và 3 lượt Huy trên 56 tình huống vẫn bị gán tên.

Ở fold giữ ngày 3/12, ngưỡng ổn định chọn từ calibration là **5/7 ≈ 0,7143**. Lượt `72e8f501` lạ giả lập bị gán Huy trong gallery 4 người × 2 mẫu, seed 29, chỉ giữ cùng quyết định ở **4/6 ≈ 0,6667** lần bỏ reference, nên lớp kiểm tra mới chặn được. Kết quả gallery đó từ `2 · 2 · 0` thành `2 · 1 · 0`. Ngược lại, ca `1c4ca369` bị gán Châu vẫn giữ quyết định trong **100%** phép bỏ mẫu hợp lệ. Điểm ổn định theo gallery giúp phát hiện ca phụ thuộc reference, nhưng ca sai có nhiều reference cùng ủng hộ vẫn cần thêm bằng chứng để phân biệt.

Đã tái lập **333 quyết định R1** ở target 25% theo UUID, gallery hash, route, tên và lý do. Xuất **702 bản ghi** theo fold và cấu hình. **10 unit test liên quan đã qua**. Kết quả dùng để chọn hướng kiểm chứng trên phiên mới và người lạ thật. Gallery gốc và các gallery thu gọn hiện cùng lấy từ bộ phát triển tháng 12.

- [Benchmark primary](scripts/benchmark_primary_gallery_stability.py) · [Kiểm thử](tests/test_primary_gallery_stability.py)
- [CSV tổng hợp](runtime/ensemble/candidate_rescue_next/primary_gallery_stability.csv) · [JSON theo fold và trace lỗi](runtime/ensemble/candidate_rescue_next/primary_gallery_stability.json)
