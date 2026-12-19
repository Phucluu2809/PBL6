# RoboNose · Model giữ lại sau khi chấm test

Mở compare.html để xem bảng. Thư mục classic lưu trọng số và cấu hình cũ. classic_keep.json ghi bộ đăng ký được giữ theo Top-1. Chạy dsrm_v3/classic.py trong dự án gốc có dữ liệu và mã nguồn để tái lập. Gói này không kèm raw.

keep.json có hai danh sách. mix so bộ gộp đầy đủ với tháng 12, matched so trên cùng 8 người. Giá trị keep ghi các bản được giữ. dec là tháng 12. Hòa thì giữ cả hai. Thư mục dsrm_v3 chứa hợp của hai danh sách và các file RMS cần để suy luận. Các bản gốc trong workspace không bị thay đổi.

Giải nén vào một thư mục riêng. Dùng Python của môi trường ML hiện có, chạy từ thư mục giải nén. Ví dụ lệnh PowerShell

```powershell
& 'D:/PBL6/.venv/Scripts/python.exe' -B dsrm_v3/predict.py matched F2_gate 'THU_MUC_LUOT_DO'
```

Chỉ mở joblib từ nguồn tin cậy. Model chứa dữ liệu cảm biến và tên, giữ riêng tư. Gói dùng để dự đoán offline. Không dùng kết quả này xác thực danh tính. Cần đánh giá lại bằng dữ liệu mới vì đã chọn theo test.
