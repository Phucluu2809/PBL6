# RoboNose · Nhận diện J3 từ hai người

## Thử nhanh khác phiên và xem kết quả trong Recovery

Trang **07 · L2** (`/l2`) dùng chế độ thử. Chọn vai trò **Chuẩn**, **Thử** hoặc **Bỏ qua** cho từng mẫu. Bộ lọc chỉ thay đổi các dòng đang hiện. Có thể lấy nhiều chuẩn cùng tên, ghép các phiên khác nhau và thử một lượt thu trước chuẩn. J3 vẫn cần ít nhất hai tên khác nhau và từ chối lượt trùng chuẩn. Kết quả khác phiên chưa được kiểm chứng để xác thực danh tính.

Để xem trước, chọn chuẩn, bật **Tự chấm lượt đang đo khi hết Exposure** và giữ tab mở. Kết quả tạm hiện ở L2 và được gửi sang bảng điều khiển đang mở cùng địa chỉ trình duyệt. Vẫn thực hiện `recover`, `finish`, đặt tên và lưu như thường. Tính năng này chỉ đọc bản sao dữ liệu của lượt phần cứng hiện tại. Không đánh dấu hoàn thành hoặc ghi đè file đo.

Với CLI, thêm `--test` sau `check`, `enroll` và `predict` khi thử linh hoạt. Bộ chuẩn tạo bằng `enroll --test` cần `predict --test`. Các lệnh mặc định vẫn áp dụng quy tắc cùng phiên ở phần bên dưới.

Chế độ thử nhận nền 40 giây, dùng trung vị 30 điểm cuối. Exposure ngắn chỉ dùng các đoạn đã thu đủ, tối đa 120 giây đầu. Điểm chất lượng cần 12 khối có dữ liệu và J3 cần ít nhất một đoạn đầy đủ. Không nội suy điểm thiếu. Để so sánh nhất quán, dùng cùng quy trình cho chuẩn và mẫu thử.

## Chế độ CLI mặc định

**Bản bàn giao J3 only_time + L2 · 20/12/2026 · Windows / Python 3.11**

Dùng thử trên các thư mục đo đã xuất xong trong **cùng một phiên và cùng lần khởi động thiết bị**. Mỗi người có thể cung cấp một hoặc nhiều mẫu đăng ký. Chương trình chọn đúng một chuẩn cho mỗi người, khóa các chuẩn và dự đoán từng lượt mới. Chỉ dùng để thử nghiệm có giám sát. Chương trình luôn chọn trong nhóm đã đăng ký, chưa có cách từ chối người lạ đã được kiểm chứng.

**Số người được đếm tự động theo tên trong lệnh `enroll`.** Mỗi tên mới sau `--ref` thêm một người. Lặp đúng tên để thêm mẫu cho người đó. Tên phân biệt chữ hoa, chữ thường và dấu. Chương trình bỏ khoảng trắng hai đầu tên. Nếu nhóm thay đổi, chạy lại `enroll` với cả danh sách mới và dùng tên tệp phiên khác. Một người có thể dùng `check` để xem chất lượng, chưa thể dùng `predict` để xác thực.

**Để đổi số đoạn J3, chỉ đổi số ở dòng đầu [run.py](run.py#L1).** Lưu tệp rồi chạy lại. Không cần tải thêm model hay đổi tên tệp.

```python
SO_DOAN = 55
```

| Số ghi ở dòng đầu | Số giây mỗi đoạn | Số đặc trưng |
|---:|---:|---:|
| 6 | 20 | 30 |
| 12 | 10 | 60 |
| 30 | 4 | 150 |
| **55** | **2 hoặc 3** | **275** |

Gói có một model J3 dùng chung bảng tham số theo từng khoảng thời gian. Chọn bất kỳ số nguyên từ 6 đến 120 trước khi đăng ký. Nếu đã có tệp phiên, sau khi đổi số đoạn cần tạo tệp phiên mới bằng các mẫu đăng ký ban đầu. L2 vẫn dùng 12 đoạn cố định để đánh giá chất lượng.

## Nên chọn số đoạn nào?

**Giữ 55 để bàn giao.** Cả 25 bản dưới đây đạt 8/10 với L2, gồm 4/4 ngày 04, 2/3 ngày 18 và 2/3 ngày 19. Năm bản ở dòng đầu còn đồng hạng cao nhất khi đổi chuẩn. Chọn 55 vì đây là số đoạn ít nhất trong nhóm đó.

| Số đoạn có thể nhập ở dòng 1 | L2 | Đổi chuẩn đúng thứ tự đo |
|---|---:|---:|
| 55, 56, 57, 59, 65 | 8/10 | 24/61 |
| 39, 45 | 8/10 | 23/61 |
| 6, 30, 38 | 8/10 | 22/61 |
| 11, 13, 19, 21, 25, 33, 34, 40, 43, 47, 51, 60 | 8/10 | 21/61 |
| 14, 15, 18 | 8/10 | 20/61 |

61 trường hợp dùng lại các lượt đã đo. Khi giữ chuẩn đầu và thử tất cả lượt sau đó, cả 115 bản cùng đạt 6/13. [Xem đủ 115 bản](results/115_cau_hinh.md).

**Mã nguồn trong thư mục giải nén** gồm [run.py](run.py#L1) để chỉnh số đoạn và chạy, [j3/calibration.py](j3/calibration.py) để chia tín hiệu, [j3/parameters.py](j3/parameters.py) để lấy tham số, [j3/quality.py](j3/quality.py) để chọn chuẩn và [j3/pairwise_model.py](j3/pairwise_model.py) để so cặp. Tệp [model/J3.json](model/J3.json) lưu tham số, không cần sửa.

**Kết quả kiểm tra nhóm ba người** với L2 là 8/10 lượt trên ba buổi đã có. Với chuẩn đầu, J3 đúng 6/13. Phiên ngày 19 chỉ đúng 2/3 ở ba lượt cuối dù dùng L2. Không cam kết 3/3 ở buổi mới. Xem [kết quả và từng lỗi](KIEM_NGHIEM.md), [kiến trúc chi tiết](KIEN_TRUC.md) và [bảng đầy đủ 115 cấu hình](results/115_cau_hinh.md).

![Sơ đồ đăng ký và nhận diện](images/kien_truc.png)

## 1. Cài đặt và tự kiểm tra

Giải nén ZIP, mở thư mục chứa `run.py` bằng VS Code và mở Terminal PowerShell tại đó. Cần Python 3.11 và NumPy. Không cần GPU, PyTorch, mã nguồn dự án gốc hay kết nối USB để chạy phần nhận diện. Nếu máy đã có môi trường Python 3.11 với NumPy 2.4.6, có thể gán `$py` bằng đường dẫn tới python.exe của môi trường đó rồi chuyển sang bước kiểm tra.

```powershell
py -3.11 -m venv .venv
$py = ".\.venv\Scripts\python.exe"
& $py -m pip install -r requirements.txt
```

Bước cài thư viện cần Internet hoặc kho gói nội bộ. Các lần mở PowerShell mới chỉ cần gán lại `$py`. Không cần kích hoạt môi trường bằng script.

```powershell
$py = ".\.venv\Scripts\python.exe"
& $py -B -X utf8 run.py verify
& $py -B -X utf8 run.py demo
& $py -B -X utf8 test_handoff.py
```

- `verify` kiểm tra mã băm của model và khả năng tạo đủ 115 cách chia đoạn. Ở cấu hình mặc định phải thấy `segments = 55`, `features = 275`, `checked = 115`, `status = OK`.
- `demo` sinh tín hiệu **mô phỏng** trong bộ nhớ. Mặc định có A, B, C. Thử nhóm 5 người bằng `& $py -B -X utf8 run.py demo --people 5`. Tùy chọn này chỉ dùng khi mô phỏng. Không tạo tệp dữ liệu thu thật.
- `test_handoff.py` chạy 12 kiểm thử độc lập. Kết quả cuối phải là `OK`. Đây là kiểm tra phần mềm. Độ chính xác trên mẫu thật được báo riêng.

## 2. Chuẩn bị một buổi đo

1. Dùng chương trình thu hiện có để ghi lượt đo trên ESP32-S3. Gói này không mở COM, không điều khiển bơm hoặc van và không thay đổi quy trình thu.
2. Nếu mỗi người có 3–4 lượt, dành 2 lượt đầu làm ứng viên đăng ký và giữ 1–2 lượt sau để thử. Đo xong **toàn bộ** nhóm đăng ký trước khi bắt đầu nhóm thử. Nếu chỉ có hai lượt mỗi người, dùng một lượt đăng ký và một lượt thử.
3. Chỉ đưa đúng mẫu người đã xác nhận vào nhóm đăng ký. Không đưa blank, mẫu cà phê hay lượt chưa rõ danh tính vào nhóm này. Phần mềm không đọc tên thư mục để suy ra danh tính.
4. Giữ nguyên tệp gốc. Mỗi đường dẫn truyền vào là **thư mục một lượt**, bên trong có `metadata.json` và `raw.csv`. Không trỏ tới thư mục ngày, thư mục phiên hoặc riêng tệp CSV.
5. Dữ liệu đích là `robonose.dataset.v1`, HARDWARE, COMPLETE, export_finalized, PWM 80%, khí SAMPLE và profile `s3_bringup_300_100_t2h2p4.v1` ở BASELINE và EXPOSURE. Cần 60 điểm nền, 120 điểm tiếp xúc ở nhịp khoảng 1 Hz. Dữ liệu kiểm nghiệm có 90–91 điểm WAIT_EXPOSURE. J3 và L2 không dùng trực tiếp WAIT hay RECOVERY, nhưng thay đổi thời lượng và thao tác có thể ảnh hưởng tín hiệu. Chưa kiểm chứng quy trình thu khác.

## 3. Dùng trên dữ liệu thật

### 3.1. Khai báo đường dẫn

Thay các đường dẫn ví dụ bên dưới bằng thư mục thật. A, B, C là ba nhãn do người vận hành đặt. Đổi A, B, C trong lệnh đăng ký thành tên mong muốn nếu cần. Có thể dùng đường dẫn có dấu cách và tiếng Việt.

```powershell
$py = ".\.venv\Scripts\python.exe"
$a1 = "D:\DuLieu\Phien01\trials\A_lan1"
$a2 = "D:\DuLieu\Phien01\trials\A_lan2"
$b1 = "D:\DuLieu\Phien01\trials\B_lan1"
$b2 = "D:\DuLieu\Phien01\trials\B_lan2"
$c1 = "D:\DuLieu\Phien01\trials\C_lan1"
$c2 = "D:\DuLieu\Phien01\trials\C_lan2"
$q1 = "D:\DuLieu\Phien01\trials\Mau_thu_01"
$q2 = "D:\DuLieu\Phien01\trials\Mau_thu_02"
$q3 = "D:\DuLieu\Phien01\trials\Mau_thu_03"
```

### 3.2. Kiểm tra tín hiệu trước khi khóa chuẩn

```powershell
& $py -B -X utf8 run.py check $a1 $a2 $b1 $b2 $c1 $c2
```

Mỗi lượt trả về `trial_id`, `Q`, `weak` và năm tỷ số `channel_Q` theo thứ tự A0, A1, A2, A3, gas. Nếu toàn bộ mẫu của một người có `weak = true`, nên kiểm tra đường khí, độ ổn định nền, cách đặt mẫu và đo thêm trước khi đăng ký nếu có thời gian. Giữ cả lượt cũ để đánh giá. Cờ yếu không đồng nghĩa nhận sai. Q cao cũng có thể nhận sai.

### 3.3. Đăng ký và lưu chuẩn

Dưới đây là hai ví dụ riêng. Chọn một lệnh phù hợp với nhóm của bạn. Với hai người, A cung cấp hai ứng viên và B cung cấp một. Với bốn người, mỗi người có một chuẩn.

```powershell
& $py -B -X utf8 run.py enroll --ref A $a1 --ref A $a2 --ref B $b1 --save nhom2.json
$d1 = "D:\DuLieu\Phien01\trials\D_lan1"
& $py -B -X utf8 run.py enroll --ref A $a1 --ref B $b1 --ref C $c1 --ref D $d1 --save nhom4.json
& $py -B -X utf8 run.py predict --session nhom4.json --query $q1
```

Dùng đúng tệp đã lưu ở bước nhận diện. Kết quả `person_count` là số người. `selection.combinations` đếm các bộ chuẩn có thể chọn sau lọc chất lượng. `selection.method` là `exact` khi xét hết hoặc `coordinate` khi tìm gần đúng trên hơn 50.000 tổ hợp. Số lượt thử tùy ý, mỗi lượt phải được đo sau toàn bộ lượt đăng ký.

Hai ví dụ tiếp theo dùng ba người.

**Cách A — cho L2 chọn trong hai ứng viên mỗi người.** Đây là cách khuyến nghị khi có đủ lượt.

```powershell
& $py -B -X utf8 run.py enroll --ref A $a1 --ref A $a2 --ref B $b1 --ref B $b2 --ref C $c1 --ref C $c2 --save phien01.json
```

**Cách B — tự chọn đúng một chuẩn mỗi người.** Chỉ chạy cách này nếu chủ động chọn chuẩn hoặc muốn tạo thêm bộ đối chiếu.

```powershell
& $py -B -X utf8 run.py enroll --ref A $a1 --ref B $b1 --ref C $c1 --save phien_dau.json
```

Mỗi lần lặp `--ref` với cùng nhãn sẽ thêm một ứng viên. Có thể đăng ký số ứng viên khác nhau giữa các thành viên. Xem `selected` để đối chiếu ID từng chuẩn và cờ yếu. `max_similarity` là độ giống cao nhất giữa hai chuẩn trong bộ đã chọn, chỉ dùng tham khảo. Đây không phải xác suất nhận đúng.

Tệp `phien01.json` lưu nhãn, ID, các đặc trưng và trọng số của các cặp chuẩn, thông tin kiểm tra toàn vẹn và danh sách các lượt đã dùng đăng ký. Không cần mở lại thư mục chuẩn khi dự đoán. Chương trình từ chối ghi đè tệp đã tồn tại. Giữ tệp phiên tại máy vận hành vì nó chứa dữ liệu nhận diện. Không gửi tệp phiên kèm gói cài đặt.

### 3.4. Nhận diện lần lượt hoặc theo nhóm

```powershell
& $py -B -X utf8 run.py predict --session phien01.json --query $q1
```

Hoặc chấm nhiều lượt mới cùng lúc và lưu phản hồi JSON bằng PowerShell.

```powershell
& $py -B -X utf8 run.py predict --session phien01.json --query $q1 --query $q2 --query $q3 | Set-Content -Encoding UTF8 -Path ket_qua_01.json
```

Để đối chiếu với cách B, chạy lại trên các lượt thử giống hệt và thay `phien01.json` bằng `phien_dau.json`. Việc chạy lại cùng một lượt không tạo thêm quan sát độc lập.

| Trường đầu ra | Cách đọc |
|---|---|
| `queries[].winner` | Nhãn thắng trong nhóm đã đăng ký |
| `votes` | K người có K(K−1)/2 cặp. Mỗi người nhận tối đa K−1 phiếu |
| `pairs` | Điểm `margin` dương nghiêng về `left`, âm về `right`. Gần 0 nghĩa là cặp khó tách |
| `rule` | Quy tắc chốt kết quả. Nếu phải dùng `hash` để phá hòa, nên đo lại |
| `weak` và `weak_refs` | Cảnh báo tín hiệu yếu cho lượt thử và các chuẩn đã khóa |

Đọc `winner` của từng truy vấn độc lập. Nhiều lượt có thể cùng dự đoán một người. Chương trình không học từ dự đoán. Nên ghi lại cả kết quả đầu và kết quả đo lại. Không dùng tỉ lệ phiếu như xác suất.

## 4. Đổi số đoạn

Ví dụ để dùng 12 đoạn, mở [run.py](run.py#L1), thay dòng đầu bằng `SO_DOAN = 12`, lưu rồi chạy `verify`. Kết quả phải có `segments = 12` và `features = 60`. Muốn dùng 30 đoạn thì thay thành `SO_DOAN = 30`. Đặt lại 55 để trở về bản bàn giao.

**Nếu đã đăng ký**, hãy chạy lại `enroll` với các thư mục đăng ký ban đầu và lưu bằng tên phiên khác. Tệp phiên cũ chỉ dùng được với tham số đã tạo ra nó. Mỗi buổi mới phải đăng ký lại dù giữ nguyên số đoạn.

## 5. Xử lý lỗi nhanh

| Hiện tượng | Cách xử lý |
|---|---|
| Không có NumPy hoặc lệnh python không chạy | Kiểm tra đường dẫn `$py` và dùng đúng trình Python đó để cài requirements |
| Không thấy metadata hoặc raw | Chọn thư mục lượt đã xuất xong. Kiểm tra tên thực sau bước đặt tên |
| Khác phiên, khác boot hoặc đo trước đăng ký | Đăng ký và thử trong cùng phiên không bị reset. Dùng lượt mới đo sau khi hoàn tất đăng ký |
| Trùng mẫu hoặc mẫu đã tham gia đăng ký | Chọn lượt thử độc lập. Mọi ứng viên L2 đã xem đều bị loại khỏi nhóm thử |
| Thiếu điểm, gas không hợp lệ, ADC chạm giới hạn hoặc sai profile | Kiểm tra hệ thu rồi đo lại. Không điền số 0 hoặc sửa raw để ép chạy |
| Sai số đoạn hoặc tệp phiên bị thay đổi | Khôi phục cấu hình hoặc đăng ký lại dưới tên mới. Giải nén lại nếu mã băm của model sai |

## 6. Thành phần bàn giao

| Thành phần | Chức năng |
|---|---|
| [SO_DOAN ở dòng 1](run.py#L1) | Chỉnh số đoạn 6–120 |
| [run.py](run.py), [test_handoff.py](test_handoff.py) | Lệnh chạy và kiểm thử mô phỏng |
| [j3/session.py](j3/session.py), [j3/quality.py](j3/quality.py) | Đọc dữ liệu, chọn chuẩn L2, khóa phiên và nhận diện |
| [j3/calibration.py](j3/calibration.py), [j3/pairwise_model.py](j3/pairwise_model.py) | Chia đoạn, chuẩn hóa và bỏ phiếu từng cặp |
| [model/J3.json](model/J3.json) | Một bảng tham số dùng chung các cách chia đoạn |
| [KIEN_TRUC.md](KIEN_TRUC.md), [KIEM_NGHIEM.md](KIEM_NGHIEM.md) | Giải thích toán học, đánh giá và giới hạn |
| [results](results/), [images](images/) | Bảng so sánh, kết quả từng truy vấn, hình kiến trúc và biểu đồ |

Không có dữ liệu đo gốc, thông tin đăng ký cá nhân, môi trường Python hay phần mềm điều khiển thiết bị trong ZIP. Các tệp kết quả dùng ký hiệu D, P, T và thứ tự lượt theo từng phiên.
