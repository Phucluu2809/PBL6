"""Run fixed one-at-a-time reference replacements on 21/12, keeping Luân in place."""
from functools import lru_cache
from j3_day_retest import ROOT, OUT, read, table, s, v, MODELS, NAMES
from j3_archive_replay import original,sha

people='DPT'
paths={(r['day'],r['code']):r for r in read(ROOT/'runtime/j3_wait_sweep/manifest.csv')}
tasks=read(ROOT/'runtime/j3_wait_band/audit_17.csv')
refs={r['day']:dict(zip(people,r['references'].split()[:3])) for r in tasks}
cases=[r for r in tasks if r['day']=='21']
assert len(cases)==7

@lru_cache(None)
def get(day,code,kind):
    r=paths[day,code]
    path=ROOT/r['folder']
    assert sha(path/'raw.csv')==r['raw_sha']
    a=s.load(path)
    assert a.quality.uid==r['uuid']
    return a if kind=='cut' else original(a,path)

@lru_cache(None)
def enroll(labels,kind):
    return v.enroll({k[0]:[get(d,k,kind)] for d,k in labels})

def main():
    rows=[]
    summary=[]
    for day,changed in [('21','')]+[(day,change) for day in ('4','18','19') for change in ('D','P','T','DPT')]:
        for kind in ('cut','recorded'):
            details=[]
            for case in cases:
                gallery=tuple((day,refs[day][k[0]]) if k[0] in changed else ('21',k)
                              for k in case['references'].split())
                ans=v.predict(enroll(gallery,kind),get('21',case['query'],kind))
                details.append(dict(source_day=day,changed=changed or 'none',mode=kind,
                                    gallery=' '.join(d+'/'+k for d,k in gallery),query=case['query'],
                                    truth=NAMES[case['truth']],**{m:NAMES[ans['models'][m]['winner']] for m in MODELS}))
            rows.extend(details)
            summary.append(dict(source_day=day,changed=changed or 'none',mode=kind,n=len(details),
                                **{m:sum(r['truth']==r[m] for r in details) for m in MODELS}))
    table(OUT/'swap21.csv',summary)
    table(OUT/'swap21_details.csv',rows)
    for row in summary:
        if row['mode']=='cut':print(row,flush=True)

if __name__=='__main__':
    main()
