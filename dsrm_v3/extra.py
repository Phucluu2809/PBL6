"""Offline replay of the original frozen matchers, without fitting."""
import json, sys, hashlib
from pathlib import Path
from types import SimpleNamespace
D=Path(__file__).resolve().parent
R=D.parent
sys.path.insert(0,str(R))
import torch
torch.set_num_threads(1)
from scripts.compare_same_person_v1_v5 import scores, MODEL_DIR, ResCNN64Predictor
from models_v5.preprocessing import inputs, prepare_exposure
from scripts.compare_ensemble_trials import prepare_comparison
from scripts.benchmark_three_model_ensemble import Case
from scripts.benchmark_robust_ensemble import score_case, normalize
from BAN_GIAO_ROBONOSE_DSRM.dsrm import Matcher, load_trial, ROOT, METHODS
from BAN_GIAO_ROBONOSE_DSRM.dsrm.session_match import SessionMatcher
def read(p):return json.loads(p.read_text(encoding='utf8'))
pkg=R/'person_classifier_dec01_04/ten_people/RoboNose_Delta'
groups={k:read(D/k/'base/lock.json')['train'] for k in ('mix','dec','matched')}
cases=read(D/'scores.json')['cases']
rows=cases+groups['mix']
paths={r['uuid']:pkg/'data'/r['source'] for r in groups['mix']}
for base in (R/'data/test',pkg/'TEST_3_NGUOI'):
    for p in base.rglob('metadata.json'):
        paths[read(p).get('trial_id')]=p.parent
folders=[paths[r['uuid']] for r in rows]
idx={r['uuid']:i for i,r in enumerate(rows)}
assert len(idx)==len(rows)==len(set(r['sha256'] for r in rows))==159
for r,p in zip(rows,folders):
    assert hashlib.sha256((p/'raw.csv').read_bytes()).hexdigest()==r['sha256'],p
    assert read(p/'metadata.json')['trial_id']==r['uuid']
known=[i for i,r in enumerate(cases) if r['group']=='known']
assert len(known)==7
print('checked',len(rows),METHODS)

from scripts.compare_ensemble_trials import check_bundle, predict, fuse
from models_v2.learned import inputs as inp,load_corrector,CHECKPOINT
from models_v5.encoder import load_model,vectors
import numpy as np
def bundle(k):
    return torch.load(R/'models/ensemble'/k/'checkpoint.pt',weights_only=True,map_location='cpu')
learn=bundle('learned_fusion')
rob=bundle('gallery_fixed_bme')
fi,_,mat,_=prepare_comparison(folders[0],folders[1:],learn)
check_bundle(fi,rob)
rm=fi.matrices(states=rob['fronts'])
enc=ResCNN64Predictor(MODEL_DIR,[pkg/'data'])
t=[inp(p,enc) for p in folders]
b,x=(torch.stack(v) for v in zip(*(u[:2] for u in t)))
with torch.inference_mode():
    z=enc.model.encode(load_corrector(enc,CHECKPOINT)(b,x))
    v2=(z@z.T).clamp(-1,1)
print('fusion ready')
q=read(R/'runtime/ensemble/one_shot_open_set/results.json')['queries']
ids=q['demo_after_enrollment']['gallery_bme_capped'][0]['gallery']
groups['demo']=[rows[idx[u]] for u in ids]
controls=[idx[x['uuid']] for x in q['demo_earlier_outsiders']['gallery_bme_capped'][:3]]
assert [rows[j]['person'] for j in controls]==['Huy']*3
assert [r['person'] for r in groups['demo']]==['Dương','Phúc','Tài']
out={}
for k,refs in groups.items():
    g=[idx[r['uuid']] for r in refs]
    assert all(rows[j]['sha256']==r['sha256'] and rows[j]['person']==r['person'] for j,r in zip(g,refs))
    results=out[k]={}
    for i in known:
        def save(name,values):
            best={}
            for j,x in zip(g,values,strict=True):
                person=rows[j]['person']
                best[person]=max(best.get(person,-float('inf')),float(x))
            top=max(best.values())
            winners=[p for p,x in best.items() if x==top]
            results.setdefault(name,[]).append(dict(uuid=rows[i]['uuid'],truth=rows[i]['person'],pred=winners[0] if len(winners)==1 else None,scores=best))

        save('V2 initial',v2[i,g])
        c=Case(i,tuple(g),'comparison')
        row=fi.evidence(c,mat)
        for name,state in learn['models'].items():
            save(name,predict(name,state,row)[0])
        for name,(a,_) in score_case(fi,c,rm,rob).items():
            if name in ('anchored_gate','anchored_bme','fixed_a1_bme'):save(name,a)
        for name,mode,w in [('RRF','rrf',(1/3,)*3),('MinMax','gallery_minmax',(1/3,)*3),('Fixed 8-66-26','fixed_zscore',(.08,.66,.26))]:
            save(name,fuse(row.scores,mode,weights=w,calibration=learn['fixed'])[0])
    print(k,{n:sum(x['truth']==x['pred'] for x in a) for n,a in results.items()})
def write(p,obj):p.write_text(json.dumps(obj,ensure_ascii=False,indent=2,allow_nan=False),encoding='utf8')
write(D/'extra_scores.json',out)
