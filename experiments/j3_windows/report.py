"""Generate comparison and portable report from isolated ZIP replays."""
from build import ROOT,OUT,DEST,COUNTS,read,archive,digest
from zipfile import ZipFile


def table(header,rows):
    return '\n'.join('|'+'|'.join(map(str,row))+'|' for row in [header,['---']*len(header),*rows])


def frac(r):
    return str(sum(a['q'][0]==a['pred'] for a in r))+'/'+str(len(r))


def main():
    data=read(ROOT/'runtime/session_quality/results.json')
    results={n:read(OUT/f'{n}.json') for n in COUNTS}
    def group(rows,d,k):
        g=data[d]['groups'][k]
        sel=[r for r in rows if r['day']==d and r['ref']==g['ref'] and r['q'] in g['queries']]
        assert all(r['live'] for r in sel) and len(sel)==len(g['queries'])
        return sel
    def pooled(rows,k):
        return sum((group(rows,d,k) for d in data),[])
    base=results[6]
    matrix=[]
    detail=[]
    changes=[]
    for n,rr in results.items():
        assert len(rr)==240
        assert pooled(rr,'first') and [r['pred'] for r in pooled(rr,'first')]==[r['pred'] for r in pooled(base,'first')]
        live=[r for r in rr if r['live']]
        duration=str(120//n) if 120%n==0 else f'{120//n}–{120//n+1}'
        selected=[group(rr,d,'L2') for d in data]
        matrix.append([f'[{n}](J3_time_{n:03}.zip)',duration,n*5,*map(frac,selected),frac(pooled(rr,'L2')),
                       frac(pooled(rr,'L2_final')),frac(live),frac(rr)])
        d3,p4,t2=selected[-1]
        detail.append([n,*[r['pred'] for r in selected[-1]],
                       *[f"{r['pairs'][k]['margin']:+.4f}" for r,k in [(d3,'DT'),(p4,'PT'),(t2,'DT')]]])
        for r,b in zip(rr,base):
            assert all(r[k]==b[k] for k in ('ref','day','q','live'))
            if r['live'] and r['pred']!=b['pred']:
                state='Sửa được' if r['pred']==r['q'][0] else 'Mất lượt đúng' if b['pred']==b['q'][0] else 'Vẫn sai'
                changes.append([n,r['day']+'/12',' '.join(r['ref']),r['q'],b['pred']+' → '+r['pred'],state])
    text=['# J3 only_time · Chia nhỏ 120 giây tiếp xúc',
          '**Giữ 6 đoạn × 20 giây cho demo hiện tại.** Không bản nào vượt 8/10 khi L2 chọn chuẩn. Với chuẩn đầu, cả 14 bản cho đúng cùng 13 nhãn, trong đó 6 nhãn đúng. Bản 11 đoạn gần nhất về số đoạn mà vẫn giữ 8/10. Bản 30 đoạn giữ 8/10 và 22/61 như bản gốc nhưng thay đổi một số dự đoán.',
          '## 1. Đối chiếu trên cùng lượt đo',
          'Chọn tên số đoạn để mở gói riêng. Từng ngày là một phiên độc lập với D = Dương, P = Phúc và T = Tài. Chữ số sau tên chỉ thứ tự đo của người đó trong phiên. Dùng đúng ba chuẩn, một mẫu mỗi người. L2 chỉ chọn từ nhóm đăng ký đã biết nhãn.',
          table(['Đoạn / ZIP','Giây mỗi đoạn','Đặc trưng','04 L2','18 L2','19 L2','L2 đủ','L2 cuối','Hợp giờ','Offline'],matrix),
          'L2 đủ chấm mọi lượt còn lại sau khi khóa đăng ký. L2 cuối chỉ giữ lượt cuối mỗi người mỗi ngày. Hợp giờ gồm mọi cách thay chuẩn mà cả ba chuẩn đều đo xong trước truy vấn. Offline gồm cả chuẩn đo sau. 240 trường hợp lặp trên 23 mẫu thật, không dùng số này làm số mẫu độc lập.',
          table(['Phiên','Ứng viên L2','Chuẩn đã chọn','Các lượt chấm sau khóa','Chuẩn đầu, đủ lượt','L2 bản 6 đoạn'],
            [[d+'/12',' '.join(sum(x['prior'],[])),' '.join(x['groups']['L2']['ref']),' '.join(x['groups']['L2']['queries']),
              frac(group(base,d,'first')),frac(group(base,d,'L2'))] for d,x in data.items()]),
          'Ngày 04 các bản đều đúng D2, P2, T2, T3. Ngày 18 đều nhầm D2 thành Phúc và nhận đúng P3, T2. Ngày 19 với chuẩn đầu đều sai cả 6 lượt. Giữ cố định đúng 10 truy vấn của L2 rồi dùng chuẩn đầu, tất cả các bản đạt 6/10. Như vậy trên chính 10 lượt này, bản 6 đoạn tăng từ 6 lên 8 nhờ thay chuẩn. Ngày 19, P3 đã tham gia đăng ký. Khóa sớm hơn ở 5 lượt thì bản 6 đoạn với cùng D2 P2 T1 nhầm P3 thành Dương và đạt 2/4.',
          '## 2. Lượt nào đổi kết quả ngày 19?',
          'Ba cột D3, P4, T2 là người được dự đoán. Điểm chênh của cặp A/B bằng (khoảng cách tới B − khoảng cách tới A) chia cho tổng hai khoảng cách cộng 10⁻¹². Dương nghĩa là nghiêng về A, âm nghiêng về B. Đây là một phiếu trong ba cặp, không phải xác suất.',
          table(['Đoạn','D3','P4','T2','D/T với D3','P/T với P4','D/T với T2'],detail),
          '- **Dương 3.** Từ 6 sang 12 đoạn, chênh D/T chuyển từ +0,0275 xuống −0,0147. Phần đóng góp A2 thay đổi nhiều nhất, từ −0,1372 xuống −0,1699. A3 vẫn nghiêng về Dương nhưng không đủ bù.',
          '- **Phúc 4.** Chênh P/T từ +0,0141 xuống −0,0075. A2 đổi từ +0,0008 sang −0,0115, A1 và A3 cũng giảm mức ủng hộ Phúc. Đây là hai trường hợp gần ranh giới nên thay cửa sổ và trọng số có thể đảo kết quả.',
          '- **Tài 2.** Cả 14 bản đều gọi là Dương với L2. Ở bản 6 đoạn, A1, A2, A3 đóng góp lần lượt +0,1042, +0,1112, +0,1129 vào điểm D/T, gas chỉ bù −0,0648. Tăng số đoạn chưa giải quyết được xung đột giữa các kênh. Đây là phân tích điểm model, chưa xác nhận nguyên nhân vật lý.',
          '## 3. Cách làm và giới hạn',
          'A0–A3 theo mV trừ trung vị 30 giây cuối nền, gas theo 100 × ln(R/R₀). Chia 120 điểm thành các đoạn liên tiếp, không chồng lấn. Mốc biên i là vị trí làm tròn của 120 × i / số đoạn. Với 7, 9 và 11 đoạn, độ dài lệch nhau tối đa một điểm. Mỗi kênh lấy một trung vị cho mỗi đoạn. Bản 120 đoạn giữ từng điểm nên không còn lọc bằng trung vị.',
          'Hiệu chuẩn riêng từng bản trên cùng 30 lượt ngày 01–03/12, chỉ tính độ lặp lại từ cặp trong cùng phiên. Giữ cách chuẩn hóa, trọng số theo cặp và bỏ phiếu J3. Giữ nguyên quy tắc L2 chọn chuẩn. Không dùng nhãn truy vấn để chọn chuẩn hay học trọng số. Các phiên này đã được xem khi phát triển nên kết quả mang tính thăm dò.',
          'Đã giải nén và chạy lại 14 gói, tổng cộng 3.360 dự đoán. Bản 6 đoạn khớp 240/240 nhãn cũ và các tham số chuẩn hóa, độ tin cậy. Kiểm tra lại sáu mốc khóa L2 bằng trình nhận diện từng gói. Không chạy phần cứng. Dùng Python 3.11 và NumPy theo requirements.txt sau khi giải nén. Ví dụ dưới đây thay D1, P1, T1 và Test bằng thư mục thật chứa raw.csv và metadata.json.',
          '```powershell\npython -B -X utf8 recognize.py --ref D "D1" --ref P "P1" --ref T "T1" --query "Test"\n```',
          'Thêm --policy L2 và lặp --ref cho từng người nếu có nhiều mẫu đăng ký. Mã tái lập trong experiments/j3_windows gồm build.py, replay.py, report.py chạy theo thứ tự bằng web_model_python. Chi tiết phiếu, điểm từng kênh ở runtime/j3_windows trên máy phát triển.',
          '## 4. Mọi thay đổi dự đoán trên 61 trường hợp hợp giờ so với 6 đoạn',
          table(['Đoạn','Ngày','Chuẩn','Mẫu','Cũ → mới','Kết quả'],changes)]
    (DEST/'README.md').write_text('\n\n'.join(text)+'\n',encoding='utf8')
    manifest=read(DEST/'SHA256.json')
    files={k:(DEST/k).read_bytes() for k in [*manifest,'README.md','SHA256.json']}
    assert all(digest(files[k])==sha for k,sha in manifest.items())
    archive(DEST/'J3_windows.zip',files)
    with ZipFile(DEST/'J3_windows.zip') as z:
        assert z.testzip() is None and len(z.namelist())==16
    print('OK',len(matrix),'sizes,',len(changes),'changes')


if __name__=='__main__':
    main()
