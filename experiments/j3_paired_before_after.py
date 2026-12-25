"""Paired fixed-reference comparison. Run with web_model_python -B -X utf8."""
from collections import defaultdict
from functools import lru_cache
import sys
import numpy as np
from j3_day_retest import ROOT, OUT as PREV, MODELS, read, table, sha, s, v
sys.path.insert(0,str(ROOT))
from delivery.RoboNose_J3_55.j3 import session as native
from delivery.RoboNose_J3_55.j3.features import response as full_response

OUT=ROOT/'runtime/j3_paired_before_after'
MAIN=('Nov_day','Dec_calibration','previous17')
inventory={r['uuid']:r for r in read(ROOT/'runtime/j3_archive_replay/inventory.csv')}


@lru_cache(None)
def load(uid):
    src=inventory[uid]
    path=ROOT/src['folder']
    old=native.load(path)
    new=s.load(path)
    assert old.quality.sha==new.quality.sha==src['raw_sha']
    assert old.quality.uid==new.quality.uid==uid
    b,e=old.signals
    assert b.shape==(5,60) and e.shape==(5,120)
    np.testing.assert_array_equal(b[:,-40:],new.signals[0])
    raw=full_response(old.signals)
    rec=v.response((b[:,-40:],e))
    for k in ('anchor','y'):
        np.testing.assert_array_equal(raw[k],rec[k])
    recorded=v.encode(b[:,-40:],e,new.wait)
    cut=v.encode(*new.signals,new.wait)
    return old,new,recorded,cut


@lru_cache(None)
def matcher(refs,labels,n):
    models=native.PairwiseAdaptiveMatcher(native.calibration(n),mode='only_time')
    values=[]
    for uid,label in zip(refs,labels):
        trial=load(uid)[0]
        values.append(dict(person=label,sid=trial.quality.session,id=uid,sha=trial.quality.sha,
                           signals=trial.signals))
    return models.enroll(values,test_mode=True)


def pair(row,other):
    assert all(row[k]==other[k] for k in row if k not in ('mode',*MODELS))
    ids=tuple(row['reference_ids'].split())
    labels=tuple(row['ref_labels'].split(' | '))
    uid=row['query_id']
    assert len(labels)==len(ids)==len(set(ids)) and uid not in ids and row['truth'] in labels
    assert len({load(u)[0].signal_id for u in ids+(uid,)})==len(ids)+1
    for n in (55,120):
        pred=matcher(ids,labels,n).predict(load(uid)[0].signals)
        assert pred['pred']==row['J3_'+str(n)],(row,pred['pred'])
    result={}
    for cut,expected in enumerate([row,other]):
        pred=v.match([load(u)[cut+2] for u in ids],load(uid)[cut+2],labels,
                     [load(u)[cut].signal_id for u in ids])
        for model in MODELS:
            assert pred[model]['rule']!='hash'
            assert expected[model]==pred[model]['winner']
            result[model,cut]=pred[model]['winner']
    return result


def summarize(which,rows):
    output=[]
    for model in MODELS:
        part=[r for r in rows if r['model']==model]
        n=len(part)
        before=sum(r['before']==r['truth'] for r in part)
        after=sum(r['after']==r['truth'] for r in part)
        kept=sum(r['before']==r['truth']==r['after'] for r in part)
        output.append(dict(group=which,model=model,n=n,before=before,after=after,net=after-before,
                           kept=kept,lost=before-kept,gained=after-kept,wrong_both=n-before-after+kept,
                           before_pct=round(100*before/n,2),after_pct=round(100*after/n,2),
                           delta_pp=round(100*(after-before)/n,2)))
    return output


def main():
    OUT.mkdir(exist_ok=True)
    pairs=defaultdict(dict)
    for r in read(PREV/'predictions.csv'):
        key=(r['group'],r['ref_date'],r['test_date'],r['query_id'])
        assert r['mode'] not in pairs[key]
        pairs[key][r['mode']]=r
    details=[]
    used=set()
    for (g,d,day,q),items in pairs.items():
        a,b=items['recorded'],items['cut']
        if g in MAIN:
            assert q not in used
            used.add(q)
        predictions=pair(a,b)
        for m in MODELS:
            old,new=predictions[m,0],predictions[m,1]
            label=a['truth']
            change=('kept' if new==label else 'lost') if old==label else ('gained' if new==label else 'wrong_both')
            details.append(dict(group=g,ref_date=d,test_date=day,query=a['query'],truth=label,
                                model=m,before=old,after=new,change=change,wait_s=a['wait_s'],
                                query_id=q,reference_ids=a['reference_ids']))
    assert len(used)==95
    summary=[]
    for name,groups in [('all95',MAIN),('without_calibration77',('Nov_day','previous17')),
                        *[(g,(g,)) for g in (*MAIN,'Nov_session','local_DPT','older_DPT')]]:
        rows=[r for r in details if r['group'] in groups]
        summary.extend(summarize(name,rows))
    byday=[]
    for day in sorted({r['test_date'] for r in details if r['group'] in MAIN}):
        byday.extend(summarize(day,[r for r in details if r['group'] in MAIN and r['test_date']==day]))
    table(OUT/'models.csv',summary)
    table(OUT/'by_day.csv',byday)
    table(OUT/'paired_trials.csv',details)
    table(OUT/'changes_J3_120.csv',[r for r in details if r['group'] in MAIN and
                                   r['model']=='J3_120' and r['change'] in ('lost','gained')])
    print('Verified paired comparisons:',len(pairs),'distinct trials in main groups:',len(used),
          'source files:',load.cache_info().currsize)
    for r in summary[:6]:print(r)


if __name__=='__main__':
    main()
