"""Assemble independent Python modules from the checked 40-40-120 release."""
from pathlib import Path
import csv
import hashlib
import json
import shutil
import subprocess
import sys
import zipfile

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
SRC=ROOT/'delivery/J3_40-40-120_ranked'
OUT=ROOT/'delivery/RoboNose_J3_6_models'
PAIRED=ROOT/'runtime/j3_paired_before_after'
MODELS={
'J3_120':('Hiệu chuẩn từng giây','Bản nên thử đầu tiên khi quan tâm đến sai lệch thời điểm đặt mẫu. Giữ riêng 120 điểm trên mỗi kênh.',
'''**J3_120 · 600 đặc trưng.** Mỗi kênh có 120 cửa sổ rộng một giây. Ghép theo kênh thành 5 × 120 giá trị. Chuẩn hóa mỗi tọa độ bằng center và scale riêng lấy từ hiệu chuẩn 120 đoạn. Dùng hệ số lặp lại r theo từng kênh và mốc thời gian. So sánh toàn bộ 600 tọa độ bằng khoảng cách L1 có trọng số trong [j3/pairwise_model.py](j3/pairwise_model.py). Số 120 chỉ số đoạn, không phải tần số đo.'''),
'J3_55':('Trung vị theo đoạn','Bản đối chứng của J3 ban đầu. Dùng khi cần đối chiếu đúng kết quả 55 đoạn trên cùng khung thu mới.',
'''**J3_55 · 275 đặc trưng.** Chia 120 giây thành 55 đoạn rời nhau bằng cách làm tròn 56 biên cách đều. Mỗi kênh có 45 đoạn dài 2 giây và 10 đoạn dài 3 giây. Lấy trung vị từng đoạn, ghép theo kênh thành 5 × 55 giá trị, chuẩn hóa từng tọa độ với center, scale và dùng hệ số r từ hiệu chuẩn 55 đoạn. [j3/calibration.py](j3/calibration.py) tạo đoạn. [j3/pairwise_model.py](j3/pairwise_model.py) so khoảng cách L1 có trọng số. Các đoạn phủ đủ 120 giây nhưng không giữ riêng từng giá trị 1 Hz.'''),
'Align':('Căn lệch thời gian','Cho phép đường đáp ứng của mẫu thử lệch vài giây so với từng mẫu chuẩn.',
'''**Align · 600 đặc trưng.** Chia đáp ứng từng kênh cho trung vị của 120 scale thuộc kênh đó. Lấy r theo trung vị tương tự. Với mỗi chuẩn, thử 11 độ lệch nguyên từ −5 đến +5 giây. Dùng chung một độ lệch cho cả 5 kênh. Ở mỗi độ lệch, tính L1 trên phần chồng nhau, chia cho tổng trọng số phần đó rồi nhân với 1 + 0,005 × |độ lệch|. Chọn chi phí nhỏ nhất trước khi tính margin. Không đệm điểm ngoài cửa sổ và không kéo giãn cục bộ chuỗi.'''),
'Motion':('Biến thiên theo thời gian','Bổ sung đặc trưng mô tả mức thay đổi của đáp ứng cảm biến ở hai khoảng thời gian.',
'''**Motion · 600 + 910 đặc trưng.** Chuẩn hóa theo trung vị scale và r riêng từng kênh của J3 120. Nhánh chính giữ 120 điểm mỗi kênh. Nhánh phụ dùng trung bình trượt 10 giây, bước 1 giây, thu 111 điểm. Lấy hiệu hai điểm cách nhau 10 và 30 giây để có 101 + 81 giá trị mỗi kênh. Đây là hiệu hữu hạn, không chia cho khoảng thời gian. Chấm từng cặp bằng 0,9 × margin mức đáp ứng + 0,1 × margin biến thiên.'''),
'Contrast':('Chênh lệch giữa các kênh','So sánh hình dạng tương đối của tín hiệu trên các cặp cảm biến cùng thời điểm.',
'''**Contrast · 600 + 1.200 đặc trưng.** Chuẩn hóa đáp ứng theo trung vị scale và r của từng kênh J3 120. Nhánh chính giữ 600 điểm. Nhánh phụ lấy asinh của mỗi kênh đã chuẩn hóa, sau đó lấy hiệu của từng cặp kênh i < j tại cùng giây. Có 10 cặp × 120 điểm, hệ số lặp lại là căn bậc hai của rᵢ × rⱼ. Không tính hệ số tương quan Pearson. Điểm so cặp bằng 0,9 × margin mức đáp ứng + 0,1 × margin chênh lệch kênh.'''),
'Onset':('Đáp ứng đầu WAIT','Khai thác 40 giây tiếp xúc đầu tiên. Nhạy với việc người đo đặt mẫu sớm hay muộn.',
'''**Onset · 600 + 200 đặc trưng.** Nhánh chính lấy 120 giây tín hiệu, nhánh phụ lấy 40 giây đầu WAIT_EXPOSURE. Cả hai dùng cùng mốc nền và phép biến đổi gas, rồi chia cho trung vị scale của từng kênh J3 120. Dùng trung vị r của từng kênh trên từng nhánh. Margin cuối bằng 0,9 × margin mức đáp ứng + 0,1 × margin đầu WAIT. Nếu đặt mẫu muộn, nhánh phụ có thể chứa đoạn chưa tiếp xúc. Đây là biến thể duy nhất dùng riêng tín hiệu 40 giây đầu WAIT để chấm.''')}
GROUPS={'all95':'Tất cả 95 lượt','without_calibration77':'Loại giai đoạn hiệu chuẩn','Nov_day':'Tháng 11 theo ngày',
        'Dec_calibration':'01–03/12 · hiệu chuẩn','previous17':'04, 18, 19, 21/12'}
PUBLIC='from .api import MODEL, check, demo, enroll, load, predict, preview, save, verify\n'
CSV_FIELDS=['group','model','n','before','after','net','kept','lost','gained','wrong_both','before_pct','after_pct','delta_pp']


def csv_rows(path):
    with path.open(encoding='utf-8-sig',newline='') as f:
        return list(csv.DictReader(f))


def csv_write(path,rows):
    with path.open('w',encoding='utf-8-sig',newline='') as f:
        writer=csv.DictWriter(f,fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def write(path,text):
    path.write_text(text.rstrip()+'\n',encoding='utf8')


def render(template,**data):
    text=(HERE/(template+'.in')).read_text(encoding='utf8')
    for key,value in data.items():
        text=text.replace('@'+key+'@',str(value))
    import re
    assert not re.findall(r'@[A-Z_]+@',text),template
    return text


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def checksum(folder):
    files=sorted(f for f in folder.rglob('*') if f.is_file() and f!=folder/'SHA256SUMS.txt')
    write(folder/'SHA256SUMS.txt',''.join(digest(f)+'  '+f.relative_to(folder).as_posix()+'\n' for f in files))


def package(model):
    return 'robonose_'+model.lower()


def matcher(model):
    src=(SRC/'variants.py').read_text(encoding='utf8')
    if model.startswith('J3_'):
        scorer='''# Session.predict performs the complete calibrated J3 vote.
def encode(trial):
    return None  # The base state already holds the reference matrix.


def score(body,trial):
    return {}'''
    else:
        align=''
        distance='[np.sum(w*abs(ref[key]-q[key])) for ref in (a,b)]'
        prior='def prior(key):\n    return np.repeat(R,120)'
        if model=='Align':
            align=src[src.index('def align_distance'):src.index('def pair(')].strip()
            branch=''
            distance='[align_distance(ref[key],q[key],w) for ref in (a,b)]'
            combine='scores["level"]'
        else:
            key={'Motion':'change','Onset':'early','Contrast':'contrast'}[model]
            combine=f'.9*scores["level"]+.1*scores["{key}"]'
            if model=='Motion':
                branch='''    sm=np.lib.stride_tricks.sliding_window_view(y,10,axis=1).mean(-1)
    features["change"]=np.concatenate([sm[:,lag:]-sm[:,:-lag] for lag in (10,30)],axis=1).ravel()'''
                prior='def prior(key):\n    return np.repeat(R,182 if key=="change" else 120)'
            elif model=='Contrast':
                branch='''    left,right=np.triu_indices(5,1)
    comp=np.arcsinh(y)
    features["contrast"]=(comp[left]-comp[right]).ravel()'''
                prior='''def prior(key):
    if key=="contrast":
        i,j=np.triu_indices(5,1)
        return np.repeat(np.sqrt(R[i]*R[j]),120)
    return np.repeat(R,120)'''
            else:
                branch='''    if t.wait is None or t.wait.shape!=(5,40) or not np.isfinite(t.wait).all() or (t.wait[4]<=0).any():
        raise ValueError("Thiếu 40 giây WAIT hợp lệ.")
    w=t.wait-raw["anchor"][:,None]
    w[4]=100*np.log(t.wait[4]/raw["anchor"][4])
    features["early"]=(w/SCALE).ravel()'''
                prior='def prior(key):\n    return np.repeat(R,40 if key=="early" else 120)'
        scorer=render('advanced.py',BRANCH=branch,PRIOR=prior,ALIGN=align,DISTANCE=distance,COMBINE=combine)
    return render('matcher.py',MODEL=model,SEGMENTS=55 if model=='J3_55' else 120,SCORER=scorer)


def code(folder,model):
    (folder/'model').mkdir(parents=True)
    (folder/'j3').mkdir()
    for f in sorted((SRC/'j3').glob('*.py')):
        shutil.copyfile(f,folder/'j3'/f.name)
    for name in ('requirements.txt','model/J3.json'):
        shutil.copyfile(SRC/name,folder/name)
    write(folder/'__init__.py',PUBLIC)
    for name in ('api.py','run.py','test_model.py'):
        write(folder/name,render(name))
    write(folder/'matcher.py',matcher(model))
    if model.startswith('J3_'):
        # Keep original calibrated scorer and avoid dummy feature branches.
        path=folder/'matcher.py'
        write(path,'"""J3 per-window calibration and original adaptive matcher."""\nfrom .j3 import session\n\nMODEL = '+repr(model)+'\nCAL = session.calibration('+('55' if model=='J3_55' else '120')+')')
        path=folder/'api.py'
        a=path.read_text(encoding='utf8').replace('MODEL, CAL, encode, score','MODEL, CAL')
        a=a[:a.index('    pool=')]+'''    body=dict(version=VERSION,model=MODEL,base=base)
'''+a[a.index('    return dict(body=body'):]
        write(path,a.replace('    result.update(score(body,trial))\n',''))
    else:
        # Keep all duplicate and state checks, with the variant as the only decision.
        path=folder/'j3/session.py'
        a=path.read_text(encoding='utf8')
        a=a[:a.index('def preview(snapshot,')]+a[a.index('def quality_info('):]
        a=a.replace('def predict(record,cal,query,','def validate_query(record,cal,query,')
        a=a[:a.index('    r=model.predict(query.signals)')]+'''    return clean(dict(**quality_info(query),cross_session=(q.session,query.boot)!=(b['session'],b['boot']),
                      weak_refs=[k for k,v in b['selected'].items() if v['weak']]))
'''
        write(path,a)
        path=folder/'api.py'
        write(path,path.read_text(encoding='utf8').replace('result=session.predict(','result=session.validate_query('))
    (folder/'results').mkdir()
    demo=subprocess.check_output([sys.executable,'-B','-X','utf8',str(folder/'run.py'),'demo'],cwd=folder)
    assert json.loads(demo)['correct']==3
    write(folder/'results/demo.json',demo.decode('utf8'))
