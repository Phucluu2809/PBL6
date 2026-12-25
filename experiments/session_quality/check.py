"""Validate raw replay, input isolation and enrollment boundaries against the saved matrix."""
from itertools import permutations
from run import load, ROOT, OUT, DAYS, read_trial, separate, match
from demo import predict,encoder
import numpy as np


def fails(fn):
    try:
        fn()
    except ValueError:
        return
    raise AssertionError('Missing validation')


def main():
    data=load(OUT/'results.json')
    paths={t['id']:(ROOT/t['path']).parent for t in load(ROOT/'runtime/oneshot_j3/20261220_061823_976193/timeline.json') if t['role']=='test'}
    model=encoder()
    previous=None
    count=0
    for d in DAYS:
        x=data[str(d)]
        folders={k:paths[uid] for k,uid in x['ids'].items()}
        samples={k:read_trial(p) for k,p in folders.items()}
        for key,g in x['groups'].items():
            if not key.startswith('prefix') or key.endswith('_control'):
                continue
            prefix=list(samples)[:int(key[6:])]
            banks={p:[folders[k] for k in prefix if k[0]==p] for p in 'DPT'}
            output=predict(banks,[folders[k] for k in g['queries']],model)
            assert [v['folder'] for v in output['selected'].values()]==[str(folders[k]) for k in g['ref']]
            for m in ('G','V4'):
                assert ''.join(q['predictions'][m] for q in output['queries'])==g['results'][m]
            assert set(prefix).isdisjoint(g['queries'])
            fails(lambda:predict(banks,[folders[prefix[-1]]],model))
            count+=1
        pool=[[samples[k] for k in b] for b in x['prior']]
        picked,score=separate(pool)
        for order in permutations(range(3)):
            refs,value=separate([pool[i][::-1] for i in order])
            assert [r.uid for r in refs]==[picked[i].uid for i in order]
            assert np.isclose(value,score)
        fails(lambda:match(picked,picked[0]))
        fails(lambda:separate([pool[0],pool[1],pool[0]]))
        if previous:
            fails(lambda:match(picked,previous))
            fails(lambda:separate([pool[0],pool[1],[previous]]))
        previous=picked[0]
    assert count==6
    print('OK: 6 enrollment windows, G/V4 replay, input order, duplicate and cross-session guards')


if __name__=='__main__':
    main()
