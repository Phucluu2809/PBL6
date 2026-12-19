from pathlib import Path
from collections import Counter
from html import escape as esc
import json
base=Path(__file__).resolve().parent
def read(n): return json.loads((base/n).read_text(encoding='utf8'))
data=read('scores.json')
old=read('classic_scores.json')
q={x['uuid']:x for x in data['cases'] if x['time'].startswith('2026-12-18')}
assert len(q)==7
truth=[x['person'] for x in q.values()]
names={'mix':'T11 + T12 · 10 người','dec':'T12 · 8 người','matched':'T11 + T12 · 8 người','demo':'04/12 · 3 người'}
counts={'mix':146,'dec':41,'matched':126,'demo':3}
bank={k:{} for k in names}
def add(k,n,records,source,key):
    a=[x for x in records if x['uuid'] in q]
    m={x['uuid']:x for x in a}
    assert len(a)==len(m)==7 and all(m[u]['truth']==q[u]['person'] for u in q)
    pred=[m[u][key] for u in q]
    hits=[i for i in range(7) if pred[i]==truth[i]]
    assert n not in bank[k]
    bank[k][n]=(len(hits),len(set(truth[i] for i in hits)),source,pred)
    return len(hits)
for r in data['results']:
    score=add(r['tag'],r['name'],r['records'],f"Học · {r['train']} mẫu · {r['people']} người",'candidate')
    assert score==r['test']['top']
for k,models in old.items():
    for n,a in models.items():
        add(k,n,a,('Học T11' if n.startswith('V') else 'Bản gốc')+f' · đăng ký {counts[k]} mẫu','pred')
assert [len(b) for b in bank.values()]==[120,120,120,13]
s="""<!doctype html><html lang="vi"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>RoboNose | Top-1 ngày 18/12/2026</title>
<style>body{font:16px/1.5 system-ui;color:#163448;background:#f3f6f8;margin:3vw auto;width:94%;max-width:1380px}h1{font-size:clamp(26px,4vw,44px);line-height:1.15}h2{margin-top:32px}p{max-width:920px}section{overflow:auto;max-height:74vh;border-radius:10px}table{width:100%;border-spacing:0;background:white;font-size:14px}td,th{padding:9px;text-align:center;border-bottom:1px solid #e5ebed;white-space:nowrap}th{position:sticky;top:0;background:#163448;color:white}td:nth-child(2){text-align:left;font-weight:600}.ok{color:#00634f;background:#d6f5e8;font-weight:bold}a{color:#006b62;margin-right:20px;display:inline-block}input{padding:10px;font:inherit;width:min(85%,340px)}small{color:#486477}tr:hover{background:#edf5ff}@media print{section{max-height:none;overflow:visible}table{font-size:9px}td,th{padding:3px}input,nav{display:none}th{position:static;color:black}tr{break-inside:avoid}@page{size:A4 landscape}}</style>
<small>ROBONOSE &nbsp; / &nbsp; KIỂM TRA NGÀY 18/12/2026</small>
<h1>Top-1 cao nhất đạt 3/7 lượt (42,9%)</h1>
<p>Chấm đúng khi tên đứng đầu trùng nhãn thật, kể cả khi bước xác minh sau đó từ chối. Mỗi lượt tính một điểm. Dương và Tài mỗi người có 2 lượt, Phúc có 3 lượt. Nếu luôn đoán Phúc cũng đạt 3/7. Không cấu hình nào vượt mốc này.</p>
<p>Cột “Số người đúng” đếm số người được đoán đúng ít nhất một lần. Các cấu hình bằng điểm đồng hạng. Trong cùng hạng, cấu hình nhận ra nhiều người hơn được hiển thị trước. Dấu ✓ đánh dấu lượt đúng.</p>
<section><table><thead><tr><th>Bộ dữ liệu</th><th>Cấu hình</th><th>3/7</th><th>2/7</th><th>1/7</th><th>0/7</th><th>Top-1 trung bình</th></tr></thead><tbody>"""
for k,b in bank.items():
    c=Counter(x[0] for x in b.values())
    avg=sum(x[0] for x in b.values())/len(b)/7
    print(k,c,avg)
    s+=f'<tr><td>{names[k]}</td><td>{len(b)}</td>'+''.join(f'<td>{c[i]}</td>' for i in (3,2,1,0))+f'<td>{avg:.1%}</td></tr>'
s+='</tbody></table></section>'
def compare(k):
    diff=[x[0]-bank['dec'][n][0] for n,x in bank[k].items()]
    return sum(v>0 for v in diff),sum(v<0 for v in diff),diff.count(0)
a,b,c=compare('matched')
print(compare('mix'),compare('matched'))
s+=f'<p><b>So cùng 8 người</b> · Trong 120 cặp, bộ gộp thắng {a}, riêng T12 thắng {b}, hòa {c}. Với 13 cấu hình cũ, tháng ở tiêu đề chỉ bộ đăng ký. Với 107 cấu hình còn lại, tháng chỉ bộ huấn luyện. Nhóm cần pha phục hồi có ít mẫu hơn. Bảng 3 người dùng một mẫu đăng ký mỗi người và được tách riêng.</p>'
s+='<nav>'+''.join(f'<a href="#{k}">{title}</a>' for k,title in names.items())+'</nav><p><input type="search" placeholder="Tìm model trong cả bốn bảng" aria-label="Tên model" oninput="for(const r of document.querySelectorAll(\'tr[data-name]\'))r.hidden=!r.dataset.name.includes(this.value.trim().toLowerCase())"></p>'
for k,models in bank.items():
    s+=f'<h2 id="{k}">{names[k]}</h2><section><table><thead><tr><th>Hạng</th><th>Model</th><th>Nguồn</th><th>Đúng</th><th>Số người đúng</th>'
    s+=''.join(f"<th>{x['person']}<br>{x['time'][11:19]}</th>" for x in q.values())+'</tr></thead><tbody>'
    for n,(score,people,source,pred) in sorted(models.items(),key=lambda t:(-t[1][0],-t[1][1],t[0])):
        rank=1+sum(x[0]>score for x in models.values())
        s+=f'<tr data-name="{esc(n.lower())}"><td>{rank}</td><td>{esc(n)}</td><td>{source}</td><td>{score}/7</td><td>{people}/3</td>'
        for p,t in zip(pred,truth):
            s+=f'<td class="ok">✓ {esc(t)}</td>' if p==t else '<td>'+esc(p or 'Đồng điểm')+'</td>'
        s+='</tr>'
    s+='</tbody></table></section>'
s+='<p>Nguồn từ scores.json và classic_scores.json, đối chiếu bằng UUID. Không tính mẫu không khí và người lạ khác ngày. Kết quả chỉ mô tả 7 lượt đã đo, chưa đánh giá khả năng từ chối người lạ hoặc hiệu quả trên ngày mới.</p></html>'
assert s.count('<tr data-name=')==373 and s.count('class="ok"')==sum(x[0] for b in bank.values() for x in b.values())
(base/'top1_18_12.html').write_text(s,encoding='utf8')

