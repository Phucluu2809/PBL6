"""Summarize all 115 integer window counts, preserving the original comparison groups."""
import json
from collections import Counter
from zipfile import ZipFile
from build import ROOT,archive,read,digest
from sweep_all import COUNTS,OUT,DEST,ORIGINAL


def spans(values):
    runs=[]
    for x in sorted(values):
        if not runs or x>runs[-1][-1]+1:
            runs.append([x])
        else:
            runs[-1].append(x)
    return ', '.join(str(r[0]) if len(r)==1 else f'{r[0]}–{r[-1]}' for r in runs)


def table(cols,rows):
    return '\n'.join('|'+'|'.join(map(str,row))+'|' for row in [cols,['---']*len(cols),*rows])


def summarize():
    data=read(ROOT/'runtime/session_quality/results.json')
    names=read(DEST/'SHA256.json')
    assert len(names)==len(COUNTS)==115
    assert all(digest((DEST/k).read_bytes())==v for k,v in names.items())
    scores={}
    predictions={}
    details={}
    for count in COUNTS:
        rows=read(OUT/f'{count}.json')
        if count in ORIGINAL:
            assert rows==read(ROOT/f'runtime/j3_windows/{count}.json')
        index={(r['day'],tuple(r['ref']),r['q']):r for r in rows}
        assert len(index)==len(rows)==240
        if count==6:
            baseline=index
        assert index.keys()==baseline.keys()
        assert all(baseline[k]['live']==r['live'] and r['pred'] in ('D','P','T') for k,r in index.items())
        def group(d,mode):
            g=data[d]['groups'][mode]
            result=[index[d,tuple(g['ref']),q] for q in g['queries']]
            assert all(r['live'] and r['q'] not in r['ref'] for r in result)
            return result
        def take(mode):
            return [r for d in data for r in group(d,mode)]
        def hit(rr):
            return sum(r['q'][0]==r['pred'] for r in rr)
        def letters(rr):
            return ''.join(r['pred'] for r in rr)
        live=[r for r in rows if r['live']]
        assert [len(take(k)) for k in ('first','L2','L2_final','L2_control')]==[13,10,9,10]
        assert len(live)==61 and len(group('19','prefix5'))==4
        assert [(r['day'],r['q']) for r in take('L2')]==[(r['day'],r['q']) for r in take('L2_control')]
        s={k:hit(take(k)) for k in ('first','L2','L2_control','L2_final')}
        s.update({d:hit(group(d,'L2')) for d in data})
        s.update(prefix5=hit(group('19','prefix5')),live=hit(live),offline=hit(rows))
        scores[count]=s
        predictions[count]={k:[letters(group(d,k)) for d in data] for k in ('first','L2','L2_control')}
        details[count]=[dict(day=r['day'],ref=r['ref'],query=r['q'],prediction=r['pred'],chronological=r['live']) for r in rows]
    return data,scores,predictions,details


def publish():
    data,scores,preds,details=summarize()
    best=max(s['L2'] for s in scores.values())
    winners=[n for n,s in scores.items() if s['L2']==best]
    max_live=max(s['live'] for s in scores.values())
    top_live=[n for n,s in scores.items() if s['live']==max_live]
    both=sorted(set(winners).intersection(top_live))
    print('L2',best,len(winners),spans(winners),'live',max_live,spans(top_live),'both',spans(both))
    for col in ('first','L2','L2_control','L2_final','4','18','19','prefix5','live','offline'):
        print(col,dict(sorted(Counter(s[col] for s in scores.values()).items())))
    for k in ('first','L2','L2_control'):
        print(k,Counter(tuple(p[k]) for p in preds.values()))
    text=['# J3 only_time · Kiểm tra từng số đoạn từ 6 đến 120',
          f'**{len(winners)} bản đồng hạng cao nhất với {best}/10 lượt đúng khi dùng L2.** Bản 6 đoạn đạt {scores[6]["L2"]}/10. Mỗi phiên chọn một chuẩn mỗi người, sau đó chấm tất cả các lượt còn lại. Không loại lượt yếu.',
          '## Phân nhóm theo điểm L2',
          table(['Điểm','Số bản','Số đoạn, tính cả hai đầu mỗi khoảng'],[
              [f'{h}/10',sum(s['L2']==h for s in scores.values()),spans(n for n,s in scores.items() if s['L2']==h)]
              for h in sorted({s['L2'] for s in scores.values()},reverse=True)]),
          f'Khi thử mọi bộ chuẩn có trước truy vấn, điểm cao nhất là **{max_live}/61** ở các bản {spans(top_live)} đoạn. Các bản cùng đạt mức cao nhất theo cả hai cách chấm gồm **{spans(both) or "không có"}**. Các phép đổi chuẩn dùng lại mẫu cũ.',
          '## Các lượt được chấm',
          'D = Dương, P = Phúc, T = Tài. Số theo sau tên là thứ tự đo của người đó trong buổi. Chữ trong cột dự đoán đọc từ trái sang phải theo đúng thứ tự thử. Ví dụ DPD ở ngày 19 nghĩa là nhận đúng Dương 3 và Phúc 4, gọi nhầm Tài 2 thành Dương.',
          table(['Buổi','Chuẩn L2','Thử theo giờ','Dự đoán của từng nhóm bản'],[
              [d+'/12',' '.join(x['groups']['L2']['ref']),' '.join(x['groups']['L2']['queries']),
               ', '.join(f'{v} ({c} bản)' for v,c in Counter(p['L2'][i] for p in preds.values()).most_common())]
              for i,(d,x) in enumerate(data.items())]),
          '## Đủ 115 bản, theo số đoạn tăng dần',
          'Bấm số đoạn để mở ZIP tương ứng. Dấu ★ đánh dấu tất cả các bản đồng hạng cao nhất theo L2 đủ 10 lượt. Cột 19 sớm dùng 5 lượt đăng ký và chấm thêm P3 trước D3, P4, T2. Cột này chỉ để đối chiếu, không cộng vào điểm L2.',
          '- **Đầu 13** chọn chuẩn đầu và chấm toàn bộ lượt sau đó. **Đầu 10** giữ chuẩn đầu và chấm đúng 10 lượt như L2. **Cuối 9** chỉ chấm lượt cuối mỗi người trong từng buổi với L2.\n- **Hợp giờ** gồm 61 trường hợp với tất cả ba chuẩn đo xong trước truy vấn. **Offline** gồm 240 trường hợp kể cả chuẩn đo sau. Mỗi phiên được xét riêng.',
          table(['Đoạn / ZIP','Giây','Số đặc trưng','04 L2','18 L2','19 L2','Đoán 19','L2 đủ','19 sớm','Cuối 9','Đầu 10','Đầu 13','Hợp giờ','Offline'],[
              [f'[{n}](J3_time_{n:03}.zip)',str(120//n) if 120%n==0 else f'{120//n}–{120//n+1}',5*n,
               f"{s['4']}/4",f"{s['18']}/3",f"{s['19']}/3",preds[n]['L2'][2],f"{s['L2']}/10"+(' ★' if n in winners else ''),
               f"{s['prefix5']}/4",f"{s['L2_final']}/9",f"{s['L2_control']}/10",f"{s['first']}/13",f"{s['live']}/61",f"{s['offline']}/240"]
              for n,s in scores.items()]),
          '## Kiểm tra tính nhất quán',
          'Giữ nguyên 120 điểm EXPOSURE, chia liên tiếp theo biên làm tròn gần nhất của 120 × i / số đoạn. Mỗi điểm chỉ thuộc một đoạn. Ví dụ 11 đoạn gồm mười đoạn 11 điểm và một đoạn 10 điểm. Mỗi đoạn lấy trung vị từng kênh sau trừ nền. Bản 120 đoạn giữ từng điểm. Hiệu chuẩn riêng trên 30 lượt ngày 01–03/12. Cả 115 bản dùng cùng mẫu đăng ký, chuẩn L2 và truy vấn theo phiên.',
          'Giải nén và chạy lại 115 gói, mỗi gói 240 trường hợp. Đối chiếu đủ 14 bản cũ, gồm nhãn, phiếu và điểm từng kênh. 27.600 dự đoán dùng lại 23 lượt thật. Các phiên này đã được xem khi phát triển nên điểm cao nhất chưa phải kết quả trên phiên mới.',
          'Xem [dự đoán từng trường hợp](decisions.json) hoặc [điểm từng bản](scores.json). Chạy lại bằng web_model_python với experiments/j3_windows/sweep_all.py rồi experiments/j3_windows/list_all.py.']
    if both:
        n=min(both)
        changed=[]
        for a,b in zip(details[6],details[n]):
            if b['chronological'] and a['prediction']!=b['prediction']:
                status='Sửa được' if b['prediction']==b['query'][0] else 'Mất lượt đúng' if a['prediction']==a['query'][0] else 'Vẫn sai'
                changed.append([b['day']+'/12',' '.join(b['ref']),b['query'],a['prediction'],b['prediction'],status])
        text[5:5]=[f'### Bản {n} đoạn so với 6 đoạn khi đổi chuẩn',
                   f'Đây là bản ít đoạn nhất trong nhóm cùng dẫn đầu cả hai phép thử. Bảng liệt kê mọi thay đổi trên 61 trường hợp hợp giờ. Bản 6 đoạn đúng {scores[6]["live"]}/61, bản {n} đoạn đúng {scores[n]["live"]}/61.',
                   table(['Ngày','Chuẩn','Thử','6 đoạn',f'{n} đoạn','Thay đổi'],changed)]
    (DEST/'README.md').write_text('\n\n'.join(text)+'\n',encoding='utf8')
    (DEST/'scores.json').write_text(json.dumps(scores,indent=1),encoding='utf8')
    (DEST/'decisions.json').write_text(json.dumps(details,separators=(',',':')),encoding='utf8')
    files={k:(DEST/k).read_bytes() for k in [*read(DEST/'SHA256.json'),'scores.json','decisions.json','README.md','SHA256.json']}
    dst=DEST/'J3_6_120.zip'
    archive(dst,files)
    with ZipFile(dst) as pack:
        assert len(pack.namelist())==119 and pack.testzip() is None
    print('Verified',len(scores),'configurations,',dst.stat().st_size,'bytes')


if __name__=='__main__':
    publish()
