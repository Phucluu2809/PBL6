"""One offline query against three same-session references. No product writes."""
import argparse
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import torch
from run import prepare, inputs, read, digest, Matcher, K2


def predict(refs, query, model='K1'):
    if len(refs)!=3 or len(set(refs))!=3:
        raise ValueError('Provide exactly three labels')
    folders=[*refs.values(),query]
    meta=[read(p/'metadata.json') for p in folders]
    if len({m['session_id'] for m in meta})!=1:
        raise ValueError('References and query must be from the same session')
    if any(m['status']!='COMPLETE' or m['mode']!='HARDWARE' or not m['export_finalized'] for m in meta):
        raise ValueError('Require complete, exported hardware trials')
    if len({m['trial_id'] for m in meta})!=4 or len({digest(p/'raw.csv') for p in folders})!=4:
        raise ValueError('Duplicate trial')
    torch.set_num_threads(1)
    with TemporaryDirectory() as tmp:
        encoder,values=prepare(Path(tmp))
        vectors=[encoder.encode(*inputs(p/'raw.csv',values)) for p in folders]
        matcher=Matcher(vectors[:3]) if model=='K1' else K2(vectors[:3])
        r=matcher.match(vectors[-1])
        labels=list(refs)
        return dict(model=model,winner=labels[r['pred'][model]],scores=dict(zip(labels,r['scores'][model])),
                    agreement=r.get('stability'),diagnostics=[v.diagnostics for v in vectors])


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--ref',nargs=2,metavar=('NAME','FOLDER'),action='append',required=True)
    parser.add_argument('--query',type=Path,required=True)
    parser.add_argument('--model',choices=['K1','K2','K2_mix'],default='K1')
    args=parser.parse_args()
    if len(args.ref)!=3:
        parser.error('Specify --ref exactly three times')
    print(json.dumps(predict({k:Path(v) for k,v in args.ref}, args.query,args.model),ensure_ascii=False,indent=2))
