"""Offline only. Vary the start of each reference independently of the query."""
import csv
from itertools import combinations

import numpy as np

from experiments.j3_wait_band import CAL, END, LENGTHS, OUT, STARTS
from experiments.j3_wait_sweep import build, digest, features, lock, stream, write_table, vote, sha


def independent(pair, bank, valid, indices, cal=CAL):
    day = pair["day"]
    labels = pair["candidates"].split()
    refs = [bank[day,k][indices][:,valid] for k in labels]
    query = bank[day,pair["query"]][indices][:,valid]
    n = len(refs)
    size = len(indices)
    # Axes are candidate, start of ref 1, ..., start of ref n, query start.
    counts = np.zeros((n,)+(size,)*(n+1))
    scores = np.zeros_like(counts)
    differences = [np.abs(r[:,None,:]-query[None,:,:]) for r in refs]
    for i,j in combinations(range(n),2):
        gap = np.abs(refs[i][:,None,:]-refs[j][None,:,:])
        w = np.asarray(cal["r"])[valid]*(.2+.8*(gap/(gap+.5)))
        w /= w.sum(axis=-1,keepdims=True)
        d1 = np.einsum("ijf,iqf->ijq",w,differences[i])
        d2 = np.einsum("ijf,jqf->ijq",w,differences[j])
        shape = tuple(size if k in (i,j,n) else 1 for k in range(n+1))
        margin = ((d2-d1)/(d2+d1+1e-12)).reshape(shape)
        counts[i] += (margin>1e-12)+.5*(abs(margin)<=1e-12)
        counts[j] += (margin< -1e-12)+.5*(abs(margin)<=1e-12)
        scores[i] += margin
        scores[j] -= margin
    scores[counts<counts.max(axis=0)] = -np.inf
    assert np.all((scores>=scores.max(axis=0)-1e-12).sum(axis=0)==1)
    winners = np.array([k[0] for k in labels])[scores.argmax(axis=0)]
    # Cross-check one staggered reference bank against the scalar J3 matcher.
    idx = tuple(range(n))+(size-1,)
    ref = np.stack([np.where(valid,bank[day,k][indices[i]],np.nan) for i,k in enumerate(labels)])
    q = np.where(valid,bank[day,pair["query"]][indices[-1]],np.nan)
    expected,_ = vote(q,ref,[k[0] for k in labels],[sha(x.tobytes()) for x in ref],cal)
    assert winners[idx]==expected
    return winners==pair["truth"]


def main():
    data,tasks,_ = build()
    pairs = lock(data,tasks)
    streams = {k:stream(k,a,p)[0] for k,(a,p) in data.items()}
    full = [features(data,streams,(40,w,120)) for w in STARTS]
    bank = {k:np.stack([x[k] for x in full]) for k in data}
    with (OUT/"J3.csv").open(encoding="utf-8-sig") as f:
        plans = [r for r in csv.DictReader(f) if int(r["cycle"])<240
                 and int(r["exposure"]) in LENGTHS and r["retained"]=="11"]
    results, details = [], []
    for plan in plans:
        w,e = int(plan["wait"]),int(plan["exposure"])
        cycle = 80+w+e
        indices = np.where((STARTS>=w-2)&(STARTS<=w+5))[0]
        scenarios = {"pm1":(1,4),"pm2":(0,5),"late2":(2,5),"late3":(2,6),"late5":(2,8)}
        values = [independent(p,bank,END<=e,indices) for p in pairs]
        assert sum(m[(2,)*m.ndim] for m in values)==int(plan["all17"])
        out = dict(wait=w,exposure=e,cycle=cycle,spare=240-cycle,old_hits=plan["old_all17"])
        for name,(lo,hi) in scenarios.items():
            subset = [m[(slice(lo,hi),)*m.ndim] for m in values]
            robust = [s for s,p in zip(subset,pairs) if p["selected"]]
            out[name+"_always"] = sum(s.all() for s in robust)
            out[name+"_avg11"] = round(sum(s.mean() for s in robust),4)
            out[name+"_avg17"] = round(sum(s.mean() for s in subset),4)
            out[name+"_worst_pair"] = round(min(s.mean() for s in robust),4)
            for s,p in zip(subset,pairs):
                details.append(dict(wait=w,exposure=e,scenario=name,day=p["day"],query=p["query"],
                                    selected=p["selected"],correct=s.sum(),combinations=s.size))
        results.append(out)
    assert all(digest(p/"raw.csv")==a.quality.sha for a,p in data.values())
    write_table(OUT/"independent.csv",results)
    write_table(OUT/"independent_details.csv",details)
    print("WAIT EXP cycle   +/-1   +/-2   +0..2   +0..3   +0..5  always(+0..2)")
    for r in sorted(results,key=lambda r:r["cycle"]):
        print(*(r[k] for k in "wait exposure cycle pm1_avg11 pm2_avg11 late2_avg11 late3_avg11 late5_avg11 late2_always".split()))


if __name__=="__main__":
    main()
