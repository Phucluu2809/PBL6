"""Re-score the locked predictions per session, keeping the first enrollment."""
import argparse
from pathlib import Path
from .config import DAYS, PEOPLE, ROOT, read, save

MODELS = ['Gallery','V4','Siam','Proto','Multi','Near','Fusion','D','E','F','G','J3']


def daily(run):
    old = read(ROOT/'runtime/shape_dec/adaptive_results.json')
    rows = read(run/'predictions.json')
    inventory = read(run/'timeline.json')
    results = {}
    for day, prefix in DAYS.items():
        group = sorted((t for t in inventory if t['day']==day and t['role']=='test'),
                       key=lambda t: t['start'])
        assert len({t['sid'] for t in group})==1 and group[0]['sid'].startswith(prefix)
        refs = [next(t for t in group if t['person']==p) for p in PEOPLE]
        key = [t['label'] for t in refs]
        end = max(t['end'] for t in refs)
        previous = old['records'][str(day)][' '.join(key)]
        live = []
        for t in group:
            assert t['sha']==old['traces'][str(day)][t['label']]['sha']
            if t['start'] <= end:
                continue
            r, = [v for v in rows if v['day']==day and v['id']==t['id'] and v['refs']==key]
            a, = [v for v in previous if v['query']==t['label']]
            assert r['A'] and a['live'] and a['truth']==r['truth']==t['person']
            assert all(r['pred'][k]==a['pred'][k] for k in ('Gallery','V4'))
            preds = dict(a['pred'],J3=r['pred']['J3'])
            live.append(dict(label=t['label'],time=t['start'],truth=t['person'],
                             pred={k:preds[k] for k in MODELS}))
        assert len(live)=={4:4,18:3,19:6}[day]
        subsets={'all':live,'first':[],'last':[]}
        for p in PEOPLE:
            matches=[v for v in live if v['truth']==p]
            subsets['first'].append(matches[0])
            subsets['last'].append(matches[-1])
        scores={name:{m:sum(v['pred'][m]==v['truth'] for v in sub) for m in MODELS}
                for name,sub in subsets.items()}
        results[day]=dict(session=group[0]['sid'],refs=key,end=end,queries=live,
                          subsets={k:[v['label'] for v in s] for k,s in subsets.items()},scores=scores)
        print(day, scores['all'])
    return results


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('run',type=Path)
    args=parser.parse_args()
    save(args.run/'daily.json',daily(args.run))
