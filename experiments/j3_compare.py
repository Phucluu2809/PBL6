"""Offline replay of the actual portable matchers. No fitting on the test set."""
import csv
import json
from itertools import combinations
from pathlib import Path
import sys
import numpy as np

ROOT=Path(__file__).resolve().parents[1]
PACK=ROOT/"delivery/J3_40-40-120_compare"
sys.path.insert(0,str(PACK))
import variants as v
from j3 import session
from j3.config import sha

OUT=ROOT/"runtime/j3_compare"


def read(file):
    with file.open(encoding="utf-8-sig",newline="") as f:
        return list(csv.DictReader(f))


def write(name,rows):
    with (OUT/name).open("w",encoding="utf-8-sig",newline="") as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)


def inputs():
    data={}
    for row in read(ROOT/"runtime/j3_wait_sweep/manifest.csv"):
        path=ROOT/row["folder"]
        t=session.load(path)
        assert t.quality.sha==row["raw_sha"] and t.quality.uid==row["uuid"]
        rr=read(path/"raw.csv")
        ms=np.array([round(float(r["mono_s"])*1000)-round(float(row["wait_mono_s"])*1000) for r in rr])
        idx=np.flatnonzero((ms>=-45000)&(ms<165000))
        np.testing.assert_array_equal(ms[idx]//1000,np.arange(-45,165))
        assert (np.diff([int(rr[i]["seq"]) for i in idx])==1).all()
        assert (abs(np.diff(ms[idx])-1000)<=101).all()
        for i in idx:
            r=rr[i]
            assert r["phase"] in (("BASELINE",) if ms[i]<0 else ("WAIT_EXPOSURE","EXPOSURE"))
            assert r["air_path_commanded"]=="SAMPLE" and float(r["pump_pwm_pct"])==80
            assert r["profile_id"]==session.CONFIG["profile"]
            assert all(session.validity(r,k,s,True) is True for k,s in session.KEYS)
            assert all(abs(int(r[s+"_adc_count"]))<32767 for k,s in session.KEYS[:4])
        x=np.array([[float(rr[i][k]) for i in idx] for k,s in session.KEYS])
        x[:4]*=1000
        assert np.isfinite(x).all() and (x[4]>0).all()
        np.testing.assert_array_equal(x[:,5:205],np.hstack((t.signals[0],t.wait,t.signals[1])))
        data[row["day"],row["code"]]=(x,t)
    return data


def make_bank(data,shifts,late):
    bank={}
    for k,(x,t) in data.items():
        samples=[]
        for offset in shifts:
            a=45-offset if late else 45
            start=a+40 if late else a+40+offset
            samples.append(v.encode(x[:,a-40:a],x[:,start:start+120],x[:,a:a+40]))
        bank[k]={key:np.stack([s[key] for s in samples]) for key in samples[0]}
    return bank


def run_grid(row,bank,size,models):
    day=row["day"]
    refs=row["references"].split()
    n=len(refs)
    def at(k,axis):
        shape=tuple(size if j==axis else 1 for j in range(3))+(-1,)
        return {key:x.reshape(shape) for key,x in bank[day,k].items()}
    q=at(row["query"],2)
    parts={(i,j):v.pair(at(refs[i],0),at(refs[j],1),q) for i,j in combinations(range(n),2)}
    for model in models:
        votes=np.zeros((n,)+(size,)*(n+1))
        scores=np.zeros_like(votes)
        for (i,j),margins in parts.items():
            m=margins[model].reshape(tuple(size if k in (i,j,n) else 1 for k in range(n+1)))
            votes[i]+=(m>1e-12)+.5*(abs(m)<=1e-12)
            votes[j]+=(m< -1e-12)+.5*(abs(m)<=1e-12)
            scores[i]+=m
            scores[j]-=m
        scores[votes<votes.max(axis=0)]=-np.inf
        assert ((scores>=scores.max(axis=0)-1e-12).sum(axis=0)==1).all()
        pred=np.array([k[0] for k in refs])[scores.argmax(axis=0)]
        yield model,pred[(np.arange(size),)*n],(pred==row["truth"]).mean()


def main():
    OUT.mkdir(exist_ok=True,parents=True)
    rows=read(ROOT/"runtime/j3_wait_band/audit_17.csv")
    data=inputs()
    assert len(rows)==17 and len(data)==35
    keep=np.array([r["original_correct"]=="True" for r in rows])
    assert keep.sum()==11
    truth=np.array([r["truth"] for r in rows])
    summary,detail,grid,individual=[],[],[],[]
    for scenario,shifts in (("delay",list(range(6))),("window",list(range(-5,6)))):
        # Onset uses the full 40 seconds before the active window. Do not
        # simulate an earlier window by reusing part of that WAIT twice.
        models=v.MODELS if scenario=="delay" else v.MODELS[:-1]
        bank=make_bank(data,shifts,scenario=="delay")
        results={m:[] for m in models}
        avg={m:[] for m in models}
        center=shifts.index(0)
        for r in rows:
            d=r["day"]
            t=data[d,r["query"]][1]
            assert t.quality.uid==r["uid"]
            if scenario=="delay":
                banks={k[0]:[data[d,k][1]] for k in r["references"].split()}
                live=v.predict(v.enroll(banks),t)["models"]
                detail.append(dict(day=d,query=r["query"],truth=r["truth"],locked=r["original_correct"],
                                   **{m:live[m]["winner"] for m in models}))
                assert detail[-1]["J3_55"]==r["both_short"]
            for m,pred,fraction in run_grid(r,bank,len(shifts),models):
                assert pred[center,center]==detail[len(results[m])][m]
                results[m].append(pred)
                avg[m].append(fraction)
                individual.append(dict(scenario=scenario,model=m,day=d,query=r["query"],
                                       independent_fraction=round(float(fraction),6)))
        for m in models:
            pred=np.stack(results[m])
            ok=pred==truth[:,None,None]
            hits=ok.sum(0)
            retained=ok[keep].sum(0)
            n=ok[:,center,center]
            for i,a in enumerate(shifts):
                for j,b in enumerate(shifts):
                    grid.append(dict(scenario=scenario,model=m,ref_s=a,query_s=b,correct=hits[i,j],
                                     retained=retained[i,j]))
            row=dict(model=m,scenario=scenario,correct=n.sum(),retained=n[keep].sum(),
                     all11=(retained==11).sum(),cells=hits.size,worst=hits.min(),
                     mean=round(float(hits.mean()),4),independent_mean=round(float(sum(avg[m])),4),
                     always_correct=sum(x==1 for x in avg[m]),
                     by_day=" ".join(str(sum(x for x,r in zip(n,rows) if r["day"]==d)) for d in ("4","18","19","21")))
            print(row,flush=True)
            summary.append(row)
            if m in v.MODELS[:2]:
                assert n.sum()==12 and row["all11"]==dict(delay=[17,32],window=[53,99])[scenario][v.MODELS.index(m)]
    for name,out in (("summary",summary),("trials",detail),("grid",grid),("independent",individual)):
        write(name+".csv",out)


if __name__=="__main__":
    main()
