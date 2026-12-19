"""Read-only audit of December RoboNose trials. Run from the repository root."""
import json, sys, csv, itertools, hashlib
from collections import Counter, defaultdict
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))
from robonose_s3.signals import CHANNELS,validity
OUT=Path(__file__).resolve().parent
days=[1,2,3,4,18,19]
trio=['Dương','Phúc','Tài']
names=dict(Duong='Dương',Phuc='Phúc',Tai='Tài',Chau='Châu',Toan='Toàn',Tuan='Tuấn',Anh='Anh',Son='Sơn',Huy='Huy')
ch=['A0','A1','A2','A3','Gas','RH']
units=['mV']*4+['100 ln R','%RH']
keys=[(k,s) for k,_,_,s in CHANNELS if s in ['tgs2602','mq3_1','mq135_2','mq3_2','gas'] or k=='humidity_pct']
assert len(keys)==6 and keys[4][1]=='gas'
def read(p):return p.read_text(encoding='utf-8-sig')
med=lambda a:np.median(a,axis=0)
def unit(x):
    n=np.linalg.norm(x,axis=0)
    assert np.all(n>1e-12)
    return x/n
def corr(c):
    s=np.sqrt(c.diagonal())
    return c/np.outer(s,s)
def vec(r):
    assert all(validity(r,k,s,True) is True for k,s in keys)
    v=np.array([float(r[k]) for k,_ in keys]);v[:4]*=1000
    assert v[4]>0
    v[4]=100*np.log(v[4])
    return v
def conv(x):
    y=x.copy();y[...,4]=np.exp(y[...,4]/100)/1000
    return y
def vals(rr):
    assert all(r['air_path_commanded']=='SAMPLE' and float(r['pump_pwm_pct'])==80 and r['profile_id']=='s3_bringup_300_100_t2h2p4.v1' for r in rr)
    assert np.max(abs(np.diff([float(r['mono_s']) for r in rr])-1))<=.101
    return np.array([vec(r) for r in rr])
groups={d:[] for d in days}
excluded=[]; used=set(); hashes=set()
for d,folder in zip(days,['2026-12-01','2026-12-02','2026-12-03','2026-12-04','test','2026-12-29']):
    for p in (ROOT/'data'/folder).rglob('metadata.json'):
        m=json.loads(read(p));uid=m.get('trial_id')
        if not uid:continue
        name=m['name'] or ''
        if not m.get('export_finalized') or m['status']!='COMPLETE' or name.startswith(('kk_', 'sample5_', 'sample6_')) or '_cf_' in name:
            excluded.append([d,name,uid,m['status'],m.get('export_finalized')]);continue
        person=next(v for k,v in names.items() if name.startswith(k))
        assert m['started_at'][:10]==f'2026-12-{d:02}' and m['mode']=='HARDWARE'
        f=p.parent/'raw.csv';h=hashlib.sha256(f.read_bytes()).hexdigest()
        assert uid not in used and h not in hashes
        used.add(uid);hashes.add(h)
        rr=list(csv.DictReader(read(f).splitlines()))
        assert all(r['trial_id']==uid and r['session_id']==m['session_id'] for r in rr)
        b,w,e=([r for r in rr if r['phase']==phase] for phase in ('BASELINE','WAIT_EXPOSURE','EXPOSURE'))
        assert (len(b),len(e))==(60,120)
        B=vals(b);E=vals(e);P=vals((b+w)[-30:])
        W=vals(w) if d in (4,18,19) and person in trio else None
        base=med(B[-30:]); pre=med(P); x=E-base; z=E-pre
        sm=med(x.reshape(24,5,6).transpose(1,0,2))
        shape=unit(sm-sm.mean(0))
        edge=sum(r['context_straddled']=='True' for r in b+e)
        groups[d].append(dict(day=d,id=uid,name=name,p=person,s=m['session_id'],time=m['started_at'][11:19],sha=h,
            path=str(f.relative_to(ROOT)),B=B,E=E,W=W,base=base,pre=pre,X=x,Z=z,sm=sm,shape=shape,edge=edge,wait=len(w),
            late=med(x[-30:]),delta=med(x[-30:])-med(x[:30]),drift=med(B[-15:])-med(B[:15]),
            temp=np.median([float(r['temperature_c']) for r in b]),noise=B.std(0,ddof=1)))
    groups[d].sort(key=lambda t:t['time'])
    count=Counter()
    for t in groups[d]:
        count[t['p']]+=1;t['label']=t['p']+str(count[t['p']])
def pairs(rows,same=True):
    return [(a,b) for a,b in itertools.combinations(rows,2) if (a['p']==b['p'])==same and a['s']==b['s']]
def rho(a,b):return (a['shape']*b['shape']).sum(0)
def dtw(x,y):
    n=len(x);D=np.full((n+1,n+1),np.inf);D[0,0]=0
    for i in range(1,n+1):
        for j in range(max(1,i-2),min(n,i+2)+1):
            D[i,j]=np.square(x[i-1]-y[j-1]).mean()+min(D[i-1,j],D[i,j-1],D[i-1,j-1])
    return np.sqrt(D[-1,-1])

