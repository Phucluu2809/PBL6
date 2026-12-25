# Phụ lục đối chiếu kết quả và mã nguồn

## Ma trận dự đoán trên 13 truy vấn

Bảng dưới đây dùng một chuẩn đầu tiên cho từng người trong mỗi phiên. D, P, T là mã ẩn danh của ba người. Chữ cái đầu trong cột lượt thử là nhãn thật. Mỗi ô ghi dự đoán đứng đầu. Chữ in đậm đánh dấu dự đoán sai.

| Ngày | Lượt thử | V3 | V4 | Features36 | Gallery Z+BME |
| --- | --- | --- | --- | --- | --- |
| 04/12 | D2 | D | D | D | D |
| 04/12 | P2 | **D** | **T** | P | P |
| 04/12 | T2 | **D** | T | **D** | T |
| 04/12 | T3 | **D** | T | **D** | T |
| 18/12 | D2 | **T** | **T** | **T** | **T** |
| 18/12 | P3 | **T** | **T** | **T** | **T** |
| 18/12 | T2 | T | T | **P** | T |
| 19/12 | D2 | **T** | **P** | D | **P** |
| 19/12 | P2 | **D** | P | **T** | **D** |
| 19/12 | P3 | P | P | **D** | P |
| 19/12 | D3 | **P** | **P** | D | **P** |
| 19/12 | P4 | P | **D** | **D** | **D** |
| 19/12 | T2 | T | T | **D** | T |
| Tổng đúng | 13 lượt | 5 | 7 | 4 | 7 |

## Nguồn kiểm tra trong dự án

Các đường dẫn ở ba dòng đầu tính từ runtime/pi_demo_review. Những dòng còn lại tính từ thư mục gốc của dự án.

| Thành phần | Vị trí triển khai hoặc dữ liệu đối chiếu |
| --- | --- |
| [M1] Ba nhánh cơ sở | BAN_GIAO_ROBONOSE_3_MODELS/preprocess.py, predict.py và handoff_core/core.py trong cùng gói |
| [M2] Ghép điểm và BME | robonose_s3/handoff_bme.py và product/ai_extensions/gallery_z_bme/runtime.py |
| [M3] Chính sách Product | product/backend/services/registry.py, ai.py, model_worker.py và result_led.py |
| [M4] Phân loại cà phê | coffee/handover_top3/coffee/predict_v6.py |
| [DL1] Phiên và mẫu chuẩn | runtime/session_quality/results.json và runtime/oneshot_j3/20261220_061823_976193/timeline.json |

**Phạm vi dữ liệu.** Các kết quả nhận diện được tính lại ngoại tuyến từ ba phiên đã lưu. Ví dụ cà phê chỉ minh họa một lượt đo. Chưa có phép kiểm định độc lập cho người ngoài tập đăng ký trên ba phiên này.
