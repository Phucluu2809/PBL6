# Onset · RoboNose S3

Khai thác 40 giây tiếp xúc đầu tiên. Nhạy với việc người đo đặt mẫu sớm hay muộn.

**Bản bàn giao 23/12/2026** · Nhận diện one-shot trong nhóm đã đăng ký. Một mẫu chuẩn đại diện mỗi người. Chạy bằng Python 3.11 và NumPy 2.4.6. Tệp hiệu chuẩn nằm tại [model/J3.json](model/J3.json). Thư mục này chạy độc lập, không cần sao chép năm model còn lại.

## Dùng thử ngay

Từ thư mục này, chạy các lệnh PowerShell bên dưới. Dùng đường dẫn đến Python của dự án nếu môi trường đang mở chưa có NumPy. Chỉ cần cài requirements.txt khi tạo môi trường mới.

~~~powershell
python -B -X utf8 run.py verify
python -B -X utf8 run.py demo
python -B -X utf8 test_model.py
~~~

Demo tạo 3 người A, B, C với dữ liệu mô phỏng trong RAM. Kỳ vọng JSON có `mode = SIMULATED`, `correct = 3` và `total = 3`. Đây là kiểm tra đường chạy. Kết quả từ cảm biến thật nằm ở phần kiểm nghiệm.

Để thử dữ liệu đã thu, thay các đường dẫn ví dụ bằng thư mục từng lượt có `metadata.json` và `raw.csv`. Thư mục phiên chứa nhiều lượt không phải đầu vào của một mẫu.

~~~powershell
python -B -X utf8 run.py check "D:/mau/D1" "D:/mau/P1"
python -B -X utf8 run.py compare --ref Duong "D:/mau/D1" --ref Phuc "D:/mau/P1" --query "D:/mau/D2" --expect Duong
python -B -X utf8 run.py enroll --ref Duong "D:/mau/D1" --ref Phuc "D:/mau/P1" --save phien01.json
python -B -X utf8 run.py predict --session phien01.json --query "D:/mau/D2"
python -B -X utf8 run.py preview --session phien01.json --snapshot snapshot.json
~~~

- `compare` đăng ký và thử ngay. `enroll` lưu chuẩn để tái sử dụng. Tệp đích phải là tên mới. Tạo lại chuẩn nếu đổi model, phiên bản hoặc hiệu chuẩn.
- Lặp `--ref` với cùng tên để thêm ứng viên. Lặp `--query` để chấm nhiều lượt. Chỉ thêm `--expect` khi có đủ nhãn thật theo thứ tự. Nhãn thật dùng sau khi dự đoán.
- Chế độ thử cho phép khác ngày, khác phiên, khác lần khởi động và đảo thứ tự thu. Cần ít nhất 2 tên khác nhau. Chặn trùng UUID, nội dung hoặc tín hiệu. Không dùng lại lượt đã đưa vào đăng ký để chấm, kể cả ứng viên không được L2 chọn.

## Timeline mới · 40–40–120 + 30 giây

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


## Kiến trúc và công thức

1. [j3/session.py](j3/session.py) kiểm tra lượt HARDWARE, schema `robonose.dataset.v1`, UUID, boot, số dòng, trạng thái COMPLETE và `export_finalized = true` cho tệp đã lưu. [j3/profile.py](j3/profile.py) lấy cửa sổ theo `mono_s` so với đầu WAIT_EXPOSURE. Kiểm tra đủ 200 điểm 1 Hz, seq liên tục, sai lệch chu kỳ không quá 101 ms, đường SAMPLE và PWM 80%.
2. Dùng đúng thứ tự TGS2602 A0, MQ3 #1 A1, MQ135 #2 A2, MQ3 #2 A3, BME688 gas. Đổi bốn điện áp từ V sang mV. Với từng kênh, mốc nền là trung vị 30 giây cuối. Đáp ứng điện áp là hiệu so với nền. Đáp ứng gas là `100 × ln(R / R_nền)`. Không dùng nhiệt độ, độ ẩm, áp suất hay recovery làm đặc trưng nhận diện. Không điền số 0 khi thiếu tín hiệu.
3. [j3/quality.py](j3/quality.py) chia 120 giây thành 12 khối, đo độ lớn đáp ứng so với độ lệch chuẩn nền có mức sàn. Q là trung vị của 5 điểm kênh. L2 ưu tiên ứng viên Q ≥ 2. Nếu cả nhóm của một người yếu, lấy mẫu Q cao nhất của người đó. L2 chọn một tổ hợp đại diện có độ tương tự lớn nhất giữa hai người thấp nhất, rồi xét tương tự trung bình. Trên 50.000 tổ hợp, dùng tìm kiếm lần lượt theo từng người. Mẫu thử không tham gia chọn chuẩn.
4. [matcher.py](matcher.py) xác định bộ đặc trưng và cách chấm của **Onset**. Đây là đặc trưng tính bằng công thức với tham số hiệu chuẩn có sẵn. Thêm người bằng đăng ký lại bộ chuẩn, không cần huấn luyện mạng neural.

**Onset · 600 + 200 đặc trưng.** Nhánh chính lấy 120 giây tín hiệu, nhánh phụ lấy 40 giây đầu WAIT_EXPOSURE. Cả hai dùng cùng mốc nền và phép biến đổi gas, rồi chia cho trung vị scale của từng kênh J3 120. Dùng trung vị r của từng kênh trên từng nhánh. Margin cuối bằng 0,9 × margin mức đáp ứng + 0,1 × margin đầu WAIT. Nếu đặt mẫu muộn, nhánh phụ có thể chứa đoạn chưa tiếp xúc. Đây là biến thể duy nhất dùng riêng tín hiệu 40 giây đầu WAIT để chấm.

5. Với hai chuẩn A và B, đặt `g = |A − B|` trên từng tọa độ. Trọng số trước chuẩn hóa là `r × (0,2 + 0,8 × g / (g + 0,5))`, với r là mức lặp lại đã hiệu chuẩn. Chuẩn hóa tổng trọng số về 1. Mỗi nhánh tính khoảng cách tuyệt đối có trọng số rồi lấy `margin = (dB − dA) / (dA + dB + 10⁻¹²)`. Margin dương nghiêng về A, âm nghiêng về B.
6. So tất cả cặp và cộng phiếu. Nếu |margin| ≤ 10⁻¹², mỗi người được nửa phiếu. Khi bằng phiếu, xét tổng margin. Biến thể này bỏ qua bước khoảng cách toàn cục. Nếu vẫn hòa, dùng mã băm tín hiệu để quyết định nhất quán. Phiếu dùng giá trị chưa làm tròn.

## Gọi từ backend

Từ thư mục cha của `robonose_onset`, có thể import trực tiếp. Ví dụ sau dùng hai lượt đăng ký và một lượt truy vấn.

~~~python
import robonose_onset as model

state = model.enroll({"Duong": ["D:/mau/D1"], "Phuc": ["D:/mau/P1"]})
model.save(state, "phien01.json")
stored = model.load("phien01.json")
result = model.predict(stored, "D:/mau/D2")
print(result["winner"], result["votes"], result["pairs"])
~~~

- API công khai ở [api.py](api.py). `model.check(folder)` trả điểm Q. `model.demo()` chạy không cần dữ liệu ngoài. `model.preview(state, snapshot)` trả cùng cấu trúc nhận diện kèm `preview = true`. Khi xuất tệp xong, gọi lại `model.predict` để lấy kết quả chính thức.
- Snapshot cần `mode = HARDWARE`, `fault` rỗng, `phase` thuộc WAIT_RECOVERY, RECOVERY, WAIT_FINISH hoặc WAIT_NAME, `now` theo giây monotonic, `trial` có trial_id, started_mono_s, status ACTIVE/COMPLETE và intervals chứa mốc đầu WAIT_EXPOSURE. `history` là bản sao danh sách dòng theo schema raw, đủ BASELINE, WAIT_EXPOSURE, EXPOSURE của trial_id hiện tại. Các trường nhận diện và cảm biến phải nhất quán. Không dùng thời gian Unix cho now.
- `winner` là tên đăng ký được chọn. `votes` ghi phiếu, `pairs` ghi left, right và margin, `rule` cho biết cách phân thắng, `Q` và `channel_Q` mô tả chất lượng mẫu thử. `weak` báo Q < 2, `weak_refs` liệt kê chuẩn yếu. `cross_session` báo khác phiên, khác boot hoặc bộ chuẩn trộn nhiều nguồn.
- Luôn có người thắng khi chấm thành công. Không có ngưỡng từ chối người lạ. Không hiển thị margin hoặc Q dưới dạng phần trăm tin cậy. Tệp phiên chứa đặc trưng nhận dạng. Chỉ lưu ở backend được phân quyền. Nếu có lỗi dữ liệu, báo lý do và không tạo kết quả giả.

## Kiểm nghiệm trên dữ liệu đã thu

Giữ nguyên cùng UUID mẫu chuẩn, mẫu thử và cùng danh sách người trước và sau cắt. Cắt cả hai phía. Bộ 95 lượt gồm 60 lượt tháng 11 gộp theo ngày, 18 lượt 01–03/12 và 17 lượt 04, 18, 19, 21/12. Từng ngày có số ứng viên khác nhau. Bộ 77 loại 18 lượt trong thời gian hiệu chuẩn. Các hàng có dữ liệu trùng nhau, không cộng dồn.

Biến thể này được xây cho lịch mới. Để đối chiếu trước cắt, giữ 40 giây cuối nền, 40 giây đầu WAIT và dùng đủ 120 giây EXPOSURE đã ghi. Sau cắt, cửa sổ 120 giây bắt đầu đúng 40 giây sau đầu WAIT. Đây là phép thử đổi cửa sổ trên cùng thuật toán.

| Bộ thử | Trước cắt | Sau cắt | Đúng thành sai | Sai thành đúng |
| --- | --- | --- | --- | --- |
| Tất cả 95 lượt | 41/95 | 42/95 | 12 | 13 |
| Loại giai đoạn hiệu chuẩn | 29/77 | 33/77 | 8 | 12 |
| Tháng 11 theo ngày | 19/60 | 21/60 | 8 | 10 |
| 01–03/12 · hiệu chuẩn | 12/18 | 9/18 | 4 | 1 |
| 04, 18, 19, 21/12 | 10/17 | 12/17 | 0 | 2 |

Trên 95 lượt, Onset đạt **44,21%** sau cắt. Trong 41 lượt đúng ban đầu, 29 lượt vẫn đúng. Trên bộ 17 lượt, model đúng 12/17 sau cắt và không mất lượt nào trước đó đã nhận đúng. Trọng số nhánh phụ đã được đổi về 10% sau khi xem bộ 17 lượt nên bộ này không phải phép đánh giá độc lập.

Độ nhạy thời gian trên 17 lượt được thử bằng cách giả lập trễ 0–5 giây riêng cho nhóm chuẩn và mẫu thử. Mỗi tổ hợp dùng lại dữ liệu cũ. **22/36** tổ hợp giữ đủ 11 lượt mà J3_55 nhận đúng trên quy trình gốc. Không chấm phép dịch riêng cửa sổ ±5 giây cho Onset vì dịch sớm sẽ trùng một phần dữ liệu của nhánh WAIT.

Đối chiếu chéo ngày với 12 lượt Dương, Phúc, Tài sau cắt cho kết quả 8/12 khi dùng chuẩn cùng ngày, 4/12 khi dùng ngày trước gần nhất đủ ba chuẩn và 7/12 khi L2 chọn từ các bộ chuẩn ngày trước. Đây là 12 lượt đã nằm trong bộ gần đây.

Xem [từng ngày](results/by_day.csv), [95 lượt đối sánh](results/trials.csv) và [tóm tắt](results/summary.csv). Các tệp kết quả dùng bí danh, không kèm dữ liệu cảm biến cá nhân. Các cột kept, lost, gained và wrong_both lần lượt chỉ đúng cả hai, đúng thành sai, sai thành đúng và sai cả hai. Không cộng các tập con. Cần đánh giá trên phiên thu mới trước khi chọn model chính thức.

## Khi gặp lỗi

| Hiện tượng | Cách kiểm tra |
| --- | --- |
| Không đủ 200 dòng | Kiểm tra mốc WAIT_EXPOSURE, seq, thời gian và số dòng. Với preview phải giữ cả đoạn WAIT trong history. |
| Sai pha, PWM hoặc cảm biến | Kiểm tra đường SAMPLE, profile `s3_bringup_300_100_t2h2p4.v1`, trạng thái fresh/valid, ADC bão hòa và gas dương. Không tự sửa raw. |
| Báo trùng mẫu | Đối chiếu UUID và danh sách mọi ứng viên đăng ký. Dùng một lượt đo riêng để kiểm tra. |
| Bộ chuẩn không khớp | Đăng ký lại từ lượt gốc bằng đúng thư mục model này. |
| Kết quả thử khác báo cáo | Kiểm tra cùng chuẩn, cùng số người, thứ tự kênh và mốc đặt mẫu. Cùng một người có thể cho đáp ứng khác ở ngày khác. |
