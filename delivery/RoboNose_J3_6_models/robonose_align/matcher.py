"""Single variant derived from the locked J3 40-40-120 comparison."""
from itertools import combinations
import numpy as np
from .j3 import session
from .j3.config import clean
from .j3.features import response
from .j3.pairwise_model import decide

MODEL = "Align"
CAL = session.calibration(120)
SCALE = np.median(np.reshape(CAL["scale"],(5,120)),axis=1)[:,None]
R = np.median(np.reshape(CAL["r"],(5,120)),axis=1)[:,None]


def encode(t):
    raw=response(t.signals)
    y=raw["y"]/SCALE
    features={"level":y.ravel()}

    if not all(np.isfinite(f).all() for f in features.values()):
        raise ValueError("Đặc trưng không hợp lệ.")
    return features


def prior(key):
    return np.repeat(R,120)

def align_distance(ref,q,weight):
    # One common lag for all sensors. Normalize over actual overlap at each lag.
    def reshape(x):
        return x.reshape(*x.shape[:-1],5,120)
    ref,q,weight=map(reshape,(ref,q,weight))
    costs=[]
    for lag in range(-5,6):
        i=slice(max(0,lag),min(120,120+lag))
        j=slice(max(0,-lag),min(120,120-lag))
        w=weight[...,i]
        d=np.sum(w*abs(ref[...,i]-q[...,j]),axis=(-1,-2))/w.sum(axis=(-1,-2))
        costs.append(d*(1+.005*abs(lag)))
    return np.min(costs,axis=0)

def pair(a,b,q):
    scores={}
    for key in q:
        gap=abs(a[key]-b[key])
        w=prior(key)*(.2+.8*gap/(gap+.5))
        w=w/w.sum()
        d1,d2=[align_distance(ref[key],q[key],w) for ref in (a,b)]
        scores[key]=(d2-d1)/(d1+d2+1e-12)
    return scores["level"]


def score(body,trial):
    state=body["base"]["body"]["state"]
    labels=[r["person"] for r in state["refs"]]
    refs=[{k:np.asarray(f,float) for k,f in row.items()} for row in body["features"]]
    q=encode(trial)
    pairs=list(combinations(range(len(refs)),2))
    margins=[float(pair(refs[i],refs[j],q)) for i,j in pairs]
    win,votes,_,rule=decide(margins,None,state["hashes"])
    return clean(dict(winner=labels[win],rule=rule,votes=dict(zip(labels,votes)),
        pairs=[dict(left=labels[i],right=labels[j],margin=round(m,6))
               for (i,j),m in zip(pairs,margins)]))
