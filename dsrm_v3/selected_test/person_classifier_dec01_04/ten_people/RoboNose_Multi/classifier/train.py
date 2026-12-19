"""Three classifiers. Select on development sessions and calibrate without external trials."""
from collections import Counter
import numpy as np
from dataset import dataset,save,ROOT,digest
from model import KEYS,extract,kernel,scores,normalize

def fit(key,x,items,portable=False):
    labels=[r["person"] for r in items]
    names,ids=np.unique(labels,return_inverse=True)
    pairs=[(r["person"],r["session"]) for r in items]
    ns=Counter(a for a,b in set(pairs))
    counts=Counter(pairs)
    weights=np.array([1/(ns[a]*counts[a,b]) for a,b in pairs])
    weights/=weights.mean()
    if key=="TCN":
        from temporal import fit_temporal
        return fit_temporal(x,ids,weights,names.tolist())
    lo,center,hi=np.percentile(x,[25,50,75],axis=0)
    scale=np.maximum((hi-lo)/1.349,1e-9)
    m=dict(key=key,classes=names.tolist(),center=center.tolist(),scale=scale.tolist())
    z=normalize(x,m)
    y=np.eye(len(names))[ids]
    w=weights[:,None]
    if key=="Pair":
        from pairwise import learn
        m.update(learn(z,ids,items,weights))
    elif key=="Fisher":
        means=((w*y).T@z)/(w*y).sum(0)[:,None]
        res=z-means[ids]
        cov=(res.T*w.ravel())@res/w.sum()
        regularized=.35*cov+.65*np.eye(x.shape[1])*max(np.trace(cov)/len(cov),1e-6)
        coef=np.linalg.solve(regularized,means.T)
        m.update(coef=coef.tolist(),bias=(-.5*(means*coef.T).sum(1)).tolist())
    elif key=="MKL":
        g=kernel(z,z)
        alpha=np.linalg.solve(g+np.diag(.35/weights),y)
        m.update(gallery=z.tolist(),alpha=alpha.tolist())
    elif key=="Forest":
        from sklearn.ensemble import ExtraTreesClassifier
        est=ExtraTreesClassifier(n_estimators=160,max_depth=9,min_samples_leaf=2,
            max_features="sqrt",random_state=582,n_jobs=1).fit(z,ids,sample_weight=weights)
        if not portable:
            m["est"]=est
        else:
            trees=[]
            for tree in est.estimators_:
                t=tree.tree_
                trees.append([[int(t.feature[i]),float(t.threshold[i]),int(t.children_left[i]),int(t.children_right[i])]
                    if t.children_left[i]>=0 else [(t.value[i,0]/t.value[i,0].sum()).tolist()] for i in range(t.node_count)])
            m["trees"]=trees
            np.testing.assert_allclose(scores(m,x),est.predict_proba(z),atol=1e-12)
    else:
        raise ValueError(key)
    return m

def fold_predictions(key,x,rows,mode):
    groups=np.array([r[mode] for r in rows])
    out=[]
    for group in sorted(set(groups)):
        select=groups==group
        train=~select
        if mode=="forward" and not group:continue
        subset=[r for r,t in zip(rows,train) if t]
        m=fit(key,x[train],subset)
        z=x[select]
        sc=m["est"].predict_proba(normalize(z,m)) if "est" in m else scores(m,z)
        for i,r in zip(np.flatnonzero(select),sc):
            row=rows[i]
            order=np.argsort(-r,kind="stable")
            names=m["classes"]
            hit=row["person"]==names[order[0]]
            out.append(dict(uuid=row["uuid"],true=row["person"],known=row["person"] in names,
                        top=names[order[0]],correct=hit,margin=float(r[order[0]]-r[order[1]]),
                        top3=row["person"] in [names[j] for j in order[:3]]))
    return out

def summary(records):
    v=[r for r in records if r["known"]]
    n=Counter(r["true"] for r in v)
    good=Counter(r["true"] for r in v if r["correct"])
    return dict(n=len(v),hits=sum(good.values()),top3=sum(r["top3"] for r in v),
                macro=float(np.mean([good[k]/n[k] for k in n])),missing=len(records)-len(v))

def run(resume=False):
    rows,signals=dataset("all")
    for r in rows:r["forward"]=r["day"]>="2026-12-01"
    from temporal import sequence
    from dataset import load
    views=np.stack([extract(s) for s in signals])
    seq=np.stack([sequence(s) for s in signals])
    dev=np.array([r["split"]=="dev" for r in rows])
    runs=load("results/internal.json") if resume else {}
    for key in KEYS:
        if key in runs:continue
        x=seq if key=="TCN" else views
        audit={}
        for mode in ("dev_session","session","day","forward","person"):
            mask=dev if mode=="dev_session" else np.ones(len(x),bool)
            val=fold_predictions(key,x[mask],[r for r,t in zip(rows,mask) if t],mode.split("_")[-1])
            audit[mode]=dict(rows=val,metrics=summary(val) if mode!="person" else {})
            print(key,mode,audit[mode]["metrics"],flush=True)
        impostors=sorted((r["margin"] for r in audit["person"]["rows"]),reverse=True)
        assert len(impostors)==len(rows) and not any(r["known"] for r in audit["person"]["rows"])
        cutoff=impostors[int(len(rows)*.05)]
        m=fit(key,x,rows,portable=True)
        m.update(format="robonose.multi.1",cutoff=cutoff,train_uuid=[r["uuid"] for r in rows],
                 train_sha256=[r["sha256"] for r in rows])
        path="models/"+key+".json"
        save(path,m)
        audit["cutoff"]=cutoff
        audit["sha256"]=digest((ROOT/path).read_bytes())
        runs[key]=audit
        save("results/internal.json",runs)
        order=sorted(runs,key=lambda k:-runs[k]["dev_session"]["metrics"]["macro"])
        table=["# Xếp hạng trước ngưỡng","","Xếp theo recall trung bình đều các lớp khi bỏ phiên trong tập phát triển. Các cột khác dùng để đối chiếu.","",
               "| Hạng | Model | Macro dev | Đúng dev | Bỏ phiên | Bỏ ngày | Top-3 bỏ ngày | Tháng 11 → 12 |","|---|---|---|---|---|---|---|---|"]
        for j,k in enumerate(order,1):
            d,s,b,f=[runs[k][t]["metrics"] for t in ("dev_session","session","day","forward")]
            table.append(f"| {j} | {k} | {d['macro']:.1%} | {d['hits']}/{d['n']} | {s['hits']}/{s['n']} | {b['hits']}/{b['n']} | {b['top3']}/{b['n']} | {f['hits']}/{f['n']} |")
        (ROOT/"RANKING.md").write_text("\n".join(table)+"\n",encoding="utf8")
        print(key,table[-len(order):],flush=True)
    save("results/selection.json",dict(order=order,primary=order[0],by="dev_session.macro",
                                     internal_sha256=digest((ROOT/"results/internal.json").read_bytes())))
if __name__=="__main__":run()
