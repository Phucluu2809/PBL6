# RoboNose · Slope

Cấu hình đối chứng Slope thuộc nhóm Dec.

[Gói chạy riêng](../variants/Slope.zip) · [So với các model khác](../README.md)

D = Dương, P = Phúc, T = Tài. Số sau chữ là lần đo trong phiên. Mũi tên từ mẫu thật đến người được dự đoán.

|Buổi|Cách chọn|Chuẩn|Đúng|Dự đoán|Lỗi|
|---|---|---|---|---|---|
|4/12|Chuẩn đầu, đủ lượt|D1 P1 T1|1/4|D2→T, P2→D, T2→T, T3→P|D2→T, P2→D, T3→P|
|4/12|Chuẩn đầu, lượt cuối|D1 P1 T1|0/3|D2→T, P2→D, T3→P|D2→T, P2→D, T3→P|
|4/12|Q cao nhất, lượt cuối|D1 P1 T1|0/3|D2→T, P2→D, T3→P|D2→T, P2→D, T3→P|
|4/12|L2, lượt cuối|D1 P1 T1|0/3|D2→T, P2→D, T3→P|D2→T, P2→D, T3→P|
|18/12|Chuẩn đầu, đủ lượt|D1 P1 T1|0/3|D2→T, P3→T, T2→P|D2→T, P3→T, T2→P|
|18/12|Chuẩn đầu, lượt cuối|D1 P1 T1|0/3|D2→T, P3→T, T2→P|D2→T, P3→T, T2→P|
|18/12|Q cao nhất, lượt cuối|D1 P1 T1|0/3|D2→T, P3→T, T2→P|D2→T, P3→T, T2→P|
|18/12|L2, lượt cuối|D1 P1 T1|0/3|D2→T, P3→T, T2→P|D2→T, P3→T, T2→P|
|19/12|Chuẩn đầu, đủ lượt|D1 P1 T1|2/6|D2→P, P2→P, P3→T, D3→P, P4→P, T2→P|D2→P, P3→T, D3→P, T2→P|
|19/12|Chuẩn đầu, lượt cuối|D1 P1 T1|1/3|D3→P, P4→P, T2→P|D3→P, T2→P|
|19/12|Q cao nhất, lượt cuối|D2 P3 T1|1/3|D3→D, P4→D, T2→P|P4→D, T2→P|
|19/12|L2, lượt cuối|D2 P2 T1|1/3|D3→D, P4→D, T2→D|P4→D, T2→D|

## Chọn chuẩn L2 ở từng thời điểm còn đủ ba người để thử

Cả hai cột điểm chấm đúng cùng truy vấn sau lúc khóa. Các dòng chia sẻ mẫu đo.

|Buổi|Lượt đăng ký|Chuẩn L2|Chuẩn đầu|L2|Dự đoán L2|
|---|---|---|---|---|---|
|4/12|3|D1 P1 T1|1/4|1/4|D2→T, P2→D, T2→T, T3→P|
|18/12|4|D1 P1 T1|0/3|0/3|D2→T, P3→T, T2→P|
|19/12|3|D1 P1 T1|2/6|2/6|D2→P, P2→P, P3→T, D3→P, P4→P, T2→P|
|19/12|4|D2 P1 T1|2/5|2/5|P2→P, P3→T, D3→D, P4→D, T2→P|
|19/12|5|D2 P2 T1|1/4|1/4|P3→T, D3→D, P4→D, T2→D|
|19/12|6|D2 P2 T1|1/3|1/3|D3→D, P4→D, T2→D|

## Chạy thử sau giải nén

Dùng Python 3.11 có thư viện trong requirements.txt. Thay các tên trong dấu ngoặc kép bằng đường dẫn tới thư mục lượt đo. Lặp --ref cho người có nhiều mẫu đăng ký. Nếu chọn chuẩn thủ công thì bỏ --policy L2 và chỉ nhập một chuẩn mỗi người.

```powershell
python -B -X utf8 recognize.py --policy L2 --ref D "D1" --ref D "D2" --ref P "P1" --ref P "P2" --ref T "T1" --query "Test1"
```

SHA256 của ZIP là `4dc8cca1d770e15fc80d4dbaaaa68e36ab1741e4e035140bff26a5c9e8c5314c`.
