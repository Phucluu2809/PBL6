"""Copy just the frozen calibration tables and inference functions into the handoff."""
from pathlib import Path
from zipfile import ZipFile
import json,hashlib
ROOT=Path(__file__).resolve().parents[2]
DEST=ROOT/'delivery/RoboNose_J3_BanGiao'
SRC=ROOT/'delivery/J3_6_120'


def put(path,data):
    path=DEST/path
    path.parent.mkdir(exist_ok=True,parents=True)
    path.write_bytes(data)


def main():
    expected=json.loads((SRC/'SHA256.json').read_bytes())
    codes={}
    for n in range(6,121):
        path=SRC/f'J3_time_{n:03}.zip'
        assert hashlib.sha256(path.read_bytes()).hexdigest()==expected[path.name]
        with ZipFile(path) as z:
            for k in ['j3/config.py','j3/calibration.py','j3/features.py','j3/pairwise_model.py','quality.py','robonose_s3/signals.py']:
                content=z.read(k).decode('utf8').replace('\r\r\n','\n').replace('\r\n','\n')
                assert content==codes.setdefault(k,content)
            cal=json.loads(z.read('calibration5.json'))
            assert cal['windows']==n and len(cal['columns'])==n*5
            put(f'models/J3_{n:03}.json',z.read('calibration5.json'))
    tables={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted((DEST/'models').glob('J3_*.json'))}
    assert len(tables)==115
    put('models/SHA256.json',json.dumps(tables,indent=2).encode('utf8'))
    for k,v in codes.items():
        if k=='j3/config.py':
            v='\n'.join(l for l in v.splitlines() if not l.startswith(('PEOPLE =','ROOT =','from pathlib'))) + '\n'
        elif k=='j3/features.py':
            v='import numpy as np\n\n\n'+v[v.index('def slope('):v.index('def extract(')]
        elif k=='quality.py':
            v='from dataclasses import dataclass\nfrom itertools import product\nimport numpy as np\n\n'+v[v.index('FLOOR='):v.index('def read_trial(')]+v[v.index('def choose('):v.index('def match(')]
            k='j3/quality.py'
        elif k=='robonose_s3/signals.py':
            k='j3/signals.py'
        put(k,v.encode('utf8'))
    put('j3/__init__.py',b'"""RoboNose J3 time-only inference."""\n')
    put('results/scores.json',(SRC/'scores.json').read_bytes())
    text=(SRC/'README.md').read_text(encoding='utf8')
    text=text[:text.index('Xem [dự đoán từng trường hợp]')]
    text=text.replace('Bấm số đoạn để mở ZIP tương ứng.', 'Các liên kết mở bảng tham số tương ứng. Đổi SO_DOAN ở thư mục gốc để dùng một bản khác.').replace('](J3_time_','](../models/J3_').replace('.zip)', '.json)').replace('Đoạn / ZIP','Đoạn / tham số')
    put('results/115_cau_hinh.md',text.encode('utf8'))


if __name__=='__main__':
    main()
