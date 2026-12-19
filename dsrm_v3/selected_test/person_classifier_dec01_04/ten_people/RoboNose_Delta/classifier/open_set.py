"""Calibrate rejection on training subjects only, before reading external tests."""
import math
import numpy as np
from model import fit, rank, features
from responses import CONFIGS
from dataset import dataset, load, save

UNKNOWN = "UNKNOWN"


def evidence(ranking):
    first, second = -ranking[0][1], -ranking[1][1]
    if not (0 <= first <= second and math.isfinite(second)):
        raise ValueError("Invalid distance or ranking")
    return first, (first/second if second else 1.0)


def decide(ranking, gate):
    d, ratio = evidence(ranking)
    reasons = []
    score=d*ratio**gate["power"]
    if ratio >= 1:
        reasons.append("TIE")
    if score >= gate["cutoff"]:
        reasons.append("LOW_MATCH")
    return dict(decision=UNKNOWN if reasons else ranking[0][0],
                display="Người lạ" if reasons else ranking[0][0],
                distance=d, ratio=ratio, rejection_score=score, cutoff=gate["cutoff"], reasons=reasons)


def calibrate(key, x, items):
    labels=np.array([r['person'] for r in items])
    known, outside = [], []
    for i, person in enumerate(labels):
        # Refit both scaler and gallery, once without the trial and once without the person.
        for mask, out in ((np.arange(len(labels))!=i,known),(labels!=person,outside)):
            m=fit(key,x[mask],labels[mask])
            ranking=rank(m,x[i])
            d, ratio=evidence(ranking)
            out.append((d,ratio,ranking[0][0],ranking[0][0]==person))
    # Select only from training folds. The cap is a calibration target,
    # not a bound on the rate for a new acquisition.
    trials=[]
    budget=int(.05*len(outside))
    for power in (0,.25,.5,1,2):
        impostor=sorted(d*r**power for d,r,_,_ in outside)
        cutoff=impostor[budget]
        accepted=[ok for d,r,_,ok in known if r<1 and d*r**power<cutoff]
        trials.append(dict(power=power,cutoff=cutoff,correct=sum(accepted),
                           wrong=len(accepted)-sum(accepted),
                           false_accepts=sum(v<cutoff for v in impostor)))
    best=max(trials,key=lambda g:(g["correct"]-g["wrong"],g["correct"],-g["power"]))
    if best["false_accepts"]>budget or not best["correct"]:
        raise ValueError("No usable operating point")
    return dict(**best,n=len(labels),policy="leave_identity_out_v2"),trials


def attach():
    rows,signals=dataset("all")
    audit={}
    for key in CONFIGS:
        x=np.stack([features(key,s) for s in signals])
        for split in ("dev","full"):
            idx=[i for i,t in enumerate(rows) if split=="full" or t["split"]=="dev"]
            items=[rows[i] for i in idx]
            path=f"models/{key}_{split}.json"
            m=load(path)
            if m['train_uuid']!=[r['uuid'] for r in items] or m['train_sha256']!=[r['sha256'] for r in items]:
                raise ValueError("Training manifest mismatch")
            m['gate'],grid=calibrate(key,x[idx],items)
            print(key,split,m['gate'])
            audit[key+"_"+split]=dict(selected=m['gate'],grid=grid)
            save(path,m)
    save("results/calibration.json",audit)


if __name__=="__main__":
    attach()
