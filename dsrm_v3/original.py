from run import *
old=module("old",PKG.parents[1]/'model.py')
loader=module("early",PKG.parents[1]/'dataset.py')
def view(path,s):
    b,t,_=s
    avg=t.reshape(8,15,6).mean(1)
    # Avoid constructing recovery-dependent blocks on incomplete trials.
    try:return old.blocks(loader.read_trial(path)[0]),True
    except ValueError:
        base=np.median(b[-30:],0)
        return dict(level=avg,shape=avg-avg[:1],delta=avg-base,response=avg-b[-30:].mean(0),
            early=avg-np.median(b[:30],0),slope=np.stack([np.linspace(-1,1,30)@p/5.345 for p in t.reshape(4,30,6)])),False
def score_old(m,views):
    names=m['classes']
    return names,np.array([[v[n] for n in names] for v in (dict(old.rank(m,x)) for x in views)])
if __name__=='__main__':
    for tag,rows,sig in cohorts():
        v=[view(DATA/r['source'],s) for r,s in zip(rows,sig)]
        for group in ['orig','recovery']:
            out=HERE/tag/group
            out.mkdir(exist_ok=True,parents=True)
            idx=[i for i,(_,ok) in enumerate(v) if ok or group=='orig']
            items=[rows[i] for i in idx]
            views=[v[i][0] for i in idx]
            cv={};stats={}
            for cfg in old.candidates()+old.followups():
                needs=any(p[0] in ('rise','cycle','contrast') for p in cfg['parts'])
                if needs!=(group=='recovery'):continue
                name='Old_'+cfg['key']
                rr=[]
                for i,j in folds(items):
                    m=old.fit(cfg,[views[k] for k in i],[items[k]['person'] for k in i])
                    if j is None:joblib.dump(m,out/(name+'.joblib'),compress=3)
                    else:rr+=assess(*score_old(m,[views[k] for k in j]),[items[k] for k in j])
                cut=sorted([r['other'] for r in rr],reverse=True)[int(.05*len(rr))]
                for r in rr:r['call']=accept(r,cut)
                stats[name]=dict(**summary(rr),cut=cut,hash=sha(out/(name+'.joblib')))
                cv[name]=rr
            write(out/'cv.json',cv)
            write(out/'lock.json',dict(stats=stats,train=items))
            print(tag,group,len(items),len(stats),flush=True)

