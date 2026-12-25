"""Session-only L1. No fitted coefficients, names or prediction labels in quality or scoring."""
from dataclasses import dataclass
import csv
import hashlib
import json
from pathlib import Path
from itertools import product
import sys
import numpy as np

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))
from robonose_s3.signals import CHANNELS, validity

KEYS=[(k,s) for k,_,_,s in CHANNELS if s in ('tgs2602','mq3_1','mq135_2','mq3_2','gas')]
assert [s for k,s in KEYS]==['tgs2602','mq3_1','mq135_2','mq3_2','gas']
FLOOR=np.array([.375,.375,.375,.375,.1])
THRESHOLD=2.0

@dataclass(frozen=True)
class Sample:
    session: str
    uid: str
    sha: str
    channels: np.ndarray
    curves: np.ndarray
    sd: np.ndarray

    @property
    def quality(self):
        return float(np.median(self.channels))


def extract(b,e,session,uid,sha):
    if b.shape!=(60,5) or e.shape!=(120,5) or not np.isfinite(np.vstack((b,e))).all():
        raise ValueError('Expected finite baseline 60x5 and exposure 120x5')
    if np.any(np.ptp(e,axis=0)==0):
        raise ValueError('Flat exposure channel')
    base=np.median(b[-30:],axis=0)
    sd=np.maximum(b.std(axis=0,ddof=1),FLOOR)
    blocks=np.median(e.reshape(12,10,5),axis=1)-base
    strength=np.median(abs(blocks),axis=0)/sd
    return Sample(session,uid,sha,strength,blocks,sd)


def read_trial(folder):
    folder=Path(folder)
    m=json.loads((folder/'metadata.json').read_text(encoding='utf-8-sig'))
    if m['mode']!='HARDWARE' or m['status']!='COMPLETE' or not m['export_finalized']:
        raise ValueError('Require a finalized hardware trial')
    raw=folder/'raw.csv'
    sha=hashlib.sha256(raw.read_bytes()).hexdigest()
    with raw.open(encoding='utf-8-sig',newline='') as f:
        rows=list(csv.DictReader(f))
    def phase(name,n):
        group=[r for r in rows if r['phase']==name]
        if len(group)!=n or np.any(abs(np.diff([float(r['mono_s']) for r in group])-1)>.101):
            raise ValueError('Unexpected timing')
        for r in group:
            if (r['session_id']!=m['session_id'] or r['trial_id']!=m['trial_id']
                    or r['air_path_commanded']!='SAMPLE' or float(r['pump_pwm_pct'])!=80
                    or r['profile_id']!='s3_bringup_300_100_t2h2p4.v1'
                    or not all(validity(r,k,s,True) is True for k,s in KEYS)):
                raise ValueError('Unexpected trial, profile or invalid reading')
        a=np.array([[float(r[k]) for k,_ in KEYS] for r in group])
        if np.any(a[:,4]<=0):
            raise ValueError('Invalid gas resistance')
        a[:,:4]*=1000
        a[:,4]=100*np.log(a[:,4])
        return a
    return extract(phase('BASELINE',60),phase('EXPOSURE',120),m['session_id'],m['trial_id'],sha)


def choose(candidates):
    if not candidates or len({v.session for v in candidates})!=1:
        raise ValueError('Need candidates in one session')
    return max(candidates,key=lambda v:v.quality)


def unit(x):
    return x/max(float(np.linalg.norm(x)),1e-10)


def views(v,scale):
    # Static response direction and multichannel trajectory, with compressed peaks.
    x=v.curves/scale
    shape=x-x.mean(axis=0)
    return np.stack([unit(np.arcsinh(a)) for a in (x,shape)])


def separate(banks,threshold=THRESHOLD):
    """L2: choose a single triple from verified enrollment measurements only."""
    pool=[v for bank in banks for v in bank]
    if len(banks)!=3 or any(not b for b in banks) or len({v.session for v in pool})!=1:
        raise ValueError('Require three nonempty groups in one session')
    if len({v.uid for v in pool})!=len(pool) or len({v.sha for v in pool})!=len(pool):
        raise ValueError('Repeated enrollment')
    eligible=[[v for v in b if v.quality>=threshold] or [choose(b)] for b in banks]
    scale=np.median([v.sd for v in pool],axis=0)
    encoded={v.uid:views(v,scale).reshape(-1) for v in pool}
    def cost(refs):
        x=np.stack([encoded[v.uid] for v in refs])
        pairs=(x@x.T/2)[np.triu_indices(3,1)]
        return float(pairs.max()),float(pairs.mean()),sorted(v.sha for v in refs)
    refs=min(product(*eligible),key=cost)
    return refs,cost(refs)[0]


def match(refs,query):
    all_samples=[*refs,query]
    if len(refs)!=3 or len({v.session for v in all_samples})!=1:
        raise ValueError('Need three references and one query in the same session')
    if len({v.uid for v in all_samples})!=4 or len({v.sha for v in all_samples})!=4:
        raise ValueError('Repeated measurement')
    scale=np.median([v.sd for v in refs],axis=0)
    scores=np.array([np.sum(views(v,scale)*views(query,scale),axis=(1,2)) for v in refs])
    return dict(L1=scores.mean(axis=1),L1_level=scores[:,0],L1_shape=scores[:,1])


if __name__=='__main__':
    for path in sys.argv[1:]:
        sample=read_trial(path)
        print(json.dumps(dict(folder=path,quality=sample.quality,
              strong=sample.quality>=THRESHOLD,channels=sample.channels.tolist()),ensure_ascii=False))
