"""Render an offline experiment report without overwriting previous runs."""
from itertools import combinations
from collections import Counter
import os
from pathlib import Path
import numpy as np
from .config import ROOT, DAYS, PEOPLE, read, save, sha, PAIRS
from .features import response,extract
from .error_analysis import cases, nums, fmt, AB
from .ablation import MODES

MAIN=['V4','Gallery','J3']


def tag(r):
    return str(r['day'])+'/'+r['q']


def hit(r,m):
    return r['truth']==r['pred'][m]


def rate(a):
    return f"{a['hits']}/{a['n']}"


def matrix(a):
    return ' · '.join('/'.join(str(v) for v in row[:3]) for row in a['cm'])


def leaderboard(rows):
    historic=ROOT/'runtime/shape_dec/adaptive_results.json'
    if not historic.exists():
        return 'Không có kết quả A–G trên máy này.'
    previous=read(historic)
    all_scores=[]
    for r in rows:
        d=str(r['day'])
        q=next(v for v in previous['records'][d][' '.join(r['refs'])] if v['query']==r['q'])
        assert q['live']==r['A'] and q['truth']==r['truth']
        assert all(q['pred'][m]==r['pred'][m] for m in MAIN[:2])
        all_scores.append((r,dict(q['pred'],J3=r['pred']['J3'])))
    models=['Gallery','V4','Proto','Multi','Near','Siam','Fusion','D','E','F','G','J3']
    scores={}
    for m in models:
        scores[m]=[sum(p[m]==r['truth'] for r,p in all_scores if r[protocol]
                       and (day is None or r['day']==day))
                   for protocol,day in [('A',4),('A',18),('A',19),('A',None),('B',None),('C',None)]]
    lines=['Xếp hạng theo số đúng A, đồng hạng khi bằng nhau. B và C là chẩn đoán riêng. Dữ liệu các model cũ lấy từ adaptive_results.json, đối chiếu cùng từng chuẩn, truy vấn, nhãn và hai model mốc. Không xếp biến thể tắt thành phần vào bảng chính.',
           '', '| Hạng | Model | 04 A | 18 A | 19 A | A | B | C |','|---:|---|---:|---:|---:|---:|---:|---:|']
    for m in sorted(models,key=lambda m:-scores[m][3]):
        rank=1+sum(v[3]>scores[m][3] for v in scores.values())
        cells='|'.join(f'{a}/{b}' for a,b in zip(scores[m],[4,3,6,13,14,240]))
        lines.append(f'|{rank}|{m}|{cells}|')
    return '\n'.join(lines)


def generate(out,data,rows):
    os.environ.setdefault('MPLCONFIGDIR',str(out/'mpl'))
    import matplotlib
    matplotlib.use('Agg')
    tests=[t for t in data if t['role']=='test']
    dev=[t for t in data if t['role']=='dev']
    cal=read(out/'calibration5.json')
    scores=read(out/'metrics.json')
    lock=read(out/'lock.json')
    times=read(out/'timings.json')
    feats=read(out/'features.json')['5']
    swaps=read(out/'swaps.json')
    traces={(r['day'],r['q']):read(out/f"{r['day']}_00"/(r['id']+'.json')) for r in rows if r['B']}
    A=[r for r in rows if r['A']]
    text=[]
    def add(s=''):
        text.append(s)
    add('# RoboNose J3 · Kết quả kiểm nghiệm trên dữ liệu thật')
    add()
    add('**Khuyến nghị giữ Gallery trên Pi.** J3 đúng 5/13 lượt sau đăng ký, V4 và Gallery cùng đúng 7/13. J3 sửa Phúc 3 ngày 18 mà cả hai mốc bỏ sót, nhưng sai cả 6 lượt ngày 19. Chưa có phiên độc lập đủ 3–4 mẫu mỗi người. Mục tiêu 6/6 hoặc 9/9 chưa được xác nhận.')
    add()
    add('## 1. Kiến trúc và dữ liệu đã khóa')
    add()
    add('**J3** nhận tín hiệu từ A0 TGS2602, A1 MQ3, A2 MQ135, A3 MQ3 và BME gas. Trừ trung vị 30 giây cuối nền cho analog mV, dùng 100 ln(R/R₀) với R₀ là trung vị điện trở gốc. Từ 120 điểm exposure tạo 40 cột biên độ, 30 trung vị cửa sổ, 30 cột động học và 20 quan hệ. Giữ nguyên biên độ và mốc thời gian. WAIT và phục hồi chỉ dùng giải thích. Không ghép bộ ba truy vấn.')
    add()
    add('Học trung vị và IQR trên 01–03/12. Trong từng phiên, cân bằng khoảng cách tuyệt đối theo người và cặp người, lấy tỷ số khác/(cùng + khác + ε) rồi co về 0,5 với ba phiên giả định trung tính. Mỗi phiên mới chỉ ghi nhớ một mẫu thật mỗi người. Mỗi cặp có u = r × (0,2 + 0,8s/(s+0,5)), s là độ tách hai chuẩn sau chuẩn hóa. Chia đều trọng số giữa các nhóm còn hợp lệ. Mỗi cặp dùng chung mặt nạ hai chuẩn và truy vấn, tính Manhattan, bỏ phiếu, phá hòa theo tổng margin, khoảng cách toàn cục rồi hash tín hiệu. Không dùng tên, thứ tự hoặc thời gian làm đặc trưng.')
    add()
    source='chạy lại bằng bundle Pi trên máy Windows và trùng snapshot từng nhãn' if times['replay'] else 'dùng nhãn snapshot đã xác minh'
    add(f'**Đối chứng** {source}. V4 dùng 6 kênh, nền 60 giây, ResCNN64 ba đường với trọng số 0,6/0,2/0,2. Gallery Z+BME dùng V3/V4/Features36 tỷ lệ 0,15/0,57/0,28 và xử lý BME của Product. Adapter dựng WAIT 30 + 60 giây trong bộ nhớ. Không sửa raw. V4 được đọc từ điểm thành phần của Gallery. Không đo tốc độ trên Pi.')
    add()
    add(f"Kiểm kê {len(data)} lượt tháng 12 theo started_at +07:00. Phát triển {len(dev)} lượt, {len(set(t['person'] for t in dev))} người, 4 phiên. Kiểm tra {len(tests)} lượt từ 1c932472, ed12c153, 8ab7c99e. Ngày 19 nằm trong thư mục 2026-12-29. Giữ 16 lượt ngoài tập trong timeline gồm 3 lỗi/chưa hoàn tất xuất hoặc sai chế độ, 7 ngoài phiên, 5 blank/khác và 1 cà phê. Không trùng UUID/hash. Tổng số điểm qua biên ngữ cảnh của 23 lượt là {sum(t['edge'] for t in tests)}. Số kênh không hợp lệ / phẳng / điểm bão hòa là {sum(len(t['invalid']) for t in tests)} / {sum(len(t['flat']) for t in tests)} / {sum(t['adc_limit'] for t in tests)}. Cờ UNCONFIGURED không chứng nhận cảm biến đã hiệu chuẩn.")
    add()
    add('Các pha chính được kiểm tra 60/120 điểm, nhịp 1 Hz ±0,101 giây, SAMPLE, PWM 80%, profile s3_bringup_300_100_t2h2p4.v1. Kênh lỗi bị che theo lượt thay vì bỏ cả lượt. Không nội suy. Chỉ dùng 3 phiên tháng 12 được chỉ định để kiểm tra, không lấy phiên cũ tháng 11 làm xác nhận tương lai.')
    add()
    add('Mốc h theo A0/A1/A2/A3/gas là '+nums(cal['h'])+'. Cả 120 cột dùng IQR. Cả 120 cột có ba phiên đủ điều kiện, vì phiên chỉ có Sơn thiếu cặp khác người. Độ tin cậy sau co nằm trong %.3f–%.3f. '%(min(cal['r']),max(cal['r']))+
        'Khoảng cách thời gian theo phút, ghi số cặp và min / trung vị / max, cùng người rồi khác người lần lượt là '+
        ' và '.join(f"{len(x)} cặp ({nums([min(x),np.median(x),max(x)])})" for x in cal['times'])+
        '. Cặp khác người thường cách xa nhau hơn. Độ lặp có thể chứa thông tin trôi theo thời gian. Tài có trong lịch sử nên chưa phải phép thử toàn người lạ.')
    for pop,part in [('phát triển',dev),('kiểm tra',tests)]:
        values=np.stack([extract(response(t['signals']),cal['h']) for t in part])
        add(f"Thời điểm đỉnh bị che ở {np.isnan(values[:,75:100:6]).sum()}/{5*len(part)} kênh trên tập {pop}.")
    add()
    add('## 2. Bảng xếp hạng và giao thức')
    add()
    add('A đăng ký lượt đầu của từng người, chỉ chấm sau khi đủ ba chuẩn. B chấm tất cả mẫu thường còn lại, thêm Phúc 2 ngày 18 đo trước Tài 1. C chấm mọi bộ chuẩn. D thay một chuẩn trên cùng truy vấn. E dành cho phiên chưa xem. Tài 2 ngày 19 có tên dk nhưng là lượt thứ hai nên được chấm. Mốc kết thúc tính từ started_at cộng chênh thời gian monotonic. Có %d thay đổi khi dùng mốc hoàn tất thay cho thời điểm bắt đầu chuẩn cuối. C tái sử dụng 23 lượt, ngày 19 chiếm 60%%, không phải 240 quan sát độc lập.'%sum(r['later']!=r['after_end'] for r in rows))
    add()
    board=leaderboard(rows)
    add(board)
    (out/'leaderboard.md').write_text(board,encoding='utf8')
    add()
    add('| Model | 04 A | 18 A | 19 A | A | B | C | E |')
    add('|---|---:|---:|---:|---:|---:|---:|---|')
    for m in MAIN:
        day='|'.join(f'{a}/{b}' for a,b in scores['A'][m]['daily'])
        add('|'+m+'|'+day+'|'+'|'.join(rate(scores[p][m]) for p in 'ABC')+'|Chưa có|')
    add()
    add('Ma trận có hàng thật và cột dự đoán theo Dương, Phúc, Tài. BA là trung bình recall ba người. TB phiên cho ba ngày trọng lượng bằng nhau. Đúng/có nhãn giữ riêng mẫu số nếu có lỗi. Mỗi lượt A tương ứng 7,69 điểm phần trăm.')
    add()
    add('| Tập · model | Đúng/tổng | Đúng/có nhãn | Phủ | TB phiên | BA | F1 macro | Recall D/P/T | Min | Trọn phiên | Ma trận |')
    add('|---|---|---|---|---|---|---|---|---|---|---|')
    for p in 'ABC':
        for m in MAIN:
            a=scores[p][m]
            add(f"|{p} · {m}|{rate(a)}|{a['hits']}/{a['ok']}|{a['ok']/a['n']:.1%}|{a['macro_day']:.1%}|{a['ba']:.1%}|{a['f1']:.3f}|{nums(a['recall'])}|{min(a['recall']):.1%}|{a['perfect']}/3|{matrix(a)}|")
    add()
    add('### So sánh từng cặp model')
    add()
    add('| Tập · X / Y | Cùng đúng | Cùng sai | Chỉ X đúng | Chỉ Y đúng |')
    add('|---|---:|---:|---:|---:|')
    for p in 'ABC':
        for x,y in combinations(['J3','V4','Gallery'],2):
            counts=Counter((hit(r,x),hit(r,y)) for r in rows if r[p])
            add(f'|{p} · {x} / {y}|'+ '|'.join(str(counts[k]) for k in [(1,1),(0,0),(1,0),(0,1)])+'|')
    add()
    for m in MAIN[:2]:
        diff=lambda yes:', '.join(tag(r) for r in A if hit(r,'J3')==yes and hit(r,m)!=yes)
        add(f"Trên A so với {m}, J3 sửa {diff(True)}. J3 làm sai thêm {diff(False)}.")
    add()
    add('### Các lượt B, gồm cả A')
    add()
    add('| Ngày · mẫu thật | UUID | A | V4 | Gallery | J3 | Phiếu D/P/T | Cặp thua của người thật và cột bất lợi nhất |')
    add('|---|---|---|---|---|---|---|---|')
    for r in rows:
        if not r['B']:
            continue
        tr=traces[r['day'],r['q']]
        i=PEOPLE.index(r['truth'])
        lost=[]
        for k,(a,b) in enumerate(PAIRS):
            part=tr['parts'][k]
            sign=1 if a==i else -1
            if i in (a,b) and sign*part['margin']< -1e-12:
                lost.append(AB[k]+' '+cal['columns'][np.argmin(sign*np.array(part['c']))]['name'])
        add(f"|{tag(r)}|{r['id'][:8]}|{'Có' if r['A'] else '—'}|"+'|'.join(r['pred'][m] for m in MAIN)+'|'+nums(tr['votes'])+'|'+(', '.join(lost) or 'Thắng hai cặp')+'|')
    add()
    add('J3 có recall thấp nhất ở Dương (1/4). Không phiên A nào J3 chỉ trả một nhãn. Cả 240 lượt phân định bằng phiếu. Những sai lệch trong bảng là kết quả so trực tiếp, không do phá hòa.')
    add()
    add('## 3. Kiểm tra thành phần')
    add()
    add('uniform dùng u=1, no_repeat dùng r=0,5, no_adapt dùng u=r, global dùng trọng số chung. drop/only bỏ hoặc chỉ giữ nhóm biên độ (amp), thời gian (time), động học (kin), quan hệ (rel). sensor_0…4 bỏ A0…A3, gas và các quan hệ liên quan. RH fit lại 150 cột. Euclidean so khoảng cách L2 có trọng số, nếu giải thích phải dùng hiệu bình phương. audit_scale là phép hậu kiểm riêng sau khi thấy lỗi thang đo, loại thang ≤10⁻⁹. Không thay J3 đã khóa.')
    add()
    add('| Cấu hình | A | B | C | Đúng 04/18/19 A | Đúng D/P/T A | Sửa/mất A | Sửa/mất B | Sửa/mất C | Đổi nhãn A so với J3 |')
    add('|---|---|---|---|---|---|---|---|---|---|')
    for m in MODES:
        a=scores['A'][m]
        cs=' '.join(f'{i}/{q}:{x[0]}→{y[0]}' for i,refs,q,x,y in a['changes'])
        add('|'+m+'|'+'|'.join(rate(scores[p][m]) for p in 'ABC')+'|'+'/'.join(str(x) for x,_ in a['daily'])+'|'+'/'.join(str(a['cm'][i][i]) for i in range(3))+'|'+'|'.join(str(scores[p][m]['fixed'])+'/'+str(scores[p][m]['lost']) for p in 'ABC')+'|'+(cs or '—')+'|')
    add()
    add('**Không thấy lợi thế của trọng số theo cặp.** Trọng số chung đúng 6/13 và 71/240. Tắt độ lặp hoặc tắt thích nghi đều đúng 6/13 và 68/240. Trên A, cả ba cách đều sửa đúng một ca là Tài 2 ngày 19. Dữ liệu chưa chứng minh lợi ích của độ lặp lịch sử. Riêng nhóm thời gian đạt 100/240 nhưng vẫn sai cả sáu lượt ngày 19 với chuẩn đầu. Không chọn lại biến thể theo điểm kiểm tra.')
    add()
    add('**Vấn đề số học.** Cột A0-A2.contrast có IQR 1,22746 × 10⁻¹², chỉ nhỉnh hơn ngưỡng 10⁻¹² của đặc tả. Khi hai kênh trái dấu, tương phản gần ±1. Một cụm giá trị gần hằng trên tập học khiến độ lệch nhỏ bị phóng đại. Phúc 2 ngày 04 có |z| khoảng 4,62 × 10¹¹. Hai khoảng cách D–P cùng khoảng 2,71 tỷ, nhưng chênh lệch chỉ khoảng 1,14. Cột rất lớn có thể triệt tiêu trong hiệu hai khoảng cách, đồng thời làm margin gần 0. Không dùng margin làm xác suất.')
    add()
    add('Loại cột này sau khi thấy lỗi vẫn đúng 5/13 và không đổi nhãn nào trên A. Ở C, kết quả tăng 67 lên 86/240, sửa 27 và mất 8. Đây là vấn đề độ ổn định có thật, nhưng không giải thích được toàn bộ thất bại trong demo. Các phép thử dùng lại dữ liệu đã quan sát.')
    add()
    add('## 4. Đổi chuẩn và độ lặp')
    add()
    add('| Ngày · truy vấn | J3 đúng/tổng C | V4 | Gallery | J3 khi đổi riêng chuẩn thật, theo thứ tự 1, 2… |')
    add('|---|---|---|---|---|')
    for t in tests:
        rr=[r for r in rows if r['day']==t['day'] and r['id']==t['id']]
        idx=PEOPLE.index(t['person'])
        frac=lambda subset,m:f'{sum(hit(r,m) for r in subset)}/{len(subset)}'
        sub=', '.join(k+' '+frac([r for r in rr if r['refs'][idx]==k],'J3') for k in sorted({r['refs'][idx] for r in rr}))
        add('|'+tag(rr[0])+'|'+'|'.join(frac(rr,m) for m in ['J3','V4','Gallery'])+'|'+sub+'|')
    add()
    add('D duyệt mọi cặp bộ chuẩn khác đúng một vị trí, loại cả hai ứng viên, giữ các truy vấn giống nhau. Đếm số lần đổi nhãn, có lặp cùng mẫu. Thứ tự trái/phải theo số lượt, không chọn theo đáp án.')
    add()
    add('| Tập D | Số so sánh | J3 đổi | V4 đổi | Gallery đổi |')
    add('|---|---:|---:|---:|---:|')
    for name,ss in [('Tất cả',swaps),('Sau cả hai mốc',[a for a in swaps if a['after']])]:
        add(f'|{name}|{len(ss)}|'+'|'.join(str(sum(s['pred'][m][0]!=s['pred'][m][1] for s in ss)) for m in ['J3','V4','Gallery'])+'|')
    add()
    add('### Dương 3 ngày 19 với chuẩn Dương 1 → Dương 2')
    add()
    add('Giữ cùng hai chuẩn Phúc và Tài trong từng phép thay. Mỗi hàng dưới đây vẫn chỉ là một truy vấn thật, không phải các phép đo độc lập.')
    add()
    add('| Truy vấn · phạm vi | J3 | V4 | Gallery |')
    add('|---|---|---|---|')
    for query in ['Dương3','Phúc3','Phúc2','Phúc4','Tài2']:
        ss=[s for s in swaps if s['day']==19 and s['q']==query and s['left'][0]=='Dương1' and s['right'][0]=='Dương2']
        for scope,sub in [('mọi chuẩn',ss),('đã có',[s for s in ss if s['after']])]:
            if sub:
                add(f'|{query} · {scope}|'+'|'.join(' → '.join(str(sum(s['pred'][m][i]==s['truth'] for s in sub))+'/'+str(len(sub)) for i in range(2)) for m in ['J3','V4','Gallery'])+'|')
    add()
    add('V4 tái lập đúng 0/8 → 8/8 và 0/3 → 3/3 cho Dương 3. Đổi chuẩn cũng làm V4 mất Phúc 3 với Phúc 1 và Tài 1 cố định. J3 vẫn sai Dương 3 ở cả hai lựa chọn. Với Dương 2, Phúc 1, Tài 1 làm chuẩn, J3 gọi cả Phúc 2, Phúc 3, Dương 3 và Phúc 4 là Tài rồi gọi Tài 2 là Dương.')
    add()
    add('### Vì sao Dương và Phúc chồng lấn?')
    add()
    pop=lambda p:np.array([feats[t['id']][1] for t in tests if t['day']==19 and t['person']==p],float)
    x,y=pop('Dương'),pop('Phúc')
    gap=np.maximum(x.min(0)-y.max(0),y.min(0)-x.max(0))
    close=np.minimum(abs(x[0]-x[1]),abs(x[0]-x[2]))-abs(x[1]-x[2])
    both=np.isfinite(gap)
    add(f"Trong {both.sum()} cột hợp lệ đủ cho cả bảy lượt Dương và Phúc ngày 19, có {sum((close>0)&both)} cột mà D2–D3 gần nhau hơn từng lượt so với D1. Có {sum(gap>0)} cột với hai khoảng min–max hoàn toàn tách rời. Đây là mô tả hồi cứu, không dùng nhãn để chọn đặc trưng cho J3.")
    add()
    add('| Cột | z D1 / D2 / D3 | z P1 / P2 / P3 / P4 |')
    add('|---|---|---|')
    for j in np.argsort(-np.where(both,close,-np.inf))[:6]:
        add(f"|{cal['columns'][j]['name']}|{nums(x[:,j])}|{nums(y[:,j])}|")
    add()
    add('## 5. Chẩn đoán và quyết định')
    add()
    add('**Khác biệt quy trình cần lưu ý.** RECOVERY của ngày 19 dài 30 giây, hai phiên trước dài 60 giây. Để so cùng cửa sổ, lấy trung vị A3 giây 20–29 của RECOVERY, trừ nền từng lượt rồi lấy trung vị trị tuyệt đối trong phiên. Kết quả 04/18/19 lần lượt là 17,06 / 55,22 / 11,06 mV. Mức ngày 19 không lớn nhất. Đường khí phục hồi khác đường nền, nên chưa thể quy lỗi cho tồn dư hay thời lượng phục hồi. Không tìm thấy events.jsonl đi kèm các lượt kiểm tra để xác định thời điểm đặt mẫu thực. Cần giữ cùng thời lượng phục hồi giữa các vòng khi kiểm tra tiếp.')
    add()
    add("""- **04/12.** Phúc 2 được J3 sửa so với V4. Trong P–T, gas đóng góp +0,337 cho Phúc còn A3 góp −0,127. Tắt thích nghi vẫn đúng. Tài 2 thua Dương sát nút. A1.maxDiff lệch khoảng 54,5 IQR, đóng góp −0,129. Bỏ nhóm động học sửa Tài 2, không làm mất ca đúng nào trên A. Cần kiểm tra bước nhảy tín hiệu qua nhiều lần đo trước khi quy lỗi cho cảm biến.
- **18/12.** Dương 2 thua Tài trực tiếp, phần gas cộng gộp −0,281. Phúc 3 thắng Tài, có Gas.maxDiff +0,087 và tương phản A2–gas −0,061. Tài thắng 2/3 lượt A, gồm một lượt đúng. Có thể nền thay đổi trong phiên, cần blank để kiểm tra.
- **19/12.** Dương 2 thua Phúc trực tiếp, A3 góp −0,146 và A1 −0,100. Dương 3 thua cả Phúc và Tài, cuối cùng chọn Tài vì A2 góp −0,147 trong D–T. Phúc 2 thua Dương chủ yếu ở A3 (−0,306). Phúc 3 mất ca mà hai mốc đều đúng, trong P–T có A0–A3.rho −0,073. Phúc 4 có A3 cuối WAIT −8,72 mV, cuối exposure −1,31 mV. Lệch đã xuất hiện trước exposure. Lượt cà phê ngay trước chưa đủ để kết luận tồn dư. Tài 2 thắng Dương nhờ A2 nhưng thua Phúc ở A3. Chuyển sang trọng số chung cứu được lượt này.
- **Ưu tiên duy nhất cho vòng sau.** Đo một phiên mới bốn vòng xen kẽ, ba người, cùng quy trình. Ghi mốc đặt mẫu, có blank trước và giữa phiên, giữ riêng lượt cà phê. Khóa V4, Gallery và J3 trước khi xem nhãn. Chấm vòng 1 làm chuẩn trên chín lượt. Dùng hai vòng cuối làm sáu truy vấn chung để thay riêng chuẩn Dương của vòng 1 bằng vòng 2. Kiểm tra có sửa Dương 3 mà không làm mất Phúc 3 và Tài 2 hay không. Đây là kiểm tra khả năng đại diện của mẫu chuẩn, không phải chọn chuẩn tốt nhất sau khi xem kết quả. Chưa thay model sản phẩm.""")
    add()
    add('## 6. Tái lập và tài nguyên')
    add()
    add(f"Commit {lock['commit']}, {lock['os']}, CPU {lock['cpu']}, Python {lock['python']}, NumPy {lock['numpy']}, PyTorch {lock['torch']}. Hash danh mục {lock['manifest']}. Mã J3 bổ sung được băm riêng trong lock.json. Thời gian trung vị trên máy chạy offline, không tính đọc CSV hay ghi log, đăng ký {np.median(times['enroll']):.2f} ms, truy vấn {np.median(times['predict']):.2f} ms. Model JSON gồm cả thống kê phát triển có trung vị {np.median(times['sizes'])/1024:.1f} KiB. Không ngoại suy sang Pi.")
    add()
    add('Bộ kiểm thử dùng unittest vì môi trường không có pytest. Lệnh chạy tại gốc dự án.')
    add()
    add('```powershell\n'+lock['command'].splitlines()[0]+'\n& $ml -B -X utf8 -m unittest discover -s tests -p test_oneshot_j3.py -v\n'+lock['command'].splitlines()[1]+'\n```')
    add()
    add('Các tệp trong thư mục chạy gồm timeline.json, lock.json, calibration5/6.json, features.json, predictions.json, metrics.json, swaps.json, timings.json, tests.txt. metrics.json chứa ma trận từng biến thể cho A/B/C, ngày, lỗi sửa/mất và toàn bộ thay đổi nhãn. Thư mục ngày_số-bộ chứa model.json và dấu vết dự đoán theo UUID. Ví dụ 19_00 là ba chuẩn đầu ngày 19. Cấu hình kiểm tra gần hằng được thêm sau khi thấy kết quả ban đầu.')
    add()
    add('## 7. Hồ sơ từng truy vấn')
    add()
    add('D/P/T là Dương/Phúc/Tài. Các bảng dưới dùng nền 30 giây cuối, SD và dốc trên 60 giây. Analog tính bằng mV, nền gas bằng Ω, đáp ứng gas và SD/dốc tính theo 100 ln R, dốc tính mỗi giây. WAIT dùng trung vị 30 điểm cuối. E lần lượt dùng cửa sổ 0–30, 45–75, 90–120 giây. Đỉnh có dấu là điểm có trị tuyệt đối lớn nhất. AUC dương/âm là hai diện tích không âm. Dư là trung vị 10 điểm phục hồi cuối so với nền đầu lấy mẫu, khác tuyến khí. Đồ thị ghép 60/90/120/(30 hoặc 60) điểm theo pha, bỏ giây WAIT thừa và khoảng chờ phục hồi. Các cột quan hệ chia đôi khi cộng theo kênh. Phép bỏ kênh được chọn sau khi biết nhãn để giải thích, không phải quy tắc nhận diện.')
    add()
    add(cases(out,tests,rows,scores,cal))
    md='\n'.join(text)
    (out/'report.md').write_text(md.replace('FIGURES/','./'),encoding='utf8')
    print('Report ready',out,flush=True)
