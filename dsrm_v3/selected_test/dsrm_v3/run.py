"""Offline study. No external trial is opened before the training lock is written."""
from pathlib import Path
import sys,importlib.util,json,hashlib,csv,collections
HERE=Path(__file__).resolve().parent
ROOT=HERE.parent
sys.path.insert(0,str(ROOT/'dsrm_experiment'))
import experiment as e
from experiment import np,joblib,read,sha,PKG,DATA,dataset,read_trial
def module(name,file):
    spec=importlib.util.spec_from_file_location(name,file)
    m=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m
delta=module('delta',PKG/'classifier/model.py')
level=module('level',PKG.parent/'RoboNose_10_OpenSet/classifier/model.py')
multi=PKG.parent/'RoboNose_Multi/classifier'
sys.path.insert(0,str(multi))
import model as mm,train as mt,temporal
# The multi training functions use the Delta loader's identical signal tuple.
def write(f,data):
    f.write_text(json.dumps(data,ensure_ascii=False,allow_nan=False,indent=1),encoding='utf8')
def environment(path):
    with (path/'raw.csv').open(encoding='utf-8-sig',newline='') as f:
        v=np.array([[float(r['temperature_c']),float(r['humidity_pct'])] for r in csv.DictReader(f) if r['phase']=='BASELINE'])
    assert v.shape==(60,2) and np.isfinite(v).all()
    return v.mean(0)
def cohorts():
    rows,sig=dataset('all')
    assert len(rows)==146 and max(r['day'] for r in rows)<='2026-12-04'
    names={r['person'] for r in rows if r['day'][5:7]=='12'}
    for tag,n in [('mix',146),('dec',41),('matched',126)]:
        idx=[i for i,r in enumerate(rows) if tag=='mix' or (tag=='dec' and r['day'][5:7]=='12') or (tag=='matched' and r['person'] in names)]
        assert len(idx)==n
        yield tag,[rows[i] for i in idx],[sig[i] for i in idx]
def folds(rows):
    d=np.array([r['day'] for r in rows])
    for v in np.unique(d):
        yield np.flatnonzero(d!=v),np.flatnonzero(d==v)
    yield np.arange(len(d)),None
def assess(names,s,rows,gate=None):
    rr=e.records(np.asarray(names),s,rows)
    for i,r in enumerate(rr):
        r['gate']=True if gate is None else bool(gate[i])
        r['tai']=r['candidate']=='Tài'
    return rr
def accept(r,cut):
    return r['candidate'] if r['gate'] and r['best']>max(cut,r['second']) else 'UNKNOWN'
def summary(rr):
    k=[r for r in rr if r['seen']]
    z=[r for r in rr if not r['seen']]
    return dict(n=len(k),top=sum(r['truth']==r['candidate'] for r in k),
        correct=sum(r['truth']==r['call'] for r in k),wrong=sum(r['call'] not in ('UNKNOWN',r['truth']) for r in k),
        reject=sum(r['call']=='UNKNOWN' for r in k),outside=sum(r['call']=='UNKNOWN' for r in z),
        tai=sum(r['tai'] for r in k),macro=float(np.mean([np.mean([r['candidate']==p for r in k if r['truth']==p]) for p in sorted(set(r['truth'] for r in k))])))
def features(key,sig):
    group,key=key.split('_',1)
    if group=='Delta':return np.array([delta.features(key,s) for s in sig])
    if group=='Level':return np.array([level.features(key,s[:2]) for s in sig])
    return np.array([(temporal.sequence if key=='TCN' else mm.extract)(s) for s in sig])
def other_score(name,m,x):
    group,key=name.split('_',1)
    if group=='Multi':
        return m['classes'],m['est'].predict_proba(mm.normalize(x,m)) if 'est' in m else mm.scores(m,x)
    mod=delta if group=='Delta' else level
    return m['classes'],np.array([[d[n] for n in m['classes']] for d in [dict(mod.rank(m,z)) for z in x]])
def train(group):
    for tag,rows,sig in cohorts():
        if len(sys.argv)>2 and tag!=sys.argv[2]:continue
        out=HERE/tag/group
        out.mkdir(parents=True,exist_ok=True)
        y=np.array([r['person'] for r in rows])
        days=np.array([r['day'] for r in rows])
        cv=collections.defaultdict(list)
        def store(name,m,j,pred=None):
            if j is None:
                joblib.dump(m,out/(name+'.joblib'),compress=3)
            else:
                names,s,*g=pred
                cv[name]+=assess(names,s,[rows[k] for k in j],*g)
        print(group,tag,len(rows),flush=True)
        if group=='legacy':
            for lib,keys in [('Level',level.CONFIGS),('Delta',delta.CONFIGS),('Multi',mm.KEYS)]:
                for key in keys:
                    name=lib+'_'+key
                    X=features(name,sig)
                    for i,j in folds(rows):
                        if lib=='Multi':m=mt.fit(key,X[i],[rows[k] for k in i])
                        else:m=(level if lib=='Level' else delta).fit(key,X[i],y[i])
                        store(name,m,j,None if j is None else other_score(name,m,X[j]))
                    print(name,end=' ',flush=True)
        else:
            B,E,A=e.arrays(sig)
            env=np.array([environment(DATA/r['source']) for r in rows])
            for anchor,a in A.items():
                X=E-a[:,None]
                F=e.pair_features(X,X)
                if group=='base':
                    for method in ['RMS','DTW','Maha','KRR','LR6','LRwarp','LRshape','LRwin','LRall','LRstrong']:
                        for i,j in folds(rows):
                            m=e.fit(method,X[i],B[i],E[i],F[np.ix_(i,i)],y[i],days[i])
                            store(anchor+'_'+method,m,j,None if j is None else e.score(m,X[j],F[np.ix_(j,i)]))
                else:
                    import variants
                    variants.run(anchor,X,B,E,F,y,days,env,list(folds(rows)),store)
                print(anchor,flush=True)
        stats={}
        for name,rr in cv.items():
            assert len(rr)==len(rows)==len(set(r['uuid'] for r in rr))
            cut=sorted([r['other'] for r in rr],reverse=True)[int(.05*len(rr))]
            for r in rr:r['call']=accept(r,cut)
            stats[name]=dict(**summary(rr),cut=cut,hash=sha(out/(name+'.joblib')))
        write(out/'cv.json',cv)
        write(out/'lock.json',dict(stats=stats,train=rows))
        print('done',tag,len(stats),flush=True)
if __name__=='__main__':train(sys.argv[1])

