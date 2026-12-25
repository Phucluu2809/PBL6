from itertools import product, combinations
from datetime import datetime
from time import perf_counter
import numpy as np
from .config import PEOPLE, DAYS, save, sha, PAIRS
from .calibration import transform
from .pairwise_model import PairwiseAdaptiveMatcher
from .baseline_adapter import Baselines
from .ablation import MODES


def metrics(rows,m):
    matrix=np.zeros((3,4),int)
    for r in rows:
        v=r['pred'][m]
        matrix[PEOPLE.index(r['truth']),PEOPLE.index(v) if v else 3]+=1
    tp=matrix.diagonal()
    n=matrix.sum(1)
    recall=tp/np.maximum(n,1)
    f1=2*tp/np.maximum(n+matrix.sum(0)[:3],1)
    daily=[[sum(r['pred'][m]==r['truth'] for r in rows if r['day']==d),
            sum(r['day']==d for r in rows)] for d in DAYS]
    assert matrix.sum()==len(rows) and sum(a for a,b in daily)==tp.sum()
    return dict(cm=matrix.tolist(),daily=daily,hits=int(tp.sum()),n=len(rows),ok=int(len(rows)-matrix[:,3].sum()),
                recall=recall.tolist(),ba=recall.mean(),f1=f1.mean(),perfect=sum(a==b for a,b in daily),
                macro_day=np.mean([a/b for a,b in daily]))


def summary(rows):
    stats={}
    for protocol in 'ABC':
        subset=[r for r in rows if r[protocol]]
        stats[protocol]={}
        for m in rows[0]['pred']:
            info=metrics(subset,m)
            changed=[r for r in subset if r['pred'][m]!=r['pred']['J3']]
            info.update(changes=[(r['day'],r['refs'],r['q'],r['pred']['J3'],r['pred'][m]) for r in changed],
                        fixed=sum(r['truth']==r['pred'][m] for r in changed),
                        lost=sum(r['truth']==r['pred']['J3'] for r in changed))
            stats[protocol][m]=info
    return stats


def swaps(rows):
    pairs=[]
    for d in DAYS:
        lookup={(tuple(r['refs']),r['q']):r for r in rows if r['day']==d}
        groups=sorted({g for g,q in lookup})
        for left,right in combinations(groups,2):
            if sum(a!=b for a,b in zip(left,right))!=1:
                continue
            for g,q in lookup:
                if g==left and (right,q) in lookup:
                    a,b=lookup[left,q],lookup[right,q]
                    pairs.append(dict(day=d,left=left,right=right,q=q,truth=a['truth'],
                                      after=a['later'] and b['later'],
                                      pred={m:[a['pred'][m],b['pred'][m]] for m in ('J3','V4','Gallery')}))
    return pairs


def evaluate(tests,cals,out):
    baselines=Baselines(tests)
    models={m:PairwiseAdaptiveMatcher(cals[6 if m=='RH' else 5],mode=m) for m in MODES}
    features={n:{t['id']:transform(t['signals'],cal) for t in tests} for n,cal in cals.items()}
    save(out/'features.json',features)
    rows=[]
    times=dict(enroll=[],predict=[],sizes=[],replay=bool(baselines.engine))
    for d in DAYS:
        group=[t for t in tests if t['day']==d]
        bank=[[t for t in group if t['person']==p] for p in PEOPLE]
        for ix,refs in enumerate(product(*bank)):
            names=[t['label'] for t in refs]
            state=out/f'{d}_{ix:02}'
            state.mkdir()
            for m,model in models.items():
                start=perf_counter()
                model.enroll(refs)
                if m=='J3':
                    times['enroll'].append(1000*(perf_counter()-start))
                    model.save(state/'model.json')
                    times['sizes'].append((state/'model.json').stat().st_size)
                    locked=model.fingerprint()
            for q in group:
                if q['id'] in {t['id'] for t in refs}:
                    continue
                assert q['sha'] not in {t['sha'] for t in refs}
                result={}
                for m,model in models.items():
                    if m=='J3':
                        start=perf_counter()
                        tr=model.predict(q['signals'])
                        times['predict'].append(1000*(perf_counter()-start))
                        assert locked==model.fingerprint()
                        save(state/(q['id']+'.json'),tr)
                        result[m]=tr['pred']
                    else:
                        result[m]=model.score(features[model.cal['n']][q['id']][1])['pred']
                save(state/(q['id']+'.labels.json'),result)
                result.update(baselines.run(q,refs))
                later=q['start']>max(t['start'] for t in refs)
                after_end=q['start']>max(t['end'] for t in refs)
                rows.append(dict(day=d,ix=ix,refs=names,q=q['label'],id=q['id'],pred=result,truth=q['person'],
                                 A=ix==0 and later,B=ix==0,C=True,later=later,after_end=after_end))
        print('session',d,'complete',flush=True)
    assert [sum(r[p] for r in rows) for p in 'ABC']==[13,14,240]
    stats=summary(rows)
    save(out/'predictions.json',rows)
    save(out/'metrics.json',stats)
    save(out/'swaps.json',swaps(rows))
    save(out/'timings.json',times)
    for m in rows[0]['pred']:
        print(m,[stats[p][m]['hits'] for p in 'ABC'],stats['A'][m]['daily'])
    return rows
