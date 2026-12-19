from evaluate import *
from evaluate import external
cases,paths,sig=external()
cases,paths,sig=cases[-7:],paths[-7:],sig[-7:]
result={}
for p in sorted((ROOT/'person_classifier_dec01_04').rglob('models/*.json')):
    m=read(p)
    if 'train_uuid' not in m: continue
    assert not any(r['uuid'] in m['train_uuid'] or r['sha256'] in m['train_sha256'] for r in cases)
    if sha(p) in result:
        result[sha(p)]['files'].append(p.relative_to(ROOT).as_posix())
        continue
    if 'RoboNose_Multi' in str(p):
        names,S=other_score('Multi_'+m['key'],m,features('Multi_'+m['key'],sig))
    elif 'RoboNose_Delta' in str(p) or 'M15E' in p.name or 'M25_full' in p.name or len(m['classes'])!=9:
        n=('Delta_' if 'RoboNose_Delta' in str(p) else 'Level_')+m['config']['key']
        names,S=other_score(n,m,features(n,sig))
    else:
        names,S=score_old(m,[view(path,x)[0] for path,x in zip(paths,sig)])
    pred=[names[i] for i in np.argmax(S,axis=1)]
    result[sha(p)]=dict(files=[p.relative_to(ROOT).as_posix()],people=len(names),samples=len(m['train_uuid']),pred=pred,top=sum(x==r['person'] for x,r in zip(pred,cases,strict=True)))
print(len(result),sum(len(x['files']) for x in result.values()),collections.Counter((x['people'],x['top']) for x in result.values()))
write(HERE/'archive_json.json',result)

