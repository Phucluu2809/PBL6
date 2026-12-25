# RoboNose · Corr

Cấu hình đối chứng Corr thuộc nhóm Dec.

[Gói chạy riêng](../variants/Corr.zip) · [So với các model khác](../README.md)

D = Dương, P = Phúc, T = Tài. Số sau chữ là lần đo trong phiên. Mũi tên từ mẫu thật đến người được dự đoán.

|Buổi|Cách chọn|Chuẩn|Đúng|Dự đoán|Lỗi|
|---|---|---|---|---|---|
|4/12|Chuẩn đầu, đủ lượt|D1 P1 T1|1/4|D2→P, P2→T, T2→T, T3→P|D2→P, P2→T, T3→P|
|4/12|Chuẩn đầu, lượt cuối|D1 P1 T1|0/3|D2→P, P2→T, T3→P|D2→P, P2→T, T3→P|
|4/12|Q cao nhất, lượt cuối|D1 P1 T1|0/3|D2→P, P2→T, T3→P|D2→P, P2→T, T3→P|
|4/12|L2, lượt cuối|D1 P1 T1|0/3|D2→P, P2→T, T3→P|D2→P, P2→T, T3→P|
|18/12|Chuẩn đầu, đủ lượt|D1 P1 T1|1/3|D2→P, P3→T, T2→T|D2→P, P3→T|
|18/12|Chuẩn đầu, lượt cuối|D1 P1 T1|1/3|D2→P, P3→T, T2→T|D2→P, P3→T|
|18/12|Q cao nhất, lượt cuối|D1 P1 T1|1/3|D2→P, P3→T, T2→T|D2→P, P3→T|
|18/12|L2, lượt cuối|D1 P1 T1|1/3|D2→P, P3→T, T2→T|D2→P, P3→T|
|19/12|Chuẩn đầu, đủ lượt|D1 P1 T1|3/6|D2→D, P2→D, P3→D, D3→D, P4→D, T2→T|P2→D, P3→D, P4→D|
|19/12|Chuẩn đầu, lượt cuối|D1 P1 T1|2/3|D3→D, P4→D, T2→T|P4→D|
|19/12|Q cao nhất, lượt cuối|D2 P3 T1|1/3|D3→P, P4→P, T2→D|D3→P, T2→D|
|19/12|L2, lượt cuối|D2 P2 T1|1/3|D3→P, P4→P, T2→P|D3→P, T2→P|

## Chọn chuẩn L2 ở từng thời điểm còn đủ ba người để thử

Cả hai cột điểm chấm đúng cùng truy vấn sau lúc khóa. Các dòng chia sẻ mẫu đo.

|Buổi|Lượt đăng ký|Chuẩn L2|Chuẩn đầu|L2|Dự đoán L2|
|---|---|---|---|---|---|
|4/12|3|D1 P1 T1|1/4|1/4|D2→P, P2→T, T2→T, T3→P|
|18/12|4|D1 P1 T1|1/3|1/3|D2→P, P3→T, T2→T|
|19/12|3|D1 P1 T1|3/6|3/6|D2→D, P2→D, P3→D, D3→D, P4→D, T2→T|
|19/12|4|D2 P1 T1|2/5|0/5|P2→D, P3→T, D3→T, P4→T, T2→D|
|19/12|5|D2 P2 T1|2/4|1/4|P3→T, D3→P, P4→P, T2→P|
|19/12|6|D2 P2 T1|2/3|1/3|D3→P, P4→P, T2→P|

## Chạy thử sau giải nén

Dùng Python 3.11 có thư viện trong requirements.txt. Thay các tên trong dấu ngoặc kép bằng đường dẫn tới thư mục lượt đo. Lặp --ref cho người có nhiều mẫu đăng ký. Nếu chọn chuẩn thủ công thì bỏ --policy L2 và chỉ nhập một chuẩn mỗi người.

```powershell
python -B -X utf8 recognize.py --policy L2 --ref D "D1" --ref D "D2" --ref P "P1" --ref P "P2" --ref T "T1" --query "Test1"
```

SHA256 của ZIP là `bc9c0ecf089427869c531a8b8415ac9ea5547a6f6b6f9a7e9eb8c125f1d2c498`.
