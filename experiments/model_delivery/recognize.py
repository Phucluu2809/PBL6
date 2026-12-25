"""Offline one-shot CLI. Run with -B, no files written to measurement folders."""
import argparse
import hashlib
import json
from pathlib import Path
import sys

BASE=Path(__file__).resolve().parent


def verify():
    files=json.loads((BASE/'SHA256.json').read_text(encoding='utf8'))
    for name,digest in files.items():
        if hashlib.sha256((BASE/name).read_bytes()).hexdigest()!=digest:
            raise ValueError('Checksum mismatch '+name)


def run(banks,queries,models,policy):
    from engine import Trial,score
    from quality import separate,THRESHOLD
    if len(banks)!=3 or any(not v for v in banks.values()):
        raise ValueError('Cần ba người, mỗi người có ít nhất một chuẩn.')
    if policy=='single' and any(len(v)!=1 for v in banks.values()):
        raise ValueError('Chọn --policy L2 khi một người có nhiều mẫu đăng ký.')
    labels=list(banks)
    groups=[[Trial(x) for x in paths] for paths in banks.values()]
    pool=sum(groups,[])
    chosen,similarity=separate([[r.q for r in g] for g in groups])
    refs=[next(r for r in pool if r.q is v) for v in chosen]
    end=max(r.meta['finished_mono_s'] for r in pool)
    result=dict(policy=policy,selected={label:dict(folder=str(r.path),quality=r.q.quality,
                weak=r.q.quality<THRESHOLD) for label,r in zip(labels,refs)},max_similarity=similarity,queries=[])
    seen={r.q.uid for r in pool}
    hashes={r.q.sha for r in pool}
    for folder in queries:
        q=Trial(folder)
        if q.q.session!=refs[0].q.session or q.meta['started_mono_s']<=end:
            raise ValueError('Truy vấn phải cùng buổi và đo sau toàn bộ nhóm đăng ký.')
        if q.q.uid in seen or q.q.sha in hashes:
            raise ValueError('Trùng mẫu.')
        seen.add(q.q.uid)
        hashes.add(q.q.sha)
        outputs={}
        for m in models:
            winner,scores=score(m,refs,q)
            outputs[m]=dict(winner=labels[winner] if winner is not None else None,
                            scores=dict(zip(labels,scores)))
        result['queries'].append(dict(folder=str(folder),quality=q.q.quality,
                               weak=q.q.quality<THRESHOLD,results=outputs))
    return result


def main():
    verify()
    from engine import catalog
    parser=argparse.ArgumentParser(description='RoboNose • cùng phiên, 3 người, 1 chuẩn mỗi người')
    parser.add_argument('--model',choices=list(catalog),action='append')
    parser.add_argument('--policy',choices=['single','L2'],default='L2' if not catalog else 'single')
    parser.add_argument('--ref',metavar=('LABEL','FOLDER'),nargs=2,action='append',required=True)
    if catalog:
        parser.add_argument('--query',type=Path,action='append',default=[])
    args=parser.parse_args()
    banks={}
    for label,p in args.ref:
        banks.setdefault(label,[]).append(Path(p))
    models=args.model or list(catalog)[:1]
    print(json.dumps(run(banks,getattr(args,'query',[]),models,args.policy),
                     ensure_ascii=False,allow_nan=False,indent=2))


if __name__=='__main__':
    try:
        main()
    except (ValueError,KeyError,OSError,ImportError) as exc:
        sys.exit(str(exc))
