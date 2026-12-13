# RoboNose — Báo cáo tổng quan và khảo sát AI

Tổng hợp ngày **06/12/2026**. Báo cáo ghi lại hai bài toán đã khảo sát trên RoboNose S3: **đối sánh hai lượt đo theo người** và **phát hiện có cà phê**. Mỗi bảng giữ nguyên tập mẫu, giao thức và mẫu số của phép đo. Các chỉ số trên archive tháng 11, hardware và dữ liệu 1–4/12 có ý nghĩa riêng theo cách chọn mẫu và kho tham chiếu.

Ảnh V5 nằm trong thư mục model. Các ảnh khảo sát 7/11 và một số CSV đối chiếu nằm trong các thư mục dữ liệu cục bộ. Để mở những liên kết này trên bản clone khác, cần có các tệp tương ứng.

- [Quy trình chung, cảm biến và kiểm tra dữ liệu](#2-quy-trình-từ-dữ-liệu-thô-đến-kết-quả) · [Công thức tiền xử lý](#3-tiền-xử-lý-dữ-liệu-theo-từng-bước) · [Kiến trúc và huấn luyện](#4-kiến-trúc-ai-và-đầu-ra)
- [MLP V5, kiến trúc và 10 mẫu trước/sau](#v5) · [Phân tích lỗi V5](#khuyet-diem-v5) · [Dữ liệu V3 đã lọc](#loc-du-lieu-v3)
- [Khảo sát drift cảm biến từ 25/11 và phương án bù](#drift-tu-25-11)
- [V1–V5 tháng 12](#doi-sanh-v1-v5) · [Điểm từng người và từng cặp](#cap-theo-nguoi) · [Rà soát toàn bộ V1](#ra-soat-v1-thang-12)
- [Kết quả nhận diện và cà phê tháng 11](#5-kết-quả-thực-nghiệm-theo-bốn-nội-dung) · [Quy trình dùng model trên dashboard](#6-suy-luận-đánh-giá-và-sử-dụng-trên-dashboard) · [Khảo sát 7/11](#khao-sat-07-11)

<a id="cac-model"></a>

## Các model và tiền xử lý tương ứng

| Phiên bản | Đối sánh người | Phát hiện cà phê và các hướng khảo sát |
| --- | --- | --- |
| **V1** | QC theo pha → trung vị 30 điểm nền cuối → trừ nền A0–A3 và RH, log tỷ số cho BME gas → chuẩn hóa theo scaler đã học → ResCNN64 → cosine. Web lấy checkpoint này theo cấu hình mặc định của nhánh hiện tại. | Bộ nhận diện cà phê đời đầu khảo sát phần trăm thay đổi của A1 và BME gas. |
| **V2** | Giữ CNN V1. MLP dùng 36 đặc trưng từ toàn bộ 60 giây baseline để ước lượng offset và slope. Đã thử cả bù xu hướng và bù bằng blank cùng phiên. | Logistic Regression trên 15 đặc trưng A1–A3 theo phần trăm thay đổi so với trung vị nền. Có đối chứng trọng số cảm biến, SVM, LDA, Extra Trees và CNN. |
| **V3** | Thêm lọc 3 điểm `light3` trên exposure đã chuẩn hóa và fit lại bộ hiệu chỉnh. Có đối chứng Savitzky–Golay. | Lọc từng pha A1–A3 trước khi trích 15 đặc trưng và fit lại Logistic. |
| **V4** | Dùng chung CNN cho ba nhánh V1/V2/V3. Điểm tổng là cosine có trọng số 0,60 / 0,20 / 0,20. | Thử gộp logit ba nhánh với trọng số 0,10 / 0,45 / 0,45. Dashboard cũng có phép chấm riêng cho Logistic Regression, Random Forest và SVM chung 15 đặc trưng A1–A3. |
| **V5** | Trung vị 30 điểm nền cuối, `light3`, 48 đặc trưng baseline và MLP 48 → 16 → 12. Bản `frozen_guard` giới hạn mức hiệu chỉnh theo MAD rồi dùng ResCNN64 đóng băng. Đã khảo sát fine-tune, head riêng và 36 đặc trưng exposure. | Bộ thử nghiệm V5 trong kho này đánh giá đối sánh người. |

[Checkpoint V1](models/rescnn64/20261119_053351_6b8717/artifact.json) · [Checkpoint V2](models_v2/baseline_corrector_grouped.pt) · [Checkpoint V3](models_v3/identity_corrector.pt) · [Checkpoint V4](models_v4/identity_ensemble.pt) · [Checkpoint V5](models_v5/bao_cao/final/model_v5_final.pt) · [Cấu hình web](configs/run.json)

## Kết quả chính theo từng phép chấm

| Phép chấm | Kết quả |
| --- | --- |
| **Archive 9–20/11, Top-1 khác ngày** | V4 đạt 54/76 lượt, so với V1 48/76, V2 50/76 và V3 47/76. Tập này dùng để chọn cấu hình. |
| **Hardware tháng 11, Top-1 khác phiên, 13 lượt** | V2 và V3 đạt 8/13, V1 và V4 đạt 7/13. |
| **Ngày 1–4/12, Top-1 khác phiên, 18 truy vấn** | V1 đạt 2/18. V2 đến V5 cùng đạt 3/18. Cả năm bản đạt 2/4 ở phép xác minh ngày 4/12. |
| **Ngày 1–4/12, lọc cặp khác phiên tại cosine ≥ 0,80** | V5 có 11/38 cặp cùng người và 168/764 cặp khác người vượt ngưỡng. V2 lần lượt có 7/38 và 112/764. 0,80 là mốc mô tả khảo sát. |
| **Ba lượt Tài `72e8f501`, `031ec545`, `2c98945e`** | V5 cho ba điểm cặp 0,85656, 0,86409 và 0,80818. Đây là kết quả của ba lượt cụ thể. |
| **36 đặc trưng exposure, benchmark V5** | Đạt 6/18 Top-1 khác phiên và 3/4 xác minh tháng 12. Kết quả trên archive tháng 11 là 8/47, trong khi checkpoint V5 đạt 39/47. |
| **Cà phê, validation khác ngày** | Logistic V2, Logistic V3 và thử nghiệm ensemble V4 lần lượt đạt balanced accuracy 71,8%, 71,8% và 69,8% trong cùng phép so. |

## Cách đọc các chỉ số

- **Top-1** đếm truy vấn có mẫu đúng ở hạng đầu. **MRR** là trung bình nghịch đảo hạng của mẫu đúng đầu tiên.
- **Cosine** là điểm giữa hai embedding. **AUC cặp** đo khả năng xếp cặp cùng người cao hơn cặp khác người. Các cặp có thể dùng chung lượt đo.
- **Balanced accuracy** là trung bình recall hai lớp. Nhóm âm quy ước trong khảo sát cà phê có lượt mang tên người. Phạm vi nhãn được ghi tại từng bảng.
- Web dùng V1 làm model mặc định trong cấu hình hiện hành và cung cấp tùy chọn V2–V4 ở trang đối sánh. V5 được chấm ngoại tuyến bằng các script trong `models_v5`.

<a id="drift-tu-25-11"></a>

## Khảo sát drift cảm biến từ 25/11

Rà dữ liệu ngày **08/12/2026**. Lượt đủ chuẩn mới nhất là ngày **04/12**. Thay đổi rõ nhất là **mức nền A0, A2 và A3 đổi mạnh giữa hai giai đoạn**. Drift trên 5% trong một lượt xuất hiện ở vài ca riêng. Hai hiện tượng cần cách bù riêng.

### Phạm vi và cách đo

Quét các lượt hardware trong `data/` và `data/hardware/`. Lấy ngày từ `started_at` và gộp bản sao theo UUID cùng SHA-256 raw. Có **107/113 lượt** đủ điều kiện trong nhóm **9–23/11** và **67/72 lượt** trong nhóm **25/11–4/12**, lần lượt thuộc **22** và **15** phiên. Các lượt bị loại có trạng thái `ABORTED` hoặc `ERROR`. Mỗi lượt được chấm có đúng 60 điểm BASELINE khoảng 1 Hz, cả năm kênh điện áp/gas hợp lệ và cấu hình tương thích ResCNN64.

- **Drift cuối BASELINE** dùng chỉ số QC hiện tại trên 30 điểm cuối từng kênh `100 × max(60 × |slope OLS|, max − min) / median`. Chỉ số gồm xu hướng tuyến tính và biên độ trong cửa sổ.
- **Drift ngay trước EXPOSURE** dùng chỉ số trên cửa sổ 30 giây trước điểm exposure đầu tiên, với ít nhất 24 điểm hợp lệ thuộc BASELINE hoặc WAIT_EXPOSURE. Cả 67 lượt gần đây có cửa sổ này trên đường khí `SAMPLE` theo log lệnh.
- **Lệch mức trước EXPOSURE** tính bằng `100 × (median_pre / median_baseline − 1)`. Bảng đếm lượt có ít nhất một trong năm kênh vượt **5%**. [QC hiện tại](robonose_s3/rescnn64.py#L77)

| Ngày | Lượt đủ chuẩn | Drift cuối BASELINE >5% | Drift ngay trước EXPOSURE >5% | Lệch mức trước EXPOSURE >5% |
| --- | ---: | ---: | ---: | ---: |
| **9–23/11** | **107** | **6** | **8** | **22** |
| 25/11 | 14 | 1 | 0 | 2 |
| 27/11 | 0 | — | — | — |
| 30/11 | 5 | 0 | 0 | 0 |
| 01/12 | 17 | 0 | 0 | 0 |
| 02/12 | 5 | 0 | 0 | 0 |
| 03/12 | 9 | 0 | 0 | 0 |
| 04/12 | 17 | 1 | 0 | 2 |
| **25/11–4/12** | **67** | **2** | **0** | **4** |

Ngày **27/11** có tám phiên duy nhất, đều dừng lỗi trước BASELINE. Hai phiên có dữ liệu MONITOR rồi báo lỗi liên tiếp trên bus ADS1115. BME688 vẫn báo `OK` ở các dòng MONITOR đó. Sáu phiên còn lại ghi lỗi MCU đã chốt lúc khởi động và không có dòng đo. [Phiên lỗi ADS 21:26](data/2026-11-27/Phien_212602_2026-11-27_499c238b434e/session/metadata.json) · [Phiên lỗi ADS 21:37](data/2026-11-27/Phien_213750_2026-11-27_12366cf81930/session/metadata.json)

### Đổi mức nền giữa hai giai đoạn

Mỗi ô là trung vị theo lượt của trung vị 30 điểm cuối BASELINE.

| Kênh | 9–23/11 | Riêng 23/11 | Riêng 25/11 | 25/11–4/12 |
| --- | ---: | ---: | ---: | ---: |
| A0 · TGS2602 | 0,12 V | 0,12 V | 1,39 V | 1,35 V |
| A1 · MQ3 #1 | 0,44 V | 0,52 V | 0,58 V | 0,45 V |
| A2 · MQ135 #2 | 0,28 V | 0,31 V | 0,19 V | 0,17 V |
| A3 · MQ3 #2 | 0,64 V | 0,62 V | 2,17 V | 1,96 V |
| BME688 gas | 86,0 kΩ | 93,2 kΩ | 76,2 kΩ | 70,0 kΩ |

Khoảng nền **A0** từ **0,10–0,17 V** lên **1,26–1,68 V**, **A3** từ **0,55–0,79 V** lên **1,81–2,28 V**, **A2** từ **0,26–0,33 V** xuống **0,17–0,19 V**. Đổi mức đã xuất hiện ở cả bốn phiên có lượt đủ chuẩn ngày 25/11. Hai phiên đại diện trước và sau mốc ghi cùng map kênh, hệ số ADC, PWM 80% và profile BME. Phần cấu hình thiết bị chỉ khác ở ba thời lượng pha được bổ sung vào log. Cần nhật ký phần cứng để xác nhận có thay module, dây, nguồn hoặc điều kiện buồng đo hay không. [Dữ liệu 23/11](data/2026-11-23/) · [Dữ liệu 25/11](data/2026-11-25/) · [Bản lưu hardware 25/11](data/hardware/2026-11-25/)

V1 và V5 đã trừ mốc của từng lượt trên kênh điện áp. Phép trừ xử lý lệch cộng thuần túy. Nếu độ nhạy đổi theo mức nền, biên độ đáp ứng sau trừ vẫn có thể lệch khỏi tập học. V5 còn đưa mức nền tuyệt đối theo từng cửa sổ vào MLP. Đây là một đường ảnh hưởng cần đo bằng benchmark.

### Trôi trong lượt và lệch trong lúc chờ

- **A1** tạo cả hai cảnh báo cuối BASELINE. Tài ngày 25/11 `215e0f49` có chỉ số **9,42%**, biên độ **9,13%**. Tài ngày 4/12 `031ec545` có biên độ **5,74%** và thành phần độ dốc **1,73%/phút**. Ngay trước exposure, chỉ số A1 của hai lượt hạ xuống **1,12%** và **0,31%**. Dấu hiệu này ủng hộ việc đo lại độ ổn định sát exposure trước khi bù dốc. [Raw 25/11](data/hardware/2026-11-25/Phien_154212_2026-11-25_30ba46bd82aa/trials/Tai_F209_160035_2026-11-25_215e0f49a0ce/raw.csv) · [Raw 4/12](data/2026-12-04/Phien_125145_2026-12-04_7e9733b94a50/trials/Tai_xacminh_01_162746_2026-12-04_031ec545959e/raw.csv)
- **BME688 gas** tạo cả bốn ca lệch trong lúc chờ. Hai lượt Phúc ngày 25/11 giảm **7,96%** và **5,31%**, hai lượt Phúc ngày 4/12 giảm **7,21%** và **7,04%**. RH ở bốn lượt tăng **1,69–2,35 điểm %RH**. Tương quan Pearson giữa mức lệch gas và đổi RH trên 67 lượt là khoảng **−0,85**. Năm lượt mang tên `kk_phongTai` chỉ lệch gas **+0,10% đến +0,93%** qua đoạn chờ. Cần blank cùng phiên và cùng thao tác với các lượt Phúc để phân biệt ảnh hưởng RH, môi trường và khả năng tín hiệu mẫu đã xuất hiện sớm. [Raw Phúc 25/11](data/hardware/2026-11-25/Phien_154212_2026-11-25_30ba46bd82aa/trials/Phuc_F209_160645_2026-11-25_cab3718d4a15/raw.csv) · [Raw Phúc 4/12](data/2026-12-04/Phien_125145_2026-12-04_7e9733b94a50/trials/Phuc_xacminh_01_162028_2026-12-04_ee5096a8ac02/raw.csv) · [Raw không khí 4/12](data/2026-12-04/Phien_083606_2026-12-04_995a9959c8e7/trials/kk_phongTai_084833_2026-12-04_31061f4077e3/raw.csv)

### Phương án bù để thử tiếp

1. **Ưu tiên A0/A2/A3.** Rà phần cứng và thu blank cùng điều kiện. Trong benchmark, so `x − b`, `x/b − 1` và `ln(x/b)` trên kênh dương. Thử riêng một nhánh V5 bỏ mức nền tuyệt đối khỏi đầu vào MLP. Fit scaler chỉ trên tập train của từng lần chia ngày hoặc phiên. Chấm riêng lượt cùng giai đoạn và lượt đối chiếu qua mốc 25/11.
2. **Với BME gas, thử đổi mốc trước khi thêm bù dốc.** Giữ công thức `ln(R_exp/b)`. So trung vị cuối BASELINE với trung vị cửa sổ sát exposure. Chỉ dùng cửa sổ sát exposure khi có đủ điểm hợp lệ, cùng đường khí và xác nhận mẫu chưa ảnh hưởng cửa sổ đó. Nếu mốc mới không đạt, giữ mốc BASELINE và ghi cờ QC. Chỉ fit bù RH trên blank cùng profile, sau đó kiểm tra trên blank của phiên giữ riêng.
3. **Bù dốc khi xu hướng còn tiếp diễn.** Ước lượng Theil–Sen từ đoạn nền sạch, kiểm tra xu hướng ở hai cửa sổ liên tiếp và giới hạn mức ngoại suy theo blank. Chấm mức tín hiệu dư trên blank, độ giữ đáp ứng mẫu, Top-1 khác phiên và tỷ lệ nhầm cặp. Dùng V5 hiện tại làm đối chứng. [Tiền xử lý V5](models_v5/preprocessing.py)

Khảo sát chỉ đọc dữ liệu và đo độ lệch. Các phương án bù chưa được triển khai hoặc chấm hiệu quả.

## Quy trình hệ thống và khảo sát tháng 11

Phần dưới giữ phạm vi của báo cáo hệ thống tháng 11, gồm validation archive, tập demo và các lượt hardware. Khảo sát tháng 12 và phần V5 nằm ở các mục tiếp theo.

Tài liệu mô tả một quy trình xử lý thống nhất từ lượt đo cảm biến đến kết quả đối sánh người và phát hiện cà phê. Quy trình gồm **thu và tổ chức dữ liệu → kiểm tra chất lượng → tiền xử lý → suy luận AI → đối chiếu nhãn và đánh giá → hiển thị kết quả**. Cấu hình V4 khảo sát ở phần này dùng ResCNN64 với hiệu chỉnh theo baseline, làm mịn nhẹ và kết hợp biểu diễn. Phát hiện cà phê so sánh ba thuật toán trên cùng bộ đặc trưng.

## 1. Dữ liệu và mục tiêu đầu ra

### 1.1. Đơn vị dữ liệu và cảm biến

Một mẫu tương ứng một lượt đo có UUID bất biến, được lưu trong `raw.csv` và `metadata.json`. Dữ liệu ghi theo thời gian, kèm nhãn pha và các cờ trạng thái. Tại tần số 1 Hz, lượt chuẩn có **60 giây BASELINE**, **120 giây EXPOSURE** và **60 giây RECOVERY**. Baseline và exposure đều đo qua đầu lấy mẫu. Recovery đo qua khí lọc. Đầu vào AI sử dụng baseline và exposure.

| Kênh | Cảm biến và đại lượng | Dùng cho đối sánh người | Dùng cho ba model cà phê |
| --- | --- | :---: | :---: |
| A0 | TGS2602 · điện áp V | ✓ | |
| A1 | MQ3 #1 · điện áp V | ✓ | ✓ |
| A2 | MQ135 #2 · điện áp V | ✓ | ✓ |
| A3 | MQ3 #2 · điện áp V | ✓ | ✓ |
| BME688 gas | Điện trở Ω | ✓ | |
| BME688 RH | Độ ẩm tương đối % | ✓ | |

ADS1115 dùng hệ số `0,0001875 V/count` và hệ số chia áp 1. Cấu hình đầu vào bộ mã hóa yêu cầu bơm 80%, tần số 1 Hz và profile BME688 với gia nhiệt yêu cầu 300 °C trong 100 ms, oversampling T×2, H×2, P×4. [Cấu hình tương thích](models/rescnn64/20261119_053351_6b8717/artifact.json)

### 1.2. Quy mô dữ liệu và nguồn kết quả

| Phạm vi | Tổng lượt | Mẫu hợp lệ cà phê | Có CF | Không CF | Số ngày có phiên hoặc mẫu |
| --- | ---: | ---: | ---: | ---: | ---: |
| Toàn bộ `data` từ 07/11, tính mỗi UUID một lần | 140 | 133 | 22 | 111 | 11 |
| Riêng `data/hardware` | 83 | 78 | 7 | 71 | 6 |

Số liệu kiểm kê cập nhật ngày **28/11/2026**. Kho toàn bộ data có sáu lượt ABORTED và một lượt ERROR. Có 83 lượt được lưu bản sao ở cả trong và ngoài hardware. Ngày 27/11 có phiên lỗi và chưa tạo lượt mẫu. Ngày ghi trong metadata được dùng để thống kê. Coffee và NoCoffee trong bảng dùng quy ước **tên chứa CF không phân biệt hoa thường là nhãn dương**, các tên còn lại là nhãn âm.

Các artifact huấn luyện hiện tại được tạo từ tập dữ liệu tại thời điểm fit. Bộ hiệu chỉnh người học trên **93 lượt, 9 nhãn** trong khoảng 09–20/11. Các model cà phê học trên **141 lượt**, gồm 32 nhãn cà phê và 109 nhãn âm trong 10 ngày. Quy tắc gán nhãn train cà phê nhận thêm từ khóa coffee, cà phê và các tên quy ước đã biết. Số mẫu của snapshot huấn luyện và số mẫu hiện còn trên đĩa phản ánh hai thời điểm khác nhau. Các bảng ở mục 5 ghi rõ nguồn của từng phép chấm. [Snapshot người](models_v4/identity_report.json) · [Snapshot cà phê](robonose_s3/coffee_detection/ml_report.json)

## 2. Quy trình từ dữ liệu thô đến kết quả

```mermaid
flowchart TB
    RAW["Lượt đo · raw.csv và metadata.json"] --> QC["1. Kiểm tra chất lượng và tách hai pha"]
    subgraph PRE["TIỀN XỬ LÝ DỮ LIỆU"]
        QC --> BASE["2. Tính mốc nền và đáp ứng exposure"]
        BASE --> SCALE["3. Chuẩn hóa tensor người · 6 × 120"]
        QC --> CONTEXT["4. Toàn bộ baseline · 6 × 60 → 36 đặc trưng"]
        SCALE --> A["Biểu diễn A · Đáp ứng chuẩn hóa"]
        SCALE --> B["5. MLP dự đoán đường bù theo baseline"]
        CONTEXT --> B
        SCALE --> SM["6. Làm mịn nhẹ exposure · bộ lọc 3 điểm"]
        SM --> C["7. MLP hiệu chỉnh tín hiệu đã làm mịn"]
        CONTEXT --> C
        BASE --> FEAT["Cà phê · A1–A3 → 15 đặc trưng"]
        FEAT --> STD["StandardScaler cho Logistic và SVM"]
    end
    subgraph AI["KIẾN TRÚC SUY LUẬN"]
        A --> CNN["8. ResCNN64 dùng chung trọng số · ba embedding 64 chiều"]
        B --> CNN
        C --> CNN
        CNN --> FUSE["9. Ghép có trọng số → embedding 192 chiều"]
        FEAT --> RF["Random Forest"]
        STD --> LR["Logistic Regression"]
        STD --> SVM["SVM RBF"]
    end
    FUSE --> RANK["10. Cosine và xếp hạng ứng viên khác mẫu truy vấn"]
    RF --> COFFEE["Ba kết quả có hoặc không có cà phê"]
    LR --> COFFEE
    SVM --> COFFEE
    RANK --> EVAL["11. Đối chiếu nhãn và tính chỉ số đánh giá"]
    COFFEE --> EVAL
    EVAL --> UI["12. Hiển thị dashboard và báo cáo"]
    classDef data fill:#E0F2FE,stroke:#0284C7,color:#0C4A6E;
    classDef prep fill:#EDE9FE,stroke:#7C3AED,color:#4C1D95;
    classDef learned fill:#FFEDD5,stroke:#EA580C,color:#7C2D12;
    classDef model fill:#DCFCE7,stroke:#16A34A,color:#14532D;
    classDef output fill:#FEF3C7,stroke:#D97706,color:#78350F;
    class RAW data;
    class QC,BASE,SCALE,CONTEXT,A,SM,FEAT,STD prep;
    class B,C learned;
    class CNN,FUSE,RF,LR,SVM model;
    class RANK,COFFEE,EVAL,UI output;
```

Sơ đồ trình bày các thành phần của cùng hệ thống. Hai đầu ra sử dụng bộ kênh và cách tính mốc nền phù hợp với từng bài toán. Các mục sau quy định chính xác từng phép biến đổi.

## 3. Tiền xử lý dữ liệu theo từng bước

### 3.1. Bước 1 — Kiểm tra chất lượng và tách pha

| Kiểm tra | Đối sánh mùi người | Phát hiện cà phê |
| --- | --- | --- |
| Điều kiện của lượt | Schema `robonose.dataset.v1`, trạng thái `COMPLETE`, có UUID lượt, UUID phiên, thời gian bắt đầu và cấu hình tương thích checkpoint. | Lượt huấn luyện được chọn theo điều kiện ở mục 1.2. Bộ trích đặc trưng kiểm tra trực tiếp độ phủ và chất lượng từng tín hiệu cần dùng. |
| Thời gian | Đúng **60 điểm BASELINE** và **120 điểm EXPOSURE**. Thời gian monotonic tăng nghiêm ngặt trên cả lượt. Khoảng giữa hai điểm trong mỗi pha nằm trong **1 ± 0,1 giây**. | Thời gian trong pha hữu hạn, không giảm. Khoảng giữa hai dòng thô liên tiếp và giữa hai điểm hợp lệ liên tiếp tối đa **3 giây**. |
| Giá trị hợp lệ | Cả sáu kênh đủ điểm hợp lệ và hữu hạn. Bốn điện áp và điện trở gas phải dương. RH nằm trong **0–100%**. Kênh điện áp hoặc gas phẳng suốt EXPOSURE làm lượt bị loại. | Mỗi kênh có ít nhất **90% điểm hợp lệ** trong từng pha. Độ phủ từ điểm hợp lệ đầu đến cuối ít nhất **50 giây ở BASELINE** và **105 giây ở EXPOSURE**. |
| Cờ thiết bị | Kiểm tra trạng thái đọc `OK`, cờ `fresh`, `valid` và các cờ chất lượng `NEGATIVE`, `ADC_LIMIT`. BME688 gas yêu cầu thêm `gas_valid`, `heater_stable` và `new_data`. | Điểm được đưa vào đặc trưng khi trạng thái đọc là `OK`, giá trị hữu hạn và các cờ `fresh`, `valid` đạt. Với BME688 gas, kiểm tra thêm `gas_valid`, `heater_stable` và `new_data`. |

Ở tác vụ đối sánh, hệ thống tính độ trôi cho năm kênh điện áp và gas trên **30 điểm cuối BASELINE**. Chỉ số theo từng kênh là `100 × max(60 × |độ dốc|, max − min) / trung vị`. Cấu hình đang dùng ghi cảnh báo khi chỉ số vượt **5%**. Nếu có ít nhất **24 điểm** từ BASELINE và WAIT_EXPOSURE trong 30 giây ngay trước EXPOSURE, hệ thống kiểm tra thêm độ trôi và cảnh báo khi trung vị trước exposure lệch hơn **5%** so với mốc nền. Những điểm EXPOSURE nằm qua thời điểm đổi ngữ cảnh cũng được đánh dấu. Các dòng WAIT_EXPOSURE phục vụ kiểm tra chất lượng.

Giá trị thiếu giữ nguyên trong tệp thô. Ở tác vụ đối sánh, thiếu điểm bắt buộc làm lượt không đạt điều kiện đầu vào. Ở tác vụ cà phê, thống kê chỉ dùng điểm hợp lệ nếu kênh vẫn đủ độ phủ. Mọi thao tác làm mịn và biến đổi thực hiện trên dữ liệu đọc vào bộ nhớ. [Chuẩn bị tensor đối sánh](robonose_s3/rescnn64.py) · [Kiểm tra và trích tín hiệu cà phê](robonose_s3/coffee_detection/__init__.py)

### 3.2. Bước 2 — Chuyển exposure thành đáp ứng so với nền

Với đầu vào đối sánh người, lấy trung vị **30 điểm cuối BASELINE** trên mỗi kênh làm `b[c]`. Mốc này tóm tắt mức tín hiệu ngay cuối pha nền. Bốn điện áp và độ ẩm được biểu diễn bằng độ chênh với nền. Điện trở gas dùng log tự nhiên của tỷ số để biểu diễn thay đổi tương đối.

```text
d[c,t] = exposure[c,t] − b[c]        với A0, A1, A2, A3 và RH
d[c,t] = ln(exposure[c,t] / b[c])    với BME688 gas
```

Ví dụ minh họa, exposure A3 bằng `0,61200 V` và nền bằng `0,60675 V` cho đáp ứng `0,00525 V`. Giá trị nền được tính riêng cho mỗi lượt, nên các lượt đo có mức nền ban đầu khác nhau được biểu diễn theo thay đổi so với nền của chính lượt đó.

### 3.3. Bước 3 — Chuẩn hóa thang đo giữa các kênh

Tính `X[c,t] = (d[c,t] − center[c]) / scale[c]`. Hai tham số `center` và `scale` được nạp từ artifact của ResCNN64. Các tham số giữ cố định trong suy luận. Tensor đầu ra có kích thước **6 × 120**, thứ tự A0, A1, A2, A3, gas và RH. Với ví dụ A3 ở trên và tham số trong artifact, `X ≈ −0,22383`.

Việc chuẩn hóa đưa các đại lượng V, log tỷ số điện trở và phần trăm độ ẩm về thang dữ liệu mà CNN đã học. [Tham số từng kênh](models/rescnn64/20261119_053351_6b8717/model.json)

### 3.4. Bước 4 — Mã hóa diễn biến của toàn bộ baseline

Bổ sung thông tin diễn biến đường nền bằng **đủ 60 điểm trên cả sáu kênh**, ngoài mốc trung vị đã dùng ở bước 2.

1. Đọc ma trận baseline **6 × 60** theo đúng thứ tự kênh.
2. Chuyển riêng điện trở gas sang `ln(R)`.
3. Chia mỗi kênh thành sáu cửa sổ liên tiếp, mỗi cửa sổ 10 điểm.
4. Tính trung bình từng cửa sổ và nối theo kênh, thu được **36 đặc trưng**.
5. Chuẩn hóa 36 đặc trưng bằng trung bình và độ lệch chuẩn fit trên tập học của bộ hiệu chỉnh. Độ lệch chuẩn có cận dưới `10⁻⁶`.
6. Giới hạn đặc trưng chuẩn hóa trong **[−4, 4]** trước MLP.

Sáu giá trị của mỗi kênh giữ thông tin nền cao hay thấp và diễn biến tăng giảm qua từng đoạn. Bước chia cửa sổ là phép tóm tắt tín hiệu, số lượt học vẫn giữ nguyên.

### 3.5. Bước 5 — Học đường bù exposure từ baseline

Bộ tiền xử lý có một MLP **36 → 16 → 12**, dùng Tanh sau lớp ẩn. Lớp cuối có 12 đầu ra. Đặt `h = MLP(z_baseline)` rồi chia các hệ số sau biến đổi thành hai nhóm:

```text
offset[c] = 0,5 × tanh(h[c])
slope[c]  = 0,5 × tanh(h[c+6])
u[t]      = −1 + 2t/119, với t từ 0 đến 119
q[c,t]    = 0,5 × (offset[c] + slope[c] × u[t])
X_bù[c,t] = X[c,t] + q[c,t]
```

**Offset điều chỉnh mức của đường exposure, slope điều chỉnh xu hướng dọc theo thời gian.** Mối quan hệ giữa 36 đặc trưng baseline và các hệ số được học từ dữ liệu người có nhãn. Đường bù có dạng tuyến tính theo thời gian. Với mỗi kênh, `|q[c,t]| ≤ 0,5` đơn vị chuẩn hóa.

Ví dụ minh họa, MLP trả `offset = 0,10` và `slope = −0,04`. Phần bù ở đầu exposure là `0,07`, ở cuối là `0,03`. Cùng một tín hiệu exposure nhưng có diễn biến baseline khác có thể nhận hệ số bù khác. Giá trị trong ví dụ chỉ minh họa công thức.

MLP có **796 tham số học được**, lớp đầu ra được khởi tạo bằng 0. Khi bắt đầu học, phần bù bằng 0. MLP được tối ưu bằng lỗi nhận diện của CNN và ràng buộc độ lớn hiệu chỉnh ở mục 4.3. [Đường chuẩn bị và suy luận](models_v4/identity.py)

```mermaid
flowchart LR
    BASELINE["Baseline đủ 60 điểm mỗi kênh"] --> WINDOWS["6 cửa sổ mỗi kênh · 36 giá trị trung bình"]
    WINDOWS --> NORMALIZE["Chuẩn hóa và giới hạn trong −4 đến 4"]
    NORMALIZE --> MLP["Linear 36→16 · Tanh · Linear 16→12"]
    MLP --> COEFF["0,5 × Tanh · 6 offset và 6 slope"]
    COEFF --> CURVE["Đường bù q theo thời gian · 6 × 120"]
    CURVE --> ADD["Cộng với tensor exposure đầu vào"]
    EXPOSURE["Exposure chuẩn hóa hoặc đã làm mịn"] --> ADD
    ADD --> OUTPUT["Tensor hiệu chỉnh · 6 × 120"]
    classDef signal fill:#E0F2FE,stroke:#0284C7,color:#0C4A6E;
    classDef process fill:#EDE9FE,stroke:#7C3AED,color:#4C1D95;
    classDef learned fill:#FFEDD5,stroke:#EA580C,color:#7C2D12;
    classDef output fill:#DCFCE7,stroke:#16A34A,color:#14532D;
    class BASELINE,EXPOSURE signal;
    class WINDOWS,NORMALIZE,ADD process;
    class MLP,COEFF,CURVE learned;
    class OUTPUT output;
```

### 3.6. Bước 6 — Làm mịn nhẹ exposure chuẩn hóa

Một biểu diễn bổ sung được tạo bằng bộ lọc đối xứng ba điểm trên từng kênh của `X`:

```text
X_mịn[c,t] = (X[c,t−1] + 6X[c,t] + X[c,t+1]) / 8
```

| Thành phần | Trọng số |
| --- | ---: |
| Điểm ngay trước | 12,5% |
| Điểm đang xét | 75% |
| Điểm ngay sau | 12,5% |

Bộ lọc lấy giá trị của chuỗi đầu vào cho mỗi cửa sổ, giữ hai điểm biên và giữ đoạn tín hiệu hằng vì tổng trọng số bằng 1. Ví dụ ba giá trị chuẩn hóa `0,10; 0,18; 0,14` cho điểm giữa sau lọc **0,165**. Phép lọc thực hiện trên exposure sau trừ nền và chuẩn hóa, theo thời gian của từng kênh. Ma trận baseline dùng làm ngữ cảnh vẫn được xử lý theo bước 4.

Bộ lọc sử dụng điểm trước và sau nên phù hợp với lượt đã ghi đầy đủ. Nó được dùng để giảm dao động ngắn. Mức cải thiện thực tế được đánh giá ở cấp cấu hình hoàn chỉnh.

### 3.7. Bước 7 — Tạo đầu vào của cấu hình đối sánh được chọn

Hệ thống tạo ba biểu diễn từ cùng một lượt đo. Mỗi biểu diễn được đưa qua **cùng ResCNN64 với cùng trọng số**.

| Biểu diễn nội bộ | Đầu vào CNN | Vai trò |
| --- | --- | --- |
| A | `X` | Giữ đáp ứng đã chuẩn hóa. |
| B | `X + q_B` | Thích nghi mức và xu hướng exposure theo toàn bộ baseline. |
| C | `smooth(X) + q_C` | Bổ sung tín hiệu làm mịn và hiệu chỉnh phù hợp với tín hiệu sau lọc. |

MLP của B và C được học riêng vì chúng nhận exposure trước và sau lọc. Các đầu vào CNN đều có kích thước **6 × 120**. Đây là cấu trúc nội bộ của một cấu hình đối sánh, với cách kết hợp đầu ra quy định ở mục 4.1.

Các bước trên học sự liên hệ giữa đường nền và biểu diễn mùi để phục vụ đối sánh. Chưa có dữ liệu chuẩn về đáp ứng exposure lý tưởng trong từng môi trường để xác nhận khả năng khôi phục tín hiệu vật lý. Hiệu quả của hiệu chỉnh được báo cáo bằng số lượt nhận đúng và thứ hạng của ứng viên cùng người.

### 3.8. Tạo đầu vào chung của ba bộ phân loại cà phê

Các thuật toán cà phê dùng cùng **A1–A3**, trích đặc trưng theo năm bước.

1. **Lọc điểm theo chất lượng.** Dùng đúng điều kiện độ phủ tại bước 1.
2. **Lấy mốc nền.** Trên từng kênh, lấy trung vị toàn bộ điểm BASELINE hợp lệ làm `b`. Mốc phải khác 0.
3. **Chuyển sang đáp ứng phần trăm.** Tính `r[t] = 100 × (exposure[t] − b) / |b|`.
4. **Trích năm thống kê mỗi kênh.** Nối theo thứ tự A1, A2, A3 thành **15 đặc trưng**.
5. **Chuẩn hóa theo model.** Logistic Regression và SVM dùng StandardScaler fit trên phần train. Random Forest nhận 15 đặc trưng trước chuẩn hóa. Phép so sánh ba model dùng tín hiệu trước làm mịn.

| Đặc trưng mỗi kênh | Phép tính và ý nghĩa |
| --- | --- |
| Trung bình toàn exposure | Mức đáp ứng chung. |
| Trung bình khoảng `40 ≤ t < 80` giây | Mức đáp ứng giữa pha. |
| P10 | Phân vị 10%, nội suy inclusive. |
| P90 | Phân vị 90%, cùng cách nội suy. |
| Độ dốc theo phút | Hồi quy tuyến tính `r` theo thời gian pha, nhân hệ số góc với 60. |

Nếu nền là `0,60900 V` và điểm exposure là `0,61200 V`, đáp ứng phần trăm xấp xỉ **+0,493%**. Chuỗi đáp ứng được dùng để tính các thống kê trên. [Trích đặc trưng cà phê](robonose_s3/coffee_detection/__init__.py) · [Đầu vào ba model triển khai](robonose_s3/coffee_detection/ml.py)

## 4. Kiến trúc AI và đầu ra

### 4.1. ResCNN64 và điểm đối sánh

Gọi `N` là số lượt trong batch. Hai chiều sau lần lượt là số kênh và số bước thời gian.

```mermaid
flowchart LR
    INPUT["Tensor mỗi nhánh · 6 × 120"] --> STEM["Conv1d · 32 × 120"]
    STEM --> RES["Ba khối dư · 32 × 120 → 64 × 60 → 128 × 30"]
    RES --> POOL["Nối trung bình và cực đại theo thời gian · 256"]
    POOL --> HEAD["Linear · 256 → 128 → 64"]
    HEAD --> NORM["Chuẩn L2 · embedding 64 chiều"]
```

| Tầng | Cấu hình | Kích thước đầu ra |
| --- | --- | --- |
| Đầu vào | Một tensor đã tiền xử lý | `N × 6 × 120` |
| Stem | `Conv1d 6→32`, kernel 7, stride 1, GroupNorm 8 nhóm và GELU | `N × 32 × 120` |
| Khối dư 1 | `32→32`, kernel 5, stride 1 | `N × 32 × 120` |
| Khối dư 2 | `32→64`, kernel 5, stride 2 | `N × 64 × 60` |
| Khối dư 3 | `64→128`, kernel 3, stride 2 | `N × 128 × 30` |
| Pooling | Nối trung bình và giá trị cực đại trên trục thời gian | `N × 256` |
| Đầu embedding | `Linear 256→128`, GELU, dropout 0,2 trong huấn luyện, `Linear 128→64`, chuẩn L2 | `N × 64` |

Mỗi khối dư có hai lớp tích chập, GroupNorm sau mỗi lớp và GELU sau lớp thứ nhất và sau phép cộng với nhánh tắt. Khi kích thước thay đổi, nhánh tắt dùng tích chập kernel 1 với stride tương ứng. Kiến trúc có **168.960 tham số**, tính cả đầu phân lớp chín nhãn dùng trong huấn luyện. Khi đối sánh, hệ thống gọi đầu embedding.

Với embedding 64 chiều đã chuẩn L2 của từng nhánh `e_A`, `e_B`, `e_C`, nối ba vector sau khi nhân lần lượt với căn bậc hai của `0,60`, `0,20` và `0,20`. Vector gộp có **192 chiều**. Tích vô hướng của vector gộp giữa lượt truy vấn `u` và ứng viên `v` cho điểm:

```text
S(u,v) = 0,60 × cosine_A(u,v) + 0,20 × cosine_B(u,v) + 0,20 × cosine_C(u,v)
```

Hệ thống xếp hạng từ điểm cao xuống thấp. Điểm biểu thị độ tương đồng với ứng viên trong danh sách đã chọn. Cấu hình hiện tại dùng để xếp hạng, chưa có ngưỡng xác nhận danh tính đã hiệu chuẩn. [Kiến trúc bộ mã hóa](robonose_s3/rescnn64.py) · [Cách gộp embedding](models_v4/identity.py)

### 4.2. Ba kiến trúc phân loại cà phê

| Model | Kiến trúc và cách quyết định | Cấu hình huấn luyện |
| --- | --- | --- |
| Logistic Regression | Vector chuẩn hóa 15 chiều → tổng tuyến tính `l = b + Σw[j]z[j]` → có cà phê khi `l > 0`. | Điều chuẩn L2, `C = 0,1`, `class_weight=balanced`, tối đa 1.000 vòng lặp. |
| Random Forest | Vector 15 chiều → **200 cây quyết định** → trung bình tỷ lệ lớp cà phê ở các lá → có cà phê khi điểm trung bình `> 0,5`. | Bootstrap, độ sâu tối đa 5, ít nhất 3 mẫu mỗi lá, `max_features=sqrt`, `class_weight=balanced`, seed 42. |
| SVM RBF | Vector chuẩn hóa 15 chiều → kernel `K(z,v) = exp(−γ‖z−v‖²)` với các support vector → tổng có trọng số và bias → có cà phê khi điểm `> 0`. | `C = 1`, `gamma=scale`, `class_weight=balanced`. |

Random Forest có thể mô tả các ngưỡng và tương tác phi tuyến giữa đặc trưng. SVM RBF mô tả ranh giới phi tuyến thông qua độ gần các support vector. Logistic Regression dùng biên tuyến tính có điều chuẩn. Việc chọn thuật toán dựa trên kết quả chấm cùng tập, cùng cách chia ngày và cùng bộ đặc trưng.

Các model trả ba dự đoán độc lập. Dashboard tính chỉ số riêng cho mỗi model. Artifact JSON lưu hệ số và scaler của Logistic, cấu trúc các cây của Random Forest, hoặc support vector, hệ số, gamma và scaler của SVM. Bộ suy luận chạy được bằng Python của ứng dụng. [Huấn luyện và xuất artifact](robonose_s3/coffee_detection/train_ml.py) · [Suy luận ba model](robonose_s3/coffee_detection/ml.py)

### 4.3. Huấn luyện các thành phần của pipeline

**Đối sánh mùi người.** Bộ mã hóa gồm stem tích chập, ba khối dư và đầu embedding học từ snapshot 77 lượt. Khi fit cấu hình cuối, đóng băng ResCNN64 và học hai MLP tiền xử lý. Gradient đi qua bộ mã hóa để tối ưu MLP. Mỗi MLP dùng AdamW, learning rate **0,003**, batch tối đa **24**, **20 epoch** và seed **42**. Các tham số lớp đầu ra của MLP khởi tạo bằng 0 để lúc bắt đầu đường bù bằng 0. Hàm mất mát có ba thành phần:

1. **Cross-entropy theo nhãn người.** Điểm lớp lấy từ cosine giữa embedding và vector lớp của bộ mã hóa, nhân 12. Trọng số lớp bằng nghịch đảo căn bậc hai số lượt của lớp trong tập học.
2. **Phạt hiệu chỉnh quá mạnh.** Cộng trung bình bình phương của phần thay đổi `X_hiệu_chỉnh − X_đầu_vào`, nhân hệ số **0,25**.
3. **Mất mát tương phản khác ngày.** So embedding đã hiệu chỉnh với embedding mốc của lượt train khác ngày. Khuyến khích điểm gần mẫu cùng người cao tương đối so với mẫu khác người. Thành phần này có hệ số **0,5**, với tham số nhiệt độ **0,15**.

Tổng mất mát cho mỗi bộ hiệu chỉnh là `L = L_CE + 0,25 × mean(q²) + 0,5 × L_contrastive`. Thành phần tương phản được tính với truy vấn có cả mẫu cùng nhãn và khác nhãn ở ngày khác trong phần train. Khi học, CNN ở chế độ eval và khóa trọng số, gradient được truyền qua CNN tới MLP. Trong lần suy luận, hai MLP và CNN đều dùng tham số đã lưu, không thực hiện cập nhật trọng số.

**Phát hiện cà phê.** Cả ba model dùng cùng 141 lượt, cùng 15 đặc trưng A1–A3 và cùng phép giữ riêng từng ngày. Mỗi vòng fit lại model bằng các ngày còn lại. Với Logistic và SVM, scaler cũng chỉ được fit trên phần train của vòng đó. Ghép các dự đoán trên ngày được giữ riêng để tính bảng kết quả. Sau đánh giá, fit lại mỗi model bằng toàn bộ 141 lượt và xuất artifact triển khai. Kiểm tra kết quả suy luận từ JSON trùng dự đoán của bộ phân loại trước khi xuất. [Thông số và kết quả đánh giá](robonose_s3/coffee_detection/ml_report.json)

## 5. Kết quả thực nghiệm theo bốn nội dung

Các bảng thống kê dưới đây sử dụng bộ model hiện có và dữ liệu được kiểm kê ngày **28/11/2026**. Thí nghiệm đối sánh ở mục 5.2–5.3 chạy lại bằng cấu hình **ResCNN64 với tiền xử lý kết hợp**, trọng số cosine 0,60 / 0,20 / 0,20. Mỗi UUID xuất hiện một lần trong tập suy luận.

### 5.1. Kết quả từng model trên validation và test

**Nhận diện người.** Validation là vòng giữ riêng từng ngày để chọn bộ hiệu chỉnh và cấu hình với CNN cố định, gồm 76 truy vấn. Tập test hardware có 13 truy vấn từ bốn phiên, gồm tám lượt Phúc và năm lượt Tài, được loại trùng với kho học và kho tham chiếu. Mỗi truy vấn test đối sánh với ứng viên khác phiên.

| Cấu hình | Validation đúng / tổng | Validation Accuracy Top 1 | Validation Macro Recall | Validation MRR | Test đúng / tổng | Test Accuracy Top 1 | Test Macro Recall | Test MRR |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| ResCNN64 · đáp ứng chuẩn hóa | 48/76 | 63,16% | 60,70% | 0,7243 | 7/13 | 53,85% | 51,25% | 0,6692 |
| ResCNN64 · tiền xử lý kết hợp được chọn | 54/76 | 71,05% | 71,14% | 0,7705 | 7/13 | 53,85% | 51,25% | 0,6859 |

Cấu hình kết hợp được giữ cho pipeline vì tăng sáu truy vấn đúng trên validation và tăng MRR trên test. Test có Recall Phúc **5/8 = 62,50%**, Recall Tài **2/5 = 40,00%** ở cả hai cấu hình. CNN được huấn luyện trước trên 77 lượt chín nhãn, trong đó có ngày giao với validation. Bởi vậy, validation thể hiện việc chọn tiền xử lý với encoder cố định. [Nguồn kết quả người](models_v4/identity_report.json)

Accuracy Top 1 là tỷ lệ truy vấn có ứng viên đầu tiên cùng nhãn người. Macro Recall là trung bình đều tỷ lệ đúng Top 1 theo từng nhãn. MRR là trung bình nghịch đảo hạng của ứng viên đúng đầu tiên. Các tập đối chiếu này đã được xem ở nhiều vòng thử nghiệm, cần phiên đo mới để xác nhận kết quả sau khi chốt cấu hình.

**Phát hiện cà phê.** Validation gồm các dự đoán giữ riêng từng ngày của 141 mẫu, với 32 nhãn dương và 109 nhãn âm. Test hardware dưới đây lấy **19 mẫu không trùng raw hash với kho train**. Cả 19 đều mang nhãn âm theo quy ước tên CF.

| Model | Validation Accuracy | Validation Recall cà phê | Test đúng / tổng | Test Accuracy | Test Recall cà phê |
| --- | ---: | ---: | ---: | ---: | --- |
| Logistic Regression | 75,18% | 65,63% | 16/19 | 84,21% | Chưa xác định |
| Random Forest | 69,50% | 46,88% | 18/19 | 94,74% | Chưa xác định |
| SVM RBF | 71,63% | 62,50% | 18/19 | 94,74% | Chưa xác định |

Tập test hiện có đo được khả năng nhận đúng nhóm âm và báo nhầm. Recall dương cần mẫu cà phê ngoài kho train. Các cấu hình cà phê là cấu hình cố định, validation dùng cách chia ngày thống nhất. [Validation và tham số model cà phê](robonose_s3/coffee_detection/ml_report.json)

### 5.2. Bộ 10 mẫu demo — đối sánh hai điều kiện baseline E304 và F209

**Mục tiêu.** Kiểm tra độ tương đồng giữa mẫu cùng người và khác người khi thu ở **E304 và F209**, theo mô tả điều kiện nền của nhóm. Dữ liệu chỉ lấy từ `data/hardware`. Có đúng **10 lượt COMPLETE ngày 25/11/2026**, gồm **5 lượt Tài, 4 lượt Phúc và 1 lượt Quốc**. E304 có bốn lượt của Tài và Phúc, F209 có sáu lượt của cả ba người.

Hai địa điểm đại diện hai bối cảnh thu. Mỗi lượt có pha BASELINE riêng. Tên địa điểm và hai phiên đo cho biết điều kiện thực nghiệm, mức chênh nền cụ thể cần xem tín hiệu baseline.

**Cách chạy.** Lần lượt dùng đủ năm lượt Tài làm mẫu chính cho bảng Tài, bốn lượt Phúc làm mẫu chính cho bảng Phúc và một lượt Quốc cho bảng Quốc. Mỗi truy vấn so với chín lượt khác trong **đúng bộ 10 mẫu**. Ký hiệu — là truy vấn trùng ứng viên, được loại khỏi chấm điểm. Cosine được tính bằng cấu hình kết hợp đã mô tả tại mục 4.1.

| Mã | Người | Điều kiện thu | Giờ đo 25/11 | UUID |
| --- | --- | --- | --- | --- |
| M01 | Phúc | E304 | 14:55:24 | 3c6f33f0-68fc-487e-a3c4-1a6ccfe6efba |
| M02 | Phúc | E304 | 15:03:00 | 9297af5a-77a8-4846-b7bc-42f06d1da100 |
| M03 | Tài | E304 | 15:10:35 | 2966df95-142e-42ee-911b-5cd4323317f6 |
| M04 | Tài | E304 | 15:17:36 | 56b6a5d4-af97-4447-a0b0-df674d9f133c |
| M05 | Tài | F209 | 15:53:47 | 6cbc63d5-9b86-4b0f-8004-f3a31c7d75bb |
| M06 | Tài | F209 | 16:00:35 | 215e0f49-a0ce-44c7-ba9b-f6238b96efc8 |
| M07 | Phúc | F209 | 16:06:45 | cab3718d-4a15-4575-8c18-e5ecb9846c9f |
| M08 | Phúc | F209 | 16:24:39 | 94344ea9-08c9-43b4-a9bd-2a497a482171 |
| M09 | Quốc | F209 | 16:33:57 | d2412c3a-c0ae-48aa-bf65-8786d4e59159 |
| M10 | Tài | F209 | 16:42:56 | b72e106a-c812-4cc5-adc6-4520bceafcb4 |

**Bảng Tài làm chính.** Mỗi cột là một mẫu chính của Tài, mỗi hàng là một ứng viên. Nhãn môi trường cho phép đọc riêng các so sánh E304–F209.

| Ứng viên | Người | Điều kiện | M03 làm chính | M04 làm chính | M05 làm chính | M06 làm chính | M10 làm chính |
| --- | --- | --- | --- | --- | --- | --- | --- |
| M01 | Phúc | E304 | 0,4371 | 0,7483 | 0,2320 | -0,0889 | -0,1095 |
| M02 | Phúc | E304 | 0,4659 | 0,6248 | 0,1354 | -0,0730 | -0,0227 |
| M03 | Tài | E304 | — | 0,5508 | -0,0501 | 0,0269 | -0,1131 |
| M04 | Tài | E304 | 0,5508 | — | 0,3732 | 0,0445 | -0,1999 |
| M05 | Tài | F209 | -0,0501 | 0,3732 | — | 0,2723 | -0,1691 |
| M06 | Tài | F209 | 0,0269 | 0,0445 | 0,2723 | — | 0,6403 |
| M07 | Phúc | F209 | 0,0806 | 0,2592 | 0,4280 | 0,1303 | 0,0614 |
| M08 | Phúc | F209 | 0,5208 | 0,4013 | 0,1028 | -0,1657 | -0,0240 |
| M09 | Quốc | F209 | -0,4919 | -0,3776 | 0,2154 | -0,1051 | 0,0336 |
| M10 | Tài | F209 | -0,1131 | -0,1999 | -0,1691 | 0,6403 | — |

| Truy vấn | Ứng viên cao nhất | Người ứng viên | Cosine | Đối chiếu |
| --- | --- | --- | --- | --- |
| M03 | M04 | Tài | 0,5508 | Cùng người |
| M04 | M01 | Phúc | 0,7483 | Khác người |
| M05 | M07 | Phúc | 0,4280 | Khác người |
| M06 | M10 | Tài | 0,6403 | Cùng người |
| M10 | M06 | Tài | 0,6403 | Cùng người |

**Bảng Phúc làm chính.** Mỗi cột là một mẫu chính của Phúc, mỗi hàng là một ứng viên. Nhãn môi trường cho phép đọc riêng các so sánh E304–F209.

| Ứng viên | Người | Điều kiện | M01 làm chính | M02 làm chính | M07 làm chính | M08 làm chính |
| --- | --- | --- | --- | --- | --- | --- |
| M01 | Phúc | E304 | — | 0,8790 | 0,5877 | 0,5102 |
| M02 | Phúc | E304 | 0,8790 | — | 0,6578 | 0,5832 |
| M03 | Tài | E304 | 0,4371 | 0,4659 | 0,0806 | 0,5208 |
| M04 | Tài | E304 | 0,7483 | 0,6248 | 0,2592 | 0,4013 |
| M05 | Tài | F209 | 0,2320 | 0,1354 | 0,4280 | 0,1028 |
| M06 | Tài | F209 | -0,0889 | -0,0730 | 0,1303 | -0,1657 |
| M07 | Phúc | F209 | 0,5877 | 0,6578 | — | 0,3959 |
| M08 | Phúc | F209 | 0,5102 | 0,5832 | 0,3959 | — |
| M09 | Quốc | F209 | -0,2517 | -0,1958 | 0,3925 | -0,0543 |
| M10 | Tài | F209 | -0,1095 | -0,0227 | 0,0614 | -0,0240 |

| Truy vấn | Ứng viên cao nhất | Người ứng viên | Cosine | Đối chiếu |
| --- | --- | --- | --- | --- |
| M01 | M02 | Phúc | 0,8790 | Cùng người |
| M02 | M01 | Phúc | 0,8790 | Cùng người |
| M07 | M02 | Phúc | 0,6578 | Cùng người |
| M08 | M02 | Phúc | 0,5832 | Cùng người |

**Bảng Quốc làm chính.** Mỗi cột là một mẫu chính của Quốc, mỗi hàng là một ứng viên. Nhãn môi trường cho phép đọc riêng các so sánh E304–F209.

| Ứng viên | Người | Điều kiện | M09 làm chính |
| --- | --- | --- | --- |
| M01 | Phúc | E304 | -0,2517 |
| M02 | Phúc | E304 | -0,1958 |
| M03 | Tài | E304 | -0,4919 |
| M04 | Tài | E304 | -0,3776 |
| M05 | Tài | F209 | 0,2154 |
| M06 | Tài | F209 | -0,1051 |
| M07 | Phúc | F209 | 0,3925 |
| M08 | Phúc | F209 | -0,0543 |
| M09 | Quốc | F209 | — |
| M10 | Tài | F209 | 0,0336 |

| Truy vấn | Ứng viên cao nhất | Người ứng viên | Cosine | Đối chiếu |
| --- | --- | --- | --- | --- |
| M09 | M07 | Phúc | 0,3925 | Khác người |

Quốc chỉ có một lượt, được dùng làm **mẫu ngoại lệ để quan sát mức giống với Tài và Phúc**. Sau khi loại chính truy vấn, bộ ứng viên có hai người còn lại. Bảng này chưa xác định được có phải cùng người vì chưa có ngưỡng người lạ được hiệu chuẩn.

**Tổng hợp các cặp giữa hai điều kiện nền.** Chỉ giữ cặp có một lượt E304 và một lượt F209, đếm mỗi cặp một lần.

| Loại cặp E304–F209 | Số cặp | Cosine thấp nhất | Trung bình | Cao nhất |
| --- | --- | --- | --- | --- |
| Tài | 6 | -0,1999 | 0,0136 | 0,3732 |
| Phúc | 4 | 0,5102 | 0,5847 | 0,6578 |
| Khác người | 14 | -0,4919 | 0,0013 | 0,5208 |

Các bảng thể hiện độ tương đồng của cùng người khi thay bối cảnh thu và mức tương đồng khác người trong bộ demo. Chúng được chạy lại trên raw bằng model hiện tại. Để khẳng định trùng kết quả buổi demo cần đối chiếu model đã chọn hôm đó. Các lượt này chưa cấu thành phép test độc lập để chọn mô hình.

### 5.3. Đối sánh cùng người — Tài, Phúc và Dương trong hardware

**Phạm vi.** Chỉ dùng `data/hardware` và ba người **Tài, Phúc, Dương**. Quốc chỉ xuất hiện ở bộ demo tại mục 5.2. Mỗi UUID được lấy một lần. Phép chấm cùng người tạo tất cả cặp giữa các lượt COMPLETE của chính người đó, loại đường chéo và cặp đảo thứ tự.

| Người | Lượt COMPLETE dùng đối sánh | Lượt ABORTED bỏ qua | Số cặp cùng người |
| --- | ---: | ---: | ---: |
| Tài | 8 | 0 | 28 |
| Phúc | 16 | 0 | 120 |
| Dương | 1 | 1 | 0 |

Hai lượt `Phuc_CF_phongTai` được giữ vì đang đánh giá theo người và yêu cầu dùng toàn bộ mẫu Phúc. Chữ CF mô tả thêm điều kiện thu của lượt, cần xem khi giải thích khác biệt giữa các cặp.


**Tài — danh sách mẫu hardware.**

| Mã | Tên mẫu | Thời điểm | UUID |
| --- | --- | --- | --- |
| HT01 | Tai_phongTai | 16/11 22:02:02 | 4d7bd16b-c290-497d-9d57-26798c315fce |
| HT02 | Tai_phongTai | 16/11 22:16:57 | a8a0257e-42de-4586-bd48-c5336e39d89c |
| HT03 | Tai_phongTai | 17/11 19:41:23 | 8b531818-86f1-4ec5-a727-736eb25ce551 |
| HT04 | Tai_E304 | 25/11 15:10:35 | 2966df95-142e-42ee-911b-5cd4323317f6 |
| HT05 | Tai_E304 | 25/11 15:17:36 | 56b6a5d4-af97-4447-a0b0-df674d9f133c |
| HT06 | Tai_F209 | 25/11 15:53:47 | 6cbc63d5-9b86-4b0f-8004-f3a31c7d75bb |
| HT07 | Tai_F209 | 25/11 16:00:35 | 215e0f49-a0ce-44c7-ba9b-f6238b96efc8 |
| HT08 | Tai_F209 | 25/11 16:42:56 | b72e106a-c812-4cc5-adc6-4520bceafcb4 |

| Mẫu | HT01 | HT02 | HT03 | HT04 | HT05 | HT06 | HT07 | HT08 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| HT01 | — | 0,9046 | 0,8158 | -0,0883 | -0,1299 | -0,1143 | 0,6071 | 0,8724 |
| HT02 | 0,9046 | — | 0,9171 | -0,1711 | -0,2420 | -0,2724 | 0,4259 | 0,9064 |
| HT03 | 0,8158 | 0,9171 | — | -0,1172 | -0,3217 | -0,3885 | 0,2749 | 0,8655 |
| HT04 | -0,0883 | -0,1711 | -0,1172 | — | 0,5508 | -0,0501 | 0,0269 | -0,1131 |
| HT05 | -0,1299 | -0,2420 | -0,3217 | 0,5508 | — | 0,3732 | 0,0445 | -0,1999 |
| HT06 | -0,1143 | -0,2724 | -0,3885 | -0,0501 | 0,3732 | — | 0,2723 | -0,1691 |
| HT07 | 0,6071 | 0,4259 | 0,2749 | 0,0269 | 0,0445 | 0,2723 | — | 0,6403 |
| HT08 | 0,8724 | 0,9064 | 0,8655 | -0,1131 | -0,1999 | -0,1691 | 0,6403 | — |

**Phúc — danh sách mẫu hardware.**

| Mã | Tên mẫu | Thời điểm | UUID |
| --- | --- | --- | --- |
| HP01 | Phuc_phongTai | 18/11 20:59:52 | d04e6b15-6bbf-4c05-bce3-7b57b96dba37 |
| HP02 | Phuc_phongTai | 18/11 21:08:18 | 1088d9b9-321d-4a05-9ff1-b97fc5793bd2 |
| HP03 | Phuc_phongTai | 18/11 21:16:52 | d5235d9d-c50b-4db6-94fa-196f000c6102 |
| HP04 | Phuc_phongTai | 18/11 21:24:27 | 7e174545-a7ff-463b-9bb3-0b27e3a625fc |
| HP05 | Phuc_CF_phongTai | 18/11 21:32:03 | 71b6fde2-3b80-4725-aec9-0ca554ce3e90 |
| HP06 | Phuc_CF_phongTai | 18/11 21:39:14 | 64c2db31-077f-4bdf-94db-0b305638b727 |
| HP07 | Phucluu | 23/11 06:07:30 | 0e3e2d1a-423c-46d2-baf4-63ffb732844b |
| HP08 | Phucluu | 23/11 06:17:11 | 00e04a6f-81c9-4c9b-929d-0f845d6d1892 |
| HP09 | Phucluu | 23/11 06:25:45 | 852e9296-b978-4f6c-bfb2-dd4cf778bbfb |
| HP10 | Phucluu | 23/11 06:35:25 | ff7458e9-b174-48a8-b20b-32909ed34844 |
| HP11 | Phucluu | 23/11 07:48:18 | afa070e7-f04d-4554-ae09-99dd7323977d |
| HP12 | Phucluu | 23/11 08:00:16 | b6d5a321-7539-4a69-81af-ee6d06fc3975 |
| HP13 | PhucLuu_E304 | 25/11 14:55:24 | 3c6f33f0-68fc-487e-a3c4-1a6ccfe6efba |
| HP14 | PhucLuu_E304 | 25/11 15:03:00 | 9297af5a-77a8-4846-b7bc-42f06d1da100 |
| HP15 | Phuc_F209 | 25/11 16:06:45 | cab3718d-4a15-4575-8c18-e5ecb9846c9f |
| HP16 | Phuc_F209 | 25/11 16:24:39 | 94344ea9-08c9-43b4-a9bd-2a497a482171 |

| Mẫu | HP01 | HP02 | HP03 | HP04 | HP05 | HP06 | HP07 | HP08 | HP09 | HP10 | HP11 | HP12 | HP13 | HP14 | HP15 | HP16 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| HP01 | — | 0,8340 | 0,8084 | 0,7890 | 0,7473 | 0,8077 | 0,1776 | 0,1420 | 0,0289 | -0,2117 | 0,1374 | -0,0688 | 0,6750 | 0,7227 | 0,6836 | 0,5261 |
| HP02 | 0,8340 | — | 0,9035 | 0,8902 | 0,9232 | 0,8899 | 0,0360 | 0,1140 | -0,0095 | -0,2093 | 0,0818 | -0,0469 | 0,8618 | 0,9140 | 0,5987 | 0,6960 |
| HP03 | 0,8084 | 0,9035 | — | 0,9052 | 0,8464 | 0,9189 | -0,0210 | -0,0321 | 0,0155 | -0,0733 | -0,0672 | -0,2114 | 0,8160 | 0,9304 | 0,7411 | 0,6162 |
| HP04 | 0,7890 | 0,8902 | 0,9052 | — | 0,8351 | 0,8926 | -0,0799 | -0,0473 | -0,0073 | -0,1102 | -0,1551 | -0,2437 | 0,8760 | 0,9450 | 0,6899 | 0,4325 |
| HP05 | 0,7473 | 0,9232 | 0,8464 | 0,8351 | — | 0,8949 | 0,0184 | 0,1285 | -0,0626 | -0,2213 | 0,0902 | 0,0018 | 0,8483 | 0,8940 | 0,5916 | 0,7333 |
| HP06 | 0,8077 | 0,8899 | 0,9189 | 0,8926 | 0,8949 | — | 0,1397 | 0,1400 | -0,0400 | -0,2339 | -0,0254 | -0,0698 | 0,8475 | 0,8883 | 0,7814 | 0,5799 |
| HP07 | 0,1776 | 0,0360 | -0,0210 | -0,0799 | 0,0184 | 0,1397 | — | 0,8849 | 0,3204 | -0,4815 | 0,6098 | 0,7701 | 0,0656 | -0,1571 | 0,1790 | 0,0839 |
| HP08 | 0,1420 | 0,1140 | -0,0321 | -0,0473 | 0,1285 | 0,1400 | 0,8849 | — | 0,3190 | -0,5365 | 0,6586 | 0,8912 | 0,2249 | -0,0943 | 0,0756 | 0,2021 |
| HP09 | 0,0289 | -0,0095 | 0,0155 | -0,0073 | -0,0626 | -0,0400 | 0,3204 | 0,3190 | — | -0,0703 | 0,5515 | 0,3645 | -0,0091 | -0,0450 | -0,0411 | -0,0201 |
| HP10 | -0,2117 | -0,2093 | -0,0733 | -0,1102 | -0,2213 | -0,2339 | -0,4815 | -0,5365 | -0,0703 | — | -0,3669 | -0,4694 | -0,2392 | -0,0754 | 0,0668 | -0,1250 |
| HP11 | 0,1374 | 0,0818 | -0,0672 | -0,1551 | 0,0902 | -0,0254 | 0,6098 | 0,6586 | 0,5515 | -0,3669 | — | 0,7420 | 0,0029 | -0,1327 | -0,0974 | 0,2837 |
| HP12 | -0,0688 | -0,0469 | -0,2114 | -0,2437 | 0,0018 | -0,0698 | 0,7701 | 0,8912 | 0,3645 | -0,4694 | 0,7420 | — | 0,0120 | -0,2354 | -0,1335 | 0,1518 |
| HP13 | 0,6750 | 0,8618 | 0,8160 | 0,8760 | 0,8483 | 0,8475 | 0,0656 | 0,2249 | -0,0091 | -0,2392 | 0,0029 | 0,0120 | — | 0,8790 | 0,5877 | 0,5102 |
| HP14 | 0,7227 | 0,9140 | 0,9304 | 0,9450 | 0,8940 | 0,8883 | -0,1571 | -0,0943 | -0,0450 | -0,0754 | -0,1327 | -0,2354 | 0,8790 | — | 0,6578 | 0,5832 |
| HP15 | 0,6836 | 0,5987 | 0,7411 | 0,6899 | 0,5916 | 0,7814 | 0,1790 | 0,0756 | -0,0411 | 0,0668 | -0,0974 | -0,1335 | 0,5877 | 0,6578 | — | 0,3959 |
| HP16 | 0,5261 | 0,6960 | 0,6162 | 0,4325 | 0,7333 | 0,5799 | 0,0839 | 0,2021 | -0,0201 | -0,1250 | 0,2837 | 0,1518 | 0,5102 | 0,5832 | 0,3959 | — |

**Dương — danh sách mẫu hardware.**

| Mã | Tên mẫu | Thời điểm | UUID |
| --- | --- | --- | --- |
| HD01 | anhDuong_warn_phongTai | 18/11 09:49:51 | d9586af0-c003-409e-96c0-59a04e2abb05 |

**Thống kê cosine cùng người.**

| Nhóm | Số lượt | Số cặp | Thấp nhất | Trung bình | Trung vị | Cao nhất | Cặp ≥ 0,9 |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Tài | 8 | 28 | -0,3885 | 0,2186 | 0,0357 | 0,9171 | 3 |
| Phúc | 16 | 120 | -0,5365 | 0,3127 | 0,1647 | 0,9450 | 7 |
| Dương | 1 | 0 | Chưa xác định | Chưa xác định | Chưa xác định | Chưa xác định | 0 |

**Đối chiếu với baseline và thời gian.** Lấy trung vị 30 điểm cuối baseline trên bốn kênh điện áp và gas. Trung bình chênh lệch đối xứng của năm kênh tạo `D_nền`. Chỉ số nhỏ hơn biểu thị mức nền gần nhau hơn theo cách đo này.

```text
D_nền = mean_c [100 × |b_i[c] − b_j[c]| / ((b_i[c] + b_j[c]) / 2)]
```

| Người | Cặp xem xét | Mã cặp | Cosine | Cách nhau giờ | D_nền | Cùng phiên |
| --- | --- | --- | --- | --- | --- | --- |
| Tài | Cao nhất | HT02–HT03 | 0,9171 | 21,41 | 11,29% | Không |
| Tài | Thấp nhất | HT03–HT06 | -0,3885 | 188,21 | 75,56% | Không |
| Tài | Gần −0,121 | HT03–HT04 | -0,1172 | 187,49 | 74,19% | Không |
| Phúc | Cao nhất | HP04–HP14 | 0,9450 | 161,64 | 70,58% | Không |
| Phúc | Thấp nhất | HP08–HP10 | -0,5365 | 0,30 | 6,04% | Có |
| Phúc | Gần −0,121 | HP10–HP16 | -0,1250 | 57,82 | 75,44% | Không |

**Diễn giải điểm cao và điểm âm.** Baseline gần nhau và thời gian đo gần là các giả thuyết có thể khảo sát về tính ổn định tín hiệu. Cần xét đồng thời đường exposure và điều kiện đưa mẫu. Ví dụ, cặp Phúc HP08–HP10 cùng phiên, cách khoảng 18,2 phút, `D_nền` khoảng 6,04% nhưng cosine **−0,5365**. Vì vậy dữ liệu hiện có chưa đủ để quy toàn bộ điểm trên 0,9 cho baseline gần và đo gần giờ.

Giá trị **−0,121** trong ghi chú chưa có cặp UUID và model đi kèm. Bảng ghi cặp gần nhất với giá trị đó trong mỗi nhóm. Cosine âm biểu thị hai embedding khác hướng. Các yếu tố cần kiểm tra ở cặp cụ thể gồm mức và độ trôi baseline, hình dạng exposure, cường độ đáp ứng, cách đưa mẫu và cờ cảm biến.

**Tình trạng nhóm Dương KTX.** Trong hardware hiện có `anhDuong_warn_phongTai` COMPLETE ngày 18/11 và `anhDuong_phongTai` ABORTED cùng ngày. Chưa có lượt mang tên Dương KTX trong phạm vi này, nên chưa thể báo ma trận hoặc khoảng cosine của 10 lượt KTX trên hai ngày liên tiếp theo yêu cầu chỉ dùng hardware. Lượt ABORTED được loại khỏi đầu vào mô hình.

Sáu lượt `Duong_KTX` đã từng được thống kê nằm ở các thư mục ngày 09–10/11 **bên ngoài hardware**. Chúng chưa thuộc tập kết quả của mục này. Khi có đủ UUID và dữ liệu hardware tương ứng, chạy lại theo đúng danh sách sẽ cho khoảng điểm để xác nhận mô tả “quanh 0,8–0,9”.


### 5.4. Kiểm tra cà phê bằng Accuracy và Recall

Cùng ba model Logistic Regression, Random Forest và SVM chạy trên các mẫu hardware đã chọn trong dashboard. Bảng dưới tổng hợp lần kiểm tra **toàn bộ 78 lượt hardware COMPLETE**, gồm bảy tên chứa CF và 71 tên không chứa CF, không phân biệt hoa thường. Cả ba model dự đoán được đủ 78 lượt.

| Model | Đúng / tổng | Accuracy | Phát hiện đúng CF / tổng CF | Recall cà phê |
| --- | ---: | ---: | ---: | ---: |
| Logistic Regression | 67/78 | 85,90% | 5/7 | 71,43% |
| Random Forest | 75/78 | 96,15% | 7/7 | 100,00% |
| SVM RBF | 69/78 | 88,46% | 5/7 | 71,43% |

Trong 78 lượt có **59 lượt trùng raw hash với kho train**, gồm cả bảy lượt CF. Kết quả này mô tả phép kiểm tra toàn thư mục hiện tại. Đánh giá validation và test không trùng được ghi riêng ở mục 5.1.

```text
Accuracy = (số dự đoán đúng) / (số mẫu dự đoán thành công)
Recall cà phê = (số mẫu CF được dự đoán có cà phê) / (số mẫu CF dự đoán thành công)
```

Dashboard dùng cùng quy ước nhãn CF, đếm mẫu lỗi riêng và không cộng mẫu lỗi vào mẫu số. Nếu chỉ chọn một phần danh sách mẫu thì các chỉ số được tính lại theo đúng tập đã chọn. Recall được ghi chưa xác định khi tập chấm không có mẫu CF dự đoán thành công.

## 6. Suy luận, đánh giá và sử dụng trên dashboard

Trong **05 · Danh sách mẫu**, người dùng tick mẫu và bấm **Lưu lựa chọn**. Mục **06 · Phát hiện cà phê** có nút **Chạy cả 3 model** để chạy Logistic Regression, Random Forest và SVM trên cùng các lượt hardware COMPLETE đã chọn. Bảng tổng hợp hiển thị Accuracy, Recall, số mẫu dự đoán và số mẫu lỗi theo thuật toán. Bảng chi tiết hiển thị kết quả từng lượt, đối chiếu tên CF và biểu tượng đúng hoặc sai. Bộ mẫu được chốt tại thời điểm bấm chạy. Mẫu đang chọn trong trình duyệt có thể là một tập con của 78 lượt hardware được chấm toàn thư mục ở mục 5.4.

Trong **04 · Đối sánh**, chọn cấu hình **Kết hợp ba nhánh** để chạy pipeline nhận diện người được mô tả trong báo cáo. Người dùng chọn một lượt truy vấn và đối sánh với các mẫu tham chiếu đã lưu lựa chọn. Cấu hình kết hợp dùng cùng pipeline ba nhánh và trọng số 0,60 / 0,20 / 0,20 đã mô tả. Danh sách hiển thị điểm tương đồng và thứ hạng của từng ứng viên.

### 6.1. Trình tự suy luận trên một lượt đã lưu

1. Chọn lượt đã lưu hoàn chỉnh và đọc metadata, raw cùng artifact tương ứng.
2. Thực hiện kiểm tra chất lượng. Lượt hoặc kênh thiếu điều kiện trả trạng thái chưa thể dự đoán, kèm lý do.
3. Chạy lại tiền xử lý theo mục 3 với các tham số đã học. Trong lượt suy luận, các trọng số và scaler giữ cố định.
4. Với người, tạo embedding 192 chiều cho truy vấn và từng ứng viên, tính điểm ở mục 4.1 rồi xếp hạng. Với cà phê, đưa vector 15 đặc trưng qua từng thuật toán và nhận ba dự đoán độc lập.
5. Hiển thị tên mẫu, UUID, model và kết quả. Khi có nhãn đối chiếu, tính chỉ số người theo mục 5.1 và cà phê theo mục 5.4.
6. Lượt dữ liệu mới chỉ được dùng để cập nhật model khi thực hiện một đợt huấn luyện và đánh giá riêng.

Đối sánh người yêu cầu truy vấn khác ứng viên theo lựa chọn trên dashboard. Trong thực nghiệm báo cáo, áp dụng thêm điều kiện khác phiên. Điểm cosine nằm trên thang −1 đến 1. Giá trị cosine 0,8 biểu thị độ tương đồng trong không gian embedding, còn Accuracy 80% yêu cầu có 80% lượt dự đoán đúng so với nhãn. Ngưỡng nhận người lạ chưa được hiệu chuẩn, nên đầu ra người được trình bày bằng thứ hạng và độ tương đồng.

### 6.2. Phạm vi sử dụng kết quả

Các phép đối chiếu hardware hiện có dùng số lượt nhỏ và mức giao nhau khác nhau theo tác vụ. Những phiên thu tiếp theo cần ghi rõ người, điều kiện có hoặc không có cà phê, đối chứng không khí và môi trường, rồi giữ riêng để đo đồng thời khả năng bắt đúng và báo nhầm. [Mã giao diện](robonose_s3/web/index.html) · [Suy luận cà phê](robonose_s3/coffee_detection/ml.py)

<!-- robonose-v5:start -->
<a id="v5"></a>

## RoboNose — MLP V5 và tiền xử lý

Cấu hình chọn bằng validation tháng 11 là **`frozen_guard`**. Tiền xử lý dùng **median + light3** và MLP **48 → 16 → 12**. Checkpoint chứa bộ hiệu chỉnh MLP và dùng trọng số ResCNN64 gốc. Đường bù được giới hạn theo độ dao động từng kênh.

[Checkpoint V5](models_v5/bao_cao/final/model_v5_final.pt) · [Mã tiền xử lý](models_v5/preprocessing.py) · [Mã model](models_v5/encoder.py) · [Số liệu chấm](models_v5/bao_cao/final/metrics.json) · [Khuyết điểm và bối cảnh](#khuyet-diem-v5)

### Sơ đồ kiến trúc

[Kiến trúc MLP V5 cuối](models_v5/bao_cao/final/so_do_mlp.png)

[Kiến trúc ResCNN64 trong V5](models_v5/bao_cao/final/so_do_rescnn64.png)

[Quy trình tiền xử lý V5](models_v5/bao_cao/final/so_do_tien_xu_ly.png)

```mermaid
flowchart LR
    R["Raw hợp lệ"] --> B["BASELINE 6 × 60"]
    R --> E["EXPOSURE 6 × 120"]
    B --> F["Median cửa sổ + Theil–Sen + residual MAD"]
    F --> Z["Chuẩn hóa 48 đặc trưng"]
    Z --> M["MLP V5"]
    B --> N["Mốc trung vị 30 điểm cuối"]
    N --> X["Trừ nền / log tỷ số + scaler CNN"]
    E --> X
    X --> S["Lọc 3 điểm"]
    M --> Q["Đường bù offset + slope"]
    S --> Y["Tensor Y · 6 × 120"]
    Q --> Y
    Y --> C["ResCNN64 · embedding 64D"]
```

### Toàn bộ tiền xử lý

#### 1. Đọc và kiểm tra dữ liệu

Đọc `raw.csv` và `metadata.json` của lượt `COMPLETE`. Đối chiếu schema, cấu hình cảm biến, profile BME, PWM và tốc độ lấy mẫu với checkpoint ResCNN64. Thứ tự sáu kênh là A0 TGS2602, A1 MQ3 #1, A2 MQ135 #2, A3 MQ3 #2, điện trở gas BME688 và độ ẩm RH.

BASELINE có đúng 60 điểm, EXPOSURE có đúng 120 điểm. Khoảng lấy mẫu trong mỗi pha là `1 ± 0,1 s` và `mono_s` phải tăng trên toàn lượt. Kiểm tra `status`, `valid`, `fresh`, các cờ `new_data`, `gas_valid`, `heater_stable` cho BME688 gas và miền hợp lệ của điện áp, điện trở, độ ẩm. Lượt thiếu điểm hợp lệ hoặc có kênh điện áp/gas phẳng suốt EXPOSURE bị loại. `WAIT_EXPOSURE` chỉ hỗ trợ kiểm tra. Dữ liệu raw được đọc, không nội suy, không điền giá trị thiếu và không ghi đè.

Với mỗi kênh điện áp và gas, chỉ số drift của 30 điểm cuối baseline là `100 × max(60 × |slope OLS|, max − min) / median`. Cấu hình hiện tại ghi cảnh báo khi drift vượt 5%. Khi có ít nhất 24 dòng BASELINE hoặc WAIT_EXPOSURE trong 30 giây trước exposure, bộ kiểm tra xét drift và độ lệch của trung vị so với mốc nền nếu đoạn đó hợp lệ. Độ lệch quá 5% hoặc dữ liệu đoạn trước exposure không hợp lệ đều có cảnh báo riêng. Dòng EXPOSURE đi qua thời điểm đổi ngữ cảnh được đánh dấu.

#### 2. Trừ nền và chuẩn hóa exposure

Với kênh `c`, lấy `b[c] = median(B[c,30:60])` từ 30 điểm cuối BASELINE, đánh số từ 0. Dùng điện trở dương cho tỷ số gas.

```text
d[c,t] = E[c,t] − b[c]                 A0–A3 và RH
d[c,t] = ln(E[c,t] / b[c])             BME688 gas
X[c,t] = (d[c,t] − center_CNN[c]) / scale_CNN[c]
```

`center_CNN` và `scale_CNN` lấy từ checkpoint ResCNN64, cố định khi fit MLP và suy luận. `X` có kích thước `6 × 120`.

#### 3. Tạo 48 đặc trưng baseline

Đặt `L[c] = B[c]` với A0–A3 và RH. Riêng gas, đặt `L[c] = ln(B[c])`. Dùng thời gian monotonic tính bằng giây kể từ đầu BASELINE.

```text
w[c,j] = median(L[c,10j:10j+10]), j = 0..5      36 trung vị cửa sổ
k[c]   = median((L[c,j] − L[c,i]) / (t[j] − t[i]), i < j)
                                                6 độ dốc Theil–Sen
e[c,i] = L[c,i] − k[c] × t[i]
m[c]   = median(|e[c,i] − median(e[c])|)          6 residual MAD
f      = concat(flatten(w), k, m)                48 đặc trưng
z      = clip((f − mean_train) / max(std_train, 10⁻⁶), −4, 4)
```

`mean_train` và `std_train` của MLP chỉ tính từ tập học của mỗi fold. Thống kê MAD tính quanh trung vị phần dư để tách dao động khỏi xu hướng tuyến tính của nền.

#### 4. Từ MLP đến tensor sau xử lý

Với `h = tanh(W₁z + b₁)` và `a = W₂h + b₂`, sáu đầu ra đầu tiên cho `o = 0,5 × tanh(a[0:6])`, sáu đầu ra kế tiếp cho `s = 0,5 × tanh(a[6:12])`. Bộ lọc `light3` dùng trọng số `[1,6,1]/8` của V3, tương đương hệ số `α = 0,25` cho mọi kênh.

```text
S[c,t] = (X[c,t−1] + 6 × X[c,t] + X[c,t+1]) / 8
S[c,0] = X[c,0] và S[c,119] = X[c,119]       giữ hai biên ở bước lọc
u[t]   = −1 + 2t/119
q[c,t] = 0,5 × (o[c] + s[c] × u[t])          |q[c,t]| ≤ 0,5
Y[c,t] = S[c,t] + q[c,t]
```

Khởi tạo lớp ra bằng 0 nên `q = 0` lúc bắt đầu học. Giới hạn `0,5` áp dụng cho phần cộng `q` sau lọc. Tensor `Y` vẫn có kích thước `6 × 120` và là đầu vào ResCNN64. `Y` đã chuẩn hóa, nên đơn vị khác dữ liệu gốc V, Ω và %RH.

#### 5. Huấn luyện và cách chấm

Đóng băng ResCNN64 và truyền gradient qua encoder về MLP. Thiết lập V2 grouped dùng AdamW, LR `0,003`, batch tối đa 24, 20 epoch và seed 42. Loss dùng cross-entropy có trọng số nghịch căn bậc hai tần suất lớp, phạt độ lệch so với tín hiệu `light3` và contrastive với các lượt train khác ngày, temperature `0,15`.

```text
L = CE + 0,25 × mean((Y − light3(X))²) + 0,5 × L_contrastive
```

CNN trả embedding 64 chiều chuẩn L2. Đối sánh xếp hạng theo cosine và lấy Top-1, Macro Recall, MRR. Validation giữ riêng từng ngày. Hardware được chấm khác phiên.

#### Giới hạn đường bù đã thử

Tùy chọn `guard` lấy `d = MAD(S)` trên 120 điểm của từng kênh exposure, rồi đặt `budget = clip(2d, 0,02, 0,5)`. Nó nhân toàn bộ đường bù qua thời gian của kênh với `min(1, budget / max(max|q|, 10⁻⁶))`. Median trong `guard` dùng phần tử giữa thấp hơn khi số điểm chẵn, theo `torch.median`. Cách này giữ dạng offset + slope và giảm độ bù ở kênh ít biến thiên.

### Kiến trúc và quy trình của model

| Khối | Thao tác | Kích thước đầu ra |
|---|---|---:|
| Đầu vào | Exposure sau tiền xử lý và MLP | `6 × 120` |
| Stem | Conv1d `6 → 32`, kernel 7, GroupNorm 8 nhóm, GELU | `32 × 120` |
| Residual 1 | Hai Conv1d, kernel 5, stride 1, nhánh tắt identity | `32 × 120` |
| Residual 2 | Hai Conv1d, kernel 5, stride 2 ở lớp đầu, nhánh tắt Conv1d `1 × 1` | `64 × 60` |
| Residual 3 | Hai Conv1d, kernel 3, stride 2 ở lớp đầu, nhánh tắt Conv1d `1 × 1` | `128 × 30` |
| Pooling | Ghép mean và max theo thời gian | `256` |
| Embedding head | Linear `256 → 128`, GELU, dropout 0,2 trong kiến trúc, Linear `128 → 64`, chuẩn L2 | `64` |
| Phân lớp khi học | `12 × cosine` giữa embedding và 9 vector lớp cố định | `9` |

ResCNN64 có **168,960 tham số** kể cả đầu phân lớp. Các cấu hình `tuned` chỉ cập nhật **123,584 tham số** ở Residual 3 và embedding head. Mỗi residual block dùng GroupNorm sau hai phép tích chập, GELU sau tích chập đầu và sau cộng nhánh tắt.

1. Fit MLP trong từng fold tháng 11, giữ CNN gốc cố định như bước tiền xử lý nêu trên.
2. Với nhánh `tuned`, khóa MLP, stem, Residual 1–2 và đầu phân lớp. Fine-tune Residual 3 và embedding head bằng AdamW, LR `0.0001`, 8 epoch, batch tối đa 24, weight decay 0,01 và seed 42. Dùng `eval()` để dropout tắt trong phép fine-tune.
3. Loss encoder là `CE + 0,5 × L_rank + 0,1 × L_anchor`. CE dùng trọng số nghịch căn tần suất lớp. `L_rank = max(0, 0,15 + cosine âm khó nhất − cosine dương khó nhất)` với cặp khác phiên trong batch. `L_anchor = mean(1 − cosine(embedding mới, embedding CNN gốc trên light3))` trên cùng lượt.
4. Chọn cấu hình trên validation giữ riêng từng ngày theo Macro Recall, rồi MRR. Sau khi chốt, chạy suy luận cho ngày 1–4/12. Kho ứng viên và cách chấm giống nhau cho cả bốn cấu hình.

Suy luận đưa `Y` vào ResCNN64, chuẩn L2 embedding và xếp hạng bằng cosine. Đợt test này đo thứ hạng trong kho ứng viên, chưa hiệu chuẩn ngưỡng từ chối người lạ.

<a id="v5-test"></a>

### Test và đánh giá

Dùng **68 lượt từ `archive` / 9 nhãn**. Dữ liệu ngày 1–4/12 được giữ ngoài quá trình fit và chọn cấu hình. CNN gốc đã học trên một số ngày tháng 11 trùng fold validation. Tập tháng 12 đã xuất hiện trong phân tích trước đó, nên đây là phép giữ riêng theo thời gian của lần huấn luyện này.

Tháng 12 có 44 lượt hợp lệ, 6 lượt loại trước chấm và 19 lượt truy vấn thiếu ứng viên phù hợp. Đối sánh thường chỉ dùng ứng viên khác phiên. Các lượt xác minh ngày 4/12 có kho đăng ký riêng.

`frozen` giữ CNN gốc, `tuned` mở Residual 3 và embedding head. Hậu tố `guard` dùng giới hạn theo MAD.

| Cấu hình | Top-1 validation | Macro Recall | MRR validation | Top-1 tháng 12 khác phiên | MRR tháng 12 | Xác minh 4/12 |
|---|---:|---:|---:|---:|---:|---:|
| `frozen` | 38/47 | 78.18% | 0.8341 | 3/18 | 0.2942 | 2/4 |
| `frozen_guard` **(đã chọn)** | 39/47 | 80.18% | 0.8518 | 3/18 | 0.3191 | 2/4 |
| `tuned` | 38/47 | 76.75% | 0.8258 | 2/18 | 0.2828 | 2/4 |
| `tuned_guard` | 38/47 | 77.32% | 0.8322 | 3/18 | 0.3273 | 2/4 |

| Ngày test | Top-1 khác phiên của cấu hình đã chọn | MRR |
|---|---:|---:|
| 2026-12-01 | 0/7 | 0.1100 |
| 2026-12-02 | 0/2 | 0.0801 |
| 2026-12-03 | 0/2 | 0.2708 |
| 2026-12-04 | 3/7 | 0.6102 |

Trên mốc hardware tháng 11 đã dùng trước đây, cấu hình đã chọn đạt **7/13** Top-1.

#### Kết quả các lần thử trước

Trên cùng 47 truy vấn validation và 13 lượt hardware, đối chứng V3 fit lại đạt `36/47` và `6/13`. V5 mean trước khi thêm `light3` đạt `38/47` và `6/13`. Sau lọc `light3`, V5 mean và median cùng đạt `7/13`, với MRR hardware lần lượt là `0,6821` và `0,6949`. Hai cấu hình làm mịn thích nghi cùng đạt `6/13`, nên quy trình hiện tại dùng `light3` cố định. Checkpoint V3 cũ đạt `8/13` và MRR `0,7372` trên tập này.

Trong đợt đối chiếu **1–4/12/2026**, các bản V5 mean và median **trước khi thêm `light3`** cùng đạt `3/18` Top-1 khác phiên. V3 và V4 cũng đạt `3/18`. Trong bài đăng ký–xác minh riêng ngày 4/12, mỗi cấu hình đạt `2/4`. Đây là mốc của đợt đo cũ với các checkpoint đã dùng lúc đó.

| Model đợt 1–4/12 | Top-1 khác phiên | MRR khác phiên | Đăng ký–xác minh |
|---|---:|---:|---:|
| ResCNN64 gốc | 2/18 | 0,2751 | 2/4 |
| V3 | 3/18 | 0,3017 | 2/4 |
| V4 | 3/18 | 0,3013 | 2/4 |
| V5 mean trước lọc light3 | 3/18 | 0,2919 | 2/4 |
| V5 median trước lọc light3 | 3/18 | 0,2860 | 2/4 |

<!-- v5-head-features:start -->
#### Benchmark head-only và 36 đặc trưng

Cả ba cấu hình dùng cùng tensor sau `median + light3 + MLP guard`. MLP được fit riêng trên phần train của mỗi fold. `head_only_guard` chỉ cập nhật hai lớp Linear của embedding head, giữ loss và anchor hiện tại. `features36_guard` dùng Euclid trọng số đều trên 36 đặc trưng, với median và IQR fit riêng trên phần train. Không có chiều nào chạm sàn scale `0,05`.

| Cấu hình | Top-1 validation tháng 11 | Macro Recall tháng 11 | MRR tháng 11 | Top-1 khác phiên 1–4/12 | MRR 1–4/12 | Xác minh 4/12 |
|---|---:|---:|---:|---:|---:|---:|
| `frozen_guard` | **39/47** | **80,18%** | **0,8518** | 3/18 | 0,3191 | 2/4 |
| `head_only_guard` | 38/47 | 77,32% | 0,8306 | 3/18 | 0,3442 | 2/4 |
| `features36_guard` | 8/47 | 15,82% | 0,3180 | **6/18** | **0,4431** | **3/4** |

Validation tháng 11 chọn `frozen_guard` trước khi mở test tháng 12. Trên 18 truy vấn khác phiên tháng 12, bộ 36 đặc trưng sửa thêm **3 lượt** đã đoán sai, gồm một lượt Tài và hai lượt Huy, đồng thời giữ đúng cả 3 lượt đã đúng. Với xác minh ngày 4/12, nó sửa cả hai lượt Tài và làm sai một lượt Dương từng đúng. Head-only giữ đúng cùng các UUID với V5 trên cả hai giao thức tháng 12.

**Giới hạn so sánh.** Có **63/68 lượt archive** trùng UUID hoặc hash với kho tham chiếu của CNN gốc, và **5 ngày** archive trùng ngày encoder đã học. Kho tham chiếu có 81 lượt. Báo cáo encoder ghi 77 lượt học, nên số trùng này chỉ xác nhận giao với kho tham chiếu. Kết quả validation tháng 11 chịu ảnh hưởng của encoder huấn luyện trước. Test tháng 12 được giữ ngoài mọi bước fit và chọn cấu hình trong lần chạy này.

Chạy lại qua `python -B -m models_v5.benchmark_head_features` bằng môi trường Python của dự án. Chương trình xuất `metrics.json`, `validation_by_uuid.csv`, `december_by_uuid.csv`, `rank_changes.csv` và `integrity_checks.json` dưới `runtime/v5_head_features_benchmark`.
#### Bộ ba mẫu Tài đạt cosine ≥ 0,80 với V5

| Mẫu A | Mẫu B | Điều kiện | Cosine V5 |
|---|---|---|---:|
| 72e8f501 | 031ec545 | Khác ngày | **0.8566** |
| 72e8f501 | 2c98945e | Khác ngày | **0.8641** |
| 031ec545 | 2c98945e | Cùng ngày | **0.8082** |

[Mẫu 72e8f501](#mau-07) và [mẫu 031ec545](#mau-09) đã có ảnh trong bộ 10 lượt test. Mẫu 2c98945e có thêm một cặp ảnh dưới đây. Cả ba cặp trực tiếp đều vượt 0,80. Đây là điểm của nhóm cùng người đã biết nhãn. Trong đối sánh 04→03, mẫu 2c98945e vẫn xếp Tuấn trên Tài với cosine 0,8774 so với 0,8641.

**Data gốc · 2c98945e**

[Data gốc của Tài 2c98945e](models_v5/bao_cao/final/tai_2c98945e/data_goc.png)

**Data sau xử lý · 2c98945e**

[Data sau xử lý của Tài 2c98945e](models_v5/bao_cao/final/tai_2c98945e/data_sau_xu_ly.png)

<!-- v5-head-features:end -->

### Đồ thị của 10 mẫu tháng 12

Có **10 lượt minh họa**. Mẫu được chọn theo ngày và drift nền, có cả lượt đúng, sai hoặc thiếu ứng viên. Ảnh gốc có BASELINE và EXPOSURE. Ảnh sau xử lý vẽ đúng 120 điểm EXPOSURE đưa vào CNN. Cả hai dùng mốc thời gian `0 s` tại đầu EXPOSURE.

| Mẫu | Người | Ngày thu | Drift nền | Cảnh báo |
|---|---|---|---:|---:|
| [Mẫu 1](#mau-01) | chau | 2026-12-01 | 0.76% | 0 |
| [Mẫu 2](#mau-02) | toan | 2026-12-01 | 2.20% | 1 |
| [Mẫu 3](#mau-03) | son | 2026-12-01 | 0.97% | 0 |
| [Mẫu 4](#mau-04) | Anh | 2026-12-02 | 1.49% | 0 |
| [Mẫu 5](#mau-05) | Anh | 2026-12-02 | 2.54% | 0 |
| [Mẫu 6](#mau-06) | tuan | 2026-12-03 | 0.89% | 0 |
| [Mẫu 7](#mau-07) | Tài | 2026-12-03 | 1.66% | 0 |
| [Mẫu 8](#mau-08) | Huy | 2026-12-04 | 1.10% | 0 |
| [Mẫu 9](#mau-09) | Tài | 2026-12-04 | 5.74% | 1 |
| [Mẫu 10](#mau-10) | Dương | 2026-12-04 | 1.24% | 1 |

<a id="mau-01"></a>

#### Mẫu 1 — chau

Ngày thu 2026-12-01 · UUID `47add980-75a2-4beb-9941-105052018906` · Drift **0.76%** · 0 cảnh báo.

Lượt minh họa tín hiệu thiếu ứng viên phù hợp để tính Top-1.

**Data gốc**

[Data gốc mẫu 1](models_v5/bao_cao/final/mau_01/data_goc.png)

**Data sau xử lý**

[Data sau xử lý mẫu 1](models_v5/bao_cao/final/mau_01/data_sau_xu_ly.png)

[CSV data gốc](models_v5/bao_cao/final/mau_01/data_goc.csv) · [CSV data sau xử lý](models_v5/bao_cao/final/mau_01/data_sau_xu_ly.csv)

---


<a id="mau-02"></a>

#### Mẫu 2 — toan

Ngày thu 2026-12-01 · UUID `8a08f4ec-1276-4b72-9432-3767bb799f26` · Drift **2.20%** · 1 cảnh báo.

Đối sánh khác phiên. Model xếp **Huy** hạng 1 với cosine **0.916**. Hạng đầu tiên của mẫu đúng là **8**, margin **-0.114**.

**Data gốc**

[Data gốc mẫu 2](models_v5/bao_cao/final/mau_02/data_goc.png)

**Data sau xử lý**

[Data sau xử lý mẫu 2](models_v5/bao_cao/final/mau_02/data_sau_xu_ly.png)

[CSV data gốc](models_v5/bao_cao/final/mau_02/data_goc.csv) · [CSV data sau xử lý](models_v5/bao_cao/final/mau_02/data_sau_xu_ly.csv)

---


<a id="mau-03"></a>

#### Mẫu 3 — son

Ngày thu 2026-12-01 · UUID `9189b8d3-35fb-40d1-8097-9c78b1ed064f` · Drift **0.97%** · 0 cảnh báo.

Lượt minh họa tín hiệu thiếu ứng viên phù hợp để tính Top-1.

**Data gốc**

[Data gốc mẫu 3](models_v5/bao_cao/final/mau_03/data_goc.png)

**Data sau xử lý**

[Data sau xử lý mẫu 3](models_v5/bao_cao/final/mau_03/data_sau_xu_ly.png)

[CSV data gốc](models_v5/bao_cao/final/mau_03/data_goc.csv) · [CSV data sau xử lý](models_v5/bao_cao/final/mau_03/data_sau_xu_ly.csv)

---


<a id="mau-04"></a>

#### Mẫu 4 — Anh

Ngày thu 2026-12-02 · UUID `2ed1de02-baf7-4a47-ab09-a2df267a14d5` · Drift **1.49%** · 0 cảnh báo.

Lượt minh họa tín hiệu thiếu ứng viên phù hợp để tính Top-1.

**Data gốc**

[Data gốc mẫu 4](models_v5/bao_cao/final/mau_04/data_goc.png)

**Data sau xử lý**

[Data sau xử lý mẫu 4](models_v5/bao_cao/final/mau_04/data_sau_xu_ly.png)

[CSV data gốc](models_v5/bao_cao/final/mau_04/data_goc.csv) · [CSV data sau xử lý](models_v5/bao_cao/final/mau_04/data_sau_xu_ly.csv)

---


<a id="mau-05"></a>

#### Mẫu 5 — Anh

Ngày thu 2026-12-02 · UUID `60bffe0e-24fd-4833-8a65-8c9b888f40c9` · Drift **2.54%** · 0 cảnh báo.

Lượt minh họa tín hiệu thiếu ứng viên phù hợp để tính Top-1.

**Data gốc**

[Data gốc mẫu 5](models_v5/bao_cao/final/mau_05/data_goc.png)

**Data sau xử lý**

[Data sau xử lý mẫu 5](models_v5/bao_cao/final/mau_05/data_sau_xu_ly.png)

[CSV data gốc](models_v5/bao_cao/final/mau_05/data_goc.csv) · [CSV data sau xử lý](models_v5/bao_cao/final/mau_05/data_sau_xu_ly.csv)

---


<a id="mau-06"></a>

#### Mẫu 6 — tuan

Ngày thu 2026-12-03 · UUID `2e59955b-146d-40a4-83d7-5f554e75bd17` · Drift **0.89%** · 0 cảnh báo.

Lượt minh họa tín hiệu thiếu ứng viên phù hợp để tính Top-1.

**Data gốc**

[Data gốc mẫu 6](models_v5/bao_cao/final/mau_06/data_goc.png)

**Data sau xử lý**

[Data sau xử lý mẫu 6](models_v5/bao_cao/final/mau_06/data_sau_xu_ly.png)

[CSV data gốc](models_v5/bao_cao/final/mau_06/data_goc.csv) · [CSV data sau xử lý](models_v5/bao_cao/final/mau_06/data_sau_xu_ly.csv)

---


<a id="mau-07"></a>

#### Mẫu 7 — Tài

Ngày thu 2026-12-03 · UUID `72e8f501-2b55-417f-b153-3fdd58e655b7` · Drift **1.66%** · 0 cảnh báo.

Đối sánh khác phiên. Model xếp **chau** hạng 1 với cosine **0.952**. Hạng đầu tiên của mẫu đúng là **24**, margin **-0.444**.

**Data gốc**

[Data gốc mẫu 7](models_v5/bao_cao/final/mau_07/data_goc.png)

**Data sau xử lý**

[Data sau xử lý mẫu 7](models_v5/bao_cao/final/mau_07/data_sau_xu_ly.png)

[CSV data gốc](models_v5/bao_cao/final/mau_07/data_goc.csv) · [CSV data sau xử lý](models_v5/bao_cao/final/mau_07/data_sau_xu_ly.csv)

---


<a id="mau-08"></a>

#### Mẫu 8 — Huy

Ngày thu 2026-12-04 · UUID `2c413eba-6fbb-4375-9fe9-1addd5641ed7` · Drift **1.10%** · 0 cảnh báo.

Đối sánh khác phiên. Model xếp **Phúc** hạng 1 với cosine **0.945**. Hạng đầu tiên của mẫu đúng là **2**, margin **-0.005**.

**Data gốc**

[Data gốc mẫu 8](models_v5/bao_cao/final/mau_08/data_goc.png)

**Data sau xử lý**

[Data sau xử lý mẫu 8](models_v5/bao_cao/final/mau_08/data_sau_xu_ly.png)

[CSV data gốc](models_v5/bao_cao/final/mau_08/data_goc.csv) · [CSV data sau xử lý](models_v5/bao_cao/final/mau_08/data_sau_xu_ly.csv)

---


<a id="mau-09"></a>

#### Mẫu 9 — Tài

Ngày thu 2026-12-04 · UUID `031ec545-959e-47c8-8818-896de6b7893a` · Drift **5.74%** · 1 cảnh báo.

Xác minh với kho đăng ký. Model xếp **Phúc** hạng 1 với cosine **0.817**. Hạng đầu tiên của mẫu đúng là **3**, margin **-0.421**.

**Data gốc**

[Data gốc mẫu 9](models_v5/bao_cao/final/mau_09/data_goc.png)

**Data sau xử lý**

[Data sau xử lý mẫu 9](models_v5/bao_cao/final/mau_09/data_sau_xu_ly.png)

[CSV data gốc](models_v5/bao_cao/final/mau_09/data_goc.csv) · [CSV data sau xử lý](models_v5/bao_cao/final/mau_09/data_sau_xu_ly.csv)

---


<a id="mau-10"></a>

#### Mẫu 10 — Dương

Ngày thu 2026-12-04 · UUID `ae4c9651-3b88-44b9-bd4a-f48601319d45` · Drift **1.24%** · 1 cảnh báo.

Xác minh với kho đăng ký. Model xếp **Dương** hạng 1 với cosine **0.910**. Hạng đầu tiên của mẫu đúng là **1**, margin **+0.209**.

**Data gốc**

[Data gốc mẫu 10](models_v5/bao_cao/final/mau_10/data_goc.png)

**Data sau xử lý**

[Data sau xử lý mẫu 10](models_v5/bao_cao/final/mau_10/data_sau_xu_ly.png)

[CSV data gốc](models_v5/bao_cao/final/mau_10/data_goc.csv) · [CSV data sau xử lý](models_v5/bao_cao/final/mau_10/data_sau_xu_ly.csv)

---

### Cách dùng

Chạy từ thư mục gốc của workspace bằng môi trường Python có PyTorch.

```powershell
& 'D:/PBL6/.venv/Scripts/python.exe' -B -m models_v5.final --report-only
```

Dùng `--inspect <thư-mục-lượt>` để xuất tín hiệu trước/sau của một lượt. Dùng `--clean-root data_clean` để train lại cùng pipeline và lưu kết quả dưới `runtime/v5_clean`.
<!-- robonose-v5:end -->

<a id="khuyet-diem-v5"></a>

## RoboNose — Khuyết điểm hiện tại của MLP V5 và model

Ghi nhận ngày **05/12/2026**. Checkpoint hiện tại là `frozen_guard`, gồm V5 median + `light3`, MLP giới hạn đường bù bằng MAD theo từng kênh và ResCNN64 đóng băng. Các phần sau tách kết quả mới khỏi chẩn đoán của checkpoint V5 trước khi thêm `guard`. Kiến trúc, công thức và 10 đồ thị test nằm trong [báo cáo chính](#v5).

### 1. Kết quả thử model mới

Chọn cấu hình trên validation tháng 11. Cả bốn ngày 1–4/12 chỉ dùng sau khi chốt. `frozen_guard` đạt **39/47**, Macro Recall **80,18%**, so với **38/47** và **78,18%** của V5 cũ. Trên test tháng 12, cả hai đạt **3/18** khác phiên. MRR tăng từ **0,2942** lên **0,3191**. Kịch bản đăng ký–xác minh ngày 4/12 giữ **2/4**.

- Mở **Residual 3 và embedding head** đã cập nhật **123.584/168.960 tham số** của ResCNN64. Nhánh fine-tune với `guard` đạt **38/47** trên validation và **3/18** tháng 12. MRR tháng 12 **0,3273** cao hơn `frozen_guard`, nhưng kết quả này được xem sau khi chọn, nên checkpoint vẫn giữ encoder đóng băng. Nhánh fine-tune không `guard` đạt **2/18** trên tháng 12. Trên mốc hardware tháng 11, hai nhánh fine-tune đạt **4/13** và **5/13**, trong khi `frozen_guard` đạt **7/13**.
- Kết quả khác phiên của `frozen_guard` chỉ đúng ở nhóm **Huy 3/7**. Tài **0/4** và Toàn **0/7**. Hai lượt xác minh đúng ngày 4/12 là Dương và Phúc. Cả hai lượt Tài đều sai. Model hiện chưa có ngưỡng từ chối người lạ đã hiệu chuẩn.
- Mức bù trên lượt Phúc `852e9296` giảm từ **0,329** xuống **0,210**. Cosine embedding so với trước MLP tăng từ **0,101** lên **0,431**, nhưng lượt đúng vẫn đứng hạng 4. Lượt Tài `56b6a5d4` có margin cải thiện từ **−0,145** lên **−0,125** và vẫn sai Top-1. `guard` giảm mức biến dạng ở ca Phúc, chưa giải quyết thứ hạng của hai ca lỗi.
- Trong 44 lượt hợp lệ của tháng 12, **792/1.584** giá trị trung vị cửa sổ vượt miền `±4` khi dùng thống kê tháng 11. `guard` giới hạn đầu ra MLP. Vấn đề lệch phân phối ở đầu vào vẫn còn.

[Bảng đánh giá mới](#v5-test) · [Kết quả chi tiết theo UUID](models_v5/bao_cao/final/metrics.json)

### 2. Kết quả kiểm tra theo từng bước trước khi thêm guard

Các cấu hình dưới đây dùng cùng 13 lượt hardware, cùng ứng viên khác phiên và cùng ResCNN64. Mỗi hàng chỉ thay đổi bước xử lý tín hiệu hoặc bộ hiệu chỉnh được nạp.

| Đầu vào ResCNN64 | Top-1 | Phúc | Tài | MRR |
|---|---:|---:|---:|---:|
| Trừ nền và chuẩn hóa | 7/13 | 5/8 | 2/5 | 0,6692 |
| Thêm `light3` | 7/13 | 5/8 | 2/5 | 0,6821 |
| Thêm MLP V5 | 7/13 | 6/8 | 1/5 | 0,6949 |
| `light3` và checkpoint MLP V3 cũ | 8/13 | 6/8 | 2/5 | 0,7372 |

V5 cải thiện hạng trung bình so với chỉ dùng `light3`. Top-1 tổng giữ ở 7/13 vì Phúc tăng một lượt đúng và Tài giảm một lượt đúng. Trên đợt 1–4/12, checkpoint V5 cuối và V3 cùng đúng **3/18** khi đối sánh khác phiên, với MRR lần lượt **0,2942** và **0,3017**. Cả hai đúng **0/4** truy vấn của Tài trong phép thử đó. Bảng tháng 12 trong báo cáo chính trình bày đợt chạy trước với V5 chưa có `light3`. [Chỉ số chính và kết quả theo người](models_v5/bao_cao/final/metrics.json)

### 3. Các khuyết điểm đã quan sát trước khi thêm guard

#### Đường bù có thể làm embedding đổi hướng mạnh

- Lượt Phúc `852e9296-b978-4f6c-bfb2-dd4cf778bbfb` từ đúng hạng 1 sau `light3` xuống hạng 4 sau MLP V5. Cosine giữa embedding trước và sau MLP của chính lượt này chỉ còn **0,101**. Mức bù tuyệt đối lớn nhất là **0,329** đơn vị chuẩn hóa, trong giới hạn **0,5**. [Danh sách lượt Phúc tháng 11](#53-đối-sánh-cùng-người--tài-phúc-và-dương-trong-hardware)
- Lượt Tài `56b6a5d4-af97-4447-a0b0-df674d9f133c` đứng đúng hạng 1 với `light3`. Khi bật MLP cho cả truy vấn và kho ứng viên, điểm của ứng viên cùng người tốt nhất tăng từ **0,291** lên **0,322**. Điểm của ứng viên khác người tốt nhất tăng từ **0,143** lên **0,467**, và lượt Phúc ở trên lên hạng 1. [Danh sách lượt Tài tháng 11](#53-đối-sánh-cùng-người--tài-phúc-và-dương-trong-hardware)
- Loss hiện phạt mức thay đổi trên **tín hiệu**, đồng thời dùng cross-entropy và contrastive khác ngày. Điều tra trên cho thấy một đường bù nằm trong giới hạn vẫn có thể làm thứ hạng đảo mạnh. [Mã huấn luyện và loss](models_v2/improve.py#L79)

#### Đặc trưng nền ở hardware lệch so với tập học

- Trong **36 đặc trưng trung vị theo cửa sổ** của mỗi lượt, tập học có **0/2.448** giá trị vượt ngưỡng chuẩn hóa `±4`, còn hardware có **150/468** giá trị vượt ngưỡng và bị chặn. Các vị trí vượt ngưỡng tập trung ở A0, A2 và A3.
- Cả **5 lượt hardware của Tài** đều có **18/36** đặc trưng cửa sổ bị chặn. V5 chỉ học từ **5 lượt Tài** ở phòng Tài và E205, còn các lượt hardware của Tài được thu ở E304 và F209. Khi nhiều giá trị cùng bị đưa về `−4` hoặc `+4`, MLP mất thông tin về độ lớn chênh lệch giữa những giá trị đó.
- Quan sát này xác nhận lệch phân phối ở đầu vào MLP. Mức đóng góp riêng của clipping vào số lượt nhận sai vẫn cần một phép thử có đối chứng. [Mã đặc trưng và nạp checkpoint](models_v5/preprocessing.py) · [Chuẩn hóa và chặn đầu vào MLP](models_v2/learned.py#L41)

#### Dữ liệu và phép chấm còn hạn chế

- V5 học trên **68 lượt thuộc 9 nhãn**. Phúc có 4 lượt trong cùng một ngày và một phiên, nên loss contrastive khác ngày thiếu cặp dương cho nhãn này. Tài có 5 lượt từ ba phiên. Checkpoint V3 cũ fit trên **93 lượt**. Phép đối chiếu hai checkpoint phản ánh cả thiết kế bộ hiệu chỉnh lẫn tập học khác nhau.
- Validation giữ riêng từng ngày khi fit MLP. Một số ngày trong archive từng được dùng để học ResCNN64 gốc. Tập 13 lượt hardware cũng đã được xem qua nhiều vòng thử nghiệm. Các kết quả hiện tại phù hợp để so cấu hình và tìm ca lỗi. Cần phiên mới để xác nhận khả năng tổng quát.
- `data_clean` chỉ giữ các lượt V3 nhận diện đúng. Khi dùng để train lại, cần giữ riêng tập đánh giá **trước khi lọc** để tập đánh giá vẫn có cả lượt khó và các điều kiện thu mà V3 xử lý kém. [Báo cáo tập học V3](models_v3/identity_report.json) · [Báo cáo lọc dữ liệu](#loc-du-lieu-v3)

### 4. Những điều còn cần kiểm chứng

**Hiệu chỉnh V5 và ResCNN64 đóng băng có thể chưa phối hợp tốt khi nền đổi phiên hoặc đổi phòng.** Hai bằng chứng trực tiếp là đặc trưng nền bị chặn nhiều trên hardware và một số embedding đổi hướng mạnh sau khi cộng đường bù. Vì V3 dùng cùng ResCNN64 và vẫn đạt 8/13, dữ liệu hiện tại chưa tách được lỗi riêng của CNN khỏi lỗi của MLP và lệch tập học.

Thử nghiệm đã so encoder đóng băng và mở khối cuối trên cùng dữ liệu. Kết quả chưa cho thấy nên mở khóa encoder với cấu hình fine-tune hiện tại. Để tách lỗi do lệch nền khỏi lỗi của encoder, có thể kiểm tra lại scaler đầu vào MLP theo phiên/phòng với CNN cố định, rồi so với phương án chỉ mở embedding head. Cần các phiên mới có cùng người ở nhiều phòng và người khác nhau trong cùng điều kiện thu. Báo riêng Top-1, MRR theo người và `margin = cosine cùng người cao nhất − cosine khác người cao nhất`, đặc biệt cho Tài và Toàn. [Mã fine-tune model](models_v5/encoder.py) · [Mã giữ riêng ngày 1–4/12](models_v5/december.py)

### 5. Bổ sung sau benchmark head-only và 36 đặc trưng

- Chỉ mở embedding head đã cập nhật **41.152 tham số**. So sánh tensor xác nhận mọi lớp bên ngoài head giữ nguyên. Head-only mất một lượt đúng của Toàn trên validation, từ **5/7 xuống 4/7**. Trên tháng 12, MRR khác phiên tăng từ **0,3191** lên **0,3442**, với cùng **3/18 UUID đúng**.
- Ranking loss có **356/544 lượt đi qua batch đủ cặp khác phiên** ở lần fit toàn archive. Với Tài, tỷ lệ là **29/40**. Phúc có **0/32** vì toàn bộ lượt train của nhãn này nằm trong một phiên. Kết quả theo fold và theo nhãn nằm trong `integrity_checks.json` của benchmark.
- Bộ 36 đặc trưng đạt **6/18** khác phiên tháng 12, gồm **Huy 5/7**, **Tài 1/4**, **Toàn 0/7**. Validation tháng 11 chỉ đạt **8/47**. Chênh lệch giữa hai tập và phần giao với kho tham chiếu CNN gốc khiến việc chọn model theo một bảng duy nhất dễ thiên lệch.
- Checkpoint chính vẫn là `frozen_guard`. Bộ 36 đặc trưng là ứng viên để đối chiếu trong đợt thu mới với các người đã biết qua nhiều phòng. [Bảng kết quả đầy đủ](#benchmark-head-only-và-36-đặc-trưng) · [Mã benchmark](models_v5/benchmark_head_features.py)

<a id="doi-sanh-v1-v5"></a>

## V1–V5 — Hai lượt lấy mùi của cùng một người

Đo trên **44 lượt người ngày 1–4/12** và **13 lượt hardware tháng 11**. Loại 6 lượt trước khi chấm tháng 12, gồm đối chứng không khí và lượt lỗi hoặc chưa chốt. Mỗi cặp dùng cùng UUID ở cả năm model. Báo cáo kiểm tra hai lượt đo mang cùng nhãn người.

V1 dùng ResCNN64 gốc của web, V2 dùng `v2-grouped`, V3 dùng checkpoint làm mịn, V4 dùng ba nhánh fusion, V5 dùng `frozen_guard`. Điểm 0,80 chỉ dùng để đếm cặp. AUC là xác suất xếp một cặp cùng người trên một cặp khác người, tính nửa điểm khi hòa. Nhiều cặp dùng chung lượt đo.

[CSV đầy đủ từng cặp và năm điểm](runtime/doi_sanh_cung_nguoi_v1_v5/cap_mau_v1_v5.csv)

### Tháng 12 · khác phiên

Có **38 cặp cùng người** và **764 cặp khác người**.

| Model | Trung vị cùng người | Trung vị khác người | Cùng người ≥0,80 | Khác người ≥0,80 | AUC cặp |
|---|---:|---:|---:|---:|---:|
| V1 | 0.6571 | 0.5974 | 7/38 | 144/764 | 0.5385 |
| V2 | 0.6645 | 0.5698 | 7/38 | 112/764 | 0.5393 |
| V3 | 0.6439 | 0.5826 | 7/38 | 138/764 | 0.5338 |
| V4 | 0.6553 | 0.5930 | 7/38 | 133/764 | 0.5378 |
| V5 | 0.7234 | 0.6515 | 11/38 | 168/764 | 0.5302 |

### Tháng 12 · khác ngày

Có **26 cặp cùng người** và **655 cặp khác người**.

| Model | Trung vị cùng người | Trung vị khác người | Cùng người ≥0,80 | Khác người ≥0,80 | AUC cặp |
|---|---:|---:|---:|---:|---:|
| V1 | 0.3682 | 0.5898 | 2/26 | 115/655 | 0.4366 |
| V2 | 0.3557 | 0.5612 | 2/26 | 91/655 | 0.4490 |
| V3 | 0.2996 | 0.5708 | 2/26 | 115/655 | 0.4344 |
| V4 | 0.3494 | 0.5795 | 2/26 | 108/655 | 0.4385 |
| V5 | 0.3637 | 0.6416 | 4/26 | 140/655 | 0.4188 |

### Tháng 11 · khác phiên

Có **26 cặp cùng người** và **36 cặp khác người**.

| Model | Trung vị cùng người | Trung vị khác người | Cùng người ≥0,80 | Khác người ≥0,80 | AUC cặp |
|---|---:|---:|---:|---:|---:|
| V1 | -0.0193 | -0.0181 | 1/26 | 0/36 | 0.5224 |
| V2 | 0.0052 | -0.0125 | 1/26 | 0/36 | 0.5609 |
| V3 | 0.0092 | -0.0259 | 1/26 | 0/36 | 0.5791 |
| V4 | -0.0031 | -0.0192 | 1/26 | 0/36 | 0.5385 |
| V5 | 0.0437 | 0.0505 | 1/26 | 0/36 | 0.5075 |

### Đăng ký và xác minh ngày 4/12

Mỗi lượt xác minh xếp hạng ba mẫu đăng ký của Dương, Phúc và Tài. Bảng điểm cùng người lấy đúng cặp đăng ký và xác minh.

| Người | Lượt xác minh | V1 | V2 | V3 | V4 | V5 |
|---|---|---:|---:|---:|---:|---:|
| Dương | `ae4c9651` | 0.8907 | 0.8908 | 0.8827 | 0.8891 | 0.9095 |
| Phúc | `ee5096a8` | 0.9010 | 0.9056 | 0.8958 | 0.9009 | 0.9024 |
| Tài | `031ec545` | 0.4576 | 0.4397 | 0.4095 | 0.4444 | 0.3965 |
| Tài | `2c98945e` | 0.5811 | 0.5306 | 0.5506 | 0.5649 | 0.5432 |

| Model | Top-1 khác phiên tháng 12 | Top-1 xác minh ngày 4/12 |
|---|---:|---:|
| V1 | 2/18 | 2/4 |
| V2 | 3/18 | 2/4 |
| V3 | 3/18 | 2/4 |
| V4 | 3/18 | 2/4 |
| V5 | 3/18 | 2/4 |

### Đối sánh chéo riêng ngày 3 và 4/12

Lọc CSV theo hai ngày cho **6 cặp cùng người** và **106 cặp khác người**. Các lượt được xếp hạng trên kho mẫu của ngày đối diện. Top-1 chỉ tính truy vấn có ít nhất một mẫu cùng nhãn trong kho.

| Hướng | Model | Truy vấn có ứng viên đúng | Top-1 |
| --- | --- | ---: | ---: |
| 03 → 04 | V1 | 2 | 1 |
| 03 → 04 | V2 | 2 | 1 |
| 03 → 04 | V3 | 2 | 1 |
| 03 → 04 | V4 | 2 | 1 |
| 03 → 04 | V5 | 2 | 1 |
| 04 → 03 | V1 | 3 | 2 |
| 04 → 03 | V2 | 3 | 2 |
| 04 → 03 | V3 | 3 | 2 |
| 04 → 03 | V4 | 3 | 2 |
| 04 → 03 | V5 | 3 | 1 |

[Điểm chi tiết từng cặp](runtime/doi_sanh_cung_nguoi_v1_v5/cap_mau_v1_v5.csv)

<a id="cap-theo-nguoi"></a>

<details>
<summary>RoboNose V1–V5 — Điểm từng cặp theo người ngày 1–4/12/2026</summary>

Bảng dùng 44 lượt có nhãn người, gồm **103 cặp cùng người**. Mỗi cặp xuất hiện một lần và có đủ năm điểm cosine. Dấu **đậm** đánh dấu điểm từ 0,80 trở lên. Cột «cả 5» đếm cặp mà cả năm model đều đạt mốc này. Khác phiên có thể xảy ra trong cùng một ngày.

### Tổng hợp theo người

| Người | Lượt | Cặp | Khác ngày | V1 ≥0,80 | V2 ≥0,80 | V3 ≥0,80 | V4 ≥0,80 | V5 ≥0,80 | Cả 5 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Tài | 7 | 21 | 16 | 3 | 3 | 3 | 3 | 3 | 3 |
| Dương | 2 | 1 | 0 | 1 | 1 | 1 | 1 | 1 | 1 |
| Phúc | 2 | 1 | 0 | 1 | 1 | 1 | 1 | 1 | 1 |
| Huy | 7 | 21 | 0 | 13 | 11 | 12 | 13 | 15 | 10 |
| Toàn | 7 | 21 | 10 | 2 | 2 | 2 | 2 | 5 | 2 |
| Châu | 5 | 10 | 0 | 1 | 1 | 1 | 1 | 2 | 1 |
| Sơn | 5 | 10 | 0 | 0 | 1 | 0 | 1 | 1 | 0 |
| Tuấn | 6 | 15 | 0 | 6 | 6 | 5 | 6 | 6 | 5 |
| Anh | 3 | 3 | 0 | 1 | 0 | 1 | 1 | 0 | 0 |

### Tài

| Mẫu A · ngày | Mẫu B · ngày | Điều kiện so | V1 | V2 | V3 | V4 | V5 |
|---|---|---|---:|---:|---:|---:|---:|
| 72e8f501 · 03/12 | 031ec545 · 04/12 | Khác ngày | **0.8273** | **0.8497** | **0.8442** | **0.8352** | **0.8566** |
| 72e8f501 · 03/12 | 2c98945e · 04/12 | Khác ngày | **0.8532** | **0.8613** | **0.8839** | **0.8610** | **0.8641** |
| 5ff2a5fd · 01/12 | 379c91a7 · 03/12 | Khác ngày | 0.1556 | 0.1808 | 0.1810 | 0.1658 | 0.1937 |
| 5ff2a5fd · 01/12 | 72e8f501 · 03/12 | Khác ngày | 0.1553 | 0.0671 | 0.1414 | 0.1349 | -0.0167 |
| 711de148 · 01/12 | 379c91a7 · 03/12 | Khác ngày | 0.2137 | 0.2289 | 0.1481 | 0.2037 | 0.2110 |
| 711de148 · 01/12 | 72e8f501 · 03/12 | Khác ngày | 0.2816 | 0.3058 | 0.1547 | 0.2611 | 0.1379 |
| 5ff2a5fd · 01/12 | 031ec545 · 04/12 | Khác ngày | 0.1470 | 0.0007 | 0.1128 | 0.1109 | 0.0321 |
| 5ff2a5fd · 01/12 | 09d5a2be · 04/12 | Khác ngày | -0.2676 | -0.3374 | -0.2998 | -0.2880 | -0.2459 |
| 5ff2a5fd · 01/12 | 2c98945e · 04/12 | Khác ngày | 0.0780 | -0.0470 | 0.0203 | 0.0414 | 0.0265 |
| 711de148 · 01/12 | 031ec545 · 04/12 | Khác ngày | 0.1628 | 0.1884 | 0.1184 | 0.1590 | 0.2188 |
| 711de148 · 01/12 | 09d5a2be · 04/12 | Khác ngày | 0.0657 | 0.0665 | 0.0130 | 0.0553 | 0.0495 |
| 711de148 · 01/12 | 2c98945e · 04/12 | Khác ngày | 0.1237 | 0.1862 | 0.0349 | 0.1184 | 0.1893 |
| 379c91a7 · 03/12 | 031ec545 · 04/12 | Khác ngày | -0.0610 | -0.0910 | -0.0718 | -0.0692 | -0.1240 |
| 379c91a7 · 03/12 | 09d5a2be · 04/12 | Khác ngày | 0.0606 | 0.1208 | 0.0968 | 0.0799 | 0.1163 |
| 379c91a7 · 03/12 | 2c98945e · 04/12 | Khác ngày | -0.0569 | -0.0076 | -0.0417 | -0.0440 | -0.0334 |
| 72e8f501 · 03/12 | 09d5a2be · 04/12 | Khác ngày | 0.4548 | 0.4056 | 0.4181 | 0.4376 | 0.5086 |
| 031ec545 · 04/12 | 2c98945e · 04/12 | Cùng phiên | **0.8029** | **0.8139** | **0.8060** | **0.8057** | **0.8082** |
| 711de148 · 01/12 | 5ff2a5fd · 01/12 | Cùng phiên | 0.6091 | 0.6248 | 0.6495 | 0.6203 | 0.6810 |
| 379c91a7 · 03/12 | 72e8f501 · 03/12 | Cùng phiên | -0.1503 | -0.1524 | -0.1143 | -0.1435 | -0.1823 |
| 09d5a2be · 04/12 | 031ec545 · 04/12 | Cùng phiên | 0.4576 | 0.4397 | 0.4095 | 0.4444 | 0.3965 |
| 09d5a2be · 04/12 | 2c98945e · 04/12 | Cùng phiên | 0.5811 | 0.5306 | 0.5506 | 0.5649 | 0.5432 |

### Dương

| Mẫu A · ngày | Mẫu B · ngày | Điều kiện so | V1 | V2 | V3 | V4 | V5 |
|---|---|---|---:|---:|---:|---:|---:|
| 24c5e36a · 04/12 | ae4c9651 · 04/12 | Cùng phiên | **0.8907** | **0.8908** | **0.8827** | **0.8891** | **0.9095** |

### Phúc

| Mẫu A · ngày | Mẫu B · ngày | Điều kiện so | V1 | V2 | V3 | V4 | V5 |
|---|---|---|---:|---:|---:|---:|---:|
| 48024965 · 04/12 | ee5096a8 · 04/12 | Cùng phiên | **0.9010** | **0.9056** | **0.8958** | **0.9009** | **0.9024** |

### Huy

| Mẫu A · ngày | Mẫu B · ngày | Điều kiện so | V1 | V2 | V3 | V4 | V5 |
|---|---|---|---:|---:|---:|---:|---:|
| 2c413eba · 04/12 | 2909e155 · 04/12 | Cùng phiên | **0.9437** | **0.9498** | **0.9439** | **0.9450** | **0.9465** |
| 2c413eba · 04/12 | d3c7658b · 04/12 | Cùng phiên | **0.8657** | **0.8348** | **0.8298** | **0.8523** | **0.8484** |
| a4dbe1ea · 04/12 | 2909e155 · 04/12 | Khác phiên | **0.8771** | **0.8767** | **0.8761** | **0.8768** | **0.8871** |
| a4dbe1ea · 04/12 | 2c413eba · 04/12 | Khác phiên | **0.9024** | **0.9240** | **0.9080** | **0.9078** | **0.9394** |
| a4dbe1ea · 04/12 | ae433ea9 · 04/12 | Khác phiên | **0.9525** | **0.9716** | **0.9480** | **0.9554** | **0.9721** |
| a4dbe1ea · 04/12 | d3c7658b · 04/12 | Khác phiên | **0.8845** | **0.8529** | **0.8666** | **0.8746** | **0.8757** |
| ae433ea9 · 04/12 | 2909e155 · 04/12 | Cùng phiên | **0.9110** | **0.9044** | **0.8954** | **0.9066** | **0.9029** |
| ae433ea9 · 04/12 | 2c413eba · 04/12 | Cùng phiên | **0.9294** | **0.9390** | **0.9287** | **0.9312** | **0.9379** |
| d3c7658b · 04/12 | 2909e155 · 04/12 | Cùng phiên | **0.8362** | **0.8069** | **0.8048** | **0.8241** | **0.8333** |
| d938cc62 · 04/12 | ae433ea9 · 04/12 | Khác phiên | **0.8790** | **0.8188** | **0.8850** | **0.8682** | **0.8928** |
| a4dbe1ea · 04/12 | d938cc62 · 04/12 | Cùng phiên | **0.8305** | 0.7783 | **0.8514** | **0.8242** | **0.8683** |
| ae433ea9 · 04/12 | d3c7658b · 04/12 | Cùng phiên | **0.8124** | **0.8009** | 0.7886 | **0.8053** | **0.8454** |
| d938cc62 · 04/12 | 214b8fbb · 04/12 | Cùng phiên | **0.8068** | 0.7798 | **0.8087** | **0.8018** | **0.8071** |
| d938cc62 · 04/12 | 2909e155 · 04/12 | Khác phiên | 0.7870 | 0.6975 | 0.7756 | 0.7668 | **0.8214** |
| d938cc62 · 04/12 | 2c413eba · 04/12 | Khác phiên | 0.7779 | 0.7151 | 0.7843 | 0.7666 | **0.8386** |
| 214b8fbb · 04/12 | 2909e155 · 04/12 | Khác phiên | 0.6915 | 0.6797 | 0.6493 | 0.6807 | 0.7224 |
| 214b8fbb · 04/12 | 2c413eba · 04/12 | Khác phiên | 0.7128 | 0.6973 | 0.6751 | 0.7021 | 0.7574 |
| 214b8fbb · 04/12 | ae433ea9 · 04/12 | Khác phiên | 0.7742 | 0.7514 | 0.7275 | 0.7603 | 0.7681 |
| 214b8fbb · 04/12 | d3c7658b · 04/12 | Khác phiên | 0.6122 | 0.5720 | 0.5207 | 0.5859 | 0.5735 |
| a4dbe1ea · 04/12 | 214b8fbb · 04/12 | Cùng phiên | 0.7718 | 0.7604 | 0.7217 | 0.7595 | 0.7458 |
| d938cc62 · 04/12 | d3c7658b · 04/12 | Khác phiên | 0.6361 | 0.5513 | 0.6332 | 0.6186 | 0.7007 |

### Toàn

| Mẫu A · ngày | Mẫu B · ngày | Điều kiện so | V1 | V2 | V3 | V4 | V5 |
|---|---|---|---:|---:|---:|---:|---:|
| 8a08f4ec · 01/12 | a7913a9a · 02/12 | Khác ngày | 0.7566 | 0.7396 | 0.7573 | 0.7533 | **0.8025** |
| 95a43bb9 · 01/12 | a7913a9a · 02/12 | Khác ngày | 0.7897 | 0.7911 | 0.7890 | 0.7898 | **0.8069** |
| 23a4ca54 · 01/12 | 1c4ca369 · 02/12 | Khác ngày | 0.6175 | 0.6279 | 0.6135 | 0.6188 | 0.7243 |
| 23a4ca54 · 01/12 | a7913a9a · 02/12 | Khác ngày | 0.6747 | 0.6743 | 0.6751 | 0.6747 | 0.7953 |
| 35cef7b6 · 01/12 | 1c4ca369 · 02/12 | Khác ngày | 0.6749 | 0.6891 | 0.6869 | 0.6801 | 0.6982 |
| 35cef7b6 · 01/12 | a7913a9a · 02/12 | Khác ngày | 0.6395 | 0.6546 | 0.6061 | 0.6359 | 0.7344 |
| 6eb8bd81 · 01/12 | 1c4ca369 · 02/12 | Khác ngày | 0.7876 | 0.7790 | 0.7616 | 0.7807 | 0.7600 |
| 6eb8bd81 · 01/12 | a7913a9a · 02/12 | Khác ngày | 0.7924 | 0.7829 | 0.7662 | 0.7853 | 0.7988 |
| 8a08f4ec · 01/12 | 1c4ca369 · 02/12 | Khác ngày | 0.7422 | 0.7260 | 0.7253 | 0.7356 | 0.7514 |
| 95a43bb9 · 01/12 | 1c4ca369 · 02/12 | Khác ngày | 0.6340 | 0.6153 | 0.6385 | 0.6312 | 0.6423 |
| 23a4ca54 · 01/12 | 6eb8bd81 · 01/12 | Cùng phiên | **0.8359** | **0.8518** | **0.8676** | **0.8454** | **0.8947** |
| 8a08f4ec · 01/12 | 6eb8bd81 · 01/12 | Cùng phiên | **0.8155** | **0.8004** | **0.8508** | **0.8196** | **0.8588** |
| 8a08f4ec · 01/12 | 23a4ca54 · 01/12 | Cùng phiên | 0.7255 | 0.7199 | 0.7716 | 0.7336 | **0.8541** |
| 23a4ca54 · 01/12 | 95a43bb9 · 01/12 | Cùng phiên | 0.5780 | 0.5684 | 0.5994 | 0.5804 | 0.6664 |
| 35cef7b6 · 01/12 | 23a4ca54 · 01/12 | Cùng phiên | 0.5509 | 0.5851 | 0.5490 | 0.5574 | 0.6954 |
| 35cef7b6 · 01/12 | 6eb8bd81 · 01/12 | Cùng phiên | 0.7512 | 0.7373 | 0.7106 | 0.7403 | 0.7922 |
| 35cef7b6 · 01/12 | 95a43bb9 · 01/12 | Cùng phiên | 0.6017 | 0.6179 | 0.5949 | 0.6036 | 0.6818 |
| 8a08f4ec · 01/12 | 35cef7b6 · 01/12 | Cùng phiên | 0.5653 | 0.5454 | 0.5527 | 0.5588 | 0.6455 |
| 8a08f4ec · 01/12 | 95a43bb9 · 01/12 | Cùng phiên | 0.7787 | 0.7783 | 0.7961 | 0.7821 | 0.7998 |
| 95a43bb9 · 01/12 | 6eb8bd81 · 01/12 | Cùng phiên | 0.7556 | 0.7265 | 0.7780 | 0.7543 | 0.7739 |
| a7913a9a · 02/12 | 1c4ca369 · 02/12 | Cùng phiên | 0.6820 | 0.6694 | 0.6860 | 0.6803 | 0.7094 |

### Châu

| Mẫu A · ngày | Mẫu B · ngày | Điều kiện so | V1 | V2 | V3 | V4 | V5 |
|---|---|---|---:|---:|---:|---:|---:|
| 47add980 · 01/12 | cef00a91 · 01/12 | Cùng phiên | **0.9591** | **0.9476** | **0.9623** | **0.9575** | **0.8745** |
| 47add980 · 01/12 | 2a3082e5 · 01/12 | Cùng phiên | 0.5577 | 0.5822 | 0.5698 | 0.5650 | **0.8758** |
| 2a3082e5 · 01/12 | 5c4f7688 · 01/12 | Cùng phiên | 0.4997 | 0.5332 | 0.4122 | 0.4889 | 0.5401 |
| 2a3082e5 · 01/12 | cef00a91 · 01/12 | Cùng phiên | 0.4316 | 0.4304 | 0.4677 | 0.4386 | 0.7920 |
| 47add980 · 01/12 | 5c4f7688 · 01/12 | Cùng phiên | 0.1395 | 0.2271 | 0.1075 | 0.1506 | 0.5522 |
| 47add980 · 01/12 | a035f4d2 · 01/12 | Cùng phiên | -0.0756 | -0.0662 | -0.0245 | -0.0635 | 0.1220 |
| a035f4d2 · 01/12 | 2a3082e5 · 01/12 | Cùng phiên | 0.2504 | 0.2426 | 0.2620 | 0.2512 | 0.1097 |
| a035f4d2 · 01/12 | 5c4f7688 · 01/12 | Cùng phiên | 0.5437 | 0.5909 | 0.4728 | 0.5390 | 0.5584 |
| a035f4d2 · 01/12 | cef00a91 · 01/12 | Cùng phiên | -0.0937 | -0.1329 | -0.0336 | -0.0896 | -0.0456 |
| cef00a91 · 01/12 | 5c4f7688 · 01/12 | Cùng phiên | 0.0396 | 0.0992 | 0.0474 | 0.0531 | 0.3309 |

### Sơn

| Mẫu A · ngày | Mẫu B · ngày | Điều kiện so | V1 | V2 | V3 | V4 | V5 |
|---|---|---|---:|---:|---:|---:|---:|
| 7ad3d344 · 01/12 | 9189b8d3 · 01/12 | Cùng phiên | 0.7975 | **0.8615** | 0.7471 | **0.8002** | **0.8651** |
| 54f31293 · 01/12 | 7ad3d344 · 01/12 | Cùng phiên | 0.6321 | 0.6819 | 0.5893 | 0.6335 | 0.7302 |
| 54f31293 · 01/12 | 8860ca86 · 01/12 | Cùng phiên | 0.5008 | 0.4316 | 0.4245 | 0.4717 | 0.4516 |
| 54f31293 · 01/12 | 9189b8d3 · 01/12 | Cùng phiên | 0.5249 | 0.5973 | 0.3835 | 0.5111 | 0.6556 |
| 64d7c5fd · 01/12 | 54f31293 · 01/12 | Cùng phiên | 0.6551 | 0.6447 | 0.4862 | 0.6192 | 0.4819 |
| 64d7c5fd · 01/12 | 7ad3d344 · 01/12 | Cùng phiên | 0.7656 | 0.7934 | 0.7372 | 0.7655 | 0.6289 |
| 64d7c5fd · 01/12 | 8860ca86 · 01/12 | Cùng phiên | 0.2474 | 0.1966 | 0.1532 | 0.2184 | 0.3383 |
| 64d7c5fd · 01/12 | 9189b8d3 · 01/12 | Cùng phiên | 0.7062 | 0.7618 | 0.6019 | 0.6965 | 0.7935 |
| 7ad3d344 · 01/12 | 8860ca86 · 01/12 | Cùng phiên | 0.2380 | 0.2322 | 0.2232 | 0.2339 | 0.2732 |
| 9189b8d3 · 01/12 | 8860ca86 · 01/12 | Cùng phiên | 0.0541 | 0.0744 | 0.0484 | 0.0570 | 0.3257 |

### Tuấn

| Mẫu A · ngày | Mẫu B · ngày | Điều kiện so | V1 | V2 | V3 | V4 | V5 |
|---|---|---|---:|---:|---:|---:|---:|
| 2e59955b · 03/12 | 4a8684e2 · 03/12 | Cùng phiên | **0.8191** | **0.8028** | **0.8068** | **0.8134** | **0.8254** |
| 2e59955b · 03/12 | 67d711dc · 03/12 | Cùng phiên | **0.8722** | **0.8632** | **0.8243** | **0.8608** | **0.8878** |
| 9bf0cd01 · 03/12 | 8a732f99 · 03/12 | Cùng phiên | **0.8702** | **0.8705** | **0.8653** | **0.8693** | **0.8891** |
| db6c1e4a · 03/12 | 8a732f99 · 03/12 | Cùng phiên | **0.8853** | **0.8905** | **0.8993** | **0.8891** | **0.8910** |
| db6c1e4a · 03/12 | 9bf0cd01 · 03/12 | Cùng phiên | **0.9365** | **0.9381** | **0.9323** | **0.9360** | **0.9586** |
| 67d711dc · 03/12 | 4a8684e2 · 03/12 | Cùng phiên | **0.8181** | **0.8040** | 0.7702 | **0.8057** | **0.8328** |
| 2e59955b · 03/12 | 8a732f99 · 03/12 | Cùng phiên | 0.4141 | 0.4245 | 0.3817 | 0.4097 | 0.5460 |
| 2e59955b · 03/12 | 9bf0cd01 · 03/12 | Cùng phiên | 0.5862 | 0.6069 | 0.5831 | 0.5897 | 0.7292 |
| 2e59955b · 03/12 | db6c1e4a · 03/12 | Cùng phiên | 0.5771 | 0.5812 | 0.5352 | 0.5695 | 0.6820 |
| 4a8684e2 · 03/12 | 8a732f99 · 03/12 | Cùng phiên | 0.3357 | 0.3270 | 0.2975 | 0.3263 | 0.4896 |
| 4a8684e2 · 03/12 | 9bf0cd01 · 03/12 | Cùng phiên | 0.4227 | 0.4250 | 0.4065 | 0.4200 | 0.6129 |
| 67d711dc · 03/12 | 8a732f99 · 03/12 | Cùng phiên | 0.5366 | 0.5437 | 0.5057 | 0.5319 | 0.6012 |
| 67d711dc · 03/12 | 9bf0cd01 · 03/12 | Cùng phiên | 0.6854 | 0.6999 | 0.6678 | 0.6848 | 0.7561 |
| 67d711dc · 03/12 | db6c1e4a · 03/12 | Cùng phiên | 0.6459 | 0.6476 | 0.6019 | 0.6374 | 0.6789 |
| db6c1e4a · 03/12 | 4a8684e2 · 03/12 | Cùng phiên | 0.4577 | 0.4483 | 0.4092 | 0.4461 | 0.5398 |

### Anh

| Mẫu A · ngày | Mẫu B · ngày | Điều kiện so | V1 | V2 | V3 | V4 | V5 |
|---|---|---|---:|---:|---:|---:|---:|
| 60bffe0e · 02/12 | 65263eb0 · 02/12 | Cùng phiên | **0.8411** | 0.7656 | **0.8271** | **0.8232** | 0.7600 |
| 2ed1de02 · 02/12 | 65263eb0 · 02/12 | Cùng phiên | 0.6819 | 0.6658 | 0.6915 | 0.6806 | 0.6948 |
| 60bffe0e · 02/12 | 2ed1de02 · 02/12 | Cùng phiên | 0.7080 | 0.7051 | 0.7135 | 0.7085 | 0.7597 |

[CSV có UUID đầy đủ và tất cả cặp, gồm cả đối chứng khác người](runtime/doi_sanh_cung_nguoi_v1_v5/cap_mau_v1_v5.csv)

</details>

## Phụ lục A — Kiến trúc, phương pháp và phép chấm chi tiết

[Chi tiết V1](#tien-xu-ly-v1) · [V2](#ky-thuat-v2) · [V3](#ky-thuat-v3) · [V4](#ky-thuat-v4) · [Audit V1 tháng 12](#ra-soat-v1-thang-12) · [Ma trận hardware](#ma-tran-hardware)

<a id="ra-soat-v1-thang-12"></a>

<details>
<summary>Đối sánh từng cặp RoboNose 1–4/12/2026</summary>

Dùng model mặc định của web **`rescnn64:20261119_053351_6b8717`**. Rà **50 lượt**, tính được **1.081 cặp** từ **47 lượt** và loại **3 lượt**.

Cosine dùng thang từ −1 đến 1. Mốc **trên 0,80** dùng để rút gọn mẫu cùng lớp. Mỗi mẫu được gom cần có điểm trực tiếp trên 0,80 với đại diện. Chấm từng mẫu bằng điểm thực của chính nó. Mẫu không khí có lớp đối chứng riêng. Điểm của nó nằm trong bảng cặp và được tách khỏi Top-1 người.

- Khác ngày, **2/26** cặp cùng người và **115/655** cặp khác người vượt 0,80.
- Top-1 khác ngày **0/14**, khác phiên **2/21**. Lượt đăng ký và xác minh được đối sánh chung với các lượt có nhãn trong phép rà này.
- Rút xuống **31 mẫu đại diện** khi xem theo lớp, từ 47 mẫu hợp lệ.

[Toàn bộ cặp và cosine](runtime/doi_sanh_cheo_01_04_12_v1/tat_ca_cap_mau.csv) · [Kết quả từng mẫu, khác ngày và khác phiên](runtime/doi_sanh_cheo_01_04_12_v1/ket_qua_tung_mau.csv)

### Cặp đáng xem ngay

| Loại cặp khác ngày | Mẫu A | Mẫu B | Cosine |
|---|---|---|---:|
| Cùng người | M31 · Tài | M47 · Tài | 0.8532 |
| Cùng người | M31 · Tài | M46 · Tài | 0.8273 |
| Khác người | M09 · chau | M34 · Huy | 0.9529 |
| Khác người | M06 · chau | M34 · Huy | 0.9405 |
| Khác người | M29 · tuan | M42 · Phúc | 0.9396 |
| Khác người | M06 · chau | M37 · Huy | 0.9341 |
| Khác người | M05 · toan | M41 · Dương | 0.9324 |

Với lớp Tài, **M31** làm đại diện cho **M46** và **M47** vì hai điểm trực tiếp đều vượt 0,80. So M31 với **M43** cùng lớp cho cosine 0,4548. Riêng M31, mẫu Tài gần nhất đạt 0,8532. Mẫu khác người gần nhất đạt 0,8734 và đứng hạng 1.

**Nhận xét.** Ngưỡng 0,80 giúp rút gọn bảng trong lớp đã biết. Để dùng làm ngưỡng xác nhận danh tính, cần hiệu chuẩn riêng vì trong đợt này có 115 cặp khác người, khác ngày vượt mốc.

### Kết quả chéo theo ngày

| Ngày A | Ngày B | Cùng người | Cùng người >0,80 | Khác người | Khác người >0,80 | Cặp có không khí |
|---|---|---:|---:|---:|---:|---:|
| 2026-12-01 | 2026-12-01 | 31 | 3 | 105 | 7 | 0 |
| 2026-12-01 | 2026-12-02 | 10 | 0 | 75 | 8 | 0 |
| 2026-12-01 | 2026-12-03 | 4 | 0 | 132 | 12 | 17 |
| 2026-12-01 | 2026-12-04 | 6 | 0 | 232 | 41 | 34 |
| 2026-12-02 | 2026-12-02 | 4 | 1 | 6 | 1 | 0 |
| 2026-12-02 | 2026-12-03 | 0 | 0 | 40 | 4 | 5 |
| 2026-12-02 | 2026-12-04 | 0 | 0 | 70 | 22 | 10 |
| 2026-12-03 | 2026-12-03 | 16 | 6 | 12 | 2 | 8 |
| 2026-12-03 | 2026-12-04 | 6 | 2 | 106 | 28 | 32 |
| 2026-12-04 | 2026-12-04 | 26 | 16 | 65 | 29 | 29 |

### Kết quả theo lớp

Cột Top-1 chỉ tính lượt có cả ứng viên đúng lớp và ứng viên khác lớp.

| Lớp | Lượt | Đại diện | Cặp cùng lớp khác ngày >0,80 | Top-1 khác ngày | Top-1 khác phiên |
|---|---:|---:|---:|---:|---:|
| Anh | 3 | 2 | 0/0 | — | — |
| Dương | 2 | 1 | 0/0 | — | — |
| Huy | 7 | 2 | 0/0 | — | 2/7 |
| Không khí | 3 | 3 | 0/2 | — | — |
| Phúc | 2 | 1 | 0/0 | — | — |
| Tài | 7 | 5 | 2/16 | 0/7 | 0/7 |
| chau | 5 | 4 | 0/0 | — | — |
| son | 5 | 5 | 0/0 | — | — |
| toan | 7 | 6 | 0/10 | 0/7 | 0/7 |
| tuan | 6 | 2 | 0/0 | — | — |

#### Anh

**Đại diện và thành viên**

- **M18** → M21 (0.8411)
- **M19** · đứng riêng

Điểm giữa các đại diện cùng lớp. M18–M19 `0.7080`


| Mẫu | Ngày | Tên gốc | Cùng lớp gần nhất khác ngày | Khác lớp gần nhất khác ngày | Margin |
|---|---|---|---|---|---:|
| M18 | 2026-12-02 | Anh_phongTai | — | M16 · 0.7666 | — |
| M19 | 2026-12-02 | Anh_phongTai | — | M06 · 0.9273 | — |
| M21 | 2026-12-02 | Anh_phongTai | — | M16 · 0.8344 | — |

#### Dương

**Đại diện và thành viên**

- **M41** → M44 (0.8907)

| Mẫu | Ngày | Tên gốc | Cùng lớp gần nhất khác ngày | Khác lớp gần nhất khác ngày | Margin |
|---|---|---|---|---|---:|
| M41 | 2026-12-04 | Duong_dangky_01 | — | M05 · 0.9324 | — |
| M44 | 2026-12-04 | Duong_xacminh_01 | — | M05 · 0.8863 | — |

#### Huy

**Đại diện và thành viên**

- **M34** → M35 (0.8305), M37 (0.9525), M38 (0.9024), M39 (0.8845), M40 (0.8771)
- **M36** · đứng riêng

Điểm giữa các đại diện cùng lớp. M34–M36 `0.7718`


| Mẫu | Ngày | Tên gốc | Cùng lớp gần nhất khác ngày | Khác lớp gần nhất khác ngày | Margin |
|---|---|---|---|---|---:|
| M34 | 2026-12-04 | Huy_phongTai | — | M09 · 0.9529 | — |
| M35 | 2026-12-04 | Huy_phongTai | — | M01 · 0.9214 | — |
| M36 | 2026-12-04 | Huy_phongTai | — | M05 · 0.8818 | — |
| M37 | 2026-12-04 | Huy_phongTai | — | M06 · 0.9341 | — |
| M38 | 2026-12-04 | Huy_phongTai | — | M29 · 0.9175 | — |
| M39 | 2026-12-04 | Huy_phongTai | — | M28 · 0.8746 | — |
| M40 | 2026-12-04 | Huy_phongTai | — | M28 · 0.9168 | — |

#### Không khí

**Đại diện và thành viên**

- **M23** · đứng riêng
- **M32** · đứng riêng
- **M33** · đứng riêng

Điểm giữa các đại diện cùng lớp. M23–M32 `0.5752` · M23–M33 `0.5085` · M32–M33 `0.6261`


| Mẫu | Ngày | Tên gốc | Cùng lớp gần nhất khác ngày | Khác lớp gần nhất khác ngày | Margin |
|---|---|---|---|---|---:|
| M23 | 2026-12-03 | kk_phongTai | M32 · 0.5752 | — | — |
| M32 | 2026-12-04 | kk_phongTai | M23 · 0.5752 | — | — |
| M33 | 2026-12-04 | kk_phongTai | M23 · 0.5085 | — | — |

#### Phúc

**Đại diện và thành viên**

- **M42** → M45 (0.9010)

| Mẫu | Ngày | Tên gốc | Cùng lớp gần nhất khác ngày | Khác lớp gần nhất khác ngày | Margin |
|---|---|---|---|---|---:|
| M42 | 2026-12-04 | Phuc_dangky_01 | — | M29 · 0.9396 | — |
| M45 | 2026-12-04 | Phuc_xacminh_01 | — | M29 · 0.8545 | — |

#### Tài

**Đại diện và thành viên**

- **M11** · đứng riêng
- **M12** · đứng riêng
- **M30** · đứng riêng
- **M31** → M46 (0.8273), M47 (0.8532)
- **M43** · đứng riêng

Điểm giữa các đại diện cùng lớp. M11–M12 `0.6091` · M11–M30 `0.2137` · M11–M31 `0.2816` · M11–M43 `0.0657` · M12–M30 `0.1556` · M12–M31 `0.1553` · M12–M43 `-0.2676` · M30–M31 `-0.1503` · M30–M43 `0.0606` · M31–M43 `0.4548`


| Mẫu | Ngày | Tên gốc | Cùng lớp gần nhất khác ngày | Khác lớp gần nhất khác ngày | Margin |
|---|---|---|---|---|---:|
| M11 | 2026-12-01 | Tai_phongTai | M31 · 0.2816 | M27 · 0.5402 | -0.2586 |
| M12 | 2026-12-01 | Tai_phongTai | M30 · 0.1556 | M27 · 0.4997 | -0.3441 |
| M30 | 2026-12-03 | Tai_phongTai | M11 · 0.2137 | M14 · 0.5869 | -0.3731 |
| M31 | 2026-12-03 | Tai_phongTai | M47 · 0.8532 | M05 · 0.8734 | -0.0202 |
| M43 | 2026-12-04 | Tai_dangky_01 | M31 · 0.4548 | M28 · 0.7712 | -0.3164 |
| M46 | 2026-12-04 | Tai_xacminh_01 | M31 · 0.8273 | M06 · 0.8448 | -0.0175 |
| M47 | 2026-12-04 | Tai_xacminh_02 | M31 · 0.8532 | M19 · 0.8918 | -0.0386 |

#### chau

**Đại diện và thành viên**

- **M06** → M09 (0.9591)
- **M07** · đứng riêng
- **M08** · đứng riêng
- **M10** · đứng riêng

Điểm giữa các đại diện cùng lớp. M06–M07 `-0.0756` · M06–M08 `0.5577` · M06–M10 `0.1395` · M07–M08 `0.2504` · M07–M10 `0.5437` · M08–M10 `0.4997`


| Mẫu | Ngày | Tên gốc | Cùng lớp gần nhất khác ngày | Khác lớp gần nhất khác ngày | Margin |
|---|---|---|---|---|---:|
| M06 | 2026-12-01 | Chau_phongTai | — | M34 · 0.9405 | — |
| M07 | 2026-12-01 | Chau_phongTai | — | M27 · 0.2753 | — |
| M08 | 2026-12-01 | Chau_phongTai | — | M21 · 0.7652 | — |
| M09 | 2026-12-01 | Chau_phongTai | — | M34 · 0.9529 | — |
| M10 | 2026-12-01 | Chau_phongTai | — | M27 · 0.6533 | — |

#### son

**Đại diện và thành viên**

- **M13** · đứng riêng
- **M14** · đứng riêng
- **M15** · đứng riêng
- **M16** · đứng riêng
- **M17** · đứng riêng

Điểm giữa các đại diện cùng lớp. M13–M14 `0.6551` · M13–M15 `0.7656` · M13–M16 `0.7062` · M13–M17 `0.2474` · M14–M15 `0.6321` · M14–M16 `0.5249` · M14–M17 `0.5008` · M15–M16 `0.7975` · M15–M17 `0.2380` · M16–M17 `0.0541`


| Mẫu | Ngày | Tên gốc | Cùng lớp gần nhất khác ngày | Khác lớp gần nhất khác ngày | Margin |
|---|---|---|---|---|---:|
| M13 | 2026-12-01 | Son_phongTai | — | M27 · 0.7007 | — |
| M14 | 2026-12-01 | Son_phongTai | — | M30 · 0.5869 | — |
| M15 | 2026-12-01 | Son_phongTai | — | M27 · 0.7351 | — |
| M16 | 2026-12-01 | Son_phongTai | — | M25 · 0.8431 | — |
| M17 | 2026-12-01 | Son_phongTai | — | M27 · 0.3982 | — |

#### toan

**Đại diện và thành viên**

- **M01** · đứng riêng
- **M02** · đứng riêng
- **M03** → M05 (0.8359)
- **M04** · đứng riêng
- **M20** · đứng riêng
- **M22** · đứng riêng

Điểm giữa các đại diện cùng lớp. M01–M02 `0.5653` · M01–M03 `0.7255` · M01–M04 `0.7787` · M01–M20 `0.7566` · M01–M22 `0.7422` · M02–M03 `0.5509` · M02–M04 `0.6017` · M02–M20 `0.6395` · M02–M22 `0.6749` · M03–M04 `0.5780` · M03–M20 `0.6747` · M03–M22 `0.6175` · M04–M20 `0.7897` · M04–M22 `0.6340` · M20–M22 `0.6820`


| Mẫu | Ngày | Tên gốc | Cùng lớp gần nhất khác ngày | Khác lớp gần nhất khác ngày | Margin |
|---|---|---|---|---|---:|
| M01 | 2026-12-01 | Toan_phongTai | M20 · 0.7566 | M35 · 0.9214 | -0.1648 |
| M02 | 2026-12-01 | Toan_phongTai | M22 · 0.6749 | M21 · 0.7897 | -0.1148 |
| M03 | 2026-12-01 | Toan_phongTai | M20 · 0.6747 | M27 · 0.8529 | -0.1782 |
| M04 | 2026-12-01 | Toan_phongTai | M20 · 0.7897 | M44 · 0.8599 | -0.0702 |
| M05 | 2026-12-01 | Toan_phongTai | M20 · 0.7924 | M41 · 0.9324 | -0.1400 |
| M20 | 2026-12-02 | Toan_phongTai | M05 · 0.7924 | M31 · 0.8490 | -0.0566 |
| M22 | 2026-12-02 | Toan_phongTai | M05 · 0.7876 | M37 · 0.8945 | -0.1069 |

#### tuan

**Đại diện và thành viên**

- **M24** → M25 (0.8722), M27 (0.8191)
- **M26** → M28 (0.9365), M29 (0.8853)

Điểm giữa các đại diện cùng lớp. M24–M26 `0.5771`


| Mẫu | Ngày | Tên gốc | Cùng lớp gần nhất khác ngày | Khác lớp gần nhất khác ngày | Margin |
|---|---|---|---|---|---:|
| M24 | 2026-12-03 | Tuan_phongTai | — | M03 · 0.8020 | — |
| M25 | 2026-12-03 | Tuan_phongTai | — | M06 · 0.8857 | — |
| M26 | 2026-12-03 | Tuan_phongTai | — | M40 · 0.9092 | — |
| M27 | 2026-12-03 | Tuan_phongTai | — | M03 · 0.8529 | — |
| M28 | 2026-12-03 | Tuan_phongTai | — | M40 · 0.9168 | — |
| M29 | 2026-12-03 | Tuan_phongTai | — | M42 · 0.9396 | — |

### Lượt loại trước khi tính cosine

| Ngày | Tên | UUID | Lý do |
|---|---|---|---|
| 2026-12-01 | — | `ae1cc772-a17b-47dd-851a-ebec20450ff7` | Trạng thái HARDWARE/ABORTED |
| 2026-12-04 | Tai_phongTai | `295402c9-a4a8-43f4-b9c2-b19c48c73bc1` | Bản xuất chưa chốt |
| 2026-12-04 | — | `1f00ce92-dca2-43d8-b70b-bd4166657685` | Trạng thái HARDWARE/ERROR |

### Cách chạy lại

```powershell
& 'D:/PBL6/.venv/Scripts/python.exe' -B -m scripts.compare_december_web_v1
```

</details>

<a id="ma-tran-hardware"></a>

<details>
<summary>Kết quả đối sánh cùng người — Tài, Dương và Phúc</summary>

Kết quả chạy lại ngày 28/11/2026 bằng ResCNN64 với tiền xử lý kết hợp, trọng số cosine 0,60 / 0,20 / 0,20. Đọc toàn bộ data, ưu tiên bản trong hardware khi trùng UUID và chỉ giữ mỗi UUID một lần.

Chọn các lượt HARDWARE, COMPLETE, đã xuất hoàn chỉnh và có tên bắt đầu bằng Tai, Phuc, Duong, aDuong hoặc anhDuong. Các lượt có thêm CF được giữ theo tên người. Mẫu phải vượt qua bước chuẩn bị tensor của model. Mỗi nhóm chỉ đối sánh với chính nhóm đó. Mỗi cặp duy nhất được tính một lần, loại đường chéo và cặp đảo thứ tự.

### Bảng tổng hợp

| Người | Mẫu chọn | Mẫu chạy được | Mẫu lỗi | Số cặp | Cosine thấp nhất | Cosine trung bình | Trung vị | Cao nhất | Cặp ≥ 0,9 | Cặp âm |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Tài | 18 | 18 | 0 | 153 | -0,4326 | 0,3458 | 0,4890 | 0,9741 | 35 | 63 |
| Dương | 17 | 17 | 0 | 136 | -0,3918 | 0,5279 | 0,7897 | 0,9941 | 37 | 26 |
| Phúc | 16 | 16 | 0 | 120 | -0,5365 | 0,3127 | 0,1647 | 0,9450 | 7 | 40 |

Cosine mô tả độ tương đồng của embedding trong model hiện tại. Các bảng cùng người phục vụ khảo sát độ nhất quán giữa các lần đo. Muốn tính Accuracy nhận diện cần đưa thêm ứng viên khác người và đối chiếu nhãn quyết định. Các lượt có thể trùng kho train hoặc kho tham chiếu, nên đây là kết quả mô tả trên dữ liệu hiện có.

Nguồn của mỗi mẫu, UUID, thời gian và cảnh báo được liệt kê ở từng nhóm để truy xuất. Các cặp cùng ngày hoặc cùng phiên vẫn có baseline riêng cho từng lượt. Sự liên hệ giữa baseline, thời gian và cosine cần được kiểm tra trên đường tín hiệu thực tế.


### Tài với Tài

| Mã | Tên mẫu | Thời điểm | Nguồn | UUID |
| --- | --- | --- | --- | --- |
| T01 | Tai | 07/11/2026 01:01:56 | 2026-11-07\Phien_004432_2026-11-07_da1d078c7af9\trials\Tai_010156_2026-11-07_dc9ba10c1b9d | dc9ba10c-1b9d-4843-b7e7-03cba846d677 |
| T02 | Tai | 07/11/2026 01:12:53 | 2026-11-07\Phien_004432_2026-11-07_da1d078c7af9\trials\Tai_011253_2026-11-07_02bdd2ffe1f8 | 02bdd2ff-e1f8-4ab9-a659-dede13e570ef |
| T03 | Tai | 07/11/2026 08:57:34 | 2026-11-07\Phien_083501_2026-11-07_a06493186d65\trials\Tai_085734_2026-11-07_ee56cde0b0cd | ee56cde0-b0cd-4a7e-9010-8508c136e378 |
| T04 | Tai | 07/11/2026 09:27:50 | 2026-11-07\Phien_083501_2026-11-07_a06493186d65\trials\Tai_092750_2026-11-07_9424e67ee9a1 | 9424e67e-e9a1-45ff-9dc9-4fee94684798 |
| T05 | Tai&CF | 07/11/2026 09:48:33 | 2026-11-07\Phien_083501_2026-11-07_a06493186d65\trials\Tai_CF_094833_2026-11-07_aeba65a8ea56 | aeba65a8-ea56-4fc4-9dc9-f761838de7ec |
| T06 | Tai&CF | 07/11/2026 10:05:36 | 2026-11-07\Phien_083501_2026-11-07_a06493186d65\trials\Tai_CF_100536_2026-11-07_0500f3210624 | 0500f321-0624-4270-9cda-4df2a0ad4864 |
| T07 | TaivsCF | 07/11/2026 10:16:07 | 2026-11-07\Phien_083501_2026-11-07_a06493186d65\trials\Tai_CF_101607_2026-11-07_23ca2bb54ba6 | 23ca2bb5-4ba6-4758-8022-fa1d0779bacc |
| T08 | Tai_CF | 07/11/2026 10:24:09 | 2026-11-07\Phien_083501_2026-11-07_a06493186d65\trials\Tai_CF_102409_2026-11-07_104fd3f08eea | 104fd3f0-8eea-4289-a572-d33178c21517 |
| T09 | Tai_phongTai | 16/11/2026 22:02:02 | hardware\2026-11-7\Phien_201516_2026-11-16_be1b32360e58\trials\Tai_phongTai_220202_2026-11-16_4d7bd16bc290 | 4d7bd16b-c290-497d-9d57-26798c315fce |
| T10 | Tai_phongTai | 16/11/2026 22:16:57 | hardware\2026-11-7\Phien_201516_2026-11-16_be1b32360e58\trials\Tai_phongTai_221657_2026-11-16_a8a0257e42de | a8a0257e-42de-4586-bd48-c5336e39d89c |
| T11 | Tai_phongTai | 17/11/2026 19:41:23 | hardware\2026-11-7\Phien_191701_2026-11-17_782674e0f4c0\trials\Tai_phongTai_194123_2026-11-17_8b53181886f1 | 8b531818-86f1-4ec5-a727-736eb25ce551 |
| T12 | Tai_E205 | 20/11/2026 10:23:19 | 2026-11-20\Phien_101210_2026-11-20_0af233255d0e\trials\Tai_E205_102319_2026-11-20_d7eaa1dcf1dc | d7eaa1dc-f1dc-41f6-b332-d9d1d9f38e17 |
| T13 | Tai_E205 | 20/11/2026 10:46:12 | 2026-11-20\Phien_101210_2026-11-20_0af233255d0e\trials\Tai_E205_104612_2026-11-20_533aa57e7657 | 533aa57e-7657-4ead-8458-152fd5265bae |
| T14 | Tai_E304 | 25/11/2026 15:10:35 | hardware\2026-11-25\Phien_144244_2026-11-25_27301f007585\trials\Tai_E304_151035_2026-11-25_2966df95142e | 2966df95-142e-42ee-911b-5cd4323317f6 |
| T15 | Tai_E304 | 25/11/2026 15:17:36 | hardware\2026-11-25\Phien_144244_2026-11-25_27301f007585\trials\Tai_E304_151736_2026-11-25_56b6a5d4af97 | 56b6a5d4-af97-4447-a0b0-df674d9f133c |
| T16 | Tai_F209 | 25/11/2026 15:53:47 | hardware\2026-11-25\Phien_154212_2026-11-25_30ba46bd82aa\trials\Tai_F209_155347_2026-11-25_6cbc63d59b86 | 6cbc63d5-9b86-4b0f-8004-f3a31c7d75bb |
| T17 | Tai_F209 | 25/11/2026 16:00:35 | hardware\2026-11-25\Phien_154212_2026-11-25_30ba46bd82aa\trials\Tai_F209_160035_2026-11-25_215e0f49a0ce | 215e0f49-a0ce-44c7-ba9b-f6238b96efc8 |
| T18 | Tai_F209 | 25/11/2026 16:42:56 | hardware\2026-11-25\Phien_154212_2026-11-25_30ba46bd82aa\trials\Tai_F209_164256_2026-11-25_b72e106ac812 | b72e106a-c812-4cc5-adc6-4520bceafcb4 |

#### Ma trận cosine

Mỗi hàng và cột là một lượt trong bảng trên. Dấu — loại so sánh mẫu với chính nó.

| Mẫu | T01 | T02 | T03 | T04 | T05 | T06 | T07 | T08 | T09 | T10 | T11 | T12 | T13 | T14 | T15 | T16 | T17 | T18 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| T01 | — | 0,9630 | 0,9103 | 0,9098 | 0,9239 | 0,9015 | 0,8472 | 0,9376 | 0,8920 | 0,9192 | 0,8853 | -0,3686 | -0,3129 | -0,1830 | -0,2527 | -0,2253 | 0,5474 | 0,9251 |
| T02 | 0,9630 | — | 0,8927 | 0,9516 | 0,9597 | 0,9437 | 0,8510 | 0,9576 | 0,9216 | 0,9663 | 0,9140 | -0,3412 | -0,3164 | -0,1348 | -0,2279 | -0,2304 | 0,4987 | 0,9324 |
| T03 | 0,9103 | 0,8927 | — | 0,8977 | 0,8751 | 0,8626 | 0,7730 | 0,8635 | 0,8359 | 0,8796 | 0,8057 | -0,2938 | -0,2013 | -0,1298 | -0,2613 | -0,2457 | 0,5912 | 0,8648 |
| T04 | 0,9098 | 0,9516 | 0,8977 | — | 0,9399 | 0,9230 | 0,7895 | 0,9126 | 0,8699 | 0,9375 | 0,8979 | -0,2484 | -0,2377 | -0,1403 | -0,2585 | -0,2351 | 0,4611 | 0,9027 |
| T05 | 0,9239 | 0,9597 | 0,8751 | 0,9399 | — | 0,9741 | 0,8210 | 0,9372 | 0,9157 | 0,9422 | 0,8822 | -0,3422 | -0,3065 | -0,1660 | -0,2351 | -0,1906 | 0,5569 | 0,9604 |
| T06 | 0,9015 | 0,9437 | 0,8626 | 0,9230 | 0,9741 | — | 0,8368 | 0,9398 | 0,8747 | 0,9161 | 0,8680 | -0,3358 | -0,2812 | -0,0936 | -0,2076 | -0,2155 | 0,5666 | 0,9584 |
| T07 | 0,8472 | 0,8510 | 0,7730 | 0,7895 | 0,8210 | 0,8368 | — | 0,8731 | 0,8009 | 0,7944 | 0,8088 | -0,4207 | -0,3279 | 0,0513 | -0,1242 | -0,1833 | 0,5635 | 0,8607 |
| T08 | 0,9376 | 0,9576 | 0,8635 | 0,9126 | 0,9372 | 0,9398 | 0,8731 | — | 0,8690 | 0,9293 | 0,9133 | -0,4016 | -0,3375 | -0,1448 | -0,2711 | -0,2585 | 0,4890 | 0,9405 |
| T09 | 0,8920 | 0,9216 | 0,8359 | 0,8699 | 0,9157 | 0,8747 | 0,8009 | 0,8690 | — | 0,9046 | 0,8158 | -0,4326 | -0,3919 | -0,0883 | -0,1299 | -0,1143 | 0,6071 | 0,8724 |
| T10 | 0,9192 | 0,9663 | 0,8796 | 0,9375 | 0,9422 | 0,9161 | 0,7944 | 0,9293 | 0,9046 | — | 0,9171 | -0,3765 | -0,2808 | -0,1711 | -0,2420 | -0,2724 | 0,4259 | 0,9064 |
| T11 | 0,8853 | 0,9140 | 0,8057 | 0,8979 | 0,8822 | 0,8680 | 0,8088 | 0,9133 | 0,8158 | 0,9171 | — | -0,4129 | -0,3498 | -0,1172 | -0,3217 | -0,3885 | 0,2749 | 0,8655 |
| T12 | -0,3686 | -0,3412 | -0,2938 | -0,2484 | -0,3422 | -0,3358 | -0,4207 | -0,4016 | -0,4326 | -0,3765 | -0,4129 | — | 0,5917 | -0,0774 | 0,1249 | 0,3868 | -0,2841 | -0,4007 |
| T13 | -0,3129 | -0,3164 | -0,2013 | -0,2377 | -0,3065 | -0,2812 | -0,3279 | -0,3375 | -0,3919 | -0,2808 | -0,3498 | 0,5917 | — | 0,1392 | 0,3070 | 0,2780 | -0,1622 | -0,2675 |
| T14 | -0,1830 | -0,1348 | -0,1298 | -0,1403 | -0,1660 | -0,0936 | 0,0513 | -0,1448 | -0,0883 | -0,1711 | -0,1172 | -0,0774 | 0,1392 | — | 0,5508 | -0,0501 | 0,0269 | -0,1131 |
| T15 | -0,2527 | -0,2279 | -0,2613 | -0,2585 | -0,2351 | -0,2076 | -0,1242 | -0,2711 | -0,1299 | -0,2420 | -0,3217 | 0,1249 | 0,3070 | 0,5508 | — | 0,3732 | 0,0445 | -0,1999 |
| T16 | -0,2253 | -0,2304 | -0,2457 | -0,2351 | -0,1906 | -0,2155 | -0,1833 | -0,2585 | -0,1143 | -0,2724 | -0,3885 | 0,3868 | 0,2780 | -0,0501 | 0,3732 | — | 0,2723 | -0,1691 |
| T17 | 0,5474 | 0,4987 | 0,5912 | 0,4611 | 0,5569 | 0,5666 | 0,5635 | 0,4890 | 0,6071 | 0,4259 | 0,2749 | -0,2841 | -0,1622 | 0,0269 | 0,0445 | 0,2723 | — | 0,6403 |
| T18 | 0,9251 | 0,9324 | 0,8648 | 0,9027 | 0,9604 | 0,9584 | 0,8607 | 0,9405 | 0,8724 | 0,9064 | 0,8655 | -0,4007 | -0,2675 | -0,1131 | -0,1999 | -0,1691 | 0,6403 | — |

#### Một số cặp điển hình

| Cặp | Cosine | Chênh thời gian · giờ | Cùng phiên |
| --- | --- | --- | --- |
| T09–T12 | -0,4326 | 84,35 | Không |
| T07–T12 | -0,4207 | 312,12 | Không |
| T11–T12 | -0,4129 | 62,70 | Không |
| T05–T06 | 0,9741 | 0,28 | Có |
| T02–T10 | 0,9663 | 237,07 | Không |
| T01–T02 | 0,9630 | 0,18 | Có |

#### Phân nhóm theo phiên và thời gian

| Nhóm cặp | Số cặp | Thấp nhất | Trung bình | Cao nhất |
| --- | --- | --- | --- | --- |
| Cùng phiên | 22 | -0,1691 | 0,7715 | 0,9741 |
| Khác phiên | 131 | -0,4326 | 0,2743 | 0,9663 |
| Cùng ngày | 40 | -0,1999 | 0,7010 | 0,9741 |
| Khác ngày | 113 | -0,4326 | 0,2200 | 0,9663 |

#### Cảnh báo tiền xử lý

| Mẫu | Cảnh báo |
| --- | --- |
| T03 | An EXPOSURE row straddles a context transition |
| T04 | An EXPOSURE row straddles a context transition |
| T05 | An EXPOSURE row straddles a context transition |
| T07 | An EXPOSURE row straddles a context transition |
| T12 | Baseline drift/range exceeds 5% in the final 30 seconds |
| T12 | Pre-exposure signal differs by more than 5% from baseline |
| T15 | An EXPOSURE row straddles a context transition |
| T17 | Baseline drift/range exceeds 5% in the final 30 seconds |

### Dương với Dương

| Mã | Tên mẫu | Thời điểm | Nguồn | UUID |
| --- | --- | --- | --- | --- |
| D01 | aDuong | 07/11/2026 09:03:59 | 2026-11-07\Phien_083501_2026-11-07_a06493186d65\trials\aDuong_090359_2026-11-07_5a6a71cac7f3 | 5a6a71ca-c7f3-4bbb-8575-d0117d918698 |
| D02 | aDuong | 07/11/2026 09:10:22 | 2026-11-07\Phien_083501_2026-11-07_a06493186d65\trials\aDuong_091022_2026-11-07_3597e89acd3c | 3597e89a-cd3c-45de-9a29-26d7a3986013 |
| D03 | Duong | 09/11/2026 15:55:19 | 2026-11-09\Phien_153729_2026-11-09_e8feac3db2e6\trials\Duong_155519_2026-11-09_ade1a38e4114 | ade1a38e-4114-4206-bd1f-ebd9cf65cbf6 |
| D04 | Duong | 09/11/2026 16:10:28 | 2026-11-09\Phien_153729_2026-11-09_e8feac3db2e6\trials\Duong_161028_2026-11-09_f37741eb1c65 | f37741eb-1c65-4263-acf1-c9a4caf3ffad |
| D05 | Duong | 09/11/2026 16:25:19 | 2026-11-09\Phien_153729_2026-11-09_e8feac3db2e6\trials\Duong_162519_2026-11-09_1c580a4f8c76 | 1c580a4f-8c76-424b-ace1-552138ee4dc9 |
| D06 | Duong_KTX | 09/11/2026 22:19:33 | 2026-11-09\Phien_210959_2026-11-09_dcb8c461f2c0\trials\Duong_KTX_221933_2026-11-09_dbca60cd793a | dbca60cd-793a-47a8-9e6a-c999e5d0b933 |
| D07 | Duong_KTX | 09/11/2026 23:12:13 | 2026-11-09\Phien_210959_2026-11-09_dcb8c461f2c0\trials\Duong_KTX_231213_2026-11-09_2c4cf4d2cb0e | 2c4cf4d2-cb0e-40e3-be2b-c8ae6213f9f3 |
| D08 | Duong_KTX | 10/11/2026 17:13:19 | 2026-11-10\Phien_160658_2026-11-10_6d3de71122cb\trials\Duong_KTX_171319_2026-11-10_a3d739c7960d | a3d739c7-960d-48bd-a85a-0bb06a87355c |
| D09 | Duong_KTX | 10/11/2026 17:30:05 | 2026-11-10\Phien_160658_2026-11-10_6d3de71122cb\trials\Duong_KTX_173005_2026-11-10_e20df7180e45 | e20df718-0e45-49c3-860d-3003b301061c |
| D10 | Duong_KTX | 10/11/2026 20:24:10 | 2026-11-10\Phien_192357_2026-11-10_b86b16075175\trials\Duong_KTX_202410_2026-11-10_6209dffdc68b | 6209dffd-c68b-4835-8efc-3c651dd4c5b5 |
| D11 | Duong_KTX | 10/11/2026 20:39:14 | 2026-11-10\Phien_192357_2026-11-10_b86b16075175\trials\Duong_KTX_203914_2026-11-10_4958f2dd190a | 4958f2dd-190a-4132-b866-2145b3cf85e1 |
| D12 | Duong_CF_KTX | 10/11/2026 22:11:54 | 2026-11-10\Phien_192357_2026-11-10_b86b16075175\trials\Duong_CF_KTX_221154_2026-11-10_ac2cf6e1479a | ac2cf6e1-479a-417b-98d2-362e234904c0 |
| D13 | anhDuong_warn_phongTai | 18/11/2026 09:49:51 | hardware\2026-11-7\Phien_092423_2026-11-18_8e5ecc16f075\trials\anhDuong_warn_phongTai_094951_2026-11-18_d9586af0c003 | d9586af0-c003-409e-96c0-59a04e2abb05 |
| D14 | Duong_phongTai | 19/11/2026 09:05:11 | 2026-11-19\Phien_080154_2026-11-19_e76b8c9c5bb8\trials\Duong_phongTai_090511_2026-11-19_1e82c6923a4f | 1e82c692-3a4f-448c-83b1-812594ad5014 |
| D15 | Duong_phongTai | 19/11/2026 09:15:21 | 2026-11-19\Phien_080154_2026-11-19_e76b8c9c5bb8\trials\Duong_phongTai_091521_2026-11-19_912b40f6a327 | 912b40f6-a327-485d-b79b-1a36b3f7d993 |
| D16 | Duong_E205 | 20/11/2026 10:56:50 | 2026-11-20\Phien_101210_2026-11-20_0af233255d0e\trials\Duong_E205_105650_2026-11-20_e2fa1697d43e | e2fa1697-d43e-4120-8842-148b0138cfea |
| D17 | Duong_E205 | 20/11/2026 11:04:53 | 2026-11-20\Phien_101210_2026-11-20_0af233255d0e\trials\Duong_E205_110453_2026-11-20_a1e3e39866c0 | a1e3e398-66c0-4d6b-b118-1bbec6ae6fb8 |

#### Ma trận cosine

Mỗi hàng và cột là một lượt trong bảng trên. Dấu — loại so sánh mẫu với chính nó.

| Mẫu | D01 | D02 | D03 | D04 | D05 | D06 | D07 | D08 | D09 | D10 | D11 | D12 | D13 | D14 | D15 | D16 | D17 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| D01 | — | 0,8834 | 0,8302 | 0,8627 | 0,8941 | 0,9059 | 0,9194 | 0,9035 | 0,9148 | 0,9183 | 0,8896 | 0,8842 | 0,8032 | -0,0573 | 0,2656 | -0,3245 | 0,1578 |
| D02 | 0,8834 | — | 0,8256 | 0,8082 | 0,8224 | 0,8403 | 0,8874 | 0,9216 | 0,9329 | 0,9158 | 0,9054 | 0,8370 | 0,8809 | -0,0720 | 0,2923 | -0,3678 | 0,0929 |
| D03 | 0,8302 | 0,8256 | — | 0,7367 | 0,7658 | 0,8757 | 0,7828 | 0,7715 | 0,7722 | 0,7772 | 0,8673 | 0,7827 | 0,7966 | -0,0959 | 0,4073 | -0,3918 | 0,1732 |
| D04 | 0,8627 | 0,8082 | 0,7367 | — | 0,9237 | 0,8993 | 0,9656 | 0,9327 | 0,9193 | 0,9052 | 0,8927 | 0,9672 | 0,7506 | -0,0832 | 0,3152 | -0,0639 | 0,1787 |
| D05 | 0,8941 | 0,8224 | 0,7658 | 0,9237 | — | 0,8643 | 0,9406 | 0,9137 | 0,9028 | 0,9286 | 0,8584 | 0,9246 | 0,8363 | -0,0195 | 0,1891 | -0,1511 | 0,1497 |
| D06 | 0,9059 | 0,8403 | 0,8757 | 0,8993 | 0,8643 | — | 0,9111 | 0,8796 | 0,8851 | 0,8663 | 0,9210 | 0,9146 | 0,7397 | -0,1306 | 0,3827 | -0,2299 | 0,1598 |
| D07 | 0,9194 | 0,8874 | 0,7828 | 0,9656 | 0,9406 | 0,9111 | — | 0,9860 | 0,9797 | 0,9715 | 0,9321 | 0,9657 | 0,8070 | -0,0753 | 0,2846 | -0,1723 | 0,1609 |
| D08 | 0,9035 | 0,9216 | 0,7715 | 0,9327 | 0,9137 | 0,8796 | 0,9860 | — | 0,9941 | 0,9835 | 0,9319 | 0,9304 | 0,8377 | -0,0939 | 0,2534 | -0,2067 | 0,1437 |
| D09 | 0,9148 | 0,9329 | 0,7722 | 0,9193 | 0,9028 | 0,8851 | 0,9797 | 0,9941 | — | 0,9788 | 0,9330 | 0,9189 | 0,8351 | -0,1079 | 0,2770 | -0,2033 | 0,1636 |
| D10 | 0,9183 | 0,9158 | 0,7772 | 0,9052 | 0,9286 | 0,8663 | 0,9715 | 0,9835 | 0,9788 | — | 0,8999 | 0,9125 | 0,8459 | -0,0964 | 0,1841 | -0,2502 | 0,1301 |
| D11 | 0,8896 | 0,9054 | 0,8673 | 0,8927 | 0,8584 | 0,9210 | 0,9321 | 0,9319 | 0,9330 | 0,8999 | — | 0,9072 | 0,8380 | -0,0986 | 0,4106 | -0,2331 | 0,1676 |
| D12 | 0,8842 | 0,8370 | 0,7827 | 0,9672 | 0,9246 | 0,9146 | 0,9657 | 0,9304 | 0,9189 | 0,9125 | 0,9072 | — | 0,7589 | -0,0749 | 0,2935 | -0,1526 | 0,1362 |
| D13 | 0,8032 | 0,8809 | 0,7966 | 0,7506 | 0,8363 | 0,7397 | 0,8070 | 0,8377 | 0,8351 | 0,8459 | 0,8380 | 0,7589 | — | 0,0450 | 0,2943 | -0,2925 | 0,1417 |
| D14 | -0,0573 | -0,0720 | -0,0959 | -0,0832 | -0,0195 | -0,1306 | -0,0753 | -0,0939 | -0,1079 | -0,0964 | -0,0986 | -0,0749 | 0,0450 | — | 0,2184 | -0,0430 | 0,0766 |
| D15 | 0,2656 | 0,2923 | 0,4073 | 0,3152 | 0,1891 | 0,3827 | 0,2846 | 0,2534 | 0,2770 | 0,1841 | 0,4106 | 0,2935 | 0,2943 | 0,2184 | — | 0,0603 | 0,4936 |
| D16 | -0,3245 | -0,3678 | -0,3918 | -0,0639 | -0,1511 | -0,2299 | -0,1723 | -0,2067 | -0,2033 | -0,2502 | -0,2331 | -0,1526 | -0,2925 | -0,0430 | 0,0603 | — | 0,4752 |
| D17 | 0,1578 | 0,0929 | 0,1732 | 0,1787 | 0,1497 | 0,1598 | 0,1609 | 0,1437 | 0,1636 | 0,1301 | 0,1676 | 0,1362 | 0,1417 | 0,0766 | 0,4936 | 0,4752 | — |

#### Một số cặp điển hình

| Cặp | Cosine | Chênh thời gian · giờ | Cùng phiên |
| --- | --- | --- | --- |
| D03–D16 | -0,3918 | 259,03 | Không |
| D02–D16 | -0,3678 | 313,77 | Không |
| D01–D16 | -0,3245 | 313,88 | Không |
| D08–D09 | 0,9941 | 0,28 | Có |
| D07–D08 | 0,9860 | 18,02 | Không |
| D08–D10 | 0,9835 | 3,18 | Không |

#### Phân nhóm theo phiên và thời gian

| Nhóm cặp | Số cặp | Thấp nhất | Trung bình | Cao nhất |
| --- | --- | --- | --- | --- |
| Cùng phiên | 11 | 0,2184 | 0,7844 | 0,9941 |
| Khác phiên | 125 | -0,3918 | 0,5053 | 0,9860 |
| Cùng ngày | 23 | 0,2184 | 0,8536 | 0,9941 |
| Khác ngày | 113 | -0,3918 | 0,4616 | 0,9860 |

#### Cảnh báo tiền xử lý

| Mẫu | Cảnh báo |
| --- | --- |
| D07 | Pre-exposure signal differs by more than 5% from baseline |
| D08 | Pre-exposure signal differs by more than 5% from baseline |
| D09 | Pre-exposure signal differs by more than 5% from baseline |
| D10 | Signals are still drifting immediately before EXPOSURE |
| D10 | Pre-exposure signal differs by more than 5% from baseline |
| D12 | Pre-exposure signal differs by more than 5% from baseline |
| D12 | An EXPOSURE row straddles a context transition |
| D14 | Baseline drift/range exceeds 5% in the final 30 seconds |
| D16 | Pre-exposure signal differs by more than 5% from baseline |

### Phúc với Phúc

| Mã | Tên mẫu | Thời điểm | Nguồn | UUID |
| --- | --- | --- | --- | --- |
| P01 | Phuc_phongTai | 18/11/2026 20:59:52 | hardware\2026-11-7\Phien_203031_2026-11-18_9fd1ff00be94\trials\Phuc_phongTai_205952_2026-11-18_d04e6b156bbf | d04e6b15-6bbf-4c05-bce3-7b57b96dba37 |
| P02 | Phuc_phongTai | 18/11/2026 21:08:18 | hardware\2026-11-7\Phien_203031_2026-11-18_9fd1ff00be94\trials\Phuc_phongTai_210818_2026-11-18_1088d9b9321d | 1088d9b9-321d-4a05-9ff1-b97fc5793bd2 |
| P03 | Phuc_phongTai | 18/11/2026 21:16:52 | hardware\2026-11-7\Phien_203031_2026-11-18_9fd1ff00be94\trials\Phuc_phongTai_211652_2026-11-18_d5235d9dc50b | d5235d9d-c50b-4db6-94fa-196f000c6102 |
| P04 | Phuc_phongTai | 18/11/2026 21:24:27 | hardware\2026-11-7\Phien_203031_2026-11-18_9fd1ff00be94\trials\Phuc_phongTai_212427_2026-11-18_7e174545a7ff | 7e174545-a7ff-463b-9bb3-0b27e3a625fc |
| P05 | Phuc_CF_phongTai | 18/11/2026 21:32:03 | hardware\2026-11-7\Phien_203031_2026-11-18_9fd1ff00be94\trials\Phuc_CF_phongTai_213203_2026-11-18_71b6fde23b80 | 71b6fde2-3b80-4725-aec9-0ca554ce3e90 |
| P06 | Phuc_CF_phongTai | 18/11/2026 21:39:14 | hardware\2026-11-7\Phien_203031_2026-11-18_9fd1ff00be94\trials\Phuc_CF_phongTai_213914_2026-11-18_64c2db31077f | 64c2db31-077f-4bdf-94db-0b305638b727 |
| P07 | Phucluu | 23/11/2026 06:07:30 | hardware\2026-11-23\Phien_055044_2026-11-23_5926f95575a0\trials\Phucluu_060730_2026-11-23_0e3e2d1a423c | 0e3e2d1a-423c-46d2-baf4-63ffb732844b |
| P08 | Phucluu | 23/11/2026 06:17:11 | hardware\2026-11-23\Phien_055044_2026-11-23_5926f95575a0\trials\Phucluu_061711_2026-11-23_00e04a6f81c9 | 00e04a6f-81c9-4c9b-929d-0f845d6d1892 |
| P09 | Phucluu | 23/11/2026 06:25:45 | hardware\2026-11-23\Phien_055044_2026-11-23_5926f95575a0\trials\Phucluu_062545_2026-11-23_852e9296b978 | 852e9296-b978-4f6c-bfb2-dd4cf778bbfb |
| P10 | Phucluu | 23/11/2026 06:35:25 | hardware\2026-11-23\Phien_055044_2026-11-23_5926f95575a0\trials\Phucluu_063525_2026-11-23_ff7458e9b174 | ff7458e9-b174-48a8-b20b-32909ed34844 |
| P11 | Phucluu | 23/11/2026 07:48:18 | hardware\2026-11-23\Phien_074453_2026-11-23_ca47e8287bed\trials\Phucluu_074818_2026-11-23_afa070e7f04d | afa070e7-f04d-4554-ae09-99dd7323977d |
| P12 | Phucluu | 23/11/2026 08:00:16 | hardware\2026-11-23\Phien_074453_2026-11-23_ca47e8287bed\trials\Phucluu_080016_2026-11-23_b6d5a3217539 | b6d5a321-7539-4a69-81af-ee6d06fc3975 |
| P13 | PhucLuu_E304 | 25/11/2026 14:55:24 | hardware\2026-11-25\Phien_144244_2026-11-25_27301f007585\trials\PhucLuu_E304_145524_2026-11-25_3c6f33f068fc | 3c6f33f0-68fc-487e-a3c4-1a6ccfe6efba |
| P14 | PhucLuu_E304 | 25/11/2026 15:03:00 | hardware\2026-11-25\Phien_144244_2026-11-25_27301f007585\trials\PhucLuu_E304_150300_2026-11-25_9297af5a77a8 | 9297af5a-77a8-4846-b7bc-42f06d1da100 |
| P15 | Phuc_F209 | 25/11/2026 16:06:45 | hardware\2026-11-25\Phien_154212_2026-11-25_30ba46bd82aa\trials\Phuc_F209_160645_2026-11-25_cab3718d4a15 | cab3718d-4a15-4575-8c18-e5ecb9846c9f |
| P16 | Phuc_F209 | 25/11/2026 16:24:39 | hardware\2026-11-25\Phien_154212_2026-11-25_30ba46bd82aa\trials\Phuc_F209_162439_2026-11-25_94344ea908c9 | 94344ea9-08c9-43b4-a9bd-2a497a482171 |

#### Ma trận cosine

Mỗi hàng và cột là một lượt trong bảng trên. Dấu — loại so sánh mẫu với chính nó.

| Mẫu | P01 | P02 | P03 | P04 | P05 | P06 | P07 | P08 | P09 | P10 | P11 | P12 | P13 | P14 | P15 | P16 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| P01 | — | 0,8340 | 0,8084 | 0,7890 | 0,7473 | 0,8077 | 0,1776 | 0,1420 | 0,0289 | -0,2117 | 0,1374 | -0,0688 | 0,6750 | 0,7227 | 0,6836 | 0,5261 |
| P02 | 0,8340 | — | 0,9035 | 0,8902 | 0,9232 | 0,8899 | 0,0360 | 0,1140 | -0,0095 | -0,2093 | 0,0818 | -0,0469 | 0,8618 | 0,9140 | 0,5987 | 0,6960 |
| P03 | 0,8084 | 0,9035 | — | 0,9052 | 0,8464 | 0,9189 | -0,0210 | -0,0321 | 0,0155 | -0,0733 | -0,0672 | -0,2114 | 0,8160 | 0,9304 | 0,7411 | 0,6162 |
| P04 | 0,7890 | 0,8902 | 0,9052 | — | 0,8351 | 0,8926 | -0,0799 | -0,0473 | -0,0073 | -0,1102 | -0,1551 | -0,2437 | 0,8760 | 0,9450 | 0,6899 | 0,4325 |
| P05 | 0,7473 | 0,9232 | 0,8464 | 0,8351 | — | 0,8949 | 0,0184 | 0,1285 | -0,0626 | -0,2213 | 0,0902 | 0,0018 | 0,8483 | 0,8940 | 0,5916 | 0,7333 |
| P06 | 0,8077 | 0,8899 | 0,9189 | 0,8926 | 0,8949 | — | 0,1397 | 0,1400 | -0,0400 | -0,2339 | -0,0254 | -0,0698 | 0,8475 | 0,8883 | 0,7814 | 0,5799 |
| P07 | 0,1776 | 0,0360 | -0,0210 | -0,0799 | 0,0184 | 0,1397 | — | 0,8849 | 0,3204 | -0,4815 | 0,6098 | 0,7701 | 0,0656 | -0,1571 | 0,1790 | 0,0839 |
| P08 | 0,1420 | 0,1140 | -0,0321 | -0,0473 | 0,1285 | 0,1400 | 0,8849 | — | 0,3190 | -0,5365 | 0,6586 | 0,8912 | 0,2249 | -0,0943 | 0,0756 | 0,2021 |
| P09 | 0,0289 | -0,0095 | 0,0155 | -0,0073 | -0,0626 | -0,0400 | 0,3204 | 0,3190 | — | -0,0703 | 0,5515 | 0,3645 | -0,0091 | -0,0450 | -0,0411 | -0,0201 |
| P10 | -0,2117 | -0,2093 | -0,0733 | -0,1102 | -0,2213 | -0,2339 | -0,4815 | -0,5365 | -0,0703 | — | -0,3669 | -0,4694 | -0,2392 | -0,0754 | 0,0668 | -0,1250 |
| P11 | 0,1374 | 0,0818 | -0,0672 | -0,1551 | 0,0902 | -0,0254 | 0,6098 | 0,6586 | 0,5515 | -0,3669 | — | 0,7420 | 0,0029 | -0,1327 | -0,0974 | 0,2837 |
| P12 | -0,0688 | -0,0469 | -0,2114 | -0,2437 | 0,0018 | -0,0698 | 0,7701 | 0,8912 | 0,3645 | -0,4694 | 0,7420 | — | 0,0120 | -0,2354 | -0,1335 | 0,1518 |
| P13 | 0,6750 | 0,8618 | 0,8160 | 0,8760 | 0,8483 | 0,8475 | 0,0656 | 0,2249 | -0,0091 | -0,2392 | 0,0029 | 0,0120 | — | 0,8790 | 0,5877 | 0,5102 |
| P14 | 0,7227 | 0,9140 | 0,9304 | 0,9450 | 0,8940 | 0,8883 | -0,1571 | -0,0943 | -0,0450 | -0,0754 | -0,1327 | -0,2354 | 0,8790 | — | 0,6578 | 0,5832 |
| P15 | 0,6836 | 0,5987 | 0,7411 | 0,6899 | 0,5916 | 0,7814 | 0,1790 | 0,0756 | -0,0411 | 0,0668 | -0,0974 | -0,1335 | 0,5877 | 0,6578 | — | 0,3959 |
| P16 | 0,5261 | 0,6960 | 0,6162 | 0,4325 | 0,7333 | 0,5799 | 0,0839 | 0,2021 | -0,0201 | -0,1250 | 0,2837 | 0,1518 | 0,5102 | 0,5832 | 0,3959 | — |

#### Một số cặp điển hình

| Cặp | Cosine | Chênh thời gian · giờ | Cùng phiên |
| --- | --- | --- | --- |
| P08–P10 | -0,5365 | 0,30 | Có |
| P07–P10 | -0,4815 | 0,47 | Có |
| P10–P12 | -0,4694 | 1,41 | Không |
| P04–P14 | 0,9450 | 161,64 | Không |
| P03–P14 | 0,9304 | 161,77 | Không |
| P02–P05 | 0,9232 | 0,40 | Có |

#### Phân nhóm theo phiên và thời gian

| Nhóm cặp | Số cặp | Thấp nhất | Trung bình | Cao nhất |
| --- | --- | --- | --- | --- |
| Cùng phiên | 24 | -0,5365 | 0,6391 | 0,9232 |
| Khác phiên | 96 | -0,4694 | 0,2311 | 0,9450 |
| Cùng ngày | 36 | -0,5365 | 0,5747 | 0,9232 |
| Khác ngày | 84 | -0,2437 | 0,2004 | 0,9450 |

#### Cảnh báo tiền xử lý

| Mẫu | Cảnh báo |
| --- | --- |
| P02 | Pre-exposure signal differs by more than 5% from baseline |
| P03 | Pre-exposure signal differs by more than 5% from baseline |
| P06 | Pre-exposure signal differs by more than 5% from baseline |
| P12 | An EXPOSURE row straddles a context transition |
| P13 | An EXPOSURE row straddles a context transition |
| P15 | Pre-exposure signal differs by more than 5% from baseline |
| P16 | Pre-exposure signal differs by more than 5% from baseline |

</details>

<a id="tien-xu-ly-v1"></a>

<details>
<summary>Tiền xử lý và kiến trúc ResCNN64 gốc</summary>

Tài liệu này mô tả đường suy luận của artifact `rescnn64:20261119_053351_6b8717`. Báo cáo tổng hợp ở [thư mục gốc](#cac-model). Bộ hiệu chỉnh dùng toàn bộ baseline được mô tả trong [báo cáo V2](#ky-thuat-v2).

### 1. Đầu vào và cách loại mẫu không tương thích

Một lượt đo cung cấp `metadata.json` và `raw.csv`. Host tra lượt theo UUID trong các thư mục dữ liệu đã cấu hình. Mã tiền xử lý kiểm tra trạng thái `COMPLETE`, schema `robonose.dataset.v1`, `trial_id`, `session_id` và `started_at`. Thông số quan trọng được đối chiếu với artifact.

| Điều kiện kiểm tra | Quy tắc đang dùng |
| --- | --- |
| Tương thích phần cứng | 1 Hz, PWM 80%, ADS1115 có LSB 0,0001875 V/count và hệ số chia 1. Map A0–A3 lần lượt là TGS2602, MQ3 #1, MQ135 #2, MQ3 #2. Profile BME là `s3_bringup_300_100_t2h2p4.v1`, 300 °C/100 ms, oversampling T2/H2/P4. |
| Pha dùng làm đầu vào | Đúng 60 dòng `BASELINE` và 120 dòng `EXPOSURE`. Trong mỗi pha, khoảng cách hai mốc `mono_s` liên tiếp phải lệch 1 giây tối đa 0,1 giây. Timestamp monotonic của toàn bộ CSV phải hữu hạn và tăng nghiêm ngặt. |
| Giá trị và cờ dữ liệu | Yêu cầu số hữu hạn, trạng thái `OK`, cờ `fresh` và `valid` đúng. Kênh gas cần thêm `gas_valid`, `heater_stable` và `new_data`. Bốn điện áp và điện trở gas phải dương, độ ẩm nằm trong 0–100% RH. |
| Tín hiệu hỏng | Từ chối lượt nếu thiếu điểm hợp lệ, sai cấu hình hoặc một trong năm kênh mùi đứng yên suốt exposure. Không điền 0, nội suy điểm thiếu hoặc loại đỉnh theo heuristic để ép đủ 120 điểm. |
| Cảnh báo chất lượng | Với năm kênh mùi, lấy giá trị lớn hơn giữa độ trôi ước lượng theo phút và biên độ đỉnh–đỉnh ở 30 giây cuối, quy về phần trăm trung vị. Nếu vượt 5%, artifact hiện tại ghi cảnh báo vì `baseline_warn=true`. Khi có ít nhất 24 dòng baseline/chờ ngay trước exposure, kiểm tra thêm độ trôi và chênh mức nền. Cờ đo cắt qua chuyển pha trong exposure cũng tạo cảnh báo. |

Raw chứa cả ADC count, điện áp và tín hiệu môi trường. CNN lấy **điện áp đã ghi**, điện trở gas và độ ẩm. Nhiệt độ, áp suất, `WAIT_*` và `RECOVERY` nằm ngoài tensor đầu vào. [Kiểm tra cấu hình](robonose_s3/rescnn64.py#L87) · [Cờ hợp lệ](robonose_s3/signals.py#L46) · [Artifact](models/rescnn64/20261119_053351_6b8717/artifact.json)

### 2. Từ mẫu thời gian đến tensor 6 × 120

1. Tách `B[6,60]` và `E[6,120]` theo pha. Thứ tự kênh cố định là **A0, A1, A2, A3, BME688 gas, BME688 RH**.
2. Với kênh `c`, lấy `b[c] = median(B[c,30:60])`, dùng chỉ số bắt đầu từ 0. Trung vị tạo mốc ít nhạy với vài điểm cực trị của baseline.
3. Tại mỗi thời điểm exposure `t`, tính `d[c,t] = E[c,t] − b[c]` với điện áp và độ ẩm. Với điện trở gas, tính `d[gas,t] = ln(E[gas,t] / b[gas])`.
4. Tính `X[c,t] = (d[c,t] − center[c]) / scale[c]` bằng các tham số đã lưu trong `model.json`. Bộ chuẩn hóa này không fit lại theo mẫu đang chấm.
5. Chuyển tensor sang `float32` và thêm chiều batch, tạo đầu vào `[1,6,120]`. Mỗi bước xử lý diễn ra trong bộ nhớ. `raw.csv` giữ nguyên.

**Ví dụ trên kênh MQ3 #2 A3.** Ở lượt có UUID bắt đầu bằng `0e3e2d1a`, trung vị 30 điểm cuối là **0,60675 V** và exposure đầu là **0,61200 V**. Hiệu là **0,00525 V**. Với `center = 0,00815625` và `scale = 0,012984375` của A3, giá trị CNN nhận tại thời điểm đó xấp xỉ **−0,22383**. Giá trị có dấu âm do phép chuẩn hóa theo artifact. [Mã tiền xử lý](robonose_s3/rescnn64.py#L117) · [Tham số chuẩn hóa](models/rescnn64/20261119_053351_6b8717/model.json)

### 3. Sơ đồ ResCNN64

Trong hình, kích thước tensor bỏ chiều batch. `k` là kích thước kernel và `s` là stride.

```mermaid
flowchart TD
    A["Exposure đã chuẩn hóa · 6 × 120"] --> B["Conv1D k7, s1 + GroupNorm 8 + GELU · 32 × 120"]
    B --> C["Residual 1 · k5, s1 · 32 × 120"]
    C --> D["Residual 2 · k5, s2 · 64 × 60"]
    D --> E["Residual 3 · k3, s2 · 128 × 30"]
    E --> F["Mean pooling và max pooling theo thời gian · 128 + 128 = 256"]
    F --> G["Linear 256 → 128 + GELU + Dropout 0,2"]
    G --> H["Linear 128 → 64 + chuẩn L2"]
    H --> I["Đầu phân lớp 9 nhãn khi huấn luyện"]
    H --> J["Cosine giữa các embedding khi suy luận"]
```

Mỗi khối residual có hai Conv1D. Conv đầu dùng stride của khối, sau đó GroupNorm và GELU. Conv thứ hai dùng stride 1 và GroupNorm. Nhánh skip dùng identity khi giữ kích thước, hoặc Conv1D kernel 1 khi đổi kênh hay stride. Sau khi cộng hai nhánh, áp dụng GELU. Mạng có **168.960 tham số**, gồm đầu phân lớp 9 nhãn. Dropout tắt ở chế độ đánh giá.

Model đã huấn luyện trên **77 lượt thuộc 9 nhãn**, theo báo cáo artifact. Mục 03 lấy cosine giữa truy vấn và kho embedding, bỏ bản trùng UUID hoặc raw hash, rồi giữ lượt có điểm cao nhất cho từng nhãn. Mục 04 xếp hạng từng lượt do người dùng chọn. Với hai embedding đã chuẩn L2, cosine là tích vô hướng. Cấu hình hiện tại chưa có ngưỡng Unknown đã hiệu chuẩn, nên thứ hạng dùng để tham khảo. [Kiến trúc PyTorch](robonose_s3/rescnn64.py#L217) · [Báo cáo huấn luyện gốc](models/rescnn64/20261119_053351_6b8717/report.json)

</details>

<a id="ky-thuat-v2"></a>

<details>
<summary>Báo cáo kỹ thuật ResCNN64 V2</summary>

**Trạng thái ngày 27/11/2026** · Bản đang dùng ở mục 04 là `v2-grouped`.

Đọc [tiền xử lý ResCNN64 gốc](#tien-xu-ly-v1) để đối chiếu từng bước dùng chung. Xem [báo cáo AI tổng hợp](#cac-model) để so sánh toàn bộ pipeline nhận diện người và cà phê.

### 1. Phạm vi thay đổi so với model gốc

`models/` chứa ResCNN64 gốc cùng trọng số, tham số chuẩn hóa và kho embedding tham chiếu. `models_v2/` bổ sung bộ hiệu chỉnh exposure dựa trên toàn bộ baseline. Bộ hiệu chỉnh có checkpoint riêng, đặt trước ResCNN64 khi chọn V2 trong dashboard. Cả hai đường chạy tạo embedding 64 chiều và xếp hạng theo cosine.

| Thành phần | `models/` · ResCNN64 gốc | `models_v2/` · `v2-grouped` |
| --- | --- | --- |
| Kiểm tra và chuẩn hóa dữ liệu | Kiểm tra schema, cấu hình, timing và cờ tín hiệu. Dùng trung vị 30 điểm cuối baseline để tạo tensor exposure rồi chuẩn hóa theo artifact. | Dùng lại toàn bộ quy trình này và đọc thêm 60 điểm baseline để tạo đầu vào cho bộ hiệu chỉnh. |
| Xử lý exposure | Chuyển tensor đã chuẩn hóa thẳng vào CNN. | Mạng nhỏ học mức bù và độ dốc cho từng kênh, áp dụng trên tensor đã chuẩn hóa trước khi qua CNN. |
| Trọng số | `model.pt` của ResCNN64 gốc, báo cáo ghi 77 lượt huấn luyện thuộc 9 nhãn. | Chỉ học trọng số bộ hiệu chỉnh trên 93 lượt thuộc 9 nhãn. Encoder và classifier của ResCNN64 được khóa khi huấn luyện. |
| Dashboard | **Model mặc định** ở mục 04 và đường dự đoán hiện có ở mục 03. | **ResCNN64 V2 · Bộ hiệu chỉnh đã học** ở mục 04. Áp dụng cùng bộ hiệu chỉnh cho mẫu tham chiếu và từng mẫu ứng viên. |

SHA-256 của checkpoint CNN gốc vẫn là `50e0d6ee1c2a3edd3c0b1f2cd794e83adffe6202395789190d7bb5a3c3d2ea4a`. Bộ nạp V2 kiểm tra hash của cả `model.pt` và `model.json` trước khi dùng checkpoint hiệu chỉnh. [Artifact gốc](models/rescnn64/20261119_053351_6b8717/artifact.json) · [Báo cáo huấn luyện CNN gốc](models/rescnn64/20261119_053351_6b8717/report.json)

### 2. Kiến trúc và luồng dữ liệu

```mermaid
flowchart TD
    A["raw.csv + metadata.json"] --> B["Kiểm tra schema, cấu hình, thời gian và cờ tín hiệu"]
    B --> C["Baseline · 6 × 60"]
    B --> D["Exposure · 6 × 120"]
    C --> E["Log kênh gas, chia mỗi kênh thành 6 cửa sổ 10 điểm"]
    E --> F["Trung bình cửa sổ · 36 giá trị"]
    F --> G["Chuẩn hóa theo train và giới hạn trong khoảng −4 đến 4"]
    G --> H["Linear 36 → 16 + Tanh + Linear 16 → 12"]
    H --> I["0,5 × tanh · 6 mức bù và 6 độ dốc"]
    C --> J["Trung vị 30 điểm cuối theo từng kênh"]
    J --> K["Tính hiệu hoặc log-ratio, rồi chuẩn hóa theo artifact gốc"]
    D --> K
    I --> L["Cộng đường hiệu chỉnh với gain 0,5"]
    K --> L
    L --> M["Exposure V2 · 6 × 120"]
    M --> N["ResCNN64 khóa trọng số · embedding L2 64 chiều"]
    N --> O["Cosine giữa truy vấn và từng ứng viên"]
```

Sáu kênh theo thứ tự của artifact là **TGS2602 A0, MQ3 #1 A1, MQ135 #2 A2, MQ3 #2 A3, điện trở gas BME688 và độ ẩm tương đối BME688**. Đầu vào CNN có dạng `[batch, 6, 120]`. Đầu vào riêng của bộ hiệu chỉnh có dạng `[batch, 36]`.

#### ResCNN64 dùng chung cho hai đường chạy

1. Lớp đầu `Conv1d(6 → 32, kernel=7)`, sau đó `GroupNorm(8)` và GELU.
2. Ba khối residual lần lượt là `32 → 32` với kernel 5 và stride 1, `32 → 64` với kernel 5 và stride 2, rồi `64 → 128` với kernel 3 và stride 2. Mỗi khối có hai lớp tích chập. Nhánh skip dùng identity hoặc tích chập kernel 1 khi đổi kích thước.
3. Tính trung bình và cực đại theo trục thời gian, nối lại thành 256 giá trị. Đầu embedding gồm `Linear(256 → 128)`, GELU, Dropout 0,2 và `Linear(128 → 64)`, sau đó chuẩn hóa L2. Dropout tắt ở chế độ `eval`.
4. Classifier gốc có 9 lớp. Khi huấn luyện bộ hiệu chỉnh, logits được tính từ cosine với trọng số lớp đã chuẩn hóa, nhân hệ số 12. Khi đối sánh trên web, dùng embedding 64 chiều để tính cosine trực tiếp.

#### Bộ hiệu chỉnh mới nằm trước CNN

Mạng gồm `Linear(36 → 16)`, Tanh và `Linear(16 → 12)`, tổng cộng **796 tham số học được**. Mười hai số đầu ra gồm 6 hệ số mức bù và 6 hệ số độ dốc. Lớp cuối khởi tạo bằng 0, vì vậy lúc bắt đầu huấn luyện tensor đi qua đúng như ở đường chạy gốc. [Kiến trúc CNN](robonose_s3/rescnn64.py#L217) · [Bộ hiệu chỉnh](models_v2/learned.py)

### 3. Tiền xử lý chi tiết

#### Bước dùng chung với model gốc

- Đọc `raw.csv` và `metadata.json` của lượt `COMPLETE`. Đối chiếu schema `robonose.dataset.v1` và cấu hình với artifact, gồm map kênh, profile BME, hệ số ADC, tần số lấy mẫu và PWM.
- Lấy đúng **60 điểm BASELINE và 120 điểm EXPOSURE**. Mỗi pha gần 1 Hz, cho phép sai lệch tối đa 0,1 giây giữa hai điểm liên tiếp. Đồng hồ monotonic của toàn lượt phải tăng nghiêm ngặt.
- Kiểm tra cờ trạng thái, độ mới, tính hợp lệ và miền giá trị của sáu kênh. Tín hiệu gas hoặc điện áp không biến thiên trong cả pha EXPOSURE bị từ chối. Drift hoặc độ dao động vượt 5% trong 30 giây cuối baseline được ghi cảnh báo theo cấu hình `baseline_warn=true` của artifact hiện tại. `WAIT_EXPOSURE` có thể hỗ trợ cảnh báo chất lượng trước exposure. `RECOVERY` nằm ngoài tensor dự đoán.
- Với bốn kênh điện áp và độ ẩm, lấy exposure trừ trung vị của 30 điểm cuối baseline. Với điện trở gas, tính `ln(R_exposure / R_baseline)`. Chuẩn hóa từng kênh bằng `(delta − center) / scale` lưu trong `model.json`.

#### Bước bổ sung của V2 đã học

1. Đọc toàn bộ baseline hợp lệ của sáu kênh. Chuyển điện trở gas sang log trước khi tạo đặc trưng. Chia mỗi kênh thành 6 cửa sổ liên tiếp, mỗi cửa sổ 10 điểm, rồi lấy trung bình. Cách này dùng cả 60 điểm và giữ thứ tự các cửa sổ để mạng thấy nền thay đổi theo thời gian.
2. Chuẩn hóa 36 đặc trưng bằng mean và độ lệch chuẩn học từ tập train của từng fold. Giới hạn giá trị chuẩn hóa trong `[-4, 4]` trước MLP. Bản được chọn giữ thông tin mức nền tuyệt đối của từng cửa sổ.
3. Gọi `X` là exposure đã chuẩn hóa, `d` và `s` lần lượt là vector mức bù và độ dốc sau `0,5 × tanh`. Với mỗi kênh `c` và thời điểm `t`, áp dụng:

   `X_v2[c,t] = X[c,t] + 0,5 × (d[c] + s[c] × u[t])`

   `u` là 120 điểm chạy đều từ −1 đến 1. Mức hiệu chỉnh tuyệt đối bị chặn ở **0,5 đơn vị chuẩn hóa** trên mỗi kênh và thời điểm, bằng một nửa biên tối đa của V2 đã học lần đầu. Đường bù vừa có thể nâng hoặc hạ mức tín hiệu, vừa có thể đổi xu hướng tuyến tính. Đường raw trên đĩa chỉ được đọc.

**Ví dụ trên lượt thực có UUID đầu `0e3e2d1a`.** Sáu giá trị trung bình baseline của A3, làm tròn 5 chữ số, lần lượt là `0,61260`, `0,61061`, `0,60953`, `0,60722`, `0,60645` và `0,60686 V`. Ở điểm exposure đầu tiên, giá trị chuẩn hóa gốc của A3 là **−0,22383**. Sau bộ hiệu chỉnh, giá trị này thành **−0,27970**, tức thay đổi **−0,05587 đơn vị chuẩn hóa**. Bộ hiệu chỉnh tính từ đủ 36 đặc trưng của sáu kênh. Cả lượt vẫn có 120 điểm mỗi kênh. Phép chạy thực tế trả tensor `[1,6,120]` trước CNN và embedding `[1,64]` có chuẩn L2 xấp xỉ 1.

Bản V2 đã học dùng nhãn danh tính làm mục tiêu. Nó chưa được huấn luyện để tái tạo nền vật lý hoặc tách chính xác dư âm của mẫu trước. Tùy chọn thử nghiệm bù theo công thức trong `baseline.py` là một đường chạy riêng, có thể dùng blank cùng phiên và cấu hình khi dữ liệu đáp ứng điều kiện. [Tiền xử lý gốc](robonose_s3/rescnn64.py#L117) · [Tiền xử lý V2](models_v2/learned.py) · [Bản công thức](models_v2/baseline.py)

### 4. Dữ liệu và cách huấn luyện

Tập train lấy từ dữ liệu lưu theo phiên trong `data/`, giới hạn **09–20/11/2026**, loại riêng cây `data/hardware`. Lần chạy giữ **93 lượt thuộc 9 nhãn**. Trong 63 lượt bị loại, **60 lượt có tên chưa xác nhận nhãn danh tính** và **3 lượt chưa hoàn chỉnh**. Pipeline cũng có kiểm tra trùng UUID/SHA-256 và kiểm tra chất lượng đầu vào của CNN. Một lượt có cảnh báo baseline vẫn có thể được giữ nếu đáp ứng các điều kiện bắt buộc.

| Nhãn | Số lượt train |
| --- | ---: |
| Dương | 14 |
| Phúc | 29 |
| Tài | 5 |
| chau | 7 |
| lam | 5 |
| son | 10 |
| tan | 11 |
| toan | 7 |
| tuan | 5 |

- **Thiết lập huấn luyện** dùng AdamW, learning rate 0,003, batch tối đa 24 lượt, 20 epoch và seed 42. ResCNN64 gốc ở chế độ `eval`, toàn bộ tham số khóa gradient. Gradient truyền qua CNN về bộ hiệu chỉnh.
- **Hàm mất mát** gồm cross-entropy theo nhãn, có trọng số lớp tỷ lệ nghịch căn bậc hai số mẫu, cộng phạt bình phương mức chỉnh exposure. Cấu hình được chọn dùng hệ số phạt 0,25 và hệ số contrastive 0,5.
- **Thành phần contrastive** dùng embedding gốc của các lượt train khác ngày làm mốc. Nó khuyến khích embedding sau hiệu chỉnh có cosine cao với mẫu cùng nhãn và thấp hơn tương đối với mẫu khác nhãn. Chỉ tính khi có cả mẫu cùng nhãn và khác nhãn ở ngày khác. Temperature là 0,15.
- **Chọn cấu hình** bằng cách lần lượt giữ riêng từng ngày trong tập 09–20/11. Thử bốn tổ hợp giữa baseline giữ mức tuyệt đối hoặc đã trừ trung bình riêng, và có hoặc không có contrastive. Ưu tiên top 1 trung bình theo lớp, dùng MRR để phân xử khi bằng. Có 76 truy vấn hợp lệ ở 6 nhãn có lượt cùng nhãn ở ngày khác. Sau khi chọn, huấn luyện lại bộ hiệu chỉnh trên cả 93 lượt.

#### Kết quả giữ riêng từng ngày trong tập 09–20/11

| Cấu hình | Đúng hạng 1 | Top 1 trung bình theo lớp | MRR |
| --- | ---: | ---: | ---: |
| ResCNN64 gốc | 48/76 | 60,70% | 0,7243 |
| Giữ mức baseline, chỉ CE và phạt mức chỉnh | 49/76 | 63,33% | 0,7329 |
| Baseline trừ trung bình, chỉ CE và phạt mức chỉnh | 45/76 | 63,79% | 0,6774 |
| **Giữ mức baseline và thêm contrastive** | **50/76** | **66,09%** | **0,7409** |
| Baseline trừ trung bình và thêm contrastive | 44/76 | 62,60% | 0,6668 |

MRR là trung bình của `1 / hạng` của ứng viên cùng nhãn đầu tiên. Điểm càng cao thì mẫu đúng thường xuất hiện càng sớm. Các fold giữ riêng ngày để chọn bộ hiệu chỉnh. CNN gốc đã được huấn luyện trước đó trên một số ngày trùng với giai đoạn này, nên bảng được dùng để chọn cấu hình V2. [Mã huấn luyện và đánh giá](models_v2/improve.py)

### 5. Đánh giá trên `data/hardware`

Tập hardware được đưa vào đánh giá sau khi chốt cấu hình V2. Có **13 lượt từ 4 phiên**, gồm 8 lượt Phúc Lưu và 5 lượt Tài. Mỗi lượt được dùng một lần làm truy vấn, ứng viên chỉ lấy từ các phiên khác. Bộ lọc kiểm tra UUID, SHA-256 và phiên trùng với dữ liệu huấn luyện, đồng thời loại UUID/SHA-256 trùng danh sách tham chiếu gốc.

| Phiên bản | Phúc Lưu đúng hạng 1 | Tài đúng hạng 1 | Tổng đúng hạng 1 | MRR |
| --- | ---: | ---: | ---: | ---: |
| ResCNN64 gốc | 5/8 | 2/5 | 7/13 (53,8%) | 0,6692 |
| V2 đã học lần đầu | 6/8 | 0/5 | 6/13 (46,2%) | 0,5788 |
| **V2 hiện tại `v2-grouped`** | **6/8** | **2/5** | **8/13 (61,5%)** | **0,7333** |

So với CNN gốc, V2 mới đúng thêm một lượt Phúc Lưu theo tổng số lượt đúng từng nhãn. So với V2 đã học lần đầu, số lượt đúng tăng ở nhãn Tài. Test qua API dashboard cũng xác nhận `v2-grouped` chạy thành công với đủ **17 ứng viên** trong một lần chạy. Kiểm thử API xác nhận đường chạy web và khả năng xử lý mẫu. Bảng độ chính xác ở trên dùng riêng tập 13 lượt có nhãn xác nhận.

Mức tăng một lượt trên hai nhãn là kết quả thử nghiệm ban đầu. Tập hardware này đã dùng trong các lần đánh giá trước. Để xác nhận tổng quát, cần đợt đo mới, nhiều phiên và nhiều nhãn hơn. [Số liệu theo lớp và lý do loại mẫu](models_v2/grouped_training_report.json)

### 6. File và cách chạy lại

| File | Vai trò |
| --- | --- |
| `learned.py` | Đọc tín hiệu, tạo đặc trưng baseline, nạp checkpoint và chạy đối sánh với CNN. |
| `improve.py` | Lọc dữ liệu, chọn cấu hình bằng quy trình giữ riêng từng ngày, huấn luyện và đánh giá hardware. |
| `baseline_corrector_grouped.pt` | Checkpoint V2 hiện tại. |
| `grouped_training_report.json` | Kết quả từng cấu hình, dữ liệu loại và điểm trên hardware. |
| `train.py`, `baseline_corrector.pt`, `training_report.json` | Quy trình và artifact của lần huấn luyện V2 đầu tiên. |
| `baseline.py` | Thử nghiệm bù xu hướng theo công thức và bù bằng blank. |

Chạy lại từ thư mục gốc bằng môi trường có PyTorch. Script sẽ ghi lại checkpoint và báo cáo hiện tại trong `models_v2/`.

```powershell
& D:/PBL6/.venv/Scripts/python.exe -m models_v2.improve
```

Để chạy trên web, lưu lựa chọn ở **05 · Danh sách mẫu**, rồi vào **04 · Đối sánh** và chọn **ResCNN64 V2 · Bộ hiệu chỉnh đã học**. Kết quả bản hiện tại có `corrector_version = v2-grouped`. Có thể giữ nguyên mẫu tham chiếu và ứng viên, rồi chạy lại bằng **Model mặc định** để so thứ hạng. [Hướng dẫn sử dụng](huongdan.md)

### 7. Thử trọng số cảm biến theo tác vụ

#### Phát hiện cà phê

Model cũ dùng điện trở gas BME688 và MQ3 #1. Thử nghiệm mới xét các tổ hợp của năm kênh mùi và ba mức regularization logistic regression. Mỗi kênh đóng góp năm đặc trưng từ mức thay đổi exposure so với trung vị baseline, gồm trung bình toàn pha, trung bình giây 40–80, P10, P90 và độ dốc. Scaler và hệ số logistic được học lại ở từng fold giữ riêng ngày. Ngưỡng phân loại là điểm logit lớn hơn 0.

Pipeline cà phê đọc `phase_elapsed_s` và lọc theo `status = OK`, `valid` và `fresh` của từng kênh. Mỗi pha cần ≥ 90% điểm hợp lệ, khoảng cách giữa các điểm hợp lệ ≤ 3 giây, độ phủ từ điểm đầu đến cuối ≥ 50 giây cho baseline và ≥ 105 giây cho exposure. Tính `100 × (exposure − median_baseline) / abs(median_baseline)`, trong đó trung vị lấy từ toàn bộ điểm baseline hợp lệ. Với A1, A2 và A3, ghép 15 đặc trưng, chuẩn hóa bằng tham số học trên train, rồi tính logit. [Bảng từng bước, ví dụ từ raw và sơ đồ các model cà phê](#42-ba-kiến-trúc-phân-loại-cà-phê)

Tổ hợp được chọn gồm **MQ3 #1 A1, MQ135 #2 A2 và MQ3 #2 A3**. Theo chuẩn L2 của các hệ số trên đặc trưng đã chuẩn hóa, MQ3 #2 có hệ số nhóm lớn nhất, tiếp đến MQ3 #1 rồi MQ135 #2. Đây là mức đóng góp của nhóm đặc trưng trong model đã fit.

| Phép kiểm tra | Model cũ | Model mới |
| --- | ---: | ---: |
| Phát hiện trong 32 lượt ghi nhãn cà phê | 10/32 | 21/32 |
| Lượt báo cà phê trong 16 đối chứng không khí | 0/16 | 0/16 |
| Lượt báo cà phê trong 13 mẫu hardware mang nhãn người | 4/13 | 1/13 |

Tập 09–20/11 có 141 lượt dùng để chọn tổ hợp và fit cuối. Trong đó, 93 lượt mang tên danh tính được dùng như nhãn âm quy ước. Nhãn âm kiểu này có thể chứa nhiễu. Điểm model mới ở bảng archive là dự đoán khi giữ riêng từng ngày, còn phạm vi trùng dữ liệu huấn luyện của model cũ chưa được xác minh. Tập hardware hiện chưa có lượt cà phê ghi nhãn trong phép thử này, nên hai dòng archive phản ánh khả năng phát hiện cà phê và dòng hardware chỉ phản ánh xu hướng báo nhầm trên mẫu mang tên người.

Kiểm tra bổ sung trên 8 lượt ghi nhãn cà phê trong kho `curated_raw` ngày 07/11, ngoài khoảng ngày huấn luyện V2, cho kết quả model mới **1/8**, model cũ **2/8**. Cả hai còn bỏ sót nhiều trên nhóm này. Kết quả tốt hơn ở tập 09–20/11 chưa xác nhận khả năng nhận diện ổn định trên các đợt đo khác.

Dashboard mục **06 · Phát hiện cà phê** chạy model riêng và hiển thị phiên bản cùng các kênh dùng. Mục 03 chạy riêng model danh tính. Notebook gọi cùng bộ phát hiện cà phê khi chạy lại. [Mã huấn luyện cà phê](models_v2/train_coffee.py) · [Số liệu đầy đủ](models_v2/coffee_sensor_report.json)

#### Đối sánh danh tính

Phép thử học sáu hệ số nhân trên exposure đã hiệu chỉnh, riêng cho tác vụ danh tính. Khi học các hệ số, ResCNN64 và bộ hiệu chỉnh baseline được khóa. Mục tiêu dùng cặp khác ngày và cân trọng số theo nhãn. Trong bốn mức giới hạn được thử, mức nhẹ nhất cho kết quả tốt nhất trong nhóm có trọng số. Nó tăng nhẹ BME688 gas, MQ135 #2 và TGS2602, đồng thời giảm hai kênh MQ3 và độ ẩm. Cả V2 hiện tại và bản có trọng số đều đạt **50/76** top 1 trên archive và **8/13** trên hardware. Top 1 trung bình theo lớp trên archive giảm từ **66,09% xuống 65,15%**, nên mục 04 tiếp tục dùng `v2-grouped`. [Mã thử nghiệm trọng số theo kênh](models_v2/train_sensor_weights.py) · [Kết quả theo nhãn](models_v2/identity_sensor_report.json)

### 8. Kiểm tra ứng viên cà phê V3

Thử sáu cấu hình logistic regression và Extra Trees. Một số cấu hình thêm đặc trưng trung bình giây 5–30, trung bình giây 85–105, chênh lệch cuối–đầu và độ rộng P90−P10 của baseline. Mỗi fold huấn luyện lại trên các ngày còn lại. So sánh dùng 141 lượt từ 09–20/11, gồm 32 lượt mang nhãn cà phê, 16 đối chứng không khí và 93 lượt danh tính được dùng như nhãn âm quy ước.

| Kết quả | V2 đang dùng | Ứng viên V3 tốt nhất |
| --- | ---: | ---: |
| Độ chính xác cân bằng khi giữ riêng ngày, tính cả nhãn âm quy ước | 71,8% | 71,6% |
| Cà phê phát hiện được trong phép kiểm tra theo ngày | 21/32 | 20/32 |
| Báo có cà phê trên đối chứng không khí | 0/16 | 1/16 |
| Cà phê 07/11 nằm ngoài khoảng huấn luyện | 1/8 | 1/8 |
| Báo có cà phê trên mẫu hardware mang tên người | 1/13 | 5/13 |

Thử nâng ngưỡng điểm model lên 0,7 cho ứng viên V3 tốt nhất. Trong 17 lượt được báo có cà phê, 10 lượt mang nhãn cà phê. Ngưỡng này bỏ sót 22/32 lượt cà phê. Điểm của model dùng để chọn ngưỡng, chưa được hiệu chuẩn thành xác suất trên dữ liệu mới.

Dashboard mục 06 tiếp tục dùng V2. Để đo được mức chính xác cao trên dữ liệu mới, cần mẫu cà phê và mẫu âm xác nhận rõ, gồm các mùi dễ nhầm, thu xen kẽ qua nhiều phiên. Giữ riêng một số phiên để đánh giá lần cuối. [Mã kiểm tra V3](models_v2/benchmark_coffee.py) · [Kết quả từng ứng viên và ngưỡng](models_v2/coffee_v3_report.json)

#### Thử bổ sung SVM và LDA

Đã kiểm tra 24 cấu hình kết hợp SVM kernel RBF hoặc LDA có shrinkage với các tập kênh và hai cách trích đặc trưng. Scaler được fit lại trong mỗi fold giữ riêng ngày. Kết quả tốt nhất của LDA đạt **70,2% độ chính xác cân bằng**, còn SVM đạt **65,2%**, so với **71,8%** của V2. LDA bắt đúng **20/32** lượt cà phê trong tập theo ngày và **1/8** lượt ngoài khoảng huấn luyện ngày 07/11. Cả LDA và V2 đều báo có cà phê trên **1/13** lượt hardware mang tên người. Do kết quả chưa vượt V2, mục 06 vẫn dùng logistic regression V2. [Mã đánh giá](models_v2/benchmark_coffee_ml.py) · [Số liệu đủ 24 cấu hình](models_v2/coffee_ml_report.json)

#### Thử đạt mốc 75% khi giữ riêng ngày đo

Mốc được tính theo độ chính xác cân bằng, là trung bình của tỷ lệ phát hiện cà phê và tỷ lệ nhận đúng nhãn âm. Chỉ số này tính hai nhóm ngang nhau dù tập gồm 32 lượt cà phê và 109 lượt âm gồm đối chứng không khí và nhãn người quy ước. Accuracy thường của V2 là **106/141 (75,2%)**, còn độ chính xác cân bằng là **71,8%**. [Nghiên cứu về việc tách vòng chọn cấu hình và vòng chấm](https://pubmed.ncbi.nlm.nih.gov/16504092/)

| Phép thử | Độ chính xác cân bằng trên 141 lượt | Bắt đúng cà phê 07/11 | Báo có cà phê trên hardware mang tên người |
| --- | ---: | ---: | ---: |
| V2 hiện tại | **71,8%** | 1/8 | **1/13** |
| Logistic, chọn 36 cấu hình và 9 ngưỡng bằng kiểm định lồng theo ngày | 62,3% | 1/8 | 6/13 |
| Logistic học thêm hiệu giữa các cặp cà phê–tên người cùng ngày | 68,2% | 1/8 | 5/13 |
| CNN thời gian ba kênh, trung bình ba seed | 61,9% | **4/8** | 2/13 |
| Kết hợp Logistic và CNN với trọng số CNN 0,15 | 70,9% | 1/8 | **1/13** |

Điểm 72,6% của vòng chọn cấu hình Logistic tính trên dữ liệu dùng để chọn ngưỡng. Điểm 62,3% trong bảng đến từ vòng ngoài giữ riêng ngày, nên dùng để đánh giá quy trình chọn cấu hình. Tập 07/11 chỉ có mẫu cà phê ghi nhãn đủ điều kiện trong phép kiểm tra. Tập hardware chưa có mẫu cà phê ghi nhãn, nên số hardware chỉ là số lượt báo dương trên nhãn người quy ước.

CNN dùng 12 cửa sổ trung bình 10 giây của mỗi kênh exposure, chuẩn hóa theo baseline từng lượt. Hai lớp tích chập nhận dạng hình dạng biến thiên theo thời gian. CNN bắt thêm mẫu ở ngày 07/11, nhưng báo dương 49/109 lượt âm trong kiểm tra theo ngày. Kết hợp với Logistic giảm báo dương nhưng không giữ được mức phát hiện ngày 07/11. Mục 06 tiếp tục dùng V2. [Logistic kiểm định lồng](models_v2/coffee_logistic_tuned_report.json) · [Logistic học cặp](models_v2/coffee_pairs_report.json) · [CNN và phép kết hợp](models_v2/coffee_cnn_report.json)

</details>

<a id="ky-thuat-v3"></a>

<details>
<summary>RoboNose V3 với làm mịn nhẹ</summary>

V3 là hai lựa chọn thử nghiệm trên dashboard. **04 · Đối sánh** có **ResCNN64 V3 · Làm mịn nhẹ**. **06 · Phát hiện cà phê** có **Logistic V3 · Làm mịn nhẹ**. Có thể chạy lại cùng mẫu với V2 hoặc **Model mặc định** để so kết quả. Mục 03 tiếp tục dùng ResCNN64 gốc.

### Bộ lọc và dữ liệu

Thử hai bộ lọc đối xứng ngắn trên cùng các lượt. Bản đối chứng giữ nguyên chuỗi. Kiểm tra chất lượng trên raw trước khi lọc, giữ nguyên dữ liệu biên, và giữ nguyên giá trị tại nơi cửa sổ đi qua điểm lỗi hoặc khoảng trống thời gian. Các cửa sổ nằm trong một pha và một kênh. Thời gian và số dòng giữ nguyên. File raw được đọc, phần làm mịn diễn ra trong bộ nhớ.

| Cấu hình | Trọng số từ trái sang phải |
| --- | --- |
| `light3` | `[1, 6, 1] / 8` |
| `sg5_half` | Trung bình của giá trị gốc và Savitzky–Golay bậc hai, cửa sổ 5 điểm. Trọng số cuối `[-3, 12, 52, 12, -3] / 70`. |

[Phương pháp Savitzky–Golay gốc](https://doi.org/10.1021/ac60214a047) · [Mã bộ lọc](models_v3/smoothing.py)

### Đã huấn luyện gì?

- **Đối sánh người** dùng 93 lượt từ ngày 09–20/11/2026. V3 lọc nhẹ tensor exposure 6 × 120 sau khi trừ nền và chuẩn hóa. Sau đó huấn luyện lại bộ hiệu chỉnh baseline, giữ nguyên đầu vào 36 đặc trưng baseline, cấu hình huấn luyện và checkpoint CNN của V2. So các bộ lọc bằng cách giữ riêng từng ngày, chọn theo top 1 trung bình theo lớp và MRR. Dùng 13 lượt hardware từ 4 phiên để chấm khác phiên. [Báo cáo đối sánh](models_v3/identity_report.json)
- **Cà phê** dùng 141 lượt từ cùng khoảng ngày, gồm 32 lượt có nhãn cà phê, 16 đối chứng không khí và 93 lượt mang tên người dùng làm nhãn âm quy ước. V3 làm mịn riêng baseline và exposure trên ba kênh A1–A3, rồi tính lại trung vị nền và trích 15 đặc trưng. Scaler và Logistic Regression được fit lại ở từng fold. Sau khi chọn bộ lọc bằng balanced accuracy, fit lại trên 141 lượt. Tập 07/11 và hardware nằm ngoài khoảng ngày train. [Báo cáo cà phê](models_v3/coffee_report.json)

### Kết quả

| Phép đo | V2 | V3 dùng lọc 3 điểm |
| --- | ---: | ---: |
| Người, top 1 khác ngày trên archive | **50/76** | 47/76 |
| Người, top 1 khác phiên trên hardware | 8/13 | 8/13 |
| Người, MRR khác phiên trên hardware | 0,7333 | 0,7372 |
| Cà phê, balanced accuracy khác ngày | 71,8% | 71,8% |
| Cà phê, phát hiện đúng khác ngày | 21/32 | 21/32 |
| Cà phê, phát hiện đúng ngày 07/11 | 1/8 | 1/8 |
| Cà phê, báo dương trên hardware mang tên người | 1/13 | 1/13 |

Cả hai phép thử chọn `light3` trong các cấu hình có làm mịn. Với người, cấu hình này có top 1 trung bình theo lớp cao hơn Savitzky–Golay pha 50%. Với cà phê, hai bộ lọc bằng điểm nên chọn bộ lọc ngắn hơn. Kết quả chưa cho thấy làm mịn cải thiện top 1 người hoặc balanced accuracy cà phê. V3 được đưa lên giao diện dưới dạng tùy chọn riêng để thử cùng mẫu.

</details>

<a id="ky-thuat-v4"></a>

<details>
<summary>RoboNose V4 · Kết hợp V1, V2 và V3</summary>

V4 là hai mô hình thử nghiệm chạy trên dữ liệu đã thu. Thư mục này chứa code huấn luyện, artifact và báo cáo. ResCNN64 gốc và các artifact trong `models`, `models_v2` và `models_v3` được dùng lại theo từng nhánh. Checkpoint ResCNN64 được khóa khi huấn luyện.

### Kiến trúc

```mermaid
flowchart LR
    A["Lượt đo hợp lệ"] --> B["V1 · exposure chuẩn hóa → ResCNN64"]
    A --> C["V2 · hiệu chỉnh từ 36 đặc trưng baseline → ResCNN64"]
    A --> D["V3 · lọc 3 điểm → hiệu chỉnh đã học → ResCNN64"]
    B --> E["Embedding 64 chiều mỗi nhánh"]
    C --> E
    D --> E
    E --> F["Trung bình có trọng số của ba điểm cosine"]
```

**Đối sánh người.** V4 dùng cùng một CNN gốc cho ba nhánh. Nhánh V1 nhận exposure đi qua tiền xử lý chuẩn. Nhánh V2 thêm bộ hiệu chỉnh học từ toàn bộ 60 giây baseline, giữ hàm mất mát cross-entropy, phạt mức chỉnh và contrastive khác ngày. Nhánh V3 làm mịn exposure bằng bộ lọc `[1,6,1]/8` rồi áp dụng bộ hiệu chỉnh huấn luyện riêng cho dữ liệu làm mịn. Sau khi tạo từng embedding chuẩn L2, V4 kết hợp các điểm cosine. Trong code, nối ba vector sau khi nhân căn bậc hai trọng số cho phép tính cùng kết quả bằng một tích vô hướng trên vector 192 chiều.

**Phát hiện cà phê.** Mỗi nhánh học scaler và Logistic Regression từ đầu với `C = 0,1` và cân bằng lớp. Nhánh V1 dùng BME688 gas và A1. Nhánh V2 dùng A1–A3. Nhánh V3 dùng A1–A3 đã làm mịn riêng baseline và exposure. V4 còn thử một nhánh thêm đặc trưng đầu/cuối exposure và độ dao động nền trên A0–A3. Cấu hình được chọn kết hợp logit của ba nhánh chính với trọng số **0,10 / 0,45 / 0,45**. Logit tổng lớn hơn 0 cho kết quả có cà phê. Nhánh đặc trưng động học được giữ trong phép so sánh, với trọng số 0 ở cấu hình cuối.

Các nhánh dùng bộ lọc chất lượng của phiên bản trước và chỉ đọc raw. Những thử nghiệm đối chứng trước đây như Extra Trees, SVM, LDA, CNN cà phê và bù blank theo công thức vẫn được ghi trong báo cáo V2. Hai ensemble V4 tập trung kết hợp các đường xử lý chính. [Kỹ thuật V2](#ky-thuat-v2) · [Kỹ thuật V3](#ky-thuat-v3)

### Dữ liệu và cách chọn

Tập archive ngày **09–20/11/2026** dùng để huấn luyện và so các tổ hợp trọng số. Mỗi lần giữ riêng một ngày rồi fit lại các nhánh cần học bằng những ngày còn lại. Chọn tổ hợp người theo top 1 trung bình theo lớp, dùng MRR để phân xử. Chọn tổ hợp cà phê theo balanced accuracy, dùng điểm trên mẫu cà phê và không khí để phân xử.

Sau khi chọn trọng số, các nhánh được fit lại trên archive và chấm trên tập đối chiếu khác ngày hoặc phiên. Nguồn archive có **93 lượt, 9 nhãn** cho người và **141 lượt** cho cà phê, gồm 32 mẫu cà phê, 16 đối chứng không khí và 93 mẫu tên người làm nhãn âm quy ước. Các bảng archive phản ánh kết quả dùng để chọn trọng số tổ hợp. Những tập đối chiếu đã được dùng ở các thử nghiệm trước, nên mức thay đổi nhỏ cần được xác nhận trên phiên mới.

### Kết quả đối sánh người

| Bản | Top 1 khác ngày trên archive | Top 1 trung bình theo lớp trên archive | Top 1 khác phiên trên hardware | MRR hardware |
| --- | ---: | ---: | ---: | ---: |
| V1 · ResCNN64 | 48/76 | 60,70% | 7/13 | 0,6692 |
| V2 · Hiệu chỉnh baseline | 50/76 | 66,09% | **8/13** | 0,7333 |
| V3 · Làm mịn và hiệu chỉnh | 47/76 | 63,27% | **8/13** | **0,7372** |
| V4 · Kết hợp 60% V1, 20% V2, 20% V3 | **54/76** | **71,14%** | 7/13 | 0,6859 |

V4 đứng đầu ở vòng chọn cấu hình trên archive. Khi dùng cùng 13 lượt từ 4 phiên hardware và chỉ đối sánh khác phiên, V4 đúng 7 lượt, thấp hơn một lượt so với V2 và V3. [Số liệu từng tổ hợp và từng nhãn](models_v4/identity_report.json)

### Kết quả phát hiện cà phê

| Bản | Balanced accuracy khác ngày | Bắt đúng cà phê khác ngày | Bắt đúng ngày 07/11 | Báo dương trên 13 lượt hardware mang tên người |
| --- | ---: | ---: | ---: | ---: |
| Bộ kênh V1 được fit lại | 62,9% | 15/32 | 1/8 | 2/13 |
| V2 · Logistic ba kênh được fit lại | **71,8%** | **21/32** | 1/8 | 1/13 |
| V3 · Logistic làm mịn được fit lại | **71,8%** | **21/32** | 1/8 | 1/13 |
| V4 · Kết hợp 10% V1, 45% V2, 45% V3 | 69,8% | 20/32 | 1/8 | 1/13 |

Đối chứng chỉ dùng bộ kênh V1 và cùng tập train với các nhánh khác. Tập hardware gồm tên người quy ước nên cột cuối chỉ báo số lượt dương. Bản V4 chưa vượt Logistic V2 hoặc V3 trong lần thử này. [Số liệu và ma trận nhầm lẫn](models_v4/coffee_report.json)

</details>

## Phụ lục B — Lọc dữ liệu để huấn luyện lại

Tỷ lệ giữ phụ thuộc V3 và kho tham chiếu. Dùng manifest và provenance để truy lại UUID, lý do loại và hash. Khi huấn luyện lại, giữ riêng các ngày 1–4/12 theo giao thức test.

<a id="loc-du-lieu-v3"></a>

<details>
<summary>RoboNose — Lọc toàn bộ dữ liệu bằng V3</summary>

Dùng checkpoint `v3-smoothed-light3` để tính lại embedding của 79 lượt tham chiếu tháng 11. Có 2 lượt tham chiếu bị loại. Mỗi truy vấn dùng kho khác phiên và loại UUID/hash trùng. V3 lấy nhãn của ứng viên cosine gần nhất. Chỉ sao chép lượt có Top-1 đúng theo nhãn gốc. UUID và toàn bộ file trong lượt sao chép được kiểm SHA-256.

- Đã duyệt **273 thư mục lượt** trong toàn bộ cây `data/`, kể cả `data/hardware`. Bản hợp lệ trong `data/hardware` được ưu tiên khi trùng. Phạm vi quét là các thư mục lượt đã xuất trên đĩa.
- Giữ **62/118 lượt đã chấm**.
- Top-1 sai **56**. Thiếu nhãn trong kho tham chiếu **34**.
- Trùng dữ liệu **61**. Không đủ điều kiện chấm **60**.
- Số lượt giữ theo nhãn **Dương 14**, **Phúc 3**, **Tài 13**, **chau 8**, **son 10**, **tan 13**, **toan 1**.

Tập này ưu tiên các lượt V3 nhận đúng. Một phần dữ liệu tháng 11 từng được dùng trong quá trình phát triển model cũ, nên tỷ lệ giữ chỉ mô tả kết quả lọc.

[Manifest kết quả lọc](data_clean/manifest_loc.csv) · [Kho tham chiếu bị loại](data_clean/tham_chieu_khong_dung.csv) · [Hash nguồn và bản sao](data_clean/provenance.json)

</details>

<a id="loc-thu-v3"></a>

<details>
<summary>RoboNose — Lọc dữ liệu 1–4/12/2026 bằng V3</summary>

Dùng checkpoint `v3-smoothed-light3` để tính lại embedding của 79 lượt tham chiếu tháng 11. Có 2 lượt tham chiếu bị loại. V3 xếp hạng cosine và lấy nhãn của ứng viên gần nhất. Chỉ sao chép lượt có Top-1 đúng theo nhãn gốc. UUID và toàn bộ file trong lượt sao chép được kiểm SHA-256.

- Giữ **2/34 lượt đã chấm**.
- Top-1 sai **32**. Thiếu nhãn trong kho tham chiếu **10**.
- Loại trước khi chấm **6**. Số lượt giữ theo nhãn **Tài 1**, **chau 1**.

[Manifest kết quả lọc](runtime/loc_data_v3_01_04_pilot/manifest_loc.csv) · [Danh sách loại trước khi chấm](runtime/loc_data_v3_01_04_pilot/loai_tru.csv) · [Hash nguồn và bản sao](runtime/loc_data_v3_01_04_pilot/provenance.json)

### Checkpoint mới

[V5 clean pilot](runtime/loc_data_v3_01_04_pilot/v5_clean_pilot.pt) đã fit bộ hiệu chỉnh mean trên 2 lượt sao chép, với ResCNN64 đóng băng. Số lượt theo nhãn quá ít để đánh giá độc lập. Để kiểm chứng model mới cần phiên giữ riêng trước khi lọc. Tập lọc theo Top-1 ưu tiên lượt V3 đã nhận được.

</details>

<a id="khao-sat-07-11"></a>

## Phụ lục C — Khảo sát tiền xử lý và cà phê ngày 7/11

Các thử nghiệm dưới đây dùng batch thăm dò ngày 7/11. Quy trình lọc và gán nhãn lịch sử đi cùng từng bảng. Cấu hình hiện tại của từng model nằm ở đầu báo cáo.

[Đề xuất tiền xử lý](#de-xuat-tien-xu-ly-07-11) · [Ảnh raw](#bieu-do-raw-07-11) · [QC sau xử lý](#tien-xu-ly-07-11) · [Đồng dạng](#dong-dang-07-11) · [Đặc trưng cà phê](#dac-trung-ca-phe-07-11) · [Kiểm duyệt](#kiem-duyet-07-11) · [Kết quả test](#test-ca-phe-07-11)

<a id="de-xuat-tien-xu-ly-07-11"></a>

<details>
<summary>Đề xuất quy trình tiền xử lý dữ liệu cảm biến ngày 2026-11-07</summary>

> Trạng thái: **Đề xuất để duyệt trước khi triển khai**
> Phạm vi hiện tại: làm sạch, làm nhẵn, chuẩn hóa và kiểm soát chất lượng.
> Trích xuất đặc trưng sẽ thực hiện ở bước kế tiếp sau khi duyệt pipeline.

### 1. Kết quả khảo sát dữ liệu hiện tại

Bộ dữ liệu có **16 trial**, tất cả đều ở trạng thái `COMPLETE` và có đủ ba pha chính:

- `BASELINE`: 60 giây.
- `EXPOSURE`: 120 giây.
- `RECOVERY`: 60 giây.

Chất lượng trục thời gian tốt:

- Tần suất lấy mẫu: **1 Hz**.
- Trung vị khoảng cách giữa hai điểm: **1,000 giây**.
- Khoảng trống lớn nhất: khoảng **1,001 giây**.
- Không có dòng thiếu một trong 8 tín hiệu chính.
- Không cần nội suy để sửa gap trong bộ dữ liệu hiện tại.

Các kênh được sử dụng:

| Kênh | Cảm biến | Cột xử lý chính |
|---|---|---|
| A0 | TGS2602 | `tgs2602_voltage_v` |
| A1 | MQ3-1 | `mq3_1_voltage_v` |
| A2 | MQ135-2 | `mq135_2_voltage_v` |
| A3 | MQ3-2 | `mq3_2_voltage_v` |
| I²C | BME688 gas | `gas_resistance_ohm` |
| I²C | BME688 môi trường | `temperature_c`, `humidity_pct`, `pressure_hpa` |

Các cột `*_adc_count` và `*_voltage_v` biểu diễn cùng một tín hiệu analog theo quan hệ tuyến tính. Pipeline chỉ dùng **điện áp** để tránh đặc trưng trùng lặp; ADC thô vẫn được giữ nguyên để truy vết.

### 2. Đặc điểm nhiễu và baseline

Độ nhiễu baseline được đánh giá bằng robust CV dựa trên median và MAD:

| Tín hiệu | Robust CV trung vị | Robust CV lớn nhất | Độ dốc baseline lớn nhất |
|---|---:|---:|---:|
| TGS2602 | 0,206% | 0,799% | 2,231%/phút |
| MQ3-1 | 0,080% | 0,303% | 0,813%/phút |
| MQ135-2 | 0,099% | 0,099% | 0,158%/phút |
| MQ3-2 | 0,195% | 0,776% | 1,897%/phút |
| BME688 gas | 0,248% | 0,386% | 0,703%/phút |

Nhận xét:

- MQ135-2 có baseline ổn định nhất.
- TGS2602 và MQ3-2 có drift baseline lớn hơn, cần giữ chỉ số slope làm QC.
- Spike mạnh không phổ biến; chỉ phát hiện một số ít điểm bất thường trên MQ3-2.
- Thời gian `WAIT_EXPOSURE` thay đổi từ khoảng 16 đến 150 giây. Đây là yếu tố gây drift quan trọng hơn sai lệch tần suất lấy mẫu.

### 3. Thử nghiệm bộ lọc

Các bộ lọc được thử trực tiếp trên ba pha `BASELINE`, `EXPOSURE`, `RECOVERY` của năm tín hiệu khí.

| Bộ lọc | Giảm độ gồ ghề trung vị | Thay đổi dải 5–95% | Nhận xét |
|---|---:|---:|---|
| Savitzky–Golay 5 giây, bậc 2 | 57,1% | -3,35% | Rất bảo thủ nhưng còn khá gồ ghề |
| Savitzky–Golay 7 giây, bậc 2 | 76,2% | -4,41% | Cân bằng tốt |
| Savitzky–Golay 11 giây, bậc 2 | 86,8% | -7,60% | Bắt đầu làm bẹt đáp ứng |
| Savitzky–Golay 15 giây, bậc 2 | 91,9% | -9,49% | Quá mạnh cho đặc trưng động |
| Moving average 5 giây | 80,0% | -8,28% | Làm bẹt đỉnh nhiều hơn Savitzky–Golay |
| Hampel 7 giây + Savitzky–Golay 7 giây | 76,2% | -4,56% | **Phương án đề xuất** |

Savitzky–Golay 7 giây giữ trung bình tín hiệu gần như nguyên vẹn; thay đổi trung bình ở phân vị 95 nhỏ hơn khoảng 0,02% khi có bước Hampel.

### 4. Quy trình tiền xử lý đề xuất

#### Bước 1 — Bảo toàn dữ liệu gốc

- Không sửa `raw.csv`, metadata hoặc summary gốc.
- Mọi kết quả được ghi vào thư mục mới `PREPROCESSED/`.
- Mỗi bản ghi đầu ra giữ `trial_id`, `session_id`, `timestamp`, `mono_s`, `phase` và `segment_id` để truy vết.

#### Bước 2 — Chọn trial và pha hợp lệ

- Tập phân tích chính chỉ nhận trial `COMPLETE`.
- Chỉ dùng `BASELINE`, `EXPOSURE`, `RECOVERY` để tạo chuỗi chuẩn và đặc trưng.
- Các pha `WAIT_*` được giữ trong bản sao đầy đủ để kiểm tra vận hành nhưng không đưa vào đặc trưng mùi.
- Không nối dữ liệu qua ranh giới pha.

#### Bước 3 — Quality gate trước khi lọc

Một điểm chỉ hợp lệ khi:

- Giá trị số hữu hạn.
- Cảm biến analog có `*_status = OK`, `*_fresh = True`, `*_valid = True`.
- BME688 có `bme688_status = OK`, `bme688_fresh = True`, `bme688_valid = True`.
- Với điện trở khí BME688: `new_data`, `gas_valid`, `heater_stable` đều đúng.

Một pha được chấp nhận khi:

- Coverage tối thiểu **95%**.
- Gap lớn nhất không quá **3 giây**.
- Tỷ lệ điểm không hợp lệ không quá **5%**.

Nếu gap từ 1–3 giây xuất hiện trong dữ liệu tương lai, chỉ nội suy tuyến tính **bên trong cùng pha**. Gap lớn hơn 3 giây không nội suy và trial bị gắn cờ QC.

#### Bước 4 — Xử lý spike bằng Hampel

Áp dụng riêng trong từng pha cho năm tín hiệu khí:

- Cửa sổ: **7 điểm = 7 giây**.
- Ngưỡng: **3,5 × MAD chuẩn hóa**.
- Điểm spike được thay bằng median cục bộ.
- Lưu thêm cột `*_outlier_flag` để biết điểm nào đã bị thay.

Không winsorize toàn trial và không cắt theo min/max toàn bộ dataset vì có thể xóa đáp ứng mùi thật.

#### Bước 5 — Làm nhẵn

**Kênh khí A0–A3 và BME688 gas:**

- Savitzky–Golay.
- Cửa sổ 7 điểm.
- Đa thức bậc 2.
- Thực hiện riêng cho từng pha.

**Nhiệt độ, độ ẩm, áp suất:**

- Savitzky–Golay 11 điểm, bậc 2.
- Các kênh này thay đổi chậm và chủ yếu dùng làm biến môi trường.

Giữ đồng thời cả `*_raw`, `*_despiked` và `*_smooth`; không ghi đè giá trị gốc.

#### Bước 6 — Chuẩn hóa theo baseline

Với năm tín hiệu khí, dùng median của **baseline đã despike nhưng chưa làm nhẵn**:

```text
response_pct(t) = 100 × (smooth(t) - baseline_median) / |baseline_median|
```

Lý do dùng median baseline trước smoothing:

- Chống spike tốt.
- Không để bộ lọc làm thay đổi mốc chuẩn.
- Dễ tái lập và tương thích pipeline trước đây.

Với biến môi trường:

- Nhiệt độ: dùng `temperature_delta_c`.
- Độ ẩm: dùng `humidity_delta_pct_point`.
- Áp suất: dùng `pressure_delta_hpa`.

Không đổi các biến môi trường sang phần trăm vì đơn vị chênh lệch tuyệt đối dễ diễn giải hơn.

#### Bước 7 — Chuẩn hóa chiều dài pha

Sau QC và smoothing, tạo chuỗi chuẩn:

- Baseline: 60 điểm.
- Exposure: 120 điểm.
- Recovery: 60 điểm.

Dữ liệu hiện tại đã đúng 1 Hz và đúng chiều dài nên không cần thay đổi. Hàm resample chỉ đóng vai trò dự phòng cho dữ liệu tương lai và phải nội suy riêng trong từng pha.

#### Bước 8 — QC cấp trial sau tiền xử lý

Mỗi trial có một dòng trong `quality_report.csv`, gồm:

- Coverage và invalid fraction theo cảm biến, theo pha.
- Gap lớn nhất.
- Số điểm Hampel đã thay.
- Median, MAD, robust CV và slope của baseline.
- Mức thay đổi peak, dải 5–95%, mean và AUC trước/sau smoothing.
- Cờ `PASS`, `REVIEW` hoặc `REJECT`.

Ngưỡng đề xuất:

| Chỉ số | PASS | REVIEW | REJECT |
|---|---:|---:|---:|
| Coverage mỗi pha | ≥95% | 90–95% | <90% |
| Gap lớn nhất | ≤2 s | 2–3 s | >3 s |
| Baseline robust CV | ≤1% | 1–2% | >2% |
| Baseline drift | ≤2%/phút | 2–5%/phút | >5%/phút |
| Điểm Hampel bị thay | ≤2% | 2–5% | >5% |

### 5. Tiêu chí duyệt bộ lọc

Pipeline chỉ được chấp nhận nếu thỏa đồng thời:

1. Giảm độ gồ ghề trung vị ít nhất **60%**.
2. Thay đổi mean của mỗi pha dưới **1%**.
3. Thay đổi dải 5–95% trung vị dưới **5%**.
4. Thay đổi AUC exposure dưới **3%**.
5. Sai lệch thời điểm peak không quá **2 giây**.
6. Không lọc xuyên ranh giới pha.
7. Độ lặp lại trong cùng nhóm (`Tai`, `CF`, `Tai+CF`) không xấu hơn dữ liệu thô.

Tiêu chí 3 hiện ở sát ngưỡng với Hampel + Savitzky–Golay 7 giây, vì vậy khi triển khai cần xuất bảng kiểm tra riêng theo từng cảm biến, không chỉ báo cáo trung vị chung.

### 6. Đầu ra dự kiến khi triển khai

```text
data/2026-11-07/PREPROCESSED/
├── trials/
│   └── <trial_name>/
│       ├── preprocessed.csv
│       ├── quality.json
│       └── raw_vs_smooth.svg
├── canonical_signals.csv
├── quality_report.csv
├── preprocessing_manifest.json
└── BAO_CAO_TIEN_XU_LY.md
```

`preprocessed.csv` chứa:

- Metadata và pha gốc.
- Tín hiệu raw.
- Cờ hợp lệ và cờ outlier.
- Tín hiệu despiked.
- Tín hiệu smooth.
- Tín hiệu chuẩn hóa baseline.

### 7. Định hướng trích xuất đặc trưng ở bước sau

Sau khi pipeline tiền xử lý được duyệt, mỗi cảm biến khí dự kiến có các nhóm đặc trưng:

- **Mức đáp ứng:** mean, median, early/middle/late mean của exposure.
- **Biên độ:** min, max, q10, q90, peak absolute response.
- **Động học:** slope đầu exposure, slope toàn exposure, thời gian đến peak.
- **Tích phân:** AUC exposure và AUC recovery.
- **Hồi phục:** recovery đầu/cuối, tỷ lệ hồi phục về baseline.
- **Ổn định nền:** baseline MAD, robust CV và slope.
- **Môi trường:** baseline và delta của nhiệt độ, độ ẩm, áp suất.

Không đưa đồng thời ADC và điện áp vào feature vector vì chúng trùng thông tin. Feature selection và mọi lựa chọn tham số phải thực hiện bên trong train fold để tránh rò rỉ dữ liệu.

### 8. Phương án khuyến nghị

Chọn **Hampel 7 giây, ngưỡng 3,5 MAD + Savitzky–Golay 7 giây bậc 2**, áp dụng riêng từng pha cho năm tín hiệu khí. Đây là phương án cân bằng nhất trên dữ liệu 11-07: giảm nhiễu rõ nhưng chưa làm bẹt đáp ứng quá mức.

Nếu cần ưu tiên bảo toàn đỉnh hơn độ mượt, phương án dự phòng là Savitzky–Golay 5 giây. Không khuyến nghị cửa sổ 11–15 giây cho các đặc trưng động.

</details>

<a id="bieu-do-raw-07-11"></a>

<details>
<summary>Báo cáo biểu đồ dữ liệu ngày 2026-11-07</summary>

> Báo cáo được tạo lại trực tiếp từ toàn bộ `raw.csv` trong thư mục này.

### 1. Cảm biến và kênh dữ liệu

| Kênh | Cảm biến | Cột dùng để vẽ |
|---|---|---|
| A0 | **TGS2602** | `tgs2602_voltage_v` |
| A1 | **MQ3-1** | `mq3_1_voltage_v` |
| A2 | **MQ135-2** | `mq135_2_voltage_v` |
| A3 | **MQ3-2** | `mq3_2_voltage_v` |
| I²C | **BME688 gas** | `gas_resistance_ohm` |
| I²C | **BME688 nhiệt độ** | `temperature_c` |
| I²C | **BME688 độ ẩm** | `humidity_pct` |
| I²C | **BME688 áp suất** | `pressure_hpa` |

Mỗi ảnh có 8 ô riêng, một ô cho mỗi tín hiệu. Các đường không bị vẽ chồng lên nhau.

### 2. Biểu đồ từng lần đo

#### 2.1. Tai — 01:01:56 — COMPLETE

[Toàn bộ cảm biến lần đo 1](data/2026-11-07/BIEU_DO/trials/01_Tai_010156_2026-11-07_dc9ba10c1b9d.svg)

- Thư mục: `Tai_010156_2026-11-07_dc9ba10c1b9d`.
- Số điểm: **431**.

#### 2.2. Tai — 01:12:54 — COMPLETE

[Toàn bộ cảm biến lần đo 2](data/2026-11-07/BIEU_DO/trials/02_Tai_011253_2026-11-07_02bdd2ffe1f8.svg)

- Thư mục: `Tai_011253_2026-11-07_02bdd2ffe1f8`.
- Số điểm: **422**.

#### 2.3. Tai — 08:57:35 — COMPLETE

[Toàn bộ cảm biến lần đo 3](data/2026-11-07/BIEU_DO/trials/03_Tai_085734_2026-11-07_ee56cde0b0cd.svg)

- Thư mục: `Tai_085734_2026-11-07_ee56cde0b0cd`.
- Số điểm: **335**.

#### 2.4. aDuong — 09:03:59 — COMPLETE

[Toàn bộ cảm biến lần đo 4](data/2026-11-07/BIEU_DO/trials/04_aDuong_090359_2026-11-07_5a6a71cac7f3.svg)

- Thư mục: `aDuong_090359_2026-11-07_5a6a71cac7f3`.
- Số điểm: **335**.

#### 2.5. aDuong — 09:10:23 — COMPLETE

[Toàn bộ cảm biến lần đo 5](data/2026-11-07/BIEU_DO/trials/05_aDuong_091022_2026-11-07_3597e89acd3c.svg)

- Thư mục: `aDuong_091022_2026-11-07_3597e89acd3c`.
- Số điểm: **833**.

#### 2.6. Tai — 09:27:51 — COMPLETE

[Toàn bộ cảm biến lần đo 6](data/2026-11-07/BIEU_DO/trials/06_Tai_092750_2026-11-07_9424e67ee9a1.svg)

- Thư mục: `Tai_092750_2026-11-07_9424e67ee9a1`.
- Số điểm: **349**.

#### 2.7. CF — 09:38:07 — COMPLETE

[Toàn bộ cảm biến lần đo 7](data/2026-11-07/BIEU_DO/trials/07_CF_093806_2026-11-07_aa150e053fe1.svg)

- Thư mục: `CF_093806_2026-11-07_aa150e053fe1`.
- Số điểm: **459**.

#### 2.8. Tai&CF — 09:48:34 — COMPLETE

[Toàn bộ cảm biến lần đo 8](data/2026-11-07/BIEU_DO/trials/08_Tai_CF_094833_2026-11-07_aeba65a8ea56.svg)

- Thư mục: `Tai_CF_094833_2026-11-07_aeba65a8ea56`.
- Số điểm: **364**.

#### 2.9. KhongkhiCuaPhongCoMuiCaPheLanRaNheNhe — 09:56:56 — COMPLETE

[Toàn bộ cảm biến lần đo 9](data/2026-11-07/BIEU_DO/trials/09_KhongkhiCuaPhongCoMuiCaPheLanRaN_095656_2026-11-07_a730e8b79cda.svg)

- Thư mục: `KhongkhiCuaPhongCoMuiCaPheLanRaN_095656_2026-11-07_a730e8b79cda`.
- Số điểm: **358**.

#### 2.10. Tai&CF — 10:05:36 — COMPLETE

[Toàn bộ cảm biến lần đo 10](data/2026-11-07/BIEU_DO/trials/10_Tai_CF_100536_2026-11-07_0500f3210624.svg)

- Thư mục: `Tai_CF_100536_2026-11-07_0500f3210624`.
- Số điểm: **502**.

#### 2.11. TaivsCF — 10:16:07 — COMPLETE

[Toàn bộ cảm biến lần đo 11](data/2026-11-07/BIEU_DO/trials/11_Tai_CF_101607_2026-11-07_23ca2bb54ba6.svg)

- Thư mục: `Tai_CF_101607_2026-11-07_23ca2bb54ba6`.
- Số điểm: **385**.

#### 2.12. Tai_CF — 10:24:09 — COMPLETE

[Toàn bộ cảm biến lần đo 12](data/2026-11-07/BIEU_DO/trials/12_Tai_CF_102409_2026-11-07_104fd3f08eea.svg)

- Thư mục: `Tai_CF_102409_2026-11-07_104fd3f08eea`.
- Số điểm: **451**.

#### 2.13. CF — 10:38:13 — COMPLETE

[Toàn bộ cảm biến lần đo 13](data/2026-11-07/BIEU_DO/trials/13_CF_103812_2026-11-07_2ab3b414e11c.svg)

- Thư mục: `CF_103812_2026-11-07_2ab3b414e11c`.
- Số điểm: **613**.

#### 2.14. CF — 10:51:23 — COMPLETE

[Toàn bộ cảm biến lần đo 14](data/2026-11-07/BIEU_DO/trials/14_CF_105122_2026-11-07_8240f075b39f.svg)

- Thư mục: `CF_105122_2026-11-07_8240f075b39f`.
- Số điểm: **466**.

#### 2.15. CF — 11:00:57 — COMPLETE

[Toàn bộ cảm biến lần đo 15](data/2026-11-07/BIEU_DO/trials/15_CF_110056_2026-11-07_b7d8323eaa8f.svg)

- Thư mục: `CF_110056_2026-11-07_b7d8323eaa8f`.
- Số điểm: **518**.

#### 2.16. CF — 11:11:52 — COMPLETE

[Toàn bộ cảm biến lần đo 16](data/2026-11-07/BIEU_DO/trials/16_CF_111151_2026-11-07_7ab1c386561c.svg)

- Thư mục: `CF_111151_2026-11-07_7ab1c386561c`.
- Số điểm: **361**.

### 3. Biểu đồ toàn bộ session

Các hình dưới đây bao phủ toàn bộ luồng session, bao gồm cả các đoạn không được xuất thành trial riêng.

#### 3.1. Phien_001638_2026-11-07_ee60362480c1

[Toàn bộ cảm biến session 1](data/2026-11-07/BIEU_DO/sessions/01_Phien_001638_2026-11-07_ee60362480c1.svg)

- Số điểm: **0**.

#### 3.2. Phien_004432_2026-11-07_da1d078c7af9

[Toàn bộ cảm biến session 2](data/2026-11-07/BIEU_DO/sessions/02_Phien_004432_2026-11-07_da1d078c7af9.svg)

- Số điểm: **2125**.

#### 3.3. Phien_083501_2026-11-07_a06493186d65

[Toàn bộ cảm biến session 3](data/2026-11-07/BIEU_DO/sessions/03_Phien_083501_2026-11-07_a06493186d65.svg)

- Số điểm: **9771**.

### 4. Lưu ý khi phân tích

- `raw ADC count` và điện áp là hai cách biểu diễn tuyến tính của cùng tín hiệu analog; báo cáo dùng điện áp để tránh lặp biểu đồ.
- Trial `ERROR` hoặc `ABORTED` vẫn được hiển thị nhưng không nên đưa thẳng vào tập huấn luyện.
- Trial không có exposure chỉ phản ánh nền, không thể dùng để tính đáp ứng mẫu.
- Biểu đồ session có thể chứa nhiều trial và các khoảng chờ, vì vậy không dùng thay cho biểu đồ từng lần đo khi so sánh mẫu.

</details>

<a id="tien-xu-ly-07-11"></a>

<details>
<summary>Báo cáo tiền xử lý dữ liệu 2026-11-07</summary>

> Đường xám: dữ liệu raw. Đường màu: Hampel + Savitzky–Golay. Chấm vàng: điểm bị Hampel thay thế.

### 1. Cấu hình

- Tín hiệu khí: Hampel 7 giây, 3,5 MAD; Savitzky–Golay 7 giây, bậc 2.
- Môi trường: Savitzky–Golay 11 giây, bậc 2.
- Lọc riêng từng pha; không dùng các pha `WAIT_*`.
- Chuẩn hóa khí theo median baseline; môi trường dùng chênh lệch tuyệt đối.

### 2. Kết quả QC

- Trial: **16**; PASS: **6**; REVIEW: **10**; REJECT: **0**.
- Giảm độ gồ ghề trung vị: **78.57%**.
- Thay đổi dải 5–95% trung vị: **-3.91%**.
- Thay đổi AUC exposure trung vị: **0.000%**.
- Số kênh REVIEW theo cảm biến: **A0 — TGS2602: 1**, **BME688 gas: 10**.
- `REVIEW` không đồng nghĩa dữ liệu hỏng; đây là cờ yêu cầu xem lại biểu đồ, chủ yếu khi tỷ lệ điểm Hampel vượt 2% hoặc baseline drift vượt 2%/phút.

| Trial | Tên | QC | Outlier | CV baseline lớn nhất | Drift lớn nhất |
|---|---|---|---:|---:|---:|
| `Tai_010156_2026-11-07_dc9ba10c1b9d` | Tai | **REVIEW** | 7 | 0.293% | 0.768%/phút |
| `Tai_011253_2026-11-07_02bdd2ffe1f8` | Tai | **PASS** | 3 | 0.799% | 1.916%/phút |
| `Tai_085734_2026-11-07_ee56cde0b0cd` | Tai | **REVIEW** | 5 | 0.407% | 1.116%/phút |
| `aDuong_090359_2026-11-07_5a6a71cac7f3` | aDuong | **REVIEW** | 6 | 0.476% | 1.505%/phút |
| `aDuong_091022_2026-11-07_3597e89acd3c` | aDuong | **REVIEW** | 5 | 0.484% | 1.595%/phút |
| `Tai_092750_2026-11-07_9424e67ee9a1` | Tai | **PASS** | 4 | 0.538% | 1.269%/phút |
| `CF_093806_2026-11-07_aa150e053fe1` | CF | **PASS** | 4 | 0.200% | 0.878%/phút |
| `Tai_CF_094833_2026-11-07_aeba65a8ea56` | Tai&CF | **REVIEW** | 5 | 0.284% | 0.466%/phút |
| `KhongkhiCuaPhongCoMuiCaPheLanRaN_095656_2026-11-07_a730e8b79cda` | KhongkhiCuaPhongCoMuiCaPheLanRaNheNhe | **REVIEW** | 5 | 0.590% | 2.231%/phút |
| `Tai_CF_100536_2026-11-07_0500f3210624` | Tai&CF | **PASS** | 4 | 0.261% | 0.552%/phút |
| `Tai_CF_101607_2026-11-07_23ca2bb54ba6` | TaivsCF | **REVIEW** | 6 | 0.259% | 0.875%/phút |
| `Tai_CF_102409_2026-11-07_104fd3f08eea` | Tai_CF | **REVIEW** | 6 | 0.387% | 0.516%/phút |
| `CF_103812_2026-11-07_2ab3b414e11c` | CF | **PASS** | 2 | 0.191% | 0.255%/phút |
| `CF_105122_2026-11-07_8240f075b39f` | CF | **REVIEW** | 5 | 0.188% | 0.405%/phút |
| `CF_110056_2026-11-07_b7d8323eaa8f` | CF | **PASS** | 3 | 0.465% | 1.408%/phút |
| `CF_111151_2026-11-07_7ab1c386561c` | CF | **REVIEW** | 5 | 0.380% | 1.525%/phút |

### 3. Biểu đồ raw và smooth

#### 3.1. Tai — 01:01:56 — REVIEW

[Raw và smooth của Tai](data/2026-11-07/PREPROCESSED/charts/01_Tai_010156_2026-11-07_dc9ba10c1b9d.svg)

#### 3.2. Tai — 01:12:54 — PASS

[Raw và smooth của Tai](data/2026-11-07/PREPROCESSED/charts/02_Tai_011253_2026-11-07_02bdd2ffe1f8.svg)

#### 3.3. Tai — 08:57:35 — REVIEW

[Raw và smooth của Tai](data/2026-11-07/PREPROCESSED/charts/03_Tai_085734_2026-11-07_ee56cde0b0cd.svg)

#### 3.4. aDuong — 09:03:59 — REVIEW

[Raw và smooth của aDuong](data/2026-11-07/PREPROCESSED/charts/04_aDuong_090359_2026-11-07_5a6a71cac7f3.svg)

#### 3.5. aDuong — 09:10:23 — REVIEW

[Raw và smooth của aDuong](data/2026-11-07/PREPROCESSED/charts/05_aDuong_091022_2026-11-07_3597e89acd3c.svg)

#### 3.6. Tai — 09:27:51 — PASS

[Raw và smooth của Tai](data/2026-11-07/PREPROCESSED/charts/06_Tai_092750_2026-11-07_9424e67ee9a1.svg)

#### 3.7. CF — 09:38:07 — PASS

[Raw và smooth của CF](data/2026-11-07/PREPROCESSED/charts/07_CF_093806_2026-11-07_aa150e053fe1.svg)

#### 3.8. Tai&CF — 09:48:34 — REVIEW

[Raw và smooth của Tai&CF](data/2026-11-07/PREPROCESSED/charts/08_Tai_CF_094833_2026-11-07_aeba65a8ea56.svg)

#### 3.9. KhongkhiCuaPhongCoMuiCaPheLanRaNheNhe — 09:56:56 — REVIEW

[Raw và smooth của KhongkhiCuaPhongCoMuiCaPheLanRaNheNhe](data/2026-11-07/PREPROCESSED/charts/09_KhongkhiCuaPhongCoMuiCaPheLanRaN_095656_2026-11-07_a730e8b79cda.svg)

#### 3.10. Tai&CF — 10:05:36 — PASS

[Raw và smooth của Tai&CF](data/2026-11-07/PREPROCESSED/charts/10_Tai_CF_100536_2026-11-07_0500f3210624.svg)

#### 3.11. TaivsCF — 10:16:07 — REVIEW

[Raw và smooth của TaivsCF](data/2026-11-07/PREPROCESSED/charts/11_Tai_CF_101607_2026-11-07_23ca2bb54ba6.svg)

#### 3.12. Tai_CF — 10:24:09 — REVIEW

[Raw và smooth của Tai_CF](data/2026-11-07/PREPROCESSED/charts/12_Tai_CF_102409_2026-11-07_104fd3f08eea.svg)

#### 3.13. CF — 10:38:13 — PASS

[Raw và smooth của CF](data/2026-11-07/PREPROCESSED/charts/13_CF_103812_2026-11-07_2ab3b414e11c.svg)

#### 3.14. CF — 10:51:23 — REVIEW

[Raw và smooth của CF](data/2026-11-07/PREPROCESSED/charts/14_CF_105122_2026-11-07_8240f075b39f.svg)

#### 3.15. CF — 11:00:57 — PASS

[Raw và smooth của CF](data/2026-11-07/PREPROCESSED/charts/15_CF_110056_2026-11-07_b7d8323eaa8f.svg)

#### 3.16. CF — 11:11:52 — REVIEW

[Raw và smooth của CF](data/2026-11-07/PREPROCESSED/charts/16_CF_111151_2026-11-07_7ab1c386561c.svg)

### 4. Tệp đầu ra

- `quality_report.csv`: QC chi tiết theo trial và cảm biến.
- `canonical_signals.csv`: chuỗi đã chuẩn hóa, chỉ gồm baseline/exposure/recovery.
- `preprocessing_manifest.json`: cấu hình tái lập pipeline.
- `trials/<trial>/preprocessed.csv`: raw, despiked, smooth và normalized.

</details>

<a id="dong-dang-07-11"></a>

<details>
<summary>Phân tích độ đồng dạng theo nhãn</summary>

> Nhãn dùng trong báo cáo: `Tai`, `Duong`, `Tai_CF`, `CF`. Mẫu không khí phòng được loại khỏi bài toán phân loại.

### 1. Phương pháp

- Dùng chuỗi đã tiền xử lý và chuẩn hóa baseline.
- Chỉ dùng `EXPOSURE + RECOVERY` của 5 cảm biến khí.
- Tính cosine riêng từng cảm biến rồi lấy trung bình, do đó mỗi cảm biến có trọng số ngang nhau.
- Kiểm tra phân loại bằng leave-one-trial-out với centroid của từng nhãn.

### 2. Ma trận đồng dạng

[Ma trận đồng dạng](data/2026-11-07/PREPROCESSED/SIMILARITY/similarity_heatmap.svg)

### 3. Độ đồng dạng trong từng nhãn

| Nhãn | Số mẫu | Median | Nhỏ nhất | Lớn nhất | Cặp giống nhất |
|---|---:|---:|---:|---:|---|
| Tai | 4 | 0.205 | -0.132 | 0.490 | `Tai_011253_2026-11-07_02bdd2ffe1f8` ↔ `Tai_085734_2026-11-07_ee56cde0b0cd` (0.490) |
| Duong | 2 | 0.398 | 0.398 | 0.398 | `aDuong_090359_2026-11-07_5a6a71cac7f3` ↔ `aDuong_091022_2026-11-07_3597e89acd3c` (0.398) |
| Tai_CF | 4 | 0.874 | 0.779 | 0.924 | `Tai_CF_094833_2026-11-07_aeba65a8ea56` ↔ `Tai_CF_101607_2026-11-07_23ca2bb54ba6` (0.924) |
| CF | 5 | 0.913 | 0.836 | 0.960 | `CF_103812_2026-11-07_2ab3b414e11c` ↔ `CF_111151_2026-11-07_7ab1c386561c` (0.960) |

#### Kết luận đồng dạng

- **CF đồng dạng rất cao:** các cặp cùng nhãn nằm trong khoảng 0,836–0,960.
- **Tai_CF đồng dạng cao:** khoảng 0,779–0,924.
- **Duong chưa ổn định:** hai lần đo chỉ đạt 0,398.
- **Tai biến thiên mạnh nhất:** median 0,205; có cặp còn ngược hướng nhẹ.

### 4. Đường trung bình theo nhãn

[Đường trung bình theo nhãn](data/2026-11-07/PREPROCESSED/SIMILARITY/label_centroids.svg)

### 5. Các cặp khác nhãn nhưng giống nhau

| Mẫu 1 | Nhãn | Mẫu 2 | Nhãn | Cosine |
|---|---|---|---|---:|
| `Tai_CF_102409_2026-11-07_104fd3f08eea` | Tai_CF | `CF_103812_2026-11-07_2ab3b414e11c` | CF | 0.907 |
| `Tai_CF_102409_2026-11-07_104fd3f08eea` | Tai_CF | `CF_105122_2026-11-07_8240f075b39f` | CF | 0.906 |
| `Tai_CF_102409_2026-11-07_104fd3f08eea` | Tai_CF | `CF_111151_2026-11-07_7ab1c386561c` | CF | 0.898 |
| `Tai_CF_101607_2026-11-07_23ca2bb54ba6` | Tai_CF | `CF_105122_2026-11-07_8240f075b39f` | CF | 0.886 |
| `Tai_CF_101607_2026-11-07_23ca2bb54ba6` | Tai_CF | `CF_103812_2026-11-07_2ab3b414e11c` | CF | 0.883 |
| `Tai_CF_094833_2026-11-07_aeba65a8ea56` | Tai_CF | `CF_105122_2026-11-07_8240f075b39f` | CF | 0.882 |
| `Tai_CF_102409_2026-11-07_104fd3f08eea` | Tai_CF | `CF_093806_2026-11-07_aa150e053fe1` | CF | 0.881 |
| `Tai_CF_101607_2026-11-07_23ca2bb54ba6` | Tai_CF | `CF_111151_2026-11-07_7ab1c386561c` | CF | 0.878 |

### 6. Phân loại thăm dò

Độ chính xác leave-one-trial-out: **11/15 = 73.3%**.

[Ma trận phân loại](data/2026-11-07/PREPROCESSED/SIMILARITY/loocv_confusion.svg)

| Nhãn | Đúng | Tổng | Recall |
|---|---:|---:|---:|
| Tai | 2 | 4 | 50.0% |
| Duong | 0 | 2 | 0.0% |
| Tai_CF | 4 | 4 | 100.0% |
| CF | 5 | 5 | 100.0% |

#### Diễn giải

- `CF` và `Tai_CF` được nhận đúng toàn bộ trong kiểm tra thăm dò.
- `Tai` và `Duong` chồng lấn mạnh; không nên xem hai nhóm này đã tách được.
- Kết quả hiện tại chỉ mang tính khám phá vì số mẫu ít, đặc biệt `Duong` chỉ có hai lần đo, và leave-one-trial-out có thể hưởng lợi từ batch/session giống nhau.

### 7. Tệp kết quả

- `pairwise_similarity.csv`: độ giống của mọi cặp và từng cảm biến.
- `loocv_predictions.csv`: nhãn dự đoán và score từng lớp.
- `similarity_heatmap.svg`: ma trận đồng dạng.
- `label_centroids.svg`: đường trung bình theo nhãn.
- `loocv_confusion.svg`: ma trận nhầm lẫn.

</details>

<a id="dac-trung-ca-phe-07-11"></a>

<details>
<summary>Đánh giá đặc trưng phát hiện có cà phê</summary>

### 1. Kết luận ngắn

**Có thể trích được fingerprint ứng viên rất rõ trên dữ liệu ngày 2026-11-07, nhưng chưa thể khẳng định đó là fingerprint cà phê tổng quát.**

Ba hướng tín hiệu nhất quán nhất:

1. MQ3-1 tăng trong nửa sau exposure.
2. MQ3-2 cao hơn rõ so với nhóm không cà phê.
3. Điện trở khí BME688 giảm trong exposure và còn thấp ở cuối recovery.

Các dấu hiệu này tách lớp cả trên raw và smooth, nên không phải sản phẩm của bộ lọc.

### 2. Hai bài toán được kiểm tra

- **Cà phê trên người:** `Tai_CF` là dương; `Tai + Duong` là âm. CF riêng không tham gia.
- **Bất kỳ mẫu có cà phê:** `Tai_CF + CF` là dương; `Tai + Duong` là âm.
- Mẫu không khí phòng bị loại vì đã ghi rõ có mùi cà phê lan trong phòng.

### 3. Đặc trưng không chồng lấn — cà phê trên người

| Feature | Điều kiện ứng viên | Âm min–max | Dương min–max |
|---|---|---:|---:|
| `gas_resistance_ohm__mid30` | `< -0.829` | -0.725–0.919 | -2.775–-0.933 |
| `gas_resistance_ohm__q10` | `< -1.269` | -1.179–0.385 | -3.106–-1.360 |
| `gas_resistance_ohm__mean` | `< -0.766` | -0.705–0.748 | -2.364–-0.827 |
| `gas_resistance_ohm__late30` | `< -0.970` | -0.849–1.184 | -2.729–-1.091 |
| `gas_resistance_ohm__q90` | `< -0.234` | -0.197–1.418 | -2.037–-0.271 |
| `mq3_1_voltage_v__late30` | `> 0.215` | -1.193–0.002 | 0.429–0.860 |

### 4. Đặc trưng không chồng lấn — bất kỳ mẫu có cà phê

| Feature | Điều kiện ứng viên | Âm min–max | Dương min–max |
|---|---|---:|---:|
| `gas_resistance_ohm__mid30` | `< -0.756` | -0.725–0.919 | -3.127–-0.787 |
| `gas_resistance_ohm__q10` | `< -1.238` | -1.179–0.385 | -4.776–-1.297 |
| `gas_resistance_ohm__mean` | `< -0.744` | -0.705–0.748 | -3.880–-0.783 |
| `gas_resistance_ohm__q90` | `< -0.234` | -0.197–1.418 | -2.831–-0.271 |
| `mq3_2_voltage_v__q10` | `> -0.348` | -3.627–-0.439 | -0.257–5.011 |
| `mq3_2_voltage_v__late30` | `> -0.188` | -3.025–-0.383 | 0.006–5.753 |

### 5. Kiểm tra đa biến leave-one-trial-out

| Bài toán | Accuracy | Balanced accuracy | ROC AUC |
|---|---:|---:|---:|
| Cà phê trên người | 90.0% | 91.7% | 1.000 |
| Bất kỳ mẫu có cà phê | 86.7% | 86.1% | 0.963 |

Các số trên là kết quả thăm dò, chưa phải độ chính xác triển khai.

### 6. Confound theo thời gian

[Đặc trưng theo thời gian](data/2026-11-07/PREPROCESSED/COFFEE_FEATURES/coffee_feature_timeline.svg)

- Mẫu không cà phê cuối cùng được đo lúc 09:27.
- CF đầu tiên được đo lúc 09:38.
- Tai_CF bắt đầu từ 09:48.
- Vì vậy, một ngưỡng chỉ dựa vào giờ đo cũng có thể tách hai lớp trên ngày này.
- Không thể phân biệt chắc chắn hiệu ứng cà phê với drift cảm biến, carry-over, nhiệt độ buồng hoặc thứ tự thao tác.

### 7. Có nên dùng các đặc trưng này không?

- **Có**, dùng làm bộ đặc trưng ứng viên cho vòng thu dữ liệu tiếp theo.
- **Chưa**, không chốt threshold hoặc báo accuracy sản phẩm từ duy nhất ngày này.
- Nên ưu tiên MQ3-1 late/mean, MQ3-2 q10/late và BME688 gas mean/recovery-end.
- TGS2602 và MQ135-2 có thể giữ làm đặc trưng phụ, nhưng không phải dấu hiệu mạnh nhất trong batch hiện tại.

### 8. Thiết kế dữ liệu cần thu thêm

1. Đo xen kẽ `không cà phê → có cà phê → không cà phê`, không gom theo nhãn.
2. Có cùng một người trước và sau cà phê trong mỗi block.
3. Đảo thứ tự block ở ngày khác.
4. Thêm mẫu CF riêng và không khí phòng làm control, không trộn với mẫu trên người.
5. Đánh giá bằng leave-one-block-out hoặc leave-one-day-out.

### 9. Tệp kết quả

- `coffee_features.csv`: 40 đặc trưng của từng trial.
- `feature_ranking_human_coffee.csv`: xếp hạng cho cà phê trên người.
- `feature_ranking_any_coffee.csv`: xếp hạng cho mọi mẫu có cà phê.

</details>

<a id="nhan-dien-ca-phe-07-11"></a>

<details>
<summary>Các mẫu đồng dạng và cách nhận diện mùi cà phê</summary>

### 1. Các nhóm đồng dạng

#### Cụm cà phê nguyên chất (`CF`)

Năm mẫu sau đồng dạng rất cao, cosine trong nhóm từ **0,836 đến 0,960**:

- `CF_093806_2026-11-07_aa150e053fe1`
- `CF_103812_2026-11-07_2ab3b414e11c`
- `CF_105122_2026-11-07_8240f075b39f`
- `CF_110056_2026-11-07_b7d8323eaa8f`
- `CF_111151_2026-11-07_7ab1c386561c`

Cặp giống nhau nhất là `CF_103812` và `CF_111151`, cosine **0,960**.

#### Cụm người có cà phê (`Tai_CF`)

Bốn mẫu sau đồng dạng cao, cosine trong nhóm từ **0,779 đến 0,924**:

- `Tai_CF_094833_2026-11-07_aeba65a8ea56`
- `Tai_CF_100536_2026-11-07_0500f3210624`
- `Tai_CF_101607_2026-11-07_23ca2bb54ba6`
- `Tai_CF_102409_2026-11-07_104fd3f08eea`

Cặp giống nhau nhất là `Tai_CF_094833` và `Tai_CF_101607`, cosine **0,924**.

#### Hai cụm cà phê có cùng fingerprint

`CF` và `Tai_CF` cũng giống nhau mạnh. Các cặp chéo nổi bật:

| Mẫu người có cà phê | Mẫu cà phê | Cosine |
|---|---|---:|
| `Tai_CF_102409` | `CF_103812` | 0,907 |
| `Tai_CF_102409` | `CF_105122` | 0,906 |
| `Tai_CF_102409` | `CF_111151` | 0,898 |
| `Tai_CF_101607` | `CF_105122` | 0,886 |
| `Tai_CF_094833` | `CF_105122` | 0,882 |

Vì mục tiêu chỉ là phát hiện có cà phê, nên nên gộp `CF + Tai_CF` thành một lớp **Coffee**, và gộp `Tai + Duong` thành lớp **NoCoffee**.

#### Nhóm không cà phê

- Bốn mẫu `Tai` không đồng dạng ổn định: cosine trung vị chỉ **0,205**.
- Hai mẫu `Duong` có cosine **0,398**.
- `Tai` và `Duong` không nên tách thành hai mùi riêng ở batch này; chỉ nên dùng chung làm lớp âm `NoCoffee`.

### 2. Fingerprint cà phê quan sát được

Giá trị dưới đây là tín hiệu đã chuẩn hóa theo baseline, không phải điện áp tuyệt đối:

1. `MQ3-1 late30 > 0,044`: MQ3-1 tăng ở 30 giây cuối exposure.
2. `MQ3-2 q10 > -0,348`: phần thấp của MQ3-2 vẫn cao hơn nhóm không cà phê.
3. `BME688 gas mean < -0,744`: điện trở khí trung bình giảm mạnh khi có cà phê.

Trên batch ngày 2026-11-07:

- Cả 9 mẫu `CF + Tai_CF` thỏa **đủ 3/3** điều kiện.
- Cả 6 mẫu `Tai + Duong` không thỏa điều kiện nào.
- Mẫu không khí phòng có mùi cà phê lan ra thỏa 2/3, nhưng không thỏa BME688 nên quy tắc 3/3 không gán nó là cà phê trên mẫu.

### 3. Cách nhận diện nên dùng

#### Quy tắc thăm dò cho batch hiện tại

Gán **có cà phê** khi cả ba điều kiện trên cùng đúng. Nếu chỉ đúng 1 hoặc 2 điều kiện, trả về **không chắc chắn**, không nên ép thành có cà phê.

```text
coffee = (
    mq3_1_late30 > 0.044
    AND mq3_2_q10 > -0.348
    AND bme688_gas_mean < -0.744
)
```

#### Cách phù hợp hơn khi có thêm dữ liệu

1. Giữ chuỗi tiền xử lý hiện tại: chia phase, loại spike, làm nhẵn và chuẩn hóa baseline.
2. Trích các đặc trưng `mean`, `late30`, `q10`, `q90`, `slope`, `recovery_end` cho 5 cảm biến.
3. Huấn luyện bộ phân loại nhị phân `Coffee` và `NoCoffee`; ưu tiên logistic regression làm baseline dễ giải thích.
4. Kết hợp xác suất mô hình với cosine tới centroid Coffee để phát hiện mẫu lạ.
5. Chỉ báo `Coffee` khi xác suất đủ cao và ít nhất hai hoặc ba cảm biến cùng xác nhận.

### 4. Giới hạn quan trọng

Các mẫu không cà phê đều được đo trước các mẫu cà phê. Vì vậy fingerprint hiện tại có thể chứa drift theo thời gian, carry-over hoặc ảnh hưởng thứ tự đo. Quy tắc 3/3 đang tách hoàn hảo **trên batch này**, nhưng chưa được xem là threshold triển khai.

Cần thu thêm dữ liệu theo thứ tự xen kẽ `NoCoffee → Coffee → NoCoffee`, đổi thứ tự giữa các ngày và đánh giá leave-one-day-out trước khi chốt mô hình.

</details>

<a id="kiem-duyet-07-11"></a>

<details>
<summary>Kiểm duyệt dữ liệu trước khi huấn luyện</summary>

### 1. Kết luận

- `KEEP`: **3** mẫu.
- `REVIEW`: **12** mẫu cần xác nhận thủ công.
- `DROP_TECHNICAL`: **0** mẫu hỏng kỹ thuật.
- `EXCLUDE_TARGET`: **1** control không thuộc mục tiêu.

Không loại mẫu chỉ vì model dự đoán sai. Mẫu khó có thể là biến thiên thật và cần được giữ nếu nhãn, quy trình đo đúng.

### 2. Tiêu chí

- `DROP_TECHNICAL`: có kênh REJECT, coverage < 90%, gap > 3 giây, baseline CV > 2%, drift > 5%/phút hoặc outlier > 5%.
- `REVIEW`: cờ QC nhẹ, khác phiên đo, độ giống cụm Coffee < 0,85 hoặc model bất đồng.
- `EXCLUDE_TARGET`: mẫu không khí phòng; đây là control, không phải mẫu cần phân loại.

### 3. Danh sách mẫu

| Trial | Nhóm | Đề xuất | Outlier | Similarity | Lý do | Biểu đồ |
|---|---|---|---:|---:|---|---|
| `Tai_010156_2026-11-07_dc9ba10c1b9d` | NoCoffee | **REVIEW** | 7 | 0.409 | mild_qc:gas_resistance_ohm;separate_01h_session | [xem](data/2026-11-07/PREPROCESSED/charts/01_Tai_010156_2026-11-07_dc9ba10c1b9d.svg) |
| `Tai_011253_2026-11-07_02bdd2ffe1f8` | NoCoffee | **REVIEW** | 3 | 0.587 | separate_01h_session | [xem](data/2026-11-07/PREPROCESSED/charts/02_Tai_011253_2026-11-07_02bdd2ffe1f8.svg) |
| `Tai_085734_2026-11-07_ee56cde0b0cd` | NoCoffee | **REVIEW** | 5 | 0.579 | mild_qc:gas_resistance_ohm | [xem](data/2026-11-07/PREPROCESSED/charts/03_Tai_085734_2026-11-07_ee56cde0b0cd.svg) |
| `aDuong_090359_2026-11-07_5a6a71cac7f3` | NoCoffee | **REVIEW** | 6 | 0.417 | mild_qc:gas_resistance_ohm;model_disagreement:random_forest | [xem](data/2026-11-07/PREPROCESSED/charts/04_aDuong_090359_2026-11-07_5a6a71cac7f3.svg) |
| `aDuong_091022_2026-11-07_3597e89acd3c` | NoCoffee | **REVIEW** | 5 | 0.644 | mild_qc:gas_resistance_ohm | [xem](data/2026-11-07/PREPROCESSED/charts/05_aDuong_091022_2026-11-07_3597e89acd3c.svg) |
| `Tai_092750_2026-11-07_9424e67ee9a1` | NoCoffee | **KEEP** | 4 | 0.106 | — | [xem](data/2026-11-07/PREPROCESSED/charts/06_Tai_092750_2026-11-07_9424e67ee9a1.svg) |
| `CF_093806_2026-11-07_aa150e053fe1` | CoffeeOnly | **KEEP** | 4 | 0.912 | — | [xem](data/2026-11-07/PREPROCESSED/charts/07_CF_093806_2026-11-07_aa150e053fe1.svg) |
| `Tai_CF_094833_2026-11-07_aeba65a8ea56` | HumanCoffee | **REVIEW** | 5 | 0.916 | mild_qc:gas_resistance_ohm | [xem](data/2026-11-07/PREPROCESSED/charts/08_Tai_CF_094833_2026-11-07_aeba65a8ea56.svg) |
| `KhongkhiCuaPhongCoMuiCaPheLanRaN_095656_2026-11-07_a730e8b79cda` | Ambient | **EXCLUDE_TARGET** | 5 | — | mild_qc:tgs2602_voltage_v,gas_resistance_ohm;ambient_control_not_sample | [xem](data/2026-11-07/PREPROCESSED/charts/09_KhongkhiCuaPhongCoMuiCaPheLanRaN_095656_2026-11-07_a730e8b79cda.svg) |
| `Tai_CF_100536_2026-11-07_0500f3210624` | HumanCoffee | **REVIEW** | 4 | 0.836 | low_coffee_shape_similarity | [xem](data/2026-11-07/PREPROCESSED/charts/10_Tai_CF_100536_2026-11-07_0500f3210624.svg) |
| `Tai_CF_101607_2026-11-07_23ca2bb54ba6` | HumanCoffee | **REVIEW** | 6 | 0.936 | mild_qc:gas_resistance_ohm | [xem](data/2026-11-07/PREPROCESSED/charts/11_Tai_CF_101607_2026-11-07_23ca2bb54ba6.svg) |
| `Tai_CF_102409_2026-11-07_104fd3f08eea` | HumanCoffee | **REVIEW** | 6 | 0.942 | mild_qc:gas_resistance_ohm | [xem](data/2026-11-07/PREPROCESSED/charts/12_Tai_CF_102409_2026-11-07_104fd3f08eea.svg) |
| `CF_103812_2026-11-07_2ab3b414e11c` | CoffeeOnly | **KEEP** | 2 | 0.941 | — | [xem](data/2026-11-07/PREPROCESSED/charts/13_CF_103812_2026-11-07_2ab3b414e11c.svg) |
| `CF_105122_2026-11-07_8240f075b39f` | CoffeeOnly | **REVIEW** | 5 | 0.946 | mild_qc:gas_resistance_ohm | [xem](data/2026-11-07/PREPROCESSED/charts/14_CF_105122_2026-11-07_8240f075b39f.svg) |
| `CF_110056_2026-11-07_b7d8323eaa8f` | CoffeeOnly | **REVIEW** | 3 | 0.808 | low_coffee_shape_similarity;model_disagreement:logistic_l1 | [xem](data/2026-11-07/PREPROCESSED/charts/15_CF_110056_2026-11-07_b7d8323eaa8f.svg) |
| `CF_111151_2026-11-07_7ab1c386561c` | CoffeeOnly | **REVIEW** | 5 | 0.930 | mild_qc:gas_resistance_ohm | [xem](data/2026-11-07/PREPROCESSED/charts/16_CF_111151_2026-11-07_7ab1c386561c.svg) |

### 4. Cách duyệt

Mở `data_quality_manifest.csv`, xem biểu đồ của các dòng `REVIEW`, rồi đổi `manual_action` từ `PENDING` thành `INCLUDE` hoặc `EXCLUDE`. Chỉ sau khi không còn `PENDING` mới nên huấn luyện model chính thức.

### 5. Nhận xét batch hiện tại

- Không có mẫu nào đạt điều kiện hỏng kỹ thuật bắt buộc phải DROP.
- Các cờ QC chủ yếu do BME688 có 5–6 điểm Hampel trên 240 điểm; AUC exposure gần như không đổi sau lọc.
- Hai mẫu lúc 01 giờ là phiên đo riêng, nên đánh giá theo group/session thay vì trộn LOOCV ngẫu nhiên.
- `CF_110056` và `aDuong_090359` là mẫu khó với model thử nghiệm nhưng biểu đồ vẫn hợp lệ; cần kiểm tra nhãn/protocol, không tự động loại.

</details>

<a id="ca-phe-truoc-duyet-07-11"></a>

<details>
<summary>Hai model ML phát hiện có cà phê — THỬ NGHIỆM, CHƯA DUYỆT DATA</summary>

> Model thử nghiệm chỉ để rà dữ liệu; không dùng làm model chính thức.

### 1. Thiết lập

- Tổng số mẫu huấn luyện: **15**.
- Lớp `Coffee`: **9** mẫu, gồm `CF + Tai_CF`.
- Lớp `NoCoffee`: **6** mẫu, gồm `Tai + Duong`.
- Mẫu không khí phòng bị loại khỏi huấn luyện.
- Đầu vào gồm 40 đặc trưng thống kê từ 5 cảm biến sau tiền xử lý.

### 2. Hai model

1. **L1 Logistic Regression:** chuẩn hóa đầu vào và ép nhiều hệ số về 0 để chọn bộ đặc trưng gọn, dễ giải thích.
2. **Random Forest:** học quan hệ phi tuyến và tương tác giữa cảm biến; dùng feature importance để xếp hạng.

### 3. Kết quả leave-one-trial-out

| Model | Accuracy | Balanced accuracy | ROC AUC | TN / FP / FN / TP |
|---|---:|---:|---:|---:|
| L1 Logistic | 93.3% | 94.4% | 1.000 | 6 / 0 / 1 / 8 |
| Random Forest | 93.3% | 91.7% | 0.981 | 5 / 1 / 0 / 9 |

Đây là kết quả thăm dò trên 15 mẫu cùng batch, không phải accuracy triển khai.

#### Mẫu dự đoán sai

- `logistic_l1`: `CF_110056_2026-11-07_b7d8323eaa8f` — nhãn thật `Coffee`, dự đoán `NoCoffee`, xác suất Coffee 0.497.
- `random_forest`: `aDuong_090359_2026-11-07_5a6a71cac7f3` — nhãn thật `NoCoffee`, dự đoán `Coffee`, xác suất Coffee 0.615.

### 4. Đặc trưng do L1 Logistic chọn

| Hạng | Đặc trưng | |Hệ số| | Hướng |
|---:|---|---:|---|
| 1 | `mq3_1_voltage_v__q10` | 0.3401 | Coffee |
| 2 | `mq3_1_voltage_v__late30` | 0.0906 | Coffee |

### 5. Đặc trưng do Random Forest chọn

| Hạng | Đặc trưng | Importance |
|---:|---|---:|
| 1 | `gas_resistance_ohm__mean` | 0.0774 |
| 2 | `gas_resistance_ohm__q90` | 0.0751 |
| 3 | `mq3_2_voltage_v__late30` | 0.0701 |
| 4 | `mq3_1_voltage_v__q10` | 0.0655 |
| 5 | `gas_resistance_ohm__mid30` | 0.0635 |
| 6 | `mq3_1_voltage_v__late30` | 0.0564 |
| 7 | `mq3_2_voltage_v__q10` | 0.0554 |
| 8 | `gas_resistance_ohm__q10` | 0.0518 |
| 9 | `gas_resistance_ohm__early30` | 0.0431 |
| 10 | `mq3_1_voltage_v__mid30` | 0.0427 |

### 6. Đặc trưng đồng thuận

Các đặc trưng đứng cao ở cả hai model nên được ưu tiên cho vòng dữ liệu tiếp theo:

| Hạng đồng thuận | Đặc trưng | Hạng Logistic | Hạng RF |
|---:|---|---:|---:|
| 1 | `mq3_1_voltage_v__q10` | 1 | 4 |
| 2 | `mq3_1_voltage_v__late30` | 2 | 6 |

[Feature importance](data/2026-11-07/PREPROCESSED/COFFEE_FEATURES/MODELS_PRELIMINARY/feature_importance.svg)

### 7. Cách sử dụng

Chạy lại toàn bộ bước huấn luyện cho ngày dữ liệu đã tiền xử lý:

```powershell
.\.venv\Scripts\python.exe analysis\train_coffee_presence_models.py 2026-11-07 --allow-pending
```

Hai file `.joblib` chứa cả thứ tự 40 đặc trưng. Khi dự đoán, phải tạo đúng các đặc trưng trong `feature_names.json` và giữ nguyên thứ tự.

### 8. Giới hạn

Dữ liệu Coffee được đo sau NoCoffee nên model có thể đang học cả drift theo thời gian và carry-over. Cần đo xen kẽ nhãn và kiểm định leave-one-day-out trước khi dùng thực tế.

</details>

<a id="ca-phe-sau-duyet-07-11"></a>

<details>
<summary>Hai model ML phát hiện có cà phê</summary>

> Model được huấn luyện từ các trial có `manual_action=INCLUDE`.

### 1. Thiết lập

- Tổng số mẫu huấn luyện: **15**.
- Lớp `Coffee`: **9** mẫu, gồm `CF + Tai_CF`.
- Lớp `NoCoffee`: **6** mẫu, gồm `Tai + Duong`.
- Mẫu không khí phòng bị loại khỏi huấn luyện.
- Đầu vào gồm 40 đặc trưng thống kê từ 5 cảm biến sau tiền xử lý.

### 2. Hai model

1. **L1 Logistic Regression:** chuẩn hóa đầu vào và ép nhiều hệ số về 0 để chọn bộ đặc trưng gọn, dễ giải thích.
2. **Random Forest:** học quan hệ phi tuyến và tương tác giữa cảm biến; dùng feature importance để xếp hạng.

### 3. Kết quả leave-one-trial-out

| Model | Accuracy | Balanced accuracy | ROC AUC | TN / FP / FN / TP |
|---|---:|---:|---:|---:|
| L1 Logistic | 93.3% | 94.4% | 1.000 | 6 / 0 / 1 / 8 |
| Random Forest | 93.3% | 91.7% | 0.981 | 5 / 1 / 0 / 9 |

Đây là kết quả thăm dò trên 15 mẫu cùng batch, không phải accuracy triển khai.

#### Mẫu dự đoán sai

- `logistic_l1`: `CF_110056_2026-11-07_b7d8323eaa8f` — nhãn thật `Coffee`, dự đoán `NoCoffee`, xác suất Coffee 0.497.
- `random_forest`: `aDuong_090359_2026-11-07_5a6a71cac7f3` — nhãn thật `NoCoffee`, dự đoán `Coffee`, xác suất Coffee 0.615.

### 4. Đặc trưng do L1 Logistic chọn

| Hạng | Đặc trưng | |Hệ số| | Hướng |
|---:|---|---:|---|
| 1 | `mq3_1_voltage_v__q10` | 0.3401 | Coffee |
| 2 | `mq3_1_voltage_v__late30` | 0.0906 | Coffee |

### 5. Đặc trưng do Random Forest chọn

| Hạng | Đặc trưng | Importance |
|---:|---|---:|
| 1 | `gas_resistance_ohm__mean` | 0.0774 |
| 2 | `gas_resistance_ohm__q90` | 0.0751 |
| 3 | `mq3_2_voltage_v__late30` | 0.0701 |
| 4 | `mq3_1_voltage_v__q10` | 0.0655 |
| 5 | `gas_resistance_ohm__mid30` | 0.0635 |
| 6 | `mq3_1_voltage_v__late30` | 0.0564 |
| 7 | `mq3_2_voltage_v__q10` | 0.0554 |
| 8 | `gas_resistance_ohm__q10` | 0.0518 |
| 9 | `gas_resistance_ohm__early30` | 0.0431 |
| 10 | `mq3_1_voltage_v__mid30` | 0.0427 |

### 6. Đặc trưng đồng thuận

Các đặc trưng đứng cao ở cả hai model nên được ưu tiên cho vòng dữ liệu tiếp theo:

| Hạng đồng thuận | Đặc trưng | Hạng Logistic | Hạng RF |
|---:|---|---:|---:|
| 1 | `mq3_1_voltage_v__q10` | 1 | 4 |
| 2 | `mq3_1_voltage_v__late30` | 2 | 6 |

[Feature importance](data/2026-11-07/PREPROCESSED/COFFEE_FEATURES/MODELS/feature_importance.svg)

### 7. Cách sử dụng

Chạy lại toàn bộ bước huấn luyện cho ngày dữ liệu đã tiền xử lý:

```powershell
.\.venv\Scripts\python.exe analysis\train_coffee_presence_models.py 2026-11-07
```

Hai file `.joblib` chứa cả thứ tự 40 đặc trưng. Khi dự đoán, phải tạo đúng các đặc trưng trong `feature_names.json` và giữ nguyên thứ tự.

### 8. Giới hạn

Dữ liệu Coffee được đo sau NoCoffee nên model có thể đang học cả drift theo thời gian và carry-over. Cần đo xen kẽ nhãn và kiểm định leave-one-day-out trước khi dùng thực tế.

</details>

<a id="test-ca-phe-07-11"></a>

<details>
<summary>Báo cáo test hai model phát hiện cà phê</summary>

### 1. Kết luận

- Test chính là leave-one-trial-out: mỗi trial được dự đoán bởi model không học trial đó.
- L1 Logistic: accuracy **93.3%**, ROC AUC **1.000**.
- Random Forest: accuracy **93.3%**, ROC AUC **0.981**.
- Khi chỉ kết luận lúc hai model đồng thuận: **13/15** mẫu được kết luận, accuracy **100.0%**.
- Có **2** mẫu trả về `UNCERTAIN`.

### 2. Kết quả LOOCV

| Model | Accuracy | Balanced accuracy | ROC AUC | TN / FP / FN / TP |
|---|---:|---:|---:|---:|
| L1 Logistic | 93.3% | 94.4% | 1.000 | 6 / 0 / 1 / 8 |
| Random Forest | 93.3% | 91.7% | 0.981 | 5 / 1 / 0 / 9 |

### 3. Bảng dự đoán đầy đủ từng mẫu

Ngưỡng mỗi model là `P(Coffee) >= 0,5`. `Margin` là khoảng cách tới ngưỡng 0,5; margin càng nhỏ thì model càng phân vân.

| Mẫu | Nhóm gốc | Nhãn thật | Logistic P / dự đoán / đúng | RF P / dự đoán / đúng | P trung bình | Đồng thuận | Kết luận |
|---|---|---|---|---|---:|---|---|
| `CF_093806_2026-11-07_aa150e053fe1` | CoffeeOnly | Coffee | 0.631 / Coffee / ✓ | 0.973 / Coffee / ✓ | 0.802 | Có | **Coffee** |
| `CF_103812_2026-11-07_2ab3b414e11c` | CoffeeOnly | Coffee | 0.593 / Coffee / ✓ | 0.995 / Coffee / ✓ | 0.794 | Có | **Coffee** |
| `CF_105122_2026-11-07_8240f075b39f` | CoffeeOnly | Coffee | 0.512 / Coffee / ✓ | 0.867 / Coffee / ✓ | 0.689 | Có | **Coffee** |
| `CF_110056_2026-11-07_b7d8323eaa8f` | CoffeeOnly | Coffee | 0.497 / NoCoffee / ✗ | 0.535 / Coffee / ✓ | 0.516 | Không | **UNCERTAIN** |
| `CF_111151_2026-11-07_7ab1c386561c` | CoffeeOnly | Coffee | 0.547 / Coffee / ✓ | 0.978 / Coffee / ✓ | 0.763 | Có | **Coffee** |
| `Tai_010156_2026-11-07_dc9ba10c1b9d` | NoCoffee | NoCoffee | 0.440 / NoCoffee / ✓ | 0.155 / NoCoffee / ✓ | 0.297 | Có | **NoCoffee** |
| `Tai_011253_2026-11-07_02bdd2ffe1f8` | NoCoffee | NoCoffee | 0.305 / NoCoffee / ✓ | 0.050 / NoCoffee / ✓ | 0.177 | Có | **NoCoffee** |
| `Tai_085734_2026-11-07_ee56cde0b0cd` | NoCoffee | NoCoffee | 0.385 / NoCoffee / ✓ | 0.122 / NoCoffee / ✓ | 0.253 | Có | **NoCoffee** |
| `Tai_092750_2026-11-07_9424e67ee9a1` | NoCoffee | NoCoffee | 0.494 / NoCoffee / ✓ | 0.457 / NoCoffee / ✓ | 0.475 | Có | **NoCoffee** |
| `Tai_CF_094833_2026-11-07_aeba65a8ea56` | HumanCoffee | Coffee | 0.541 / Coffee / ✓ | 0.935 / Coffee / ✓ | 0.738 | Có | **Coffee** |
| `Tai_CF_100536_2026-11-07_0500f3210624` | HumanCoffee | Coffee | 0.560 / Coffee / ✓ | 0.632 / Coffee / ✓ | 0.596 | Có | **Coffee** |
| `Tai_CF_101607_2026-11-07_23ca2bb54ba6` | HumanCoffee | Coffee | 0.596 / Coffee / ✓ | 0.907 / Coffee / ✓ | 0.752 | Có | **Coffee** |
| `Tai_CF_102409_2026-11-07_104fd3f08eea` | HumanCoffee | Coffee | 0.554 / Coffee / ✓ | 0.998 / Coffee / ✓ | 0.776 | Có | **Coffee** |
| `aDuong_090359_2026-11-07_5a6a71cac7f3` | NoCoffee | NoCoffee | 0.389 / NoCoffee / ✓ | 0.615 / Coffee / ✗ | 0.502 | Không | **UNCERTAIN** |
| `aDuong_091022_2026-11-07_3597e89acd3c` | NoCoffee | NoCoffee | 0.418 / NoCoffee / ✓ | 0.093 / NoCoffee / ✓ | 0.256 | Có | **NoCoffee** |

### 4. Margin chi tiết

| Mẫu | Logistic margin | RF margin | Diễn giải |
|---|---:|---:|---|
| `CF_093806_2026-11-07_aa150e053fe1` | 0.131 | 0.473 | Đồng thuận rõ |
| `CF_103812_2026-11-07_2ab3b414e11c` | 0.093 | 0.495 | Đồng thuận, confidence vừa |
| `CF_105122_2026-11-07_8240f075b39f` | 0.012 | 0.367 | Đồng thuận nhưng sát ngưỡng |
| `CF_110056_2026-11-07_b7d8323eaa8f` | 0.003 | 0.035 | Hai model bất đồng |
| `CF_111151_2026-11-07_7ab1c386561c` | 0.047 | 0.478 | Đồng thuận nhưng sát ngưỡng |
| `Tai_010156_2026-11-07_dc9ba10c1b9d` | 0.060 | 0.345 | Đồng thuận, confidence vừa |
| `Tai_011253_2026-11-07_02bdd2ffe1f8` | 0.195 | 0.450 | Đồng thuận rõ |
| `Tai_085734_2026-11-07_ee56cde0b0cd` | 0.115 | 0.378 | Đồng thuận rõ |
| `Tai_092750_2026-11-07_9424e67ee9a1` | 0.006 | 0.043 | Đồng thuận nhưng sát ngưỡng |
| `Tai_CF_094833_2026-11-07_aeba65a8ea56` | 0.041 | 0.435 | Đồng thuận nhưng sát ngưỡng |
| `Tai_CF_100536_2026-11-07_0500f3210624` | 0.060 | 0.132 | Đồng thuận, confidence vừa |
| `Tai_CF_101607_2026-11-07_23ca2bb54ba6` | 0.096 | 0.407 | Đồng thuận, confidence vừa |
| `Tai_CF_102409_2026-11-07_104fd3f08eea` | 0.054 | 0.498 | Đồng thuận, confidence vừa |
| `aDuong_090359_2026-11-07_5a6a71cac7f3` | 0.111 | 0.115 | Hai model bất đồng |
| `aDuong_091022_2026-11-07_3597e89acd3c` | 0.082 | 0.407 | Đồng thuận, confidence vừa |

### 5. Các mẫu chưa chắc chắn

| Trial | Nhãn thật | Logistic P(Coffee) | RF P(Coffee) |
|---|---|---:|---:|
| `CF_110056_2026-11-07_b7d8323eaa8f` | Coffee | 0.497 | 0.535 |
| `aDuong_090359_2026-11-07_5a6a71cac7f3` | NoCoffee | 0.389 | 0.615 |

### 6. Smoke test file model

Hai file `.joblib` đã được load lại và chạy `predict_proba` thành công trên đủ 15 vector đặc trưng.

| Model | Accuracy trên tập đã học |
|---|---:|
| L1 Logistic | 100.0% |
| Random Forest | 100.0% |

Accuracy smoke test chỉ kiểm tra artifact hoạt động, không phải khả năng tổng quát hóa.

### 7. Quy tắc chạy thực tế đề xuất

- Hai model cùng trả `Coffee`: kết luận có cà phê.
- Hai model cùng trả `NoCoffee`: kết luận không có cà phê.
- Hai model bất đồng: trả `UNCERTAIN` và đo lại, không ép nhãn.

### 8. Giới hạn

Chưa có ngày dữ liệu độc lập làm test set. LOOCV hiện chỉ đo khả năng tổng quát hóa giữa các trial trong cùng batch và vẫn có thể hưởng lợi từ drift theo thứ tự đo.

</details>
