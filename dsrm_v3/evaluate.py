from original import *
import variants
TAGS=['mix','dec','matched']
GROUPS=['new','base','legacy','orig','recovery']
def freeze():
    locks={};leaders={}
    for tag in TAGS:
        options=[]
        for g in GROUPS:
            path=HERE/tag/g/'lock.json'
            locks[tag+'/'+g]=sha(path)
            d=read(path)
            if g!='recovery':
                for n,r in d['stats'].items():
                    options.append((-r['correct'],r['wrong'],-r['macro'],-r['top'],n))
        leaders[tag]=sorted(options)[0][-1]
    write(HERE/'selection.json',dict(locks=locks,leaders=leaders))
    print(leaders,flush=True)
def external():
    paths={read(p)['trial_id']:p.parent for base in [ROOT/'data/test',PKG/'TEST_3_NGUOI'] for p in base.rglob('metadata.json') if 'trial_id' in read(p)}
    cases=[dict(uuid=r['uuid'],sha256=r['sha256'],person=r['truth'],group=r['group'],time=r['started_at']) for r in read(PKG/'classifier/results/external.json')['rows'] if r['group'] in ('known','outside')]
    cases.sort(key=lambda r:r['time'])
    assert len(cases)==13 and sum(r['group']=='known' and r['time'].startswith('2026-12-18') for r in cases)==7
    paths=[paths[r['uuid']] for r in cases]
    sig=[]
    for p,c in zip(paths,cases):
        s,h=read_trial(p)
        assert h==c['sha256']
        sig.append(s)
    return cases,paths,sig
def predict_batch(tag,g,n,m,signals,paths,cache):
    if g=='legacy':return other_score(n,m,features(n,signals))
    if g in ('orig','recovery'):return score_old(m,[view(p,s)[0] for p,s in zip(paths,signals)])
    a=n.split('_')[0]
    if a not in cache:
        _,E,A=e.arrays(signals)
        cache[a]=E-A[a][:,None]
    X=cache[a]
    if (tag,a) not in cache:
        bm=joblib.load(HERE/tag/'base'/(a+'_RMS.joblib'))
        cache[tag,a]=e.pair_features(X,bm['x'])
    F=cache[tag,a]
    if g=='base':return e.score(m,X,F)
    if 'env' not in cache:cache['env']=np.array([environment(p) for p in paths])
    return variants.predict(m,X,F,cache['env'])
def evaluate():
    lock=read(HERE/'selection.json')
    cases,paths,sig=external()
    eligible=[i for i,p in enumerate(paths) if view(p,sig[i])[1]]
    print('recovery',eligible,flush=True)
    results=[];cache={}
    for key,h in lock['locks'].items():
        tag,g=key.split('/')
        folder=HERE/tag/g
        assert sha(folder/'lock.json')==h
        doc=read(folder/'lock.json');train=doc['train']
        for field in ['uuid','sha256']:assert len({r[field] for r in train+cases})==len(train)+len(cases)
        idx=eligible if g=='recovery' else list(range(13))
        rr=[cases[i] for i in idx]
        people={r['person'] for r in train}
        assert all((r['person'] in people)==(r['group']=='known') for r in rr)
        for n,cv in doc['stats'].items():
            p=folder/(n+'.joblib')
            assert sha(p)==cv['hash']
            m=joblib.load(p)
            labels,S,*gate=predict_batch(tag,g,n,m,[sig[i] for i in idx],[paths[i] for i in idx],cache)
            records=assess(labels,S,rr,*gate)
            for r in records:r['call']=accept(r,cv['cut'])
            results.append(dict(tag=tag,group=g,name=n,train=len(train),people=len(people),nov=sum(r['day'][5:7]=='11' for r in train),cv=cv,test=summary(records),outsiders=sum(not r['seen'] for r in records),records=records))
        print(key,len(results),flush=True)
    write(HERE/'scores.json',dict(lock=sha(HERE/'selection.json'),cases=cases,results=results))
if __name__=='__main__':
    {'freeze':freeze,'test':evaluate}[sys.argv[1]]()

