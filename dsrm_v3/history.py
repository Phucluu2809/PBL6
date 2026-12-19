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


import numpy as np
from models_v5.preprocessing import CORRECTOR
from scripts.benchmark_open_set_next import Benchmark, channel_distances
from scripts.benchmark_open_set_amev import Experiment
from scripts.benchmark_adaptive_candidate_rescue import draft,rescue,evidence_strength
from scripts.benchmark_unknown_softmin import softmin,session_fusion
from scripts.benchmark_cross_session_preprocessing import mad_front,FRONTS,baseline_levels
from scripts.benchmark_baseline_v5 import read_trace
from scripts.benchmark_siamese_triplet import normalized_features,response,training_trials,CALIBRATION_END
from copy import copy
from collections import Counter
H=R/'runtime/ensemble'
def get(k):return read(H/(k+'.json'))
def torchload(p):return torch.load(p,weights_only=True,map_location='cpu')
q=get('one_shot_open_set/results')['queries']
ids=q['demo_after_enrollment']['gallery_bme_capped'][0]['gallery']
groups['demo']=[rows[idx[u]] for u in ids]
m=get('open_set_december/metric_learning_model')
sm=get('open_set_december/softmin_results')
cal=get('candidate_rescue_next/calibration')
P=sm['parameters']
bundles={}
for n,h in m['preset_sha256'].items():
    p=R/'models/ensemble/gallery_fixed_bme'/n
    assert hashlib.sha256(p.read_bytes()).hexdigest()==h
    bundles[n.split('_')[0]+'_bme']=torchload(p)
fi,_,mat,_=prepare_comparison(folders[0],folders[1:],bundles['fixed_bme'])
assert mat[-1][2]==m['preprocessing']
enc=fi.encoder
pilot=torchload(R/'runtime/loc_data_v3_01_04_pilot/v5_clean_pilot.pt')
for key,name in [('encoder_sha256','model.pt'),('settings_sha256','model.json')]:
    assert pilot[key]==hashlib.sha256((MODEL_DIR/name).read_bytes()).hexdigest()
assert all(u not in idx or idx[u]>=len(cases) for u,h in pilot['training_trials'])
corrector=CORRECTOR(**pilot['corrector_options'])
corrector.load_state_dict(pilot['weights'])
corrector.eval()
v=[inputs(p,enc) for p in folders]
with torch.inference_mode():
    z=enc.model.encode(corrector(torch.stack([x[0] for x in v]),torch.stack([prepare_exposure(x[1]) for x in v])))
    pilot_scores=(z@z.T).numpy()
print('pilot ready')
fi.trials=[SimpleNamespace(id=r['uuid'],session=read(p/'metadata.json')['session_id'],label=r['person'],raw_hash=r['sha256']) for r,p in zip(rows,folders)]
b=Benchmark.__new__(Benchmark)
b.inputs=fi;b.matrix=mat;b.bundles=bundles
b.global_radius=np.array(P['global_channel_radius'])
b.radii={p:np.array(a) for p,a in P['identity_channel_radii'].items()}
b.caps=np.array(P['channel_caps'])
f=mat[4]
b.squared=channel_distances(f[:,None],f[None])
b.residuals=np.sqrt(b.squared)
class Legacy:
    gallery_radii=Experiment.gallery_radii
    trials=fi.trials
    radius=P['legacy_global_radius']
    distance=np.sqrt(b.squared.sum(-1))
    def scores(self,q,g,labels):
        radii=self.gallery_radii(g,labels)
        x=self.distance[q,g]
        return dict(radius=-np.maximum(x/np.array([radii[p] for p in labels]),x/(1.5*self.radius)),capped=-np.sqrt(np.minimum(b.squared[q,g],P['legacy_capped']).sum(-1)))
b.legacy=Legacy()
traces=[read_trace(p) for p in folders]
base,ex=(np.stack([tr[i] for tr in traces]) for i in (0,1))
levels=baseline_levels(base,traces)
branches={}
for n,state in get('cross_session_next/correction_artifact')['variants'].items():
    if n=='C0':continue
    obj=copy(fi);obj.fronts=list(fi.fronts)
    for i in state['corrected_front_indices']:
        anchor,mode=FRONTS[i]
        if mode=='std_base':obj.fronts[i]=mad_front(ex,base,levels[anchor])
    branches[n]=obj.matrices(states=state['fronts'])[0]
print('MAD ready')
out={}
for tag,refs in groups.items():
    g=[idx[r['uuid']] for r in refs]
    bank=out[tag]={}
    labels=[r['person'] for r in refs]
    sessions=[r['session'] for r in refs]
    for i in known:
        def save(n,a):
            if not isinstance(a,dict):
                a={p:max(float(x) for x,y in zip(a,labels,strict=True) if y==p) for p in set(labels)}
            top=max(a.values())
            winners=[p for p,x in a.items() if x==top]
            bank.setdefault(n,[]).append(winners[0] if len(winners)==1 else 'TIE')
        save('V5 pilot adapter',pilot_scores[i,g])
        for k in ['weights','shrunk_weights']:
            save('Triplet '+k,-np.linalg.norm((f[i]-f[g])*np.sqrt(m[k]),axis=1))
        for n,M in branches.items():
            for j in range(3):save(n+['_V3','_V4','_F36'][j],M[i,g,j])
        row=b.build(Case(i,tuple(g),'comparison'),True)
        for key in ['no_a1','capped','radius','channel_radius','channel_radius_capped']:
            save(key,dict(zip(row.people,row.scores[key])))
        center,scale=np.transpose([sm['archive_score_scales'][k] for k in ('v3','v4','f36')])
        z=(row.raw-center)/scale
        for beta in (0,1,3):
            best={p:z[np.array(labels)==p].max(0) for p in row.people}
            save(f'Softmin-ID-{beta}',{p:float(softmin(a[:2].mean(),a[2],beta)) for p,a in best.items()})
            for alpha in (0,.5):
                save(f'Softmin-ref-{beta}-{alpha}',session_fusion(labels,sessions,softmin(z[:,:2].mean(1),z[:,2],beta),alpha))
        for fold in cal['folds']:
            if fold['scenario']!='original':continue
            cuts=fold['verifier_thresholds']
            item=next(draft(b,[({'uuid':rows[i]['uuid'],'gallery':g},(row,None,None))],cuts))
            item=evidence_strength(item,cuts,cal['archive_scales']['original'])
            for method in ('B0','R1','R2a','R2b','R3'):
                state,_,who,_=rescue(item,method,fold['guards'].get(method,{}).get('threshold'))
                bank.setdefault(f"Rescue {fold['day']} {fold['target']} {method}",[]).append(who or state)
    print(tag,len(bank))
    (D/'history_scores.json').write_text(json.dumps(out,ensure_ascii=False,indent=1),encoding='utf8')
