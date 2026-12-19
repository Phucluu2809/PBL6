# RoboNose V3 · Kết quả thử nghiệm offline

Mở ranking.html để lọc và xem điểm theo lượt. scores.json lưu dự đoán, selection.json khóa lựa chọn trước test. Mỗi thư mục con có cv.json, lock.json và model joblib. Chỉ mở các model tin cậy. Gói chứa nhãn và tín hiệu đã xử lý của người tham gia, cần giữ riêng tư.

Bộ mix học 105 lượt tháng 11 và 41 lượt tháng 12. Bộ dec chỉ dùng 41 lượt ngày 01–04/12. Bộ matched dùng 85 lượt tháng 11 và 41 lượt tháng 12 để giữ cùng 8 người với dec. Nhóm recovery chỉ dùng các lượt có đủ dữ liệu hợp lệ. Bảng xếp hạng hiển thị cỡ mẫu thực của từng nhóm. Không cấu hình nào đạt trên 2/7 lượt xác nhận đúng. Đây là thử nghiệm, không triển khai tự động.

## Chạy trong thư mục gốc dự án

Dùng môi trường web_model_python trong configs/paths.local.json. Gói ZIP có kèm các module phụ thuộc theo đường dẫn trong repo. Cần dữ liệu nguồn sẵn có trong workspace để huấn luyện hoặc đánh giá lại. Không kèm bản sao raw. Dùng bản sao riêng nếu cần giữ nguyên khóa và kết quả khi chạy lại. Chạy predict chỉ cần một lượt hardware hợp lệ có raw.csv và metadata.json cùng bộ model.

```powershell
$ml = (Get-Content configs/paths.local.json -Raw | ConvertFrom-Json).web_model_python
& $ml -B dsrm_v3/predict.py matched F2_gate "DUONG_DAN_THU_MUC_LUOT_DO"
& $ml -B dsrm_v3/run.py base
& $ml -B dsrm_v3/run.py legacy
& $ml -B dsrm_v3/run.py new
& $ml -B dsrm_v3/original.py
& $ml -B dsrm_v3/evaluate.py freeze
& $ml -B dsrm_v3/evaluate.py test
& $ml -B dsrm_v3/package.py
```

Các bộ dùng quy tắc ngưỡng thống nhất để đối chiếu, không tái sử dụng ngưỡng gốc của Delta, Multi hay M15E. LRstrong và các cách gộp dùng học theo cặp khác ngày. Dữ liệu chỉ tháng 12 có rất ít cặp dương ngoài Tài và Toàn. Điều kiện đo ngày 18/12 khác các ngày phát triển. Kết quả hồi cứu không dùng để xác thực danh tính thật.
