from itertools import combinations
from collections import defaultdict
from datetime import datetime
import numpy as np
from .config import CONFIG, sha, clean
from .features import response, extract, columns


def scale_column(x):
    x=x[np.isfinite(x)]
    if len(x)<5:
        return np.nan,np.nan,'count<5'
    lo,c,hi=np.percentile(x,[25,50,75],method='linear')
    tol=1e-12*max(1,abs(x).max())
    if hi-lo>tol:
        return c,hi-lo,'IQR'
    mad=1.4826*np.median(abs(x-c))
    return (c,mad,'MAD') if mad>tol else (c,np.nan,'constant')


def reliability(z,dev):
    sessions=defaultdict(list)
    for i,t in enumerate(dev):
        sessions[t['sid']].append(i)
    times=[[],[]]
    pairs=[]
    for sid,idx in sessions.items():
        for i,j in combinations(idx,2):
            a,b=dev[i],dev[j]
            key=tuple(sorted([a['person'],b['person']]))
            kind=int(key[0]!=key[1])
            times[kind].append(abs((datetime.fromisoformat(a['start'])-datetime.fromisoformat(b['start'])).total_seconds())/60)
            pairs.append((sid,kind,key,i,j))
    scores=[]
    details=[]
    for col in z.T:
        buckets={s:[defaultdict(list),defaultdict(list)] for s in sessions}
        for sid,kind,key,i,j in pairs:
            if np.isfinite(col[i]) and np.isfinite(col[j]):
                buckets[sid][kind][key].append(abs(col[i]-col[j]))
        row={}
        valid=[]
        for sid,parts in buckets.items():
            ds=[np.median([np.median(a) for a in p.values()]) if p else np.nan for p in parts]
            r=ds[1]/(sum(ds)+1e-12) if sum(ds)>0 else np.nan
            row[sid]=dict(counts=[sum(map(len,p.values())) for p in parts],dist=ds,r=r)
            if np.isfinite(r):
                valid.append(r)
        n=len(valid)
        scores.append((n*np.median(valid)+1.5)/(n+3) if n else .5)
        details.append(dict(n=n,sessions=row))
    return scores,details,times


def fit_development(dev,config=CONFIG,n=5):
    from .dataset import unique
    unique(dev)
    if not dev or any(t['role']!='dev' or t['day'] not in config['dev'] for t in dev):
        raise ValueError('invalid fit population')
    curves=[response(t['signals'],n) for t in dev]
    h=[]
    for x in abs(np.stack([t['late'] for t in curves])).T:
        x=x[np.isfinite(x)]
        h.append(np.median(x) or np.percentile(x[x>0],75) if np.any(x>0) else np.nan)
    f=np.stack([extract(t,h) for t in curves])
    center,scale,method=zip(*(scale_column(x) for x in f.T))
    r,details,times=reliability((f-center)/scale,dev)
    return clean(dict(n=n,h=h,center=center,scale=scale,method=method,r=r,details=details,
                      times=times,columns=columns(n),config=sha(config),
                      source=[[t['id'],t['sha'],t['sid'],t['person']] for t in dev]))


def transform(signals,cal):
    f=extract(response(signals,cal['n']),cal['h'])
    return f,(f-np.array(cal['center'],float))/np.array(cal['scale'],float)
