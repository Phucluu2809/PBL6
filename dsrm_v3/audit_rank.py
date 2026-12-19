"""Replay only, using locked checkpoints. Conservative ranks for tied scores."""
from evaluate import external,predict_batch,TAGS
from run import HERE,read,write,sha,joblib,e
from five import score
cases,paths,sig=external()
paths=paths[-7:]
sig=sig[-7:]
cases=cases[-7:]
data=read(HERE/'scores.json')
prev={(r['tag'],r['name']):r for r in data['results']}
cnn=read(HERE/'five/results.json')['results']
lock=read(HERE/'five/lock.json')
classic=read(HERE/'classic_scores.json')
cache={}
out={}
short={}
_,E,A=e.arrays(sig)
for t in TAGS:
    bank=out[t]={}
    def ranks(n,maps,rr):
        pred={x['uuid']:x.get('candidate',x.get('pred')) for x in rr}
        v=[]
        for c,a in zip(cases,maps,strict=True):
            assert pred[c['uuid']]==max(a,key=a.get),(t,n,c,a)
            v.append(sum(int(x>=a[c['person']]) for x in a.values()))
        bank[n]=v
        short.setdefault(t,{})[n]=[sorted(a,key=a.get,reverse=True)[:3] for a in maps]
    for (tag,n),r in prev.items():
        if tag!=t:continue
        g=r['group']
        p=HERE/t/g/(n+'.joblib')
        assert sha(p)==r['cv']['hash']
        labels,S,*_=predict_batch(t,g,n,joblib.load(p),sig,paths,cache)
        ranks(n,[dict(zip(labels,s)) for s in S],r['records'])
    for a in A:
        n=a+'_CNN'
        p=HERE/'five'/t/(n+'.joblib')
        assert sha(p)==lock['stats'][t][n]['hash']
        labels,S=score(joblib.load(p),E-A[a][:,None])
        ranks(n,[dict(zip(labels,s)) for s in S],cnn[t][n]['records'])
    for n,rr in classic[t].items():
        by_id={r['uuid']:r['scores'] for r in rr}
        ranks(n,[by_id[c['uuid']] for c in cases],rr)
    assert len(bank)==123
    print(t,[(n,bank[n]) for n in ['D1_RMS','D1_LRstrong','V4','Gallery Z','DSRM D1']])
write(HERE/'ranks_18_12.json',dict(uuids=[c['uuid'] for c in cases],ranks=out,short=short))

