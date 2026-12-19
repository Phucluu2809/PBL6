"""Predict using a trusted local model and one finalized trial."""
from evaluate import *
def predict(tag,name,path):
    selection=read(HERE/'selection.json')
    for g in GROUPS:
        folder=HERE/tag/g
        f=folder/'lock.json'
        if sha(f)!=selection['locks'][tag+'/'+g]:raise ValueError('Changed lock')
        doc=read(f)
        if name not in doc['stats']:continue
        cv=doc['stats'][name]
        sig,h=read_trial(path)
        uid=read(path/'metadata.json')['trial_id']
        if any(r['uuid']==uid or r['sha256']==h for r in doc['train']):raise ValueError('Training trial')
        if g=='recovery' and not view(path,sig)[1]:raise ValueError('Full valid recovery required')
        p=folder/(name+'.joblib')
        if sha(p)!=cv['hash']:raise ValueError('Model hash mismatch')
        labels,S,*gates=predict_batch(tag,g,name,joblib.load(p),[sig],[path],{})
        r=assess(labels,S,[dict(uuid=uid,person='__unlabelled__')],*gates)[0]
        return dict(status='RESEARCH_ONLY',model=name,training=tag,candidate=r['candidate'],call=accept(r,cv['cut']),
                    score=r['best'],threshold=cv['cut'],gate=r['gate'],scores=dict(zip(map(str,labels),map(float,S[0]))))
    raise ValueError('Unknown model')
if __name__=='__main__':
    sys.stdout.reconfigure(encoding='utf8')
    tag,name,path=sys.argv[1:]
    if tag not in TAGS:raise ValueError('Unknown cohort')
    print(json.dumps(predict(tag,name,Path(path)),ensure_ascii=False,indent=2))

