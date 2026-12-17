# Quy trình thu pilot DSRM 3 × 1

Pilot dùng ba người đăng ký A/B/C, mỗi người đúng một mẫu tham chiếu, và ba người ngoài gallery D/E/F. Mỗi query là một lượt riêng. Hai lượt/người/ngày dùng để đo độ lặp. Ngày 2 tiếp tục dùng đúng ba UUID đăng ký ngày 1. Người vận hành giữ bảng mã người tham gia và hồ sơ đồng ý theo quy trình dự án. Chỉ dùng mã nhóm và mã người trong file kế hoạch.

## Chuẩn bị

1. Kiểm tra thiết bị, đường ống, warm-up và thao tác đặt mẫu theo quy trình đã duyệt. Giữ cùng thiết bị, firmware, vị trí và cấu hình 60 s baseline, 120 s exposure, 60 s recovery. Khi dùng CLI hardware, chọn `--port` và `--serial-kind` đúng thiết bị đã xác nhận.
2. Sinh lịch từng nhóm trước khi thu. Mỗi lịch có 27 lượt người và sáu blank, gồm đầu phiên, giữa phiên sau recovery, và cuối phiên của mỗi ngày. Lịch khóa seed và xen kẽ người quen với người ngoài gallery. Dùng người tham gia thực sự khác giữa development và holdout. Việc xác nhận khác người dựa vào bảng mã do người vận hành quản lý.

```powershell
$pilotDir = 'runtime/ensemble/one_shot_open_set/dsrm_anchor_audit'
$pilotPython = 'D:/PBL6/.venv/Scripts/python.exe'
& $pilotPython -B -m scripts.prepare_dsrm_pilot plan --group DEV01 --split development --seed 42 --plan "$pilotDir/DEV01.plan.json"
& $pilotPython -B -m scripts.prepare_dsrm_pilot plan --group HOLD01 --split holdout --seed 43 --plan "$pilotDir/HOLD01.plan.json"
```

## Thu và gắn UUID vào lịch

1. Đi theo thứ tự slot trong plan. Thu blank theo quy trình cùng đường lấy mẫu và gắn đúng slot blank. Blank dùng để phân tích nền, nhiễu và dư lượng sau recovery.
2. Với lượt người, chạy `start`. Khi vào WAIT_EXPOSURE, đặt mẫu theo thao tác đã thống nhất và gửi `mark sample_placed`. Đợi ACK, rồi gửi `expose` tại mốc thao tác đã cố định cho pilot. Dùng cùng thao tác cho mọi người. Timestamp marker là thời điểm MCU nhận lệnh. Nếu đo được thời gian khí đến buồng, ghi phương pháp và timestamp theo lượt.
3. Sau exposure dùng `recover`, hoàn tất recovery theo quy trình đã duyệt, rồi `finish`, `name <mã-slot>` và `next`. Ghi sai lệch hoặc lý do dừng trong notes. Giữ metadata, raw và event log nguyên bản. COMPLETE và finalized lần lượt xác nhận trạng thái quy trình và trạng thái xuất file.
4. Bind UUID và SHA-256 raw vào manifest rời. Ví dụ `DEV01-02` là slot người và `DEV01-01` là blank. Thay placeholder bằng UUID đầy đủ. Dùng cờ xác nhận đồng ý sau khi kiểm tra hồ sơ.

```powershell
& $pilotPython -B -m scripts.prepare_dsrm_pilot bind --plan "$pilotDir/DEV01.plan.json" --bindings "$pilotDir/DEV01.bindings.json" --data data/hardware --slot DEV01-01 --trial '<UUID blank>'
& $pilotPython -B -m scripts.prepare_dsrm_pilot bind --plan "$pilotDir/DEV01.plan.json" --bindings "$pilotDir/DEV01.bindings.json" --data data/hardware --slot DEV01-02 --trial '<UUID lượt người>' --consent-confirmed
& $pilotPython -B -m scripts.prepare_dsrm_pilot check --plan "$pilotDir/DEV01.plan.json" --bindings "$pilotDir/DEV01.bindings.json" --data data/hardware --output "$pilotDir/DEV01.collection_check.json"
```

## Đọc kết quả kiểm tra

- `BLOCKED_REAL_ACQUISITION` là lịch chưa có lượt thật được gắn.
- `INCOMPLETE_OR_INVALID_EXPORTS` ghi slot thiếu hoặc lỗi. Kiểm tra nguồn hoặc ghi lý do, không thay slot dựa trên điểm match. Các điều kiện gồm mode HARDWARE, SHA-256, finalized, ngày/phiên, thứ tự, nguồn START quality, marker và thời điểm EXPOSE.
- `COLLECTION_VALIDATED` xác nhận manifest và điều kiện file. Công cụ xuất median nền, MAD, slope và residual recovery từng lượt. Đánh giá warm-up, dư lượng, trễ khí và lưu lượng dựa trên control và phép đo thiết bị. Nếu ghi thêm standard được dự án xác nhận an toàn hoặc blank ngoài lịch, lưu provenance riêng và liên kết với phiên.

Khóa manifest thật và kiểm tra phân tách development/holdout trước khi chạy benchmark D1/D3/D4/D2/Fixed Z/raw. Quyết định mở hiệu chuẩn thuộc một vòng riêng sau khi có bằng chứng mới. Hiện chưa thu pilot thật trong vòng audit này.
