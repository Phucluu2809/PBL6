"""Check every production trace and compare two real-data runs."""
import sys
from pathlib import Path
import numpy as np
from .config import read, PAIRS, PEOPLE, sha
from .pairwise_model import PairwiseAdaptiveMatcher


def verify(path,previous):
    for filename in ('timeline','calibration5','calibration6','features','predictions','metrics','swaps'):
        assert (path/(filename+'.json')).read_bytes()==(previous/(filename+'.json')).read_bytes(),filename
    cal=read(path/'calibration5.json')
    rows=read(path/'predictions.json')
    timeline=read(path/'timeline.json')
    features=read(path/'features.json')['5']
    index={t['id']:t for t in timeline if t['role']=='test'}
    assert not set(index)&{t['id'] for t in timeline if t['role']=='dev'}
    seen=set()
    for r in rows:
        folder=f"{r['day']}_{r['ix']:02}"
        if folder not in seen:
            model=PairwiseAdaptiveMatcher.load(path/folder/'model.json',cal)
            seen.add(folder)
        assert r['id'] not in {ref['id'] for ref in model.state['refs']}
        fn=Path(folder)/(r['id']+'.json')
        assert (path/fn).read_bytes()==(previous/fn).read_bytes(),fn
        t=read(path/fn)
        assert t['pred']==r['pred']['J3']
        assert sha(model.score(np.array(features[r['id']][1],float)))==sha(t)
        for b in t['parts']:
            assert min(b['w'])>=0 and abs(sum(b['w'])-1)<1e-10
            for field in ('groups','channels','c'):
                assert abs(sum(b[field])-(b['d'][1]-b['d'][0]))<1e-5
    assert len(seen)==48 and len(rows)==240
    stats=read(path/'metrics.json')
    for protocol in 'ABC':
        for m,s in stats[protocol].items():
            cm=[[sum(r[protocol] and r['truth']==p and r['pred'][m]==q for r in rows)
                  for q in PEOPLE+[None]] for p in PEOPLE]
            assert cm==s['cm'] and sum(cm[i][i] for i in range(3))==s['hits']
    print('Verified 48 persisted states, 240 identical traces, 720 pair sums, all confusion matrices.')


if __name__=='__main__':
    verify(Path(sys.argv[1]),Path(sys.argv[2]))
