"""Offline comparison. Run train first, then test against the frozen selection."""
import os
for var in ('OPENBLAS_NUM_THREADS','MKL_NUM_THREADS','OMP_NUM_THREADS'):
    os.environ[var]='1'
from pathlib import Path
import sys,json,hashlib,shutil
import numpy as np
from scipy.spatial.distance import cdist
from sklearn.covariance import OAS
from sklearn.linear_model import LogisticRegression
from sklearn.preprocessing import StandardScaler
from sklearn.metrics import roc_auc_score
import joblib, sklearn, scipy
HERE=Path(__file__).resolve().parent
ROOT=HERE.parent
PKG=ROOT/'person_classifier_dec01_04/ten_people/RoboNose_Delta'
sys.path.insert(0,str(PKG/'classifier'))
from dataset import dataset,read_trial,DATA
OUT=HERE/'results'
OUT.mkdir(exist_ok=True)
def save(name,obj):
    (OUT/name).write_text(json.dumps(obj,ensure_ascii=False,indent=2,allow_nan=False),encoding='utf8')
def read(p):
    return json.loads(p.read_text(encoding='utf-8-sig'))
def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()

def arrays(signals):
    b=np.stack([s[0] for s in signals])
    e=np.stack([s[1] for s in signals])
    d1=b[:,-30:].mean(1)
    d3=np.stack([np.median(p if p is not None and len(p)==30 else base[-30:],0) for base,_,p in signals])
    return b,e,{'D1':d1,'D3':d3,'F2':(d1+d3)/2}

def dtw(a,b):
    # Channelwise DTW over 30 four-second bins, band +/- 2 bins.
    a=a.reshape(len(a),30,4,6).mean(2)
    b=b.reshape(len(b),30,4,6).mean(2)
    prev={0:0.}
    for i in range(1,31):
        curr={}
        for j in range(max(1,i-2),min(30,i+2)+1):
            cost=(a[:,None,i-1]-b[None,:,j-1])**2
            curr[j]=cost+np.minimum(np.minimum(prev.get(j-1,np.inf),prev.get(j,np.inf)),curr.get(j-1,np.inf))
        prev=curr
    return np.sqrt(prev[30]/30.)

def channels(a,b):
    return np.stack([cdist(x,y)/np.sqrt(x.shape[1]) for x,y in zip(a.transpose(2,0,1),b.transpose(2,0,1))],-1)

def pair_features(a,b):
    rms=channels(a,b)
    warp=dtw(a,b)
    centered=channels(a-a.mean(1,keepdims=True),b-b.mean(1,keepdims=True))
    windows=[channels(a[:,i:i+30],b[:,i:i+30]) for i in range(0,120,30)]
    return np.concatenate([rms,warp,centered,*windows],-1)

def spec(method):
    return {'LR6':slice(0,6),'LRwarp':slice(6,12),'LRshape':slice(12,18),
            'LRwin':slice(18,42),'LRall':slice(None),'LRstrong':slice(None)}[method]

def fit(method,X,B,E,F,y,days):
    scale=np.maximum(np.subtract(*np.percentile(E,[75,25],axis=(0,1)))/1.349,[.000375]*4+[.001,.05])
    model=dict(method=method,scale=scale,x=X,y=y)
    if method.startswith('LR'):
        i,j=np.where(np.triu(days[:,None]!=days[None,:],1))
        labels=y[i]==y[j]
        Z=np.log1p(F[i,j,spec(method)])
        sc=StandardScaler().fit(Z)
        clf=LogisticRegression(C=.005 if method=='LRstrong' else .1,class_weight='balanced',max_iter=500)
        clf.fit(sc.transform(Z),labels)
        model.update(sc=sc,clf=clf)
    if method=='Maha':
        change=(B[:,30:].mean(1)-B[:,:30].mean(1))/scale
        model['L']=np.linalg.cholesky(OAS().fit(change).covariance_)
    if method=='KRR':
        z=(X/scale).reshape(len(X),-1)
        D=cdist(z,z,'sqeuclidean')
        h=max(np.median(D[np.triu_indices(len(z),1)]),1e-12)
        names=np.unique(y)
        alpha=np.linalg.solve(np.exp(-D/h)+.2*np.eye(len(z)),(y[:,None]==names).astype(float))
        model.update(h=h,alpha=alpha)
    return model

def score(m,X,F):
    method=m['method']
    y=m['y']
    names=np.unique(y)
    if method.startswith('LR'):
        Z=np.log1p(F[:,:,spec(method)])
        S=m['clf'].decision_function(m['sc'].transform(Z.reshape(-1,Z.shape[-1]))).reshape(Z.shape[:2])
    elif method in ('RMS','DTW'):
        j=0 if method=='RMS' else 6
        S=-np.sqrt(np.mean((F[:,:,j:j+6]/m['scale'])**2,axis=2))
    else:
        def flatten(z):
            z=z/m['scale']
            if method=='Maha':z=z@np.linalg.inv(m['L']).T
            return z.reshape(len(z),-1)
        D=cdist(flatten(X),flatten(m['x']))
        if method=='KRR':return names,np.exp(-D**2/m['h'])@m['alpha']
        S=-D/np.sqrt(720)
    return names,np.stack([S[:,y==v].max(1) for v in names],1)

def records(names,S,rows):
    assert np.isfinite(S).all()
    out=[]
    for r,s in zip(rows,S,strict=True):
        t=r['person']
        order=np.argsort(-s)
        i,j=order[:2]
        out.append(dict(uuid=r['uuid'],truth=t,candidate=str(names[i]),best=float(s[i]),
            second=float(s[j]),other=float(max(s[names!=t])),seen=t in names))
    return out

def calibrate(rows):
    valid=[r for r in rows if r['seen']]
    # Remove true ID from rankings to simulate impostors, never use external labels.
    neg=sorted([r['other'] for r in rows],reverse=True)
    threshold=neg[int(.05*len(neg))]
    top=sum(r['truth']==r['candidate'] for r in valid)
    pos=[r for r in valid if r['best']>threshold and r['best']>r['second']]
    good=sum(r['truth']==r['candidate'] for r in pos)
    auc=roc_auc_score([1]*len(valid)+[0]*len(neg),[r['best'] for r in valid]+neg)
    return dict(n=len(valid),top=top,correct=good,wrong=len(pos)-good,threshold=threshold,
                pseudo_accept=sum(x>threshold for x in neg),pseudo_auc=float(auc))

def decide(r,threshold):
    return r['candidate'] if r['best']>threshold and r['best']>r['second'] else 'UNKNOWN'

def train():
    rows,signals=dataset('all')
    assert len(rows)==146 and max(r['day'] for r in rows)<='2026-12-04'
    y=np.array([r['person'] for r in rows])
    days=np.array([r['day'] for r in rows])
    B,E,A=arrays(signals)
    ix=np.triu_indices(len(y),1)
    diff=days[ix[0]]!=days[ix[1]]
    pos=(y[ix[0]]==y[ix[1]])&diff
    print(len(np.unique(days)),len(y),int(pos.sum()),int(diff.sum()-pos.sum()),flush=True)
    reports={};folds={}
    for anchor,level in A.items():
        X=E-level[:,None]
        F=pair_features(X,X)
        assert np.allclose(F,F.transpose(1,0,2))
        for method in ['RMS','DTW','Maha','KRR','LR6','LRwarp','LRshape','LRwin','LRall','LRstrong']:
            name=anchor+'_'+method
            cv=[]
            for d in np.unique(days):
                i=np.flatnonzero(days!=d);j=np.flatnonzero(days==d)
                assert not set(days[i])&set(days[j])
                m=fit(method,X[i],B[i],E[i],F[np.ix_(i,i)],y[i],days[i])
                cv+=records(*score(m,X[j],F[np.ix_(j,i)]),[rows[k] for k in j])
            assert len(set(r['uuid'] for r in cv))==len(rows)
            folds[name]=cv
            reports[name]=calibrate(cv)
            m=fit(method,X,B,E,F,y,days)
            m.update(anchor=anchor,threshold=reports[name]['threshold'])
            joblib.dump(m,OUT/(name+'.joblib'),compress=3)
            print(name,reports[name]['top'],reports[name]['correct'],reports[name]['wrong'],flush=True)
    order=sorted(reports,key=lambda n:(-reports[n]['correct'],reports[n]['wrong'],-reports[n]['top'],n))
    save('cv.json',folds)
    save('lock.json',dict(order=order,metrics=reports,days=len(np.unique(days)),positive=int(pos.sum()),
        negative=int(diff.sum()-pos.sum()),models={n:sha(OUT/(n+'.joblib')) for n in order},
        manifest=sha(PKG/'classifier/manifest.json'),train=rows,versions=[np.__version__,scipy.__version__,sklearn.__version__,joblib.__version__]))
    print('LOCKED',order[:5])

def test():
    lock=read(OUT/'lock.json')
    assert sha(PKG/'classifier/manifest.json')==lock['manifest']
    rows=lock['train']
    paths={read(p)['trial_id']:p.parent for base in [ROOT/'data/test',PKG/'TEST_3_NGUOI'] for p in base.rglob('metadata.json') if 'trial_id' in read(p)}
    cases=[dict(uuid=r['uuid'],sha256=r['sha256'],person=r['truth'],group=r['group'],time=r['started_at']) for r in read(PKG/'classifier/results/external.json')['rows'] if r['group'] in ('known','outside')]
    assert len(cases)==13 and sum(r['group']=='known' for r in cases)==7
    for key in ['uuid','sha256']:assert len(set(r[key] for r in rows+cases))==159
    signals=[]
    for r in cases:
        signal,h=read_trial(paths[r['uuid']])
        assert h==r['sha256'] and ((r['person'] in {v['person'] for v in rows})==(r['group']=='known'))
        signals.append(signal)
    B,E,A=arrays(signals)
    results={};cache={}
    for n in lock['order']:
        p=OUT/(n+'.joblib')
        assert sha(p)==lock['models'][n]
        m=joblib.load(p)
        key=m['anchor']
        X=E-A[key][:,None]
        if key not in cache:cache[key]=pair_features(X,m['x'])
        rec=records(*score(m,X,cache[key]),cases)
        for r in rec:r['call']=decide(r,m['threshold'])
        k=[r for r in rec if r['seen']]
        results[n]=dict(top=sum(r['candidate']==r['truth'] for r in k),
            correct=sum(r['call']==r['truth'] for r in k),
            wrong=sum(r['call'] not in ('UNKNOWN',r['truth']) for r in k),
            rejected=sum(r['call']=='UNKNOWN' for r in k),
            outside=sum(r['call']=='UNKNOWN' and not r['seen'] for r in rec),rows=rec)
        print(n,*list(results[n].values())[:-1])
    save('test.json',dict(lock=sha(OUT/'lock.json'),cases=cases,results=results))

if __name__=='__main__':
    {'train':train,'test':test}[sys.argv[1]]()

