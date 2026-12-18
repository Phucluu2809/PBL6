"""Prepare a stand-alone version of the November + December cohort."""
from hashlib import sha256
from pathlib import Path
from collections import Counter
import json, csv

ROOT = Path(__file__).resolve().parent
OLD = ROOT.parent
SOURCE = OLD.parent / 'data'
BUNDLE = ROOT / 'RoboNose_11_12_2026'
ENGINE = BUNDLE / 'classifier'
ENGINE.mkdir(parents=True,exist_ok=True)


def put(path, text):
    path.parent.mkdir(parents=True,exist_ok=True)
    path.write_bytes(text.encode('utf8') if isinstance(text,str) else text)


def load(path):
    return json.loads(path.read_text(encoding='utf-8-sig'))


def doc(obj):
    return json.dumps(obj, ensure_ascii=False, indent=2)+'\n'


def digest(data):
    return sha256(data).hexdigest()


def create_inventory():
    from RoboNose_11_12_2026.classifier.dataset import label, read_trial
    seen, hashes, included, excluded, duplicates = {}, {}, [], [], []
    for p in sorted(SOURCE.rglob("metadata.json")):
        m=load(p)
        uid=m.get("trial_id")
        if not uid: continue
        day=m["started_at"][:10]
        if not '2026-11-01'<=day<='2026-12-04':continue
        raw=(p.parent/'raw.csv').read_bytes()
        h=digest(raw)
        if uid in seen:
            if seen[uid]!=(m,h): raise ValueError(f'Conflicting copies for {uid}')
            duplicates.append(dict(uuid=uid,sha256=h))
            continue
        if h in hashes:raise ValueError(f'Duplicate raw {uid} {hashes[h]}')
        hashes[h]=uid
        seen[uid]=(m,h)
        name=(m.get("name") or "").strip().casefold()
        row=dict(uuid=uid,session=m['session_id'],day=day,time=m["started_at"],
                 sha256=h,metadata_sha256=digest(p.read_bytes()))
        if m['mode']!='HARDWARE' or m['status']!='COMPLETE':reason=m['status']
        elif m['export_finalized'] is not True:reason='not_finalized'
        elif name in ('','test'):reason='no_label'
        elif name.startswith(('khongkhi','kk')):reason='air'
        elif name.startswith('cf'):reason='coffee_only'
        else:
            person=label(name)
            read_trial(p.parent)
            with (p.parent/'raw.csv').open(encoding='utf-8-sig') as f:
                n=sum(x['phase']=='RECOVERY' for x in csv.DictReader(f))
            included.append(dict(row,person=person,split='test' if '_xacminh_' in name else 'dev',
                                 source=p.parent,recovery_rows=n,mixed_coffee='cf' in name))
            continue
        excluded.append(dict(row,reason=reason))
    included.sort(key=lambda i:i['time'])
    people=Counter(t['person'] for t in included)
    for name,n in people.items():
        if n>1:[t for t in included if t["person"]==name][-1]['split']='test'
    for i,t in enumerate(included,1):
        original=t['source']
        t['source']=f'{i:03d}'
        for file in ('raw.csv','metadata.json'):
            put(BUNDLE/'data'/t['source']/file,(original/file).read_bytes())
    put(ENGINE/'manifest.json',doc(dict(included=included,excluded=excluded,duplicates=duplicates)))
    print(len(seen),len(duplicates),Counter(t['reason'] for t in excluded))
    print(len(included),people,Counter(t["split"] for t in included),Counter(t["recovery_rows"] for t in included))
    print(Counter(t["day"][:7] for t in included),len(set(t['session'] for t in included)),sum(t['mixed_coffee'] for t in included))
    for name in sorted(people):
        rows=[i for i in included if i["person"]==name]
        print(name, len(rows),sum(t["day"][5:7]=='11' for t in rows),len(set(t['day'] for t in rows)),len(set(t['session'] for t in rows)),sum(t['split']=='test' for t in rows))


if __name__=='__main__':
    old=(OLD/'dataset.py').read_text(encoding='utf8')
    code=old[:old.index('DAYS =')]+old[old.index('ANALOG ='):old.index('def label')]
    code+=(ROOT/'labels.txt').read_text(encoding='utf8')+'\n\n'
    code+=old[old.index('def read_trial'):old.index('def manifest()')]
    code=code.replace('path, use_recovery=True','path').replace(', ("RECOVERY", 60)','').replace('        if phase == "RECOVERY" and not use_recovery:\n            continue\n','')
    code+=(ROOT/'inventory.txt').read_text(encoding='utf8')+'\n\n'
    code+=old[old.index('def dataset('):old.index('if __name__')]
    code=code.replace('    if doc != manifest():\n        raise ValueError("Input changed since inventory")','    validate(doc)')
    put(ENGINE/'dataset.py',code)
    create_inventory()
