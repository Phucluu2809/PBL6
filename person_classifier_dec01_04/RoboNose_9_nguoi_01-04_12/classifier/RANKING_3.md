# Vòng 3 · Thăm dò sau khi xem lỗi

Xếp theo Top-1 phát triển, sau đó macro recall và Top-2. Cột 10 lượt chấm lại chỉ để phân tích. Cột này không tham gia chọn model. Các model dùng cả độ lớn tín hiệu và đáp ứng so với trung bình 30 giây cuối nền. Xem [vòng 1–2](RANKING.md) và [báo cáo](BAO_CAO.md).

| Hạng | ID | Phương pháp | Đúng phát triển | Macro F1 | Chấm lại 10 lượt | LOO | Khác phiên | Khác ngày |
|---:|---|---|---:|---:|---:|---:|---:|---:|
| 1 | M25 | nn level(01234)×0.75 + response(012345)×0.25 | 29/32 | 87.93% | 7/10 | 38/44 | 4/21 | 0/14 |
| 2 | M26 | nn level(01234)×0.5 + response(012345)×0.5 | 28/32 | 84.65% | 6/10 | 39/44 | 7/21 | 0/14 |
| 3 | M28 | robust level(01234)×0.75 + response(012345)×0.25 | 28/32 | 80.83% | 7/10 | 37/44 | 4/21 | 2/14 |
| 4 | M29 | robust level(01234)×0.5 + response(012345)×0.5 | 28/32 | 79.71% | 5/10 | 38/44 | 5/21 | 2/14 |
| 5 | M27 | nn level(01234)×0.25 + response(012345)×0.75 | 27/32 | 82.71% | 6/10 | 38/44 | 5/21 | 1/14 |
| 6 | M30 | robust level(01234)×0.25 + response(012345)×0.75 | 25/32 | 68.69% | 6/10 | 38/44 | 4/21 | 2/14 |
