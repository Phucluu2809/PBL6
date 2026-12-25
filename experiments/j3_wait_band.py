"""Run with web_model_python -B -m experiments.j3_wait_band. Offline only."""
from itertools import combinations
import numpy as np

from experiments.j3_wait_sweep import (
    CAL, ROOT, build, digest, encode, evaluate, features, lock, stream, write_table,
)

OUT = ROOT / "runtime/j3_wait_band"
STARTS = np.arange(15, 56)  # 20..50 with a five second guard on each side
END = np.array([c["window"][1] for c in CAL["columns"]])
SENSOR = np.array([c["ids"][0] for c in CAL["columns"]])
LENGTHS = sorted(set(END[END>=100].tolist()))


def votes(pair, v, length, mode="J3", old=None):
    """One 41 x 41 table of predicted identity by reference and query start."""
    d, refs = pair["day"], pair["candidates"].split()
    valid = END<=length
    q = v[d,pair["query"]][:,valid]
    gallery = np.array([v[d,k][:,valid] if old is None else old[d,k][None,valid]
                        for k in refs])
    if mode=="mean_enrolled":
        gallery = np.stack([np.mean([v[d,k][:,valid] for k in group],axis=0)
                            for group in pair["enrolled"]])
    if mode in ("smooth","relative"):
        def transform(z):
            scale = np.asarray(CAL["scale"])[valid]
            value = z*scale+np.asarray(CAL["center"])[valid]
            if mode=="relative":
                value /= scale
                return value / np.sqrt(np.mean(value**2,axis=-1,keepdims=True))
            x = value.reshape(*z.shape[:-1],5,-1)
            y = np.pad(x,[(0,0)]*(x.ndim-1)+[(1,1)],mode="edge")
            return ((y[...,2:]+2*x+y[...,:-2])/4).reshape(z.shape)/scale
        q,gallery=transform(q),transform(gallery)
    assert np.isfinite(q).all() and np.isfinite(gallery).all()
    shape = (len(refs),gallery.shape[1],len(q))
    count, score = np.zeros(shape), np.zeros(shape)
    diff = [np.abs(x[:,None,:]-q[None,:,:]) for x in gallery]
    for i,j in combinations(range(len(refs)),2):
        gap = np.abs(gallery[i]-gallery[j])
        w = np.array(CAL["r"])[valid]*(.2+.8*(gap/(gap+.5)))
        if mode=="equal_sensor":
            for s in range(5):
                selector = SENSOR[valid]==s
                w[:,selector] /= w[:,selector].sum(axis=1,keepdims=True)
        w /= w.sum(axis=1,keepdims=True)
        a,b = [np.einsum("ijk,ik->ij",diff[k],w) for k in (i,j)]
        margin = (b-a)/(a+b+1e-12)
        count[i] += (margin>1e-12)+.5*(abs(margin)<=1e-12)
        count[j] += (margin< -1e-12)+.5*(abs(margin)<=1e-12)
        score[i] += margin
        score[j] -= margin
    score[count<count.max(axis=0)] = -np.inf
    # Stop if a global-distance or hash tie break would be needed.
    assert np.all((score>=score.max(axis=0)-1e-12).sum(axis=0)==1)
    return np.array([k[0] for k in refs])[score.argmax(axis=0)]


def summarize(pred, pairs, e, mode, old):
    truth = np.array([r["truth"] for r in pairs])
    selected = np.array([r["selected"] for r in pairs])
    days = np.array([r["day"] for r in pairs])
    ok = pred == truth[:,None,None]
    retained = ok[selected].sum(axis=0)
    all_hits = ok.sum(axis=0)
    rows = []
    for i in range(5,len(STARTS)-5):
        w = int(STARTS[i])
        nominal = ok[:,i,i]
        r = dict(method=mode,base=40,wait=w,exposure=e,recovery=40,cycle=80+w+e,
                 retained=retained[i,i],all17=all_hits[i,i],
                 test3=nominal[days==18].sum(),hardware7=nominal[days==21].sum(),
                 lost=" ".join(f"{p['day']}/{p['query']}" for j,p in enumerate(pairs)
                               if selected[j] and not nominal[j]),
                 old_retained=(old[selected,0,i]==truth[selected]).sum() if old is not None else "",
                 old_all17=(old[:,0,i]==truth).sum() if old is not None else "")
        for n in (1,2,5):
            window = slice(i-n,i+n+1)
            grid = retained[window,window]
            r[f"full_pm{n}"] = (grid==11).sum()
            r[f"fixed_ref_pm{n}"] = (retained[i,window]==11).sum()
            r[f"min_pm{n}"] = grid.min()
            r[f"mean_retained_pm{n}"] = round(grid.mean(),4)
            r[f"mean_all17_pm{n}"] = round(all_hits[window,window].mean(),4)
        rows.append(r)
    return rows


def main(modes=("J3","equal_sensor","smooth","relative","mean_enrolled")):
    data,tasks,_ = build()
    pairs = lock(data,tasks)
    queries={(p["day"],p["query"]) for p in pairs}
    for p in pairs:
        d=p["day"]
        p["enrolled"]=[[k for (day,k),(a,_) in data.items() if day==d
                        and (day,k) not in queries and k[0]==ref[0]
                        and a.end < data[d,p["query"]][0].start]
                       for ref in p["candidates"].split()]
        assert all(ref in group for ref,group in zip(p["candidates"].split(),p["enrolled"]))
    streams = {k:stream(k,a,p)[0] for k,(a,p) in data.items()}
    old = {k:encode(a,120) for k,(a,_) in data.items()}
    full = [features(data,streams,(40,w,120)) for w in STARTS]
    vectors = {k:np.stack([v[k] for v in full]) for k in data}
    OUT.mkdir(parents=True,exist_ok=True)
    for mode in modes:
        results,details = [],[]
        for e in LENGTHS:
            pred = np.stack([votes(p,vectors,e,mode) for p in pairs])
            original = None
            if mode=="J3":
                original = np.stack([votes(p,vectors,e,mode,old) for p in pairs])
                # Compare against the original non-batched implementation for
                # every nominal point and two asymmetric timing combinations.
                variants = [{k:np.where(END<=e,x,np.nan) for k,x in v.items()} for v in full]
                for a,b in [(i,i) for i in range(5,36)]+[(0,10),(40,30)]:
                    ref = variants[a]
                    rows = evaluate(pairs,variants[b],ref,"timed",40+STARTS[b]+e,40,STARTS[b],e,False)
                    assert [x["prediction"] for x in rows]==pred[:,a,b].tolist()
                    if a in (0,25,40):
                        rows = evaluate(pairs,variants[b],old,"timed",40+STARTS[b]+e,40,STARTS[b],e,True)
                        assert [x["prediction"] for x in rows]==original[:,0,b].tolist()
            for k,p in enumerate(pairs):
                for i in range(5,36):
                    details.append(dict(method=mode,wait=STARTS[i],exposure=e,day=p["day"],
                                        query=p["query"],truth=p["truth"],selected=p["selected"],
                                        prediction=pred[k,i,i]))
            for length in range(e,next((x for x in LENGTHS if x>e),121)):
                assert np.array_equal(END<=length,END<=e)
                results.extend(summarize(pred,pairs,length,mode,original))
            print(mode,e,max(r["all17"] for r in results if r["exposure"]==e and r["cycle"]<240),flush=True)
        assert len(results)==31*21
        write_table(OUT/(mode+".csv"),results)
        write_table(OUT/(mode+"_predictions.csv"),details)
    assert all(digest(p/"raw.csv")==a.quality.sha for a,p in data.values())


if __name__=="__main__":
    main()
