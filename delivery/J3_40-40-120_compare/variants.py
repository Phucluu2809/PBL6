"""One-shot matchers, independent of test identities, dates, and filenames."""
from functools import lru_cache
from itertools import combinations
import numpy as np
from j3 import session
from j3.features import response
from j3.calibration import transform
from j3.config import clean, sha
from j3.pairwise_model import decide

MODELS = ("J3_55", "J3_120", "Align", "Motion", "Contrast", "Onset")
C55, C120 = (session.calibration(n) for n in (55,120))
SCALE = np.median(np.reshape(C120["scale"],(5,120)),axis=1)[:,None]
R = np.median(np.reshape(C120["r"],(5,120)),axis=1)[:,None]
FORMAT = "J3-compare-40-40-120-v1"


def encode(b, e, wait):
    """Inputs are channel by time, analog in mV and gas in ohms."""
    if wait.shape!=(5,40) or not np.isfinite(wait).all() or np.any(wait[4]<=0):
        raise ValueError("WAIT cần đủ 40 điểm hợp lệ trên từng kênh.")
    sig=b,e
    raw=response(sig)
    y=raw["y"]/SCALE
    w=wait-raw["anchor"][:,None]
    w[4]=100*np.log(wait[4]/raw["anchor"][4])
    # Moving 10 s averages evaluated every second, without zero padding.
    sm=np.lib.stride_tricks.sliding_window_view(y,10,axis=1).mean(-1)
    diff=np.concatenate([sm[:,lag:]-sm[:,:-lag] for lag in (10,30)],axis=1)
    left,right=np.triu_indices(5,1)
    comp=np.arcsinh(y)
    v=dict(j55=transform(sig,C55)[1],j120=transform(sig,C120)[1],level=y.ravel(),
           change=diff.ravel(),contrast=(comp[left]-comp[right]).ravel(),
           early=(w/SCALE).ravel())
    if not all(np.isfinite(a).all() for a in v.values()):
        raise ValueError("Đặc trưng không hợp lệ.")
    return v


@lru_cache(None)
def prior(key):
    if key in ("j55","j120"):
        return np.array((C55 if key=="j55" else C120)["r"])
    if key=="contrast":
        i,j=np.triu_indices(5,1)
        return np.repeat(np.sqrt(R[i]*R[j]),120)
    return np.repeat(R,dict(level=120,change=182,early=40)[key])


def margin(a,b):
    return (b-a)/(a+b+1e-12)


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
    """Accepts individual vectors or batches with broadcastable leading axes."""
    scores={}
    for key in ("j55","j120","level","change","contrast","early"):
        gap=abs(a[key]-b[key])
        w=prior(key)*(.2+.8*gap/(gap+.5))
        w=w/w.sum(axis=-1,keepdims=True)
        scores[key]=margin(*[np.sum(w*abs(v[key]-q[key]),axis=-1) for v in (a,b)])
        if key=="level":
            aligned=margin(*[align_distance(v[key],q[key],w) for v in (a,b)])
    return dict(J3_55=scores["j55"],J3_120=scores["j120"],Align=aligned,
                Motion=.9*scores["level"]+.1*scores["change"],
                Contrast=.9*scores["level"]+.1*scores["contrast"],
                Onset=.9*scores["level"]+.1*scores["early"])


def match(refs,q,labels,hashes):
    pairs=list(combinations(range(len(refs)),2))
    rows=[pair(refs[i],refs[j],q) for i,j in pairs]
    output={}
    for key in MODELS:
        m=[float(row[key]) for row in rows]
        global_d=None
        if key in ("J3_55","J3_120"):
            f="j55" if key=="J3_55" else "j120"
            gap=np.min([abs(refs[i][f]-refs[j][f]) for i,j in pairs],axis=0)
            w=prior(f)*(.2+.8*gap/(gap+.5))
            global_d=[abs(r[f]-q[f])@(w/w.sum()) for r in refs]
        win,votes,_,rule=decide(m,global_d,hashes)
        output[key]=dict(winner=labels[win],rule=rule,votes=dict(zip(labels,votes)),
            pairs=[dict(left=labels[i],right=labels[j],margin=round(v,6))
                   for (i,j),v in zip(pairs,m)])
    return clean(output)


def enroll(banks):
    rec=session.enroll(banks,C120)
    by_uid={t.quality.uid:t for group in banks.values() for t in group}
    refs=[by_uid[r["id"]] for r in rec["body"]["state"]["refs"]]
    body=clean(dict(format=FORMAT,base=rec,cal55=sha(C55),
                    features=[encode(*t.signals,t.wait) for t in refs]))
    return dict(body=body,checksum=sha(body))


def predict(record,t):
    body=record["body"]
    if (body.get("format")!=FORMAT or sha(body)!=record["checksum"] or body["cal55"]!=sha(C55)):
        raise ValueError("Bộ chuẩn khác phiên bản hoặc đã thay đổi. Hãy đăng ký lại.")
    # The existing predictor validates calibration, identity and duplicate guards.
    base=session.predict(body["base"],C120,t)
    state=body["base"]["body"]["state"]
    labels=[r["person"] for r in state["refs"]]
    refs=[{k:np.asarray(v,float) for k,v in row.items()} for row in body["features"]]
    result=match(refs,encode(*t.signals,t.wait),labels,state["hashes"])
    result["J3_120"]={k:base[k] for k in ("winner","rule","votes","pairs")}
    return dict(**session.quality_info(t),weak_refs=base["weak_refs"],
                cross_session=base["cross_session"],models=result)


def preview(snapshot,record):
    return dict(preview=True,**predict(record,session.preview_trial(snapshot)))
