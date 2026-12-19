from original import HERE,read,old,level
from collections import Counter
from html import escape
from pathlib import Path
def load(p):return read(HERE/p)
d=load('scores.json')
classic=load('classic_scores.json')
five=load('five/results.json')['results']
cv=load('five/lock.json')['stats']
rank=load('ranks_18_12.json')
cases=[x for x in d['cases'] if x['group']=='known']
assert rank['uuids']==[x['uuid'] for x in cases]
bank={(r['tag'],r['name']):r for r in d['results']}
cfg={c['key']:c for c in old.candidates()+old.followups()}
def parts(a):return ' + '.join(f'{k}[{c}] × {w:.0%}' for k,c,w in a)
extra=load('extra_scores.json')
desc={'V2 initial':'MLP hiệu chỉnh ban đầu → ResCNN64','dms':'Dynamic Model Selection · chọn V3, V4 hoặc Features36','moe':'Mixture of Experts · trộn điểm theo truy vấn','rerank':'Candidate reranking · đặc trưng cơ bản','rerank_evidence':'Candidate reranking · bằng chứng chi tiết','multi_rerank':'Multi-preprocessing reranking · nhiều cách tiền xử lý','anchored_gate':'Trọng số động có neo','anchored_bme':'Trọng số động có neo + BME','fixed_a1_bme':'Fixed Z · kiểm tra A1 + BME','RRF':'Gộp nghịch đảo thứ hạng','MinMax':'Min-max theo gallery, ba nhánh bằng nhau','Fixed 8-66-26':'Fixed Z · V3 8%, V4 66%, Features36 26%'}
for tag,models in extra.items():
    assert set(models)==set(desc)
    classic[tag].update(models)
    if tag=='demo':continue
    for name,rr in models.items():
        assert [r['uuid'] for r in rr]==rank['uuids']
        rank['ranks'][tag][name]=[sum(v>=r['scores'][r['truth']] for v in r['scores'].values()) for r in rr]
def architecture(n):
    if n in desc:return desc[n]
    if n.startswith('Old_'):
        c=cfg[n[4:]]
        return {'nn':'Láng giềng gần nhất','centroid':'Tâm lớp','ridge':'Ridge RBF','robust':'Khoảng cách Cauchy'}[c['method']]+' · '+parts(c['parts'])
    if n.startswith('Level_'):return 'Láng giềng gần nhất · '+parts(level.CONFIGS[n[6:]])
    if n.startswith('Delta_'):
        k=n[6:]
        return ('Kernel Ridge RBF · ' if k.startswith('K_') else 'Láng giềng gần nhất · ')+dict(D30='Trừ trung bình 30 giây cuối',D60='Trừ trung bình 60 giây',V1M='Trừ trung vị 30 giây cuối',L3F36='Trừ trung vị, làm mượt, 4 cửa sổ + biên độ + dốc',LOG='Tỉ số log trên một số kênh',PSTD='Nền trước mẫu, chia độ lệch chuẩn',MSTD='Trung vị nền, chia độ lệch chuẩn',PMAD='Nền trước mẫu, chia MAD',FUSE='Ghép LOG, MSTD và PSTD',ROB='Trung vị, MAD, làm mượt, 36 đặc trưng')[k.removeprefix('K_')]
    if n.startswith('Multi_'):return dict(Fisher='Fisher với hiệp phương sai điều chuẩn',Forest='ExtraTrees 160 cây, sâu tối đa 9',MKL='Ridge đa kernel',TCN='Tích chập theo thời gian',Pair='Học đối sánh cặp khác phiên')[n[6:]]
    if n.startswith('DSRM '):return 'Response720 · RMS âm với thang đo gốc cố định'
    if n.startswith(('Gallery','Fixed')):return 'V3 + V4 + Features36 · chuẩn hóa '+('theo bộ đăng ký' if n.startswith('Gallery') else 'cố định')+(' · ưu tiên ứng viên BME' if 'BME' in n else '')
    if n in classic['mix']:return dict(V1='ResCNN64 · cosine',V2='MLP hiệu chỉnh nền → ResCNN64',V3='Làm mượt và hiệu chỉnh → ResCNN64',V4='Hợp nhất nhiều nhánh biểu diễn CNN',V5='Trung vị, làm mượt light3 → MLP → ResCNN64',Features36='36 đặc trưng đáp ứng, nhánh riêng của ensemble')[n]
    a,k=n.split('_')
    return a+' → '+dict(RMS='RMS theo thang đo tập học',Maha='Mahalanobis từ biến thiên nền',DTW='DTW từng kênh, 30 đoạn × 4 giây',KRR='Kernel Ridge RBF đa lớp',LR6='LR · 6 RMS',LRwarp='LR · 6 DTW',LRshape='LR · 6 khoảng cách sau trừ trung bình',LRwin='LR · 24 khoảng cách cửa sổ',LRall='LR · 42 đặc trưng',LRstrong='LR · 42 đặc trưng, C=0,005',top2='LRstrong · trung bình 2 điểm cao nhất',balanced='LRstrong · tối đa 2 mẫu gần trung vị mỗi người',proto='LRstrong · trung vị mỗi người',gate='LRstrong · kiểm tra 3/4 cửa sổ',window='8 đoạn × 15 giây, trung bình 2 điểm cao nhất',analog='8 đoạn × 4 kênh analog',env='8 đoạn, bù nhiệt độ và độ ẩm bằng Ridge',day='8 đoạn, giảm biến thiên theo ngày bằng OAS',CNN='Siamese CNN · 2 Conv1D → 16 chiều → cosine')[k]
s="""<!doctype html><html lang="vi"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>RoboNose | Hồ sơ 135 cấu hình</title><style>
body{font:16px/1.55 system-ui;color:#16374b;background:#f4f7fa;margin:3vw auto;width:94%;max-width:1500px}p,li{max-width:990px}h1{font-size:clamp(26px,4vw,44px);line-height:1.15}section{overflow:auto;max-height:73vh}table{border-spacing:0;background:white;font-size:14px;width:100%}th,td{padding:10px;text-align:center;border-bottom:1px solid #dae4eb;white-space:nowrap}th{position:sticky;top:0;background:#193e54;color:white}td:first-child{position:sticky;left:0;background:#e9f1f6;text-align:left;font-weight:bold}th:first-child{left:0;z-index:2}td:nth-child(2),td:nth-child(6){white-space:normal;min-width:218px;text-align:left}.ok{background:#ddf7ed;color:#075846}summary,a{color:#006958;cursor:pointer}input,select{font:inherit;padding:8px;margin:5px}small{color:#506477}tr:hover{background:#fff5da}</style>
<small>ROBONOSE / NHẬN DIỆN DANH TÍNH / 18.12.2026</small>
<p><a href="TEST_ALL_18_12.html">Xem đợt test mở rộng, thử nghiệm mới và sai số từng lượt</a></p><h1>135 cấu hình · 7 lượt đo của 3 người</h1>
<p><b>Top-1 tốt nhất trong 135 cấu hình cũ đạt 3/7.</b> Luôn đoán Phúc cũng đúng 3/7. Mỗi bảng có 107 cấu hình trước đây, 25 cách đối sánh cũ và 3 Siamese CNN. Các lần thử lại cùng cấu hình chỉ tính một lần.</p>
<p><a href="#archive">Model cũ và đường dẫn gốc</a> · <a href="#demo">Đăng ký 3 người</a> · <a href="#json">56 checkpoint JSON</a></p><h2>Vì sao nên kiểm tra lại dữ liệu trước khi đổi model?</h2>
<ul><li>Trên bộ gộp 10 người, D1_RMS xếp Phúc thứ 10 cả ba lượt. Xếp lại Top-5 chỉ có thể đúng tối đa 4/7.</li><li>D3_LR6 và D1_LRshape đều đưa đúng người vào Top-3 cả 7 lần, nhưng cả hai luôn trả về cùng nhóm Dương, Phúc, Tài. Mỗi bản chỉ đúng Top-1 hai lượt.</li><li>Đo lại nhiều người trong cùng ngày, đảo thứ tự qua các ngày và ghi mẫu khí xen kẽ. Giữ một ngày mới để kiểm tra độc lập. Trên dữ liệu cũ, so LR cân bằng theo người với LR hiện tại bằng kiểm định bỏ từng ngày, xem thêm độ chính xác trung bình theo người và tần suất mỗi tên đứng đầu.</li></ul>
<details><summary>Đọc kiến trúc, dữ liệu và chỉ số</summary>
<p>D1 lấy trung bình 30 giây cuối nền. D3 lấy trung vị 30 giây trước tiếp xúc, dùng cuối nền khi thiếu đoạn trước mẫu trong V3. F2 lấy trung bình D1 và D3. Response720 gồm 120 giây × 6 kênh. LR là hồi quy logistic học cặp khác ngày. LRstrong dùng 6 RMS, 6 DTW, 6 khoảng cách hình dạng và 24 khoảng cách trên 4 cửa sổ.</p>
<p>Old và Level ghi chỉ số kênh trong ngoặc vuông và trọng số từng khối. Level là mức tín hiệu, base là nền, delta trừ trung vị nền, response trừ trung bình cuối nền, shape trừ đoạn đầu, slope là độ dốc, early trừ nền đầu, cycle gồm cả phục hồi, contrast so với cuối phục hồi, rise mô tả biến thiên theo giai đoạn. Các dòng Old cần phục hồi chỉ có 5 lượt lạ.</p>
<p>V1–V5 giữ trọng số T11. Gallery, Fixed, Features36 và DSRM gốc giữ bộ chấm điểm cũ. Tháng ở tiêu đề chỉ tháng đăng ký cho 25 dòng này. Các dòng khác ghi tháng học theo tiêu đề. Top-k đếm lượt có tên thật trong k vị trí đầu trước ngưỡng. Mỗi ô lượt đo ghi tên đứng đầu và hạng của tên thật. CV chỉ tính lượt có danh tính trong phần học của vòng đó. Dấu — là chưa chấm. Lạ gồm 6 lượt Quốc, Cúc, Anh khác ngày, khí là 2 mẫu không khí 18/12. Dữ liệu 18/12 đã xem nhiều lần.</p></details>
<p><a href="top1_18_12.html">Bảng Top-1 cũ</a> · <a href="selected_test/compare.html">So sánh và bản giữ lại</a> · <a href="five/REPORT.md">5 hướng DSRM</a> · <a href="../BAO_CAO_AI_ROBONOSE.md">Kiến trúc lịch sử</a></p>
<label>Tìm <input type="search" id="find" placeholder="V4, D3, Gallery, K_L3F36…"></label><label>Bộ dữ liệu <select id="cohort"><option value="">Tất cả</option><option value="mix">Gộp 10 người</option><option value="matched">Gộp 8 người</option><option value="dec">T12</option></select></label>
"""
for t,title in [('mix','T11 + T12 · 146 mẫu · 10 người'),('matched','T11 + T12 · 126 mẫu · 8 người'),('dec','T12 · 41 mẫu · 8 người')]:
    s+=f'<article id="{t}"><h2>{title}</h2><section><table><thead><tr>'+''.join('<th>'+x+'</th>' for x in ['Model','Kiến trúc','Top-1 /7','Top-3 /7','Top-5 /7','Lỗi Top-1 theo tên thật','Mẫu / người','CV Top-1','Đúng sau ngưỡng','Sai tên','Từ chối quen','Từ chối lạ','Từ chối khí']+[x['person']+'<br>'+x['time'][11:16] for x in cases])+'</tr></thead><tbody>'
    for n,v in sorted(rank['ranks'][t].items(),key=lambda z:(-z[1].count(1),-sum(x<=3 for x in z[1]),z[0])):
        r=bank.get((t,n))
        f=five[t].get(n)
        oldrow=n in classic[t]
        if oldrow:
            rr=classic[t][n]
            stats=['—']*6
            size={'mix':'146 / 10','dec':'41 / 8','matched':'126 / 8'}[t]
        else:
            m=r or f
            rr=m['records']
            a=m['test']
            c=r['cv'] if r else cv[t][n]
            size=f"{r['train']} / {r['people']}" if r else {'mix':'146 / 10','dec':'41 / 8','matched':'126 / 8'}[t]
            assert a['top']==v.count(1)
            stats=[f"{c['top']}/{c['n']}",a['correct'],a['wrong'],a['reject'],str(a['outside'])+'/'+str(r['outsiders'] if r else 6),str(f['test']['air'])+'/2' if f else '—']
        pred={x['uuid']:x.get('pred',x.get('candidate')) for x in rr}
        guesses=[pred[x['uuid']] for x in cases]
        errors=Counter(x['person'] for x,h in zip(cases,v) if h!=1)
        common,k=Counter(guesses).most_common(1)[0]
        err='Sai '+', '.join(f'{p} {i}' for p,i in errors.items())
        if k>=5:err+=f'. Chọn {common} {k}/7.'
        s+=f'<tr data-n="{n.lower()}">'+''.join('<td>'+escape(str(z))+'</td>' for z in [n,architecture(n),*[sum(i<=j for i in v) for j in (1,3,5)],err,size,*stats])
        for p,h in zip(guesses,v):
            s+=f'<td class="ok">✓ {p} · 1</td>' if h==1 else f'<td>{p} · {h}</td>'
        s+='</tr>'
    s+='</tbody></table></section></article>'
s+="""<h2>DSRM hai tầng · đăng ký một mẫu mỗi người ngày 04/12</h2><p>Dương, Phúc, Tài · hiệu chỉnh với ba lượt Huy. Xếp hạng và xác minh theo cửa sổ. Trên 7 lượt quen, đúng 0, gọi sai tên 2, UNKNOWN 1 và UNCERTAIN 4. Trên 6 lượt lạ, nhận nhầm 2, UNKNOWN 3 và UNCERTAIN 1. <a href="classic_session.json">Xem từng lượt</a>.</p>
<p>Nguồn · scores.json, classic_scores.json, five/results.json, ranks_18_12.json. Các lỗi trong bảng là quan sát trên mẫu thực tế, chưa xác định nguyên nhân.</p>
<script>const q=document.querySelector('#find'),sel=document.querySelector('#cohort');function filterRows(){for(const a of document.querySelectorAll('article'))a.hidden=!!sel.value&&sel.value!==a.id;for(const r of document.querySelectorAll('[data-n]'))r.hidden=!r.dataset.n.includes(q.value.trim().toLowerCase())}q.oninput=sel.onchange=filterRows</script></html>"""
def grid(head,rows):
    return '<section><table><thead><tr>'+''.join('<th>'+x+'</th>' for x in head)+'</tr></thead><tbody>'+''.join('<tr>'+''.join('<td>'+str(y)+'</td>' for y in x)+'</tr>' for x in rows)+'</tbody></table></section>'
archive=load('archive_json.json')
assert len(archive)==56 and sum(len(x['files']) for x in archive.values())==65
extra_html="""<h2 id="archive">Model cũ nằm ở đâu?</h2>
<p>Thư mục gốc D:&#92;PBL6_feature. Ba bảng chính đếm cách chấm điểm. Một checkpoint có thể chứa nhiều cách chấm. Các bảng dưới đây đối chiếu bản gốc riêng và có thể trùng kiến trúc ở trên.</p>
<ul><li>V1 · models/rescnn64/20261119_053351_6b8717/model.pt</li>
<li>V2 · models_v2/baseline_corrector.pt (V2 initial) và baseline_corrector_grouped.pt (V2)</li>
<li>V3 · models_v3/identity_corrector.pt · V4 · models_v4/identity_ensemble.pt · V5 · models_v5/bao_cao/final/model_v5_final.pt</li>
<li>Gallery và Fixed · models/ensemble/gallery_fixed_bme/ · DMS, MoE và rerank · models/ensemble/learned_fusion/checkpoint.pt. Tám file PT trong 2 hướng xử lý là bản sao. ROBONOSE_FIXED_PAIRWISE/model/fixed_z_pairwise.pt cùng nội dung với fixed_z_bme.pt, quy trình so từng cặp là riêng.</li>
<li>DSRM D1, D3, F2, V2 · BAN_GIAO_ROBONOSE_DSRM/models/ · DSRM thử nghiệm · dsrm_experiment/results/ · V3 · dsrm_v3/{mix,dec,matched}/ · CNN · dsrm_v3/five/</li></ul>
<p>V5 pilot, Triplet, Adaptive Candidate Rescue và Softmin có kết quả trong <a href="TEST_ALL_18_12.html">đợt test mở rộng</a>. Chưa có đủ dữ liệu để kiểm tra mọi giao thức nhiều lượt. Không tính phân loại cà phê. <a href="../ROBONOSE_METRIC_LEARNING_REPORT.md">Báo cáo Triplet</a> · <a href="../dsrm_experiment/results/test.json">Kết quả 30 bản DSRM thử nghiệm gốc</a>.</p>
<h2 id="demo">Đăng ký 3 người ngày 04/12 · Top-1 ngày 18/12</h2>
<p>DSRM V2 có 1/7 tên đứng đầu đúng. Cả Mahalanobis và bản thêm động học trả UNKNOWN cả 7 lượt quen. Trong 6 lượt lạ, mỗi bản có 5 UNKNOWN và 1 UNCERTAIN. <a href="v2_replay.json">Chi tiết V2</a>. DSRM hai tầng theo phiên ở mục trên là quy trình riêng.</p>"""
titles=[x['person']+' '+x['time'][11:16] for x in cases]
extra_html+=grid(['Model','Top-1']+titles,[[n,str(sum(r['pred']==r['truth'] for r in rr))+'/7']+[r['pred'] or 'Hòa' for r in rr] for n,rr in classic['demo'].items()])
extra_html+='<h2 id="json">Checkpoint JSON gốc · 65 file, 56 nội dung khác nhau</h2><p>Đã chấm lại 7 lượt quen, giữ nguyên từng tập đăng ký. Các bản 9 và 13 người có thể chứa người được xem là lạ ở bộ 10 người. Không so tỷ lệ từ chối lạ giữa các bộ. Các đường dẫn cùng dòng trùng SHA-256. Bộ lọc trên đầu trang chỉ áp dụng cho ba bảng chính.</p>'
extra_html+=grid(['File','Đường dẫn trong dự án','Người','Mẫu','Top-1']+titles,[[Path(r['files'][0]).name,'<br>'.join(escape(f) for f in r['files']),r['people'],r['samples'],str(r['top'])+'/7']+r['pred'] for r in sorted(archive.values(),key=lambda r:(r['people'],-r['top']))])
s=s.replace('</html>',extra_html+'</html>')
assert s.count('<tr data-n=')==405
(HERE/'TONG_HOP_MODELS.html').write_text(s,encoding='utf8')
print('OK',len(s))

