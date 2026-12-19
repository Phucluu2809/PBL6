"""Exploratory environment shift study. Fixed effects per person, 2 predictors, ridge 10."""
from evaluate import external
from run import HERE,DATA,cohorts,environment,folds,np,e,write,read,sha
from improve import metrics,out
def estimate(x,w,y):
    mu=w.mean(0)
    sd=w.std(0).clip(1e-6)
    z=(w-mu)/sd
    def within(a):return a-np.stack([a[y==p].mean(0) for p in y])
    a=within(z)
    coef=np.linalg.solve(a.T@a+10*np.eye(2),a.T@within(x).reshape(len(x),-1))
    return mu,sd,coef
def transform(x,w,params):
    mu,sd,coef=params
    return x-(np.clip((w-mu)/sd,-3,3)@coef).reshape(x.shape)
def scores(x,w,y,d,scale,q,v):
    pars=estimate(x,w,y)
    x=transform(x,w,pars);q=transform(q,v,pars)
    def raw(a):return -np.linalg.norm(e.channels(a,x)/scale,axis=2)
    train=np.where((y[:,None]!=y[None,:])&(d[:,None]!=d[None,:]),raw(x),np.nan)
    a=raw(q)
    b=(a-np.nanmean(train,0))/np.nanstd(train,0).clip(1e-6)
    names=np.unique(y)
    for n,m,k in [('envRMS',a,1),('envNorm',b,2)]:
        yield n,names[np.stack([np.sort(m[:,y==p],1)[:,-k:].mean(1) for p in names],1).argmax(1)]
def run():
    banks={}
    params={}
    for tag,rows,sig in cohorts():
        y=np.array([r['person'] for r in rows]);d=np.array([r['day'] for r in rows])
        w=np.stack([environment(DATA/r['source']) for r in rows])
        _,E,A=e.arrays(sig)
        cv={}
        for i,j in folds(rows):
            if j is None:continue
            scale=np.maximum(np.subtract(*np.percentile(E[i],[75,25],axis=(0,1)))/1.349,[.000375]*4+[.001,.05])
            for a,base in A.items():
                x=E-base[:,None]
                for n,p in scores(x[i],w[i],y[i],d[i],scale,x[j],w[j]):
                    cv.setdefault(a+'_'+n,[]).extend((y[l],g) for l,g in zip(j,p) if y[l] in y[i])
        stats={k:metrics(v) for k,v in cv.items()}
        pick=min(stats,key=lambda k:(-stats[k]['macro'],-stats[k]['top'],stats[k]['peak'],k))
        banks[tag]=dict(pick=pick,stats=stats)
        params[tag]=y,d,w,E,A
    write(out/'weather_lock.json',banks)
    cases,paths,sig=external()
    v=np.stack([environment(p) for p in paths[-7:]])
    _,Q,B=e.arrays(sig[-7:])
    results={}
    for tag,(y,d,w,E,A) in params.items():
        bank=results[tag]={}
        scale=np.maximum(np.subtract(*np.percentile(E,[75,25],axis=(0,1)))/1.349,[.000375]*4+[.001,.05])
        for a,base in A.items():
            for n,p in scores(E-base[:,None],w,y,d,scale,Q-B[a][:,None],v):
                bank[a+'_'+n]=dict(**metrics([(r['person'],g) for r,g in zip(cases[-7:],p)]),pred=list(p))
        print(tag,banks[tag]['pick'],[(n,x['top'],x['hits']) for n,x in bank.items()])
    write(out/'weather_test.json',dict(lock=sha(out/'weather_lock.json'),results=results))
if __name__=='__main__':run()
