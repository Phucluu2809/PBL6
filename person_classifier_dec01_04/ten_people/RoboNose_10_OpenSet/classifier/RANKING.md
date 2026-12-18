# Xếp hạng phân loại tháng 11 và tháng 12

**Bảng chỉ tính Top-1 trước khi áp ngưỡng.** [Xem kết luận sau ngưỡng và kết quả ngày 18/12](BAO_CAO.md).

Xếp theo số đúng khi bỏ toàn bộ phiên trong 135 lượt phát triển. B00 là đối chứng chỉ dùng nền. Các cột khác để kiểm tra ảnh hưởng của cách chia. Mẫu số chỉ gồm người có ví dụ huấn luyện.

| Hạng | Model | Bỏ phiên trong tập phát triển | 11 lượt để riêng | Bỏ lượt | Bỏ phiên | Bỏ ngày | Học tháng 11, thử tháng 12 |
|---:|---|---:|---:|---:|---:|---:|---:|
| 1 | M15E | 33/131 (25.2%) | 10/11 (90.9%) | 109/146 (74.7%) | 34/141 (24.1%) | 14/134 (10.4%) | 7/34 (20.6%) |
| 2 | B00 | 29/131 (22.1%) | 6/11 (54.5%) | 106/146 (72.6%) | 27/141 (19.1%) | 13/134 (9.7%) | 6/34 (17.6%) |
| 3 | M25 | 26/131 (19.8%) | 9/11 (81.8%) | 106/146 (72.6%) | 29/141 (20.6%) | 17/134 (12.7%) | 9/34 (26.5%) |

[Báo cáo và cách đọc](BAO_CAO.md) · [Kết quả từng lượt](results/evaluation.json)
