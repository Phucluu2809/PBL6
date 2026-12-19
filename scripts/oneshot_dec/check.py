"""Verify splits, compute diagnostics and export an audit trail."""
from dataset import groups, ROOT, trio, json, np, itertools, Counter
from pathlib import Path
out=ROOT/'runtime/shape_dec'
results=json.loads((out/'architecture_results.json').read_text(encoding='utf8'))
live=[]
allrows=[]
train=sum([groups[d] for d in [1,2,3]],[])
metrics={}
for day,rec in results.items():
    g=[t for t in groups[int(day)] if t['p'] in trio]
    assert not {t['sha'] for t in train}&{t['sha'] for t in g}
    bank=[[t['label'] for t in g if t['p']==p] for p in trio]
    assert {' '.join(v) for v in itertools.product(*bank)}==set(rec)
    first=' '.join(b[0] for b in bank)
    by={t['label']:t for t in g}
    for key,rows in rec.items():
        refs=key.split()
        assert len(rows)==len(g)-3 and set(refs).isdisjoint(r['query'] for r in rows)
        for r in rows:
            assert all(trio[np.argmax(s)]==r['pred'][m] for m,s in r['scores'].items())
            assert r['live']==(by[r['query']]['time']>max(by[k]['time'] for k in refs))
            allrows.append(r)
    now=[r for r in rec[first] if r['live']]
    live.extend(now)
    print(day,'temp rh A3:',*[np.round([min(z),max(z)],2) for z in [[t['temp'] for t in g],[t['base'][5] for t in g],[t['base'][3] for t in g]]])
    print('A3:',[(t['label'],round(float(t['late'][3]),2),round(float(t['pre'][3]-t['base'][3]),2)) for t in g])
    print('weak',np.sum([abs(t['late'][:5])<=t['noise'][:5] for t in g],axis=0))
    for m in ['V4','Multi','Siam']:
        same=[];other=[]
        for a,b in itertools.combinations(g,2):
            scores=next(r['scores'][m] for key,rows in rec.items() if a['label'] in key.split() for r in rows if r['query']==b['label'])
            (same if a['p']==b['p'] else other).append(scores[trio.index(a['p'])])
        print(m,'pair means',len(same),len(other),np.round([np.mean(same),np.mean(other)],4))
    for m in now[0]['pred']:
        hit=lambda r:int(r['truth']==r['pred'][m])
        hits=[sum(map(hit,rows)) for rows in rec.values()]
        metrics.setdefault(m,{})[day]=[sum(map(hit,now)),sum(hits),min(hits),max(hits)]
assert (len(live),len(allrows))==(13,240)
for m in ['V4','Proto','Gallery','Multi','Siam','Fusion']:
    cm=np.zeros((3,3),int)
    for r in live:cm[trio.index(r['truth']),trio.index(r['pred'][m])]+=1
    print(m,cm.tolist(),np.mean(cm.diagonal()/cm.sum(1)))
for rows in [live,allrows]:
    print('V4 vs Proto',Counter((r['truth']==r['pred']['V4'],r['truth']==r['pred']['Proto']) for r in rows))
print('Siam disagreement',sum(len({r['pred'][m] for m in ['Siam7','Siam17','Siam27']})>1 for r in live))
(out/'architecture_summary.json').write_text(json.dumps(metrics,indent=2),encoding='utf8')
print('OK')
