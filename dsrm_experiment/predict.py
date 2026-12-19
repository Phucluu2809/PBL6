"""Score a new finalized hardware trial with a trusted local model."""
from experiment import *
if __name__=='__main__':
    sys.stdout.reconfigure(encoding='utf8')
    lock=read(OUT/'lock.json')
    p=Path(sys.argv[1])
    name=sys.argv[2] if len(sys.argv)>2 else lock['order'][0]
    if name not in lock['models']:raise ValueError('Unknown model')
    f=OUT/(name+'.joblib')
    if sha(f)!=lock['models'][name]:raise ValueError('Model hash mismatch')
    m=joblib.load(f)
    sig,h=read_trial(p)
    uid=read(p/'metadata.json')['trial_id']
    if any(uid==r['uuid'] or h==r['sha256'] for r in lock['train']):raise ValueError('Training sample')
    _,e,a=arrays([sig])
    x=e-a[m['anchor']][:,None]
    labels,S=score(m,x,pair_features(x,m['x']))
    order=np.argsort(-S[0])
    i,j=order[:2]
    call=str(labels[i]) if S[0,i]>max(m['threshold'],S[0,j]) else 'UNKNOWN'
    print(json.dumps(dict(model=name,status='RESEARCH_ONLY',candidate=str(labels[i]),research_call=call,
        threshold=m['threshold'],scores={str(labels[k]):float(S[0,k]) for k in order}),ensure_ascii=False,indent=2))
