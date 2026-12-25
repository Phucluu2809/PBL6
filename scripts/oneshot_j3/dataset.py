from collections import Counter, defaultdict
import csv
from datetime import datetime, timedelta
import numpy as np
from robonose_s3.signals import CHANNELS as SCHEMA, validity
from .config import ROOT, DAYS, CONFIG, PEOPLE, read, sha, CHANNELS

NAMES = dict(Duong='Dương',Phuc='Phúc',Tai='Tài',Chau='Châu',Toan='Toàn',
             Tuan='Tuấn',Anh='Anh',Son='Sơn',Huy='Huy')
KEYS = [(k,s) for k,_,_,s in SCHEMA if s in ['tgs2602','mq3_1','mq135_2','mq3_2','gas']
        or k=='humidity_pct']
assert [s for _,s in KEYS]==['tgs2602','mq3_1','mq135_2','mq3_2','gas','environment']


def grid(rows,n):
    t=np.array([float(r['mono_s']) for r in rows])
    if len(t)!=n or not np.all(np.abs(np.diff(t)-1)<=.101):
        raise ValueError('invalid phase length / timestamps')


def matrix(rows):
    def value(r,k,s):
        if validity(r,k,s,True) is not True:
            return np.nan
        if s in ('tgs2602','mq3_1','mq135_2','mq3_2'):
            if abs(int(r[s+'_adc_count']))>=32767:
                return np.nan
            return 1000*float(r[k])
        v=float(r[k])
        return np.nan if s=='gas' and v<=0 else v
    return np.array([[value(r,k,s) for r in rows] for k,s in KEYS],float)


def inventory():
    trials=[]
    events={}
    for p in sorted((ROOT/'data').rglob('metadata.json')):
        m=read(p)
        if not m.get('trial_id'):
            continue
        start=datetime.fromisoformat(m['started_at'])
        if start.strftime('%Y-%m')!='2026-12':
            continue
        assert start.tzinfo
        uid,sid,name=m['trial_id'],m['session_id'],m.get('name') or ''
        person=next((v for k,v in NAMES.items() if name.startswith(k)),None)
        day=start.day
        role='excluded'
        reason=''
        if m['mode']!='HARDWARE' or not m.get('export_finalized') or m['status']!='COMPLETE':
            reason='status/mode/export'
        elif '_cf_' in name or not person:
            reason='coffee' if '_cf_' in name else 'blank/other'
        elif day in CONFIG['dev']:
            role='dev'
        elif sid.startswith(DAYS.get(day,'---')) and person in PEOPLE:
            role='test'
        else:
            reason='outside locked sessions'
        raw=p.with_name('raw.csv')
        buf=raw.read_bytes() if raw.exists() else b''
        rows=list(csv.DictReader(buf.decode('utf-8-sig').splitlines()))
        sm=p.with_name('summary.json')
        summary=read(sm) if sm.exists() else {}
        ep=next((f/'events.jsonl' for f in (p.parent,p.parent.parent) if (f/'events.jsonl').exists()),None)
        if ep and ep not in events:
            import json
            events[ep]=Counter(json.loads(x).get('trial_id') for x in ep.read_text(encoding='utf-8-sig').splitlines() if x.strip())
        phase=defaultdict(list)
        for r in rows:
            phase[r['phase']].append(r)
        finish=m.get('finished_mono_s')
        end=(start+timedelta(seconds=finish-m['started_mono_s'])).isoformat() if finish is not None else None
        t=dict(id=uid,sid=sid,person=person,name=name,day=day,start=start.isoformat(),end=end,
               index=m.get('index'),role=role,reason=reason,status=m['status'],mode=m['mode'],
               path=raw.relative_to(ROOT).as_posix(),sha=sha(buf) if buf else None,
               metadata_sha=sha(p.read_bytes()),counts={k:len(v) for k,v in phase.items()},
               profile=sorted({r['profile_id'] for r in rows}),pwm=sorted({r['pump_pwm_pct'] for r in rows}),
               routes={k:sorted({r['air_path_commanded'] for r in v}) for k,v in phase.items()},
               quality=summary.get('quality'),reasons=summary.get('quality_reasons'),
               events=events[ep][uid] if ep else None,flags=sorted({r['quality_flags'] for r in rows if r['quality_flags']}),
               edge=sum(r['context_straddled']=='True' for r in rows if r['phase'] in ('BASELINE','EXPOSURE')))
        trials.append(t)
        if role=='excluded':
            continue
        assert all(r['trial_id']==uid and r['session_id']==sid for r in rows)
        b,e=phase['BASELINE'],phase['EXPOSURE']
        grid(b,60)
        grid(e,120)
        if not all(r['profile_id']==CONFIG['profile'] and float(r['pump_pwm_pct'])==80
                   and r['air_path_commanded']=='SAMPLE' for r in b+e):
            raise ValueError('hardware protocol mismatch')
        t['signals']=matrix(b),matrix(e)
        t['diag']=[matrix(phase[k]) for k in ('WAIT_EXPOSURE','RECOVERY')]
        t['temp']=float(np.median([float(r['temperature_c']) for r in b]))
        t['flat']=[CHANNELS[i] for i,x in enumerate(t['signals'][1]) if np.ptp(x)==0]
        t['invalid']=[CHANNELS[i] for i,x in enumerate(np.hstack(t['signals'])) if not np.isfinite(x).all()]
        t['adc_limit']=sum(abs(int(r[s+'_adc_count']))>=32767 for r in b+e for _,s in KEYS[:4])
    trials.sort(key=lambda t:datetime.fromisoformat(t['start']))
    count=Counter()
    previous={}
    for t in trials:
        prev=previous.get(t['sid'])
        t['previous']=prev['name'] if prev else None
        t['gap']=(datetime.fromisoformat(t['start'])-datetime.fromisoformat(prev['end'])).total_seconds() if prev and prev['end'] else None
        previous[t['sid']]=t
        if t['role']!='excluded':
            count[t['sid'],t['person']]+=1
            t['label']=t['person']+str(count[t['sid'],t['person']])
    unique(trials)
    return trials


def unique(trials):
    for key in ('id','sha'):
        values=[t[key] for t in trials if t[key]]
        if len(set(values))!=len(values):
            raise ValueError('duplicate '+key)
