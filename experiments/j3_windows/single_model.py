"""Assemble a single adjustable J3 package. Keep the previous handoff untouched."""
import json,sys,subprocess
from pathlib import Path
from zipfile import ZipFile,ZIP_DEFLATED
from verify_handoff import HAND as SRC, read
DEST=SRC.with_name('RoboNose_J3_55')


def put(name,text):
    path=DEST/name
    path.parent.mkdir(parents=True,exist_ok=True)
    path.write_text(text,encoding='utf8')


def build():
    sys.path.insert(0,str(DEST))
    from j3.config import sha
    bank={}
    digests=read(SRC/'models/SHA256.json')
    for n in range(6,121):
        p=SRC/'models'/f'J3_{n:03}.json'
        assert sha(p.read_bytes())==digests[p.name]
        cal=read(p)
        for i,c in enumerate(cal['columns']):
            a,b=c['window']
            slot=bank.setdefault(f'{a}:{b}',[None]*5)
            j=c['ids'][0]
            item=[cal[k][i] for k in ('center','scale','method','r')]
            assert slot[j] is None or slot[j]==item
            slot[j]=item
    assert len(bank)==753 and all(all(row) for row in bank.values())
    model=dict(name='J3 only_time',config=cal['config'],sha256=sha(bank),
               channel_order=['A0','A1','A2','A3','Gas'],fields=['center','scale','method','r'],intervals=bank)
    put('model/J3.json',json.dumps(model,ensure_ascii=False,allow_nan=False,separators=(',',':')))
    print('unique intervals',len(bank))
    # The flexible runtime, docs and tests live in DEST. Never regenerate them
    # from the older, fixed three-person package.
    subprocess.run([sys.executable,'-B',str(Path(__file__).with_name('handoff_figures.py')),'--single'],check=True)
    files=[DEST/k for k in ['README.md','KIEN_TRUC.md','KIEM_NGHIEM.md','requirements.txt','run.py','test_handoff.py','model/J3.json','results/cases55.json','results/scores.json','results/115_cau_hinh.md','images/thu_115_ban.png','images/kien_truc.png']]
    files+=list((DEST/'j3').glob('*.py'))
    with ZipFile(DEST.with_suffix('.zip'),'w',ZIP_DEFLATED) as z:
        for p in files:
            z.write(p,p.relative_to(DEST.parent))
    print('ZIP',len(files),'files',DEST.with_suffix('.zip').stat().st_size,'bytes')


if __name__=='__main__':
    build()
