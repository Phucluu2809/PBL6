"""K3: regularized, nonnegative pair ranking on development sessions only."""
from itertools import permutations
import numpy as np

FIELDS = ('v3','direct','corrected','filtered','features36')


def similarity(q, ref):
    # L2-normalizing each of the V4 components cancels its legacy fusion weight.
    a,b = (s.vectors[1][0].reshape(3,64) for s in (q,ref))
    v4 = (a*b).sum(1)/np.maximum(np.linalg.norm(a,axis=1)*np.linalg.norm(b,axis=1),1e-12)
    return np.array([q.vectors[0][0]@ref.vectors[0][0],*v4,
                     -np.linalg.norm(q.vectors[2][0]-ref.vectors[2][0])])


def fit(development, signatures, anchored=False):
    if not all(t['role']=='dev' and t['day'] in (1,2,3) for t in development):
        raise ValueError('Development only')
    pairs=[]
    train=[]
    for session in sorted({r['sid'] for r in development}):
        rows=[r for r in development if r['sid']==session]
        if len({r['person'] for r in rows})<2:
            continue
        score={(a['id'],b['id']):similarity(signatures[a['id']],signatures[b['id']])
               for a,b in permutations(rows,2)}
        pairs.extend(score.values())
        cases={}
        for q,a,b in permutations(rows,3):
            if q['person']==a['person'] and q['person']!=b['person']:
                cases.setdefault((q['person'],b['person']),[]).append(
                    score[q['id'],a['id']]-score[q['id'],b['id']])
        if cases:
            train.append(cases)
    if not train:
        raise ValueError('No cross-person development cases')
    lo,hi=np.percentile(pairs,[25,75],axis=0)
    scale=np.where(hi-lo>1e-6,hi-lo,1.)
    diffs=[]
    weights=[]
    for cases in train:
        for group in cases.values():
            diffs.extend(group)
            weights.extend([1/(len(train)*len(cases)*len(group))]*len(group))
    x=np.asarray(diffs)/scale
    weights=np.asarray(weights)
    # Center the L2 penalty at zero (K3) or the historical proportions (K3_prior).
    rate=1/(1+.25*(weights@(x*x).sum(1)))
    prior=np.array([.15,.57*.6,.57*.2,.57*.2,.28]) if anchored else np.zeros(len(scale))
    w=prior.copy()
    for _ in range(500):
        grad=w-prior-x.T@(weights*np.exp(-np.logaddexp(0,x@w)))
        w=np.maximum(0,w-rate*grad)
    if not w.any():
        raise ValueError('No ranking signal in training')
    return dict(weights=w.tolist(),scale=scale.tolist(),fields=FIELDS,prior=prior.tolist(),
                relative=(w/w.sum()).tolist(),sessions=len(train),triples=len(diffs))


def match(q, refs, artifact):
    if len(refs)!=3 or len({q.digest,*(r.digest for r in refs)})!=4:
        raise ValueError('Expected four different signals')
    x=np.stack([similarity(q,r) for r in refs])/artifact['scale']
    s=x@artifact['weights']
    pred=min(range(3),key=lambda i:(-s[i],refs[i].digest))
    return dict(index=pred, scores=s.tolist(), contributions=(x*artifact['weights']).tolist())
