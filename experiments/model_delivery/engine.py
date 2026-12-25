"""Inference only. Models are loaded on demand from the extracted directory."""
import csv
import json
import sys
from functools import cached_property, lru_cache
from pathlib import Path
import numpy as np
from quality import read_trial, match
from robonose_s3.signals import validity, CHANNELS

HOME=Path(__file__).resolve().parent
sys.path.insert(0,str(HOME/'encoder'))
catalog=json.loads((HOME/'catalog.json').read_text(encoding='utf8'))
KEYS=[(k,s) for k,_,_,s in CHANNELS if s in ('tgs2602','mq3_1','mq135_2','mq3_2','gas') or k=='humidity_pct']


@lru_cache(None)
def network(name):
    import torch
    torch.set_num_threads(1)
    if name.startswith('Siam'):
        from math_dec import make_net
        net=make_net()
        net.load_state_dict(torch.load(HOME/('siamese_'+name[4:]+'.pt'),map_location='cpu',weights_only=True))
        return net.eval()
    from predict import TrialModel
    return TrialModel(name)


class Trial:
    def __init__(self,path):
        self.path=Path(path)
        self.q=read_trial(path)
        self.meta=json.loads((self.path/'metadata.json').read_text(encoding='utf-8-sig'))

    @cached_property
    def phases(self):
        with (self.path/'raw.csv').open(encoding='utf-8-sig',newline='') as f:
            rows=list(csv.DictReader(f))
        def phase(name):
            group=[r for r in rows if r['phase']==name]
            if any(validity(r,k,s,True) is not True for r in group for k,s in KEYS):
                raise ValueError('Invalid channel in '+name)
            if any(r['air_path_commanded']!='SAMPLE' or float(r['pump_pwm_pct'])!=80 for r in group):
                raise ValueError('Unexpected sampling route or PWM')
            return np.array([[float(r[k]) for k,s in KEYS] for r in group],float).reshape(-1,6)
        return tuple(phase(x) for x in ['BASELINE','WAIT_EXPOSURE','EXPOSURE'])

    @cached_property
    def trace(self):
        def convert(x):
            y=x.copy()
            y[:,:4]*=1000
            y[:,4]=100*np.log(y[:,4])
            return y
        b,w,e=map(convert,self.phases)
        base=np.median(b[-30:],axis=0)
        pre=np.median(np.vstack([b,w])[-30:],axis=0)
        x=e-base
        sm=np.median(x.reshape(24,5,6),axis=1)
        c=sm-sm.mean(0)
        return dict(B=b,W=w,E=e,X=x,Z=e-pre,base=base,pre=pre,sm=sm,shape=c/np.maximum(np.linalg.norm(c,axis=0),1e-12))

    @cached_property
    def adaptive(self):
        from adaptive import describe
        return describe(*(self.trace[k] for k in ('B','W','E')))

    @cached_property
    def e_vectors(self):
        from adaptive import v4_vectors
        m=network('v4')
        return v4_vectors(m,self.prepared('v4')[0],self.adaptive)

    @lru_cache(None)
    def prepared(self,name):
        return network(name).preprocessor.prepare(self.path)

    @lru_cache(None)
    def embed(self,name):
        import torch
        if name=='v1':
            from handoff_core.core import prepare_trial
            m=network('v4')
            pre=m.preprocessor
            x,_=prepare_trial(self.path,baseline_warn=True,compatibility=pre.manifest['compatibility'])
            with torch.inference_mode():
                return m.cnn.encode(torch.tensor(((x-pre.center)/pre.scale)[None],dtype=torch.float32))[0]
        if name=='near':
            a,info=self.prepared('features36')
            if info['baseline_reference']!='median_30_seconds_before_exposure':
                return None
            with torch.inference_mode():
                return network('v3').cnn.encode(torch.from_numpy(a['model_input'][None]))[0]
        if name.startswith('Siam'):
            from math_dec import batch
            with torch.inference_mode():
                return torch.nn.functional.normalize(network(name)(batch([self.trace])))[0]
        return network(name).encode_prepared(self.prepared(name)[0])

    @cached_property
    def prototype(self):
        from math_dec import prototype
        return prototype(network('v4'),dict(path=self.path/'raw.csv'))[1]

    @cached_property
    def signature(self):
        from model import Encoder,MEMBERS
        from handoff_core.core import features
        b,w,e=self.phases
        return Encoder({k:network(k) for k in MEMBERS},features).encode(b.T,e.T,w[-30:].T)

    @cached_property
    def f2(self):
        from dsrm import Matcher,load_trial
        m=Matcher()
        return load_trial(self.path).response(m._model('F2')[0],m.scale)

    @cached_property
    def j3(self):
        b,_,e=self.phases
        return tuple((a*np.array([1000]*4+[1,1])).T for a in (b,e))

    @cached_property
    def pool(self):
        from classic import samples
        return samples(self.trace)

    @cached_property
    def f36(self):
        from responses import features
        def convert(x):
            y=x.copy()
            y[:,4]=np.log(y[:,4])
            return y
        b,_,e=self.phases
        return features('L3F36',(convert(b),convert(e),None))


def gallery(refs,q):
    from robonose_s3.handoff_bme import combine
    import torch
    cols={k:{str(i):network(k).score(q.embed(k),r.embed(k)) for i,r in enumerate(refs)}
          for k in ('v3','v4','features36')}
    features={}
    near={}
    for i,r in enumerate(refs):
        if q.embed('near') is not None and r.embed('near') is not None:
            features[str(i)]=(q.embed('features36')-r.embed('features36')).square().reshape(6,6).sum(-1).tolist()
            near[str(i)]=float(torch.dot(q.embed('near'),r.embed('near')).clamp(-1,1))
    out=combine(cols,[.15,.57,.28],features=features,cnn_scores=near)
    values={int(row['candidate_id']):row['final_score'] for row in out['ranking']}
    return [values[i] for i in range(3)],out['winner_id']


@lru_cache(512)
def pair(a,b,near):
    from math_dec import branch_scores,branches
    return branch_scores(branches(a.trace,near),branches(b.trace,near))


@lru_cache(256)
def j_model(mode,refs):
    from j3.pairwise_model import PairwiseAdaptiveMatcher
    cal=json.loads((HOME/('calibration6.json' if mode=='RH' else 'calibration5.json')).read_text())
    return PairwiseAdaptiveMatcher(cal,mode=mode).enroll([
        dict(sid=r.q.session,person=i,id=r.q.uid,sha=r.q.sha,signals=r.j3) for i,r in enumerate(refs)])


@lru_cache(256)
def klass(m,refs):
    from sklearn.preprocessing import StandardScaler
    from sklearn.svm import SVC
    from sklearn.linear_model import LogisticRegression
    from classic import template
    if m.startswith('Template'):
        x=np.stack([template(r.trace) for r in refs])
        return None,x,SVC(C=100,gamma=1).fit(x,range(3)) if m=='TemplateSVM' else None
    if m.startswith('SVM'):
        n=201 if m=='SVM_aug' else 1
        sc=StandardScaler().fit([r.pool[0] for r in refs])
        x=sc.transform(np.vstack([r.pool[:n] for r in refs]))
        return sc,x,SVC(C=10,gamma=1/36).fit(x,np.repeat(np.arange(3),n))
    sc=StandardScaler()
    x=sc.fit_transform([r.f36 for r in refs])
    return sc,x,LogisticRegression(C=1,max_iter=1000).fit(x,range(3)) if m=='LR36' else None


def score(m,refs,q):
    family=catalog[m]['family']
    winner='auto'
    if m=='Gallery':
        s,winner=gallery(refs,q)
    elif m in ('V1','V3','V4','features36'):
        key=m.lower()
        s=[float(q.embed(key)@r.embed(key)) if key=='v1' else network(key).score(q.embed(key),r.embed(key)) for r in refs]
    elif m=='F2':
        from dsrm import negative_rms
        s=[negative_rms(q.f2,r.f2) for r in refs]
    elif m.startswith('Siam'):
        names=['Siam7','Siam17','Siam27'] if m=='Siam' else [m]
        s=[np.mean([float(q.embed(n)@r.embed(n)) for n in names]) for r in refs]
    elif family=='K':
        from model import Matcher
        bank=[r.signature for r in refs]
        if m.startswith('K3'):
            from ranker import match as rank
            a=json.loads((HOME/('calibration_prior.json' if m=='K3_prior' else 'calibration.json')).read_text())
            out=rank(q.signature,bank,a)
            s,winner=out['scores'],out['index']
        else:
            from projection import K2
            out=(K2 if m.startswith('K2') else Matcher)(bank).match(q.signature)
            s,winner=out['scores'][m],out['pred'][m]
    elif family=='J':
        out=j_model(m,tuple(refs)).predict(q.j3)
        s,winner=out.get('scores',[0]*3),out['pred']
    elif family=='L':
        s=match([r.q for r in refs],q.q)[m]
    elif family=='Raw':
        from raw_math import scores
        s=-scores([r.trace for r in refs],q.trace)[catalog[m]['index']]
    elif family=='Classic':
        from classic import template
        sc,x,clf=klass(m,tuple(refs))
        z=template(q.trace) if m.startswith('Template') else sc.transform([q.pool[0] if m.startswith('SVM') else q.f36])[0]
        if clf is None:
            s=x@z if m=='TemplateCos' else -np.linalg.norm(x-z,axis=1)
        else:
            s=clf.decision_function([z])[0]
            winner=int(clf.predict([z])[0])
    elif m=='DTW':
        from raw_math import unit,dtw
        s=[-dtw(unit(q.trace['sm'][:,:5]),unit(r.trace['sm'][:,:5])) for r in refs]
    elif family=='Dec':
        if m in ('Proto','Fusion'):
            s=np.array([q.embed('v4').numpy()@r.prototype for r in refs])
            if m=='Fusion':
                s=(s+[pair(q,r,False).mean() for r in refs])/2
        else:
            a=np.stack([pair(q,r,m=='Near') for r in refs])
            s=a.mean(1) if m in ('Near','Multi') else a[:,['Shape','Slope','Corr'].index(m)]
    else:
        from adaptive import CenteredGallery,multi,encode_phases,CHANNELS
        if m in ('G','G_dot'):
            s=CenteredGallery([r.embed('v4').numpy() for r in refs]).score(q.embed('v4').numpy())[m]
        elif m.startswith('D'):
            omit=CHANNELS.index(m[5:]) if m.startswith('D_no_') else None
            s=[multi(q.adaptive,r.adaptive,m not in ('D_base','D_weight'),m not in ('D_base','D_drift'),omit) for r in refs]
        elif m.startswith('F'):
            a=encode_phases(q.adaptive)
            keys=a if m=='F' else [m]
            s=[np.mean([a[k]@encode_phases(r.adaptive)[k] for k in keys]) for r in refs]
        else:
            v=q.embed('v4').numpy() if m in ('Time','Amp') else q.e_vectors[m]
            s=[v@r.e_vectors[m] for r in refs]
    if not np.isfinite(s).all():
        raise ValueError('Non-finite scores')
    if winner=='auto':
        winner=int(np.argmax(s)) if np.sum(np.isclose(s,np.max(s),atol=1e-12,rtol=0))==1 else None
    return (int(winner) if winner is not None else None),[float(v) for v in s]
