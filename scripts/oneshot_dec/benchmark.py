"""Run offline from repository root. No model selection on test data."""
from dataset import ROOT, groups, trio, unit, pairs, dtw, np, json, sys, itertools
import torch
from torch import nn
import torch.nn.functional as F

out=ROOT/'runtime/shape_dec'
sys.path.insert(0,str(ROOT/'runtime/pi_demo_review/BAN_GIAO_ROBONOSE_3_MODELS'))
from predict import TrialModel
torch.set_num_threads(1)
torch.use_deterministic_algorithms(True)
days=(4,18,19)

def norm(x):
    return x/max(np.linalg.norm(x),1e-10)

def signal(t,near=False):
    return np.median(t['Z' if near else 'X'][:,:5].reshape(24,5,5),axis=1)

def branches(t,near=False):
    x=signal(t,near)
    z=unit(x)
    shape=unit(x-x.mean(0))
    slope=unit(np.diff(x,axis=0))
    rel=np.corrcoef(x.T)[np.triu_indices(5,1)]
    return z,shape,slope,rel

def branch_scores(a,b):
    cos=lambda i:np.sum(a[i]*b[i])/5
    shape=(cos(0)+cos(1)+np.exp(-dtw(a[1],b[1]))*2-1)/3
    return np.array([shape,cos(2),1-np.mean(abs(a[3]-b[3]))])

def make_net():
    return nn.Sequential(nn.Conv1d(5,16,5,padding=2),nn.ReLU(),
        nn.Conv1d(16,16,3,padding=1),nn.ReLU(),nn.AvgPool1d(4),
        nn.Flatten(),nn.Linear(96,16))

def batch(rows):
    return torch.tensor(np.stack([unit(signal(t)).T for t in rows]),dtype=torch.float32)

def train(seed):
    torch.manual_seed(seed)
    rows=sum([groups[d] for d in (1,2,3)],[])
    idx={t['id']:i for i,t in enumerate(rows)}
    def indices(same):
        return torch.tensor([(idx[a['id']],idx[b['id']]) for a,b in pairs(rows,same)]).T
    pos,neg=indices(True),indices(False)
    net=make_net()
    opt=torch.optim.AdamW(net.parameters(),lr=.003)
    x=batch(rows)
    for _ in range(100):
        v=F.normalize(net(x))
        def dist(pair):return torch.linalg.vector_norm(v[pair[0]]-v[pair[1]],dim=1)
        loss=.5*(dist(pos).square().mean()+F.relu(1-dist(neg)).square().mean())
        opt.zero_grad()
        loss.backward()
        opt.step()
    net.eval()
    with torch.no_grad():
        v=F.normalize(net(x))
        print('train',seed,len(rows),pos.size(1),neg.size(1),float(dist(pos).mean()),float(dist(neg).mean()))
    torch.save(net.state_dict(),out/f'siamese_{seed}.pt')
    return net

def prototype(model,t):
    arrays,_=model.preprocessor.prepare((ROOT/t['path']).parent)
    pre=model.preprocessor
    source,gain,target=pre.alignment
    res=arrays['response']
    grid=np.arange(120)
    def encode(x):
        a=((x-source)*gain+target-pre.center)/pre.scale
        return model.encode_prepared(dict(arrays,model_input=a.astype('float32'))).numpy()
    base=model.encode_prepared(arrays).numpy()
    np.testing.assert_allclose(base,encode(res),atol=1e-6)
    pool=[base]
    for scale,speed,shift in itertools.product((.85,1.15),(.93,1.07),(-2,2)):
        x=np.array([np.interp((grid-shift)*speed,grid,c) for c in res])
        pool.append(encode(scale*x))
    return base,norm(np.mean(pool,axis=0))

def evaluate():
    out.mkdir(parents=True,exist_ok=True)
    snapshot=json.loads((ROOT/'scripts/oneshot_dec/pi_reference.json').read_text(encoding='utf8'))
    old=snapshot['predictions']
    assert snapshot['hashes']=={t['id']:t['sha'] for d in days for t in groups[d] if t['p'] in trio}
    v4=TrialModel('v4')
    print('V4',v4.fusion)
    nets=[train(s) for s in (7,17,27)]
    results={}
    for d in days:
        g=[t for t in groups[d] if t['p'] in trio]
        assert len({t['s'] for t in g})==1
        by={t['label']:t for t in g}
        vec={k:prototype(v4,t) for k,t in by.items()}
        print('dim',len(vec[g[0]['label']][0]))
        with torch.no_grad():
            embeds=[dict(zip(by,F.normalize(net(batch(g))).numpy())) for net in nets]
        features={n:{k:branches(t,n) for k,t in by.items()} for n in (False,True)}
        def compare(q,r):
            base,aug=[float(vec[q][0]@v) for v in vec[r]]
            branches_out,near=[branch_scores(f[q],f[r]) for f in features.values()]
            siam=[float(e[q]@e[r]) for e in embeds]
            return dict(V4=base,Proto=aug,Shape=branches_out[0],Slope=branches_out[1],
                Corr=branches_out[2],Multi=branches_out.mean(),Near=near.mean(),
                Siam7=siam[0],Siam17=siam[1],Siam27=siam[2],Siam=np.mean(siam),
                Fusion=(aug+branches_out.mean())/2)
        table={(q,r):compare(q,r) for q,r in itertools.permutations(by,2)}
        rec=results[d]={}
        for key,rows in old[str(d)].items():
            refs=key.split()
            assert [by[k]['p'] for k in refs]==trio
            assert {r['query'] for r in rows}==set(by)-set(refs)
            rec[key]=[]
            for row in rows:
                q=row['query']
                assert by[q]['p']==row['truth']
                scores={m:[float(table[q,r][m]) for r in refs] for m in table[q,refs[0]]}
                assert trio[np.argmax(scores['V4'])]==row['scores']['v4']['pred']
                assert all(np.isfinite(s).all() for s in scores.values())
                pred={m:trio[np.argmax(s)] for m,s in scores.items()}
                pred['Gallery']=row['scores']['Gallery']['pred']
                live=by[q]['time']>max(by[r]['time'] for r in refs)
                assert live==row['after_enrollment']
                rec[key].append(dict(query=q,truth=row['truth'],live=live,pred=pred,scores=scores))
        assert len(rec)==np.prod([sum(t['p']==p for t in g) for p in trio])
    (out/'architecture_results.json').write_text(json.dumps(results,ensure_ascii=False,indent=1),encoding='utf8')

if __name__=='__main__':
    evaluate()
