# Tích hợp V3, V4 và Features36 vào web RoboNose

**Ngữ cảnh duy nhất cho task ensemble · 10/12/2026.** Mục tiêu là xếp hạng mẫu đăng ký bằng điểm gộp từ ba model trên cùng kho ứng viên. Checkout `feature/web_system` đã có engine và benchmark offline. Dropdown/worker E1–E3 của bản partner trong ảnh chưa có trong source đã kiểm tra ở checkout này.

## 1. Cấu hình đã chốt để thử

| Nhánh | Đầu vào và điểm gốc |
| --- | --- |
| **V3** | Trung bình 30 giây cuối BASELINE. Log tỷ số riêng A0/A2/A3 và BME gas, trừ nền ở A1/RH. Tắt lọc. MLP hiệu chỉnh → ResCNN64 → cosine. |
| **V4** | Trung vị 60 giây BASELINE. Trừ nền điện áp/RH, log tỷ số gas, chia cho độ lệch chuẩn BASELINE. Ba nhánh ResCNN64 gộp cosine **60/20/20**. Có bản bàn giao tắt lọc và bản **MA3 lặp biên** ở nhánh lọc được mô phỏng theo mô tả của partner. |
| **Features36** | Trung vị 30 giây sát EXPOSURE nếu có ≥24 điểm hợp lệ cùng đường khí, nếu thiếu thì dùng trung vị 30 điểm cuối BASELINE. Biến đổi và chia theo nền như V4 → 36 đặc trưng → **âm khoảng cách Euclid**. |

**Ứng viên E3 chung cho hai bản V4 là Gallery Z-score, trọng số 15% V3 / 57% V4 / 28% Features36.** Giữ **1/3 mỗi nhánh với Gallery Min-Max** làm đối chứng. Nếu chỉ dùng V4 bàn giao tắt lọc, ứng viên có Top-1 cao nhất là **Fixed Z-score 8/66/26**. Đây là preset khảo sát. Kết quả MA3 mô phỏng cần so khớp với code partner trước khi kết luận về web.

## 2. Fusion và hợp đồng web

```text
query + gallery chung → V3, V4, Features36 → 3 cột điểm theo cùng UUID
→ cân thang mỗi cột → điểm gộp theo UUID → xếp hạng giảm dần
z_m = (score_m − mean_m) / std_m
E3 = 0,15 × z_V3 + 0,57 × z_V4 + 0,28 × z_F36
```

- **E1 `ensemble_vote`** mỗi nhánh bỏ một phiếu khi có Top-1 duy nhất. Cần từ 2/3 phiếu cho cùng UUID. Thiếu đa số trả `NO_CONSENSUS`.
- **E2 `ensemble_rank`** dùng RRF với `k=60` và trọng số đều làm đối chứng. Đồng điểm dùng hạng trung bình. Borda và các giá trị `k` khác thuộc khảo sát offline.
- **E3 `ensemble_score`** gộp điểm sau chuẩn hóa. Gallery Z-score tính mean/std riêng từng cột trên kho đang xét. Cột gần hằng góp 0 và thay gallery có thể đổi kết quả. Fixed Z-score dùng mean/std fit trên tháng 11, ghép đúng artifact/model/filter. Thiếu hoặc sai thông số thì báo preset không khả dụng. Trọng số bên ngoài E3 tách riêng với **60/20/20** bên trong V4.
- Fusion theo **UUID lượt đo**. Backend chọn preset có version từ whitelist và chốt preset, checkpoint, hash khi enqueue. Query lỗi thì dừng job. Ứng viên lỗi dữ liệu ở một nhánh bị loại khỏi cả ba, với lý do theo nhánh. Chặn tự đối sánh và UUID/hash raw trùng. Lỗi nội bộ hoặc thiếu artifact báo lỗi job. Một ứng viên báo `INSUFFICIENT_COMPETITION`. Hai mẫu đứng đầu đồng điểm báo `TIED`.
- Tính bằng điểm chưa làm tròn. Output ghi gallery được yêu cầu và gallery hữu hiệu, điểm ba nhánh, normalization, trọng số, winner hoặc tie, mốc nền và QC theo nhánh. Dung sai đồng điểm `1e-7 + 1e-6 × max(|a|, |b|)`. UI dùng nhãn điểm xếp hạng. Chưa có ngưỡng xác minh danh tính hoặc từ chối người lạ.
- Web thêm đúng ba option E1/E2/E3, giữ model đơn và lựa chọn mặc định hiện có. Dùng một job chạy ba model trên cùng lượt, giữ queue hữu hạn và trace ở runtime riêng. Giữ phần thu dữ liệu, firmware, quyền sở hữu Serial và phần phát hiện cà phê theo luồng hiện tại.

## 3. Số liệu dùng để quyết định

Quét **5.151** bộ phần trăm nguyên tổng 100, **4** cách cân điểm và **2** phiên bản V4, tổng **41.208** cấu hình. Tập 1–4/12 có **44 lượt hợp lệ**, gồm **18 truy vấn khác phiên đủ ứng viên**, **4 truy vấn xác minh** ngày 4/12, các lượt đăng ký và lượt thiếu ứng viên đúng. Kho xác minh có 3 mẫu đăng ký Dương, Phúc, Tài. Mỗi ô ở bảng dưới ghi **khác phiên · xác minh**.

| Preset | V4 bàn giao tắt lọc | V4 MA3 mô phỏng |
| --- | ---: | ---: |
| Trọng số đều · Gallery Min-Max | 8/18 · 2/4 | 8/18 · 2/4 |
| 25/50/25 · Fixed Min-Max | 9/18 · 3/4 | 9/18 · 3/4 |
| **15/57/28 · Gallery Z-score** | **9/18 · 4/4** | **9/18 · 4/4** |
| **8/66/26 · Fixed Z-score** | **10/18 · 4/4** | 9/18 · 3/4 |

- **15/57/28** theo từng ngày 1, 2, 3, 4/12 là **3/7, 1/2, 1/2, 4/7** ở cả hai bản V4. Bản tắt lọc **8/66/26** sửa thêm lượt Toàn `1c4ca369` ngày 2/12. E1 đạt **3/18**, có winner ở **4/18**. E2 RRF `k=60` đạt **8/18, 2/4**.
- Tháng 12 đã dùng để chọn tỷ lệ. Preset chọn chỉ từ archive tháng 11 là **Fixed Z-score 32/1/67**, đạt **17/24** archive nhưng **6/18, 2/4** tháng 12. Cần khóa preset rồi chấm trên phiên thu mới trước khi đổi mặc định.
- **Có bù lỗi.** V3 **5/18**, V4 **7/18**, Features36 **8/18**. Ít nhất một nhánh đúng ở **13/18**. Trong **7 lượt chỉ một nhánh đúng**, V3 cứu 3 lượt Huy, V4 cứu 2 lượt Toàn và Features36 cứu 2 lượt Tài. Bản mix 8/66/26 giữ cả 7 lượt V4 đúng, thêm 3 lượt Huy, còn bỏ lỡ Huy `214b8fbb` và hai lượt Tài `711de148`, `72e8f501`.
- **Thử hoán đổi tiền xử lý.** Hai lượt Tài trên chuyển từ cả ba sai sang cả ba đúng khi đổi từ trung vị 60 giây sang trung vị sát EXPOSURE, giữ phép chia độ lệch chuẩn nền. Lượt Toàn `23a4ca54` vẫn chỉ V4 đúng khi cả ba dùng cùng tiền xử lý V4. Sự bù trừ đến từ cả mốc nền lẫn cách biểu diễn.
- **Thử học lại theo drift.** Giữ riêng từng ngày/phiên tháng 12, học tiếp MLP V3/V4 với CNN đóng băng và fit lại scaler hoặc metric của Features36. Ensemble đều đạt **7/18** khi chỉ fit trên các ngày tháng 12 còn lại, **8/18** khi thêm archive tháng 11, so với **8/18** của checkpoint cũ. Cả ba lần đều **2/4** xác minh. Giữ checkpoint cũ làm mốc.

## 4. Phần việc còn lại

1. **Đối chiếu checkout của partner.** Xác định commit dropdown/worker, xác nhận MA3 và hash của ba model. Chạy lại model đơn trên cùng gallery để so điểm trước khi bật fusion.
2. **Nối engine vào luồng đối sánh.** Dùng chung bước encode và score của model đơn. Thêm whitelist, snapshot preset, common gallery và renderer đúng loại điểm. Ghi trace tái lập theo job, tách khỏi writer raw. Giữ trạng thái `EXPERIMENTAL` cho cấu hình đang thử.
3. **Nghiệm thu trên phiên mới.** Cố định gallery và tiêu chí trước khi chấm. Báo Top-1/MRR khác phiên, xác minh theo người, tỷ lệ tie/thất bại và độ trễ. Bản chọn nhánh theo từng lượt bằng margin/QC mới là hướng khảo sát. Cần test riêng trước khi đưa vào ensemble.

## 5. Code và dữ liệu để chạy lại

- [Engine fusion](robonose_s3/ensemble.py) · [Test số học và tie](tests/test_ensemble.py) · [Registry web hiện tại](robonose_s3/inference.py)
- [Benchmark offline](scripts/benchmark_three_model_ensemble.py) · [Quét tỷ lệ](scripts/ensemble_weight_grid.py) · [Chẩn đoán tiền xử lý ghép chéo](scripts/diagnose_three_model_errors.py)
- [Kết quả theo UUID](runtime/ensemble/three_model_review.json) · [CSV toàn lưới](runtime/ensemble/three_model_weight_grid.csv) · [JSON preset và calibration](runtime/ensemble/three_model_weight_grid.json) · [Điểm chẩn đoán theo lượt](runtime/ensemble/three_model_diagnostics.json).

```powershell
& 'D:/PBL6/.venv/Scripts/python.exe' -B -m scripts.benchmark_three_model_ensemble
& 'D:/PBL6/.venv/Scripts/python.exe' -B -m scripts.benchmark_three_model_ensemble --weight-grid
& 'D:/PBL6/.venv/Scripts/python.exe' -B -m scripts.diagnose_three_model_errors
```

Đã chạy engine và benchmark offline trên raw đã lưu. Regression ở vòng đánh giá có **194 bài qua** và hai fixture Qt lỗi setup do thiếu PySide6. Bản quét mới kiểm thử **16 bài ensemble/web đã qua**. Dropdown và worker của partner còn cần kiểm chứng trên đúng checkout.

## 6. Thử nghiệm bốn hướng hợp nhất có học

Đã train tầng hợp nhất độc lập trên archive tháng 11 và chạy suy luận offline trên ba tập đánh giá. Checkpoint này nằm riêng trong `models/ensemble/learned_fusion/`. So sánh dùng V3 và V4 bàn giao tắt lọc, Features36 và cùng gallery theo UUID. Ý tưởng ban đầu trình bày trong [đề xuất bốn hướng](tam%20h%E1%BB%A3p%20%2B%204%20h%C6%B0%E1%BB%9Bng.md).

```mermaid
flowchart LR
  A["Query và gallery theo UUID"] --> B["V3 / V4 / Features36"]
  B --> C["Điểm, hạng và đặc trưng độ tin cậy"]
  C --> D["1. DMS chọn một model"]
  C --> E["2. MoE gán ba trọng số"]
  C --> F["3. Reranker xếp lại ứng viên"]
  A --> G["Ba tiền xử lý × ba model"]
  C --> H["4. Reranker nhiều tiền xử lý"]
  G --> H
  D --> I["Top-1 UUID và nhãn người"]
  E --> I
  F --> I
  H --> I
```

### Dữ liệu và cách fit

- Archive có **68 lượt**. Tạo được **47 truy vấn ngoài fold** qua bảy ngày, lần lượt **5, 4, 10, 11, 8, 5, 4** lượt ngày 9, 10, 16, 17, 18, 19 và 20/11. Mỗi fold loại toàn bộ ngày giữ riêng và mọi phiên trùng với ngày đó khỏi gallery và phần fit tiền xử lý. Chỉ dùng các query có mẫu đúng người và ít nhất một người khác trong gallery.
- Trong mỗi fold, fit căn thang tín hiệu và scaler Features36 trên phần train. Sau khi sinh đủ 47 danh sách điểm, fit tầng hợp nhất bằng Adam, **250 bước**, learning rate **0,035**, phạt **L2 = 0,02**. Khi đánh giá, căn thang và scaler được fit lại từ archive. Checkpoint nền giữ cố định suốt thí nghiệm.
- Đánh giá trên **13 lượt hardware tháng 11**, **18 lượt khác phiên ngày 1–4/12** và **4 lượt xác minh ngày 4/12**. Cả ba tập đều nằm ngoài phần fit của tầng hợp nhất. Ngày 1–4/12 đã được dùng để hình thành đề xuất. Archive có **63/68 UUID hoặc hash trùng kho tham chiếu của ResCNN64**, nên OOF ở đây kiểm soát phần fit tiền xử lý và tầng hợp nhất. Mức độc lập đối với tập học checkpoint nền chưa được xác minh.

### 1. Dynamic Model Selection

- Đầu vào có **7 biến theo query** gồm ba margin Top-1/Top-2 sau Gallery Z-score, log dịch nền BME, cờ đủ nền sát exposure, tỷ trọng A1 trong khoảng cách Features36 đến ứng viên đứng đầu và cờ nhánh CNN đi thẳng đồng ý với V4.
- Chuẩn hóa 7 biến bằng thống kê OOF rồi đưa qua **Linear 7 → 3**. Dùng ba sigmoid độc lập và binary cross-entropy. Nhãn của mỗi expert là Top-1 của expert đó đúng hay sai. Khi chạy, chọn expert có logit cao nhất rồi giữ thứ hạng của expert đó.
- Trần trên ba Top-1 đã quan sát là **13/18**. DMS thực tế chọn V3 ở **17/18** và V4 đúng một lượt, cứu Toàn `1c4ca369`. Cả bốn lượt xác minh đều chọn V3.

### 2. Mixture of Experts

- Dùng cùng 7 biến đầu vào và **Linear 7 → 3 → softmax** để sinh trọng số theo query. Với ứng viên `j`, điểm gộp là `w3(q)·z3(q,j) + w4(q)·z4(q,j) + wF(q)·zF(q,j)`. Ba cột điểm đều được Gallery Z-score.
- Loss xếp hạng theo danh sách là `logsumexp(score mọi UUID) − logsumexp(score các UUID đúng người)`. Mọi query có trọng số huấn luyện bằng nhau, kể cả khi kích thước gallery khác nhau.
- Trên 18 lượt khác phiên, trọng số trung bình vào V3 khoảng **99%**. Top-1 trùng V3 trên cả 18 lượt. Gate học được ít đa dạng trên tập fit hiện tại.

### 3. Candidate Reranking

- Chấm **toàn bộ gallery** theo UUID. Bản cơ sở có **6 biến mỗi ứng viên** gồm ba điểm Gallery Z-score và ba nghịch đảo thứ hạng. **Linear 6 → 1** sinh điểm, huấn luyện bằng loss listwise nhiều UUID đúng như MoE.
- Đối chứng **Linear 10 → 1** thêm chênh điểm chuẩn hóa của nhánh CNN đi thẳng so với V4, điểm đóng góp của A1 vào khoảng cách Features36, tương tác điểm Features36 với độ dịch nền BME, và tương tác với tỷ trọng A1 của ứng viên Features36 đứng đầu. Bốn biến đều tính được khi chạy trên query chưa biết nhãn.
- Hai ranker đều giữ đúng cùng 5 lượt Huy như V3 trên 18 lượt tháng 12. Các hệ số lớn nhất ở bản cơ sở thuộc về điểm V3 và nghịch đảo hạng V3. Thêm biến chẩn đoán chưa giúp đảo đúng thứ hạng cho các lượt Tài và Toàn.

### 4. Multi-Preprocessing và Candidate Reranking

- Chạy đủ **9 cặp** từ `mean30/log_a023`, `median60/std_base`, `pre30/std_base` nhân với V3, V4 và Features36. Mỗi query và mọi UUID trong gallery đều qua cùng pipeline của từng cặp. Căn thang và scaler được fit riêng theo pipeline.
- Ranker **Linear 17 → 1** nhận 10 biến từ ranker mở rộng, thêm điểm CNN đi thẳng trên nền sát exposure và 6 điểm của các cặp ghép chéo. Bốn cột CNN ghép chéo chia 2, hai cột Features36 ghép chéo chia căn 2 để giới hạn tổng ảnh hưởng theo nhóm khi dùng L2.
- Trong kiểm tra độ phủ trước khi train, hợp Top-1 tăng từ **13/18 lên 14/18** khi mở từ 3 lên 9 cặp. Hợp Top-3 vẫn **15/18**, Top-5 vẫn **16/18**. Ranker 17 biến đạt **4/18**, giảm một lượt Huy so với V3. Độ phủ tăng ở Top-1 oracle chưa chuyển thành cải thiện dự đoán.

### Kết quả đã chạy

Mỗi ô ghi **Top-1 · MRR**. Hai preset 15/57/28 và 8/66/26 đã được khảo sát trên tháng 12 ở vòng trước. Preset 32/1/67 được chọn từ archive tháng 11.

| Phương án | Hardware tháng 11 | Khác phiên 1–4/12 | Xác minh 4/12 |
| --- | ---: | ---: | ---: |
| V3 | 9/13 · 0,8013 | 5/18 · 0,3893 | 1/4 · 0,5417 |
| V4 | 5/13 · 0,6603 | 7/18 · 0,5104 | 3/4 · 0,8750 |
| Features36 | 4/13 · 0,5026 | 8/18 · 0,5391 | 2/4 · 0,7500 |
| RRF | 7/13 · 0,7051 | 8/18 · 0,5546 | 2/4 · 0,7500 |
| Gallery Min-Max đều | 9/13 · 0,8013 | 8/18 · 0,5711 | 2/4 · 0,7500 |
| Gallery Z 15/57/28 | 10/13 · 0,8462 | 9/18 · 0,6026 | 4/4 · 1,0000 |
| Fixed Z 32/1/67 | 5/13 · 0,5923 | 6/18 · 0,4817 | 2/4 · 0,7083 |
| Fixed Z 8/66/26 | 7/13 · 0,7205 | **10/18 · 0,6263** | **4/4 · 1,0000** |
| **1. DMS** | 9/13 · 0,8013 | **6/18 · 0,4398** | 1/4 · 0,5417 |
| **2. MoE** | 9/13 · 0,8013 | 5/18 · 0,3893 | 1/4 · 0,5417 |
| **3. Reranker cơ sở** | 9/13 · 0,8013 | 5/18 · 0,3849 | 1/4 · 0,5417 |
| 3. Reranker thêm đặc trưng chẩn đoán | 9/13 · 0,7949 | 5/18 · 0,3824 | 1/4 · 0,5417 |
| **4. Multi-Preprocessing Reranker** | 6/13 · 0,6603 | 4/18 · 0,3291 | 1/4 · 0,5417 |

**Kết luận đợt train.** Trên 47 truy vấn huấn luyện OOF, V3 đúng **37/47**, V4 **12/47** và Features36 **7/47**. Có **21 lượt chỉ V3 đúng**, **1 lượt chỉ Features36 đúng** và **0 lượt chỉ V4 đúng**. Tập này có 7 lượt Toàn, 5 lượt Tài và không có lượt Huy. Đây là bằng chứng trực tiếp về sự lệch của dữ liệu dùng để học cách phối hợp. Tháng 12, V3 chỉ còn **5/18** và đúng toàn bộ ở nhóm Huy. DMS đứng đầu nhóm có học và cùng số Top-1 với preset chọn từ archive. RRF và các preset cố định đã khảo sát đạt cao hơn. Cả bốn hướng được lưu dưới dạng thí nghiệm offline. Kết quả tháng 12 chưa cho căn cứ để đưa checkpoint học được vào mặc định web.

### Code, checkpoint và kiểm tra

- [Code train và chạy lại](scripts/benchmark_learned_ensemble.py) · [Checkpoint chứa bốn hướng và một đối chứng](models/ensemble/learned_fusion/checkpoint.pt) · [Kết quả theo UUID, expert DMS và trọng số MoE](models/ensemble/learned_fusion/results.json) · [Bài kiểm tra](tests/test_learned_ensemble.py).
- Bundle trong `models/ensemble/learned_fusion/` chứa tham số của năm bản fit, scaler, tham số căn thang, mốc calibration và hash checkpoint nền. Các khóa trong `models` của checkpoint là `dms`, `moe`, `rerank`, `rerank_evidence` và `multi_rerank`. Hai bản reranker cơ sở và có thêm đặc trưng thuộc cùng hướng 3.
- Đã chạy **3 bài unittest**, trong đó bài fit/predict chạy qua cả năm bản. Nạp lại checkpoint tái lập toàn bộ **Top-1, số lượt và MRR** ở ba giao thức. Suite pytest cũ chưa chạy lại trong lượt này vì môi trường có Torch thiếu pytest.

```powershell
# Train vào thư mục mới
& 'D:/PBL6/.venv/Scripts/python.exe' -B -m scripts.benchmark_learned_ensemble --output runtime/ensemble/learned_fusion_repeat

# Chấm lại checkpoint đã lưu
& 'D:/PBL6/.venv/Scripts/python.exe' -B -m scripts.benchmark_learned_ensemble --evaluate models/ensemble/learned_fusion/checkpoint.pt

# Kiểm thử tầng hợp nhất
& 'D:/PBL6/.venv/Scripts/python.exe' -B -m unittest discover -s tests -p test_learned_ensemble.py -v
```

### Rà soát khi kết quả tầng học thấp

- Đối chiếu **54 kết quả Top-1** của 3 model gốc trên 18 query với JSON chẩn đoán cũ. Cả 54 UUID đứng đầu đều khớp. Sai khác điểm lớn nhất khoảng **3,34 × 10⁻⁷** ở cosine V4, phù hợp với việc tính tổng có trọng số và tính tích vô hướng của embedding ghép bằng hai thứ tự số học khác nhau. Không có query đánh giá trùng UUID với archive train tầng hợp nhất. Cửa sổ nền sát exposure hợp lệ trên cả 47 query OOF và 18 query tháng 12, nên fallback không tham gia các ca này.
- Phép đối chứng MoE giữ nguyên đầu vào và cách cân điểm. **Trọng số đều trên Gallery Z-score đạt 8/18**, còn gate đã học đạt **5/18**. Bias gate lần lượt là **2,637 / −2,766 / −2,549** và mọi hệ số nhân biến theo query có trị tuyệt đối tối đa **0,025**. Gate nghiêng sẵn về V3 gần như bất kể query. Điều này phù hợp với archive OOF có 21 lượt chỉ V3 đúng và rất ít lượt mà expert khác cứu được.
- Thử mở archive qua cuối tháng 11 ngay trong bộ nhớ. Thêm **13 lượt hợp lệ** gồm 6 Phúc ngày 23/11, 3 Tài ngày 25/11, 3 tan và 1 Cúc ngày 30/11. Archive tăng từ **68 lên 81 lượt** và danh sách OOF từ **47 lên 63**. Trên cùng 18 query tháng 12, DMS **5/18**, MoE **5/18**, reranker cơ sở **5/18**, reranker có đặc trưng chẩn đoán **3/18**, multi-preprocessing **5/18**. Gate vẫn dồn khoảng **97,6%** về V3. Số query hợp lệ của hardware tháng 11 còn 3 sau khi lọc giao với archive mở rộng, nên so sánh ở đây dùng cặp giao thức tháng 12. Checkpoint bàn giao vẫn là bản đầu.
- Điểm yếu chính nằm ở mẫu huấn luyện tầng hợp nhất. Bản đầu giới hạn archive đến 20/11. Thêm các ngày cuối tháng 11 vẫn thiếu nhóm Huy và thêm ít ca thể hiện lợi thế riêng của V4 và Features36. Các phép kiểm tra hiện tại chưa phát hiện lỗi tính Top-1 hay ghép sai UUID với điểm model.

## 7. Fusion có đối chứng BME và gate giới hạn trọng số

### Cách làm

1. **Giữ preset cũ làm kết quả mặc định của từng query.** Chạy song song hai mốc Fixed Z **8/66/26** và Gallery Z **15/57/28**. Mỗi mốc có một đối chứng chỉ bổ sung kiểm tra chéo BME.
2. **Dùng hai cách biểu diễn với cùng mốc nền sát exposure.** Chạy CNN đi thẳng và Features36 trên cùng query/gallery. Chỉ xét ứng viên khi cả query và ứng viên có cửa sổ gần exposure hợp lệ. Cần ít nhất hai ứng viên đủ điều kiện.
3. **Kiểm tra BME có quyết định thứ hạng hay không.** CNN và Features36 phải có cùng một UUID Top-1 duy nhất. Với Features36, xếp lại khoảng cách sau khi bỏ sáu đặc trưng BME gas. Chỉ nâng UUID đồng thuận lên đầu khi phép bỏ BME cho một UUID dẫn đầu khác. Các UUID còn lại giữ nguyên thứ tự của preset. Thiếu điều kiện, hai bên bất đồng, hoặc hòa điểm trong kiểm tra thì giữ kết quả preset.
4. **Đối chứng A1.** Chặn đóng góp bình phương của A1 ở tổng của năm kênh còn lại, tương ứng tối đa 50% khoảng cách bình phương sau khi chặn. Dùng calibration riêng fit từ archive cho khoảng cách đã chặn. Chỉ thay điểm F36 khi bản chặn A1 đổi Top-1 và nhánh V4 độc lập cũng xếp UUID mới lên đầu.
5. **Đối chứng gate bị ràng buộc.** Fit từ 47 query OOF tháng 11. Mô hình học một hiệu chỉnh tuyến tính từ 7 biến độ tin cậy, với `w(q) = softmax(log(prior) + 0,35 × tanh(Wq + b))`. `prior` là Gallery Z 15/57/28. Chênh lệch tỷ lệ giữa bất kỳ hai trọng số, so với tỷ lệ prior tương ứng, bị giới hạn bởi `exp(0,70) ≈ 2,01`. Phạt L2 lên cả trọng số lẫn bias để tránh lặp lại hiện tượng gate gần như chọn sẵn V3.

### Kết quả

Mỗi ô ghi **Top-1 · MRR** trên cùng các gallery đã chấm ở mục 6.

| Cấu hình | Hardware tháng 11 | Khác phiên 1–4/12 | Xác minh 4/12 |
| --- | ---: | ---: | ---: |
| Fixed Z 8/66/26 | 7/13 · 0,7205 | 10/18 · 0,6263 | 4/4 · 1,0000 |
| **Fixed Z + kiểm tra chéo BME** | 7/13 · 0,7205 | **12/18 · 0,7288** | **4/4 · 1,0000** |
| Gallery Z 15/57/28 | 10/13 · 0,8462 | 9/18 · 0,6026 | 4/4 · 1,0000 |
| **Gallery Z + kiểm tra chéo BME** | **10/13 · 0,8462** | **11/18 · 0,7048** | **4/4 · 1,0000** |
| Gate giới hạn | 10/13 · 0,8397 | 8/18 · 0,5749 | 4/4 · 1,0000 |
| Gate giới hạn + kiểm tra chéo BME | 10/13 · 0,8397 | 10/18 · 0,6771 | 4/4 · 1,0000 |
| Fixed Z + A1 + kiểm tra chéo BME | 7/13 · 0,7205 | 12/18 · 0,7288 | 4/4 · 1,0000 |

Hai bản BME đổi đúng hai lượt Tài là **`711de148` từ Sơn sang Tài** và **`72e8f501` từ Huy sang Tài**. Hai lượt chọn làm tham chiếu cho nhau. Không đổi UUID thắng ở 16 lượt tháng 12 còn lại, 13 lượt hardware tháng 11 và 4 lượt xác minh. Điều kiện A1 không kích hoạt ở cả ba giao thức. Gate tránh dồn toàn bộ trọng số vào V3 theo thiết kế, nhưng vẫn kém preset Gallery Z khi chấm riêng trên tháng 12.

**Ứng viên ưu tiên tháng 12** là Fixed Z + BME. **Ứng viên cân bằng hai tập** là Gallery Z + BME, đạt cao hơn trên hardware tháng 11. Quy tắc BME được thiết kế từ các ca tháng 12 đã phân tích, nên **12/18 là kết quả khảo sát**. Hai ứng viên và gate nằm trong bundle riêng để thử offline trên phiên mới trước khi quyết định đưa vào web.

### Chạy lại và kiểm thử

- Bundle trong `models/ensemble/gallery_fixed_bme/` dùng chung scaler và các checkpoint nền sẵn có. Chọn kết quả `gallery_bme` hoặc `fixed_bme` trong JSON trả về từ lệnh replay. [Code benchmark](scripts/benchmark_robust_ensemble.py) · [Bundle riêng](models/ensemble/gallery_fixed_bme/checkpoint.pt) · [Kết quả theo UUID](models/ensemble/gallery_fixed_bme/results.json) · [Các bài kiểm thử](tests/test_robust_ensemble.py).
- Đã chạy **4 bài unittest** cho điều kiện BME, dữ liệu thiếu/hòa, chặn A1, thứ tự ứng viên và tỷ lệ trọng số gate. Nạp lại bundle tái lập Top-1, số lượt và MRR của mọi cấu hình trên ba giao thức.

```powershell
& 'D:/PBL6/.venv/Scripts/python.exe' -B -m scripts.benchmark_robust_ensemble --output runtime/ensemble/robust_fusion_repeat
& 'D:/PBL6/.venv/Scripts/python.exe' -B -m scripts.benchmark_robust_ensemble --evaluate models/ensemble/gallery_fixed_bme/checkpoint.pt
& 'D:/PBL6/.venv/Scripts/python.exe' -B -m unittest discover -s tests -p test_robust_ensemble.py -v
```

## 8. Tổng kết bốn hướng và hai pipeline BME

| Phương án | Hardware tháng 11 | Khác phiên 1–4/12 | Xác minh 4/12 | Điểm rút ra |
| --- | ---: | ---: | ---: | --- |
| 1. Dynamic Model Selection | 9/13 | 6/18 | 1/4 | Chọn V3 ở 17/18 lượt. Lần chọn V4 cứu Toàn `1c4ca369`. |
| 2. Mixture of Experts | 9/13 | 5/18 | 1/4 | Trung bình khoảng 99% trọng số về V3. Gate giới hạn cải thiện lên 8/18. |
| 3. Candidate Reranking | 9/13 | 5/18 | 1/4 | Ranker tuyến tính cơ sở và bản thêm đặc trưng cùng đạt 5/18. |
| 4. Multi-Preprocessing + Reranking | 6/13 | 4/18 | 1/4 | Chạy 9 cặp. Hợp Top-1 đạt 14/18, nhưng ranker thực tế đứng sau preset. |
| **Gallery Z + BME** | **10/13** | **11/18** | **4/4** | Giữ năng lực của Gallery Z trên hardware tháng 11 và sửa hai lượt Tài tháng 12. |
| **Fixed Z + BME** | **7/13** | **12/18** | **4/4** | Top-1 tháng 12 cao nhất trong đợt khảo sát này. |

Trong bản BME, cả ba model vẫn chấm toàn bộ gallery. CNN chạy với nền sát exposure và Features36 chỉ đổi thứ hạng ở hai lượt Tài `711de148` và `72e8f501`. Do đó hai ứng viên hiện tại dùng ý tưởng **xếp lại từng ứng viên** của hướng 3 và **đa dạng hóa tiền xử lý** của hướng 4, với bước xếp lại theo quy tắc. **Gallery Z + BME** giữ kết quả tốt hơn trên hardware tháng 11. **Fixed Z + BME** đạt cao hơn trên ngày 1–4/12. Tập tháng 12 đã tham gia thiết kế quy tắc, nên kết quả của hai ứng viên chờ đánh giá trên phiên mới trước khi chọn mặc định web.

[Kiến trúc, hình ảnh, tiền xử lý và công thức của hai pipeline](KIEN_TRUC_GALLERY_Z_VA_FIXED_Z_BME.md) · [Đề xuất bốn hướng và đối chiếu khi triển khai](<tam hợp + 4 hướng.md>) · [Bundle bốn hướng](models/ensemble/learned_fusion/checkpoint.pt) · [Bundle Gallery Z + BME và Fixed Z + BME](models/ensemble/gallery_fixed_bme/checkpoint.pt).

### Điểm vào tiền xử lý cho sáu checkpoint

Mỗi file dưới đây nhận `--query` và `--gallery`, xử lý raw bằng tham số đã lưu rồi trả bảng xếp hạng. Query và từng ứng viên là thư mục lượt đo đã chốt chứa `raw.csv` và `metadata.json`. Truyền ít nhất hai ứng viên. Cả sáu điểm vào dùng chung [pipeline tiền xử lý và đối sánh](scripts/compare_ensemble_trials.py), bộ ResCNN64, checkpoint V3 và checkpoint V4.

| Checkpoint | File chạy từ raw |
| --- | --- |
| [DMS](models/ensemble/learned_fusion/01_dynamic_model_selection.pt) | [preprocess_dms.py](models/ensemble/learned_fusion/preprocess_dms.py) |
| [MoE](models/ensemble/learned_fusion/02_mixture_of_experts.pt) | [preprocess_moe.py](models/ensemble/learned_fusion/preprocess_moe.py) |
| [Candidate Reranking](models/ensemble/learned_fusion/03_candidate_reranking.pt) | [preprocess_candidate_reranking.py](models/ensemble/learned_fusion/preprocess_candidate_reranking.py) |
| [Multi-Preprocessing Reranking](models/ensemble/learned_fusion/04_multi_preprocessing_reranking.pt) | [preprocess_multi_preprocessing_reranking.py](models/ensemble/learned_fusion/preprocess_multi_preprocessing_reranking.py) |
| [Gallery Z + BME](models/ensemble/gallery_fixed_bme/gallery_z_bme.pt) | [preprocess_gallery_z_bme.py](models/ensemble/gallery_fixed_bme/preprocess_gallery_z_bme.py) |
| [Fixed Z + BME](models/ensemble/gallery_fixed_bme/fixed_z_bme.pt) | [preprocess_fixed_z_bme.py](models/ensemble/gallery_fixed_bme/preprocess_fixed_z_bme.py) |

Chạy từ gốc dự án bằng `python -m`, ví dụ `python -m models.ensemble.learned_fusion.preprocess_dms --query <thư_mục_query> --gallery <lượt_đăng_ký_1> <lượt_đăng_ký_2>`. Xem [lệnh PowerShell dùng mẫu đã lưu ngày 4/12](KIEN_TRUC_GALLERY_Z_VA_FIXED_Z_BME.md#7-chạy-trên-mẫu-mới-và-chạy-lại-benchmark).
## 9. Open-set trên dữ liệu ngày 1–4/12

Đã triển khai lớp xác minh offline cho Gallery Z + BME và Fixed Z + BME. Tầng xếp hạng đề xuất một UUID như trước. Tầng xác minh lấy điểm **Fixed Z 8/66/26 trước khi BME nâng hạng**, gom theo danh tính bằng max, rồi lấy điểm của người được đề xuất trừ điểm của người khác mạnh nhất. Nếu điểm tốt nhất toàn kho thấp hơn ngưỡng thì trả `UNKNOWN`. Nếu còn bằng chứng trong kho nhưng đề xuất hiện tại thiếu điểm, thiếu margin hoặc hòa ở hạng đầu thì trả `UNCERTAIN`. Chỉ `KNOWN` mới gán danh tính.

Mỗi vòng giữ riêng một ngày. Các lượt của ngày và phiên giữ riêng không tham gia gallery hiệu chuẩn. Để mô phỏng người lạ, bỏ toàn bộ mẫu cùng danh tính với query rồi chạy lại xếp hạng trên gallery còn lại. Có **11 lượt người quen và 11 lượt người lạ mô phỏng trên cùng 11 query** đủ điều kiện. Ngày 4/12 không có lượt người quen hợp lệ theo giao thức khác phiên này. Bốn lượt xác minh với gallery đăng ký ngày 4/12 được chấm **riêng** bằng ngưỡng hiệu chuẩn từ 1–3/12. Checkpoint và tiền xử lý nền được giữ nguyên. Hai pipeline đã từng dùng tháng 12 để chọn cấu hình, nên đánh giá hiện tại vẫn thuộc phạm vi khảo sát.

### Kết quả đã chạy

| Phương án | Gallery xác nhận đúng người quen | Fixed xác nhận đúng người quen | Gán nhầm người lạ mô phỏng của mỗi bản |
| --- | ---: | ---: | ---: |
| Forced Top-1 | 7/11 | 8/11 | 11/11 |
| Chỉ ngưỡng điểm, mục tiêu FPIR calibration 10% | 0/11 | 0/11 | 1/11 |
| Điểm + margin, mục tiêu 10% | 0/11 | 0/11 | 1/11 |
| Điểm + margin, mục tiêu 25% | 1/11 | 1/11 | 1/11 |
| Điểm + margin, mục tiêu 50% | 2/11 | 2/11 | 1/11 |

Mức 10%, 25% và 50% là ràng buộc **khảo sát trên từng tập hiệu chuẩn**, còn cột cuối là lỗi trên phần giữ riêng. Với điểm + margin tại mốc thử 10%, mỗi model trả `UNKNOWN` cho 9/11 lượt người lạ mô phỏng, `UNCERTAIN` cho 1/11 và gán nhầm 1/11. Ca gán nhầm là Tài `72e8f501` khi bỏ Tài khỏi kho. Huy đứng đầu với điểm Fixed Z khoảng **2,00** và margin **0,33**. Khi giữ Tài trong kho, BME đề xuất đúng Tài ở lượt này, nhưng điểm trước BME của Tài chỉ khoảng **1,39**, thấp hơn Huy. Đây là ví dụ cụ thể cho thấy điểm tuyệt đối và margin trên thang Fixed Z hiện tại có thể cùng ủng hộ một danh tính sai.

Ở phép xác minh riêng 4/12, forced Top-1 đúng 4/4 với cả hai pipeline. Sau khi áp ngưỡng hiệu chuẩn theo mốc thử 10%, cả hai xác nhận đúng **0/4 người quen** và gán nhầm **0/4 người lạ mô phỏng**. Kết quả hiện tại chưa đủ để chọn ngưỡng vận hành. Tầng web chưa dùng kết quả thử này.

- [Code quyết định](robonose_s3/open_set.py) · [Code benchmark](scripts/benchmark_open_set.py) · [Kết quả theo ngày và UUID](runtime/ensemble/open_set_december/results.json) · [So mốc 25%](runtime/ensemble/open_set_december/results_025.json) · [So mốc 50%](runtime/ensemble/open_set_december/results_05.json).
- Đã chạy bốn bài unittest cho margin khác danh tính, BME không mượn điểm của đối thủ, ngưỡng tuyệt đối và hòa điểm.

~~~powershell
& 'D:/PBL6/.venv/Scripts/python.exe' -B -m scripts.benchmark_open_set
& 'D:/PBL6/.venv/Scripts/python.exe' -B -m unittest discover -s tests -p test_open_set.py -v
~~~

### Đối chứng nhiều mẫu đăng ký và logistic verifier

Giữ nguyên ứng viên do hai pipeline BME đề xuất. Thử thay cách tính bằng chứng bằng **trung bình hai điểm Fixed Z trước BME cao nhất của mỗi người**. Người chỉ có một mẫu dùng điểm mẫu đó. Bản thứ hai dùng logistic với **ba điểm gốc tốt nhất theo danh tính và ba signed margin theo model**. Logistic fit trên **94 lượt tìm kiếm tạo từ archive tháng 11** gồm cả người quen và người lạ mô phỏng, với mỗi query có tổng trọng số như nhau. Giữ cùng cách chia ngày tháng 12 để chọn ngưỡng. Đầu ra logistic dùng logit làm điểm xác minh.

| Mốc FPIR khi chọn ngưỡng | Bằng chứng | Đúng người quen | Nhận nhầm người lạ mô phỏng |
| --- | --- | ---: | ---: |
| 10% | Max Fixed Z + margin | 0/11 | 1/11 |
| 10% | Trung bình Top-2 + margin | 0/11 | 1/11 |
| 10% | Logistic 6 biến + margin | 0/11 | 1/11 |
| 25% | Max Fixed Z + margin | 1/11 | 1/11 |
| 25% | Trung bình Top-2 hoặc logistic + margin | 0/11 | 1/11 |

Hai pipeline có cùng số lượt trong bảng. Hai cách mới chưa cải thiện so với lấy max trên cohort này. Đã chạy **5 bài kiểm thử**, gồm đối chứng Top-2 và signed margin. [Code đối chứng](scripts/benchmark_open_set_alternatives.py) · [JSON mốc 10%](runtime/ensemble/open_set_december/alternatives.json) · [JSON mốc 25%](runtime/ensemble/open_set_december/alternatives_025.json).

### Mở rộng nguồn bằng chứng ở bước xác minh

Giữ nguyên bước xếp hạng BME và thử điểm đơn từng model, CNN nền sát EXPOSURE, trung vị điểm CNN ghép chéo, số phiếu theo danh tính, các biến thể Features36 bỏ hoặc giảm trọng số kênh, và các phép kiểm tra kết hợp. Một đối chứng riêng cho phép Features36 bỏ A1 tự chọn lại người. Mỗi biến thể chọn ngưỡng trên đúng phần calibration đã dùng trước đây.

| Xác minh đề xuất của Fixed Z + BME, mốc calibration 25% | Nhận đúng người quen | Người quen gán sai tên | Người lạ mô phỏng gán nhầm |
| --- | ---: | ---: | ---: |
| Max Fixed Z + margin | 1/11 | 0/11 | 1/11 |
| Features36 bỏ A1 | **4/11** | 0/11 | 1/11 |
| Features36 bỏ A1 và yêu cầu CNN nền sát pha đồng thuận theo điểm giữa các danh tính | 2/11 | 0/11 | **0/11** |
| Features36 bỏ A1 tự chọn lại người | 0/11 | 0/11 | 1/11 |

Features36 bỏ A1 tăng lên **3/11** đúng ở mốc 10%, so với **0/11** của Fixed Z, và cùng nhận nhầm **1/11**. Mốc 50% giữ **4/11** và **1/11** với bản bỏ A1. Ở bài gallery đăng ký cùng phiên ngày 4/12 và mốc calibration 25%, bản bỏ A1 xác nhận đúng **2/4** nhưng nhận nhầm **2/4** người lạ mô phỏng. Bản thêm đồng thuận CNN cho **0/4** và **0/4** ở bài phụ này. Đây là các ứng viên khảo sát theo mức đánh đổi, cần kiểm tra trên người lạ thật và phiên mới trước khi chọn chế độ vận hành. [Kết quả mở rộng mốc 10%](runtime/ensemble/open_set_december/extended_01.json) · [Kết quả mở rộng mốc 25%](runtime/ensemble/open_set_december/extended_025.json).

## 10. Bán kính theo người, khoảng cách bền vững và các đối chứng AMEV

Đã chạy lại **18 phương pháp cũ** với từng model tự đề xuất ứng viên bằng điểm gốc của nó. Năm model là Gallery Z + BME, Fixed Z + BME, V3, V4 và Features36. Tập 1–4/12 dùng giao thức giữ riêng từng ngày ở mục 9. Mỗi ô dưới đây ghi **số lượt nhận đúng người quen · số lượt gán tên cho người lạ mô phỏng**, mẫu số mỗi vế là 11. Các bảng dùng mốc FPIR **25% trên phần chọn ngưỡng**, rồi ghi kết quả thực tế của tập giữ riêng.

### Bổ sung kết quả các phương pháp cũ

| Xác minh | Gallery Z | Fixed Z | V3 | V4 | Features36 |
| --- | ---: | ---: | ---: | ---: | ---: |
| Forced Top-1 | 7 · 11 | 8 · 11 | 1 · 11 | 6 · 11 | 6 · 11 |
| Điểm Fixed Z + margin | 1 · 1 | 1 · 1 | 0 · 1 | 1 · 1 | 2 · 0 |
| Điểm Features36 + margin | 1 · 0 | 1 · 0 | 0 · 0 | 3 · 0 | 0 · 1 |
| Features36 bỏ A1 + margin | 3 · 1 | 4 · 1 | 0 · 1 | 2 · 1 | 3 · 4 |
| Features36 bỏ A1 + đồng thuận CNN sát exposure | 2 · 0 | 2 · 0 | 0 · 0 | 0 · 0 | 2 · 1 |

Đủ 18 phương pháp, từng fold và từng UUID nằm trong JSON theo ba mốc. [Mốc 10%](runtime/ensemble/open_set_december/full_fpir_0.1.json) · [Mốc 25%](runtime/ensemble/open_set_december/full_fpir_0.25.json) · [Mốc 50%](runtime/ensemble/open_set_december/full_fpir_0.5.json)

### Cách triển khai đề xuất mới

1. **Bằng chứng biên độ:** tính phần bình phương khoảng cách của sáu kênh Features36. Với capped, giới hạn từng kênh ở phân vị 90% của đóng góp cùng người khác ngày và khác phiên trong archive. Với Huber, phạt sai lệch nhỏ theo bình phương và tăng tuyến tính sau ngưỡng. Trọng số động tính từ độ nhiễu và độ trôi baseline của cả hai lượt, độc lập với danh tính ứng viên.
2. **Bán kính theo người:** lấy khoảng cách Euclid và chia cho bán kính kết hợp giữa trung vị toàn archive và độ lệch của các cặp phiên khác nhau trong gallery của riêng người đó. Hệ số làm co về bán kính chung tương đương bốn cặp phiên. Khi gallery chỉ có một phiên thì dùng bán kính chung. Thêm rào tuyệt đối bằng cách dùng `max(d / r_i, d / (1,5 × r_global))` làm tỷ lệ khoảng cách.
3. **Hình dạng và tỷ lệ:** gộp 120 điểm vào 30 đoạn, mỗi đoạn bốn điểm. So Pearson, Pearson của sai phân và DTW có băng ba đoạn. Bản tỷ lệ cân từng kênh theo archive rồi chuẩn hóa từng nhóm thống kê theo tổng trị tuyệt đối trên sáu kênh. Thử riêng Pearson, và thử thêm phối hợp 70% bằng chứng biên độ bỏ A1 với 30% Pearson sau khi cân bằng thang cố định từ archive.
4. **Mô hình học:** LLR Gaussian đường chéo có regularization trên ba điểm gồm Features36 bỏ A1, CNN gần pha và Pearson. Siamese đóng băng ResCNN64, ghép trị tuyệt đối hiệu và tích của hai embedding 64 chiều, rồi fit head 128 → 16 → 1. Cả hai dùng **290 cặp dương có hướng và 204 hard negatives từ archive tháng 11**. Đây là số cặp, có nhiều cặp dùng chung lượt đo. Tháng 12 dùng giữ ngày và chọn ngưỡng như các phương pháp khác.
5. **Phối hợp bằng chứng:** soft CNN dùng điểm Features36 bỏ A1, điểm tuyệt đối CNN và signed margin CNN. AMEV thử phối hợp trước bốn nguồn capped, adaptive, Pearson và CNN. Đối chứng **radius+capped** phối hợp hai tỷ lệ khoảng cách bằng trọng số đều. Cả ba giữ danh tính do model đầu luồng đề xuất.

### Kết quả các hướng mới

| Xác minh | Gallery Z | Fixed Z | V3 | V4 | Features36 |
| --- | ---: | ---: | ---: | ---: | ---: |
| Capped distance | 2 · 0 | 2 · 0 | 0 · 0 | **3 · 0** | 0 · 1 |
| Huber distance | 1 · 0 | 1 · 0 | 0 · 0 | **3 · 0** | 0 · 1 |
| Trọng số cảm biến động | 3 · 2 | 3 · 2 | 0 · 1 | 1 · 0 | 2 · 4 |
| Bán kính theo người | **4 · 1** | **4 · 1** | 0 · 1 | **3 · 0** | 0 · 1 |
| Pearson | 0 · 4 | 0 · 4 | 0 · 1 | 0 · 1 | 0 · 3 |
| Pearson sai phân | 0 · 0 | 0 · 0 | 0 · 3 | 0 · 1 | 0 · 0 |
| DTW giới hạn | 0 · 4 | 1 · 4 | 0 · 1 | 0 · 1 | 0 · 4 |
| Tỷ lệ đáp ứng | 0 · 2 | 0 · 2 | 0 · 1 | 0 · 1 | 0 · 2 |
| LLR | 0 · 0 | 0 · 0 | 0 · 0 | 0 · 0 | 0 · 0 |
| Soft CNN | 1 · 2 | 1 · 2 | 0 · 2 | 0 · 0 | 1 · 0 |
| AMEV phối hợp | 2 · 4 | 2 · 4 | 0 · 1 | 0 · 1 | 1 · 2 |
| Siamese head | 0 · 0 | 0 · 0 | 0 · 0 | 0 · 0 | 0 · 1 |
| Pearson + biên độ bỏ A1 | 1 · 4 | 2 · 4 | 0 · 1 | 0 · 1 | 1 · 3 |
| Bán kính + capped | 2 · 0 | 2 · 0 | 0 · 0 | **3 · 0** | 0 · 1 |

**Ở mốc hiệu chuẩn 10%**, bán kính đạt 4 đúng và 1 gán nhầm trên cả Gallery và Fixed, so với 2 và 3 lượt đúng của baseline bỏ A1. **Ở mốc 25%**, radius giữ mức 4 · 1 của Fixed với hai lượt Toàn bổ sung `6eb8bd81` và `a7913a9a`, đổi lại loại `1c4ca369` và `72e8f501`. V4 + capped đạt 3 · 0 ở cả ba mốc, bằng kết quả tốt của V4 + điểm Features36 gốc ở mốc 25%. Trên bài đăng ký cùng phiên ngày 4/12, V4 + capped nhận đúng **1/4**, gán nhầm **0/4**. Radius trên hai ensemble cho **0/4** ở cả hai nhóm. Do chỉ có 11 ca mô phỏng, 0 ca gán nhầm quan sát được chưa xác định mức rủi ro vận hành.

Hình dạng tự nó cho nhiều ca sai ở Pearson và DTW. Kết quả phù hợp với khả năng nhiều người có hình dạng phản ứng gần nhau, dù cần dữ liệu mới để tách nguyên nhân. Trọng số động phụ thuộc nhiễu và độ trôi baseline có thể giảm ảnh hưởng của kênh bất ổn, nhưng vẫn làm tăng số ca gán nhầm ở hai ensemble trong phép thử này. LLR và Siamese không xác nhận đúng lượt nào ở các mốc đã thử. Kết quả không hỗ trợ bật chúng trên web.

Đã chạy **8 bài kiểm thử**, gồm năm model chọn ứng viên đúng cột điểm, thống kê Top-2, bất biến affine của Pearson và DTW không dịch. [Code thử nghiệm](scripts/benchmark_open_set_amev.py) · [AMEV mốc 10%](runtime/ensemble/open_set_december/amev_fpir_0.1.json) · [AMEV mốc 25% và từng UUID](runtime/ensemble/open_set_december/amev_fpir_0.25.json) · [AMEV mốc 50%](runtime/ensemble/open_set_december/amev_fpir_0.5.json).
