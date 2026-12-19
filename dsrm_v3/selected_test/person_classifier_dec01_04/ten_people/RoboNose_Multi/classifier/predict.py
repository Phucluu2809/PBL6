"""One finalized trial at a time. No names or dates enter prediction."""
from pathlib import Path
import argparse,json
from dataset import ROOT,load,digest,read_trial
from model import KEYS,extract,scores,decide

def locked():
    ranking=load("results/selection.json")
    audit=load("results/internal.json")
    if digest((ROOT/"results/internal.json").read_bytes())!=ranking["internal_sha256"]:
        raise ValueError("Ranking changed")
    models={}
    for key in ranking["order"]:
        path=ROOT/"models"/(key+".json")
        if digest(path.read_bytes())!=audit[key]["sha256"]:
            raise ValueError("Model changed")
        models[key]=load(path)
    return models

def predict(path,models):
    p=Path(path).resolve()
    if p.name=="raw.csv":p=p.parent
    signal,sha=read_trial(p)
    uid=load(p/"metadata.json")["trial_id"]
    x=extract(signal)
    outputs={}
    for key,m in models.items():
        if uid in m["train_uuid"] or sha in m["train_sha256"]:
            raise ValueError("Mẫu đã dùng để huấn luyện")
        from temporal import sequence
        outputs[key]=decide(m,scores(m,sequence(signal) if key=="TCN" else x)[0])
    return outputs

if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("trial",type=Path)
    parser.add_argument("--model",choices=KEYS)
    a=parser.parse_args()
    models=locked()
    k=a.model or next(iter(models))
    print(json.dumps(predict(a.trial,{k:models[k]}),ensure_ascii=False,indent=2))
