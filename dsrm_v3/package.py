from pathlib import Path
import json,hashlib,zipfile,collections,html
here=Path(__file__).resolve().parent
root=here.parent
def read(p):return json.loads(p.read_text(encoding='utf8'))
d=read(here/'scores.json')
assert d['lock']==hashlib.sha256((here/'selection.json').read_bytes()).hexdigest()
leaders=read(here/'selection.json')['leaders']
labels={'mix':'T11 + T12 · 10 người','dec':'T12 · 8 người','matched':'T11 + T12 · 8 người'}
rows=d['results']
assert len({(r['tag'],r['name']) for r in rows})==321
s="""<!doctype html><html lang="vi"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>RoboNose | Kết quả nhận diện</title>
<style>body{margin:auto;padding:3vw;max-width:1180px;color:#162f3a;background:#f6f8f8;font:16px/1.5 Segoe UI,Arial}h1{font-size:clamp(28px,4vw,46px);line-height:1.12;margin:8px 0 22px}h2{margin:30px 0 6px}p{max-width:930px}section{overflow:auto;max-height:70vh}table{border-collapse:separate;border-spacing:0;width:100%;background:white;font-size:14px;font-variant-numeric:tabular-nums}td,th{padding:9px;border-bottom:1px solid #dce6ea;text-align:right}th{position:sticky;top:0;background:#12364b;color:white}td:nth-child(2),td:nth-child(3){text-align:left;white-space:nowrap}tr:hover td{background:#ecf6fa}tr.lead td{background:#d4efe8}summary{cursor:pointer;font-weight:600;color:#00685c}details[open]{min-width:265px}small{color:#426473}input{padding:10px;font:inherit;width:min(94%,380px);border:1px solid #91aeb6;border-radius:5px}a{color:#00685c;margin-right:15px}nav{margin:18px 0}td div{font-size:13px} @media print{section{overflow:visible;max-height:none}table{font-size:10px}td,th{padding:3px}}</style>
<small>ROBONOSE / THỬ NGHIỆM NHẬN DIỆN NGƯỜI</small>
<h1>Thêm dữ liệu tháng 11 có giúp nhận diện tốt hơn?</h1>
<p><b>Không cấu hình nào xác nhận đúng quá 2/7 lượt quen.</b> Trong nhóm 8 người, F2_gate học cả hai tháng từ chối đúng 6/6 lượt lạ và chỉ xác nhận đúng hai lượt Tài. Mô hình này xếp Tài đầu cả bảy lần. Đây là quan sát sau khi xem kết quả, chưa đủ cơ sở triển khai.</p>
<p>Hai bộ chính gồm 146 lượt của 10 người và 41 lượt của 8 người. Để so cùng danh sách, đối chiếu bộ tháng 12 với bộ gộp 126 lượt đã loại Tan và Lam. T12 chỉ gồm ngày 01–04/12. Bảy lượt ngày 18/12 gồm 2 Dương, 3 Phúc, 2 Tài. Sáu lượt người ngoài thuộc Quốc, Cúc và Anh ở các ngày khác. Hai mẫu không khí không tham gia.</p>
<p><b>Màu xanh</b> đánh dấu lựa chọn đã khóa bằng kiểm tra nội bộ. Thứ tự trong bảng là xếp hạng hồi cứu theo số đúng tên cao hơn, ít sai tên hơn, từ chối đúng người ngoài nhiều hơn rồi Top-1 cao hơn. Đồng kết quả cùng hạng. Nhấn tên model để xem từng lượt và ngưỡng.</p>
<nav><a href="#mix">Gộp 10 người</a><a href="#dec">Tháng 12</a><a href="#matched">Gộp 8 người</a><a href="#rec">Cần phục hồi</a><a href="#method">Cách chấm</a></nav>
<input type="search" aria-label="Lọc tên model" placeholder="Tìm model, ví dụ F2_gate" oninput="for(const r of document.querySelectorAll('tr[data-model]'))r.hidden=!r.dataset.model.includes(this.value.trim().toLowerCase())">
"""
def key(r):
    t=r['test']
    return -t['correct'],t['wrong'],-t['outside'],-t['top']
cases={r['uuid']:r for r in d['cases']}
for rec in [False,True]:
    if rec:s+='<h2 id="rec">11 cấu hình cần trọn pha phục hồi</h2><p>Một lượt của Cúc thiếu 60 điểm phục hồi nên chỉ chấm 5 lượt lạ. Loại các lượt thiếu pha này khỏi tập học của nhóm này. Xếp riêng, không tính khi chọn model chính.</p>'
    for tag,label in labels.items():
        arr=sorted([r for r in rows if r['tag']==tag and (r['group']=='recovery')==rec],key=lambda r:(key(r),r['name']))
        q=arr[0]
        label=label.split(' ·')[0]+f" · {q['people']} người"
        s+=f'<h2 id="{tag}{int(rec) if rec else ""}">{label} · {len(arr)} cấu hình</h2><p>{q["nov"]} lượt tháng 11 và {q["train"]-q["nov"]} lượt tháng 12. Có {q["cv"]["n"]} lượt chấm được Top-1 khi giữ riêng cả ngày.</p>'
        s+='<section><table><thead><tr>'+''.join('<th>'+v+'</th>' for v in ['Hạng','Cấu hình','Tháng học','Lượt học','Top-1 nội bộ','Đúng nội bộ','Top-1 /7','Đúng /7','Sai tên /7','Từ chối nhầm /7','Từ chối lạ','Tài đứng đầu /7'])+'</tr></thead><tbody>'
        last=None
        for i,r in enumerate(arr,1):
            if key(r)!=last:rank=i
            last=key(r)
            t=r['test'];v=r['cv'];n=r['name']
            assert t['correct']+t['wrong']+t['reject']==7 and r['outsiders']==6-int(rec)
            cls='lead' if leaders[tag]==n else ''
            s+=f'<tr class="{cls}" data-model="{n.lower()}"><td>{rank}</td><td><details><summary>{n}</summary><div>Ngưỡng {v["cut"]:.6g}<br>Giờ · Nhãn / Top-1 / Kết luận</div>'
            for a in r['records']:
                c=cases[a['uuid']]
                s+=f'<div>{c["time"][11:16]} · {a["truth"]} / {a["candidate"]} / {a["call"]}</div>'
            s+='</details></td><td>'+label.split(' ·')[0]+'</td>'
            s+=''.join('<td>'+str(x)+'</td>' for x in [r['train'],str(v['top'])+'/'+str(v['n']),v['correct'],t['top'],t['correct'],t['wrong'],t['reject'],str(t['outside'])+'/'+str(r['outsiders']),t['tai']])+'</tr>'
        s+='</tbody></table></section>'
s+="""<h2 id="method">Cách chấm và giới hạn</h2>
<p>Mỗi bộ gồm 30 cấu hình DSRM trước, 24 biến thể mới, 15 Delta, 5 Multi, 3 Level và 30 cấu hình M01–M30. Một số tên tương ứng với cách tính tương đương. Chỉ so các bộ phân loại người đã chạy cùng giao thức. CNN V1–V5, Gallery Z, Fixed Z và DSRM một mẫu dùng giao thức khác nên không gộp các số cũ vào bảng này.</p>
<p>Mỗi lần kiểm tra nội bộ giữ riêng một ngày, tính lại tham số bằng phần còn lại. Với tập tháng 12 chỉ có 14/41 lượt còn người cùng tên trong phần học, thuộc Tài và Toàn. Để ước lượng ngưỡng, loại điểm người thật khi xếp hạng nội bộ, lấy điểm còn lại cao nhất và giới hạn tỷ lệ vượt ngưỡng mô phỏng ở 5%. Đây không phải cam kết tỷ lệ lọt lạ thực tế. Khác các báo cáo cũ, các model Delta, Multi và Level cũng áp dụng quy tắc này. Chọn theo số đúng sau ngưỡng nội bộ, ít sai tên, Top-1 trung bình theo người, rồi tổng Top-1. Tập ngoài dùng để báo cáo, đã được xem trong các vòng trước.</p>
<p>Top-1 đếm người thật xếp đầu trước ngưỡng. Đúng, sai tên và từ chối nhầm tính sau ngưỡng. UNKNOWN là từ chối gán tên. Biến thể gate còn yêu cầu ứng viên LRstrong đứng đầu theo RMS ở ít nhất 3/4 đoạn 30 giây. Luật này khác đồng thuận D1 và F2 trong SessionMatcher.</p>
<p>top2 lấy trung bình hai điểm cao nhất mỗi người. balanced chỉ giữ tối đa hai mẫu gần trung vị mỗi người khi xếp hạng. proto dùng trung vị theo thời gian và kênh của từng người. Cả ba dùng LRstrong. window dùng 8 đoạn 15 giây, analog chỉ giữ 4 kênh điện áp. env hồi quy Ridge theo nhiệt độ và RH nền sau khi trừ trung bình từng người trong phần học. day giảm trọng số các hướng có biến thiên lớn giữa ngày bằng hiệp phương sai OAS, không học từ phân bố ngày thử. Bốn biến thể này lấy trung bình hai điểm khoảng cách âm tốt nhất mỗi người.</p>
<p>Bộ này dùng nhiều mẫu tham chiếu cho mỗi người. Điểm là số so sánh, không phải xác suất. Không dùng để xác thực danh tính.</p></html>"""
(here/'ranking.html').write_text(s,encoding='utf8')
print(len(rows),len(s))

