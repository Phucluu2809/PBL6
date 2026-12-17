# RoboNose — Kiến trúc DSRM chốt cho nghiên cứu

## Quyết định ngày 16/12/2026

**Đóng vòng tối ưu phần mềm trên dataset cũ. Giữ D1 và D3 làm ứng viên nghiên cứu.** D7, F1 Multi-Anchor Energy Matching và F2 Midpoint Anchor đã hoàn tất thử nghiệm. Chưa thêm cấu hình nào vào shortlist vì kết quả tốt hơn ở một nhóm hoặc một chỉ số chưa chuyển thành thêm lượt quen đúng ở vùng FPIR thấp. Chưa có đánh giá độc lập xác nhận hệ thống nhận diện được người lạ.

| Cấu hình | Quyết định | Bằng chứng |
| --- | --- | --- |
| **D1 · mean30 BASELINE + Response720** | Giữ làm đối chứng chính cho demo cùng phiên | **4/4** Top-1, **2/4** quen đúng trước mọi điểm của bảy lượt Huy hồi cứu, OSCR **0,607**. |
| **D3 · median30 trước EXPOSE + Response720** | Giữ làm đối chứng chính khác phiên | **11/20** Top-1, Gallery AUROC **0,679**, OSCR **0,395** cao nhất trong vòng cuối; **0/20** quen đúng ở FPIR khảo sát tới 10%. |
| D2 và D4 | Giữ làm đối chứng phát triển và nén đặc trưng | D2 cho mốc median60; D4 xác nhận cùng hai lượt quen vượt Huy như D1 trong demo. |
| D7 · median30 BASELINE | Lưu kết quả đối chứng. Dừng | OSCR development **0,356** nhưng khác phiên chỉ **0,140** và Top-1 **6/20**. |
| F1 · trung bình năng lượng hai anchor | Lưu kết quả và code. Dừng | OSCR demo bằng D1. Khác phiên **12/20** Top-1 nhưng OSCR **0,3165**, và **0/20** quen đúng ở vùng FPIR thấp. |
| F2 · midpoint anchor | Lưu kết quả và code. Dừng | OSCR demo **0,643**, vẫn đúng cùng hai lượt quen tại FPIR thấp. Khác phiên **12/20** Top-1 nhưng OSCR **0,378**, dưới D3. |

## Kiến trúc giữ để kiểm chứng

1. Khóa gallery **ba người, một raw reference/người**, rồi chấm mỗi query từ **một lượt đo**. Kiểm chất lượng và pha, giữ 60 baseline và 120 exposure trên sáu kênh.
2. Chuyển BME gas sang log, giữ A0–A3 và RH tuyến tính. Với mỗi trial, trừ mốc nền của cùng cách xử lý rồi chia scale theo kênh đã khóa từ archive. D1 lấy mean 30 điểm cuối BASELINE. D3 lấy median cửa sổ 30 điểm trước EXPOSE đủ QC, có fallback median30 BASELINE.
3. Chấm âm RMS trên tensor 6 × 120 với đúng ba reference. D1 và D3 chạy riêng để đối chiếu trong nghiên cứu. Điểm và ứng viên được đọc cùng Gallery AUROC, OSCR và CCR tại vùng FPIR thấp. Trạng thái hiện tại là **RESEARCH_ONLY / UNCALIBRATED**. Web giữ cấu hình đang có.

## Điều kiện xem xét lại

Khi có dữ liệu giữ riêng phù hợp quy trình 3 × 1, khóa trước tham chiếu, tập người ngoài gallery và kế hoạch đánh giá. Chọn **một front** dựa trên khả năng giữ lượt quen đúng ở vùng FPIR thấp, đồng thời xem ca sai tên và kết quả theo người/phiên. Hai mươi tình huống quen khác phiên hiện tại lặp từ hai raw Tài; bảy lượt lạ demo đều là Huy và được chấm hồi cứu. Kết quả này chưa đủ đặt ngưỡng vận hành hoặc tự chọn D1/D3 theo điều kiện đo.

Phạm vi đã hoàn tất là xử lý data offline. Pilot thật vẫn **BLOCKED_REAL_ACQUISITION**. Chỉ mở hiệu chuẩn ở một vòng riêng sau khi có bằng chứng độc lập. [Thử nghiệm vòng cuối và nguyên nhân từng ca](ROBONOSE_DSRM_LAST_ROUND_MULTI_ANCHOR.md#7-kết-quả-thực-nghiệm-vòng-cuối-ngày-16122026) · [Lịch sử DSRM](ROBONOSE_DSRM_OPEN_SET_ARCHITECTURE_TASK.md) · [Audit L/V và trạng thái pilot](ROBONOSE_DSRM_ANCHOR_DIAGNOSTICS_AND_PILOT.md) · [README tổng hợp](README_START_HERE.md)
