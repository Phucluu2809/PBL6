from evaluate import external
from run import HERE,ROOT,read,sha,write,joblib,np,e,DATA,environment
import sys
sys.path.insert(0,str(ROOT))
from scripts.benchmark_multisession_enrollment import matched_references
from types import SimpleNamespace
out=HERE/'improve'
def infer(path,model):
    m=np.load(model)
    _,E,A=e.arrays([e.read_trial(path)[0]])
    q=E-A['D3'][:,None]
    negative=-np.linalg.norm(e.channels(q,m['x'])/m['scale'],axis=2)[0]
    z=(negative-m['mu'])/m['sd']
    return sorted([(str(p),float(np.sort(z[m['y']==p])[-2:].mean())) for p in np.unique(m['y'])],key=lambda r:-r[1])
def replay():
    test=read(out/'test.json')
    cases,paths,sig=external()
    paths=paths[-7:]
    results={}
    orig=read(HERE/'classic_scores.json')
    for t,bank in test['results'].items():
        lock=read(HERE/t/'base/lock.json')
        rows=lock['train']
        p=HERE/t/'base/D3_RMS.joblib'
        assert sha(p)==lock['stats']['D3_RMS']['hash']
        m=joblib.load(p)
        x,y=m['x'],m['y']
        assert list(y)==[r['person'] for r in rows]
        d=np.array([r['day'] for r in rows])
        ref=-np.linalg.norm(e.channels(x,x)/m['scale'],axis=2)
        scores=np.where((y[:,None]!=y[None,:])&(d[:,None]!=d[None,:]),ref,np.nan)
        model=out/(t+'_D3_RMS_norm.npz')
        np.savez_compressed(model,x=x,y=y,scale=m['scale'],mu=np.nanmean(scores,axis=0),sd=np.maximum(np.nanstd(scores,axis=0),1e-6))
        assert [infer(p,model)[0][0] for p in paths]==bank['D3_RMS_norm']['pred']
        trials=[SimpleNamespace(id=r['uuid'],label=r['person'],session=r['session']) for r in rows]
        v=results[t]={}
        a=np.array([environment(DATA/r['source']) for r in rows])
        b=np.array([environment(p) for p in paths])
        v['environment']=[a.min(0).tolist(),a.max(0).tolist(),b.min(0).tolist(),b.max(0).tolist()]
        print(t,v['environment'])
        for count in (2,6):
            for seed in (11,29,47):
                ref=matched_references(trials,range(len(rows)),seed,count=count)
                if len(ref)<3 or any(c['person'] not in ref for c in cases[-7:]):
                    v[f'{count}_{seed}']=dict(eligible=sorted(ref))
                    continue
                for anchor in ('D1','D3','F2'):
                    base=joblib.load(HERE/t/'base'/(anchor+'_RMS.joblib'))
                    _,E,A=e.arrays(sig[-7:])
                    S=-np.linalg.norm(e.channels(E-A[anchor][:,None],base['x'])/base['scale'],axis=2)
                    for j in (0,1):
                        pred=[max(sorted(ref),key=lambda p:s[ref[p][j]].max()) for s in S]
                        v[f'{count}_{seed}_{anchor}_{j}']=dict(eligible=sorted(ref),pred=pred,top=sum(r['person']==a for r,a in zip(cases[-7:],pred)))
        print(t,[(k,r.get('top'),len(r['eligible'])) for k,r in v.items() if k!='environment'][:20])
    write(out/'enrollment.json',results)
if __name__=='__main__':
    if len(sys.argv)==1:replay()
    else:print(infer(sys.argv[1],out/'mix_D3_RMS_norm.npz'))
