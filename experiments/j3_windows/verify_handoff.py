"""Test a clean extracted handoff with real project exports, without shipping these exports."""
from pathlib import Path
import json,sys,subprocess,hashlib
from zipfile import ZipFile,ZIP_DEFLATED
from tempfile import TemporaryDirectory
from time import perf_counter

ROOT=Path(__file__).resolve().parents[2]
HAND=ROOT/'delivery/RoboNose_J3_BanGiao'
OUT=ROOT/'runtime/handoff_j3'
OUT.mkdir(exist_ok=True)
read=lambda p:json.loads(p.read_text(encoding='utf-8-sig'))


def pack():
    dest=HAND.with_suffix('.zip')
    with ZipFile(dest,'w',ZIP_DEFLATED) as z:
        for p in sorted(HAND.rglob('*')):
            if not p.is_file() or '__pycache__' in p.parts:
                continue
            assert p.suffix in {'.md','.py','.json','.txt','.png'} and not p.name.startswith('phien')
            assert p.name not in ('metadata.json','raw.csv')
            z.write(p,p.relative_to(HAND.parent))
    with ZipFile(dest) as z:
        assert z.testzip() is None
    print('ZIP',dest.stat().st_size,hashlib.sha256(dest.read_bytes()).hexdigest(),flush=True)
    return dest


def test(folder):
    def cli(*args,ok=True):
        r=subprocess.run([sys.executable,'-B','-X','utf8','run.py',*map(str,args)],cwd=folder,encoding='utf8',capture_output=True)
        if not ok:
            assert r.returncode!=0,r.stdout
            return r.stderr
        assert not r.returncode,r.stderr
        return json.loads(r.stdout)
    sys.path.insert(0,str(folder))
    from j3 import session as ss
    assert ss.BASE==folder
    assert cli('verify')['checked']==115
    assert cli('demo')['segments']==55
    subprocess.run([sys.executable,'-B','-X','utf8','test_handoff.py'],cwd=folder,check=True)
    data=read(ROOT/'runtime/session_quality/results.json')
    files={t['id']:(ROOT/t['path']).parent for t in read(ROOT/'runtime/oneshot_j3/20261220_061823_976193/timeline.json') if t['role']=='test'}
    paths={d:{k:files[uid] for k,uid in x['ids'].items()} for d,x in data.items()}
    banks={d:{k:ss.load(p) for k,p in group.items()} for d,group in paths.items()}
    old=read(ROOT/'delivery/J3_6_120/decisions.json')
    scores=read(ROOT/'delivery/J3_6_120/scores.json')
    print('23 raw exports OK',flush=True)
    info={}
    for n in range(6,121):
        cal=ss.calibration(n)
        expected={(r['day'],tuple(r['ref']),r['query']):r['prediction'] for r in old[str(n)]}
        for mode in ('first','L2'):
            hits=0
            for d,x in data.items():
                group=x['groups'][mode]
                pool=x['prior'] if mode=='L2' else [[k] for k in group['ref']]
                record=ss.enroll({p:[banks[d][k] for k in b] for p,b in zip('DPT',pool)},cal)
                assert [v['trial_id'] for v in record['body']['selected'].values()]==[x['ids'][k] for k in group['ref']]
                for k in group['queries']:
                    r=ss.predict(record,cal,banks[d][k])
                    assert r['winner']==expected[d,tuple(group['ref']),k],(n,d,mode,k)
                    hits+=r['winner']==k[0]
                    if n==55:
                        info.setdefault(mode,[]).append(dict(day=d,q=k,pred=r['winner'],quality=r['Q'],weak=r['weak'],votes=r['votes'],pairs=r['pairs']))
            assert scores[str(n)][mode]==hits
        if n in (6,55):
            for case in old[str(n)]:
                if not case['chronological']:
                    continue
                day=case['day']
                rec=ss.enroll({k[0]:[banks[day][k]] for k in case['ref']},cal)
                assert ss.predict(rec,cal,banks[day][case['query']])['winner']==case['prediction']
        if n%30==0:
            print('through',n,flush=True)
    print('OK all 115 counts × 23 predictions & 61 chronological cases for 6/55',flush=True)
    (OUT/'cases55.json').write_text(json.dumps(info,indent=1),encoding='utf8')
    for d,x in data.items():
        reg=['enroll','--save',f'phien{d}.json']
        for group in x['prior']:
            for k in group:
                reg+=['--ref',k[0],paths[d][k]]
        res=cli(*reg)
        assert res['segments']==55
        assert [v['trial_id'] for v in res['selected'].values()]==[x['ids'][k] for k in x['groups']['L2']['ref']]
        args=['predict','--session',f'phien{d}.json']
        for k in x['groups']['L2']['queries']:
            args+=['--query',paths[d][k]]
        guesses=cli(*args)['queries']
        print('CLI',d,[q['winner'] for q in guesses],flush=True)
        assert [q['winner'] for q in guesses]==[v['pred'] for v in info['L2'] if v['day']==d]
    assert 'tồn tại' in cli(*reg,ok=False)
    assert 'đăng ký' in cli('predict','--session','phien19.json','--query',paths['19']['P3'],ok=False)
    assert 'khác phiên' in cli('predict','--session','phien19.json','--query',paths['4']['D2'],ok=False)
    assert cli('check',paths['19']['P4'])['samples'][0]['weak']
    conf=folder/'CAU_HINH.json'
    for n in (6,120):
        conf.write_text(json.dumps(dict(SO_DOAN=n)),encoding='utf8')
        assert 'SO_DOAN' in cli(*args,ok=False)
        reg[2]=f'new{n}.json'
        args[2]=reg[2]
        assert cli(*reg)['segments']==n
        out=cli(*args)
        assert out['features']==5*n
        assert [v['winner'] for v in out['queries']]==[r['prediction'] for r in old[str(n)] if r['day']=='19' and r['ref']==['D2','P2','T1'] and r['query'] in ('D3','P4','T2')]
    conf.write_text('{"SO_DOAN":121}',encoding='utf8')
    assert 'SO_DOAN' in cli('verify',ok=False)
    print('OK extracted session CLI, settings and guards')


if __name__=='__main__':
    with TemporaryDirectory(dir=OUT) as tmp:
        with ZipFile(pack()) as z:
            z.extractall(tmp)
        test(Path(tmp).resolve()/HAND.name)
