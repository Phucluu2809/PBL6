"""Create relocatable, independent inference archives. Never import training scripts."""
import ast
import hashlib
import json
from pathlib import Path
from zipfile import ZipFile,ZIP_DEFLATED,ZipInfo
import sys

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
R=ROOT/'runtime'
OLD=R/'shape_dec'
PI=R/'pi_demo_review'
ENC=PI/'BAN_GIAO_ROBONOSE_3_MODELS'
DEC=ROOT/'scripts/oneshot_dec'
J=ROOT/'scripts/oneshot_j3'
K=ROOT/'experiments/oneshot_k1'
DEST=ROOT/'delivery/RoboNose'
sys.path.insert(0,str(ROOT))
from scripts.oneshot_j3.ablation import MODES

RAW='RawScale RawNear RawNorm RawChannel RawShape RawDTW RawCorr RawWaitShape RawWaitScale'.split()
desc={
'Gallery':'Gallery Z+BME trên Pi, kết hợp V3, V4 và Features36 với trọng số 0,15 / 0,57 / 0,28, có quy tắc ưu tiên BME. Bản dựng lại trong dự án.',
'V4':'ResCNN64, ghép ba nhánh trực tiếp và hiệu chỉnh nền, so cosine.',
'Siam':'Siamese 1D CNN, trung bình cosine của ba mạng seed 7, 17 và 27.',
'Proto':'So V4 với trung bình các biến thể của từng chuẩn.',
'Multi':'Trung bình điểm hình dạng, độ dốc và tương quan giữa kênh.',
'Near':'Multi với nền ở 30 giây ngay trước pha tiếp xúc.',
'Fusion':'Kết hợp Proto và Multi với trọng số bằng nhau.',
'D':'Multi có bù trôi nền và trọng số theo độ tin cậy từng kênh.',
'E':'V4 có bù trôi và điều chỉnh theo độ tin cậy tín hiệu.',
'F':'So ba đoạn tín hiệu gồm chờ, tiếp xúc và mức đổi giữa hai pha.',
'G':'Trừ tâm của ba vector chuẩn V4 rồi so cosine. Dùng thêm --policy L2 để chọn chuẩn tự động.',
'J3':'So từng cặp người với trọng số thích nghi. Phiếu bầu quyết định trước điểm biên.',
'K1':'Kết hợp ba nhánh sau khi thử bỏ từng đoạn nền và đánh giá độ ổn định.',
'K2':'Giảm các hướng V4 nhạy với thay đổi nền trong nhóm đăng ký.',
'K2_mix':'Chiếu giảm độ nhạy nền rồi kết hợp ba nhánh.',
'K3':'Xếp hạng cặp, trọng số không âm đã học trên các phiên phát triển.',
'K3_prior':'K3 có điều chuẩn về tỷ trọng của tổ hợp gốc.',
'L1':'Điểm cosine trung bình của đáp ứng và biến thiên sau trừ nền.',
'L2':'Bộ chọn chuẩn bằng chất lượng và độ tách biệt của ba người. Chỉ trả về mẫu chuẩn.',
'F2':'DSRM F2 dùng khoảng cách RMS âm trên đáp ứng đã chuẩn hóa.',
'V1':'ResCNN64 với tiền xử lý ban đầu.',
'V3':'ResCNN64 với hiệu chỉnh ngữ cảnh nền V3.',
'features36':'Khoảng cách Euclid âm trên 36 đặc trưng đã chuẩn hóa.'}
db=json.loads((R/'session_sweep/cases.json').read_text(encoding='utf8'))
names=db['models']+['L1','L1_level','L1_shape']
main=db['main']+['L1','L2']
def family(m):
    if m in MODES:return 'J'
    if m.startswith('K') or m in ['median_only','fixed','v4_only']:return 'K'
    if m in RAW:return 'Raw'
    if m.startswith('L1') or m=='L2':return 'L'
    if m in ['Gallery','V1','V3','V4','features36']:return 'Pi'
    if m=='F2':return 'F2'
    if m.startswith('Siam'):return 'Siam'
    if m in 'Proto Multi Near Fusion Shape Slope Corr DTW'.split():return 'Dec'
    if m in 'LR36 NN36 TemplateCos TemplateSVM SVM SVM_aug'.split():return 'Classic'
    return 'Adaptive'


def extract(source,defs):
    text=source.read_text(encoding='utf-8-sig')
    nodes={n.name:n for n in ast.parse(text).body if isinstance(n,ast.FunctionDef)}
    return '\n\n'.join(ast.get_source_segment(text,nodes[k]) for k in defs.split())+'\n'


def raw(p):
    return p.read_bytes()


def sha(data):
    return hashlib.sha256(data).hexdigest()


def dump(x):
    return json.dumps(x,indent=2,ensure_ascii=False).encode('utf8')


def archive(path,files):
    path.parent.mkdir(parents=True,exist_ok=True)
    with ZipFile(path,'w',ZIP_DEFLATED) as z:
        for key,data in sorted(files.items()):
            info=ZipInfo(key,date_time=(2026,12,20,0,0,0))
            z.writestr(info,data,compress_type=ZIP_DEFLATED)


def card(m):
    f=family(m)
    return dict(family=f,index=RAW.index(m) if m in RAW else None,
        purpose='chính' if m in main else 'đối chứng',
        description=desc.get(m,db['methods'].get(m,'Cấu hình đối chứng '+m+' thuộc nhóm '+f+'.')))


def pack(selected,title):
    cat={m:card(m) for m in selected if m!='L2'}
    families={family(m) for m in selected}
    files={'catalog.json':dump(cat),'recognize.py':raw(HERE/'recognize.py'),'engine.py':raw(HERE/'engine.py'),
           'robonose_s3/__init__.py':b'','robonose_s3/signals.py':raw(ROOT/'robonose_s3/signals.py')}
    q=(ROOT/'experiments/session_quality/quality.py').read_text(encoding='utf8')
    files['quality.py']=q.replace('ROOT=Path(__file__).resolve().parents[2]','ROOT=Path(__file__).resolve().parent').encode()
    def put(name,data):
        files[name]=data.encode('utf8') if isinstance(data,str) else data
    def copytree(src,prefix,ext):
        for p in src.rglob('*'):
            if p.is_file() and p.suffix in ext:
                put(prefix+p.relative_to(src).as_posix(),raw(p))
    deps=['numpy==2.4.6']
    needs_encoder=bool(families.intersection({'K','Pi'}) or set(selected).intersection('G G_dot E E_drift E_weight Time Amp Proto Fusion'.split()))
    if needs_encoder or 'Siam' in families:
        deps.append('torch==2.15.0')
    if needs_encoder:
        copytree(ENC,'encoder/',{'.py','.pt','.json'})
    if 'Gallery' in selected:
        put('robonose_s3/ensemble.py',raw(PI/'robonose_s3/ensemble.py'))
        put('robonose_s3/handoff_bme.py',(PI/'robonose_s3/handoff_bme.py').read_text(encoding='utf8').split('def run_reconstructed')[0])
    if 'Adaptive' in families:
        put('adaptive.py',raw(DEC/'adaptive.py'))
    if 'K' in families:
        for mod in ('model','projection','ranker'):
            put(mod+'.py',raw(K/(mod+'.py')))
        for p in (R/'oneshot_k1/20261220_064058_176615').glob('calibration*.json'):
            put(p.name,raw(p))
    if 'J' in families:
        put('j3/__init__.py',b'')
        for mod in ('pairwise_model','config','features','calibration'):
            put('j3/'+mod+'.py',raw(J/(mod+'.py')))
        for p in (R/'oneshot_j3/20261220_061823_976193').glob('calibration*.json'):
            put(p.name,raw(p))
    if 'F2' in families:
        copytree(OLD/'pi_f2_exact','',{'.py','.json'})
    if families.intersection({'Dec','Siam','Raw','Classic'}):
        put('raw_math.py','import numpy as np\nmed=lambda a:np.median(a,axis=0)\n'+extract(OLD/'analyze.py','unit corr dtw scores'))
    if families.intersection({'Dec','Siam'}):
        header='from pathlib import Path\nimport numpy as np,itertools\nfrom raw_math import unit,dtw\nROOT=Path(__file__).parent\n'
        if 'Siam' in families:
            header+='import torch\nfrom torch import nn\n'
            for p in OLD.glob('siamese_*.pt'):
                put(p.name,raw(p))
        defs='norm signal branches branch_scores prototype'+(' make_net batch' if 'Siam' in families else '')
        put('math_dec.py',header+extract(DEC/'benchmark.py',defs))
    if 'Classic' in families:
        deps.append('scikit-learn==1.9.1')
        put('responses.py',raw(ROOT/'person_classifier_dec01_04/ten_people/RoboNose_Delta/classifier/responses.py'))
        put('classic.py','import numpy as np\nfrom raw_math import unit\nfrom responses import features\n'+extract(OLD/'demo_candidates.py','samples')+extract(OLD/'template_check.py','template'))
    put('requirements.txt','\n'.join(deps)+'\n')
    multi=len(selected)>1
    args=' --model Gallery --model V4 --model K1 --model G' if multi else ''
    eg=' --ref A "D:\\Data\\A1" --ref B "D:\\Data\\B1" --ref C "D:\\Data\\C1"'
    query=' --query "D:\\Data\\Test1"' if cat else ''
    description=card(title)['description'] if not multi else 'Chọn từng model bằng --model. Có thể lặp tham số này để chạy nhiều model với cùng bộ chuẩn. Mặc định dùng Gallery.'
    readme=f"""# RoboNose · {title}

{description}

Giải nén trước khi chạy. Mở PowerShell ngay trong thư mục có recognize.py. Dùng Python 3.11 với môi trường đã có thư viện hoặc cài requirements.txt vào môi trường riêng. Nếu ở máy phát triển, có thể đặt $py bằng web_model_python trong configs/paths.local.json của dự án. Không cần repo gốc hay dữ liệu huấn luyện.

```powershell
$py = "python"
& $py -m pip install -r requirements.txt
& $py -B -X utf8 recognize.py{args}{eg}{query}
& $py -B -X utf8 recognize.py{args} --policy L2{eg} --ref A "D:\\Data\\A2" --ref B "D:\\Data\\B2"{query}
```

Thay từng đường dẫn bằng thư mục lượt đo có metadata.json và raw.csv. Dùng đúng ba nhãn khác nhau trong cùng buổi. Lệnh thứ hai chọn một chuẩn mỗi người từ các mẫu đã xác nhận. L2 ưu tiên ít nhất 3/5 kênh có đáp ứng gấp hai dao động nền, rồi giảm độ tương tự lớn nhất giữa các chuẩn. Nếu cả nhóm yếu, giữ mẫu rõ nhất và đánh dấu weak. Không tự bỏ lượt yếu.

Mọi truy vấn phải đo sau khi đã kết thúc toàn bộ nhóm đăng ký. Bỏ --query để chỉ xem bộ chuẩn. Với model nhận diện, lặp --query để chấm nhiều lượt độc lập. Kết quả JSON có selected, quality và weak. winner là nhãn xếp đầu, scores là điểm thô từng người, không phải xác suất. Một số cấu hình dùng bỏ phiếu trước điểm phụ. Không so trực tiếp độ lớn điểm giữa model.

Bản offline cho dữ liệu HARDWARE hoàn tất, ESP32-S3 80%, 60 giây nền, WAIT 90–91 điểm, 120 giây tiếp xúc. Không dùng cho thu trực tiếp, người lạ hay nhận diện khác phiên. Không có dữ liệu đo trong ZIP. Giữ nguyên file sau giải nén để kiểm SHA256. Mã không sửa mẫu và không học từ truy vấn.
"""
    if not cat:
        readme=readme.split('Mọi truy vấn')[0]+'Gói này chỉ chọn mẫu chuẩn. Dùng các đường dẫn trong selected cho gói nhận diện, hoặc dùng --policy L2 trực tiếp trong gói đó.\n'
    if multi:
        readme+='\n## Danh mục\n\n'+''.join(f"- **{m}** ({v['purpose']}) · {v['description']}\n" for m,v in cat.items())
    put('README.md',readme)
    put('SHA256.json',dump({k:sha(v) for k,v in files.items()}))
    return files


def main_build():
    entries={}
    for name in [*names,'L2','ALL']:
        path=DEST/('RoboNose_ALL.zip' if name=='ALL' else ('models/' if name in main else 'variants/')+name+'.zip')
        files=pack(names if name=='ALL' else [name],name)
        archive(path,files)
        entries[path.relative_to(DEST).as_posix()]=sha(raw(path))
    (DEST/'SHA256.json').write_bytes(dump(entries))
    print('Packaged',len(entries),'archives',sum(p.stat().st_size for p in DEST.rglob('*.zip')))


if __name__=='__main__':
    main_build()
