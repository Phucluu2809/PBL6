"""Read-only 40/40/120 replay. Run with the project's web_model_python."""
import csv
from collections import Counter
from itertools import combinations
import json

import numpy as np
from experiments.j3_wait_sweep import (
    ROOT, build, digest, lock, stream, session, write_table, vote, sha,
)
from experiments.j3_wait_tolerance import independent

OUT = ROOT / "runtime/j3_second_resolution"
C55 = session.calibration(55)
C120 = session.calibration(120)
WIDTH = np.array([col["window"][1]-col["window"][0] for col in C55["columns"]])
METHODS = ("J3_55","per_second_same_scale","J3_120","per_second_channel","wait_and_exposure")


def audit(data):
    dt, cycle, analog, gas = [], [], [], []
    count = 0
    for _,folder in data.values():
        with (folder/"raw.csv").open(encoding="utf-8-sig",newline="") as f:
            rows=list(csv.DictReader(f))
        count += len(rows)
        dt.extend(np.diff([round(float(r["mono_s"])*1000) for r in rows]))
        assert np.all(np.diff([int(r["seq"]) for r in rows])==1)
        for r in rows:
            cycle.append(round((float(r["cycle_end_mono_s"])-float(r["mono_s"]))*1000))
            gas.append(round(float(r["bme688_read_duration_s"])*1000))
            analog.extend(round(float(r[k+"_read_duration_s"])*1000)
                          for k in ("tgs2602","mq3_1","mq135_2","mq3_2"))
    def stats(x):
        return dict(zip(("min","median","max"),np.percentile(x,[0,50,100]).tolist()))
    return dict(trials=len(data),rows=count,within_trial_intervals=len(dt),
                period_ms=stats(dt),scan_ms=stats(cycle),ads_channel_ms=stats(analog),
                bme_ms=stats(gas),widths=dict(Counter(WIDTH.tolist()[:55])))


def encode(x,method,wait_shift,delay):
    # WAIT = t0. A late placement moves the recorded program earlier relative
    # to the observed contact onset. Use real pre-contact rows, never padding.
    start=60-delay
    anchor=np.median(x[:,start-30:start],axis=1,keepdims=True)
    lo=start+40+wait_shift
    if method=="wait_and_exposure":
        assert wait_shift==0
        lo=start
    raw=x[:,lo:start+160+wait_shift]
    y=raw-anchor
    y[4]=100*np.log(raw[4]/anchor[4])
    if method=="J3_55":
        z=np.array([np.median(y[c["ids"][0],slice(*c["window"])]) for c in C55["columns"]])
        return (z-C55["center"])/C55["scale"],np.asarray(C55["r"])
    if method=="per_second_same_scale":
        # Split each window's reliability over its seconds, retaining the original scale.
        return ((y.ravel()-np.repeat(C55["center"],WIDTH))/np.repeat(C55["scale"],WIDTH),
                np.repeat(np.asarray(C55["r"])/WIDTH,WIDTH))
    if method=="J3_120":
        return (y.ravel()-C120["center"])/C120["scale"],np.asarray(C120["r"])
    # Constant per-channel calibration from the frozen model only. No test-set fit.
    scale=np.median(np.array(C120["scale"]).reshape(5,120),axis=1)
    r=np.median(np.array(C120["r"]).reshape(5,120),axis=1)
    return (y/scale[:,None]).ravel(),np.repeat(r,y.shape[1])


def grid(pairs,streams,method,changes):
    bank={}
    for k,x in streams.items():
        vectors=[encode(x,method,*offset) for offset in changes]
        bank[k]=np.stack([v for v,r in vectors])
        r=vectors[0][1]
        assert np.isfinite(bank[k]).all()
    predictions=[]
    for p in pairs:
        day=p["day"]
        names=p["candidates"].split()
        refs=np.stack([bank[day,k] for k in names])
        q=bank[day,p["query"]]
        gapq=[abs(ref[:,None,:]-q[None,:,:]) for ref in refs]
        votes=np.zeros((len(refs),len(q),len(q)))
        scores=np.zeros_like(votes)
        for i,j in combinations(range(len(refs)),2):
            gap=abs(refs[i]-refs[j])
            w=r*(.2+.8*gap/(gap+.5))
            w/=w.sum(axis=1,keepdims=True)
            a,b=[np.einsum("ijk,ik->ij",gapq[k],w) for k in (i,j)]
            m=(b-a)/(a+b+1.e-12)
            votes[i]+=(m>1.e-12)+.5*(abs(m)<=1.e-12)
            votes[j]+=(m< -1.e-12)+.5*(abs(m)<=1.e-12)
            scores[i]+=m
            scores[j]-=m
        scores[votes<votes.max(axis=0)]=-np.inf
        assert np.all((scores>=scores.max(axis=0)-1.e-12).sum(axis=0)==1)
        labels=[k[0] for k in names]
        result=np.asarray(labels)[scores.argmax(axis=0)]
        center=changes.index((0,0))
        ref=refs[:,center,:]
        assert vote(q[center],ref,labels,[sha(v.tobytes()) for v in ref],dict(r=r))[0]==result[center,center]
        predictions.append(result)
    return np.stack(predictions),len(r),bank,r


def main():
    data,tasks,_=build()
    pairs=lock(data,tasks)
    streams={k:stream(k,a,p)[0] for k,(a,p) in data.items()}
    OUT.mkdir(exist_ok=True,parents=True)
    stat=audit(data)
    (OUT/"sampling.json").write_text(json.dumps(stat,indent=2),encoding="utf8")
    truth=np.array([p["truth"] for p in pairs])
    selected=np.array([p["selected"] for p in pairs])
    days=np.array([p["day"] for p in pairs])
    summary,details,grids,indiv=[],[],[],[]
    for method in METHODS:
        for scenario,changes in (("placement_delay",[(0,i) for i in range(6)]),
                                 ("window_shift",[(i,0) for i in range(-5,6)])):
            if method=="wait_and_exposure" and scenario=="window_shift":
                continue  # no pre-contact data as a substitute for missing WAIT
            pred,dim,bank,r=grid(pairs,streams,method,changes)
            ok=pred==truth[:,None,None]
            i=changes.index((0,0))
            n=ok[:,i,i]
            retained=ok[selected].sum(axis=0)
            hits=ok.sum(axis=0)
            per_trial=[]
            for k,p in enumerate(pairs):
                mask=independent(p,bank,np.ones(dim,bool),np.arange(len(changes)),cal=dict(r=r))
                assert mask[(i,)*mask.ndim]==n[k]
                per_trial.append(mask.mean())
                indiv.append(dict(method=method,scenario=scenario,day=p["day"],trial=p["query"],
                                  selected=p["selected"],correct=mask.sum(),total=mask.size,
                                  fraction=round(float(mask.mean()),6)))
            if scenario=="placement_delay":
                for j,p in enumerate(pairs):
                    details.append(dict(method=method,day=p["day"],trial=p["query"],
                                        truth=p["truth"],prediction=pred[j,i,i],selected=p["selected"],
                                        correct=n[j],correct_of_36=ok[j].sum()))
            for a,off1 in enumerate(changes):
                for b,off2 in enumerate(changes):
                    grids.append(dict(method=method,scenario=scenario,reference_s=sum(off1),
                                      query_s=sum(off2),retained=retained[a,b],correct=hits[a,b]))
            row=dict(method=method,dimensions=dim,scenario=scenario,correct=n.sum(),
                     retained=n[selected].sum(),by_day=" ".join(str(n[days==d].sum()) for d in (4,18,19,21)),
                     grids=hits.size,full=(retained==11).sum(),worst=hits.min(),
                     average=round(float(hits.mean()),4),
                     independent_mean17=round(float(sum(per_trial)),4),
                     independent_mean11=round(float(np.array(per_trial)[selected].sum()),4),
                     changed_vs_nominal=int((pred!=pred[:,i,i,None,None]).sum()))
            if method=="J3_55":
                assert n.sum()==12 and n[selected].sum()==11
                if scenario=="window_shift":
                    assert row["full"]==53
            summary.append(row)
            print(row,flush=True)
    for name,rows in (("summary",summary),("trials",details),("timing_grid",grids),("independent",indiv)):
        write_table(OUT/(name+".csv"),rows)
    assert all(digest(p/"raw.csv")==a.quality.sha for a,p in data.values())


if __name__=="__main__":
    main()
