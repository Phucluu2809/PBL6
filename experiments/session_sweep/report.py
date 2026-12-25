"""Produce an offline, shareable audit. No retraining and no threshold fitting."""
import json
from itertools import combinations
from pathlib import Path
from build import ROOT, OUT, DAYS, MAIN, read, save

HERE=Path(__file__).parent
DOCS=ROOT/'docs'


def hit(r,m):
    return r['true']==r['pred'][m]


def fraction(g,m):
    return f'{sum(hit(r,m) for r in g)}/{len(g)}' if g else '—'


def join(items):
    return ' '.join(items) or '—'


def publish():
    data=read(OUT/'cases.json')
    other=read(OUT/'comparisons.json')
    rows=data['rows']
    models=data['models']
    groups=other['gallery']
    triples=other['triples']
    assert len(models)==82 and len(rows)==240
    assert sum(r['live'] for r in rows)==61 and sum(t['live'] for t in triples)==19
    assert len(other['swaps'])==93 and len(other['later'])==13
    assert all(not any(t['issues']) for g in data['trial'].values() for t in g.values())
    # True labels and times are used for evaluation/slicing only.
    subset_stats=[]
    for g in groups:
        for n in range(1,len(g['queries'])+1):
            for qs in combinations(g['queries'],n):
                subset_stats.append(dict(day=g['d'],ref=g['ref'],queries=qs,
                    chronological=set(qs)<=set(g['after']),
                    correct={m:len(set(qs).intersection(g['hit'][m])) for m in models}))
    assert len(subset_stats)==1872 and sum(t['chronological'] for t in subset_stats)==204
    save(OUT/'subsets.json',subset_stats)
    template=(HERE/'audit.html').read_text(encoding='utf8')
    content=json.dumps({**data,**other},ensure_ascii=False,separators=(',',':')).replace('</','<\\/')
    (DOCS/'ROBONOSE_DOI_CHIEU_TUNG_MAU.html').write_text(template.replace('PAYLOAD',content),encoding='utf8')
    text=[(HERE/'findings.md').read_text(encoding='utf8').strip()]
    add=text.append
    hard=[r for r in rows if r['live'] and not any(hit(r,m) for m in MAIN)]
    assert len(hard)==8 and all(r['day']==19 for r in hard)
    add('### Tám trường hợp cả 17 model chính cùng sai')
    add('Tất cả đều thuộc ngày 19. Bảng liệt kê trọn bộ đối chứng đúng để tránh kết luận một mẫu đã hỏng chỉ vì nhiều model cùng sai.')
    table=['| Chuẩn | Truy vấn | Gallery | V4 | G | J3 | Đối chứng đúng |','|---|---|---|---|---|---|---|']
    for r in hard:
        preds='|'.join(r['pred'][m] for m in ('Gallery','V4','G','J3'))
        table.append(f"|{join(r['ref'])}|{r['q']}|{preds}|{join(m for m in models if hit(r,m))}|")
    add('\n'.join(table))
    add('**Kiểm tra thiên lệch theo người.** Ngày 19, trên mọi bộ chuẩn hợp giờ, SVM_aug đúng Phúc 14/15, Dương 0/7, Tài 2/12. Với D2 P3 T1, nó gọi cả D3, P4 và T2 là Phúc. RawWaitShape đúng Dương 7/7 nhưng Tài 0/12. Không ghép các model theo người thật để tính điểm. Khi thử phương án mới cần kiểm tra số đúng riêng từng người và số lần cả ba cùng đúng.')
    add('## 5. Kết quả kiểm tra theo thứ tự đo của từng mẫu')
    add('Mỗi dòng là một lần đo thật. Cột 17 là số phương án chính đúng khi giữ chuẩn đầu. Sáu cột model sau là số đúng trên **tất cả bộ chuẩn có trước mẫu đó**. Dấu — nghĩa là chưa thể kiểm tra trực tiếp. Không lấy số phiếu giữa các model làm tiêu chuẩn loại mẫu.')
    for d in DAYS:
        trials=data['trial'][str(d)]
        daily=[r for r in rows if r['day']==d]
        add(f'### {d:02}/12 · phiên '+next(iter(trials.values()))['sid'][:8])
        table=['| Lượt | Giờ | 17 | Gallery | V4 | Siam | G | E | J3 | A3 cuối WAIT → cuối E | Gas cuối E | Cos K1 |',
               '|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|']
        for k,t in trials.items():
            g=[r for r in daily if r['live'] and r['q']==k]
            first=next((r for r in g if r['first']),None)
            cnt=str(sum(hit(first,m) for m in MAIN)) if first else '—'
            vals='|'.join(fraction(g,m) for m in ('Gallery','V4','Siam','G','E','J3'))
            table.append(f"|{k}|{t['time']}|{cnt}|{vals}|{t['wait'][3]:+.2f} → {t['late'][3]:+.2f}|{t['late'][4]:+.2f}|{t['cos']:.3f}|")
        add('\n'.join(table))
        add('**Các cách chọn đúng một truy vấn mỗi người có thể diễn ra theo thời gian.** Cột cuối liệt kê những lượt cũng đủ điều kiện sau khi đăng ký nhưng nằm ngoài bộ ba. Các model phụ chỉ hiển thị trong bảng tra HTML.')
        table=['| Chuẩn | Truy vấn | Đúng 3/3 trong 17 phương án | Ngoài bộ ba |','|---|---|---|---|']
        for t in triples:
            if t['d']!=d or not t['live']:
                continue
            passed=join(m for m in MAIN if t['hit'][m]==3)
            more=join(r['q'] for r in daily if r['ref']==t['ref'] and r['live'] and r['q'] not in t['queries'])
            table.append(f"|{join(t['ref'])}|{join(t['queries'])}|{passed}|{more}|")
        add('\n'.join(table))
    add('## 6. Đủ từng model và từng ngày')
    add('Đầu = mẫu đầu của mỗi người cố định. Gần = chuẩn gần nhất đã đo xong trước **từng** truy vấn, giả định đã có nhãn thật. Trước = mọi bộ chuẩn hợp thời gian. Offline = mọi bộ chuẩn, gồm chuẩn tương lai. Cột 3/3 là số bộ ba hợp thời gian đúng toàn bộ. Lỗi liệt kê theo chuẩn đầu, ví dụ P2→T nghĩa là Phúc 2 bị gọi thành Tài. Cột đổi chuẩn ghi số đúng trước → sau trên các phép thay một mẫu. Cột đổi truy vấn giữ nguyên chuẩn và thay lượt cùng người từ sớm sang muộn.')
    add('**Phân loại từng lỗi hợp giờ.** Bốn số theo thứ tự **C / M / CM / ?**. C chỉ sửa được bằng đổi đúng một chuẩn đã đo trước đó trong cùng model. M chỉ sửa được bằng chuyển sang một trong 17 model chính với chuẩn giữ nguyên. CM có cả hai cách. ? là cả hai phép thử đều chưa sửa được. Tổng bốn số bằng số sai ở cột Trước. Đây là cách khoanh vùng để kiểm tra, chưa xác định nguyên nhân vật lý. Trong bảng HTML, mở Từng lượt để xem cụ thể chuẩn thay thế và từng model nhận đúng.')
    for d in DAYS:
        g=[r for r in rows if r['day']==d]
        future=[r for r in g if r['live']]
        first=[r for r in future if r['first']]
        recent=[r for r in future if r['latest']]
        assert {r['q'] for r in first}=={r['q'] for r in recent}
        ts=[t for t in triples if t['d']==d and t['live']]
        ss=[t for t in other['swaps'] if t['d']==d]
        ll=[t for t in other['later'] if t['d']==d]
        add(f'### {d:02}/12 · {len(ss)} phép đổi chuẩn và {len(ll)} phép đổi truy vấn')
        table=['| Model | Đầu | Gần | Trước | Offline | 3/3 | Đổi chuẩn | Đổi truy vấn | C / M / CM / ? | Lỗi với chuẩn đầu |',
               '|---|---:|---:|---:|---:|---:|---:|---:|---:|---|']
        for m in models:
            swaps=' → '.join(str(sum(p['preds'][m][i]==p['q'][0] for p in ss)) for i in (0,1))
            change=' → '.join(str(sum(p['preds'][m][i]==p['qs'][0][0] for p in ll)) for i in (0,1)) if ll else '—'
            perfect=sum(t['hit'][m]==3 for t in ts)
            err=join(r['q']+'→'+r['pred'][m] for r in first if not hit(r,m))
            types=[0]*4
            for r in future:
                if hit(r,m):
                    continue
                can_ref=any(a['q']==r['q'] and hit(a,m) and sum(x!=y for x,y in zip(a['ref'],r['ref']))==1 for a in future)
                can_model=any(hit(r,k) for k in MAIN)
                types[(int(can_ref)+2*int(can_model)-1)%4]+=1
            assert sum(types)==len(future)-sum(hit(r,m) for r in future)
            splits='/'.join(map(str,types))
            table.append(f"|{m}|{fraction(first,m)}|{fraction(recent,m)}|{fraction(future,m)}|{fraction(g,m)}|{perfect}/{len(ts)}|{swaps}|{change}|{splits}|{err}|")
        add('\n'.join(table))
    add('## 7. Phạm vi và tái lập')
    add('17 cấu hình chính là Gallery, V4, Siam, Proto, Multi, Near, Fusion, D–G, J3, K1, K2, K2_mix, K3 và K3_prior. Các hàng khác là đối chứng, nhánh thành phần, seed riêng hoặc phép tắt thành phần, có chung dữ liệu và kiến trúc. 82 cấu hình không phải 82 nguồn bằng chứng độc lập. Một số model đã học trên lịch sử, riêng bộ chuẩn luôn trong cùng phiên. Không kiểm tra người lạ hoặc quy trình khác số người.')
    add('9 phép đo khoảng cách tính mới từ raw gồm '+', '.join(k+' = '+v for k,v in data['methods'].items())+'. 73 cấu hình khác dùng nhãn dự đoán đã lưu, đối chiếu UUID, hash raw, metadata, thứ tự và các model giao nhau. Các tệp cũ chỉ lưu tên lượt được ghép theo ngày, chuẩn, mẫu, nhãn thật và giờ khi có. Không huấn luyện lại. Mọi tập con được ghép từ các quyết định độc lập, không chạy lại theo hoán vị thứ tự truy vấn.')
    add('Nguồn cục bộ gồm runtime/shape_dec, runtime/oneshot_j3/20261220_061823_976193 và runtime/oneshot_k1/20261220_064058_176615. Tệp HTML đã nhúng dữ liệu cần thiết, có thể mở offline. Các tệp JSON để kiểm tra thêm chỉ nằm trên máy chạy.')
    add('[Dự đoán từng mẫu](../runtime/session_sweep/cases.json) · [Tổ hợp, cặp so sánh](../runtime/session_sweep/comparisons.json) · [1.872 tập con](../runtime/session_sweep/subsets.json) · [Mã kiểm tra](../experiments/session_sweep/build.py)')
    add('```powershell\n$ml = (Get-Content configs/paths.local.json -Raw | ConvertFrom-Json).web_model_python\n& $ml -B -X utf8 experiments/session_sweep/build.py\n& $ml -B -X utf8 experiments/session_sweep/report.py\n```')
    add('Kiểm tra logic bảy thẻ của bảng HTML bằng Node.js với DOM mô phỏng. Lệnh chạy là `node.exe experiments/session_sweep/check.cjs`.')
    (DOCS/'ROBONOSE_DOI_CHIEU_TUNG_MAU.md').write_text('\n\n'.join(text)+'\n',encoding='utf8')
    print('OK',len(models),len(rows),len(subset_stats))


if __name__=='__main__':
    publish()
