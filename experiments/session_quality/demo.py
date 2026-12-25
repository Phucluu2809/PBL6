"""L2 enrollment and G prediction on completed exports. No serial or model updates."""
import argparse
import json
from pathlib import Path
import sys
import numpy as np
import torch
from quality import ROOT, THRESHOLD, read_trial, separate

sys.path.insert(0,str(ROOT/'runtime/pi_demo_review/BAN_GIAO_ROBONOSE_3_MODELS'))
sys.path.insert(0,str(ROOT/'scripts/oneshot_dec'))
from predict import TrialModel
from adaptive import CenteredGallery


def encoder():
    torch.set_num_threads(1)
    return TrialModel('v4')


def scores(refs,query):
    return dict(G=CenteredGallery(refs).score(query)['G'],V4=[float(query@v) for v in refs])


def predict(banks,queries,model=None):
    if len(banks)!=3:
        raise ValueError('Provide three distinct labels')
    labels=list(banks)
    candidates=[[read_trial(p) for p in banks[label]] for label in labels]
    selected,similarity=separate(candidates)
    folders={s.uid:p for group,paths in zip(candidates,banks.values()) for s,p in zip(group,paths)}
    def meta(p):
        return json.loads((p/'metadata.json').read_text(encoding='utf-8-sig'))
    cutoff=max(meta(p)['finished_mono_s'] for p in folders.values())
    output=dict(max_similarity=similarity,selected={
        k:dict(folder=str(folders[v.uid]),quality=v.quality,weak=v.quality<THRESHOLD)
        for k,v in zip(labels,selected)},queries=[])
    if not queries:
        return output
    model=model or encoder()
    def encode(p):
        return model.encode(p)[0].numpy()
    vectors=[encode(folders[v.uid]) for v in selected]
    for folder in queries:
        q=read_trial(folder)
        if q.session!=selected[0].session or q.uid in folders or meta(folder)['started_mono_s']<=cutoff:
            raise ValueError('Query must follow the entire enrollment in the same session')
        if q.sha in {v.sha for bank in candidates for v in bank}:
            raise ValueError('Query repeats enrollment data')
        sc=scores(vectors,encode(folder))
        output['queries'].append(dict(folder=str(folder),quality=q.quality,weak=q.quality<THRESHOLD,
            predictions={k:labels[int(np.argmax(v))] for k,v in sc.items()},
            scores={k:dict(zip(labels,v)) for k,v in sc.items()}))
    return output


if __name__=='__main__':
    ap=argparse.ArgumentParser()
    ap.add_argument('--ref',nargs=2,action='append',metavar=('PERSON','FOLDER'),required=True)
    ap.add_argument('--query',type=Path,action='append',default=[])
    args=ap.parse_args()
    banks={}
    for name,p in args.ref:
        banks.setdefault(name,[]).append(Path(p))
    print(json.dumps(predict(banks,args.query),ensure_ascii=False,indent=2,allow_nan=False))
