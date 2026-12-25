"""Use the stock L2 selector on previously locked D/P/T reference banks."""
from j3_day_swap import get, refs, people, tasks, OUT, table, v, NAMES, MODELS, ROOT
from j3_day_retest import read

def main():
    days=sorted(refs,key=int)
    details=[]
    summary=[]
    all_old=read(OUT/'predictions.csv')
    for day in days[1:]:
        previous=days[:days.index(day)]
        qs=[r for r in tasks if r['day']==day and r['truth'] in people]
        for kind in ('cut','recorded'):
            banks={k:[get(d,refs[d][k],kind) for d in previous] for k in people}
            ids={get(d,refs[d][k],kind).quality.uid:d+'/'+refs[d][k] for d in previous for k in people}
            assert len(ids)==len(previous)*3
            state=v.enroll(banks)
            selected=state['body']['base']['body']['selected']
            gallery=' '.join(ids[selected[k]['trial_id']] for k in people)
            base=dict(test_day=day,mode=kind,prior_days=' '.join(previous),chosen=gallery)
            rows=[]
            for q in qs:
                sample=get(day,q['query'],kind)
                assert sample.quality.uid not in ids and sample.quality.uid==q['uid']
                result=v.predict(state,sample)
                row=dict(**base,query=q['query'],truth=NAMES[q['truth']],
                         **{m:NAMES[result['models'][m]['winner']] for m in MODELS})
                if len(previous)==1:
                    check,=[r for r in all_old if r['group']=='older_DPT' and r['mode']==kind
                            and r['query_id']==q['uid']]
                    assert all(check[m]==row[m] for m in MODELS)
                rows.append(row)
            details.extend(rows)
            summary.append(dict(**base,n=len(rows),**{m:sum(r[m]==r['truth'] for r in rows) for m in MODELS}))
    for kind in ('cut','recorded'):
        part=[r for r in details if r['mode']==kind]
        assert len(part)==12
        summary.append(dict(test_day='all',mode=kind,prior_days='',chosen='',n=len(part),
                            **{m:sum(r[m]==r['truth'] for r in part) for m in MODELS}))
    table(OUT/'auto.csv',summary)
    table(OUT/'auto_details.csv',details)
    for row in summary:print(row)

if __name__=='__main__':
    main()
