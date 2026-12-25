"""Repeat the archived splits from raw. Compare earlier D/P/T galleries without refitting."""
from collections import defaultdict
from functools import lru_cache
from itertools import combinations
from pathlib import Path
import zipfile
from j3_archive_replay import ROOT, RELEASE, read, sha, table, original, scan, s, v

OUT=ROOT/'runtime/j3_day_retest'
AUDIT=ROOT/'runtime/j3_archive_replay'
NAMES=dict(D="Dương",P="Phúc",T="Tài",L="Luân")
MODELS=v.MODELS


def main():
    OUT.mkdir(exist_ok=True)
    with zipfile.ZipFile(RELEASE) as archive:
        assert archive.testzip() is None
        for name in archive.namelist():
            assert archive.read(name)==(ROOT/'delivery'/name).read_bytes()
    raw=scan()
    index={r['uuid']:r for r in read(AUDIT/'inventory.csv')}
    assert raw.keys()==index.keys()
    for uid,r in raw.items():
        assert all(r[k]==index[uid][k] for k in ['raw_sha','name','time','sid','day'])
    codes={}
    for r in read(ROOT/'runtime/j3_wait_sweep/manifest.csv'):
        uid=r['uuid']
        assert index[uid]['raw_sha']==r['raw_sha']
        index[uid]['label']=NAMES[r['code'][0]]
        codes[uid]=r['code']

    @lru_cache(None)
    def load(uid):
        row=raw[uid]
        folder=ROOT/row['folder']
        t=s.load(folder)
        assert t.quality.uid==uid and t.quality.sha==row['raw_sha']
        return dict(cut=t,recorded=original(t,folder))

    @lru_cache(None)
    def enroll(refs,kind):
        samples={index[u]['label']:[load(u)[kind]] for u in refs}
        assert len(samples)==len(refs)>=2
        return v.enroll(samples)

    @lru_cache(None)
    def query(refs,q,kind):
        assert q not in refs and len({raw[u]['raw_sha'] for u in refs+(q,)})==len(refs)+1
        pred=v.predict(enroll(refs,kind),load(q)[kind])
        return {m:pred['models'][m]['winner'] for m in MODELS}

    results=[]
    def evaluate(group,refs,q,kind):
        days={index[u]['day'] for u in refs}
        assert len(days)==1 and index[q]['label'] in [index[u]['label'] for u in refs]
        refday=next(iter(days))
        day=index[q]['day']
        assert (refday<day if group=='older_DPT' else refday==day)
        pred=query(refs,q,kind)
        row=dict(group=group,ref_date=refday,test_date=day,mode=kind,
                 query=codes.get(q,raw[q]['name']),truth=index[q]['label'],**pred,
                 candidates=len(refs),wait_s=raw[q]['wait_s'],query_id=q,
                 reference_ids=' '.join(refs),ref_labels=' | '.join(index[u]['label'] for u in refs))
        results.append(row)
        return pred

    # Keep the exact earlier gallery and query IDs. Compare predictions only after inference.
    old=read(AUDIT/'predictions.csv')
    by_day=defaultdict(list)
    galleries={}
    for row in old:
        if row['kind']!='cut':continue
        uid=row['trial']
        group=row['group']
        refs=tuple(row['references'].split())
        if group=='previous17':
            d=row['day']
            assert index[uid]['label']==NAMES[row['truth']]
            if row['truth']!='L':by_day[d].append(uid)
            dpt=tuple(k for k in refs if codes[k][0] in 'DPT')
            assert [codes[k][0] for k in dpt]==list('DPT')
            assert galleries.setdefault(d,dpt)==dpt
        else:
            assert index[uid]['label']==row['truth']
        for kind in ('recorded','cut'):
            evaluate(group,refs,uid,kind)
    prior={(r['group'],r['kind'],r['trial']):r for r in old}
    assert len(prior)==len(results)
    for r in results:
        prev=prior[r['group'],r['mode'],r['query_id']]
        assert all(r[m]==(NAMES[prev[m]] if r['group']=='previous17' else prev[m]) for m in MODELS)
    print('Same-day checks',len(results)*len(MODELS),flush=True)
    days=sorted(galleries)
    for d in days[1:]:
        for q in by_day[d]:
            for kind in ('recorded','cut'):
                evaluate('local_DPT',galleries[d],q,kind)
    for a,b in combinations(days,2):
        for q in by_day[b]:
            for kind in ('recorded','cut'):
                evaluate('older_DPT',galleries[a],q,kind)
    table(OUT/'predictions.csv',results)
    grouped=defaultdict(list)
    for row in results:
        key=tuple(row[k] for k in ('group','ref_date','test_date','mode'))
        grouped[key].append(row)
    def summarize(rows):
        assert len({r['query_id'] for r in rows})==len(rows)
        return dict(n=len(rows),**{m:sum(r[m]==r['truth'] for r in rows) for m in MODELS})
    stats=[]
    for key,rows in sorted(grouped.items()):
        stats.append(dict(zip(('group','ref_date','test_date','mode'),key),**summarize(rows)))
    table(OUT/'daily.csv',stats)
    previous=dict(zip(days[1:],days[:-1]))
    totals=[]
    for g in ('Nov_session','Nov_day','Dec_calibration','previous17','local_DPT','older_DPT'):
        for kind in ('recorded','cut'):
            rows=[r for r in results if r['group']==g and r['mode']==kind and
                  (g!='older_DPT' or r['ref_date']==previous[r['test_date']])]
            totals.append(dict(group=g if g!='older_DPT' else 'nearest_DPT',mode=kind,**summarize(rows)))
    table(OUT/'totals.csv',totals)
    for r in totals:print(r,flush=True)
    assert all(sha(ROOT/r['folder']/'raw.csv')==r['raw_sha'] for r in raw.values())
    print('All original hashes intact. Unique trials loaded',load.cache_info().currsize)


if __name__=='__main__':
    main()
