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
enc=ResCNN64Predictor(MODEL_DIR,[pkg/'data'])
enc.resolver=SimpleNamespace(resolve=lambda uid:paths[uid])
trials=[]
for p in folders:
    b,e,info=inputs(p,enc)
    trials.append(SimpleNamespace(id=info['trial_id'],baseline=b,exposure=prepare_exposure(e)))
v=scores(enc,trials)[0]
print('versions',list(v))
bundles={k:torch.load(R/f'models/ensemble/gallery_fixed_bme/{k.lower()}_z_bme.pt',weights_only=True,map_location='cpu') for k in ('Gallery','Fixed')}
fi,_,matrix,warnings=prepare_comparison(folders[0],folders[1:],bundles['Gallery'])
print('fusion')
ds=[load_trial(p) for p in folders]
m=Matcher()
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
        for name,a in v.items():save(name,a[i,g])
        c=Case(i,tuple(g),'comparison')
        raw=matrix[0][i,g]
        save('Features36',raw[:,2])
        for name,bundle in bundles.items():
            a=next(iter(score_case(fi,c,matrix,bundle).values()))[0]
            save(name+' Z + BME',a)
            pr=bundle['preset']
            save(name+' Z',normalize(raw,pr['normalization'],bundle.get('fixed'))@pr['weights'])
        for method in METHODS:
            ranking=m.rank(ds[i],{str(j):ds[j] for j in g},method)['ranking']
            by_id={int(x['slot']):x['score'] for x in ranking}
            save('DSRM '+method,[by_id[j] for j in g])
    print(k,{n:sum(x['truth']==x['pred'] for x in a) for n,a in results.items()})
def write(p,obj):p.write_text(json.dumps(obj,ensure_ascii=False,indent=2,allow_nan=False),encoding='utf8')
write(D/'classic_scores.json',out)
s=SessionMatcher({r['person']:ds[idx[r['uuid']]] for r in groups['demo']},[ds[j] for j in controls])
decisions=[dict(uuid=r['uuid'],truth=r['person'],group=r['group'],decision=s.match(ds[i])['research_decision']) for i,r in enumerate(cases)]
print([(r['truth'],r['decision']) for r in decisions])
write(D/'classic_session.json',decisions)
