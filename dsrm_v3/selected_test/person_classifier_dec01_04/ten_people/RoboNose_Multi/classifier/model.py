"""Portable inference. No train-time dependency except NumPy."""
import numpy as np

KEYS=("Fisher","Forest","MKL","TCN","Pair")
FLOOR=np.array([.000375]*4+[.001,.05])
BLOCKS=(72,72,72,54,45)

def extract(s):
    b,e,pre=s
    ref=np.median(b[-30:],0)
    near=np.median(pre if pre is not None else b[-30:],0)
    # Median windows preserve sign. The last two blocks use changes within exposure.
    w=np.median(e.reshape(12,10,6),1)
    delta=w-ref
    onset=w-near
    centred=w-w.mean(0)
    shape=centred/np.maximum(np.sqrt((centred**2).mean(0)),FLOOR)
    activity=[]
    for lag in (1,5,15):
        diff=e[lag:]-e[:-lag]
        activity.extend([np.mean(abs(diff),0),np.std(diff,0),np.mean(diff,0)])
    corr=[]
    for series in (centred,np.diff(w,axis=0),e[1:]-e[:-1]):
        z=series-series.mean(0)
        z=z/np.maximum(np.sqrt((z*z).mean(0)),FLOOR/4)
        corr.extend((z.T@z/len(z))[np.triu_indices(6,1)])
    return np.concatenate([delta.ravel(),onset.ravel(),shape.ravel(),np.ravel(activity),corr])

def normalize(x,m):
    return np.clip((x-np.asarray(m["center"]))/m["scale"],-4,4)

def kernel(x,z):
    # Average kernels rather than concatenating unlike distance scales.
    out=0
    for a,b,weight in zip(np.split(x,np.cumsum(BLOCKS)[:-1],axis=1),
                          np.split(z,np.cumsum(BLOCKS)[:-1],axis=1),(.27,.23,.15,.20,.15)):
        d=np.maximum((a*a).sum(1)[:,None]+(b*b).sum(1)[None,:]-2*a@b.T,0)/a.shape[1]
        out=out+weight*(.7*np.exp(-d*.5)+.3*np.exp(-d*2))
    return out

def scores(m,x):
    if m["key"]=="TCN":
        from temporal import infer
        return infer(m,x)
    q=normalize(np.atleast_2d(x),m)
    method=m["key"]
    if method=="Pair":
        from pairwise import verify
        return verify(m,q)
    if method=="Fisher":
        return q@np.asarray(m["coef"])+m["bias"]
    if method=="MKL":
        return kernel(q,np.asarray(m["gallery"]))@np.asarray(m["alpha"])
    if method!="Forest": raise ValueError(method)
    out=np.zeros((len(q),len(m["classes"])))
    for tree in m["trees"]:
        for j,row in enumerate(q):
            i=0
            while len(tree[i])==4:
                f,t,l,r=tree[i]
                i=l if np.float32(row[f])<=t else r
            out[j]+=tree[i][0]
    return out/len(m["trees"])

def decide(m,values):
    idx=np.argsort(-np.asarray(values),kind="stable")
    names=m["classes"]
    first,second=idx[:2]
    margin=float(values[first]-values[second])
    # Use the score gap. Strict inequality also rejects ties.
    who=names[first] if margin>m["cutoff"] else "UNKNOWN"
    return dict(decision=who,display="Người lạ" if who=="UNKNOWN" else who,
                top1=names[first],margin=margin,cutoff=m["cutoff"],
                ranking=[dict(person=names[i],score=float(values[i])) for i in idx])
