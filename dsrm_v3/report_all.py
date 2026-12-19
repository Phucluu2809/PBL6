from pathlib import Path
from html import escape
import json,hashlib
D=Path(__file__).resolve().parent
def load(n):return json.loads((D/(n+'.json')).read_text(encoding='utf8'))
main=load('improve/test')
q=main['cases']
y=[r['person'] for r in q]
assert y==['Dương','Phúc','Phúc','Tài','Dương','Phúc','Tài']
tags={'mix':'T11 + T12 · 146 mẫu · 10 người','matched':'T11 + T12 · 126 mẫu · 8 người','dec':'T12 · 41 mẫu · 8 người','demo':'04/12 · đăng ký 3 người'}
def hit(p):return sum(a==b for a,b in zip(p,y,strict=True))
def row(n,p,cv='—',flag=''):
    assert len(p)==7
    nr=len({a for a,b in zip(p,y) if a==b})
    return (hit(p),nr,n,'<tr data-model="'+escape(n.lower())+'"><td>'+escape(n)+'</td><td>'+flag+'</td><td>'+cv+'</td><td><b>'+str(hit(p))+'/7</b></td><td>'+str(nr)+'/3</td>'+''.join('<td class="ok">✓ '+a+'</td>' if a==b else '<td>'+escape(a or 'Hòa')+'</td>' for a,b in zip(p,y))+'</tr>')
def table(rows):
    return '<section><table><thead><tr>'+''.join('<th>'+h+'</th>' for h in ['Cấu hình','Nhóm','CV đúng','Đúng','Số người đúng']+[r['person']+'<br>'+r['time'][11:16] for r in q])+'</tr></thead><tbody>'+''.join(r[3] for r in sorted(rows,key=lambda r:(-r[0],-r[1],r[2])))+'</tbody></table></section>'
s="""<!doctype html><html lang="vi"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>RoboNose · Kiểm tra Top-1</title>
<style>body{font:16px/1.55 system-ui;color:#17394a;background:#f4f7fa;width:94%;max-width:1440px;margin:3vw auto}p,li{max-width:970px}small{color:#476579}h1{font-size:clamp(28px,4vw,42px);line-height:1.15}section{max-height:68vh;overflow:auto;border-radius:9px}table{background:white;width:100%;font-size:14px;border-spacing:0}td,th{padding:9px;white-space:nowrap;text-align:center;border-bottom:1px solid #dde7ed}th{position:sticky;top:0;background:#183e53;color:white}td:first-child{text-align:left;position:sticky;left:0;background:#edf2f6;font-weight:bold}th:first-child{left:0;z-index:3}.ok{background:#d7f5e6;color:#065740}a,summary{color:#086659;cursor:pointer}a{margin-right:14px}summary{padding:12px}input{padding:9px;font:inherit}h2{margin-top:36px}tr:hover{background:#eff7ff}</style>
<small>ROBONOSE · ĐỐI CHIẾU NGÀY 18/12/2026</small>
<h1>4/7 là kết quả cao nhất sau khi xem test</h1>
<p><b>D3_RMS_norm</b> đúng 3/3 Phúc, 1/2 Tài và 0/2 Dương trên bộ gộp 10 người. Model chọn Phúc 5 lần. Bản được chọn bằng kiểm định theo ngày trước lần chấm này là D1_RMS_norm, chỉ đúng 1/7. Luôn đoán Phúc cũng đạt 3/7. Chưa có căn cứ thay model hiện tại.</p>
<p><b>Điều kiện đo khác rõ rệt.</b> Trung bình từng pha nền của 146 lượt học nằm trong 27,0–33,7 °C và 58,1–76,9% RH. Cả 7 lượt test nằm trong 23,6–25,7 °C và 39,2–43,4% RH. Đây là dấu hiệu cần kiểm tra, chưa xác định quan hệ nhân quả. Bù tuyến tính theo từng kênh đạt tối đa 3/7.</p>
<p><b>Đề xuất lần đo mới.</b> Giữ nguyên D1_RMS và D3_RMS_norm. Đo cùng nhóm người trong ít nhất hai điều kiện, đảo thứ tự, ghi mẫu khí xen kẽ. Đăng ký và kiểm tra ở các phiên khác nhau. Giữ riêng một ngày chưa xem, tính cả tỷ lệ đúng theo từng người.</p>
<p><a href="TONG_HOP_MODELS.html">135 cấu hình và checkpoint JSON gốc</a><a href="#mix">Gộp 10 người</a><a href="#matched">Gộp 8 người</a><a href="#dec">Tháng 12</a><a href="#demo">Ba người</a><a href="#scope">Phạm vi</a></p>
<details open><summary>Cách đọc kết quả</summary><p>✓ là lượt đứng đầu đúng tên. CV bỏ từng ngày, mẫu số chỉ gồm lượt có tên trong phần học của vòng đó. Chọn riêng trong từng đợt theo trung bình tỷ lệ đúng của từng người, sau đó tổng số đúng, rồi mức tập trung dự đoán thấp hơn. ★ là bản chọn theo CV của đợt đầu, ☆ là bản chọn trong đợt bù môi trường. Tất cả kết quả ngày 18/12 đều có tính hồi cứu.</p>
<p>RMS_norm chuẩn hóa từng mẫu đăng ký bằng điểm với người khác ở ngày khác, rồi lấy trung bình hai điểm tốt nhất mỗi người. balancedLR cân bằng theo cặp danh tính. hard tăng trọng số nhóm 25% cặp khác người gần nhất. drop0–5 lần lượt bỏ TGS2602, MQ3 số 1, MQ135 số 2, MQ3 số 2, khí BME và độ ẩm. envRMS và envNorm bù theo nhiệt độ, độ ẩm bằng Ridge trên biến thiên trong từng người.</p></details>
<input type="search" placeholder="Tìm model trong các bảng" oninput="for(const r of document.querySelectorAll('[data-model]')) r.hidden=!r.dataset.model.includes(this.value.toLowerCase().trim())">
"""
for tag,label in tags.items():
    s+=f'<h2 id="{tag}">{label}</h2>'
    if tag!='demo':
        runs=[]
        for prefix,star in [('', '★'),('weather_', '☆')]:
            test=load('improve/'+prefix+'test')
            assert test['lock']==hashlib.sha256((D/'improve'/(prefix+'lock.json')).read_bytes()).hexdigest()
            lock=load('improve/'+prefix+'lock')[tag]
            for n,r in test['results'][tag].items():
                c=lock['stats'][n]
                assert hit(r['pred'])==r['top']
                runs.append(row(n,r['pred'],str(c['top'])+'/'+str(c['n']),star if lock['pick']==n else ''))
        assert len(runs)==48
        s+='<h3>45 biến thể mới và 3 đối chứng RMS</h3>'+table(runs)
    past={**load('history_scores')[tag],**load('diagonal')[tag]}
    rows=[row(n,p) for n,p in past.items() if not n.startswith('Rescue')]
    verify=[row(n,p,flag='Sau xác minh') for n,p in past.items() if n.startswith('Rescue')]
    assert len(rows)==35 and len(verify)==80
    s+='<details><summary>35 cách chấm bổ sung · tốt nhất '+str(max(r[0] for r in rows))+'/7</summary>'+table(rows)+'</details>'
    s+='<details><summary>Adaptive Candidate Rescue · 80 tổ hợp ngưỡng và luật, tốt nhất '+str(max(r[0] for r in verify))+'/7 sau xác minh</summary>'+table(verify)+'</details>'
    if tag!='demo':
        sub=[row(n,r['pred'],flag=str(len(r['eligible']))+' người') for n,r in load('improve/enrollment')[tag].items() if isinstance(r,dict) and 'pred' in r]
        if sub:s+='<details><summary>Đăng ký 2 mẫu · cùng phiên (0) và khác phiên (1), ba seed, danh sách đủ điều kiện</summary>'+table(sub)+'</details>'
orig=load('replay30')['results']
s+='<details><summary>30 model DSRM thử nghiệm gốc · 146 mẫu</summary>'+table([row(n,[{x['uuid']:x['candidate'] for x in r['rows']}[a['uuid']] for a in q]) for n,r in orig.items()])+'</details>'
s+="""<h2 id="scope">Phạm vi và giới hạn</h2><p>Đã chạy lại bảng chính, 56 bản JSON có nội dung khác nhau, 30 bản DSRM đời đầu, V2 và các nhánh bổ sung. Các bảng có thể dùng chung model. Không cộng số dòng thành số kiến trúc độc lập. V5 pilot dùng trọng số thử nghiệm qua bộ tiền xử lý V5 hiện có. Softmin ở đây xếp hạng bằng điểm thành viên, khác giao thức cũ chỉ dùng điểm này để kiểm tra ứng viên. Rescue dùng riêng các ngưỡng từng fold cũ ngày 01–04/12. Kết quả sau xác minh không so ngang với Top-1.</p>
<p>Chưa thể chấm giao thức cần hai lần đo liên tiếp có cùng mã lần thử và xác nhận phục hồi. Nhóm 6 mẫu đăng ký mỗi người thiếu danh tính đủ điều kiện. Các script nghiên cứu chỉ có báo cáo tổng hợp và thiếu trọng số hoặc điều kiện phù hợp chưa được xác nhận lại toàn bộ. Không tính nhận diện cà phê. Bảng này đánh giá đúng tên, không chứng minh an toàn xác thực.</p>
<p><a href="improve/test.json">Kết quả mới</a><a href="improve/lock.json">CV và lựa chọn</a><a href="improve/weather_test.json">Bù môi trường</a><a href="improve/enrollment.json">Điều kiện đo</a><a href="history_scores.json">Các bản bổ sung</a></p></html>"""
(D/'TEST_ALL_18_12.html').write_text(s,encoding='utf8')
print(s.count('<tr data-model='),len(s))
