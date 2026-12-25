"""Unpack built ZIP files before testing. Reports reside outside every model archive."""
import hashlib
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from zipfile import ZipFile
from collections import Counter
from time import perf_counter

ROOT=Path(__file__).resolve().parents[2]
DEST=ROOT/'delivery/RoboNose'
OUT=ROOT/'runtime/model_delivery'
read=lambda p:json.loads(p.read_text(encoding='utf-8-sig'))
digest=lambda b:hashlib.sha256(b).hexdigest()


def main(folder):
    inventory=read(DEST/'SHA256.json')
    for key,h in inventory.items():
        assert digest((DEST/key).read_bytes())==h
    with ZipFile(DEST/'RoboNose_ALL.zip') as z:
        z.extractall(folder)
    sys.path.insert(0,str(folder))
    import recognize,engine
    recognize.verify()
    cat=engine.catalog
    assert len(cat)==85
    for key in inventory:
        if key=='RoboNose_ALL.zip':
            continue
        with ZipFile(DEST/key) as z:
            assert not z.testzip()
            manifest=json.loads(z.read('SHA256.json'))
            assert all(digest(z.read(p))==h for p,h in manifest.items())
            name=Path(key).stem
            assert json.loads(z.read('catalog.json'))==({name:cat[name]} if name!='L2' else {})
            assert not any(p.endswith('raw.csv') or p.endswith('metadata.json') for p in manifest)
    print('All ZIPs and checksums validated',flush=True)
    data=read(ROOT/'runtime/session_quality/results.json')
    timeline=read(ROOT/'runtime/oneshot_j3/20261220_061823_976193/timeline.json')
    paths={t['id']:(ROOT/t['path']).parent for t in timeline if t['role']=='test'}
    OUT.mkdir(exist_ok=True)
    total=0
    diffs=Counter()
    decisions=[]
    for d,x in data.items():
        start=perf_counter()
        bank={k:engine.Trial(paths[uid]) for k,uid in x['ids'].items()}
        assert all(v.q.sha==x['hashes'][k] for k,v in bank.items())
        for key,g in x['groups'].items():
            if not key.startswith('prefix') or not key[6:].isdigit():
                continue
            prefix=list(bank)[:int(key[6:])]
            choices={p:[bank[k].path for k in prefix if k[0]==p] for p in 'DPT'}
            out=recognize.run(choices,[bank[k].path for k in g['queries']],['Gallery','G','V4','K1'],'L2')
            assert [v['folder'] for v in out['selected'].values()]==[str(bank[k].path) for k in g['ref']]
            for m in ('Gallery','G','V4','K1'):
                assert ''.join(v['results'][m]['winner'] for v in out['queries'])==g['results'][m]
        for m in cat:
            if len(sys.argv)>1 and m not in sys.argv[1:]:
                continue
            for case in x['cases']:
                refs=[bank[k] for k in case['ref']]
                q=bank[case['q']]
                i,s=engine.score(m,refs,q)
                pred='DPT'[i] if i is not None else '?'
                if pred!=case['pred'][m]:
                    diffs[m]+=1
                total+=1
                decisions.append(dict(day=d,model=m,ref=case['ref'],q=case['q'],live=case['live'],winner=pred,scores=s))
        print(d,len(x['cases']),round(perf_counter()-start,2),total,dict(diffs),flush=True)
    print('DONE',total,dict(diffs))
    if len(sys.argv)==1:
        (OUT/'replayed.json').write_text(json.dumps(decisions,allow_nan=False),encoding='utf8')
        assert total==85*240 and not diffs


if __name__=='__main__':
    with TemporaryDirectory(dir=ROOT/'runtime') as tmp:
        main(Path(tmp))
