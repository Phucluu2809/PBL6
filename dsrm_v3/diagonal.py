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

saved=read(R/'runtime/benchmark_siamese_triplet.json')
data=R/'data'
encoder=ResCNN64Predictor(MODEL_DIR,[data])
archive=training_trials(data,encoder,None)
assert len(archive)==saved['archive']
print(len(archive))
catalog={}
for p in sorted(data.rglob('trials/*/metadata.json'),key=lambda x:x.is_relative_to(data/'hardware')):
    catalog.setdefault(read(p)['trial_id'],p.parent)
traces=[read_trace(catalog[r.id]) for r in archive]+[read_trace(p) for p in folders]
assert not {r.id for r in archive}&{rows[i]['uuid'] for i in known}
base,ex=(np.stack([tr[i] for tr in traces]) for i in (0,1))
levels=baseline_levels(base,traces)
native=response(ex,base,levels['median30'],'mixed')
train=list(range(len(archive)))
early=[i for i,r in enumerate(archive) if r.day<=CALIBRATION_END]
out={t:{} for t in groups}
for name,v in saved['results'].items():
    values=response(ex,base,levels[name.split('/')[0]],'std_base')
    f=normalized_features(values,native,encoder,early,train)[len(archive):]
    w=torch.tensor(v['weights'] if v['weights'] is not None else [1.]*36)
    dist=torch.cdist(f*w.sqrt(),f*w.sqrt())
    for t,refs in groups.items():
        g=[idx[r['uuid']] for r in refs]
        out[t][name]=[rows[g[int(dist[i,g].argmin())]]['person'] for i in known]
print(out['mix'])
(D/'diagonal.json').write_text(json.dumps(out,indent=1,ensure_ascii=False),encoding='utf8')
