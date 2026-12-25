"""Replay fixed exposure lengths with the same WAIT for reference and query."""
import numpy as np

from experiments.j3_wait_sweep import (
    CAL, ROOT, build, digest, encode, evaluate, features, lock, stream, summarize, write_table,
)

OUT = ROOT / "runtime/j3_wait_by_exposure"


def main(lengths=(100,116,120)):
    data, tasks, _ = build()
    pairs = lock(data, tasks)
    streams = {k:stream(k,a,p)[0] for k,(a,p) in data.items()}
    # Extract once for all start times. Mask any window extending past
    # the actual signal end, matching direct extraction from shorter signals.
    full = {w:features(data,streams,(40,w,120)) for w in range(91)} if len(lengths)>1 else {}
    OUT.mkdir(parents=True,exist_ok=True)
    nominal, sensitivity = [], []
    for e in lengths:
        mask = np.array([c["window"][1] <= e for c in CAL["columns"]])
        cuts = {w:{k:np.where(mask,x,np.nan) for k,x in v.items()} for w,v in full.items()}
        for w in range(len(cuts),211-e):
            cuts[w] = features(data,streams,(40,w,e))
        for w in (35,40,56,90):
            for k,x in features(data,streams,(40,w,e)).items():
                np.testing.assert_array_equal(cuts[w][k],x)

        def trial(rw,qw):
            cases = evaluate(pairs,cuts[qw],cuts[rw],"timed",40+qw+e,40,qw,e,False)
            phuc, = [r for r in cases if r["day"]==18 and r["query"]=="P3"]
            return dict(**summarize(cases),ref_wait=rw,query_wait=qw,
                        cycle=80+qw+e,contact_end=qw+e,phuc=phuc["prediction"],
                        phuc_margin=round(phuc["min_margin"],6))

        diag = {w:trial(w,w) for w in cuts}
        if e==100:
            orig = {k:encode(a,120) for k,(a,p) in data.items()}
            details=[]
            for w,v in cuts.items():
                for old in (False,True):
                    rows=evaluate(pairs,v,orig if old else v,"timed",40+w+e,40,w,e,old)
                    details.extend(rows)
                    if not old:
                        d3,=[r for r in rows if r["day"]==19 and r["query"]=="D3"]
                        diag[w].update(duong19=d3["prediction"],duong19_margin=d3["min_margin"])
                    else:
                        diag[w]["old_retained"]=summarize(rows)["retained"]
            write_table(OUT/"exposure100.csv",list(diag.values()))
            write_table(OUT/"exposure100_details.csv",details)
        else:
            for r in diag.values():
                r.update(duong19="",duong19_margin="",old_retained="")
        nominal.extend(diag.values())
        print("Exposure",e,"all retained at WAIT",
              [w for w,r in diag.items() if r["retained"]==11],flush=True)
        if len(lengths)>1:
            write_table(OUT/"nominal.csv",nominal)
        # Check each matched setting with all pairs retained under four minutes,
        # plus 40 s for direct comparison with the earlier proposal.
        centers = {w for w,r in diag.items() if 5<=w<=85 and r["retained"]==11
                   and r["cycle"]<240} | {40}
        grid = {(w,w):r for w,r in diag.items()}
        for w in sorted(centers):
            record = dict(diag[w])
            for delta in (1,2,5):
                values = range(w-delta,w+delta+1)
                for i in values:
                    for j in values:
                        if (i,j) not in grid:
                            grid[i,j] = trial(i,j)
                record[f"both_pm{delta}"] = sum(grid[i,j]["retained"]==11
                                               for i in values for j in values)
                record[f"fixed_ref_pm{delta}"] = sum(grid[w,j]["retained"]==11 for j in values)
            sensitivity.append(record)
            print(w,record["cycle"],record["all_queries"],record["phuc_margin"],
                  [record[f"both_pm{d}"] for d in (1,2,5)],record["fixed_ref_pm5"],flush=True)
        if len(lengths)>1:
            write_table(OUT/"sensitivity.csv",sensitivity)
        if e==100:
            write_table(OUT/"exposure100_sensitivity.csv",sensitivity)
    assert all(digest(p/"raw.csv")==a.quality.sha for a,p in data.values())


if __name__=="__main__":
    main()
