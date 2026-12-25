"""Build independent 200-row excerpts and test the unchanged ZIP on disk."""
import csv
import hashlib
import json
from pathlib import Path
import shutil
import zipfile
from collections import Counter
from replay_cut_j3 import run,show

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'runtime/j3_cut_replay'
RELEASE=ROOT/'delivery/J3_40-40-120_ranked.zip'


def read(path):
    with path.open(encoding='utf-8-sig',newline='') as f:
        return list(csv.DictReader(f,strict=True))


def table(path,rows):
    with path.open('w',encoding='utf-8-sig',newline='') as f:
        writer=csv.DictWriter(f,fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def save(path,data):
    path.write_text(json.dumps(data,ensure_ascii=False,indent=2,allow_nan=False),encoding='utf8')


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def cut(item,folder):
    src=ROOT/item['folder']
    raw=src/'raw.csv'
    assert sha(raw)==item['raw_sha']
    m=json.loads((src/'metadata.json').read_bytes())
    assert m['trial_id']==item['uuid'] and m['status']=='COMPLETE' and m['export_finalized']
    wait,=[p for p in m['intervals'] if p['phase']=='WAIT_EXPOSURE']
    zero=round(1000*float(wait['start_mono_s']))
    assert zero==round(1000*float(item['wait_mono_s']))
    rows=read(raw)
    keep=[]
    times=[]
    for row in rows:
        ms=round(1000*float(row['mono_s']))-zero
        if -40000<=ms<160000:
            assert row['phase'] in (('BASELINE',) if ms<0 else ('WAIT_EXPOSURE','EXPOSURE'))
            phase='BASELINE' if ms<0 else 'WAIT_EXPOSURE' if ms<40000 else 'EXPOSURE'
            keep.append(dict(row,replay_phase=phase,replay_ms=ms))
            times.append(ms)
    assert [v//1000 for v in times]==list(range(-40,160))
    assert all(899<=b-a<=1101 for a,b in zip(times,times[1:]))
    assert all(int(b['seq'])==int(a['seq'])+1 for a,b in zip(keep,keep[1:]))
    assert Counter(r['replay_phase'] for r in keep)==dict(BASELINE=40,WAIT_EXPOSURE=40,EXPOSURE=120)
    folder.mkdir(parents=True,exist_ok=True)
    table(folder/'raw.csv',keep)
    assert read(folder/'raw.csv')==[{k:str(v) for k,v in r.items()} for r in keep]
    # Keep the UUID, hardware context, timestamps and true phase tags. The replay
    # schedule is a separate annotation, not a second physical acquisition.
    meta={k:m[k] for k in ('trial_id','mode','schema','session_id','status','export_finalized')}
    intervals=[]
    for p in m['intervals']:
        a=max(zero-40000,round(float(p['start_mono_s'])*1000))
        b=min(zero+160000,round(float(p['end_mono_s'])*1000))
        if b>a:
            intervals.append(dict(p,start_mono_s=a/1000,end_mono_s=b/1000))
    meta.update(rows=len(keep),started_mono_s=(zero-40000)/1000,finished_mono_s=(zero+160000)/1000,
                intervals=intervals,first_seq=int(keep[0]['seq']),last_seq=int(keep[-1]['seq']),
                derived_replay=True,source_raw_sha256=item['raw_sha'],replay_s=[40,40,120])
    save(folder/'metadata.json',meta)
    return dict(day=item['day'],code=item['code'],uid=item['uuid'],source_sha256=item['raw_sha'],
                cut_sha256=sha(folder/'raw.csv'),rows=len(keep),first_seq=meta['first_seq'],
                last_seq=meta['last_seq'],wait_origin_ms=zero,
                wait_in_exposure=sum(r['phase']=='WAIT_EXPOSURE' for r in keep[80:]))


def main():
    OUT.mkdir(exist_ok=True)
    with zipfile.ZipFile(RELEASE) as z:
        assert z.testzip() is None
        for info in z.infolist():
            rel=Path(info.filename).relative_to(RELEASE.stem)
            assert '..' not in rel.parts
            dest=OUT/'model'/rel
            dest.parent.mkdir(parents=True,exist_ok=True)
            dest.write_bytes(z.read(info))
    shutil.copyfile(Path(__file__).with_name('replay_cut_j3.py'),OUT/'replay.py')
    inventory=read(ROOT/'runtime/j3_wait_sweep/manifest.csv')
    audit=read(ROOT/'runtime/j3_wait_band/audit_17.csv')
    paths={(r['day'],r['code']):ROOT/r['folder'] for r in inventory}
    assert len(paths)==len(inventory)==35 and len({r['uuid'] for r in inventory})==35
    groups={}
    refs=set()
    queries=set()
    for r in audit:
        key=r['day'],r['references']
        refs.update((r['day'],k) for k in r['references'].split())
        queries.add((r['day'],r['query']))
        groups.setdefault(key,[]).append(dict(code=r['query'],truth=r['truth'],uid=r['uid'],original=r['original']))
    assert len(refs)==13 and len(queries)==17 and not refs.intersection(queries)
    save(OUT/'cases.json',[dict(day=d,refs=keys.split(),queries=qs) for (d,keys),qs in groups.items()])
    manifest=[]
    for r in inventory:
        k=r['day'],r['code']
        record=cut(r,OUT/'cuts'/k[0]/k[1])
        record['role']='ref' if k in refs else 'query' if k in queries else 'unused'
        manifest.append(record)
    table(OUT/'manifest.csv',manifest)
    print('Cut',len(manifest),'x 200',Counter(r['role'] for r in manifest),
          Counter(r['wait_in_exposure'] for r in manifest),flush=True)
    predictions=run(OUT)
    show(predictions)
    save(OUT/'predictions.json',predictions)
    assert predictions==run(OUT,paths)
    previous={(r['day'],r['query']):r for r in read(OUT/'model/results/trials.csv')}
    rows=[]
    for r in predictions:
        labels={k:p['winner'] for k,p in r['models'].items()}
        assert all(previous[r['day'],r['code']][k]==v for k,v in labels.items())
        rows.append(dict(day=r['day'],query=r['code'],refs=' '.join(r['references']),truth=r['truth'],
                         original=r['original'],**labels,Q=r['Q'],weak=r['weak']))
    table(OUT/'results.csv',rows)
    assert all(sha(ROOT/r['folder']/'raw.csv')==r['raw_sha'] for r in inventory)
    print('Verified 102 predictions and pairwise details on original vs excerpt files. All 35 original hashes intact.')


if __name__=='__main__':
    main()
