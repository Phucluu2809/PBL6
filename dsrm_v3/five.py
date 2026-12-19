"""Offline comparison on the locked V3 splits. Run from repository root."""
from evaluate import external, predict_batch, TAGS
from run import HERE, ROOT, cohorts, folds, read, write, sha, e, np, assess, summary, accept, joblib, read_trial
import torch
from torch import nn
from torch.nn import functional as F
torch.set_num_threads(1)
out=HERE/'five'
out.mkdir(exist_ok=True)
def net():
    return nn.Sequential(nn.Conv1d(6,16,7,padding=3),nn.GroupNorm(4,16),nn.SiLU(),nn.AvgPool1d(4),
        nn.Conv1d(16,24,5,padding=2),nn.GroupNorm(4,24),nn.SiLU(),nn.AdaptiveAvgPool1d(4),nn.Flatten(),nn.Linear(96,16))
def tensor(x,mu,sd):
    return torch.tensor(np.clip((x-mu)/sd,-6,6).transpose(0,2,1),dtype=torch.float32)
def fit(x,y,days):
    torch.manual_seed(20261204)
    model=net()
    mu=x.mean((0,1))
    sd=x.std((0,1)).clip(1e-8)
    z=tensor(x,mu,sd)
    a,b=np.where(np.triu(days[:,None]!=days[None,:],1))
    pos=torch.tensor(y[a]==y[b])
    assert 0<pos.sum()<len(a)
    a,b=torch.tensor(a).long(),torch.tensor(b).long()
    opt=torch.optim.AdamW(model.parameters(),lr=.002,weight_decay=.01)
    for _ in range(24):
        emb=F.normalize(model(z))
        sim=(emb@emb.T)[a,b]
        loss=(1-sim[pos]).mean()+F.relu(sim[~pos]-.2).square().mean()
        opt.zero_grad()
        loss.backward()
        opt.step()
    with torch.no_grad():
        return dict(weights=model.state_dict(),mu=mu,sd=sd,y=y,ref=F.normalize(model(z)))
@torch.no_grad()
def score(m,x):
    model=net()
    model.load_state_dict(m['weights'])
    sims=(F.normalize(model.eval()(tensor(x,m['mu'],m['sd'])))@m['ref'].T).numpy()
    names=np.unique(m['y'])
    return names,np.stack([sims[:,m['y']==n].max(1) for n in names],1)
families={'RMS':['RMS'],'DTW':['DTW'],'KRR':['KRR'],'LR':['LR6','LRwarp','LRshape','LRwin','LRstrong','LRall'],'ENV':['env'],'Window':['window'],'CNN':['CNN']}
def group(n):
    return 'new' if n.endswith(('_env','_window')) else 'base'
def train():
    stats={}
    for tag,rows,sig in cohorts():
        folder=out/tag
        folder.mkdir(exist_ok=True)
        stats[tag]={}
        for g in ('base','new'):
            lock=read(HERE/tag/g/'lock.json')
            assert [r['sha256'] for r in rows]==[r['sha256'] for r in lock['train']]
            for n,v in lock['stats'].items():
                if n.split('_')[1] in sum(families.values(),[]):
                    assert sha(HERE/tag/g/(n+'.joblib'))==v['hash']
                    stats[tag][n]=v
        y=np.array([r['person'] for r in rows])
        d=np.array([r['day'] for r in rows])
        B,E,A=e.arrays(sig)
        for anchor,base in A.items():
            n=anchor+'_CNN'
            path=folder/(n+'.joblib')
            meta=folder/(n+'.json')
            if not meta.exists():
                x=E-base[:,None]
                rr=[]
                for i,j in folds(rows):
                    m=fit(x[i],y[i],d[i])
                    if j is None: joblib.dump(m,path,compress=3)
                    else: rr.extend(assess(*score(m,x[j]),[rows[k] for k in j]))
                assert len(set(r['uuid'] for r in rr))==len(rr)==len(rows)
                cut=sorted([r['other'] for r in rr],reverse=True)[int(.05*len(rr))]
                for r in rr:r['call']=accept(r,cut)
                write(meta,dict(cv=dict(**summary(rr),cut=cut,hash=sha(path)),records=rr))
            stats[tag][n]=read(meta)['cv']
            assert sha(path)==stats[tag][n]['hash']
            print(tag,n,stats[tag][n]['top'],flush=True)
    chosen={}
    for t,bank in stats.items():
        chosen[t]={}
        for family,methods in families.items():
            choices=[n for n in bank if n.split('_')[1] in methods]
            chosen[t][family]=min(choices,key=lambda n:(-bank[n]['top'],-bank[n]['macro'],n))
        print(t,chosen[t])
    write(out/'lock.json',dict(stats=stats,chosen=chosen))
if __name__=='__main__':train()

def test():
    lock=read(out/'lock.json')
    cases,paths,signals=external()
    for p in sorted((ROOT/'data/test').rglob('metadata.json')):
        uid=read(p)['trial_id']
        if uid.startswith(('f5484f4d-','c2ef97f2-')):
            sig,h=read_trial(p.parent)
            signals.append(sig)
            paths.append(p.parent)
            cases.append(dict(uuid=uid,person='Air',group='air',sha256=h))
    assert len(cases)==15
    _,E,A=e.arrays(signals)
    cache={}
    results={}
    old={(r['tag'],r['name']):r for r in read(HERE/'scores.json')['results']}
    for tag,bank in lock['stats'].items():
        rows=read(HERE/tag/'base/lock.json')['train']
        for field in ('uuid','sha256'):
            assert len(set(r[field] for r in rows+cases))==len(rows)+15
        results[tag]={}
        for n,cv in bank.items():
            cnn=n.endswith('_CNN')
            folder=out/tag if cnn else HERE/tag/group(n)
            path=folder/(n+'.joblib')
            assert sha(path)==cv['hash']
            m=joblib.load(path)
            if cnn:
                labels,S=score(m,E-A[n[:2]][:,None])
            else:
                labels,S=predict_batch(tag,group(n),n,m,signals,paths,cache)
            rr=assess(labels,S,cases)
            for r in rr:r['call']=accept(r,cv['cut'])
            stats=summary(rr[:13])
            assert stats['n']==7
            if not cnn:
                prev=old[tag,n]
                assert stats==prev['test'] and all((a['uuid'],a['candidate'],a['call'])==(b['uuid'],b['candidate'],b['call']) for a,b in zip(rr[:13],prev['records'],strict=True))
            stats['air']=sum(r['call']=='UNKNOWN' for r in rr[13:])
            results[tag][n]=dict(test=stats,records=rr)
            if n in lock['chosen'][tag].values() or cnn:
                print(tag,n,cv['top'],cv['n'],*[stats[k] for k in ('top','correct','wrong','outside','air')],','.join(r['candidate'] for r in rr if r['seen']))
    write(out/'results.json',dict(lock=sha(out/'lock.json'),cases=cases,results=results))
if __name__=='__main__':test()
