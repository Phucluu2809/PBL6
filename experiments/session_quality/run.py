"""Offline audit. Evaluate one session at a time. Never feed the query label to L1."""
from itertools import product
from pathlib import Path
import json
import numpy as np
from quality import ROOT, THRESHOLD, choose, match, read_trial, separate

HERE=Path(__file__).parent
OUT=ROOT/'runtime/session_quality'
DAYS=(4,18,19)
NEW=['L1','L1_level','L1_shape']


def load(path):
    return json.loads(path.read_text(encoding='utf-8-sig'))


def evaluate(day,db,paths):
    from demo import encoder, scores as g_scores
    info=db['trial'][str(day)]
    samples={k:read_trial(paths[t['uid']].parent) for k,t in info.items()}
    model=encoder()
    vectors={k:model.encode(paths[v.uid].parent)[0].numpy() for k,v in samples.items()}
    assert all(v.uid==info[k]['uid'] and v.session==info[k]['sid'] for k,v in samples.items())
    assert len(set(v.session for v in samples.values()))==1
    assert len({v.sha for v in samples.values()})==len(samples)
    strength={k:v.quality for k,v in samples.items()}
    bank=[[k for k in info if k[0]==p] for p in 'DPT']
    first=[b[0] for b in bank]
    final=[b[-1] for b in bank]
    cutoff=min(info[q]['start'] for q in final)
    prior=[[k for k in b if info[k]['end']<cutoff] for b in bank]
    def strongest(b):
        chosen=choose([samples[k] for k in b])
        return next(k for k in b if samples[k] is chosen)
    best=[strongest(b) for b in prior]
    earliest=[next((k for k in b if strength[k]>=THRESHOLD),strongest(b)) for b in prior]
    top2=[sorted(b,key=strength.get,reverse=True)[:2] for b in bank]
    def selected(prior,threshold):
        chosen,similarity=separate([[samples[k] for k in b] for b in prior],threshold)
        return [next(k for k in samples if samples[k] is v) for v in chosen],similarity
    diverse,similarity=selected(prior,THRESHOLD)
    expected={tuple(r['ref']+[r['q']]):r for r in db['rows'] if r['day']==day}
    cases={}
    for refs in product(*bank):
        for q in samples:
            if q in refs:
                continue
            old=expected[refs+(q,)]
            live=all(info[k]['end']<info[q]['start'] for k in refs)
            assert live==old['live']
            scores=match([samples[k] for k in refs],samples[q])
            fresh=g_scores([vectors[k] for k in refs],vectors[q])
            for m,s in fresh.items():
                assert refs[int(np.argmax(s))][0]==old['pred'][m]
            pred={m:refs[min(range(3),key=lambda i:(-s[i],samples[refs[i]].sha))][0] for m,s in scores.items()}
            cases[refs+(q,)]=dict(ref=list(refs),q=q,live=live,pred={**old['pred'],**pred},
                                 scores={**fresh,**{m:s.tolist() for m,s in scores.items()}})
    assert set(cases)==set(expected)
    groups={}
    def add(name,refs,queries,live=True):
        r=[cases[tuple(refs)+(q,)] for q in queries]
        if live:
            assert all(x['live'] for x in r)
        groups[name]=dict(ref=list(refs),queries=queries,live=all(x['live'] for x in r),
            results={m:''.join(x['pred'][m] for x in r) for m in db['models']+NEW})
    for policy,refs in [('first',first),('best',best),('earliest',earliest),('L2',diverse)]:
        used=first if policy=='first' else [k for b in prior for k in b]
        after=[k for k in samples if all(info[r]['end']<info[k]['start'] for r in used)]
        add(policy,refs,after)
        add(policy+'_final',refs,final)
        add(policy+'_control',first,after)
        add(policy+'_clear',refs,[k for k in after if strength[k]>=THRESHOLD])
    for threshold in (0,1.5,2,2.5,3):
        picked,_=selected(prior,threshold)
        add('sensitivity'+str(threshold),picked,final)
    # Test every prefix leaving a future query per participant. No query labels in selection.
    for n in range(3,len(samples)):
        prefix=list(samples)[:n]
        suffix=list(samples)[n:]
        pool=[[k for k in b if k in prefix] for b in bank]
        if not all(pool) or {k[0] for k in suffix}!=set('DPT'):
            continue
        refs,sim=selected(pool,THRESHOLD)
        key='prefix'+str(n)
        add(key,refs,suffix)
        groups[key]['max_similarity']=sim
        add(key+'_control',first,suffix)
    for i,flip in enumerate(product((0,1),repeat=3)):
        refs=[b[f] for b,f in zip(top2,flip)]
        queries=[b[1-f] for b,f in zip(top2,flip)]
        add('pair'+str(i),refs,queries,False)
    return dict(quality=strength,channels={k:v.channels.tolist() for k,v in samples.items()},
                max_similarity=similarity,prior=prior,
                ids={k:v.uid for k,v in samples.items()},hashes={k:v.sha for k,v in samples.items()},
                groups=groups,top2=top2,cases=list(cases.values()))


def hits(g,m):
    return sum(q[0]==p for q,p in zip(g['queries'],g['results'][m]))


def main():
    db=load(ROOT/'runtime/session_sweep/cases.json')
    timeline=load(ROOT/'runtime/oneshot_j3/20261220_061823_976193/timeline.json')
    paths={t['id']:ROOT/t['path'] for t in timeline if t['role']=='test'}
    expected={t['id']:t['sha'] for t in timeline if t['role']=='test'}
    report={day:evaluate(day,db,paths) for day in DAYS}
    for day,x in report.items():
        assert all(x['hashes'][k]==expected[uid] for k,uid in x['ids'].items())
        print(day,x['top2'])
        for key in ['first','best','L2','pair0','pair7']:
            g=x['groups'][key]
            print(key,*g['ref'],'->',*g['queries'],*(m+'='+g['results'][m] for m in ['Gallery','V4','G','Siam','K1',*NEW]))
    OUT.mkdir(exist_ok=True,parents=True)
    (OUT/'results.json').write_text(json.dumps(report,ensure_ascii=False,allow_nan=False,indent=1),encoding='utf8')


if __name__=='__main__':
    main()
