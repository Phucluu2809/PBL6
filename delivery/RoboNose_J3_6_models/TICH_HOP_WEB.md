# Hướng dẫn cho Codex tích hợp vào web hiện có

## Điểm bắt đầu

Giữ cấu trúc thư mục của từng model. Thêm thư mục cha vào đường dẫn import của backend hoặc đặt các package cạnh module gọi. Có thể import cả sáu trong cùng tiến trình. Đọc README của model cần dùng trước khi sửa ứng dụng. Gói này chỉ cung cấp thư viện và CLI cục bộ. Không có server, giao diện, driver, thông tin đăng nhập hay cấu hình triển khai.

~~~python
import robonose_j3_120
import robonose_j3_55
import robonose_align
import robonose_motion
import robonose_contrast
import robonose_onset

engine = robonose_j3_120
print(engine.demo()["correct"])
~~~

`api.py` là hợp đồng công khai. `matcher.py` định nghĩa phiên bản và đặc trưng riêng. `model/J3.json` là hiệu chuẩn đóng băng, các model dùng chung nguồn tham số. `j3/` chứa bộ đọc, tiền xử lý, chọn chuẩn và đối sánh. Không import module nội bộ `j3` ở cấp toàn cục vì mỗi package đã dùng import tương đối.

## Luồng đề xuất

1. Backend ánh xạ ID lượt do giao diện chọn đến thư mục dữ liệu được phép đọc. Chỉ nhận ID hoặc đường dẫn đã được kiểm tra theo quy tắc của ứng dụng. Không thực thi chuỗi lệnh do người dùng gửi.
2. Dùng `engine.check(folder)` để lấy `trial_id`, `Q`, `weak` và `channel_Q`. Chọn ít nhất hai danh tính, mỗi người có một hay nhiều ứng viên. Dùng cùng danh sách và nhãn cho các model nếu so sánh.
3. Gọi `state = engine.enroll({"D": [folder_D1], "P": [folder_P1]})`. Tên trong ví dụ là khóa danh tính do backend cấp. Không suy nhãn từ tên thư mục. Nếu nhiều ứng viên, đọc `state["body"]["base"]["body"]["selected"]` để biết UUID và Q được chọn cho từng người. L2 chỉ giữ một đại diện mỗi người để chấm.
4. Lưu riêng từng state theo user hoặc nhóm, model, phiên bản và phiên đăng ký. Có thể giữ dict ở backend hoặc gọi `engine.save(state, path)` và `engine.load(path)`. Tệp phải là tên mới. Không dùng state của gói so sánh cũ hay state của model khác. Đăng ký lại khi đổi bộ chuẩn. Mã kiểm tra giúp phát hiện thay đổi nội dung, không thay thế quyền truy cập.
5. Khi cần xem trước, sao chép snapshot bất biến sau EXPOSURE rồi gọi `engine.preview(state, snapshot)` trong worker. Không giữ khóa acquisition, chặn heartbeat, làm chậm writer hay mở thêm chủ sở hữu COM. Gắn kết quả tạm với trial_id, model và phiên đăng ký đang dùng. Bỏ kết quả cũ nếu giao diện đã chuyển lượt.
6. Khi dữ liệu đã xuất xong, gọi `result = engine.predict(state, folder_query)`. Đánh dấu kết quả chính thức, thay kết quả tạm của đúng lượt. Không truyền nhãn thật vào hàm dự đoán. Khi chấm thử, so sánh winner với nhãn thật sau cùng.
7. Hiển thị nhãn được chọn, Q, cảnh báo, và nếu cần, phiếu cùng margin. Khi thiếu dữ liệu, giữ trạng thái chờ hoặc báo lỗi cụ thể. Không tạo nhãn khi model trả lỗi. Đây là nhận diện một trong các người đã đăng ký. Không dùng riêng kết quả này để cấp quyền hay suy ra xác suất người lạ.

## Hợp đồng dữ liệu

| Đầu vào | Nội dung |
| --- | --- |
| Thư mục lượt đã lưu | `metadata.json` và `raw.csv` UTF-8. Schema `robonose.dataset.v1`, mode HARDWARE, status COMPLETE, export_finalized true. Truyền thư mục lượt, không truyền thư mục phiên. |
| `snapshot` | Dict gồm `mode`, `fault`, `phase`, `now`, `trial`, `history`. mode HARDWARE, fault rỗng. phase thuộc WAIT_RECOVERY, RECOVERY, WAIT_FINISH hoặc WAIT_NAME. now là giây theo đồng hồ monotonic của thiết bị. |
| `snapshot["trial"]` | trial_id, status ACTIVE hoặc COMPLETE, started_mono_s và intervals. Có đúng một interval với phase WAIT_EXPOSURE và start_mono_s tính bằng giây. |
| `snapshot["history"]` | Danh sách dict như raw.csv theo thứ tự đo. Giữ cả ba pha đầu, cùng boot cho một lượt. Hàng chờ phải còn trong bộ đệm. Không dùng đồ thị đã hạ tần số làm đầu vào. |

Các trường theo dòng gồm trial_id, session_id, boot_id, mode, phase, mono_s, seq, air_path_commanded, pump_pwm_pct và profile_id. Bốn tiền tố analog theo thứ tự là `tgs2602`, `mq3_1`, `mq135_2`, `mq3_2`. Mỗi kênh cần hậu tố `_voltage_v`, `_adc_count`, `_fresh`, `_valid` và trạng thái theo schema. BME688 cần `gas_resistance_ohm`, `bme688_fresh`, `bme688_valid`, `gas_valid`, `heater_stable`, `new_data`. Giữ nguyên các trường status và quality từ nguồn. Xem bộ kiểm tra trong `j3/signals.py` và `j3/session.py`. Không nhân đôi điện áp, đổi mV trước khi chuyển cho loader, thay tên kênh cũ hay điền giá trị lỗi.

## Đầu ra và lỗi

| Trường | Cách đọc |
| --- | --- |
| model, trial_id, preview | Tên biến thể, UUID lượt và cờ tạm thời. |
| winner, votes, rule | Danh tính được chọn, phiếu của từng ứng viên và bước quyết định. |
| pairs | Mỗi phần tử gồm left, right, margin. Số dương nghiêng về left. Giá trị gần 0 là cặp khó phân biệt. |
| Q, channel_Q, weak, weak_refs | Chất lượng tổng, chất lượng từng kênh, cảnh báo mẫu thử yếu và tên chuẩn yếu. Không quy đổi thành xác suất. |
| cross_session | Có trộn phiên hoặc boot. Chế độ thử không chặn thứ tự thu hoặc khác ngày. |

Ví dụ thật từ demo nằm ở `results/demo.json` trong từng thư mục. Xử lý ValueError cho lỗi điều kiện, KeyError/TypeError cho payload thiếu hoặc sai cấu trúc và OSError cho lỗi tệp. CLI ghi JSON ra stdout khi thành công và trả mã khác 0 khi lỗi. Backend ngoài Python có thể gọi `run.py` qua tiến trình con với danh sách đối số, không cần dịch lại thuật toán. Đường dẫn Python do hệ thống tích hợp cấu hình.

## Kiểm tra sau tích hợp

- Chạy `verify`, `demo` và bộ test trong thư mục model. Demo phải trả 3/3 và mode SIMULATED.
- Đăng ký hai người và chấm một lượt khác. Kiểm tra dùng lại lượt đăng ký bị từ chối. Đổi ngày hoặc đảo thứ tự thu được phép.
- So sánh dự đoán trên cùng dữ liệu giữa API và CLI. Kiểm tra người thắng, phiếu và margin. Nếu raw đã lưu có cùng cửa sổ như snapshot, kết quả tạm và chính thức phải trùng về đối sánh.
- Kiểm tra trạng thái chờ khi chưa xong exposure, thiếu WAIT, thiếu seq, sai phiên bản chuẩn hoặc gặp lỗi cảm biến. Không tự động thay đổi bộ chuẩn khi dự đoán.

## Timeline

| Mốc từ lúc start | Pha và đường khí | Việc cần làm |
| --- | --- | --- |
| 00:00–00:40 | BASELINE · 40 s · SAMPLE | Chưa đặt mẫu. Đo nền qua đầu lấy mẫu. |
| 00:40–01:20 | WAIT_EXPOSURE · 40 s · SAMPLE | Đặt mẫu ngay khi vào WAIT và giữ ổn định. Gửi `expose` sau 40 giây. |
| 01:20–03:20 | EXPOSURE · 120 s · SAMPLE | Giữ nguyên vị trí. Khi hết pha, có thể chấm bản xem trước. |
| Từ 03:20 | WAIT_RECOVERY · SAMPLE | Gửi `recover` để chuyển sang khí lọc. |
| 03:20–03:50 dự kiến | RECOVERY · 30 s · FILTER | Có thể hiển thị dự đoán trong lúc bơm làm sạch. Model không cần dữ liệu recovery. |
| Sau recovery | WAIT_FINISH và đặt tên | `finish`, `name ...`, rồi `next`. Có thể `extend` khi cần thêm thời gian làm sạch. |

**200 giây đến lúc đủ tín hiệu, 230 giây cho cả chu trình danh định.** Bơm giữ PWM 80% trong phiên thu. Mốc trên chưa tính warm-up, chậm thao tác, chờ lệnh, đặt tên hoặc kéo dài recovery. 30 giây là thời lượng đề xuất, chưa xác nhận đủ làm sạch trong mọi điều kiện. Đây là lịch thu mục tiêu của gói model. Gói không mở COM, đổi firmware, đặt thời lượng cho thiết bị hoặc tự gửi lệnh chuyển pha. Kiểm tra cấu hình thu thực tế trước khi dùng.

Mốc `t = 0` của bộ cắt là đầu WAIT_EXPOSURE. Lấy nền ở [−40, 0), chờ ở [0, 40), tín hiệu ở [40, 160) giây. Không đếm hai lần điểm biên. Nếu WAIT gốc kéo dài 90 giây, 120 điểm tín hiệu gồm 50 điểm cuối WAIT và 70 điểm đầu EXPOSURE. Đó là mô phỏng từ dữ liệu cũ. Thời điểm đặt mẫu ngay đầu WAIT đã được xác nhận cho phiên sáng 21/12. Với những phiên khác, đặc biệt khi WAIT dài hơn 160 giây, chưa thể coi phần cắt là phép đo mới.
