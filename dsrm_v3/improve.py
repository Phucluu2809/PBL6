"""Offline ranking only. Leave a whole day out, select on macro accuracy, then open the query set."""
from evaluate import external
from run import HERE,cohorts,folds,np,e,joblib,write,read,sha
from collections import Counter
from sklearn.linear_model import LogisticRegression
from sklearn.preprocessing import StandardScaler
out=HERE/'improve'
out.mkdir(exist_ok=True)
def fit(F,y,d,mode):
    i,j=np.where(np.triu(d[:,None]!=d[None,:],1))
    target=y[i]==y[j]
    ids=[tuple(sorted((a,b))) for a,b in zip(y[i],y[j])]
    count=Counter(ids)
    w=np.array([1/count[k] for k in ids])
    if mode=='hard':
        # Retain all negatives, emphasize the closest quarter for each identity pair.
        dist=np.linalg.norm(F[i,j,:6]/np.maximum(np.median(F[i,j,:6],0),1e-10),axis=1)
        buckets={}
        for l,k in enumerate(ids):buckets.setdefault(k,[]).append(l)
        for (a,b),ix in buckets.items():
            if a!=b:
                w[ix]*=np.where(dist[ix]<=np.quantile(dist[ix],.25),3.,1.)
                w[ix]/=w[ix].sum()
    for mask in [target,~target]:w[mask]*=len(w)*.5/w[mask].sum()
    z=np.log1p(F[i,j])
    sc=StandardScaler().fit(z,sample_weight=w)
    clf=LogisticRegression(C=.005,max_iter=500).fit(sc.transform(z),target,sample_weight=w)
    return (sc,clf)
def lr(m,F):
    sc,clf=m
    return clf.decision_function(sc.transform(np.log1p(F.reshape(-1,42)))).reshape(F.shape[:2])
def run(X,E,F,y,d,i,j,query=None,models=None):
    a=F[np.ix_(i,i)]
    b=F[np.ix_(j,i)] if query is None and j is not None else query
    labels=y[i]
    names=np.unique(labels)
    scale=np.maximum(np.subtract(*np.percentile(E[i],[75,25],axis=(0,1)))/1.349,[.000375]*4+[.001,.05])
    def pool(s,k):
        return np.stack([np.sort(s[:,labels==p],1)[:,-k:].mean(1) for p in names],1)
    def norm(s,ref):
        valid=(labels[:,None]!=labels[None,:])&(d[i,None]!=d[i][None,:])
        z=np.where(valid,ref,np.nan)
        return (s-np.nanmean(z,0))/np.maximum(np.nanstd(z,0),1e-6)
    scores={}
    for mode in ['balancedLR','hard']:
        model=fit(a,labels,d[i],mode) if models is None else models[mode]
        if j is None and models is None:yield mode,model;continue
        raw=lr(model,b)
        scores[mode]=pool(raw,1)
        scores[mode+'_top2']=pool(raw,2)
        scores[mode+'_norm']=pool(norm(raw,lr(model,a)),2)
    if j is None and models is None:return
    for skip in range(-1,6):
        mask=np.arange(6)!=skip
        def rms(v):return -np.linalg.norm((v[:,:,:6]/scale)[:,:,mask],axis=2)
        raw=rms(b)
        if skip==-1:
            scores['RMS']=pool(raw,1)
            scores['RMS_norm']=pool(norm(raw,rms(a)),2)
        else:scores['drop'+str(skip)]=pool(raw,1)
    for k,s in scores.items():
        assert np.isfinite(s).all()
        yield k,names[s.argmax(1)]
def metrics(rows):
    truth,pred=map(np.asarray,zip(*rows))
    return dict(n=len(rows),top=int(sum(truth==pred)),macro=float(np.mean([np.mean(pred[truth==p]==p) for p in np.unique(truth)])),hits=sorted(set(truth[truth==pred])),peak=max(Counter(pred).values()))
def train():
    locked={}
    for t,rows,sig in cohorts():
        assert [r['sha256'] for r in rows]==[r['sha256'] for r in read(HERE/t/'base/lock.json')['train']]
        y=np.array([r['person'] for r in rows]);d=np.array([r['day'] for r in rows])
        _,E,A=e.arrays(sig)
        cv={};hashes={}
        for anchor,base in A.items():
            X=E-base[:,None]
            F=e.pair_features(X,X)
            for i,j in folds(rows):
                for k,p in run(X,E,F,y,d,i,j):
                    if j is None:
                        path=out/f'{t}_{anchor}_{k}.joblib'
                        joblib.dump(p,path)
                        hashes[path.name]=sha(path)
                    else:cv.setdefault(anchor+'_'+k,[]).extend((y[q],v) for q,v in zip(j,p) if y[q] in y[i])
        stats={k:metrics(v) for k,v in cv.items()}
        pick=min(stats,key=lambda k:(-stats[k]['macro'],-stats[k]['top'],stats[k]['peak'],k))
        locked[t]=dict(stats=stats,pick=pick,hashes=hashes)
        print(t,pick,stats[pick])
    write(out/'lock.json',locked)
def test():
    locked=read(out/'lock.json')
    cases,_,qs=external()
    qs=qs[-7:];cases=cases[-7:]
    assert all(c['group']=='known' for c in cases)
    _,Q,anchors=e.arrays(qs)
    results={}
    for t,rows,sig in cohorts():
        assert not {r['sha256'] for r in rows}&{r['sha256'] for r in cases}
        y=np.array([r['person'] for r in rows]);d=np.array([r['day'] for r in rows])
        _,E,A=e.arrays(sig)
        bank=results[t]={}
        for anchor,base in A.items():
            X=E-base[:,None]
            models={}
            for k in ['balancedLR','hard']:
                path=out/f'{t}_{anchor}_{k}.joblib'
                assert sha(path)==locked[t]['hashes'][path.name]
                models[k]=joblib.load(path)
            for k,p in run(X,E,e.pair_features(X,X),y,d,np.arange(len(y)),None,e.pair_features(Q-anchors[anchor][:,None],X),models):
                bank[anchor+'_'+k]=dict(**metrics([(r['person'],v) for r,v in zip(cases,p)]),pred=list(p))
        print(t,bank[locked[t]['pick']],[(n,r['top']) for n,r in bank.items() if r['top']>=4])
    write(out/'test.json',dict(lock=sha(out/'lock.json'),cases=cases,results=results))
if __name__=='__main__':
    if not (out/'lock.json').exists():train()
    test()

