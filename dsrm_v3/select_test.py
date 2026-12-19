"""Compare existing models only. No fitting or threshold changes."""
from pathlib import Path
from collections import Counter
import json,hashlib,zipfile,shutil
base=Path(__file__).resolve().parent
out=base/'selected_test'
out.mkdir(exist_ok=True)
read=lambda p:json.loads(p.read_text(encoding='utf8'))
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
data=read(base/'scores.json')
assert data['lock']==sha(base/'selection.json')
labels={'mix':'T11 + T12','dec':'T12','matched':'T11 + T12 (8 người)'}
bank={t:{r['name']:r for r in data['results'] if r['tag']==t} for t in labels}
assert len(bank['mix'])==107 and bank['mix'].keys()==bank['dec'].keys()==bank['matched'].keys()
def key(r):
    t=r['test']
    return t['correct'],-t['wrong'],t['outside'],t['top']
def brief(r):
    t=r['test']
    return f"{t['correct']} / {t['wrong']} / {t['outside']} / {t['top']}"
selected=set()
report={}
for tag in ('mix','matched'):
    cases={}
    for n,a in bank[tag].items():
        b=bank['dec'][n]
        assert [v['uuid'] for v in a['records']]==[v['uuid'] for v in b['records']]
        winners=[a] if key(a)>key(b) else [b] if key(a)<key(b) else [a,b]
        cases[n]=dict(keep=[r['tag'] for r in winners],metrics={r['tag']:r['test'] for r in [a,b]},group=a['group'])
        selected.update((r['tag'],n) for r in winners)
    report[tag]=cases
    print(tag,Counter(tuple(v['keep']) for v in cases.values()))
header="""<!doctype html><html lang="vi"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>RoboNose • So sánh hai bộ huấn luyện</title><style>
body{font:16px/1.5 'Segoe UI',Arial;color:#183345;max-width:1150px;margin:auto;padding:3vw;background:#f5f8fa}
h1{font-size:clamp(28px,4vw,46px);line-height:1.15}p{max-width:940px}a{color:#056655;margin-right:18px}h2{margin-top:36px}
table{border-collapse:separate;border-spacing:0;background:white;width:100%;font-variant-numeric:tabular-nums;font-size:14px}
td,th{padding:9px;border-bottom:1px solid #d6e0e6;text-align:center}th{position:sticky;top:0;background:#10394c;color:white}
td:nth-child(2){text-align:left;white-space:nowrap}tr:hover td{background:#e5f4ff}section{max-height:68vh;overflow:auto}
.best{color:#03654f;background:#e2f4ed;font-weight:600}small{color:#446173}input{padding:9px;width:min(90%,340px);font:inherit}
@media print{section{max-height:none;overflow:visible}input,nav{display:none}td,th{padding:3px}}</style>
<small>RoboNose / Đối chiếu kết quả ngoài tập học</small><h1>Tháng 11 + 12 so với riêng tháng 12</h1>
<p><b>53 cấu hình nghiêng về bộ gộp, 36 nghiêng về tháng 12 và 18 hòa.</b> Khi giữ cùng 8 người, kết quả lần lượt là 60, 26 và 21. Không có bản nào xác nhận đúng quá 2/7 lượt quen.</p>
<p>Huấn luyện đến 04/12. Test trên 7 lượt quen ngày 18/12 và 6 lượt lạ khác ngày. Nhóm cần phục hồi chỉ có 5 lượt lạ hợp lệ. Xếp theo số đúng tên cao hơn, ít sai tên hơn, từ chối đúng nhiều lượt lạ hơn rồi Top-1 cao hơn. Hòa thì giữ cả hai. Thứ hạng này dùng chính tập test để chọn bản, cần ngày mới để kiểm chứng.</p>
<nav><a href="#mix">Bảng 1 · Gộp hai tháng</a><a href="#dec">Bảng 2 · Tháng 12</a><a href="#pair">Bản giữ lại</a><a href="#fair">Cùng 8 người</a></nav>
<p><input type="search" placeholder="Tìm tên model trong cả hai bảng" aria-label="Tìm model" oninput="for(const r of document.querySelectorAll('tr[data-name]'))r.hidden=!r.dataset.name.includes(this.value.trim().toLowerCase())"></p>"""
def table(cols):
    return '<section><table><thead><tr>'+''.join('<th>'+c+'</th>' for c in cols)+'</tr></thead><tbody>'
def row(n,vals):
    return '<tr data-name="'+n.lower()+'">'+''.join('<td>'+str(v)+'</td>' for v in vals)+'</tr>'
end='</tbody></table></section>'
s=header.replace('<nav>','<nav><a href="#classic">V1–V5 · Gallery · DSRM</a><a href="#all">Top-1 tổng hợp</a>').replace('53 cấu hình','Trong 107 cấu hình có bước xác minh, 53 cấu hình')
classic=read(base/'classic_scores.json')
session=read(base/'classic_session.json')
truth={c['uuid']:c['person'] for c in data['cases'] if c['group']=='known'}
assert len(session)==13 and len(truth)==7
tops={}
for tag,models in classic.items():
    assert len(models)==13 and models.keys()==classic['mix'].keys()
    for records in models.values():
        assert len(records)==7 and {r['uuid']:r['truth'] for r in records}==truth
    tops[tag]={n:sum(r['pred']==r['truth'] for r in records) for n,records in models.items()}
def source(n):
    if n.startswith('V'):return 'T11'
    if n.startswith('DSRM'):return 'Thang đo gốc'
    if n=='Features36':return 'Đặc trưng'
    return 'V3/V4 T11 + cấu hình gốc'
s+='<h2 id="classic">13 cấu hình cũ · Top-1 trên 7 lượt ngày 18/12</h2><p>Giữ trọng số gốc. Mỗi người lấy điểm cao nhất trong các mẫu đăng ký. Cột 3 người dùng một mẫu mỗi người ngày 04/12. Các cột 10 và 8 người dùng lần lượt 146, 41 và 126 mẫu. So hai cột 8 người để giữ cùng danh sách. Top-1 chỉ xét tên đứng đầu trước xác minh.</p>'
s+=table(['Hạng gộp','Model','Nguồn model','T11+12 · 10 người','T12 · 8 người','T11+12 · 8 người','04/12 · 3 người','Giữ bộ đăng ký chính'])
kept={}
for n in sorted(tops['mix'],key=lambda n:-tops['mix'][n]):
    a,b=tops['mix'][n],tops['dec'][n]
    kept[n]=[k for k in ('mix','dec') if tops[k][n]==max(a,b)]
    s+=row(n,[1+sum(v>a for v in tops['mix'].values()),n,source(n),*[f'{tops[k][n]}/7' for k in ('mix','dec','matched','demo')], 'Cả hai' if a==b else labels[kept[n][0]]])
s+=end
s+='<h3>DSRM hai tầng · đăng ký Dương, Phúc, Tài, hiệu chỉnh bằng 3 lượt Huy ngày 04/12</h3>'
s+='<p>UNKNOWN là từ chối, UNCERTAIN là chưa kết luận. Sáu lượt ngoài danh sách đến từ ngày khác.</p>'
s+=table(['Nhóm','Nhãn thật','UUID','Kết quả xác minh'])
for r in session:
    s+=row('DSRM',[r['group'],r['truth'],r['uuid'][:8],r['decision']])
s+=end
s+='<h2 id="all">120 cấu hình · xếp theo Top-1 trước xác minh</h2><p>Mỗi cột hạng được tính riêng. Các cấu hình cần pha phục hồi dùng ít mẫu hơn. Các bảng bên dưới tiếp tục xếp riêng theo kết quả sau xác minh.</p>'
s+=table(['Hạng gộp','Model','Nguồn học / cấu hình','T11+12','Hạng T12','T12','T11+12 cùng 8 người'])
all_scores={k:{**{n:r['test']['top'] for n,r in bank[k].items()},**tops[k]} for k in labels}
assert all(len(v)==120 for v in all_scores.values())
for n in sorted(all_scores['mix'],key=lambda n:(-all_scores['mix'][n],-all_scores['dec'][n],n)):
    def rank(k):return 1+sum(v>all_scores[k][n] for v in all_scores[k].values())
    origin=source(n)+' · đổi mẫu đăng ký' if n in kept else 'Theo cột'+(' · phục hồi' if bank['mix'][n]['group']=='recovery' else '')
    s+=row(n,[rank('mix'),n,origin,all_scores['mix'][n],rank('dec'),all_scores['dec'][n],all_scores['matched'][n]])
s+=end
for f in ('classic_scores.json','classic_session.json','classic.py'):
    shutil.copy2(base/f,out/'dsrm_v3'/f)
(out/'classic_keep.json').write_text(json.dumps(kept,indent=2),encoding='utf8')
for f in ['models/rescnn64/20261119_053351_6b8717/'+x for x in ('model.pt','model.json','artifact.json')]+['models_v2/baseline_corrector_grouped.pt','models_v3/identity_corrector.pt','models_v4/identity_ensemble.pt','models_v5/bao_cao/final/model_v5_final.pt','models/ensemble/gallery_fixed_bme/gallery_z_bme.pt','models/ensemble/gallery_fixed_bme/fixed_z_bme.pt']+[str(p.relative_to(base.parent)) for p in (base.parent/'BAN_GIAO_ROBONOSE_DSRM').glob('*/*.json') if p.parent.name in ('models','artifacts')]:
    dest=out/'classic'/f
    dest.parent.mkdir(parents=True,exist_ok=True)
    shutil.copy2(base.parent/f,dest)
    assert sha(dest)==sha(base.parent/f)
for j,tag in enumerate(['mix','dec'],1):
    s+=f'<h2 id="{tag}">Bảng {j}. Học {labels[tag]}</h2>'
    for rec in [False,True]:
        arr=sorted([r for r in bank[tag].values() if (r['group']=='recovery')==rec],key=key,reverse=True)
        q=arr[0]
        s+=f"<h3>{len(arr)} cấu hình{' cần phục hồi' if rec else ''} · {q['train']} lượt học · {q['people']} người</h3>"
        s+=table(['Hạng','Model','Tháng học','Top-1 /7','Đúng /7','Sai tên /7','Từ chối nhầm /7','Từ chối lạ','Chọn bản này'])
        prev=None
        for i,r in enumerate(arr,1):
            if key(r)!=prev:rank=i
            prev=key(r)
            n=r['name'];t=r['test'];w=report['mix'][n]['keep']
            keep='Hòa' if len(w)>1 else '<span class="best">Giữ</span>' if tag in w else '—'
            s+=row(n,[rank,n,labels[tag],t['top'],t['correct'],t['wrong'],t['reject'],str(t['outside'])+'/'+str(r['outsiders']),keep])
        s+=end
for tag,ident,title in [('mix','pair','Bản giữ lại theo từng cấu hình'),('matched','fair','Đối chiếu cùng 8 người')]:
    s+=f'<h2 id="{ident}">{title}</h2><p>Thứ tự bốn số trong mỗi ô là <b>đúng tên / sai tên / từ chối đúng người lạ / Top-1</b>. Bản gộp học '+('146 lượt, nhóm phục hồi 112 lượt.' if tag=='mix' else '126 lượt, nhóm phục hồi 105 lượt.')+' Riêng tháng 12 học 41 lượt.</p>'
    s+=table(['Lạ','Model',labels[tag],'T12','Giữ lại'])
    for n,v in sorted(report[tag].items()):
        a,b=bank[tag][n],bank['dec'][n]
        s+=row(n,[a['outsiders'],n,brief(a),brief(b),'Cả hai' if len(v['keep'])==2 else labels[v['keep'][0]]])
    s+=end
(out/'compare.html').write_text(s+'</html>',encoding='utf8')
(out/'keep.json').write_text(json.dumps(report,ensure_ascii=False,indent=1),encoding='utf8')
needed=set(selected)
for t,n in selected:
    if bank[t][n]['group'] in ('new','base'):needed.add((t,n.split('_')[0]+'_RMS'))
for t,n in needed:
    r=bank[t][n]
    p=base/t/r['group']/(n+'.joblib')
    assert sha(p)==r['cv']['hash']
    dest=out/'dsrm_v3'/p.relative_to(base)
    dest.parent.mkdir(parents=True,exist_ok=True)
    shutil.copy2(p,dest)
    assert sha(dest)==sha(p)
with zipfile.ZipFile(base/'RoboNose_V3.zip') as src:
    for n in src.namelist():
        if n.endswith('.py') or n.endswith('/lock.json') or n.endswith('/selection.json'):
            src.extract(n,out)
for key,h in read(base/'selection.json')['locks'].items():
    assert sha(out/'dsrm_v3'/key/'lock.json')==h
(out/'README.md').write_text("""# RoboNose · Model giữ lại sau khi chấm test

Mở compare.html để xem bảng. Thư mục classic lưu trọng số và cấu hình cũ. classic_keep.json ghi bộ đăng ký được giữ theo Top-1. Chạy dsrm_v3/classic.py trong dự án gốc có dữ liệu và mã nguồn để tái lập. Gói này không kèm raw.

keep.json có hai danh sách. mix so bộ gộp đầy đủ với tháng 12, matched so trên cùng 8 người. Giá trị keep ghi các bản được giữ. dec là tháng 12. Hòa thì giữ cả hai. Thư mục dsrm_v3 chứa hợp của hai danh sách và các file RMS cần để suy luận. Các bản gốc trong workspace không bị thay đổi.

Giải nén vào một thư mục riêng. Dùng Python của môi trường ML hiện có, chạy từ thư mục giải nén. Ví dụ lệnh PowerShell

```powershell
& 'D:/PBL6/.venv/Scripts/python.exe' -B dsrm_v3/predict.py matched F2_gate 'THU_MUC_LUOT_DO'
```

Chỉ mở joblib từ nguồn tin cậy. Model chứa dữ liệu cảm biến và tên, giữ riêng tư. Gói dùng để dự đoán offline. Không dùng kết quả này xác thực danh tính. Cần đánh giá lại bằng dữ liệu mới vì đã chọn theo test.
""",encoding='utf8')
with zipfile.ZipFile(base/'RoboNose_selected.zip','w',zipfile.ZIP_DEFLATED) as z:
    for p in out.rglob('*'):
        if p.is_file() and p.suffix!='.pyc':z.write(p,p.relative_to(out))
with zipfile.ZipFile(base/'RoboNose_selected.zip') as z:
    assert z.testzip() is None
    print(len(selected),len(needed),len(z.namelist()))

