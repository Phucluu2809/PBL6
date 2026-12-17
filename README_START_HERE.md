# Bước đầu RoboNose Dataset S3

Bộ này là workspace khởi tạo để triển khai với Codex: có kế hoạch đã chốt, bàn giao cũ, đặc tả phần cứng/quy trình và prompt chuẩn bị môi trường. Firmware và ứng dụng thu dataset sẽ được viết ở các bước tiếp theo.

Tổng quan các model V1–V5, tiền xử lý, kiến trúc và kết quả kiểm thử nằm trong [báo cáo AI RoboNose](BAO_CAO_AI_ROBONOSE.md).

## Nhận diện người lạ với một mẫu đăng ký mỗi người

**Tình trạng ngày 16/12/2026.** Vòng thử cuối trên dataset cũ đã hoàn tất. **Giữ D1/D3 làm ứng viên nghiên cứu, không thêm cấu hình mới.** Bài toán giữ **ba người A/B/C, mỗi người một mẫu đăng ký, một lượt query**. Chưa có cấu hình đủ bằng chứng để tự chốt A/B/C hoặc người lạ.

- **Cùng phiên:** D1 (mean30 + Response720) xếp đúng **4/4**. Hai lượt Dương và Tài có điểm cao hơn cả bảy lượt Huy hồi cứu. OSCR **0,607**, so với **0,500** của Fixed Z.
- **Khác phiên:** D3 (pre30 + Response720) tốt nhất trong vòng DSRM theo OSCR **0,395**, Gallery AUROC **0,679**, Top-1 **11/20**. Cả **18 cấu hình** đều có **0/20 lượt quen đúng** ở các mốc FPIR khảo sát 0%, 5% và 10%.
- **Chẩn đoán mốc nền:** phân rã **206 cặp UUID** cho thấy D1 → D3 chỉ đổi **lệch mức trung bình L**, còn **lệch diễn biến V** giữ nguyên trong sai số số học. Mốc pre30 kéo được một số cặp quen lại gần, đồng thời có thể làm cặp người lạ khớp hơn. [Audit L/V và ca sai](ROBONOSE_DSRM_ANCHOR_DIAGNOSTICS_AND_PILOT.md#8-báo-cáo-thực-hiện-p0p3-ngày-16122026)

### Vòng cuối D7, F1 và F2

Mỗi cấu hình dùng cùng 46 episode và cả ba reference. D7 thay mốc D1 bằng median30 trong BASELINE. F1 lấy RMS của trung bình năng lượng D1/D3; F2 lấy RMS sau khi trừ mốc midpoint. D1/D3 và bốn đối chứng khác lấy từ artifact đã có.

| Cấu hình | OSCR development / demo / khác phiên | Điểm yếu và quyết định |
| --- | --- | --- |
| D7 median30 BASELINE | **0,356 / 0,571 / 0,140** | Development tăng, nhưng Top-1 khác phiên **6/20** và OSCR giảm so với D1. Lưu làm ablation. |
| F1 Multi-Anchor Energy Matching | **0,295 / 0,607 / 0,3165** | Khác phiên **12/20** Top-1, OSCR thấp hơn **0,395** của D3. Điểm Huy–Toàn giảm, nhưng một lượt Huy khác vẫn có điểm cao. |
| F2 Midpoint Anchor | **0,277 / 0,643 / 0,378** | OSCR demo tăng so với **0,607** của D1, vẫn chỉ có đúng hai lượt quen vượt cả bảy Huy. Khác phiên **12/20** Top-1 và OSCR thấp hơn D3. |

**Cả ba cách mới vẫn 0/20 quen đúng ở các mốc FPIR khác phiên 0%, 5% và 10%.** Các lượt lặp qua gallery không phải lượt đo độc lập. Kiểm toán công thức xác nhận midpoint trực tiếp khớp sai số tối đa **1,26 × 10⁻¹⁴**. **38 unit test đã qua.** [Báo cáo vòng cuối, công thức và từng ca](ROBONOSE_DSRM_LAST_ROUND_MULTI_ANCHOR.md#7-kết-quả-thực-nghiệm-vòng-cuối-ngày-16122026) · [Quyết định khóa kiến trúc](ROBONOSE_DSRM_FINAL_ARCHITECTURE.md)

### Cách đọc số liệu

- **Top-1** là xếp đúng ứng viên đầu tiên. **Quen đúng** là số lượt vừa xếp đúng vừa được xác nhận. **Lạ lọt** là lượt người ngoài gallery bị gán tên. **Pair AUC** đo thứ tự cặp cùng/khác người. **Gallery AUROC** dùng điểm khớp cao nhất với ba người để tách quen/lạ. **OSCR** kết hợp xác nhận đúng tên và tỷ lệ người lạ lọt.
- **Gallery cũ** dùng 11 lượt quen khác phiên và 11 lượt lạ mô phỏng. **One-shot 3 × 1** dùng 39 tình huống quen + 123 lạ ở development, 4 lượt quen sau đăng ký + 7 lượt Huy hồi cứu ở demo, và 20 tình huống quen + 200 lạ ở nhóm khác phiên. Nhóm khác phiên có 11 query riêng, 20 tình huống quen chỉ từ **hai raw Tài**. Huy là **một người**, đo trước lúc khóa gallery demo.
- Giữ kết quả theo đúng giao thức gốc. Các tỷ lệ ở gallery cũ, 18 lượt xếp hạng khác phiên và 20 tình huống one-shot có mẫu số và mục tiêu chấm khác nhau. Toàn bộ lịch sử dưới đây là khảo sát trên dữ liệu đã dùng nhiều vòng. Mốc FPIR trên đường cong dùng để so phương pháp, chưa phải ngưỡng vận hành.

### Các model nền và tiền xử lý đã thử

| Phương pháp | Kết quả tiêu biểu | Điểm yếu quan sát được |
| --- | --- | --- |
| V1 · ResCNN64 + cosine | **2/18** khác phiên, **2/4** demo trong benchmark V1–V5 gốc | Mức nền và chuyển phiên làm cặp cùng người có thể rơi dưới cặp khác người. |
| V2 · MLP bù offset/slope + CNN | **3/18**, **2/4**; hardware tháng 11 **8/13** | Lợi ích tháng 11 giảm trên tháng 12; đường bù phụ thuộc phân bố baseline dùng để học. |
| V3 · làm mịn light3 + MLP + CNN | **3/18**, **2/4** trong benchmark gốc; **1/4 demo, 0/20 khác phiên** trong C0 one-shot | Điểm V3 trước/sau CNN đổi mạnh ở vài ca. Hai lượt Tài xếp đúng sau trừ nền nhưng đổi sang Dương ở embedding one-shot. Bản web có front và smoothing khác. |
| V4 · ba nhánh CNN, 60/20/20 | **3/18**, **2/4** benchmark gốc; **3/4 demo, 0/20 khác phiên** ở C0 one-shot | Tensor đã scale có **9/20** Top-1 với RMS, còn **0/20** khi đổi cosine ngay trước CNN. Cần tách tác động của metric khỏi encoder. |
| V5 · median30, light3, MLP 48→16→12, frozen guard | Guard tăng validation **38/47 → 39/47**, giữ **3/18** tháng 12 và **2/4** demo | Guard giảm bù quá mức; mức tăng validation chưa chuyển thành thêm lượt đúng tháng 12. Tuning head riêng không đổi các UUID đúng. |
| Features36 / Euclid, tương đương 1-NN | **6/18 và 3/4** trong khảo sát head V5; **8/18 và 2/4** ở benchmark tiền xử lý khác; **10/20** ở C0 one-shot | Kết quả phụ thuộc front và scaler. Ở audit one-shot, scaler 36D giữ Top-1 **10/20** nhưng giảm Pair AUC **0,633 → 0,531** và median separation **+0,382 → −0,084**. |
| Khảo sát 360 tổ hợp tiền xử lý | **pre30 / std baseline / tắt lọc** đứng đầu theo TB khác phiên cũ **6/18**, TB xác minh **1,8/4**. **MAD baseline** đứng đầu theo TB cả họ **3,57/18**, IQR **3,37/18** | Đây là xếp hạng tìm cấu hình trên bộ cũ. Trong ablation sau, đổi std sang MAD ở front V4 làm Top-1 gallery cũ **6/11 → 1/11**. Chia std theo trial trong DSRM D2 cũng giảm OSCR khác phiên **0,205 → 0,099**. |
| Trừ nền, tỷ số, log, bù dốc, std exposure và lọc nhẹ | Lưới cũ thử mean/median/trim, pre30, bù dốc OLS/Theil, log hoặc tỷ số theo nhóm kênh, lọc light3/SG5; họ std exposure thấp nhất, TB **1,80/18** | Thay nhiều bước cùng lúc khó quy nguyên nhân. Audit 40 công đoạn cho thấy smoothing/Guard ít đảo lại thứ hạng; bù gain chung bằng Amplitude12 còn residual **0,999** ở hai cặp quen khác phiên và có đảo dấu. |
| Siamese / Triplet trên F36 | Chọn theo validation cũ, Siamese **5/18**, Triplet **4/18**, Euclid **8/18**. Gallery cũ 11 lượt: Triplet **2/11**, thu về gần Euclid **5/11**, Euclid **6/11** Top-1 | Học khoảng cách không chuyển thành phân tách tốt hơn trên tháng 12. Siamese head ở verifier cũ không xác nhận đúng lượt nào. |
| PCA giảm trục biến thiên theo phiên | Top-1 F36 Euclid **6/11 → 3/11** | Trục biến thiên theo phiên có thể mang cả tín hiệu hữu ích cho danh tính. |
| Lọc data bằng V3 và các hướng còn ở mức đề xuất | Có xuất tập lọc theo các lượt V3 nhận đúng. KNN/Euclid, Pair Logistic và Siamese/Triplet đã có số như trên; XGBoost, GRU/LSTM và CNN+GRU/LSTM chưa có đối chứng nhận diện người trong các báo cáo này | Tập lọc thiên về lượt V3 xử lý được nên không dùng làm test độc lập. Logistic/RF/SVM của bài cà phê có nhãn và mục tiêu khác. |

[Báo cáo V1–V5, lọc data và công thức](BAO_CAO_AI_ROBONOSE.md) · [Toàn bộ lưới tiền xử lý, Siamese và Triplet](BAO_CAO_BENCHMARK_TIEN_XU_LY_BASELINE_V5.md) · [Metric learning cho open-set](ROBONOSE_METRIC_LEARNING_REPORT.md) · [Audit 40 công đoạn](ROBONOSE_ONE_SHOT_QUALITY_AWARE_SIGNAL_ARCHITECTURE.md#13-audit-tiền-xử-lý-biểu-diễn-tín-hiệu-và-quy-trình-thu)

### Hợp nhất model và xác minh người lạ trên gallery cũ

| Phương pháp | Kết quả tiêu biểu | Điểm yếu quan sát được |
| --- | --- | --- |
| Vote, RRF, Gallery Min-Max đều, Gallery Z và Fixed Z | Cùng đợt ensemble, **RRF và Min-Max đều 8/18**, Gallery Z **9/18**, Fixed Z 8/66/26 **10/18** Top-1 khác phiên | Đổi gallery có thể đổi điểm của cặp cũ trong Gallery Z/Min-Max. Các preset chọn bằng Top-1 chưa chứng minh loại được người lạ. |
| DMS, MoE, reranker, multi-preprocessing reranker | Top-1 **6/18, 5/18, 5/18, 4/18** tương ứng; gate giới hạn **8/18**, thêm BME **10/18** | MoE dồn khoảng 99% trọng số vào V3. Độ phủ ứng viên oracle tăng chưa chuyển thành lượt đoán đúng. |
| Gallery Z + BME / Fixed Z + BME | **11/18 và 12/18** khác phiên, cùng **4/4** ở demo ensemble cũ | BME cứu hai lượt Tài trong vòng khảo sát. Điểm promotion phụ thuộc đối thủ trong gallery. Kết quả được dùng hình thành quy tắc nên cần kiểm tra độc lập. |
| Fixed Pairwise độc lập | Đã đóng gói score độc lập từng cặp với tỷ trọng 8/66/26; thêm ứng viên khác không làm đổi điểm cặp cũ | Điểm đã chuẩn hóa có thể âm hoặc lớn hơn 1. Có điểm từng cặp vẫn cần chính sách để kết luận lạ. |
| Luôn lấy Top-1 và Fixed + absolute/margin | Forced Top-1 gán tên **11/11** lạ mô phỏng ở cả năm selector; Fixed + margin cũ **1 quen đúng · 1 lạ lọt** | Top-1 buộc gán tên; điểm tuyệt đối/margin vẫn chồng lấn. |
| Bỏ A1, Radius, capped, Huber, Radius + capped | Fixed bỏ A1 hoặc Radius đạt **4 · 1 · 0**; V4 capped/Huber/Radius + capped đạt **3 · 0 · 0** ở mốc đối chứng | Chặn kênh lớn không sửa được cặp sai có tính tương đồng cao trên nhiều kênh. Bỏ A1 còn làm margin hai lượt Tài yếu hơn ở one-shot. |
| Trọng số cảm biến động, Pearson, sai phân, DTW, tỷ lệ, LLR, Soft CNN, AMEV | Trên Fixed ở mốc 25%, lần lượt có kết quả tiêu biểu **3 đúng · 2 lọt**, **0 · 4**, **0 · 0**, **1 · 4**, **0 · 2**, **0 · 0**, **1 · 2**, **2 · 4** | Hình dạng và tỷ lệ đứng riêng cho overlap cao. Một số cách chặn lạ bằng cách mất hết lượt quen. |
| AND/OR, Top-K và xác minh oracle | OR dùng lại hai quyết định cũ **6 · 1 · 0**, fit lại joint OR **5 · 5 · 0**; mở Top-2 ở Fixed bỏ A1 từ **4 · 1 · 0** thành **4 · 6 · 1** | Thử thêm tên tạo thêm cơ hội gán sai. Ngay cả oracle capped chỉ đạt **5/11** trên giao thức cũ. |
| Membership, prototype, Mahalanobis, GMD và veto | Mahalanobis nearest **7/11 quen pass, 7/11 lạ pass**; GMD kết hợp không xác nhận đúng quen ở mốc 25% | Học độ gần toàn gallery chưa tách được hard impostor. Veto loại luôn lượt quen cũ. |
| Multi-min, Soft-min, hai ngưỡng, lọc MIDDLE và nhánh học | Soft-min β=3 và G1/S5 **3 · 0 · 0**; S6 **4 · 1 · 0**. Logistic/PCA không vượt đối chứng | HIGH tắt khi thiếu bằng chứng hiệu chuẩn; tăng độ phức tạp chưa cải thiện đồng thời quen đúng và lạ lọt. |
| R1 BME Rescue và Gallery Stability | R1 **4 · 0 · 0**; ở tám gallery stress, Stability giảm **7 → 6** lượt lạ lọt, giữ **20** lượt quen đúng | Rescue sau reject không chặn được lỗi V4 đã accept. Có ca sai vẫn ổn định 100% khi bỏ từng mẫu. Stability ít ý nghĩa khi mỗi danh tính chỉ có một reference. |
| Conditional Radius và xác minh nhiều lượt | Radius có hiệu chuẩn vẫn **4 · 0 · 0**. Bỏ margin để chẩn đoán đạt **5 · 0 · 0** trên gallery gốc nhưng làm lọt Huy ở stress test. Bộ M0–M3 multi-trial đã kiểm thử logic, chưa có raw liên kết bằng attempt_id | Chưa đủ cohort chỉ trượt margin để hiệu chuẩn. Đo nhiều lượt cũng nằm ngoài contract hiện tại. |

Bộ ba số trong phần này là **quen đúng · lạ lọt · quen sai tên**, trừ khi hàng ghi khác. [Ensemble, 18 verifier và AMEV](KE_HOACH_TICH_HOP_3_ENSEMBLE_WEB_DEV.md) · [Gói Fixed Pairwise](ROBONOSE_FIXED_PAIRWISE/README.md) · [Open-set và Top-K](ROBONOSE_OPEN_SET_TASK.md) · [Membership/GMD](ROBONOSE_UNKNOWN_DETECTION_PLAN_V3.md) · [Soft-min](ROBONOSE_SOFTMIN_OPEN_SET_TASK.md) · [Hai ngưỡng](ROBONOSE_SELECTIVE_VERIFICATION_TASK.md) · [Cross-session/PCA](ROBONOSE_CROSS_SESSION_IMPROVEMENT_TASK.md) · [R1/Radius/Stability](ROBONOSE_ADAPTIVE_CANDIDATE_RESCUE_ARCHITECTURE.md)

### Đối chứng one-shot và các đặc trưng tín hiệu

| Phương pháp | Demo 4 quen + 7 Huy hồi cứu | Khác phiên 20 quen + 200 lạ | Điểm yếu |
| --- | --- | --- | --- |
| V3, V4, F36 điểm trực tiếp | V3 **0 · 0 · 0**; V4 và F36 trực tiếp thiếu ngưỡng hữu ích | V3 **0 · 9 · 1**; V4 và F36 trực tiếp thiếu ngưỡng | V4 và F36 vẫn xếp đúng một phần Top-1, nhưng điểm tuyệt đối và margin chưa đủ tách. |
| Gallery Z + BME → capped; Fixed Z + BME → capped hoặc Radius chung | Cả ba **0 · 0 · 0**, dù cùng xếp đúng **4/4** | Cả ba **0 · 24 · 0** | Với một reference/người, Radius cá nhân không có ước lượng lặp trong gallery; dùng bán kính chung vẫn chồng điểm. |
| V4 → capped và R1 hiệu chuẩn one-shot | Cả hai **0 · 0 · 0** | Cả hai **0 · 27 · 0** | Mốc cũ R1 lấy từ gallery khác từng cho **1/4** quen đúng nhưng gán **3/7** Huy thành Dương trên đúng ba reference. |
| Verify All capped / bỏ A1 | Top-1 **2/4** cho cả hai; thiếu ngưỡng | Thiếu ngưỡng | Dùng metric để xếp lại cả ba chưa cải thiện đủ. |
| Fixed Z trước BME, tự xác minh | **0 · 1 · 0**, Top-1 **4/4** | **0 · 6 · 0** | Huy có điểm absolute và margin cao hơn cả bốn lượt quen trong phép so này. |
| Fixed Z trước BME → capped / Soft-min | Cả hai **0 · 0 · 0** | Capped **0 · 24 · 0**; Soft-min **0 · 0 · 0** | Ít lỗi lạ trong một số cấu hình đi cùng việc bỏ tất cả lượt quen. |
| Verify All Soft-min trực tiếp | **0 · 0 · 0**, Top-1 **2/4** | **0 · 0 · 0** | Điểm CNN/F36 yếu ở các lượt quen; 0 lạ lọt chưa chứng minh hiệu quả. |
| Pair Logistic F0 / F2 | F0 **0 · 0 · 0**, F2 **0 · 0 · 1** | Cả hai **0 · 0 · 0** | F2 gán Tài thành Dương. **1.822 cặp fit** chỉ đến từ **68 raw, 9 người, 18 phiên**. |
| Bỏ từng kênh khi capped sau Fixed Z | Sáu biến thể đều **0 · 0 · 0** | Từ **0 · 6 · 0** khi bỏ A1 đến **0 · 36 · 0** ở vài biến thể | Bỏ BME tốt hơn ở tập chọn cấu hình nhưng tăng lỗi khác phiên từ **24 lên 36/200**. |
| Exposure18 · hiệu median giữa các cửa sổ | Direct Top-1 **1/4**; Fixed Z → Exposure18 **0 · 0 · 0** | Direct **0 · 10 · 0**; Fixed Z → Exposure18 **0 · 11 · 0** | Diễn biến đơn giản giảm một số lỗi lạ nhưng không xác nhận được lượt quen. |
| Amplitude12 · biên độ đầu/cuối exposure | Fixed Z → A **2 · 2 · 0**; dùng A trực tiếp **0 · 0 · 0** dù Top-1 **4/4** | F1 **0 · 22 · 0**; dùng A trực tiếp **0 · 3 · 0** | F1 cứu hai lượt Tài nhưng gán nhầm hai lượt Huy thành Tài. Biên độ cùng người khác phiên thiếu ổn định. |
| Shape24/Recovery12, đủ 6 kênh | **0/11** query đủ điểm | **0/220** tình huống đủ điểm | Cổng đủ sáu kênh làm mất coverage. |
| Shape/Recovery với mask chung lõi cố định hoặc động ≥4 kênh | Đủ **8/11** với lõi, **11/11** với mask động. Direct mask động xếp đúng **0/4 hoặc 1/4**; A cùng mask **4/4** | Mask động đủ điểm ở **0/20 quen, 21/200 lạ** | Mask sửa coverage, chưa có ngưỡng xác minh hữu ích. Shape và Recovery yếu hơn Amplitude12 trên đúng cohort này. |

[Benchmark one-shot và trace](ROBONOSE_ONE_SHOT_OPEN_SET_CONTEXT.md) · [Amplitude, Shape, Recovery](ROBONOSE_ONE_SHOT_SIGNAL_REPEATABILITY_ARCHITECTURE.md#12-báo-cáo-triển-khai-và-kiểm-thử-ngày-16122026) · [Mask và audit stage](ROBONOSE_ONE_SHOT_QUALITY_AWARE_SIGNAL_ARCHITECTURE.md#12-triển-khai-và-kết-quả-ngày-16122026)

### DSRM · so sánh 18 phương pháp theo khả năng tách người lạ

Mỗi ô dưới đây là **Top-1 quen · Gallery AUROC · OSCR AUC**. DSRM dùng log BME, trừ mốc nền và scale cố định theo kênh fit từ archive, sau đó đối sánh bằng RMS âm. Response720 giữ 6 × 120 điểm. Response36 dùng bốn median cửa sổ, spread Q90−Q10 và slope cho mỗi kênh. Các dòng capped và Soft-min ở bảng này dùng trực tiếp điểm cặp để xếp hạng và dựng đường cong.

| Cấu hình | Demo, Top-1 /4 · AUROC · OSCR | Khác phiên, Top-1 /20 · AUROC · OSCR | Điểm yếu hoặc điểm đánh đổi |
| --- | ---: | ---: | --- |
| Raw log BME + scale kênh | 2 · .571 · .250 | 13 · .486 · .310 | Top-1 khác phiên cao nhưng **0/39** ở development; max score vẫn dễ chồng lấn. |
| V3 / V4 one-shot | 1 · .286 · .107 / 3 · .679 · .429 | 0 · .610 · .000 / 0 · .218 · .000 | V3 vẫn có AUROC khác phiên nhưng sai danh tính; V4 mất cả khả năng xếp hạng lẫn phân tách. |
| Features36 / capped trực tiếp | 2 · .464 · .179 / 2 · .464 · .179 | 10 · .399 · .237 / 10 · .399 · .237 | Xếp được một phần lượt quen, max điểm phân tách lạ yếu. |
| Fixed Z trước BME | 4 · .500 · .500 | 0 · .278 · .000 | Xếp đúng 4/4 demo nhưng max của Huy cao hơn các lượt quen. |
| Soft-min / Amplitude12 trực tiếp | 2 · .464 · .179 / 4 · .429 · .429 | 0 · .398 · .000 / 9 · .504 · .174 | Amplitude12 Top-1 tốt hơn demo, nhưng AUROC lạ thấp. |
| **D1 mean30 + Response720** | **4 · .607 · .607** | 9 · .537 · .231 | Tốt nhất theo OSCR demo. Hai lượt quen còn có điểm thấp hơn lượt Huy mạnh. |
| D2 median60 + Response720 | 4 · .464 · .464 | 9 · .468 · .205 | Đứng cao hơn D1 trên OSCR development (.301 so với .292) nhưng tách lạ demo kém hơn. |
| **D3 pre30 + Response720** | 2 · .643 · .429 | **11 · .679 · .395** | Tốt nhất khác phiên theo OSCR, lợi ích tập trung một trong hai raw Tài. |
| D4 mean30 + Response36 | 4 · .571 · .571 | 6 · .489 · .119 | Cùng hai UUID quen vượt Huy như D1, nhưng nén 36 chiều làm kết quả khác phiên kém hơn. |
| D5 median60 + Response36 | 4 · .464 · .464 | 9 · .454 · .191 | Top-1 giống D2, phân tách lạ khác phiên kém hơn. |
| D6 pre30 + Response36 | 3 · .393 · .214 | 11 · .609 · .309 | Top-1 khác phiên bằng D3, OSCR thấp hơn. |
| D2 chia std mỗi trial | 2 · .250 · .179 | 6 · .345 · .099 | Cùng mốc và cùng representation, đổi mẫu số làm AUC và OSCR giảm. |
| D5 thêm robust scaler 36D | 4 · .214 · .214 | 9 · .389 · .174 | Top-1 giữ nguyên, AUROC/OSCR giảm. |
| Tensor V4 RMS / cosine | 2 · .250 · .179 / 3 · .500 · .250 | 9 · .353 · .187 / 0 · .391 · .000 | Đổi metric trên cùng tensor đủ làm mất Top-1 khác phiên. |

[Báo cáo DSRM và phân tích từng ca](ROBONOSE_DSRM_OPEN_SET_ARCHITECTURE_TASK.md#12-triển-khai-và-kiểm-chứng-ngày-16122026) · [CSV đủ 18 phương pháp, Pair AUC, Gallery AUROC, OSCR](runtime/ensemble/one_shot_open_set/dsrm/stage_metrics.csv) · [Đường cong và điểm FPIR thấp](runtime/ensemble/one_shot_open_set/dsrm/open_set_metrics.json)

### Điểm nghẽn khi đóng vòng xử lý data

| Vấn đề | Bằng chứng gần nhất | Trạng thái |
| --- | --- | --- |
| Genuine yếu do mức đáp ứng | Phúc có **85,7%** bình phương sai khác của D1 do L; A0/A3 chiếm phần lớn. P30 hạ L của Phúc thật **0,398 → 0,095** nhưng hạ L của cặp với Tài còn **0,093**, nên đổi ứng viên sang Tài. | Đã kiểm bằng trace từng kênh. Chưa có căn cứ đổi trọng số hoặc loại kênh. |
| Hard impostor cũng được kéo lại gần | Ở Huy–Toàn khác phiên, D3 hạ L **0,11345 → 0,00142**, giữ V. Điểm của cặp này cao hơn cả hai cặp Tài thật. | Đã kiểm bằng phép phân rã. Chưa thể quy cho drift hay điều kiện đo. |
| D1 và D3 đổi cả vị trí lẫn mean/median | D1 lấy **mean 30 điểm cuối BASELINE**. D3 lấy **median 30 điểm ngay trước EXPOSE**, với **124/125** cửa sổ hoàn toàn nằm trong WAIT_EXPOSURE. | Đã chạy D7 với **median 30 điểm cuối BASELINE** để tách mean/median và vị trí cửa sổ. D7 cải thiện OSCR development nhưng giảm ở hai nhóm kiểm tra so với đối chứng tốt tương ứng. |
| Thiếu bằng chứng dùng thực tế | D1/D4 chỉ có hai lượt quen đứng trên bảy lượt Huy hồi cứu. D3 khác phiên đúng **1/10** và **10/10** trên hai raw Tài, và **0/20** ở các mốc FPIR khảo sát đến 10%. | Chấm tiếp theo OSCR, Gallery AUROC, CCR vùng FPIR thấp và số người/phiên độc lập trên phần dữ liệu giữ riêng có sẵn. Nếu thiếu cohort giữ riêng phù hợp, kết quả trên raw cũ chỉ được ghi là khảo sát. |

**Phạm vi vòng cuối là xử lý data** với quy trình đo hiện hành. Giữ D1/D3 làm đối chứng và chỉ xem lại hiệu chuẩn khi có bằng chứng từ dữ liệu độc lập. Phần acquisition đã có CLI ghi provenance, lập lịch, bind UUID và xác minh hash; trạng thái pilot vẫn là **BLOCKED_REAL_ACQUISITION**. [Audit mốc nền](ROBONOSE_DSRM_ANCHOR_DIAGNOSTICS_AND_PILOT.md#8-báo-cáo-thực-hiện-p0p3-ngày-16122026) · [Quy trình pilot nếu cần đối chiếu](docs/ROBONOSE_DSRM_PILOT_COLLECTION_PROTOCOL.md)

## 1. Giải nén và mở thư mục

Giải nén tới một thư mục mới, ví dụ `D:\HocTap\PBL6\RoboNose_Dataset_S3`. Trong VS Code chọn File → Open Folder, mở đúng thư mục có `AGENTS.md`, `requirements.in`, `configs`, `docs` và `prompts`. Không lồng thêm một lớp thư mục cùng tên khi mở workspace.

## 2. Đưa source tham chiếu cho Codex

Chọn cách tiện nhất:

- Chép source Pi vào `legacy/pi`, source S3 test đang dùng vào `legacy/s3`; giữ đầy đủ cấu trúc source/config/tests/docs và các thay đổi chưa commit.
- Hoặc ghi đường dẫn tuyệt đối tới hai thư mục hiện có trong tin nhắn cho Codex. Codex sẽ lưu vào `configs/paths.local.json` và đọc tại chỗ.

Không phải chép `.venv`, cache/build và toàn bộ dataset. Có thể thêm 1–2 lượt cũ kèm raw/events/meta vào `legacy/samples` khi cần đối chiếu analyzer. Nếu chưa lấy được source Pi, vẫn làm kiểm môi trường; báo rõ phần đối chiếu source còn thiếu.

## 3. Cho Codex làm bước đầu

Mở Codex ngay trong VS Code, làm việc trên workspace cục bộ này. Mở `prompts/01_KIEM_KE_VA_MOI_TRUONG.txt`, chép toàn bộ nội dung gửi cho Codex; hoặc gửi:

```text
Đọc AGENTS.md rồi thực hiện toàn bộ prompts/01_KIEM_KE_VA_MOI_TRUONG.txt.
Source tham chiếu tôi đã đặt trong legacy; nếu thiếu thì báo rõ và tiếp tục phần môi trường độc lập.
```

Nếu source để nơi khác, thêm đường dẫn thật vào tin nhắn. Không cần cài lại Codex nếu bạn đã dùng được extension.

## 4. Kết quả cần nhận

Codex sẽ kiểm Python/công cụ hiện có, đọc source tìm thấy, tạo `.venv`, cài dependency host, kiểm import/Qt và xuất:

- `configs/paths.local.json` — Python/công cụ/source đang dùng, thông tin board đã biết.
- `runtime/environment_report.json` — kết quả môi trường thật.
- `runtime/source_inventory.json` — source tìm thấy và phần còn thiếu.
- `runtime/gui_smoke_report.json` — Qt/pyqtgraph khởi tạo được hay lỗi gì.
- `requirements-lock.txt` — dependency sau khi cài thành công.
- `runtime/SETUP_REPORT.md` — báo cáo ngắn để gửi lại người hướng dẫn.

Nếu máy chưa có Python 3.11 x64, Codex báo đúng thiếu gì và đưa hướng dẫn phù hợp; không đánh dấu cài thành công hoặc chọn Python khác một cách im lặng. Board chưa rõ không ngăn việc dựng môi trường Python.

## 5. Sau bước này

Gửi lại `runtime/SETUP_REPORT.md`. Bổ sung model bo hoặc ảnh bo/cấu hình Tools trong Arduino IDE trước bước build/nạp. Mốc tiếp theo là schema/state machine/logger + demo, sau đó mới tích hợp firmware cảm biến và phần hardware.

Toàn bộ điều khiển thu chính vẫn là: mở app → bơm 80% + warm-up → start → chờ expose → chờ recover → chờ finish → name Mau1 → next → start; quit dừng.

Tham khảo thao tác mở Codex trong IDE: https://learn.chatgpt.com/docs/codex/ide
