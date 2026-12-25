# Phụ lục · Đối chiếu chất lượng từng mẫu và từng model

[Kết luận, cách chọn chuẩn và giới hạn](ROBONOSE_MAU_DEP_TRONG_BUOI.md)

Q tính trên năm cảm biến, cột A0 tới Gas là tỷ số đáp ứng trên độ dao động nền. D là Dương, P là Phúc, T là Tài. Chuỗi dự đoán đọc theo thứ tự truy vấn trong từng bảng. Tám chiều đổi chuẩn dùng chung sáu mẫu, không dùng làm điểm demo.

## 04/12

|Lượt|Q|A0|A1|A2|A3|Gas|Q ≥ 2|
|---|---|---|---|---|---|---|---|
|D1|5.26|6.31|2.31|1.50|5.26|7.58|Có|
|P1|15.78|3.56|15.78|5.62|129.29|27.87|Có|
|T1|5.03|5.03|0.68|4.38|26.63|11.71|Có|
|D2|5.14|5.95|0.19|1.50|7.59|5.14|Có|
|P2|9.07|3.73|9.07|5.12|67.05|32.16|Có|
|T2|2.68|2.68|0.32|2.50|8.73|8.12|Có|
|T3|2.73|1.07|2.73|2.32|43.16|8.64|Có|

### Mọi thời điểm khóa chuẩn còn đủ người kiểm tra

|Số lượt đăng ký|Chuẩn L2|Thử theo giờ|Gallery|V4|K1|G|E|Siam|J3|L1|
|---|---|---|---|---|---|---|---|---|---|---|
|3|D1 P1 T1|D2 P2 T2 T3|DPTT|DTTT|DPTT|DPDP|DTTT|PPPD|DPDT|DTPP|

### Chọn hai lượt Q cao nhất mỗi người rồi đảo vai trò

|Chuẩn|Thử|Chuẩn đo trước cả ba|Gallery|V4|K1|G|E|Siam|J3|L1|
|---|---|---|---|---|---|---|---|---|---|---|
|D1 P1 T1|D2 P2 T3|Có|DPT|DTT|DPT|DPP|DTT|PPD|DPT|DTP|
|D1 P1 T3|D2 P2 T1|Không|DPT|DPT|DPT|DPT|DPT|PPP|DPT|TTD|
|D1 P2 T1|D2 P1 T3|Không|DTT|DPT|DPT|DPT|DPT|TTD|DTT|DTT|
|D1 P2 T3|D2 P1 T1|Không|DPT|DPP|DPT|DPP|DPP|DDD|DTT|TDD|
|D2 P1 T1|D1 P2 T3|Không|DPT|DTT|DPT|DPP|DTT|PPP|DPD|TTD|
|D2 P1 T3|D1 P2 T1|Không|DPT|DPT|DPT|DPT|DPT|TPP|DPD|PTP|
|D2 P2 T1|D1 P1 T3|Không|DTT|DPT|DPT|DPT|DPT|DTD|DTD|TTD|
|D2 P2 T3|D1 P1 T1|Không|DPT|DPP|DPT|DPT|DPP|TDD|DTD|TTT|

### So trên cùng truy vấn sau khi khóa bộ chuẩn

Các cột đầu, Q cao nhất, L2 dùng cùng lượt thử **D2 P2 T2 T3**. Chuẩn đầu là D1 P1 T1, Q cao nhất là D1 P1 T1, L2 là D1 P1 T1. Cột Q ≥ 2 chỉ chấm các truy vấn D2 P2 T2 T3. Hai cột cuối tính trên tám cách đảo vai trò ở bảng trên.

|Cấu hình|Đầu|Q cao nhất|L2|L2 và thử Q ≥ 2|Dự đoán L2|Đảo vai|Trọn bộ|
|---|---|---|---|---|---|---|---|
|Gallery|4/4|4/4|4/4|4/4|DPTT|22/24|6/8|
|V4|3/4|3/4|3/4|3/4|DTTT|20/24|4/8|
|Siam|1/4|1/4|1/4|1/4|PPPD|6/24|0/8|
|Proto|3/4|3/4|3/4|3/4|DTTT|20/24|4/8|
|Multi|2/4|2/4|2/4|2/4|TPTP|4/24|0/8|
|Near|2/4|2/4|2/4|2/4|TPTP|4/24|0/8|
|Fusion|1/4|1/4|1/4|1/4|TTTP|14/24|1/8|
|D|2/4|2/4|2/4|2/4|TPTP|4/24|0/8|
|E|3/4|3/4|3/4|3/4|DTTT|20/24|4/8|
|F|2/4|2/4|2/4|2/4|DPPD|14/24|0/8|
|G|2/4|2/4|2/4|2/4|DPDP|21/24|5/8|
|J3|3/4|3/4|3/4|3/4|DPDT|16/24|2/8|
|K1|4/4|4/4|4/4|4/4|DPTT|24/24|8/8|
|K2|3/4|3/4|3/4|3/4|DTTT|20/24|4/8|
|K2_mix|4/4|4/4|4/4|4/4|DPTT|20/24|4/8|
|K3|1/4|1/4|1/4|1/4|DDDD|6/24|0/8|
|K3_prior|3/4|3/4|3/4|3/4|DPDT|22/24|6/8|
|Amp|3/4|3/4|3/4|3/4|DTTT|20/24|4/8|
|Corr|1/4|1/4|1/4|1/4|PTTP|2/24|0/8|
|DTW|1/4|1/4|1/4|1/4|PPPP|5/24|0/8|
|D_base|2/4|2/4|2/4|2/4|TPTP|4/24|0/8|
|D_drift|2/4|2/4|2/4|2/4|TPTP|4/24|0/8|
|D_no_A0|2/4|2/4|2/4|2/4|TPTP|4/24|0/8|
|D_no_A1|1/4|1/4|1/4|1/4|TTTP|3/24|0/8|
|D_no_A2|1/4|1/4|1/4|1/4|TTTP|3/24|0/8|
|D_no_A3|1/4|1/4|1/4|1/4|PPPP|4/24|0/8|
|D_no_Gas|1/4|1/4|1/4|1/4|TTTP|1/24|0/8|
|D_weight|2/4|2/4|2/4|2/4|TPTP|4/24|0/8|
|E_drift|3/4|3/4|3/4|3/4|DTTT|20/24|4/8|
|E_weight|3/4|3/4|3/4|3/4|DTTT|20/24|4/8|
|F2|4/4|4/4|4/4|4/4|DPTT|16/24|1/8|
|F_change|2/4|2/4|2/4|2/4|DPPD|14/24|0/8|
|F_exp|2/4|2/4|2/4|2/4|TPTP|12/24|0/8|
|F_wait|2/4|2/4|2/4|2/4|TPTP|10/24|1/8|
|G_dot|2/4|2/4|2/4|2/4|DPDP|18/24|2/8|
|LR36|2/4|2/4|2/4|2/4|DPDD|12/24|1/8|
|NN36|3/4|3/4|3/4|3/4|DPDT|16/24|2/8|
|RH|3/4|3/4|3/4|3/4|DPTD|12/24|0/8|
|RawChannel|1/4|1/4|1/4|1/4|PPPP|10/24|0/8|
|RawCorr|2/4|2/4|2/4|2/4|PTTT|5/24|0/8|
|RawDTW|2/4|2/4|2/4|2/4|DPPD|3/24|0/8|
|RawNear|1/4|1/4|1/4|1/4|TPPP|8/24|0/8|
|RawNorm|2/4|2/4|2/4|2/4|DPPP|15/24|1/8|
|RawScale|4/4|4/4|4/4|4/4|DPTT|20/24|4/8|
|RawShape|2/4|2/4|2/4|2/4|DPDD|3/24|0/8|
|RawWaitScale|4/4|4/4|4/4|4/4|DPTT|20/24|4/8|
|RawWaitShape|1/4|1/4|1/4|1/4|PPPP|9/24|0/8|
|SVM|3/4|3/4|3/4|3/4|DPDT|16/24|2/8|
|SVM_aug|3/4|3/4|3/4|3/4|DTTT|12/24|1/8|
|Shape|2/4|2/4|2/4|2/4|DPPP|4/24|0/8|
|Siam17|1/4|1/4|1/4|1/4|DTPD|8/24|0/8|
|Siam27|2/4|2/4|2/4|2/4|DPPD|10/24|0/8|
|Siam7|1/4|1/4|1/4|1/4|TPPD|6/24|0/8|
|Slope|1/4|1/4|1/4|1/4|TDTP|3/24|0/8|
|TemplateCos|1/4|1/4|1/4|1/4|PPPP|6/24|0/8|
|TemplateSVM|1/4|1/4|1/4|1/4|PPPP|6/24|0/8|
|Time|3/4|3/4|3/4|3/4|DTTT|20/24|4/8|
|V1|2/4|2/4|2/4|2/4|DPPD|16/24|0/8|
|V3|1/4|1/4|1/4|1/4|DDDD|6/24|0/8|
|audit_scale|3/4|3/4|3/4|3/4|DPDT|20/24|4/8|
|drop_amp|2/4|2/4|2/4|2/4|TPDT|12/24|0/8|
|drop_kin|4/4|4/4|4/4|4/4|DPTT|18/24|3/8|
|drop_rel|3/4|3/4|3/4|3/4|DPDT|20/24|4/8|
|drop_time|3/4|3/4|3/4|3/4|DPDT|14/24|1/8|
|euclidean|1/4|1/4|1/4|1/4|TDDT|8/24|0/8|
|features36|2/4|2/4|2/4|2/4|DPDD|10/24|0/8|
|fixed|4/4|4/4|4/4|4/4|DPTT|24/24|8/8|
|global|3/4|3/4|3/4|3/4|DPDT|16/24|2/8|
|median_only|4/4|4/4|4/4|4/4|DPTT|24/24|8/8|
|no_adapt|3/4|3/4|3/4|3/4|DPDT|16/24|2/8|
|no_repeat|3/4|3/4|3/4|3/4|DPDT|16/24|2/8|
|only_amp|3/4|3/4|3/4|3/4|DPDT|18/24|3/8|
|only_kin|1/4|1/4|1/4|1/4|TPDP|12/24|0/8|
|only_rel|1/4|1/4|1/4|1/4|PTTP|3/24|0/8|
|only_time|4/4|4/4|4/4|4/4|DPTT|20/24|4/8|
|sensor_0|2/4|2/4|2/4|2/4|DPDD|18/24|2/8|
|sensor_1|2/4|2/4|2/4|2/4|DPDD|16/24|2/8|
|sensor_2|3/4|3/4|3/4|3/4|TPTT|14/24|0/8|
|sensor_3|2/4|2/4|2/4|2/4|TPDT|12/24|0/8|
|sensor_4|3/4|3/4|3/4|3/4|DPDT|12/24|1/8|
|uniform|3/4|3/4|3/4|3/4|DPDT|16/24|2/8|
|v4_only|2/4|2/4|2/4|2/4|DTTP|18/24|4/8|
|L1|1/4|1/4|1/4|1/4|DTPP|4/24|0/8|
|L1_level|1/4|1/4|1/4|1/4|TPPP|9/24|0/8|
|L1_shape|1/4|1/4|1/4|1/4|DTDD|3/24|0/8|

## 18/12

|Lượt|Q|A0|A1|A2|A3|Gas|Q ≥ 2|
|---|---|---|---|---|---|---|---|
|D1|4.09|6.41|1.05|0.75|6.74|4.09|Có|
|P1|1.38|6.50|1.38|0.74|1.26|2.72|Không|
|P2|0.62|4.25|0.37|0.62|0.49|0.93|Không|
|T1|4.65|4.65|10.03|2.58|7.43|1.12|Có|
|D2|1.45|3.18|1.45|1.12|2.56|1.29|Không|
|P3|3.26|5.52|1.73|1.00|3.40|3.26|Có|
|T2|2.13|2.13|4.62|1.19|4.26|1.58|Có|

### Mọi thời điểm khóa chuẩn còn đủ người kiểm tra

|Số lượt đăng ký|Chuẩn L2|Thử theo giờ|Gallery|V4|K1|G|E|Siam|J3|L1|
|---|---|---|---|---|---|---|---|---|---|---|
|4|D1 P1 T1|D2 P3 T2|TTT|TTT|TTT|TTT|TTT|DPT|TPT|TTT|

### Chọn hai lượt Q cao nhất mỗi người rồi đảo vai trò

|Chuẩn|Thử|Chuẩn đo trước cả ba|Gallery|V4|K1|G|E|Siam|J3|L1|
|---|---|---|---|---|---|---|---|---|---|---|
|D1 P3 T1|D2 P1 T2|Không|PDT|PDT|PDT|PDT|PDT|PPT|PDP|PDT|
|D1 P3 T2|D2 P1 T1|Không|PDP|PDT|PDP|TDT|PDT|PPT|TDT|PDP|
|D1 P1 T1|D2 P3 T2|Có|TTT|TTT|TTT|TTT|TTT|DPT|TPT|TTT|
|D1 P1 T2|D2 P3 T1|Không|TTT|TTT|TTT|TTT|TTT|DPT|TTT|TTT|
|D2 P3 T1|D1 P1 T2|Không|TPT|TPT|TPT|TDT|DPT|DPT|PPP|DTT|
|D2 P3 T2|D1 P1 T1|Không|PPP|PPT|PPP|PPT|DPT|DPT|PPT|DTP|
|D2 P1 T1|D1 P3 T2|Không|PTT|PDT|PTT|PDT|PDT|PPT|PDT|PTT|
|D2 P1 T2|D1 P3 T1|Không|PDD|PDT|PDD|PDT|PDT|PPT|PTT|PDT|

### So trên cùng truy vấn sau khi khóa bộ chuẩn

Các cột đầu, Q cao nhất, L2 dùng cùng lượt thử **D2 P3 T2**. Chuẩn đầu là D1 P1 T1, Q cao nhất là D1 P1 T1, L2 là D1 P1 T1. Cột Q ≥ 2 chỉ chấm các truy vấn P3 T2. Hai cột cuối tính trên tám cách đảo vai trò ở bảng trên.

|Cấu hình|Đầu|Q cao nhất|L2|L2 và thử Q ≥ 2|Dự đoán L2|Đảo vai|Trọn bộ|
|---|---|---|---|---|---|---|---|
|Gallery|1/3|1/3|1/3|1/2|TTT|7/24|0/8|
|V4|1/3|1/3|1/3|1/2|TTT|10/24|0/8|
|Siam|3/3|3/3|3/3|2/2|DPT|20/24|4/8|
|Proto|1/3|1/3|1/3|1/2|TTT|8/24|0/8|
|Multi|1/3|1/3|1/3|1/2|TTT|8/24|0/8|
|Near|0/3|0/3|0/3|0/2|TTP|7/24|0/8|
|Fusion|1/3|1/3|1/3|1/2|TTT|8/24|0/8|
|D|1/3|1/3|1/3|1/2|TTT|8/24|0/8|
|E|1/3|1/3|1/3|1/2|TTT|12/24|2/8|
|F|1/3|1/3|1/3|1/2|TTT|10/24|0/8|
|G|1/3|1/3|1/3|1/2|TTT|9/24|0/8|
|J3|2/3|2/3|2/3|2/2|TPT|9/24|0/8|
|K1|1/3|1/3|1/3|1/2|TTT|7/24|0/8|
|K2|1/3|1/3|1/3|1/2|PTT|9/24|0/8|
|K2_mix|1/3|1/3|1/3|1/2|TTT|9/24|0/8|
|K3|1/3|1/3|1/3|1/2|TTT|6/24|0/8|
|K3_prior|1/3|1/3|1/3|1/2|TTT|6/24|0/8|
|Amp|1/3|1/3|1/3|1/2|TTT|10/24|0/8|
|Corr|1/3|1/3|1/3|1/2|PTT|10/24|0/8|
|DTW|1/3|1/3|1/3|1/2|TTT|10/24|0/8|
|D_base|1/3|1/3|1/3|1/2|TTT|8/24|0/8|
|D_drift|1/3|1/3|1/3|1/2|TTT|8/24|0/8|
|D_no_A0|1/3|1/3|1/3|1/2|TTT|10/24|0/8|
|D_no_A1|1/3|1/3|1/3|1/2|TTT|10/24|0/8|
|D_no_A2|1/3|1/3|1/3|1/2|TTT|6/24|0/8|
|D_no_A3|1/3|1/3|1/3|1/2|TTT|6/24|0/8|
|D_no_Gas|1/3|1/3|1/3|1/2|TTT|8/24|0/8|
|D_weight|1/3|1/3|1/3|1/2|TTT|8/24|0/8|
|E_drift|1/3|1/3|1/3|1/2|TTT|10/24|0/8|
|E_weight|1/3|1/3|1/3|1/2|TTT|12/24|2/8|
|F2|1/3|1/3|1/3|1/2|TTT|5/24|0/8|
|F_change|0/3|0/3|0/3|0/2|TTP|7/24|0/8|
|F_exp|1/3|1/3|1/3|1/2|TTT|10/24|0/8|
|F_wait|2/3|2/3|2/3|1/2|DTT|14/24|0/8|
|G_dot|1/3|1/3|1/3|1/2|TTT|9/24|0/8|
|LR36|1/3|1/3|1/3|1/2|TTT|14/24|1/8|
|NN36|1/3|1/3|1/3|1/2|TTT|13/24|1/8|
|RH|2/3|2/3|2/3|2/2|TPT|9/24|0/8|
|RawChannel|1/3|1/3|1/3|1/2|TTT|10/24|0/8|
|RawCorr|2/3|2/3|2/3|2/2|PPT|14/24|2/8|
|RawDTW|0/3|0/3|0/3|0/2|TTP|5/24|0/8|
|RawNear|0/3|0/3|0/3|0/2|TTP|4/24|0/8|
|RawNorm|1/3|1/3|1/3|1/2|TTT|12/24|2/8|
|RawScale|1/3|1/3|1/3|1/2|TTT|11/24|1/8|
|RawShape|1/3|1/3|1/3|0/2|DTP|6/24|0/8|
|RawWaitScale|1/3|1/3|1/3|1/2|TTT|11/24|1/8|
|RawWaitShape|1/3|1/3|1/3|1/2|TTT|8/24|0/8|
|SVM|1/3|1/3|1/3|1/2|TTT|13/24|1/8|
|SVM_aug|1/3|1/3|1/3|1/2|TTT|8/24|0/8|
|Shape|1/3|1/3|1/3|1/2|TTT|8/24|0/8|
|Siam17|3/3|3/3|3/3|2/2|DPT|20/24|4/8|
|Siam27|3/3|3/3|3/3|2/2|DPT|17/24|1/8|
|Siam7|2/3|2/3|2/3|2/2|PPT|16/24|0/8|
|Slope|0/3|0/3|0/3|0/2|TTP|6/24|0/8|
|TemplateCos|1/3|1/3|1/3|1/2|TTT|10/24|0/8|
|TemplateSVM|1/3|1/3|1/3|1/2|TTT|10/24|0/8|
|Time|1/3|1/3|1/3|1/2|TTT|8/24|0/8|
|V1|1/3|1/3|1/3|1/2|TTT|10/24|0/8|
|V3|1/3|1/3|1/3|1/2|TTT|6/24|0/8|
|audit_scale|2/3|2/3|2/3|2/2|TPT|9/24|0/8|
|drop_amp|2/3|2/3|2/3|2/2|TPT|10/24|0/8|
|drop_kin|2/3|2/3|2/3|2/2|PPT|10/24|1/8|
|drop_rel|2/3|2/3|2/3|2/2|TPT|9/24|0/8|
|drop_time|2/3|2/3|2/3|2/2|TPT|12/24|0/8|
|euclidean|2/3|2/3|2/3|2/2|TPT|12/24|0/8|
|features36|0/3|0/3|0/3|0/2|TTP|4/24|0/8|
|fixed|1/3|1/3|1/3|1/2|TTT|7/24|0/8|
|global|2/3|2/3|2/3|2/2|TPT|11/24|0/8|
|median_only|1/3|1/3|1/3|1/2|TTT|7/24|0/8|
|no_adapt|2/3|2/3|2/3|2/2|TPT|9/24|0/8|
|no_repeat|2/3|2/3|2/3|2/2|TPT|9/24|0/8|
|only_amp|2/3|2/3|2/3|2/2|TPT|8/24|0/8|
|only_kin|1/3|1/3|1/3|1/2|TPP|12/24|0/8|
|only_rel|1/3|1/3|1/3|1/2|TTT|10/24|0/8|
|only_time|2/3|2/3|2/3|2/2|PPT|8/24|0/8|
|sensor_0|2/3|2/3|2/3|2/2|PPT|9/24|0/8|
|sensor_1|2/3|2/3|2/3|2/2|TPT|9/24|0/8|
|sensor_2|2/3|2/3|2/3|2/2|PPT|11/24|0/8|
|sensor_3|2/3|2/3|2/3|2/2|TPT|8/24|0/8|
|sensor_4|2/3|2/3|2/3|2/2|PPT|12/24|0/8|
|uniform|2/3|2/3|2/3|2/2|TPT|8/24|0/8|
|v4_only|1/3|1/3|1/3|1/2|TTT|10/24|0/8|
|L1|1/3|1/3|1/3|1/2|TTT|8/24|0/8|
|L1_level|1/3|1/3|1/3|1/2|TTT|10/24|0/8|
|L1_shape|1/3|1/3|1/3|0/2|DTP|7/24|0/8|

## 19/12

|Lượt|Q|A0|A1|A2|A3|Gas|Q ≥ 2|
|---|---|---|---|---|---|---|---|
|D1|1.53|2.49|0.27|0.38|2.48|1.53|Không|
|P1|2.08|3.09|2.08|0.88|28.16|1.87|Có|
|T1|1.91|1.91|1.75|1.50|3.77|2.10|Không|
|D2|4.17|1.11|7.40|3.38|31.39|4.17|Có|
|P2|2.41|4.05|2.41|0.50|2.61|1.19|Có|
|P3|4.12|0.86|11.84|4.12|16.06|3.24|Có|
|D3|3.26|3.26|2.18|2.50|8.58|7.87|Có|
|P4|1.54|0.52|1.84|0.50|1.54|5.15|Không|
|T2|6.85|6.85|8.08|5.50|11.73|4.21|Có|

### Mọi thời điểm khóa chuẩn còn đủ người kiểm tra

|Số lượt đăng ký|Chuẩn L2|Thử theo giờ|Gallery|V4|K1|G|E|Siam|J3|L1|
|---|---|---|---|---|---|---|---|---|---|---|
|3|D1 P1 T1|D2 P2 P3 D3 P4 T2|PDPPDT|PPPPDT|PDPPDT|PPPPDT|PDTPDT|PPTTTT|PDTTDP|PDTPPD|
|4|D2 P1 T1|P2 P3 D3 P4 T2|PDDTT|PDDTT|PDDTT|PTDTT|PTDTT|PTTTT|TTTTD|TTDDD|
|5|D2 P2 T1|P3 D3 P4 T2|TDTT|DDTT|TDTT|DDPT|TDPT|TPPT|TTTD|TDDD|
|6|D2 P2 T1|D3 P4 T2|DTT|DTT|DTT|DPT|DPT|PPT|TTD|DDD|

### Chọn hai lượt Q cao nhất mỗi người rồi đảo vai trò

|Chuẩn|Thử|Chuẩn đo trước cả ba|Gallery|V4|K1|G|E|Siam|J3|L1|
|---|---|---|---|---|---|---|---|---|---|---|
|D2 P3 T2|D3 P2 T1|Không|DTT|DTT|DTT|DTT|DPT|TTP|TPP|DPP|
|D2 P3 T1|D3 P2 T2|Không|DPT|DPT|DPT|DPT|DPP|TPT|TTD|DPP|
|D2 P2 T2|D3 P3 T1|Không|DTT|DDT|DTT|DDT|DTT|TDD|TDP|DTT|
|D2 P2 T1|D3 P3 T2|Có|DTT|DDT|DTT|DDT|DTT|PTT|TTD|DTD|
|D3 P3 T2|D2 P2 T1|Không|DTT|DTT|DTT|DTT|DPT|PTP|PPP|DPP|
|D3 P3 T1|D2 P2 T2|Không|DPT|DPT|DPT|DPT|DPP|PDD|PTD|DPP|
|D3 P2 T2|D2 P3 T1|Không|DTT|DTT|DTT|DTT|DTT|TTT|PPP|DTT|
|D3 P2 T1|D2 P3 T2|Không|DTT|DDT|DTT|DDT|DDT|TTD|TTD|DTD|

### So trên cùng truy vấn sau khi khóa bộ chuẩn

Các cột đầu, Q cao nhất, L2 dùng cùng lượt thử **D3 P4 T2**. Chuẩn đầu là D1 P1 T1, Q cao nhất là D2 P3 T1, L2 là D2 P2 T1. Cột Q ≥ 2 chỉ chấm các truy vấn D3 T2. Hai cột cuối tính trên tám cách đảo vai trò ở bảng trên.

|Cấu hình|Đầu|Q cao nhất|L2|L2 và thử Q ≥ 2|Dự đoán L2|Đảo vai|Trọn bộ|
|---|---|---|---|---|---|---|---|
|Gallery|1/3|2/3|2/3|2/2|DTT|18/24|2/8|
|V4|1/3|2/3|2/3|2/2|DTT|18/24|2/8|
|Siam|1/3|1/3|2/3|1/2|PPT|4/24|0/8|
|Proto|1/3|2/3|2/3|2/2|DTT|18/24|2/8|
|Multi|2/3|1/3|1/3|1/2|DDD|11/24|0/8|
|Near|1/3|1/3|1/3|1/2|DDD|13/24|0/8|
|Fusion|1/3|1/3|2/3|2/2|DTT|16/24|0/8|
|D|2/3|1/3|1/3|1/2|DDD|11/24|0/8|
|E|1/3|1/3|3/3|2/2|DPT|18/24|2/8|
|F|2/3|1/3|2/3|2/2|DDT|11/24|0/8|
|G|1/3|2/3|3/3|2/2|DPT|18/24|2/8|
|J3|0/3|0/3|0/3|0/2|TTD|3/24|0/8|
|K1|1/3|2/3|2/3|2/2|DTT|18/24|2/8|
|K2|1/3|1/3|2/3|2/2|DTT|19/24|3/8|
|K2_mix|1/3|2/3|2/3|2/2|DTT|17/24|2/8|
|K3|2/3|1/3|2/3|2/2|DDT|14/24|0/8|
|K3_prior|1/3|2/3|2/3|2/2|DTT|20/24|4/8|
|Amp|1/3|2/3|2/3|2/2|DTT|18/24|2/8|
|Corr|2/3|1/3|1/3|0/2|PPP|2/24|0/8|
|DTW|2/3|1/3|1/3|1/2|DDD|8/24|0/8|
|D_base|2/3|1/3|1/3|1/2|DDD|11/24|0/8|
|D_drift|2/3|1/3|1/3|1/2|DDD|11/24|0/8|
|D_no_A0|2/3|1/3|2/3|2/2|DDT|16/24|0/8|
|D_no_A1|1/3|1/3|1/3|1/2|DDD|11/24|0/8|
|D_no_A2|1/3|1/3|1/3|1/2|DDD|12/24|0/8|
|D_no_A3|2/3|1/3|1/3|1/2|DDD|10/24|0/8|
|D_no_Gas|2/3|1/3|1/3|1/2|DDD|12/24|0/8|
|D_weight|2/3|1/3|1/3|1/2|DDD|11/24|0/8|
|E_drift|1/3|2/3|2/3|2/2|DTT|18/24|2/8|
|E_weight|1/3|2/3|3/3|2/2|DPT|18/24|2/8|
|F2|0/3|1/3|1/3|1/2|DTD|10/24|0/8|
|F_change|1/3|1/3|1/3|1/2|DDP|8/24|0/8|
|F_exp|1/3|1/3|1/3|1/2|DTD|5/24|0/8|
|F_wait|1/3|1/3|1/3|1/2|DTD|4/24|0/8|
|G_dot|1/3|2/3|3/3|2/2|DPT|18/24|2/8|
|LR36|1/3|1/3|1/3|1/2|TTT|9/24|0/8|
|NN36|1/3|1/3|2/3|2/2|DTT|10/24|0/8|
|RH|0/3|0/3|0/3|0/2|TTD|3/24|0/8|
|RawChannel|1/3|1/3|1/3|1/2|DDD|8/24|0/8|
|RawCorr|1/3|0/3|1/3|0/2|TPP|2/24|0/8|
|RawDTW|1/3|1/3|2/3|2/2|DDT|16/24|0/8|
|RawNear|1/3|1/3|2/3|2/2|DDT|11/24|0/8|
|RawNorm|1/3|1/3|1/3|1/2|DTD|10/24|0/8|
|RawScale|1/3|1/3|2/3|1/2|DPD|10/24|0/8|
|RawShape|1/3|1/3|2/3|2/2|DDT|16/24|0/8|
|RawWaitScale|1/3|1/3|2/3|1/2|DPD|10/24|0/8|
|RawWaitShape|2/3|1/3|1/3|1/2|DDD|8/24|0/8|
|SVM|1/3|1/3|2/3|2/2|DTT|10/24|0/8|
|SVM_aug|1/3|1/3|1/3|0/2|PPP|7/24|0/8|
|Shape|2/3|1/3|2/3|2/2|DDT|15/24|0/8|
|Siam17|1/3|1/3|1/3|0/2|PPP|2/24|0/8|
|Siam27|1/3|1/3|1/3|1/2|TTT|4/24|0/8|
|Siam7|1/3|1/3|1/3|0/2|PPP|0/24|0/8|
|Slope|1/3|1/3|1/3|1/2|DDD|9/24|0/8|
|TemplateCos|2/3|1/3|1/3|1/2|DDD|8/24|0/8|
|TemplateSVM|2/3|1/3|1/3|1/2|DDD|8/24|0/8|
|Time|1/3|2/3|2/3|2/2|DTT|18/24|2/8|
|V1|0/3|1/3|1/3|0/2|TPD|4/24|0/8|
|V3|2/3|1/3|2/3|2/2|DDT|14/24|0/8|
|audit_scale|0/3|0/3|0/3|0/2|TTD|8/24|0/8|
|drop_amp|1/3|0/3|0/3|0/2|TTD|3/24|0/8|
|drop_kin|0/3|0/3|0/3|0/2|TTD|3/24|0/8|
|drop_rel|0/3|0/3|0/3|0/2|TTD|6/24|0/8|
|drop_time|1/3|0/3|0/3|0/2|TTD|3/24|0/8|
|euclidean|1/3|1/3|1/3|0/2|PPP|4/24|0/8|
|features36|1/3|1/3|2/3|2/2|DTT|10/24|0/8|
|fixed|1/3|2/3|2/3|2/2|DTT|18/24|2/8|
|global|1/3|0/3|0/3|0/2|TTD|3/24|0/8|
|median_only|1/3|2/3|2/3|2/2|DTT|18/24|2/8|
|no_adapt|1/3|0/3|0/3|0/2|TTD|3/24|0/8|
|no_repeat|1/3|0/3|0/3|0/2|TTD|3/24|0/8|
|only_amp|0/3|1/3|1/3|1/2|DTD|7/24|0/8|
|only_kin|1/3|0/3|1/3|1/2|PTT|7/24|0/8|
|only_rel|2/3|0/3|0/3|0/2|TTD|3/24|0/8|
|only_time|0/3|1/3|2/3|1/2|DPD|9/24|0/8|
|sensor_0|1/3|0/3|0/3|0/2|TTD|6/24|0/8|
|sensor_1|0/3|0/3|0/3|0/2|TTD|3/24|0/8|
|sensor_2|0/3|1/3|1/3|1/2|DTD|9/24|0/8|
|sensor_3|1/3|0/3|0/3|0/2|TTD|3/24|0/8|
|sensor_4|0/3|0/3|1/3|0/2|TPD|3/24|0/8|
|uniform|1/3|0/3|0/3|0/2|TTD|3/24|0/8|
|v4_only|1/3|2/3|2/3|2/2|DTT|18/24|2/8|
|L1|1/3|1/3|1/3|1/2|DDD|14/24|0/8|
|L1_level|1/3|1/3|2/3|1/2|DPD|6/24|0/8|
|L1_shape|1/3|1/3|1/3|1/2|DDP|15/24|0/8|
