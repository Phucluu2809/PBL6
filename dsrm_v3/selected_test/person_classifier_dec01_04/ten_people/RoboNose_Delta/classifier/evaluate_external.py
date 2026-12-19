"""Evaluate the locked models on seven named December trials and six outsiders."""
from collections import Counter
import argparse
from pathlib import Path
from responses import CONFIGS
from dataset import ROOT, DATA, digest, load, save
from predict import predict


def cases(folder):
    for f in sorted(folder.rglob("metadata.json")):
        m=load(f)
        name=m["name"].casefold()
        if name in ("sample5_2026-12-18","sample6_2026-12-18"):
            continue
        label=next((v for k,v in (("phuc","Phúc"),("duong","Dương"),("tai","Tài")) if name.startswith(k)),None)
        if not label:
            raise ValueError("Missing label for "+name)
        yield f.parent,label,"known"
    other=ROOT.parent/"TEST_3_NGUOI"
    for r in load(other/"manifest.json")["held_out"]:
        yield other/r["source"],r["person"],"outside"
    for r in load("manifest.json")["included"]:
        if r["split"]=="test":
            yield DATA/r["source"],r["person"],"demo"


def run(folder):
    locked=digest((ROOT/"results/calibration.json").read_bytes())
    rows=[]
    ids,hashes=set(),set()
    for path,truth,group in cases(folder.resolve()):
        meta=load(path/"metadata.json")
        uid=meta["trial_id"]
        sha=digest((path/"raw.csv").read_bytes())
        if uid in ids or sha in hashes: raise ValueError("Repeated test trial")
        hashes.add(sha); ids.add(uid)
        row=dict(uuid=uid,sha256=sha,truth=truth,group=group,started_at=meta["started_at"],outputs={})
        for key in CONFIGS:
            split="dev" if group=="demo" else "full"
            model=load(f"models/{key}_{split}.json")
            if (group=="outside") != (truth not in model["classes"]):
                raise ValueError("Unexpected class overlap")
            out=predict(path,key.lower()+("-dev" if group=="demo" else ""))
            row["outputs"][key]=out
        rows.append(row)
    rows.sort(key=lambda r:r["started_at"])
    for g in ["known","outside","demo"]:
        sub=[r for r in rows if r["group"]==g]
        print(g,len(sub))
        for key in CONFIGS:
            out=[r["outputs"][key] for r in sub]
            print(key, "top1", sum(p["top1"]==r["truth"] for p,r in zip(out,sub)),
                  "decision",sum(p["decision"]==("UNKNOWN" if g=="outside" else r["truth"]) for p,r in zip(out,sub)),
                  "rejected",sum(p["decision"]=="UNKNOWN" for p in out))
    assert Counter(r["group"] for r in rows)==dict(known=7,outside=6,demo=11)
    save("results/external.json",dict(calibration_sha256=locked,rows=rows))


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("folder",type=Path,nargs="?",default=ROOT.parent/"TEST_18_12")
    run(parser.parse_args().folder)
