"""Read-only baseline comparison. Import only the private copy of the encoder bundle."""
import csv
from datetime import datetime
import hashlib
import itertools
import json
from pathlib import Path
import shutil
import sys
from time import perf_counter

import numpy as np
import torch
from model import Encoder, Matcher, MEMBERS, PRIOR
from projection import K2
import ranker

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
BUNDLE = ROOT/'runtime/pi_demo_review/BAN_GIAO_ROBONOSE_3_MODELS'
OLD = ROOT/'runtime/oneshot_j3/20261220_061823_976193'


def read(p):
    return json.loads(p.read_text(encoding='utf-8-sig'))


def store(p,x):
    p.write_text(json.dumps(x, ensure_ascii=False, allow_nan=False, indent=2),encoding='utf8')


def digest(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def inventory():
    return {str(p.relative_to(ROOT)): digest(p) for p in BUNDLE.rglob('*') if p.is_file()}


def inputs(raw, values):
    with raw.open(encoding='utf-8-sig') as f:
        rows=list(csv.DictReader(f))
    def phase(k,n):
        selected=[r for r in rows if r['phase']==k]
        if (len(selected)!=n or not all(r['air_path_commanded']=='SAMPLE' and
            float(r['pump_pwm_pct'])==80 and r['profile_id']=='s3_bringup_300_100_t2h2p4.v1'
            for r in selected)):
            raise ValueError('Unexpected collection protocol')
        if not np.all(np.abs(np.diff([float(r['mono_s']) for r in selected])-1)<=.101):
            raise ValueError('Timing')
        return selected
    b,e = phase('BASELINE',60),phase('EXPOSURE',120)
    start=float(e[0]['mono_s'])
    w=[r for r in rows if r['phase']=='WAIT_EXPOSURE' and r['air_path_commanded']=='SAMPLE'
       and float(r['mono_s'])<start][-30:]
    if len(w)!=30 or not np.all(np.abs(np.diff([float(r['mono_s']) for r in w]+[start])-1)<=.101):
        raise ValueError('WAIT timing')
    return tuple(values(part,part[0]['phase']) for part in (b,e,w))


def prepare(folder):
    dest=folder/'encoder'
    shutil.copytree(BUNDLE,dest,ignore=shutil.ignore_patterns('__pycache__','*.pyc'))
    sys.path.insert(0,str(dest))
    import predict
    from handoff_core.core import _values, features
    assert Path(predict.__file__).resolve().parent==dest.resolve()
    models={name:predict.TrialModel(name) for name in MEMBERS}
    return Encoder(models,features),_values


def main():
    torch.set_num_threads(1)
    torch.use_deterministic_algorithms(True)
    folder=ROOT/'runtime/oneshot_k1'/datetime.now().strftime('%Y%m%d_%H%M%S_%f')
    folder.mkdir(parents=True)
    print(folder, flush=True)
    meta=read(OLD/'timeline.json')
    dev=[t for t in meta if t['role']=='dev']
    usable={s for s in {t['sid'] for t in dev} if len({t['person'] for t in dev if t['sid']==s})>=2}
    dev=[t for t in dev if t['sid'] in usable]
    test=[t for t in meta if t['role']=='test']
    assert {t['sha'] for t in dev}.isdisjoint(t['sha'] for t in test)
    subset=dev+test
    locked=dict(code={p.name:digest(p) for p in HERE.glob('*.py')},bundle=inventory(),
                trials={t['id']:t['sha'] for t in subset},prior=PRIOR.tolist(),
                policy='All closed-set queries. Flag if any view changes winner. No refits.',
                timeline=digest(OLD/'timeline.json'), comparison=digest(OLD/'predictions.json'))
    store(folder/'lock.json',locked)
    encoder,values=prepare(folder)
    signatures={}
    encode_ms=[]
    for t in subset:
        raw=ROOT/t['path']
        assert digest(raw)==t['sha']
        signals=inputs(raw,values)
        start=perf_counter()
        signatures[t['id']]=encoder.encode(*signals)
        encode_ms.append(1000*(perf_counter()-start))
    store(folder/'diagnostics.json',{k:s.diagnostics for k,s in signatures.items()})
    calibration=ranker.fit(dev,{t['id']:signatures[t['id']] for t in dev})
    store(folder/'calibration.json',calibration)
    anchored=ranker.fit(dev,{t['id']:signatures[t['id']] for t in dev},anchored=True)
    store(folder/'calibration_prior.json',anchored)
    print('K3',calibration)
    # Trial labels are used only to create a valid enrollment and by evaluation.
    tasks=[]
    for sid in sorted({t['sid'] for t in test}):
        g=sorted([t for t in subset if t['sid']==sid],key=lambda t:t['start'])
        people=sorted({t['person'] for t in g})
        assert len(people)==3
        bank=[[t for t in g if t['person']==p] for p in people]
        for ix,refs in enumerate(itertools.product(*bank)):
            ids=[r['id'] for r in refs]
            matcher=Matcher([signatures[u] for u in ids])
            k2=K2(matcher.refs)
            for q in g:
                if q['id'] in ids:
                    continue
                result=matcher.match(signatures[q['id']])
                projection=k2.match(signatures[q['id']])
                result['pred'].update(projection['pred'])
                result['scores'].update(projection['scores'])
                k3=ranker.match(signatures[q['id']],matcher.refs,calibration)
                result['pred']['K3']=k3['index']
                result['scores']['K3']=k3['scores']
                result['contributions']=k3['contributions']
                other=ranker.match(signatures[q['id']],matcher.refs,anchored)
                result['pred']['K3_prior']=other['index']
                result['scores']['K3_prior']=other['scores']
                result['contributions_prior']=other['contributions']
                tasks.append(dict(refs=ids,query=q['id'],first=ix==0,
                                  live=ix==0 and q['start']>max(t['end'] for t in refs),
                                  result=result))
    store(folder/'blind.json',tasks)
    old=read(OLD/'predictions.json')
    prior={(tuple(r['refs']),r['id']):r for r in old}
    by={t['id']:t for t in subset}
    rows=[]
    for item in read(folder/'blind.json'):
        q=by[item['query']]
        refs=[by[k] for k in item['refs']]
        pred={k:refs[i]['person'] for k,i in item['result']['pred'].items()}
        key=tuple(t['label'] for t in refs)
        if q['role']=='test':
            base=prior[key,q['id']]
            assert base['A']==item['live'] and base['truth']==q['person']
            assert base['pred']['V4']==pred['V4']
            pred['Gallery']=base['pred']['Gallery']
        rows.append(dict(day=q['day'],query=q['label'],truth=q['person'],pred=pred,refs=key,
                         live=item['live'],first=item['first'],stability=item['result']['stability'],
                         gap=item['result']['gap']))
    assert inventory()==locked['bundle']
    assert all(digest(ROOT/t['path'])==t['sha'] for t in subset)
    store(folder/'scored.json',rows)
    store(folder/'runtime.json',dict(encode_ms=encode_ms))
    for d in (4,18,19):
        allrows=[a for a in rows if a['day']==d]
        live=[a for a in allrows if a['live']]
        offline=[a for a in allrows if a['first']]
        print(d,len(live),len(offline),len(allrows),{m:[sum(a['pred'][m]==a['truth'] for a in ss)
              for ss in (live,offline,allrows)] for m in live[0]['pred']})
        for a in live:
            print(a['query'],a['pred']['K1'],round(a['stability'],2),round(a['gap'],3))


if __name__=='__main__':
    main()
