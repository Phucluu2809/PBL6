"""Run only after selecting and saving models from training data."""
from collections import Counter
from dataset import ROOT,load,save,digest
from predict import locked,predict

def cases():
    folder=ROOT.parent/"TEST_18_12"
    for mpath in sorted(folder.rglob("metadata.json")):
        name=load(mpath)["name"].casefold()
        if name in ("sample5_2026-12-18","sample6_2026-12-18"):continue
        label=next(v for k,v in (("phuc","Phúc"),("duong","Dương"),("tai","Tài")) if name.startswith(k))
        yield mpath.parent,label,"known"
    outside=ROOT.parent/"TEST_3_NGUOI"
    for r in load(outside/"manifest.json")["held_out"]:
        yield outside/r["source"],r["person"],"outside"

def run():
    models=locked()
    rows=[]
    for p,truth,g in cases():
        meta=load(p/"metadata.json")
        assert all((truth in m["classes"])==(g=="known") for m in models.values())
        rows.append(dict(uuid=meta["trial_id"],started_at=meta["started_at"],group=g,truth=truth,
                         sha256=digest((p/"raw.csv").read_bytes()),outputs=predict(p,models)))
    assert len({r["uuid"] for r in rows})==len({r["sha256"] for r in rows})==len(rows)==13
    assert Counter(r["truth"] for r in rows)=={"Phúc":3,"Tài":2,"Dương":2,"Anh":3,"Cúc":2,"Quốc":1}
    rows.sort(key=lambda r:r["started_at"])
    stats={}
    for key in models:
        a=[(r["outputs"][key],r["truth"]) for r in rows if r["group"]=="known"]
        b=[r["outputs"][key] for r in rows if r["group"]=="outside"]
        stats[key]=dict(top1=sum(o["top1"]==t for o,t in a),
                    correct=sum(o["decision"]==t for o,t in a),
                    wrong=sum(o["decision"] not in (t,"UNKNOWN") for o,t in a),
                    rejected=sum(o["decision"]=="UNKNOWN" for o,t in a),
                    outside=sum(o["decision"]=="UNKNOWN" for o in b))
        print(key,stats[key])
    for r in rows:
        print(r["truth"]," ".join(f"{k} {v['top1']}/{v['display']} {v['margin']/v['cutoff']:.2f}" for k,v in r["outputs"].items()))
    save("results/external.json",dict(rows=rows,stats=stats,selection_sha256=digest((ROOT/"results/selection.json").read_bytes())))
if __name__=="__main__":run()
