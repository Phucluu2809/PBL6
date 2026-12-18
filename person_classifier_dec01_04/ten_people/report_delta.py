from pathlib import Path
import json
p=Path(__file__).resolve().parent/"RoboNose_Delta/classifier"
rows=json.loads((p/"results/external.json").read_text(encoding="utf8"))["rows"]
def group(name):
    return [r for r in rows if r["group"]==name]
known,outs=group("known"),group("outside")
lines=[]
for key in known[0]["outputs"]:
    top=sum(r["outputs"][key]["top1"]==r["truth"] for r in known)
    correct=sum(r["outputs"][key]["decision"]==r["truth"] for r in known)
    rejected=sum(r["outputs"][key]["decision"]=="UNKNOWN" for r in known)
    strangers=sum(r["outputs"][key]["decision"]=="UNKNOWN" for r in outs)
    lines.append((correct,strangers,top,key,f"| {key} | {top}/7 | {correct}/7 | {7-correct-rejected} | {rejected} | {strangers}/6 |"))
table="\n".join(x[-1] for x in sorted(lines,key=lambda t:(-t[0],-t[1],-t[2],t[3])))
detail=[]
for r in known:
    out=r["outputs"]["K_L3F36"]
    detail.append(f'| {r["started_at"][11:16]} | {r["truth"]} | {out["top1"]} | {out["rejection_score"]:.6f} | {out["display"]} |')
report="""# RoboNose Delta · Trừ nền trước khi nhận diện 10 người

**K_L3F36 nhận đúng 2/7 lượt người quen ngày 18/12, nhầm một lượt Phúc thành Tài và từ chối nhầm 4 lượt. Cả 6 lượt người ngoài danh sách đều bị từ chối đúng.** Hai lượt đúng đều là Tài. Chưa thể dùng hệ thống để xác thực danh tính.

[Hướng dẫn](README.md) · [Bảng xếp hạng nội bộ](RANKING.md) · [Điểm và quyết định từng lượt](results/external.json) · [Hiệu chỉnh ngưỡng](results/calibration.json)

## 1. Kết quả trên dữ liệu thật

Bảng dưới sắp theo số lần xác nhận đúng tên, rồi theo số lần từ chối đúng người ngoài và Top-1. Top-1 là ứng viên đứng đầu trước ngưỡng. Hai cột nhầm tên và từ chối nhầm chỉ tính trên 7 lượt người quen. Thứ tự này chỉ mô tả dữ liệu đã xem. Các lượt 18/12 đã được xem ở các vòng trước và cần một ngày mới để kiểm định độc lập.

| Cấu hình | Top-1 | Đúng tên sau ngưỡng | Nhầm tên | Từ chối nhầm | Từ chối đúng người ngoài |
|---|---:|---:|---:|---:|---:|
"""+table+"""

Bản cũ M15E và M25 đặt 95% và 75% trọng số khoảng cách vào mức tín hiệu tuyệt đối. Cả hai đều xếp Lam đầu tiên trên cả 7 lượt, đúng tên 0/7 sau ngưỡng và từ chối 6/6 lượt người ngoài. Các bản mới đều tính đáp ứng so với nền của chính lượt đo trước khi học. D30 và D60 chỉ trừ nền và lấy trung bình. Cả hai từ chối toàn bộ 13 lượt. K_L3F36 có kết quả tốt nhất trên 7 lượt sau ngưỡng nên được đặt đầu demo để xem lại.

## 2. Từng quyết định của K_L3F36 ngày 18/12/2026

| Giờ | Nhãn thật | Top-1 | Điểm xét | Trả về |
|---|---|---|---:|---|
"""+"\n".join(detail)+"""

Ngưỡng bản 146 lượt là 0,234574 khi làm tròn. Điểm xét thấp hơn ngưỡng và không hòa mới được nhận. Phúc lúc 16 giờ 47 có điểm xét thấp hơn cả hai lượt Tài đúng. Siết ngưỡng đơn thuần không thể loại riêng ca sai này. Một lượt Anh có điểm 0,235304, rất sát ngưỡng. Chỉ 3 người lạ và 6 lượt chưa đủ để ước lượng tỷ lệ chấp nhận nhầm ổn định.

## 3. Dữ liệu và nguyên tắc đánh giá

146 lượt đã kiểm tra của 10 người từ 07/11 đến 04/12/2026 gồm 105 lượt tháng 11 và 41 lượt tháng 12. Tài 28, Dương 19, Phúc 18, Toàn 16, Tan 15, Sơn 15, Châu 12, Tuấn 11, Huy 7 và Lam 5. Tách riêng Quốc 1, Cúc 2 và Anh 3 làm người lạ. Ngày 18/12 gồm Phúc 3, Dương 2 và Tài 2. Đã loại sample5 và sample6 là không khí. Không dùng 13 lượt kiểm tra này để khớp hệ số, tính chuẩn hóa hay chọn ngưỡng. Kiểm tra trùng UUID và SHA-256 trước khi dự đoán.

Mỗi lượt HARDWARE v1 phải hoàn tất, có đúng 60 điểm BASELINE và 120 điểm EXPOSURE trên đường SAMPLE, 1 Hz, PWM 80%, đúng profile S3, đúng ánh xạ và cờ hợp lệ. Không bù giá trị thiếu bằng 0. Không dùng RECOVERY vì 34 lượt học thiếu 60 điểm pha này. Tên tệp, tên người, giờ và phiên không làm đặc trưng. Phiên và ngày chỉ dùng để tách tập.

Bản dev học 135 lượt, 11 lượt để riêng có dữ liệu cùng người cùng phiên trong tập học. Trước ngưỡng K_L3F36 đúng 4/11, sau ngưỡng đúng 1/11. Bỏ trọn phiên trong tập phát triển, D30 và D60 đồng hạng đầu với 25/131, K_L3F36 đạt 23/131. Khi giữ riêng từng ngày, K_L3F36 đạt 25/134 (18,7%). Học tháng 11 và thử 01–04/12 đạt 10/34 (29,4%). Các số chia phiên và ngày chỉ xét Top-1 khi người cần đo đã xuất hiện trong phần học. Các lượt thiếu danh tính trong phần học được lưu ở mục missing trong [kết quả nội bộ](results/evaluation.json).

## 4. Các bước xử lý tín hiệu

Mỗi lượt có sáu chuỗi A0 TGS2602, A1 MQ3 số 1, A2 MQ135 số 2, A3 MQ3 số 2, điện trở gas BME688 và độ ẩm RH. Bốn đầu ra analog dùng V. Với K_L3F36, lấy trung vị 30 giây cuối BASELINE trên từng kênh. Tại mỗi giây EXPOSURE, lấy điện áp và RH trừ mốc tương ứng, riêng gas lấy ln(R/R nền). Giữ nguyên dấu đáp ứng. Mọi bước áp dụng giống nhau cho mẫu học và mẫu dự đoán.

Lọc light3 trên từng chuỗi đáp ứng bằng (điểm trước + 6 × điểm hiện tại + điểm sau) / 8. Giữ nguyên hai đầu, không lọc xuyên pha. Mỗi kênh lấy bốn trung vị theo đoạn 30 giây, độ trải P90 trừ P10 và hệ số dốc trên trục thời gian từ −1 đến 1. Sáu kênh cho 36 số. Bước lọc không sửa file raw.

| Mã | Mốc và biến đổi | Tóm tắt |
|---|---|---|
| D30, D60 | Trừ trung bình 30 giây cuối hoặc 60 giây nền, gas trừ trung bình ln(R) | 8 trung bình 15 giây mỗi kênh |
| V1M | Trung vị 30 giây cuối, gas ln(R/R nền) | 8 trung bình |
| L3F36 | V1M rồi lọc light3 | 36 số như mô tả trên |
| PSTD, PMAD | Trung vị sát EXPOSURE, chia theo độ lệch chuẩn hoặc MAD hiệu chỉnh của 60 giây nền | 8 trung bình |
| MSTD | Trung vị toàn nền, chia theo độ lệch chuẩn nền | 8 trung bình |
| ROB | Trung vị toàn nền, chia theo MAD hiệu chỉnh, lọc light3 | 36 số |
| LOG | Trung bình 30 giây cuối, lấy log tỷ số A0, A2, A3 và gas, trừ mốc A1 và RH | 8 trung bình |
| FUSE | Ghép LOG, MSTD, PSTD | 144 số |

PSTD, PMAD và FUSE có dùng điểm WAIT_EXPOSURE chỉ để tính mốc sát thời điểm đo. Cửa sổ 30 giây yêu cầu 24–30 điểm hợp lệ liền nhau tới sát EXPOSURE. Nếu không đủ thì quay về trung vị 30 giây cuối BASELINE. Tất cả 159 lượt có mốc sát hợp lệ. WAIT có thể đã bắt đầu tiếp xúc mẫu nên cần so sánh với mốc chỉ dùng BASELINE. Sàn mẫu số cho 4 kênh điện áp là 0,000375 V, gas log là 0,001 và RH là 0,05 điểm phần trăm. MAD hiệu chỉnh bằng 1,4826 lần trung vị độ lệch tuyệt đối quanh trung vị.

## 5. Học và từ chối người lạ

Ba vòng gồm hai đối chứng trung bình, tám biến thể tiền xử lý rồi năm bản Kernel Ridge. Chuẩn hóa từng đặc trưng bằng trung bình và độ lệch chuẩn chỉ từ phần học mỗi lần chia, sau đó chia cho căn số chiều. Bản không có tiền tố K_ xếp tên theo bình phương khoảng cách Euclid gần nhất trong từng người.

Bản K_ giữ cùng đầu vào và huấn luyện Kernel Ridge đa lớp. Ma trận G dùng exp(−khoảng cách bình phương). Giải (G + 0,2 I) α = Y với Y là nhãn one-hot. Với mỗi người, đổi đầu ra f thành d = exp(−f) để điểm thấp hơn được ưu tiên. Các điểm này không phải xác suất.

Gọi d1, d2 là hai giá trị nhỏ nhất theo người. Điểm xét là d1 × (d1 / d2)^p. Mỗi bản tự hiệu chỉnh bằng cách lần lượt bỏ một lượt và bỏ hẳn một người khỏi phần học, khớp lại chuẩn hóa và mô hình. Thử p bằng 0, 0,25, 0,5, 1, 2. Giới hạn tỷ lệ nhận nhầm người giả lạ trên tập hiệu chỉnh ở 5%, rồi ưu tiên số đúng trừ số nhầm cao nhất. K_L3F36 bản chính chọn p bằng 2. Mức 5% là mục tiêu nội bộ, không đảm bảo khi đo ở phiên khác.

## 6. Căn cứ trong dự án và kiểm tra

Đã đối chiếu ResCNN64, V2 bù độ trôi, V3 smoothing, V4 kết hợp nhiều nhánh, V5 median/light3 và đầu 36 đặc trưng, nhóm ensemble, fixed pairwise, DSRM và đặc trưng theo cửa sổ trong coffee. Chỉ kế thừa phép xử lý tín hiệu phù hợp với bài toán 10 người. Không nhập trọng số mạng hoặc kết quả của mô hình khác. Nguồn chính gồm robonose_s3/rescnn64.py, models_v3/smoothing.py, models_v5/benchmark_head_features.py, scripts/benchmark_baseline_v5.py, scripts/benchmark_learned_ensemble.py và dsrm/preprocessing.py.

Đối chiếu trực tiếp phép biến đổi của sáu cấu hình với hàm response và smooth gốc trên 159 lượt, sai lệch lớn nhất dưới 10⁻¹². [Kết quả đối chiếu](results/reference_check.json). 15 kiểm thử Python bao gồm dịch nền, đáp ứng có dấu, lọc, ngưỡng, tái tạo hệ số và tách tập. Kiểm tra JavaScript bằng Node với giao diện giả lập cho 3.600 điểm xếp hạng, 360 quyết định và 195 phép nạp cặp tệp thật. Các kiểm tra này đánh giá tính nhất quán phần mềm.

## 7. Giới hạn và hướng sửa

Độ ẩm nền trung bình 30 giây cuối nằm trong 58,2–76,8% khi học và 39,2–43,3% ngày 18/12. Trừ nền xử lý độ lệch cố định nhưng độ nhạy và hình dạng đáp ứng có thể vẫn khác theo môi trường. Chưa có phép đo đối chứng để quy kết nguyên nhân cho độ ẩm. Cả bảy ứng viên Top-1 của K_L3F36 chỉ gồm Tài và Toàn. Nới ngưỡng không thể đưa Dương hoặc Phúc lên đầu.

Ưu tiên đo lặp từng người qua nhiều phiên, xen kẽ thứ tự giữa người, cân bằng số lượt và dải độ ẩm. Ghi mẫu không khí riêng ở đầu phiên để đánh giá độ trôi. Giữ trọn một ngày mới và thêm người ngoài chưa từng xem để kiểm định sau khi cố định cấu hình. Theo dõi riêng đúng tên, từ chối nhầm và chấp nhận nhầm. Chưa đạt mục tiêu 80%.
"""
(p/"BAO_CAO.md").write_text(report,encoding="utf8")
