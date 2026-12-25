"""Offline, timestamp-aligned J3 replay. Run: python -B -m experiments.j3_40_60_90."""
import csv
from dataclasses import replace
from itertools import combinations
import json

import numpy as np

from experiments.j3_pair_cuts import (CAL, ROOT, OUT as PREVIOUS, build, read, encode,
    write_table, digest, distance, held_out_verification, sha, vote, matrix, session)

OUT = ROOT / "runtime/j3_40_60_90"


def extract(a, folder, day, key):
    meta = read(folder/"metadata.json")
    zero, = [s["start_mono_s"] for s in meta["intervals"] if s["phase"]=="WAIT_EXPOSURE"]
    with (folder/"raw.csv").open(encoding="utf-8-sig",newline="") as stream:
        rows = list(csv.DictReader(stream))
    # Millisecond firmware timestamps. Every range includes start and excludes end.
    tm = np.array([round(float(r["mono_s"])*1000)-round(zero*1000) for r in rows])
    chunks = []
    audit = dict(day=day,key=key,uuid=meta["trial_id"],wait_start_mono_s=zero)
    for name,start,stop in [("base",-40,0),("wait",0,60),("exposure",60,150)]:
        idx = np.where((tm>=1000*start)&(tm<1000*stop))[0]
        chunk = [rows[i] for i in idx]
        if len(idx)!=stop-start or not np.array_equal(tm[idx]//1000, np.arange(start,stop)):
            raise ValueError(f"Missing or duplicated second: {day}/{key}/{name}")
        allowed = {"base":{"BASELINE"}, "wait":{"WAIT_EXPOSURE"},
                   "exposure":{"WAIT_EXPOSURE","EXPOSURE"}}[name]
        if any(r["phase"] not in allowed or r["trial_id"]!=a.quality.uid
               or r["boot_id"]!=a.boot or r["air_path_commanded"]!="SAMPLE"
               or float(r["pump_pwm_pct"])!=80 or r["profile_id"]!=session.CONFIG["profile"]
               for r in chunk):
            raise ValueError("Unexpected sample context")
        audit[name+"_first_ms"],audit[name+"_last_ms"] = map(int,tm[idx[[0,-1]]])
        audit[name+"_count"] = len(chunk)
        chunks.append(chunk)
    kept = sum(chunks,[])
    if any(int(r["seq"])+1!=int(s["seq"]) or
           abs(float(s["mono_s"])-float(r["mono_s"])-1)>.101 for r,s in zip(kept,kept[1:])):
        raise ValueError("Non-contiguous trace")
    audit["wait_rows_in_exposure"] = sum(r["phase"]=="WAIT_EXPOSURE" for r in chunks[2])
    audit["original_exposure_rows"] = len(chunks[2])-audit["wait_rows_in_exposure"]
    b,w,e = [matrix(group)[:5] for group in chunks]
    if not all(np.isfinite(x).all() for x in (b,w,e)):
        raise ValueError("Invalid channel")
    np.testing.assert_array_equal(b,a.signals[0][:,-40:])
    v = encode(replace(a,signals=(b,e)),90)
    # The J3 reference is the median of the final 30 s of baseline.
    np.testing.assert_array_equal(v,encode(a,90,e))
    if np.isfinite(v).sum()!=205:
        raise ValueError("Unexpected number of complete feature windows")
    return v,audit,(b,w,e)


def main():
    data,tasks,_ = build()
    with (PREVIOUS/"selected_pairs.csv").open(encoding="utf-8-sig",newline="") as stream:
        selected = {(int(r["day"]),r["query"],r["reference"]) for r in csv.DictReader(stream)
                    if r["same"]=="True"}
    assert len(selected)==9
    short,full,arrays,checks = {},{},{},[]
    for (d,k),(a,p) in sorted(data.items()):
        short[d,k],audit,segments = extract(a,p,d,k)
        full[d,k] = encode(a,120)
        checks.append(audit)
        for phase,signal in zip(("baseline","wait","exposure"),segments):
            arrays[f"d{d}_{k}_{phase}"] = signal
    predictions,claims = [],[]
    for d,q,refs,_ in tasks:
        names = [k[0] for k in refs]
        genuine = refs[names.index(q[0])]
        chosen = (d,q,genuine) in selected
        bank = {k[0]:[data[d,k][0]] for k in refs}
        native = session.predict(session.enroll(bank,CAL),CAL,data[d,q][0])
        for mode,xmat,rmat in [("original",full,full),("both_short",short,short),
                                ("old_reference",short,full)]:
            x = xmat[d,q]
            rv = np.stack([rmat[d,r] for r in refs])
            pred,detail = vote(x,rv,names,[sha(v.tobytes()) for v in rv],CAL)
            if mode=="original":
                assert pred==native["winner"]
                np.testing.assert_allclose(detail["margins"],[p["margin"] for p in native["pairs"]],atol=1e-6)
            margins = {}
            for (u,v),m in zip(combinations(refs,2),detail["margins"]):
                if u==genuine or v==genuine:
                    margins[v if u==genuine else u] = float(m if u==genuine else -m)
            row = dict(day=d,query=q,reference=genuine,window=mode,full_reference=mode!="both_short",
                       selected=chosen,true=q[0],prediction=pred,correct=pred==q[0],
                       strongest_rival=min(margins,key=margins.get),min_margin=min(margins.values()))
            predictions.append(row)
            for k,v in zip(refs,rv):
                claims.append(dict(**row,claim=k,same=k==genuine,distance=distance(x,v)))
    held_out_verification(claims)
    summary=[]
    for mode in ("original","both_short","old_reference"):
        for group in ("selected","all","04","18","19","21","21_selected"):
            def matches(r):
                return (r["window"]==mode and ("selected" not in group or r["selected"])
                        and (not group[0].isdigit() or r["day"]==int(group[:2])))
            group_rows = list(filter(matches,predictions))
            pairs = list(filter(matches,claims))
            correct = sum(r["correct"] for r in group_rows)
            summary.append(dict(mode=mode,group=group,correct=correct,total=len(group_rows),
                percent=round(100*correct/len(group_rows),2),
                genuine_accepted=sum(r["same"] and r["heldout_accept"] for r in pairs),
                impostor_accepted=sum(not r["same"] and r["heldout_accept"] for r in pairs),
                impostors=sum(not r["same"] for r in pairs),
                misses=" ".join(f"{r['day']}/{r['query']}->{r['prediction']}" for r in group_rows if not r["correct"])))
    assert all(digest(p/"raw.csv")==a.quality.sha for a,p in data.values())
    OUT.mkdir(parents=True,exist_ok=True)
    for name,rows in [("cuts",checks),("trials",predictions),("pairs",claims),("summary",summary)]:
        write_table(OUT/(name+".csv"),rows)
    np.savez_compressed(OUT/"signals.npz",**arrays)
    with np.load(OUT/"signals.npz",allow_pickle=False) as saved:
        for k,x in arrays.items():
            np.testing.assert_array_equal(saved[k],x)
    (OUT/"protocol.json").write_text(json.dumps(dict(
        phase_seconds=[40,60,90,30],anchor="WAIT_EXPOSURE start from metadata",
        cuts_seconds=[[-40,0],[0,60],[60,150]],boundaries="start included, end excluded",
        channels=["A0 mV","A1 mV","A2 mV","A3 mV","BME gas ohm"],
        recovery="30 seconds budget only. No early valve switch or recovery simulated.",
        selection="Frozen prior J3 references and 9 selected pairs. Original Q was not recomputed.",
        model="J3 only_time, 41 complete windows out of 55 per channel. Final 30 baseline seconds.",
        verification="Auxiliary weighted L1 cutoff from other 3 days, including weak trials.",
        placement="Only Dec 21 confirmed placement at start of WAIT."),indent=2),encoding="utf8")
    for r in summary:
        print(*r.values())


if __name__=="__main__":
    main()
