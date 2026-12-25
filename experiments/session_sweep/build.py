"""Enumerate the one-reference experiment, without altering models or measurements."""
from pathlib import Path
from itertools import product, combinations
from collections import Counter
import hashlib
import json
import sys
import numpy as np

ROOT=Path(__file__).resolve().parents[2]
R=ROOT/'runtime'
OLD=R/'shape_dec'
J=R/'oneshot_j3/20261220_061823_976193'
K=R/'oneshot_k1/20261220_064058_176615'
OUT=R/'session_sweep'
MAIN=['Gallery','V4','Siam','Proto','Multi','Near','Fusion','D','E','F','G','J3','K1','K2','K2_mix','K3','K3_prior']
P=['Dương','Phúc','Tài']
DAYS=[4,18,19]
RAW=['RawScale','RawNear','RawNorm','RawChannel','RawShape','RawDTW','RawCorr','RawWaitShape','RawWaitScale']


def read(f):
    return json.loads(f.read_text(encoding='utf-8-sig'))


def save(f,v):
    f.write_text(json.dumps(v,ensure_ascii=False,allow_nan=False,indent=1),encoding='utf8')


def compact(s):
    return s[0]+s[-1]


def load():
    # Only use the raw-loader and distance formulas, never invoke its export routine.
    sys.path.insert(0,str(OLD))
    from analyze import groups, scores, methods
    meta=read(J/'timeline.json')
    old=read(OLD/'adaptive_results.json')
    extra=[read(OLD/(name+'.json')) for name in ['one_reference_results','demo_candidates','template_check']]
    j3=read(J/'predictions.json')
    kval=read(K/'scored.json')
    raw=read(K/'diagnostics.json')
    klock=read(K/'lock.json')
    assert len(j3)==len(kval)==240
    trials={}
    results=[]
    for d in DAYS:
        timeline=sorted([t for t in meta if t['day']==d and t['role']=='test'],key=lambda t:t['start'])
        assert len({t['sid'] for t in timeline})==1
        by={t['label']:t for t in timeline}
        bank=[[t['label'] for t in timeline if t['person']==p] for p in P]
        data={t['label']:t for t in groups[d] if t['p'] in P}
        assert set(by)==set(data)
        trials[d]={}
        for label,t in by.items():
            u=data[label]
            file=ROOT/t['path']
            assert t['id']==u['id'] and t['sid']==u['s']
            assert hashlib.sha256(file.read_bytes()).hexdigest()==t['sha']==u['sha']==old['traces'][str(d)][label]['sha']==klock['trials'][t['id']]
            assert hashlib.sha256(file.with_name('metadata.json').read_bytes()).hexdigest()==t['metadata_sha']
            qc=raw[t['id']]
            trials[d][compact(label)]=dict(label=label,uid=t['id'],sid=t['sid'],start=t['start'],end=t['end'],
                index=t['index'],gap=t['gap'],prev=t['previous'],name=t['name'],time=t['start'][11:19],edge=t['edge'],
                base=u['base'].tolist(),late=u['late'].tolist(),wait=(u['pre']-u['base']).tolist(),
                baselineSD=u['noise'].tolist(),jump=qc['step_over_noise'],cos=qc['v4_min_cos'],temp=t['temp'],
                issues=[t['flat'],t['invalid'],t['adc_limit']],recovery=t['counts']['RECOVERY'])
        for refs in product(*bank):
            key=' '.join(refs)
            maps=[]
            for src in [old['records'],*extra]:
                rows=src[str(d)][key]
                lookup={v['query']:v for v in rows}
                assert set(lookup)==set(by)-set(refs) and len(lookup)==len(rows)
                maps.append(lookup)
            first=all(r==b[0] for r,b in zip(refs,bank))
            for q,t in by.items():
                if q in refs:
                    continue
                past=[[a for a in b if by[a]['end']<t['start']] for b in bank]
                live=all(by[r]['end']<t['start'] for r in refs)
                latest=live and all(r==b[-1] for r,b in zip(refs,past))
                jr,=[a for a in j3 if a['day']==d and a['id']==t['id'] and tuple(a['refs'])==refs]
                kr,=[a for a in kval if a['day']==d and a['query']==q and tuple(a['refs'])==refs]
                ar,one,demo,temp=[a[q] for a in maps]
                assert all(a['truth']==t['person'] for a in (jr,kr,ar,one,demo,temp))
                assert jr['A']==ar['live']==kr['live']==(first and live)
                assert jr['after_end']==one['after_enrollment']==demo['live']==temp['live']==live
                assert one['time']==t['start'][11:19]
                predictions={}
                def put(m,p):
                    m={'v4':'V4','v3':'V3'}.get(m,m)
                    assert p in P and predictions.get(m,p)==p,(d,key,q,m,p)
                    predictions[m]=p
                for a in [jr,kr,ar]:
                    for m,p in a['pred'].items():
                        put(m,p)
                for m,obj in one['scores'].items():
                    put(m,obj['pred'])
                for m in ('Gallery','v4','F2','SVM','SVM_aug','DTW'):
                    put(m,demo[m])
                put('TemplateCos',temp['cos'])
                put('TemplateSVM',temp['svm'])
                dist=scores([data[r] for r in refs],data[q])
                assert np.isfinite(dist).all()
                for m,v in zip(RAW,dist):
                    put(m,P[int(np.argmin(v))])
                results.append(dict(day=d,ref=[compact(r) for r in refs],q=compact(q),true=q[0],
                    live=live,first=first,latest=latest,pred={k:v[0] for k,v in predictions.items()}))
    models=MAIN+sorted(set(results[0]['pred'])-set(MAIN))
    assert all(set(r['pred'])==set(models) for r in results)
    assert len({(r['day'],tuple(r['ref']),r['q']) for r in results})==len(results)==240
    return dict(models=models,main=MAIN,trial=trials,rows=results,methods=dict(zip(RAW,methods)))


def analyze(payload):
    rows=payload['rows']
    models=payload['models']
    gallery=[]
    triples=[]
    swaps=[]
    later=[]
    for day,by in payload['trial'].items():
        g=[r for r in rows if r['day']==day]
        banks=[[k for k in by if k[0]==p] for p in 'DPT']
        idx={(tuple(r['ref']),r['q']):r for r in g}
        for refs in product(*banks):
            queries=[q for q in by if q not in refs]
            available=[q for q in queries if idx[refs,q]['live']]
            after=[q for q in queries if all(by[k]['end']<by[q]['start'] for k in refs)]
            assert available==after
            group=dict(d=day,ref=refs,queries=queries,after=after)
            group['hit']={m:[q for q in queries if idx[refs,q]['pred'][m]==q[0]] for m in models}
            gallery.append(group)
            for qs in product(*[[q for q in queries if q[0]==p] for p in 'DPT']):
                triples.append(dict(d=day,ref=refs,queries=qs,live=set(qs)<=set(after),
                    hit={m:sum(q in group['hit'][m] for q in qs) for m in models}))
            for q1,q2 in combinations(available,2):
                if q1[0]==q2[0]:
                    later.append(dict(d=day,ref=refs,qs=[q1,q2],
                                      preds={m:[idx[refs,q]['pred'][m] for q in [q1,q2]] for m in models}))
            for i,bank in enumerate(banks):
                for ref in bank[bank.index(refs[i])+1:]:
                    alt=refs[:i]+(ref,)+refs[i+1:]
                    for q in available:
                        if q not in alt and idx[alt,q]['live']:
                            swaps.append(dict(d=day,q=q,ref=refs,alt=alt,
                                preds={m:[idx[refs,q]['pred'][m],idx[alt,q]['pred'][m]] for m in models}))
        for r in g:
            if r['first'] and r['live']:
                assert sum(x['latest'] for x in g if x['q']==r['q'])==1
    assert len(gallery)==48 and len(triples)==192
    return dict(gallery=gallery,triples=triples,swaps=swaps,later=later)


if __name__=='__main__':
    OUT.mkdir(parents=True,exist_ok=True)
    payload=load()
    result=analyze(payload)
    save(OUT/'cases.json',payload)
    save(OUT/'comparisons.json',result)
    print(len(payload['models']),payload['models'])
    for d in DAYS:
        print(d,Counter(r['live'] for r in payload['rows'] if r['day']==d),
              Counter(t['live'] for t in result['triples'] if t['d']==d),
              'swaps',sum(s['d']==d for s in result['swaps']),'query pairs',sum(s['d']==d for s in result['later']))
