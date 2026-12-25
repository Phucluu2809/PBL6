"""Frozen 6-model comparison on old hardware sessions. No hardware access."""
from collections import defaultdict, Counter
from itertools import product
from pathlib import Path
import json
import sys
import zipfile
import numpy as np
from build_j3_cut_replay import ROOT, read, cut, sha, table, save, RELEASE

OUT=ROOT/"runtime/j3_archive_replay"
PACK=ROOT/"delivery"/RELEASE.stem
sys.path.insert(0,str(PACK))
import variants as v
from j3 import session as s

LABELS=dict(aduong="Dương",duong="Dương",anhduong="Dương",tai="Tài",phuc="Phúc",
            phucluu="Phúc",son="Sơn",tan="Tân",tuan="Tuấn",toan="Toàn",chau="Châu",
            lam="Lâm",anh="Anh",quoc="Quốc",cuc="Cúc",huy="Huy")
KINDS=("recorded","cut")


def original(t,folder):
    # Keep the actual 120 EXPOSURE samples, last 40 BASELINE and first 40 WAIT.
    # The anchor is the same last 30 s of baseline as in native J3.
    rows=[r for r in read(folder/'raw.csv') if r['phase']=='EXPOSURE']
    assert len(rows)==120
    if not all(r['trial_id']==t.quality.uid and r['boot_id']==t.boot and
               float(r['pump_pwm_pct'])==80 and r['air_path_commanded']=='SAMPLE'
               and r['profile_id']==s.CONFIG['profile']
               and all(s.validity(r,k,sensor,True) is True for k,sensor in s.KEYS)
               and all(abs(int(r[sensor+'_adc_count']))<32767 for k,sensor in s.KEYS[:4]) for r in rows):
        raise ValueError('invalid recorded exposure')
    if (any(abs(float(b['mono_s'])-float(a['mono_s'])-1)>.101 or int(a['seq'])+1!=int(b['seq'])
            for a,b in zip(rows,rows[1:]))):
        raise ValueError('non-contiguous recorded exposure')
    e=np.array([[float(r[k]) for k,_ in s.KEYS] for r in rows])
    e[:,:4]*=1000
    q=s.from_arrays(t.signals[0].T,e,t.quality.session,t.quality.uid,t.quality.sha,t.boot,t.start,t.end)
    q.wait=t.wait
    return q


def scan():
    sources={}
    copies=0
    for path in sorted((ROOT/'data').rglob('metadata.json')):
        m=json.loads(path.read_bytes())
        if m.get('mode')!='HARDWARE' or m.get('status')!='COMPLETE' or not m.get('trial_id'):
            continue
        uid=m['trial_id']
        h=sha(path.with_name('raw.csv'))
        if uid in sources:
            found=sources[uid]
            assert found['raw_sha']==h and found['name']==(m.get('name') or '')
            copies+=1
            continue
        phases=[p for p in m['intervals'] if p['phase']=='WAIT_EXPOSURE']
        assert len(phases)==1
        start=phases[0]['start_mono_s']
        sources[uid]=dict(uuid=uid,folder=str(path.parent.relative_to(ROOT)),raw_sha=h,
                          name=m.get('name') or '',sid=m['session_id'],time=m['started_at'],
                          day=m['started_at'][:10],wait_mono_s=start,
                          wait_s=round(phases[0]['end_mono_s']-start,3))
    assert len({r['raw_sha'] for r in sources.values()})==len(sources)
    print('unique complete, copies',len(sources),copies)
    return sources


def score(group,episode,refs,queries,store):
    assert len(refs)>=2 and not set(refs.values()).intersection(queries)
    for kind in KINDS:
        rec=v.enroll({name:[bank[uid][kind]] for name,uid in refs.items()})
        for uid in queries:
            t=bank[uid][kind]
            result=v.predict(rec,t)
            row=source[uid]
            assert row['label'] in refs
            store.append(dict(group=group,episode=episode,kind=kind,day=row['day'],
                trial=uid,truth=row['label'],name=row['name'],wait_s=row['wait_s'],
                candidates=len(refs),references=' '.join(refs.values()),Q=result['Q'],
                **{m:result['models'][m]['winner'] for m in v.MODELS}))


def episodes(subset,key,group,results):
    groups=defaultdict(list)
    for r in subset:
        groups[r[key]].append(r)
    for k,rows in groups.items():
        refs={}
        for row in sorted(rows,key=lambda r:r['time']):
            refs.setdefault(row['label'],row['uuid'])
        queries=[r['uuid'] for r in rows if r['uuid'] not in refs.values()]
        if len(refs)<2 or not queries:
            continue
        score(group,k,refs,queries,results)


def rotate(subset):
    # Evaluate every possible single reference per person. Average within
    # each query first so sessions with more galleries do not dominate.
    groups=defaultdict(lambda:defaultdict(list))
    for row in subset:
        groups[row['sid']][row['label']].append(row['uuid'])
    features={uid:{kind:v.encode(*t.signals,t.wait) for kind,t in bank[uid].items()}
              for g in groups.values() if len(g)>1 for ids in g.values() for uid in ids}
    rows=[]
    for sid,g in groups.items():
        if len(g)<2:continue
        for person,ids in g.items():
            if len(ids)<2:continue
            for q in ids:
                for kind in KINDS:
                    hits=Counter()
                    n=0
                    for refs in product(*g.values()):
                        if q in refs:continue
                        n+=1
                        pred=v.match([features[r][kind] for r in refs],features[q][kind],list(g),
                                     [bank[r][kind].signal_id for r in refs])
                        for m in v.MODELS:
                            assert pred[m]['rule']!='hash'
                            hits[m]+=int(pred[m]['winner']==person)
                    rows.append(dict(day=source[q]['day'],sid=sid,query=q,truth=person,kind=kind,
                                     galleries=n,**{m:hits[m]/n for m in v.MODELS}))
    table(OUT/'rotate.csv',rows)
    for kind in KINDS:
        part=[r for r in rows if r['kind']==kind]
        print('rotation',kind,len(part),sum(r['galleries'] for r in part),
              {m:round(100*np.mean([r[m] for r in part]),2) for m in v.MODELS},flush=True)


def main():
    global source,bank
    OUT.mkdir(exist_ok=True)
    with zipfile.ZipFile(RELEASE) as z:
        assert z.testzip() is None
        for f in z.namelist():
            assert (ROOT/'delivery'/f).read_bytes()==z.read(f)
    source=scan()
    bank={}
    old_manifest=read(ROOT/'runtime/j3_wait_sweep/manifest.csv')
    known={(r['day'],r['code']):r['uuid'] for r in old_manifest}
    for uid,r in source.items():
        name=r['name'].casefold()
        label=LABELS.get(name.split('_')[0])
        reason=''
        if uid in known.values():
            reason='previous_set'
        elif r['day']>'2026-12-03':
            reason='outside_older_period'
        elif 'cf' in name or not label:
            reason='coffee_blank_or_unknown'
        r.update(label=label,status=reason)
        if reason and reason!='previous_set':continue
        folder=ROOT/r['folder']
        try:
            t=s.load(folder)
            a=original(t,folder)
        except ValueError as ex:
            if reason=='previous_set':raise
            r['status']='incompatible: '+str(ex)
            continue
        if not reason:
            dest=OUT/'cuts'/r['day']/uid
            cut(dict(r,code=uid),dest)
            sliced=s.load(dest)
            assert sliced.signal_id==t.signal_id
            np.testing.assert_array_equal(t.wait,sliced.wait)
            t=sliced
            r['status']='eligible'
        bank[uid]=dict(recorded=a,cut=t)
    print('status',Counter(r['status'] for r in source.values()),flush=True)
    table(OUT/'inventory.csv',list(source.values()))
    nov=[r for r in source.values() if r['status']=='eligible' and r['day'].startswith('2026-11')]
    dev=[r for r in source.values() if r['status']=='eligible' and r['day'].startswith('2026-12')]
    results=[]
    episodes(nov,'sid','Nov_session',results)
    episodes(nov,'day','Nov_day',results)
    episodes(dev,'sid','Dec_calibration',results)
    history=read(ROOT/'runtime/j3_wait_band/audit_17.csv')
    for p in history:
        uid=p['uid']
        assert known[p['day'],p['query']]==uid
        source[uid]['label']=p['truth']
        refs={k[0]:known[p['day'],k] for k in p['references'].split()}
        score('previous17',p['day']+'_'+p['references'],refs,[uid],results)
        assert results[-2]['J3_55']==p['original'] and results[-1]['J3_55']==p['both_short']
    table(OUT/'predictions.csv',results)
    summary=[]
    for g in dict.fromkeys(r['group'] for r in results):
        for kind in KINDS:
            part=[r for r in results if r['kind']==kind and r['group']==g]
            assert len({r['trial'] for r in part})==len(part)
            summary.append(dict(group=g,kind=kind,sessions=len(set(r['episode'] for r in part)),
                           queries=len(part),**{m:sum(r[m]==r['truth'] for r in part) for m in v.MODELS}))
            print(summary[-1],flush=True)
    table(OUT/'summary.csv',summary)
    rotate(nov)
    assert all(sha(ROOT/r['folder']/'raw.csv')==r['raw_sha'] for r in source.values())
    print('Source hashes intact.')


if __name__=='__main__':
    main()
