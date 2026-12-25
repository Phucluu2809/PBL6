"""Exercise the only knob by editing line one of a temporary extracted copy."""
import sys,subprocess,re,json
from pathlib import Path
from zipfile import ZipFile
from tempfile import TemporaryDirectory
from verify_handoff import ROOT, OUT, HAND as SRC, read

with TemporaryDirectory(dir=OUT) as t:
    name='RoboNose_J3_55'
    with ZipFile(SRC.with_name(name+'.zip')) as z:
        assert z.testzip() is None
        z.extractall(t)
    dest=Path(t)/name
    assert len(list((dest/'model').iterdir()))==1
    for p in dest.rglob('*.md'):
        text=p.read_text(encoding='utf8')
        assert 'CAU_HINH.json' not in text and 'models/' not in text
        for link in re.findall(r'\]\(([^)]+)\)',text):
            assert (p.parent/link.split('#')[0]).exists(),link
    sys.path.insert(0,str(dest))
    from j3.session import calibration,enroll,load,predict
    for n in range(6,121):
        assert calibration(n)==read(SRC/f'models/J3_{n:03}.json'),n
    print('All 115 parameter sets are identical to the original ones.',flush=True)
    body=(dest/'run.py').read_text(encoding='utf8')
    assert body.startswith('SO_DOAN = 55')
    def cli(*args,ok=True):
        cmd=[sys.executable,'-B','-X','utf8','run.py',*map(str,args)]
        r=subprocess.run(cmd,cwd=dest,capture_output=True,encoding='utf8')
        if not ok:
            assert r.returncode and 'SO_DOAN' in r.stderr,r.stderr
            return
        assert r.returncode==0,r.stderr
        return json.loads(r.stdout)
    assert cli('verify')['checked']==115
    for size in (2,4,5):
        sim=cli('demo','--people',size)
        assert sim['person_count']==sim['correct']==size
    subprocess.run([sys.executable,'-B','-X','utf8','test_handoff.py'],cwd=dest,check=True)
    data=read(ROOT/'runtime/session_quality/results.json')
    meta=read(ROOT/'runtime/oneshot_j3/20261220_061823_976193/timeline.json')
    paths={a['id']:(ROOT/a['path']).parent for a in meta if a['role']=='test'}
    from itertools import combinations
    for d,x in data.items():
        bank={k:load(paths[v]) for k,v in x['ids'].items()}
        groups={p:[bank[k] for k in group] for p,group in zip('DPT',x['prior'])}
        for labels in [*combinations('DPT',2),tuple('DPT')]:
            cal=calibration(55)
            record=enroll({p:groups[p] for p in labels},cal)
            qs=[q for q in x['groups']['L2']['queries'] if q[0] in labels]
            out=[predict(record,cal,bank[q]) for q in qs]
            assert all(len(r['pairs'])==len(labels)*(len(labels)-1)//2 for r in out)
            hits=sum(r['winner']==q[0] for q,r in zip(qs,out))
            print(d,''.join(labels),hits,'/',len(qs),[q+'='+r['winner'] for q,r in zip(qs,out)],flush=True)
    day=data['19']
    shots={k:paths[uid] for k,uid in day['ids'].items()}
    refs=[]
    for label,group in zip('DPT',day['prior']):
        for k in group:
            refs+=['--ref',label,shots[k]]
    qs=[]
    for k in day['groups']['L2']['queries']:
        qs+=['--query',shots[k]]
    decisions=read(ROOT/'delivery/J3_6_120/decisions.json')
    for count in [55,6,12,30,120]:
        (dest/'run.py').write_text(body.replace('SO_DOAN = 55',f'SO_DOAN = {count}',1),encoding='utf8')
        session=f'phien{count}.json'
        if count==6:
            cli('predict','--session','phien55.json',*qs,ok=False)
        state=cli('enroll','--save',session,*refs)
        assert state['person_count']==3
        assert state['features']==5*count and state['segments']==count
        result=cli('predict','--session',session,*qs)
        assert result['person_count']==3
        guess=[q['winner'] for q in result['queries']]
        expected=[r['prediction'] for r in decisions[str(count)] if r['day']=='19' and r['ref']==['D2','P2','T1'] and r['query'] in ('D3','P4','T2')]
        assert guess==expected
        print(count,state['features'],guess,flush=True)
    (dest/'run.py').write_text(body.replace('SO_DOAN = 55','SO_DOAN = 121',1),encoding='utf8')
    cli('verify',ok=False)
    for n in (6,12,30,55):
        cal=calibration(n)
        total=0
        for d,x in data.items():
            bank={k:load(paths[v]) for k,v in x['ids'].items()}
            for mode in ('first','L2'):
                g=x['groups'][mode]
                groups=x['prior'] if mode=='L2' else [[k] for k in g['ref']]
                state=enroll({p:[bank[k] for k in group] for p,group in zip('DPT',groups)},cal)
                for q in g['queries']:
                    out=predict(state,cal,bank[q])
                    assert out['winner']==next(r['prediction'] for r in decisions[str(n)] if r['day']==d and r['ref']==g['ref'] and r['query']==q)
                    total+=1
        print('real replays',n,total)
    print('OK: archive, settings, documentation, model and predictions')
