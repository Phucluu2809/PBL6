"""Evaluation only. The model never sees labels or the diagnostics in this file."""
from collections import Counter
from pathlib import Path
import json
import sys
from run import OLD, read, store, inventory, digest, ROOT


def check(folder):
    scored=read(folder/'scored.json')
    traces=read(folder/'blind.json')
    lock=read(folder/'lock.json')
    assert inventory()==lock['bundle']
    assert digest(OLD/'predictions.json')==lock['comparison']
    assert digest(OLD/'timeline.json')==lock['timeline']
    index={t['id']:t for t in read(OLD/'timeline.json') if t['id'] in lock['trials']}
    assert len({t['sha'] for t in index.values()})==len(index)==48
    for t in index.values():
        assert digest(ROOT/t['path'])==t['sha']
    diagnostics=read(folder/'diagnostics.json')
    assert len(scored)==len(traces)==240
    assert sum(r['live'] for r in scored)==13
    assert sum(r['first'] for r in scored)==14
    assert len({tuple(a['refs']) for a in traces})==48
    for r,b in zip(scored,traces):
        ref=b['refs']
        assert len(set(ref+[b['query']]))==4
        assert len({index[k]['sid'] for k in ref+[b['query']]})==1
        assert all(index[k]['role']=='test' for k in ref+[b['query']])
        assert r['truth']==index[b['query']]['person']
        assert sum(b['result']['votes'])==37
        for m,idx in b['result']['pred'].items():
            s=b['result']['scores'][m]
            assert s[idx]==max(s) and r['pred'][m]==index[ref[idx]]['person']
    daily={}
    for d in (4,18,19):
        data=[a for a in scored if a['day']==d]
        daily[d]={}
        for m in data[0]['pred']:
            base='Gallery' if m in ('K1','fixed','median_only','K2_mix') else 'V4'
            metrics={}
            for protocol in ('live','first','all'):
                rows=[a for a in data if protocol=='all' or a[protocol]]
                changes=Counter((r['pred'][base]==r['truth'],r['pred'][m]==r['truth']) for r in rows)
                metrics[protocol]=dict(total=len(rows),correct=sum(r['truth']==r['pred'][m] for r in rows),
                    recovered=changes[False,True],lost=changes[True,False],vs=base)
            daily[d][m]=metrics
    # Compare each alternative anchor against the original on identical future trials.
    tests=[]
    for d in (4,18,19):
        group=sorted([a for a in index.values() if a['day']==d],key=lambda a:a['start'])
        bank=[[t for t in group if t['person']==p] for p in sorted({t['person'] for t in group})]
        first=[b[0] for b in bank]
        def acc(refs,later):
            rows=[r for r in scored if r['day']==d and r['refs']==[t['label'] for t in refs]
                  and r['query'] in later]
            assert len(rows)==len(later)
            return {m:sum(r['pred'][m]==r['truth'] for r in rows) for m in ('V4','Gallery','K1','K2')}
        for i,pool in enumerate(bank):
            alt=first.copy()
            alt[i]=pool[1]
            later=[t['label'] for t in group if t['start']>max(t['end'] for t in alt)]
            if not later:
                continue
            values=[diagnostics[t['id']]['v4_min_cos'] for t in pool[:2]]
            pick=alt if values[1]>values[0] else first
            tests.append(dict(day=d,person=pool[0]['person'],quality=values,queries=later,
                              first=acc(first,later),second=acc(alt,later),stable=acc(pick,later)))
    store(folder/'audit.json',dict(daily=daily,reference_test=tests))
    for m in ('Gallery','V4','K1','K2'):
        print(m,{p:sum(t[p][m] for t in tests) for p in ('first','second','stable')})
    print('Verified scores, trial hashes, original bundle and 48 galleries.')


if __name__=='__main__':
    check(Path(sys.argv[1]))
