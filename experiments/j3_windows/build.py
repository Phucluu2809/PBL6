"""Derive portable time-only packages. Run from the repo with web_model_python."""
from pathlib import Path
from zipfile import ZipFile,ZipInfo,ZIP_DEFLATED
import sys,json,hashlib
import numpy as np

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
DEST=ROOT/'delivery/J3_windows'
OUT=ROOT/'runtime/j3_windows'
SRC=ROOT/'delivery/RoboNose/variants/only_time.zip'
COUNTS=[i for i in range(6,121) if i<=12 or 120%i==0]


def read(p):
    return json.loads(p.read_text(encoding='utf-8-sig'))


def encode(x):
    return json.dumps(x,ensure_ascii=False,allow_nan=False,indent=1).encode('utf8')


def digest(b):
    return hashlib.sha256(b).hexdigest()


def archive(path,items):
    with ZipFile(path,'w') as z:
        for name,content in sorted(items.items()):
            z.writestr(ZipInfo(name,(2026,12,20,0,0,0)),content,compress_type=ZIP_DEFLATED)


def build():
    sys.path.insert(0,str(ROOT))
    from scripts.oneshot_j3.dataset import inventory
    from scripts.oneshot_j3.calibration import reliability,scale_column
    from scripts.oneshot_j3.config import clean,CONFIG,sha,CHANNELS
    from scripts.oneshot_j3.features import response
    import importlib.util
    spec=importlib.util.spec_from_file_location('scripts.oneshot_j3.windows',HERE/'windows.py')
    windows=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(windows)
    data=inventory()
    dev=[t for t in data if t['role']=='dev']
    assert len(dev)==30 and {t['day'] for t in dev}=={1,2,3}
    DEST.mkdir(exist_ok=True,parents=True)
    OUT.mkdir(exist_ok=True,parents=True)
    assert digest(SRC.read_bytes())==read(SRC.parents[1]/'SHA256.json')['variants/only_time.zip']
    with ZipFile(SRC) as z:
        files={k:z.read(k) for k in z.namelist()}
    old=json.loads(files['calibration5.json'])
    assert {(t['id'],t['sha']) for t in dev}=={tuple(t[:2]) for t in old['source']}
    assert old['config']==sha(CONFIG)
    files.pop('calibration6.json',None)
    instructions=files['README.md'].decode('utf8').split('Giải nén trước khi chạy.')[-1].lstrip()
    files['j3/calibration.py']=(HERE/'windows.py').read_bytes()
    manifest={}
    for n in COUNTS:
        cuts=windows.boundaries(n)
        width='–'.join(str(int(k)) for k in np.unique(np.diff(cuts)))
        intervals=list(zip(cuts.tolist(),cuts[1:].tolist()))
        assert [i for a,b in intervals for i in range(a,b)]==list(range(120))
        f=np.stack([windows.medians(t['signals'],n) for t in dev])
        assert f.shape==(30,5*n)
        sample=response(dev[0]['signals'],5)['y']
        np.testing.assert_allclose(f[0],[np.median(row[a:b]) for row in sample for a,b in intervals])
        center,scale,method=zip(*(scale_column(x) for x in f.T))
        r,_,_=reliability((f-center)/scale,dev)
        cols=[dict(group='time',ids=[j],name=f'{CHANNELS[j]}.t{i}',window=[i,end])
              for j in range(5) for i,end in intervals]
        cal=clean(dict(windows=n,n=5,columns=cols,center=center,scale=scale,method=method,r=r,config=sha(CONFIG)))
        if n==6:
            time=[i for i,c in enumerate(old['columns']) if c['group']=='time']
            for field in ('center','scale','r'):
                np.testing.assert_allclose(cal[field],[old[field][i] for i in time],rtol=1e-12,atol=1e-12)
        files['calibration5.json']=encode(cal)
        files['README.md']=(f'# J3 only_time · {n} đoạn × {width} giây · {5*n} đặc trưng\n\n'
            'Bản thử riêng trên năm kênh, hiệu chuẩn ngày 01–03/12. Dùng lệnh bên dưới sau khi giải nén.\n\n'+
            instructions).encode('utf8')
        files['SHA256.json']=encode({k:digest(v) for k,v in files.items() if k!='SHA256.json'})
        path=DEST/f'J3_time_{n:03}.zip'
        archive(path,files)
        manifest[path.name]=digest(path.read_bytes())
        print(n,width,'features',5*n,'valid scales',sum(v is not None for v in cal['scale']))
    (DEST/'SHA256.json').write_bytes(encode(manifest))


if __name__=='__main__':
    build()
