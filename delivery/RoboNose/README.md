# RoboNose · Bộ model nhận diện trong cùng buổi

**[Tải gói tổng hợp](RoboNose_ALL.zip)** để chạy nhiều model trong một lệnh. Nếu chỉ cần một model, chọn ZIP theo tên trong bảng. Mỗi gói riêng đã có mã suy luận, các trọng số hoặc tham số cần dùng, tệp requirements.txt, README và mã băm. Không kèm mẫu đo hay môi trường Python.

**[L2 chọn chuẩn](models/L2.zip)** có thể chạy riêng. Mọi gói nhận diện cũng có sẵn tùy chọn --policy L2. Mặc định mỗi người đăng ký một mẫu. Với L2, mỗi người có thể đăng ký nhiều mẫu đã xác nhận và chỉ một mẫu được giữ để suy luận. Mọi lượt thử phải được đo sau khi hoàn tất đăng ký trong cùng phiên.

## Gallery có còn phù hợp?

Giữ Gallery làm mốc khi demo bằng một chuẩn đầu. Trên 13 lượt, Gallery, V4 và K1 đồng hạng 7/13, G đạt 6/13. K1 và Gallery cho cùng nhãn cả 13 lượt. Khi dùng L2, Gallery và G cùng đúng 6/9 ở ba lượt cuối mỗi ngày. Gallery hơn G ở Tài 3 ngày 04, G hơn Gallery ở Phúc 4 ngày 19. Cả hai cùng gọi Dương 2 và Phúc 3 ngày 18 là Tài. Siam nhận đúng cả ba lượt ngày 18.

Nếu chấm mọi lượt sau khi khóa L2 ở mốc cuối còn đủ ba người, Gallery đúng 7/10 và G đúng 6/10. Ngày 19, khóa sau 5 lượt thì G đạt 3/4 và Gallery đạt 2/4. Khóa sau 6 lượt thì Phúc 3 đã tham gia chọn chuẩn, G đạt 3/3 và Gallery 2/3. Việc thay đổi số lượt chấm có thể làm tăng điểm.

Bản đối chứng [only_time](variants/only_time.zip) đạt 7/9 hoặc 8/10 với L2, cao nhất trong lượt kiểm tra này. Đây là J3 chỉ giữ trung vị từng cửa sổ 20 giây trên 5 kênh, không dùng giờ đo. Với chuẩn đầu trên 13 lượt, bản này chỉ đạt 6/13. Nó được phát hiện sau khi so 85 cấu hình trên cùng dữ liệu nên cần kiểm tra ở phiên mới.

## Chạy nhanh

Giải nén RoboNose_ALL.zip. Mở PowerShell tại thư mục có recognize.py. Dùng Python 3.11 và thư viện liệt kê trong requirements.txt. Đổi đường dẫn ví dụ thành các thư mục chứa raw.csv và metadata.json. Không dùng dữ liệu chưa hoàn tất. Có thể bỏ --query để xem trước các chuẩn đã chọn.

```powershell
$py = "python"
& $py -m pip install -r requirements.txt
& $py -B -X utf8 recognize.py --model Gallery --model V4 --model K1 --model G --model only_time --policy L2 --ref D "D1" --ref D "D2" --ref P "P1" --ref P "P2" --ref T "T1" --query "Test1"
```

Gói riêng tự chọn model theo tên ZIP. Có thể dùng web_model_python trong configs/paths.local.json của dự án thay cho python nếu đã cài thư viện. Điểm là số thô trong mỗi model. Tên người nhận từ nhãn bạn nhập. Chỉ kiểm tra ba người đã đăng ký.

## Đọc bảng

- **Đầu đủ 13** đăng ký mẫu đầu mỗi người rồi chấm tất cả lượt sau đó.
- **Đầu cuối 9, Q cuối 9, L2 cuối 9** cùng chấm lượt cuối mỗi người trong từng phiên. Lần lượt chọn chuẩn đầu, tỷ số tín hiệu trên dao động nền cao nhất hoặc L2. Các cột theo ngày thuộc L2 cuối 9.
- **L2 đủ 10** chấm mọi lượt sau mốc đăng ký cuối còn đủ ba người, thêm Tài 2 ngày 04.
- **Hợp giờ** chấm 61 trường hợp có đủ chuẩn trước truy vấn. **Offline** gồm 240 trường hợp, có cả chuẩn đo sau. 23 lượt đo được dùng lại, các phép thử không độc lập.

## 17 model chính và L1

|ZIP|Phiếu|Đầu đủ 13|Đầu cuối 9|Q cuối 9|L2 ngày 04|L2 ngày 18|L2 ngày 19|L2 cuối 9|L2 đủ 10|Hợp giờ|Offline|
|---|---|---|---|---|---|---|---|---|---|---|---|
|[Gallery](models/Gallery.zip)|[Chi tiết](cards/Gallery.md)|7/13|5/9|6/9|3/3|1/3|2/3|6/9|7/10|34/61|114/240|
|[V4](models/V4.zip)|[Chi tiết](cards/V4.md)|7/13|4/9|5/9|2/3|1/3|2/3|5/9|6/10|31/61|117/240|
|[Siam](models/Siam.zip)|[Chi tiết](cards/Siam.md)|6/13|5/9|5/9|1/3|3/3|2/3|6/9|6/10|25/61|69/240|
|[Proto](models/Proto.zip)|[Chi tiết](cards/Proto.md)|6/13|4/9|5/9|2/3|1/3|2/3|5/9|6/10|30/61|113/240|
|[Multi](models/Multi.zip)|[Chi tiết](cards/Multi.md)|5/13|4/9|3/9|1/3|1/3|1/3|3/9|4/10|24/61|62/240|
|[Near](models/Near.zip)|[Chi tiết](cards/Near.md)|3/13|2/9|2/9|1/3|0/3|1/3|2/9|3/10|21/61|64/240|
|[Fusion](models/Fusion.zip)|[Chi tiết](cards/Fusion.md)|4/13|2/9|2/9|0/3|1/3|2/3|3/9|4/10|24/61|99/240|
|[D](models/D.zip)|[Chi tiết](cards/D.md)|5/13|4/9|3/9|1/3|1/3|1/3|3/9|4/10|23/61|59/240|
|[E](models/E.zip)|[Chi tiết](cards/E.md)|5/13|4/9|4/9|2/3|1/3|3/3|6/9|7/10|28/61|115/240|
|[F](models/F.zip)|[Chi tiết](cards/F.md)|5/13|5/9|4/9|2/3|1/3|2/3|5/9|5/10|21/61|74/240|
|[G](models/G.zip)|[Chi tiết](cards/G.md)|6/13|4/9|5/9|2/3|1/3|3/3|6/9|6/10|30/61|116/240|
|[J3](models/J3.zip)|[Chi tiết](cards/J3.md)|5/13|5/9|5/9|3/3|2/3|0/3|5/9|5/10|13/61|67/240|
|[K1](models/K1.zip)|[Chi tiết](cards/K1.md)|7/13|5/9|6/9|3/3|1/3|2/3|6/9|7/10|35/61|116/240|
|[K2](models/K2.zip)|[Chi tiết](cards/K2.md)|6/13|4/9|4/9|2/3|1/3|2/3|5/9|6/10|30/61|121/240|
|[K2_mix](models/K2_mix.zip)|[Chi tiết](cards/K2_mix.md)|6/13|5/9|6/9|3/3|1/3|2/3|6/9|7/10|33/61|113/240|
|[K3](models/K3.zip)|[Chi tiết](cards/K3.md)|5/13|4/9|3/9|1/3|1/3|2/3|4/9|4/10|25/61|101/240|
|[K3_prior](models/K3_prior.zip)|[Chi tiết](cards/K3_prior.md)|5/13|5/9|6/9|3/3|1/3|2/3|6/9|6/10|28/61|113/240|
|[L1](models/L1.zip)|[Chi tiết](cards/L1.md)|3/13|3/9|3/9|1/3|1/3|1/3|3/9|3/10|15/61|52/240|

## 67 cấu hình đối chứng và biến thể

|ZIP|Phiếu|Đầu đủ 13|Đầu cuối 9|Q cuối 9|L2 ngày 04|L2 ngày 18|L2 ngày 19|L2 cuối 9|L2 đủ 10|Hợp giờ|Offline|
|---|---|---|---|---|---|---|---|---|---|---|---|
|[Amp](variants/Amp.zip)|[Chi tiết](cards/Amp.md)|7/13|4/9|5/9|2/3|1/3|2/3|5/9|6/10|31/61|117/240|
|[Corr](variants/Corr.zip)|[Chi tiết](cards/Corr.md)|5/13|3/9|2/9|0/3|1/3|1/3|2/9|3/10|22/61|71/240|
|[DTW](variants/DTW.zip)|[Chi tiết](cards/DTW.md)|4/13|4/9|3/9|1/3|1/3|1/3|3/9|3/10|20/61|67/240|
|[D_base](variants/D_base.zip)|[Chi tiết](cards/D_base.md)|5/13|4/9|3/9|1/3|1/3|1/3|3/9|4/10|24/61|62/240|
|[D_drift](variants/D_drift.zip)|[Chi tiết](cards/D_drift.md)|5/13|4/9|3/9|1/3|1/3|1/3|3/9|4/10|26/61|67/240|
|[D_no_A0](variants/D_no_A0.zip)|[Chi tiết](cards/D_no_A0.md)|5/13|4/9|3/9|1/3|1/3|2/3|4/9|5/10|26/61|70/240|
|[D_no_A1](variants/D_no_A1.zip)|[Chi tiết](cards/D_no_A1.md)|3/13|2/9|2/9|0/3|1/3|1/3|2/9|3/10|17/61|57/240|
|[D_no_A2](variants/D_no_A2.zip)|[Chi tiết](cards/D_no_A2.md)|3/13|2/9|2/9|0/3|1/3|1/3|2/9|3/10|15/61|52/240|
|[D_no_A3](variants/D_no_A3.zip)|[Chi tiết](cards/D_no_A3.md)|4/13|4/9|3/9|1/3|1/3|1/3|3/9|3/10|20/61|58/240|
|[D_no_Gas](variants/D_no_Gas.zip)|[Chi tiết](cards/D_no_Gas.md)|4/13|3/9|2/9|0/3|1/3|1/3|2/9|3/10|19/61|68/240|
|[D_weight](variants/D_weight.zip)|[Chi tiết](cards/D_weight.md)|5/13|4/9|3/9|1/3|1/3|1/3|3/9|4/10|23/61|59/240|
|[E_drift](variants/E_drift.zip)|[Chi tiết](cards/E_drift.md)|6/13|4/9|5/9|2/3|1/3|2/3|5/9|6/10|30/61|114/240|
|[E_weight](variants/E_weight.zip)|[Chi tiết](cards/E_weight.md)|5/13|4/9|5/9|2/3|1/3|3/3|6/9|7/10|32/61|118/240|
|[F2](variants/F2.zip)|[Chi tiết](cards/F2.md)|5/13|4/9|5/9|3/3|1/3|1/3|5/9|6/10|18/61|90/240|
|[F_change](variants/F_change.zip)|[Chi tiết](cards/F_change.md)|3/13|3/9|3/9|2/3|0/3|1/3|3/9|3/10|14/61|64/240|
|[F_exp](variants/F_exp.zip)|[Chi tiết](cards/F_exp.md)|4/13|3/9|3/9|1/3|1/3|1/3|3/9|4/10|22/61|75/240|
|[F_wait](variants/F_wait.zip)|[Chi tiết](cards/F_wait.md)|5/13|4/9|4/9|1/3|2/3|1/3|4/9|5/10|23/61|86/240|
|[G_dot](variants/G_dot.zip)|[Chi tiết](cards/G_dot.md)|6/13|4/9|5/9|2/3|1/3|3/3|6/9|6/10|29/61|113/240|
|[LR36](variants/LR36.zip)|[Chi tiết](cards/LR36.md)|5/13|4/9|4/9|2/3|1/3|1/3|4/9|4/10|23/61|88/240|
|[NN36](variants/NN36.zip)|[Chi tiết](cards/NN36.md)|6/13|5/9|5/9|3/3|1/3|2/3|6/9|6/10|25/61|97/240|
|[RH](variants/RH.zip)|[Chi tiết](cards/RH.md)|5/13|4/9|4/9|2/3|2/3|0/3|4/9|5/10|14/61|72/240|
|[RawChannel](variants/RawChannel.zip)|[Chi tiết](cards/RawChannel.md)|4/13|3/9|3/9|1/3|1/3|1/3|3/9|3/10|20/61|77/240|
|[RawCorr](variants/RawCorr.zip)|[Chi tiết](cards/RawCorr.md)|6/13|4/9|3/9|1/3|2/3|1/3|4/9|5/10|23/61|83/240|
|[RawDTW](variants/RawDTW.zip)|[Chi tiết](cards/RawDTW.md)|3/13|3/9|3/9|2/3|0/3|2/3|4/9|4/10|18/61|58/240|
|[RawNear](variants/RawNear.zip)|[Chi tiết](cards/RawNear.md)|2/13|2/9|2/9|1/3|0/3|2/3|3/9|3/10|18/61|65/240|
|[RawNorm](variants/RawNorm.zip)|[Chi tiết](cards/RawNorm.md)|4/13|4/9|4/9|2/3|1/3|1/3|4/9|4/10|21/61|97/240|
|[RawScale](variants/RawScale.zip)|[Chi tiết](cards/RawScale.md)|7/13|5/9|5/9|3/3|1/3|2/3|6/9|7/10|29/61|112/240|
|[RawShape](variants/RawShape.zip)|[Chi tiết](cards/RawShape.md)|4/13|4/9|4/9|2/3|1/3|2/3|5/9|5/10|17/61|57/240|
|[RawWaitScale](variants/RawWaitScale.zip)|[Chi tiết](cards/RawWaitScale.md)|6/13|5/9|5/9|3/3|1/3|2/3|6/9|7/10|28/61|114/240|
|[RawWaitShape](variants/RawWaitShape.zip)|[Chi tiết](cards/RawWaitShape.md)|5/13|4/9|3/9|1/3|1/3|1/3|3/9|3/10|19/61|91/240|
|[SVM](variants/SVM.zip)|[Chi tiết](cards/SVM.md)|6/13|5/9|5/9|3/3|1/3|2/3|6/9|6/10|25/61|97/240|
|[SVM_aug](variants/SVM_aug.zip)|[Chi tiết](cards/SVM_aug.md)|7/13|4/9|4/9|2/3|1/3|1/3|4/9|5/10|32/61|90/240|
|[Shape](variants/Shape.zip)|[Chi tiết](cards/Shape.md)|5/13|5/9|4/9|2/3|1/3|2/3|5/9|5/10|21/61|54/240|
|[Siam17](variants/Siam17.zip)|[Chi tiết](cards/Siam17.md)|6/13|5/9|5/9|1/3|3/3|1/3|5/9|5/10|25/61|72/240|
|[Siam27](variants/Siam27.zip)|[Chi tiết](cards/Siam27.md)|7/13|6/9|6/9|2/3|3/3|1/3|6/9|6/10|21/61|69/240|
|[Siam7](variants/Siam7.zip)|[Chi tiết](cards/Siam7.md)|4/13|4/9|4/9|1/3|2/3|1/3|4/9|4/10|20/61|60/240|
|[Slope](variants/Slope.zip)|[Chi tiết](cards/Slope.md)|3/13|1/9|1/9|0/3|0/3|1/3|1/9|2/10|18/61|63/240|
|[TemplateCos](variants/TemplateCos.zip)|[Chi tiết](cards/TemplateCos.md)|4/13|4/9|3/9|1/3|1/3|1/3|3/9|3/10|20/61|66/240|
|[TemplateSVM](variants/TemplateSVM.zip)|[Chi tiết](cards/TemplateSVM.md)|4/13|4/9|3/9|1/3|1/3|1/3|3/9|3/10|20/61|66/240|
|[Time](variants/Time.zip)|[Chi tiết](cards/Time.md)|6/13|4/9|5/9|2/3|1/3|2/3|5/9|6/10|30/61|113/240|
|[V1](variants/V1.zip)|[Chi tiết](cards/V1.md)|3/13|3/9|4/9|2/3|1/3|1/3|4/9|4/10|15/61|93/240|
|[V3](variants/V3.zip)|[Chi tiết](cards/V3.md)|5/13|4/9|3/9|1/3|1/3|2/3|4/9|4/10|25/61|101/240|
|[audit_scale](variants/audit_scale.zip)|[Chi tiết](cards/audit_scale.md)|5/13|5/9|5/9|3/3|2/3|0/3|5/9|5/10|14/61|86/240|
|[drop_amp](variants/drop_amp.zip)|[Chi tiết](cards/drop_amp.md)|5/13|5/9|4/9|2/3|2/3|0/3|4/9|4/10|14/61|65/240|
|[drop_kin](variants/drop_kin.zip)|[Chi tiết](cards/drop_kin.md)|6/13|5/9|5/9|3/3|2/3|0/3|5/9|6/10|16/61|76/240|
|[drop_rel](variants/drop_rel.zip)|[Chi tiết](cards/drop_rel.md)|5/13|5/9|5/9|3/3|2/3|0/3|5/9|5/10|13/61|89/240|
|[drop_time](variants/drop_time.zip)|[Chi tiết](cards/drop_time.md)|6/13|6/9|5/9|3/3|2/3|0/3|5/9|5/10|15/61|69/240|
|[euclidean](variants/euclidean.zip)|[Chi tiết](cards/euclidean.md)|4/13|4/9|4/9|1/3|2/3|1/3|4/9|4/10|18/61|67/240|
|[features36](variants/features36.zip)|[Chi tiết](cards/features36.md)|4/13|3/9|3/9|2/3|0/3|2/3|4/9|4/10|18/61|69/240|
|[fixed](variants/fixed.zip)|[Chi tiết](cards/fixed.md)|7/13|5/9|6/9|3/3|1/3|2/3|6/9|7/10|35/61|116/240|
|[global](variants/global.zip)|[Chi tiết](cards/global.md)|6/13|6/9|5/9|3/3|2/3|0/3|5/9|5/10|14/61|71/240|
|[median_only](variants/median_only.zip)|[Chi tiết](cards/median_only.md)|7/13|5/9|6/9|3/3|1/3|2/3|6/9|7/10|35/61|118/240|
|[no_adapt](variants/no_adapt.zip)|[Chi tiết](cards/no_adapt.md)|6/13|6/9|5/9|3/3|2/3|0/3|5/9|5/10|14/61|68/240|
|[no_repeat](variants/no_repeat.zip)|[Chi tiết](cards/no_repeat.md)|6/13|6/9|5/9|3/3|2/3|0/3|5/9|5/10|14/61|68/240|
|[only_amp](variants/only_amp.zip)|[Chi tiết](cards/only_amp.md)|5/13|5/9|6/9|3/3|2/3|1/3|6/9|6/10|18/61|94/240|
|[only_kin](variants/only_kin.zip)|[Chi tiết](cards/only_kin.md)|3/13|3/9|2/9|1/3|1/3|1/3|3/9|3/10|20/61|80/240|
|[only_rel](variants/only_rel.zip)|[Chi tiết](cards/only_rel.md)|4/13|3/9|1/9|0/3|1/3|0/3|1/9|2/10|17/61|59/240|
|[only_time](variants/only_time.zip)|[Chi tiết](cards/only_time.md)|6/13|5/9|6/9|3/3|2/3|2/3|7/9|8/10|22/61|100/240|
|[sensor_0](variants/sensor_0.zip)|[Chi tiết](cards/sensor_0.md)|5/13|5/9|4/9|2/3|2/3|0/3|4/9|4/10|16/61|87/240|
|[sensor_1](variants/sensor_1.zip)|[Chi tiết](cards/sensor_1.md)|4/13|4/9|4/9|2/3|2/3|0/3|4/9|4/10|15/61|76/240|
|[sensor_2](variants/sensor_2.zip)|[Chi tiết](cards/sensor_2.md)|5/13|4/9|5/9|2/3|2/3|1/3|5/9|6/10|18/61|86/240|
|[sensor_3](variants/sensor_3.zip)|[Chi tiết](cards/sensor_3.md)|5/13|5/9|4/9|2/3|2/3|0/3|4/9|4/10|11/61|65/240|
|[sensor_4](variants/sensor_4.zip)|[Chi tiết](cards/sensor_4.md)|5/13|5/9|5/9|3/3|2/3|1/3|6/9|6/10|16/61|69/240|
|[uniform](variants/uniform.zip)|[Chi tiết](cards/uniform.md)|6/13|6/9|5/9|3/3|2/3|0/3|5/9|5/10|12/61|66/240|
|[v4_only](variants/v4_only.zip)|[Chi tiết](cards/v4_only.md)|6/13|3/9|4/9|1/3|1/3|2/3|4/9|5/10|29/61|119/240|
|[L1_level](variants/L1_level.zip)|[Chi tiết](cards/L1_level.md)|3/13|3/9|3/9|1/3|1/3|2/3|4/9|4/10|23/61|75/240|
|[L1_shape](variants/L1_shape.zip)|[Chi tiết](cards/L1_shape.md)|3/13|3/9|3/9|1/3|1/3|1/3|3/9|3/10|13/61|48/240|

## Xác minh

Đã chạy từng ZIP riêng trên các lượt cuối ngày 19 và kiểm tra L2. Gói tổng hợp chạy lại từ raw đủ 85 × 240 = 20.400 dự đoán, khớp nhãn đã lưu. Tệp SHA256.json liệt kê mã băm các ZIP. Bộ Gallery dùng bản Z+BME dựng lại trong repo Pi cục bộ. Chưa kiểm tra phần cứng hoặc hệ thống Pi đang chạy. Không có cập nhật trọng số.
