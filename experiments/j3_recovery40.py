"""Offline comparison at 40 s baseline, 40 s WAIT and 40 s nominal recovery."""
import csv
from collections import Counter
import numpy as np

from experiments.j3_wait_sweep import (
    CAL, ROOT, build, digest, encode, evaluate, features, lock, matrix, stream,
    summarize, write_table,
)
from j3.pairwise_model import distances, weights

OUT = ROOT / "runtime/j3_recovery40"
SENSORS = ["TGS2602", "MQ3_1", "MQ135_2", "MQ3_2", "BME688_gas"]


def recovery(data):
    # Filtered air differs from baseline air. Report motion in filtered air only.
    rows = []
    coverage = Counter()
    for (day, key), (trial, folder) in sorted(data.items()):
        with (folder/"raw.csv").open(encoding="utf-8-sig",newline="") as f:
            rec = [r for r in csv.DictReader(f) if r["phase"] == "RECOVERY"]
        coverage[day,len(rec)] += 1
        if len(rec) < 60:
            continue
        assert all(r["air_path_commanded"]=="FILTERED_AIR" and float(r["pump_pwm_pct"])==80
                   and r["trial_id"]==trial.quality.uid and r["boot_id"]==trial.boot for r in rec)
        t = np.array([float(r["phase_elapsed_s"]) for r in rec])
        np.testing.assert_array_equal(np.floor(t),np.arange(60))
        y = matrix(rec)[:5]
        assert np.isfinite(y).all()
        y[4] = 100*np.log(y[4])
        a,b = [np.median(y[:,i:i+5],axis=1) for i in (35,55)]
        for j,sensor in enumerate(SENSORS):
            rows.append(dict(day=day,code=key,sensor=sensor,unit="mV" if j<4 else "100lnR",
                             recovery35_40=a[j],recovery55_60=b[j],change=b[j]-a[j],
                             abs_change=abs(b[j]-a[j]),baseline_sd=trial.quality.sd[j],
                             change_over_sd=abs(b[j]-a[j])/trial.quality.sd[j]))
    print("Recovery coverage",coverage)
    for s in SENSORS:
        r=[v for v in rows if v["sensor"]==s]
        print(s,"median abs change",np.median([v["abs_change"] for v in r]),
              "above 1 baseline SD with floor",sum(v["change_over_sd"]>1 for v in r),len(r))
    write_table(OUT/"recovery.csv",rows)


def vs_duong(v):
    q,p,d = [v[18,k] for k in ("P3","P1","D1")]
    groups = [np.ones(len(p),bool)]
    w = weights(abs(p-d),np.array(CAL["r"]),groups,"only_time")["w"]
    return distances(q,p,d,w,groups)


def check_alternative(data,streams,pairs):
    # Post-hoc diagnosis only. Keep the alternative reference fixed for all
    # three 18 Dec queries, and keep the original benchmark separate.
    alt = [dict(r,candidates=r["candidates"].replace("P1","P2"),
                ref="P2" if r["ref"]=="P1" else r["ref"])
           for r in pairs if r["day"]==18]
    print("Native Q P2",data[18,"P2"][0].quality.quality)
    rows=[]
    for n in (100,116,120):
        v=features(data,streams,(40,40,n))
        for row in evaluate(alt,v,v,"alt_ref",80+n,40,40,n,False):
            rows.append(dict(query=row["query"],signal=n,prediction=row["prediction"],
                             correct=row["correct"],ref=row["ref"],min_margin=row["min_margin"]))
    print("Alternative",rows)
    write_table(OUT/"alternative_P2.csv",rows)


def sensitivity(data,streams,pairs):
    # Shifts alter the effective signal interval. Do not count them as new trials.
    variants = {w:features(data,streams,(40,w,120)) for w in range(35,46)}
    results=[]
    for n in (100,109,113,116,118,120):
        keep = np.array([c["window"][1]<=n for c in CAL["columns"]])
        cuts={w:{k:np.where(keep,x,np.nan) for k,x in v.items()} for w,v in variants.items()}
        scores=[]
        for rw,ref in cuts.items():
            for qw,query in cuts.items():
                rows=evaluate(pairs,query,ref,"offset",40+qw+n,40,qw,n,False)
                r=summarize(rows)
                scores.append(dict(ref_wait=rw,query_wait=qw,**r))
        results.extend(scores)
        print("Offsets",n,[(d,sum(r["retained"]==11 for r in scores
               if max(abs(r["ref_wait"]-40),abs(r["query_wait"]-40))<=d),
               (2*d+1)**2) for d in (1,2,5)])
    write_table(OUT/"offsets.csv",results)


def main():
    data,tasks,_ = build()
    pairs = lock(data,tasks)
    streams = {k:stream(k,a,p)[0] for k,(a,p) in data.items()}
    orig = {k:encode(a,120) for k,(a,p) in data.items()}
    evaluate(pairs,orig,orig,"native",270,60,90,120,False)
    OUT.mkdir(parents=True,exist_ok=True)
    full = features(data,streams,(40,40,120))
    base_result = vs_duong(full)
    columns = CAL["columns"]
    chunks = []
    for i,name in enumerate(SENSORS):
        mask = np.array([c["ids"]==[i] for c in columns])
        early = np.array([c["window"][1]<=100 for c in columns])
        c = base_result["c"]
        chunks.append(dict(sensor=name,first100=c[mask & early].sum(),
                           last20=c[mask & ~early].sum(),total=c[mask].sum()))
    print("Signed weighted distance difference (positive supports Phuc)",chunks)
    write_table(OUT/"phuc_channels.csv",chunks)
    for k in ("P3","P1","D1","T1"):
        print("Native Q",k,data[18,k][0].quality.quality)
    records,details=[],[]
    for n in range(100,121):
        # Use only complete windows, never interpolate or change trained scales.
        v = {k:vec.copy() for k,vec in full.items()}
        keep = np.array([c["window"][1]<=n for c in columns])
        for vec in v.values():
            vec[~keep] = np.nan
        if n==100:
            cropped = features(data,streams,(40,40,n))
            for k in v:
                np.testing.assert_array_equal(cropped[k],v[k])
        pair = vs_duong(v)
        assert np.isclose(pair["margin"],base_result["c"][keep].sum() /
                          (sum(pair["d"])*base_result["w"][keep].sum()+1e-12))
        for old in (False,True):
            rows = evaluate(pairs,v,orig if old else v,"timed",80+n,40,40,n,old)
            p3, = [r for r in rows if r["day"]==18 and r["query"]=="P3"]
            if not old:
                assert np.isclose(pair["margin"],p3["min_margin"])
            result = dict(**summarize(rows),recovery=40,cycle=120+n,
                          test_all=sum(r["correct"] for r in rows if r["day"]==18),
                          prediction_P3=p3["prediction"],dimensions=int(keep.sum()),
                          distance_P1="" if old else pair["d"][0],
                          distance_D1="" if old else pair["d"][1],
                          margin_P_D="" if old else pair["margin"])
            records.append(result)
            details.extend(rows)
            if not old or n in (100,120):
                print(n,old,result["retained"],result["all_queries"],result["lost"],
                      result["distance_P1"],result["distance_D1"],result["margin_P_D"])
    assert records[0]["lost"]=="18/P3" and records[-2]["retained"]==11
    write_table(OUT/"plans.csv",records)
    write_table(OUT/"predictions.csv",details)
    recovery(data)
    check_alternative(data,streams,pairs)
    sensitivity(data,streams,pairs)
    assert all(digest(p/"raw.csv")==a.quality.sha for a,p in data.values())


if __name__=="__main__":
    main()
