"""Fit final models on all subjects and evaluate strictly separated folds."""
from collections import Counter
from pathlib import Path
import numpy as np
from dataset import ROOT, dataset, save
from model import CONFIGS, fit, export, rank, features


def splits(rows, mode):
    if mode in ("dev", "dev_session"):
        groups = sorted(set(r["session"] for r in rows if r["split"]=="dev")) if mode=="dev_session" else [None]
        for group in groups:
            train=[i for i,r in enumerate(rows) if r['split']=='dev' and r["session"]!=group]
            query=[i for i,r in enumerate(rows) if (r['split']=='test' if group is None
                                                  else r['split']=='dev' and r['session']==group)]
            yield train, query
    elif mode=="forward":
        yield ([i for i,r in enumerate(rows) if r["day"]<"2026-12-01"],
               [i for i,r in enumerate(rows) if r["day"]>="2026-12-01"])
    else:
        for group in sorted(set(r[mode] for r in rows)):
            yield ([i for i,r in enumerate(rows) if r[mode]!=group],
                   [i for i,r in enumerate(rows) if r[mode]==group])


def summarize(preds):
    counts=Counter(p["true"] for p in preds)
    guessed=Counter(p["predicted"] for p in preds)
    hit=Counter(p["true"] for p in preds if p["true"]==p["predicted"])
    return dict(n=len(preds),correct=sum(hit.values()),accuracy=sum(hit.values())/len(preds),
                top2=sum(p["true"] in list(p["ranking"])[:2] for p in preds),
                support=dict(counts),hits={k:hit[k] for k in counts},
                macro_recall=sum(hit[k]/n for k,n in counts.items())/len(counts),
                macro_f1=sum(2*hit[k]/(n+guessed[k]) for k,n in counts.items())/len(counts))


def evaluate(key,x,rows,mode):
    out, missing=[],[]
    for train, query in splits(rows,mode):
        assert set(train).isdisjoint(query)
        m=fit(key,x[train],[rows[i]['person'] for i in train])
        for j in query:
            row=rows[j]
            if row['person'] not in m['classes']:
                missing.append(dict(uuid=row['uuid'],person=row["person"]))
                continue
            ranking=rank(m,x[j])
            out.append(dict(uuid=row['uuid'],true=row['person'],predicted=ranking[0][0],
                            ranking=dict(ranking), train_size=len(train)))
    return dict(metrics=summarize(out),predictions=out,missing=missing)


def update(results):
    keys=sorted(results,key=lambda k: results[k]["dev_session"]["metrics"]["correct"],reverse=True)
    lines=["# Xếp hạng phân loại tháng 11 và tháng 12", "",
           "**Bảng chỉ tính Top-1 trước khi áp ngưỡng.** [Xem kết luận sau ngưỡng và kết quả ngày 18/12](BAO_CAO.md).", "",
           "Xếp theo số đúng khi bỏ toàn bộ phiên trong 135 lượt phát triển. "
           "Các cột khác để kiểm tra ảnh hưởng của cách chia. Mẫu số chỉ gồm người có ví dụ huấn luyện.", "",
           "| Hạng | Model | Bỏ phiên trong tập phát triển | 11 lượt để riêng | Bỏ lượt | Bỏ phiên | Bỏ ngày | Học tháng 11, thử tháng 12 |",
           "|---:|---|---:|---:|---:|---:|---:|---:|"]
    for k in keys:
        order=1+sum(results[t]["dev_session"]["metrics"]["correct"]>results[k]["dev_session"]["metrics"]["correct"] for t in keys)
        values=[v["metrics"] for v in results[k].values()]
        scores=" | ".join(f"{m['correct']}/{m['n']} ({m['accuracy']:.1%})" for m in values)
        lines.append(f"| {order} | {k} | {scores} |")
    lines.extend(["","[Báo cáo và cách đọc](BAO_CAO.md) · [Kết quả từng lượt](results/evaluation.json)"])
    (ROOT/"RANKING.md").write_text("\n".join(lines)+"\n",encoding="utf8")
    save("results/evaluation.json",results)


def train():
    rows, signals=dataset("all")
    dev=[i for i,r in enumerate(rows) if r["split"]=="dev"]
    results={}
    for key in CONFIGS:
        x=np.stack([features(key,s) for s in signals])
        results[key]={mode:evaluate(key,x,rows,mode) for mode in
                      ("dev_session","dev","uuid","session","day","forward")}
        save(f"models/{key}_dev.json",export(key,x[dev],[rows[i] for i in dev]))
        save(f"models/{key}_full.json",export(key,x,rows))
        update(results)
        print(key,[(k, v["metrics"]["correct"],v["metrics"]["n"]) for k,v in results[key].items()])
    from open_set import attach
    attach()


if __name__=='__main__':
    train()
