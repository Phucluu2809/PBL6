"""Integration regression for an extracted handoff, independent of the web."""
import importlib
import json
import re
import sys
import subprocess
from functools import lru_cache
from pathlib import Path
from build import ROOT, MODELS, package, PAIRED, csv_rows, digest

dest=Path(sys.argv[1])
sys.path.insert(0,str(dest))
data={r['uuid']:ROOT/r['folder'] for r in csv_rows(ROOT/'runtime/j3_archive_replay/inventory.csv')}
history=csv_rows(PAIRED/'paired_trials.csv')


def run(folder,*args):
    result=subprocess.run([sys.executable,'-B','-X','utf8',*args],cwd=folder,capture_output=True,encoding='utf8')
    if result.returncode:
        raise AssertionError((args,result.stdout,result.stderr))
    return result.stdout


def test(model):
    folder=dest/package(model)
    engine=importlib.import_module(package(model))
    assert Path(engine.__file__).parent==folder and engine.MODEL==model
    assert engine.verify()['status']=='OK'
    run(folder,'test_model.py')
    assert json.loads(run(folder,'run.py','demo'))==json.loads((folder/'results/demo.json').read_bytes())
    @lru_cache(None)
    def read(uid):
        return engine.api.session.load(data[uid])
    @lru_cache(None)
    def enroll(ids):
        return engine.enroll({name:[read(uid)] for uid,name in zip(ids,[people[u] for u in ids])})
    selected=[r for r in history if r['model']==model and r['group'] in ('Nov_day','Dec_calibration','previous17')]
    assert len(selected)==95 and len({r['query_id'] for r in selected})==95
    people={}
    for r in csv_rows(ROOT/'runtime/j3_day_retest/predictions.csv'):
        if r['mode']!='cut':continue
        for u,name in zip(r['reference_ids'].split(),r['ref_labels'].split(' | ')):
            assert people.setdefault(u,name)==name
    live_count=0
    for r in selected:
        uid=r['query_id']
        ids=tuple(r['reference_ids'].split())
        state=enroll(ids)
        pred=engine.predict(state,read(uid))
        assert pred['winner']==r['after'],(model,r,pred)
        if r['group']=='previous17':
            rows=csv_rows(data[uid]/'raw.csv')
            rows=[x for x in rows if x['phase'] in ('BASELINE','WAIT_EXPOSURE','EXPOSURE')]
            meta=json.loads((data[uid]/'metadata.json').read_bytes())
            meta['status']='ACTIVE'
            snapshot=dict(mode='HARDWARE',phase='RECOVERY',now=float(rows[-1]['mono_s'])+1,
                          history=rows,trial=meta)
            result=engine.preview(state,snapshot)
            assert result==dict(pred,preview=True)
            live_count+=1
    assert live_count==17
    last=selected[-1]
    ids=last['reference_ids'].split()
    args=sum((['--ref',people[u],str(data[u])] for u in ids),[])
    path=dest.parent/(package(model)+'_state.json')
    query=data[last['query_id']]
    run(folder,'run.py','enroll',*args,'--save',str(path))
    output=json.loads(run(folder,'run.py','predict','--session',str(path),'--query',str(query)))
    direct=json.loads(run(folder,'run.py','compare',*args,'--query',str(query)))
    assert direct==output
    assert direct['queries']==[engine.predict(engine.load(path),query)]
    print(model,'6 unit tests, CLI, 95 predictions, 17 previews OK',flush=True)


for md in dest.rglob('*.md'):
    doc=md.read_text(encoding='utf8')
    assert all((md.parent/name).is_file() for name in re.findall(r'\]\(([^)]+)\)',doc))
    assert 'D:/PBL6' not in doc
for line in (dest/'SHA256SUMS.txt').read_text(encoding='utf8').splitlines():
    h,name=line.split('  ',1)
    assert digest(dest/name)==h
print(run(dest,'demo_all.py'),flush=True)
for name in MODELS:
    test(name)
print('All packages OK')
