"""Offline paired J3 replay. Run with web_model_python -B -m experiments.j3_pair_cuts."""
import csv
import json
from itertools import combinations
from statistics import median

import numpy as np

from experiments.short_trials import (ROOT, DAY, SESSION, LABELS, cases, digest, session,
                                      vote, write_table)
from scripts.oneshot_j3.dataset import inventory, matrix
from j3.quality import THRESHOLD
from j3.config import sha

OUT = ROOT / "runtime/j3_pair_cuts"
CAL = session.calibration(55)
# (seconds after WAIT onset, duration). None means the recorded EXPOSURE onset.
WINDOWS = {f"E{n}": (None,n) for n in (120,105,90,75,60,45,30)}
WINDOWS.update({"210_A": (30,90), "180_B": (30,60), "180_C": (60,30),
                "210_all": (0,120), "180_all": (0,90)})


def read(p):
    return json.loads(p.read_text(encoding="utf-8-sig"))


def build():
    paths = {}
    dev = []
    for t in inventory():
        if t["role"] in ("dev","test"):
            path = (ROOT/t["path"]).parent
            paths[t["id"]] = path
            if t["role"] == "dev":
                dev.append((session.load(path), t["person"]))
    history = read(ROOT/"runtime/session_quality/results.json")
    expected = {(int(x["day"]), x["q"]):x["pred"] for x in
                read(ROOT/"delivery/RoboNose_J3_55/results/cases55.json")["L2"]}
    data, tasks = {}, []
    for day, group in history.items():
        d = int(day)
        l2 = group["groups"]["L2"]
        for key, uid in group["ids"].items():
            p = paths[uid]
            a = session.load(p)
            if a.quality.sha != group["hashes"][key]:
                raise ValueError("Historical raw changed")
            data[d,key] = (a,p)
        # Freeze the previously selected references, never choose again after cutting.
        for q in l2["queries"]:
            tasks.append((d,q,l2["ref"],expected[d,q]))
    recent = {}
    for p in DAY.glob("*/trials/*/metadata.json"):
        m = read(p)
        if m["session_id"] != SESSION or m["status"] != "COMPLETE":
            continue
        i = m["index"]
        if i not in LABELS:
            raise ValueError("Review new enrollments first")
        key = LABELS[i][0]+str(i).zfill(2)
        a = session.load(p.parent)
        data[21,key] = (a,p.parent)
        recent[i] = dict(native=a, key=key)
    for i, ids in cases(dict(sorted(recent.items())), False):
        tasks.append((21,recent[i]["key"],[recent[j]["key"] for j in ids],None))
    all_trials = [a for a,_ in list(data.values())+dev]
    for attr in ("sha", "uid"):
        if len({getattr(a.quality,attr) for a in all_trials}) != len(all_trials):
            raise ValueError("Repeated trial or raw in development/evaluation")
    if len(tasks) != 17 or len(dev) != 30:
        raise ValueError("Protocol population changed")
    return data,tasks,dev


def timeline(folder):
    with (folder/"raw.csv").open(encoding="utf-8-sig",newline="") as f:
        rows = [r for r in csv.DictReader(f) if r["phase"] in ("WAIT_EXPOSURE","EXPOSURE")]
    t = np.array([float(r["mono_s"]) for r in rows])
    if (len(rows) < 210 or any(r["air_path_commanded"] != "SAMPLE" or
          float(r["pump_pwm_pct"])!=80 or r["profile_id"]!=session.CONFIG["profile"] for r in rows)
          or np.any(abs(np.diff(t)-1)>.101)):
        raise ValueError(f"Incompatible timeline: {folder}")
    x = matrix(rows)[:5]
    if not np.isfinite(x).all():
        raise ValueError("Invalid channel in WAIT or EXPOSURE")
    return x


def encode(a, n, earlier=None):
    b,e = a.signals
    if earlier is not None:
        e = earlier
    base = np.median(b[:,-30:],axis=1)
    y = e[:,:n]-base[:,None]
    y[4] = 100*np.log(e[4,:n]/base[4])
    f = np.full(275,np.nan)
    for j,c in enumerate(CAL["columns"]):
        l,h = c["window"]
        if h<=n:
            f[j] = np.median(y[c["ids"][0],l:h])
    return (f-np.array(CAL["center"]))/np.array(CAL["scale"])


def distance(x,y):
    # Auxiliary 1:1 score. J3's native adaptive weights require TWO identities.
    ok = np.isfinite(x) & np.isfinite(y)
    return float(np.average(abs(x[ok]-y[ok]),weights=np.asarray(CAL["r"])[ok]))


def learn_cut(pos,neg):
    candidates = sorted(set(pos+neg))
    def balanced_error(t):
        return np.mean(np.array(pos)>t)+np.mean(np.array(neg)<=t)
    return min([(a+b)/2 for a,b in zip(candidates,candidates[1:])],key=balanced_error)


def threshold(dev):
    # Fix one cutoff at full length on Dec 1–3 only, before any test-pair selection.
    vectors = [(a.quality.session,label,encode(a,120)) for a,label in dev]
    pos,neg = [],[]
    for (sid,x,v),(tid,y,w) in combinations(vectors,2):
        if sid == tid:
            (pos if x==y else neg).append(distance(v,w))
    cut = learn_cut(pos,neg)
    return dict(cutoff=cut, same=len(pos), different=len(neg), days=[1,2,3])


def replay(data,tasks,cut):
    streams = {k:timeline(p) for k,(_,p) in data.items()}
    trials, pairs, chosen = [], [], {}
    for window,(start,n) in WINDOWS.items():
        vectors = {k:encode(a,n,None if start is None else streams[k][:,start:start+n])
                   for k,(a,p) in data.items()}
        for d,q,refs,expected in tasks:
            query = data[d,q][0]
            bank = {k[0]:[data[d,k][0]] for k in refs}
            names = list(bank)
            if len(names)!=len(refs):
                raise ValueError("Duplicate person in gallery")
            for mixed in ([False] if window=="E120" else [False,True]):
                x = vectors[d,q]
                rv = np.stack([encode(data[d,k][0],120) if mixed else vectors[d,k] for k in refs])
                pred,details = vote(x,rv,names,[sha(v.tobytes()) for v in rv],CAL)
                true = names.index(q[0])
                ref = data[d,refs[true]][0]
                if window=="E120":
                    result = session.predict(session.enroll(bank,CAL),CAL,query)
                    if pred!=result["winner"] or (expected and pred!=expected):
                        raise ValueError("Mismatch with native or historical result")
                    np.testing.assert_allclose(details["margins"],[p["margin"] for p in result["pairs"]],atol=1e-6)
                    chosen[d,q] = (pred==q[0] and min(ref.quality.quality, query.quality.quality)>=THRESHOLD)
                margins = {}
                for (i,j),m in zip(combinations(range(len(refs)),2),details["margins"]):
                    if i==true or j==true:
                        margins[refs[j if i==true else i]]=float(m if i==true else -m)
                row = dict(day=d,query=q,reference=refs[true],window=window,
                    full_reference=mixed,selected=chosen[d,q],true=q[0],prediction=pred,
                    correct=pred==q[0],Q_ref=round(ref.quality.quality,3),Q_query=round(query.quality.quality,3),
                    worst_margin=min(margins.values()),rival=min(margins,key=margins.get),
                    features=int(np.isfinite(x).sum()),query_uuid=query.quality.uid)
                trials.append(row)
                for k,v in zip(refs,rv):
                    dist = distance(x,v)
                    pairs.append(dict(**row,claim=k,claim_uuid=data[d,k][0].quality.uid,
                        same=k[0]==q[0],distance=dist,accepted=dist<=cut,margin_vs_true=margins.get(k)))
    return trials,pairs


def held_out_verification(pairs):
    # This check deliberately includes the failed and weak trials during calibration.
    # No claim, query or reference from the evaluated day is used to pick its cutoff.
    for key in {(r["window"],r["full_reference"]) for r in pairs}:
        rows = [r for r in pairs if (r["window"],r["full_reference"])==key]
        for day in sorted({r["day"] for r in rows}):
            train = [r for r in rows if r["day"]!=day]
            cutoff = learn_cut(*[[r["distance"] for r in train if r["same"]==same]
                                 for same in (True,False)])
            for r in rows:
                if r["day"]==day:
                    r.update(heldout_cutoff=cutoff,heldout_accept=r["distance"]<=cutoff)


def summarize(trials,pairs):
    rows=[]
    for group in ["selected","all","21_selected","21_all"]:
        for window in WINDOWS:
            for mixed in ([False] if window=="E120" else [False,True]):
                def include(r):
                    return (r["window"]==window and r["full_reference"]==mixed and
                            ("selected" not in group or r["selected"]) and
                            ("21" not in group or r["day"]==21))
                qs = list(filter(include,trials))
                claims = list(filter(include,pairs))
                same = [r for r in claims if r["same"]]
                diff = [r for r in claims if not r["same"]]
                rows.append(dict(group=group,window=window,full_reference=mixed,
                    queries=len(qs),correct=sum(r["correct"] for r in qs),
                    wins=sum(r["margin_vs_true"]>0 for r in diff),opponents=len(diff),
                    genuine_accepted=sum(r["accepted"] for r in same),
                    false_accepted=sum(r["accepted"] for r in diff),
                    heldout_genuine_accepted=sum(r["heldout_accept"] for r in same),
                    heldout_false_accepted=sum(r["heldout_accept"] for r in diff),
                    median_margin=round(median(r["worst_margin"] for r in qs),4),
                    errors=" ".join(f"{r['day']}/{r['query']}" for r in qs if not r["correct"])))
    return rows


def export_cases(trials,pairs,data):
    selected = [r for r in pairs if r["selected"] and r["window"]=="E120"]
    assert len(selected)==27 and sum(r["same"] for r in selected)==9
    # Store actual acquired values in a separate offline array bundle, not fake trials.
    keys = {(r["day"],r[k]) for r in selected for k in ("query","claim")}
    arrays = {}
    for day,key in sorted(keys):
        a,p = data[day,key]
        for phase,x in zip(("baseline","exposure"),a.signals):
            arrays[f"d{day}_{key}_{phase}"] = x
        arrays[f"d{day}_{key}_from_wait"] = timeline(p)[:,:120]
    np.savez_compressed(OUT/"signals.npz",**arrays)
    with np.load(OUT/"signals.npz",allow_pickle=False) as saved:
        for k,v in arrays.items():
            np.testing.assert_array_equal(saved[k],v)
    index = []
    for r in selected:
        claim,query = r["claim"],r["query"]
        index.append(dict(day=r["day"],reference=claim,query=query,same=r["same"],
            reference_key=f"d{r['day']}_{claim}",query_key=f"d{r['day']}_{query}",
            reference_uuid=r["claim_uuid"],query_uuid=r["query_uuid"]))
    write_table(OUT/"selected_pairs.csv",index)
    good = [r for r in trials if r["selected"] and not r["full_reference"]]
    grid = []
    for item in [r for r in good if r["window"]=="E120"]:
        row = {k:item[k] for k in ("day","reference","query","Q_ref","Q_query")}
        for r in good:
            if (r["day"],r["query"])==(item["day"],item["query"]):
                row[r["window"]] = r["prediction"]
        grid.append(row)
    write_table(OUT/"selected_results.csv",grid)
    plot(good)


def plot(good):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.patches import Rectangle
    names = dict(D="Dương",P="Phúc",T="Tài",L="Luân")
    cols = ["E120","E105","E90","E75","E60","E45","E30","210_A","180_B","180_C"]
    labels = ["120s","105s","90s","75s","60s","45s","30s","3:30 A","3:00 B","3:00 C"]
    ink,muted = "#112f47","#476174"
    fig = plt.figure(figsize=(13.5,8),facecolor="white")
    def text(x,y,s,size=11,color=ink,bold=False):
        fig.text(x,y,s,fontsize=size,color=color,weight="bold" if bold else "normal")
    text(.04,.943,"ROBONOSE    /    J3 • 55 ĐOẠN    /    THÁNG 12.2026",11,"#076555",True)
    text(.04,.887,"Cắt EXPOSURE đến đâu thì J3 bắt đầu nhầm?",22,ink,True)
    text(.04,.842,"9 cặp đã nhận đúng ở 120 giây, cả chuẩn và mẫu thử đều có Q ≥ 2. Mỗi lượt được so với hai người khác cùng phiên.",11,muted)
    ax = fig.add_axes([.04,.195,.925,.61])
    ax.set(xlim=(-3.2,10.3),ylim=(-1.15,10.95))
    ax.axis("off")
    ax.text(-3.17,9.35,"Ngày  ·  Chuẩn → mẫu thử",weight="bold",color=ink)
    ax.text(3.5,10.28,"Giữ mốc EXPOSURE gốc, cắt phần cuối",ha="center",weight="bold",color=ink,fontsize=12)
    ax.text(8.76,10.28,"Đổi cả mốc bắt đầu",ha="center",weight="bold",color=ink,fontsize=12)
    for j,w in enumerate(cols):
        x = j+.5+(.25 if j>=7 else 0)
        ax.text(x,9.35,labels[j],ha="center",weight="bold",color=muted)
        rows = [r for r in good if r["window"]==w]
        for i,r in enumerate(rows):
            y = 8.5-i
            if j==0:
                ax.text(-3.17,y,f"{r['day']:02}/12   {names[r['true']]}   {r['reference']} → {r['query']}",va="center",color=ink,fontsize=11)
            ok = r["correct"]
            bg,fg = ("#d6f0e8","#00634e") if ok else ("#ffdfcb","#943611")
            ax.add_patch(Rectangle((x-.48,y-.46),.96,.92,facecolor=bg))
            ax.text(x,y,"Đúng" if ok else names[r["prediction"]],ha="center",va="center",color=fg,fontsize=10,weight="normal" if ok else "bold")
        ax.text(x,-.68,f"{sum(r['correct'] for r in rows)}/9",ha="center",weight="bold",color=ink,fontsize=12)
    ax.text(-3.17,-.68,"Số lượt đúng",weight="bold",color=ink,fontsize=12)
    text(.04,.135,"Ô cam ghi người J3 chọn nhầm. Cắt cả mẫu chuẩn và mẫu thử như nhau. Không nội suy và không chọn lại chuẩn.",11,ink,True)
    text(.04,.092,"A dùng giây 30–120, B dùng 30–90, C dùng 60–90 từ đầu WAIT. Chỉ phiên 21/12 đã xác nhận đặt mẫu ngay đầu WAIT.",10.5,muted)
    text(.04,.05,"Đây là kiểm tra khả năng giữ đúng nhãn trên nhóm đã chọn. Kết quả xác thực một–một được tính riêng.",10.5,muted)
    fig.savefig(OUT/"pair_cuts.png",dpi=135)
    plt.close(fig)


def main():
    data,tasks,dev = build()
    fit = threshold(dev)
    trials,pairs = replay(data,tasks,fit["cutoff"])
    held_out_verification(pairs)
    summary = summarize(trials,pairs)
    manifest = [dict(day=d,key=k,name=read(p/"metadata.json")["name"],uuid=a.quality.uid,
                     raw_sha256=a.quality.sha,folder=str(p.relative_to(ROOT)))
                for (d,k),(a,p) in data.items()]
    if any(digest(p/"raw.csv")!=a.quality.sha for a,p in data.values()):
        raise ValueError("Raw changed")
    OUT.mkdir(parents=True,exist_ok=True)
    export_cases(trials,pairs,data)
    for name,rows in [("manifest",manifest),("trials",trials),("pairs",pairs),("summary",summary)]:
        write_table(OUT/(name+".csv"),rows)
    (OUT/"calibration.json").write_text(json.dumps(dict(**fit, windows=WINDOWS,
        arrays="signals.npz: use reference_key or query_key + _baseline (60), _exposure (120) or _from_wait (first 120 s from WAIT). Rows A0-A3 mV, gas ohm. 1 Hz.",
        heldout="Per duration, exclude all pairs of target day, minimize balanced error on other days, including weak trials.",
        rule="Distance <= cutoff. Reliability-weighted L1, experimental, not the native J3 vote.",
        dev_ids=[a.quality.uid for a,label in dev]),indent=2),encoding="utf8")
    print(fit)
    for s in summary:
        if not s["full_reference"] and s["group"] in ("selected","all"):
            print(*s.values())
    for r in trials:
        if r["window"]=="E120":
            print(r["day"],r["reference"],r["query"],r["Q_ref"],r["Q_query"],r["prediction"],r["selected"])


if __name__=="__main__":
    main()
