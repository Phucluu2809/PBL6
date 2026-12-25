"""Publish only after the separate ZIPs and the combined ZIP were replayed."""
from verify import ROOT,DEST,OUT,read,digest
from zipfile import ZipFile
from build import archive,card,main,raw,names
from collections import defaultdict

def table(header,rows):
    return '\n'.join('|'+'|'.join(map(str,r))+'|' for r in [header,['---']*len(header),*rows])


def publish():
    status=read(OUT/'standalone.json')
    assert len(status)==86 and set(status.values())=={'OK'}
    results=read(OUT/'replayed.json')
    assert len(results)==20400
    by=defaultdict(dict)
    for r in results:
        by[r['model']][r['day'],tuple(r['ref']),r['q']]=r
    assert all(len(v)==240 for v in by.values())
    data=read(ROOT/'runtime/session_quality/results.json')
    hashes=read(DEST/'SHA256.json')
    assert all(digest(raw(DEST/k))==v for k,v in hashes.items())
    cards=DEST/'cards'
    cards.mkdir(exist_ok=True)
    def path(m):
        return ('models/' if m in main else 'variants/')+m+'.zip'
    def cases(m,d,policy):
        g=data[d]['groups'][policy]
        r=[by[m][d,tuple(g['ref']),q] for q in g['queries']]
        assert all(row['live'] for row in r)
        assert ''.join(a['winner'] for a in r)==g['results'][m]
        return r
    def hits(rows):
        return sum(r['winner']==r['q'][0] for r in rows)
    def frac(rows):
        return str(hits(rows))+'/'+str(len(rows))
    def allcases(m,k):
        return sum([cases(m,d,k) for d in data],[])
    def row(m):
        return [f'[{m}]({path(m)})',f'[Chi tiết](cards/{m}.md)',frac(allcases(m,'first')),
                frac(allcases(m,'first_final')),frac(allcases(m,'best_final')),
                *[frac(cases(m,d,'L2_final')) for d in data],frac(allcases(m,'L2_final')),
                frac(allcases(m,'L2')),frac([r for r in by[m].values() if r['live']]),frac(list(by[m].values()))]
    for m in names:
        rows=[]
        for d in data:
            for key,title in [('first','Chuẩn đầu, đủ lượt'),('first_final','Chuẩn đầu, lượt cuối'),
                              ('best_final','Q cao nhất, lượt cuối'),('L2_final','L2, lượt cuối')]:
                rr=cases(m,d,key)
                rows.append([d+'/12',title,' '.join(rr[0]['ref']),frac(rr),
                            ', '.join(r['q']+'→'+r['winner'] for r in rr),
                            ', '.join(r['q']+'→'+r['winner'] for r in rr if r['winner']!=r['q'][0]) or '—'])
        details=[]
        for d,x in data.items():
            for key in x['groups']:
                if key.startswith('prefix') and key[6:].isdigit():
                    rr=cases(m,d,key)
                    details.append([d+'/12',key[6:],' '.join(rr[0]['ref']),frac(cases(m,d,key+'_control')),frac(rr),
                                    ', '.join(r['q']+'→'+r['winner'] for r in rr)])
        text=[f'# RoboNose · {m}',card(m)['description'],f'[Gói chạy riêng](../{path(m)}) · [So với các model khác](../README.md)',
              'D = Dương, P = Phúc, T = Tài. Số sau chữ là lần đo trong phiên. Mũi tên từ mẫu thật đến người được dự đoán.',
              table(['Buổi','Cách chọn','Chuẩn','Đúng','Dự đoán','Lỗi'],rows),
              '## Chọn chuẩn L2 ở từng thời điểm còn đủ ba người để thử',
              'Cả hai cột điểm chấm đúng cùng truy vấn sau lúc khóa. Các dòng chia sẻ mẫu đo.',
              table(['Buổi','Lượt đăng ký','Chuẩn L2','Chuẩn đầu','L2','Dự đoán L2'],details),
              '## Chạy thử sau giải nén',
              'Dùng Python 3.11 có thư viện trong requirements.txt. Thay các tên trong dấu ngoặc kép bằng đường dẫn tới thư mục lượt đo. Lặp --ref cho người có nhiều mẫu đăng ký. Nếu chọn chuẩn thủ công thì bỏ --policy L2 và chỉ nhập một chuẩn mỗi người.',
              '```powershell\npython -B -X utf8 recognize.py --policy L2 --ref D "D1" --ref D "D2" --ref P "P1" --ref P "P2" --ref T "T1" --query "Test1"\n```',
              'SHA256 của ZIP là `'+hashes[path(m)]+'`.']
        (cards/(m+'.md')).write_text('\n\n'.join(text)+'\n',encoding='utf8')
    header=['ZIP','Phiếu','Đầu đủ 13','Đầu cuối 9','Q cuối 9','L2 ngày 04','L2 ngày 18','L2 ngày 19','L2 cuối 9','L2 đủ 10','Hợp giờ','Offline']
    text=['# RoboNose · Bộ model nhận diện trong cùng buổi',
          '**[Tải gói tổng hợp](RoboNose_ALL.zip)** để chạy nhiều model trong một lệnh. Nếu chỉ cần một model, chọn ZIP theo tên trong bảng. Mỗi gói riêng đã có mã suy luận, các trọng số hoặc tham số cần dùng, tệp requirements.txt, README và mã băm. Không kèm mẫu đo hay môi trường Python.',
          '**[L2 chọn chuẩn](models/L2.zip)** có thể chạy riêng. Mọi gói nhận diện cũng có sẵn tùy chọn --policy L2. Mặc định mỗi người đăng ký một mẫu. Với L2, mỗi người có thể đăng ký nhiều mẫu đã xác nhận và chỉ một mẫu được giữ để suy luận. Mọi lượt thử phải được đo sau khi hoàn tất đăng ký trong cùng phiên.',
          '## Gallery có còn phù hợp?',
          'Giữ Gallery làm mốc khi demo bằng một chuẩn đầu. Trên 13 lượt, Gallery, V4 và K1 đồng hạng 7/13, G đạt 6/13. K1 và Gallery cho cùng nhãn cả 13 lượt. Khi dùng L2, Gallery và G cùng đúng 6/9 ở ba lượt cuối mỗi ngày. Gallery hơn G ở Tài 3 ngày 04, G hơn Gallery ở Phúc 4 ngày 19. Cả hai cùng gọi Dương 2 và Phúc 3 ngày 18 là Tài. Siam nhận đúng cả ba lượt ngày 18.',
          'Nếu chấm mọi lượt sau khi khóa L2 ở mốc cuối còn đủ ba người, Gallery đúng 7/10 và G đúng 6/10. Ngày 19, khóa sau 5 lượt thì G đạt 3/4 và Gallery đạt 2/4. Khóa sau 6 lượt thì Phúc 3 đã tham gia chọn chuẩn, G đạt 3/3 và Gallery 2/3. Việc thay đổi số lượt chấm có thể làm tăng điểm.',
          'Bản đối chứng [only_time](variants/only_time.zip) đạt 7/9 hoặc 8/10 với L2, cao nhất trong lượt kiểm tra này. Đây là J3 chỉ giữ trung vị từng cửa sổ 20 giây trên 5 kênh, không dùng giờ đo. Với chuẩn đầu trên 13 lượt, bản này chỉ đạt 6/13. Nó được phát hiện sau khi so 85 cấu hình trên cùng dữ liệu nên cần kiểm tra ở phiên mới.',
          '## Chạy nhanh',
          'Giải nén RoboNose_ALL.zip. Mở PowerShell tại thư mục có recognize.py. Dùng Python 3.11 và thư viện liệt kê trong requirements.txt. Đổi đường dẫn ví dụ thành các thư mục chứa raw.csv và metadata.json. Không dùng dữ liệu chưa hoàn tất. Có thể bỏ --query để xem trước các chuẩn đã chọn.',
          '```powershell\n$py = "python"\n& $py -m pip install -r requirements.txt\n& $py -B -X utf8 recognize.py --model Gallery --model V4 --model K1 --model G --model only_time --policy L2 --ref D "D1" --ref D "D2" --ref P "P1" --ref P "P2" --ref T "T1" --query "Test1"\n```',
          'Gói riêng tự chọn model theo tên ZIP. Có thể dùng web_model_python trong configs/paths.local.json của dự án thay cho python nếu đã cài thư viện. Điểm là số thô trong mỗi model. Tên người nhận từ nhãn bạn nhập. Chỉ kiểm tra ba người đã đăng ký.',
          '## Đọc bảng',
          '- **Đầu đủ 13** đăng ký mẫu đầu mỗi người rồi chấm tất cả lượt sau đó.\n- **Đầu cuối 9, Q cuối 9, L2 cuối 9** cùng chấm lượt cuối mỗi người trong từng phiên. Lần lượt chọn chuẩn đầu, tỷ số tín hiệu trên dao động nền cao nhất hoặc L2. Các cột theo ngày thuộc L2 cuối 9.\n- **L2 đủ 10** chấm mọi lượt sau mốc đăng ký cuối còn đủ ba người, thêm Tài 2 ngày 04.\n- **Hợp giờ** chấm 61 trường hợp có đủ chuẩn trước truy vấn. **Offline** gồm 240 trường hợp, có cả chuẩn đo sau. 23 lượt đo được dùng lại, các phép thử không độc lập.',
          '## 17 model chính và L1',table(header,[row(m) for m in main if m!='L2']),
          '## 67 cấu hình đối chứng và biến thể',table(header,[row(m) for m in names if m not in main]),
          '## Xác minh',
          'Đã chạy từng ZIP riêng trên các lượt cuối ngày 19 và kiểm tra L2. Gói tổng hợp chạy lại từ raw đủ 85 × 240 = 20.400 dự đoán, khớp nhãn đã lưu. Tệp SHA256.json liệt kê mã băm các ZIP. Bộ Gallery dùng bản Z+BME dựng lại trong repo Pi cục bộ. Chưa kiểm tra phần cứng hoặc hệ thống Pi đang chạy. Không có cập nhật trọng số.']
    (DEST/'README.md').write_text('\n\n'.join(text)+'\n',encoding='utf8')
    parts={p.relative_to(DEST).as_posix():raw(p) for p in DEST.rglob('*') if p.is_file() and p.suffix in ('.zip','.md','.json')}
    assert len(parts)==174
    out=DEST.parent/'RoboNose_Separate.zip'
    archive(out,parts)
    with ZipFile(out) as z:
        assert not z.testzip() and all(digest(z.read(k))==v for k,v in hashes.items())
    print('Published',len(parts),'entries,',out.stat().st_size,'bytes')


if __name__=='__main__':
    publish()
