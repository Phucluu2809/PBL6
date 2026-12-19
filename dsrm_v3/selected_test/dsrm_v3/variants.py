"""Fold-local variants. Environmental regression and day whitening see training days only."""
import experiment as e
from experiment import np,cdist,OAS
from sklearn.linear_model import Ridge
def pool(S,y,k):
    return np.stack([np.sort(S[:,y==n],axis=1)[:,-k:].mean(1) for n in np.unique(y)],axis=1)
def rawscore(m,F):
    z=np.log1p(F.reshape(-1,42))
    return m['clf'].decision_function(m['sc'].transform(z)).reshape(F.shape[:2])
def vector(X,mode):
    z=X.reshape(len(X),8,15,6).mean(2)
    if mode=='analog':z=z[:,:,:4]
    return z.reshape(len(z),-1)
def transform(m,X,env):
    z=(vector(X,m['mode'])-m['mu'])/m['sd']
    if 'ridge' in m:
        w=np.clip(m['env_sc'].transform(env),-3,3)
        z-=m['ridge'].predict(w)
    if 'proj' in m:z=z@m['proj']
    return z
def fit_vec(X,y,days,env,mode):
    z=vector(X,mode)
    m=dict(mode=mode,y=y,mu=z.mean(0),sd=np.maximum(z.std(0),1e-8))
    z=transform(m,X,env)
    if mode=='env':
        sc=e.StandardScaler().fit(env)
        w=np.clip(sc.transform(env),-3,3)
        # Estimate environmental effects from within-person variation.
        def within(v):return v-np.stack([v[y==p].mean(0) for p in y])
        m.update(env_sc=sc,ridge=Ridge(alpha=10,fit_intercept=False).fit(within(w),within(z)))
    if mode=='day':
        means=np.stack([z[days==d].mean(0) for d in np.unique(days)])
        cov=OAS().fit(means).covariance_
        eig,V=np.linalg.eigh(cov)
        m['proj']=(V/np.sqrt(1+np.maximum(eig,0)))@V.T
    m['z']=transform(m,X,env)
    return m
def predict(m,X,F,env):
    mode=m['mode'];y=m['y'];names=np.unique(y)
    if 'z' in m:
        z=transform(m,X,env)
        return names,pool(-cdist(z,m['z'])/np.sqrt(z.shape[1]),y,2)
    if mode=='proto':F=e.pair_features(X,m['x'])
    S=rawscore(m,F)
    if mode=='balanced':
        # Two central references per ID at most, one if unavailable.
        return names,pool(S[:,m['keep']],y[m['keep']],1)
    score=pool(S,y,1 if mode in ('gate','proto') else 2)
    if mode=='gate':
        votes=[]
        for t in range(4):
            d=F[:,:,18+t*6:24+t*6]/m['scale']
            s=pool(-np.linalg.norm(d,axis=2),y,1)
            votes.append((s.argmax(1)==score.argmax(1)) & ((s==s.max(1,keepdims=True)).sum(1)==1))
        return names,score,np.sum(votes,axis=0)>=3
    return names,score
def run(anchor,X,B,E,F,y,days,env,folds,store):
    for i,j in folds:
        yy=y[i];xx=X[i];d=days[i];names=np.unique(yy)
        base=e.fit('LRstrong',xx,B[i],E[i],F[np.ix_(i,i)],yy,d)
        def emit(m):
            pred=None if j is None else predict(m,X[j],F[np.ix_(j,i)],env[j])
            store(anchor+'_'+m['mode'],m,j,pred)
        emit(dict(base,mode='top2'))
        emit(dict(base,mode='gate'))
        keep=[]
        for n in names:
            idx=np.flatnonzero(yy==n)
            dist=np.linalg.norm(((xx[idx]-np.median(xx[idx],axis=0))/base['scale']).reshape(len(idx),-1),axis=1)
            keep.extend(idx[np.argsort(dist,kind='stable')[:2]])
        emit(dict(base,mode='balanced',keep=np.array(keep)))
        emit(dict(base,mode='proto',x=np.stack([np.median(xx[yy==v],0) for v in names]),y=names))
        for mode in ['window','analog','env','day']:
            emit(fit_vec(xx,yy,d,env[i],mode))

