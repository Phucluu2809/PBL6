"""Isolate each ZIP's imports. Never use the current query as an enrollment candidate."""
from pathlib import Path
import sys,subprocess,json
from zipfile import ZipFile
from tempfile import TemporaryDirectory
from build import ROOT,DEST,OUT,COUNTS,read,encode,digest,HERE


def test_zip(n,folder):
    sys.path.insert(0,str(folder))
    import recognize,engine
    recognize.verify()
    assert Path(engine.__file__).parent==folder
    data=read(ROOT/'runtime/session_quality/results.json')
    meta=read(ROOT/'runtime/oneshot_j3/20261220_061823_976193/timeline.json')
    paths={t['id']:(ROOT/t['path']).parent for t in meta if t['role']=='test'}
    preds=[]
    for d,day in data.items():
        bank={k:engine.Trial(paths[v]) for k,v in day['ids'].items()}
        assert len({v.q.session for v in bank.values()})==1
        assert all(t.q.sha==day['hashes'][k] for k,t in bank.items())
        groups=day['groups']
        for case in day['cases']:
            q=bank[case['q']]
            refs=[bank[k] for k in case['ref']]
            assert q not in refs
            assert case['live']==all(t.meta['finished_mono_s']<q.meta['started_mono_s'] for t in refs)
            m=engine.j_model('only_time',tuple(refs))
            assert m.cal['windows']==n
            result=m.predict(q.j3)
            pred='DPT'[result['pred']]
            if n==6:
                assert pred==case['pred']['only_time']
            pairs={}
            for label,part in zip(('DP','DT','PT'),result['parts']):
                per_channel=part['channels']/(sum(part['d'])+1e-12)
                assert abs(per_channel.sum()-part['margin'])<1e-8
                pairs[label]=dict(margin=float(part['margin']),channels=per_channel.tolist())
            preds.append(dict(day=d,ref=case['ref'],q=case['q'],live=case['live'],pred=pred,
                              votes=result['votes'].tolist(),scores=result['scores'].tolist(),pairs=pairs))
        lookup={(tuple(t['ref']),t['q']):t['pred'] for t in preds if t['day']==d}
        for k,g in groups.items():
            if not (k.startswith('prefix') and k[6:].isdigit()):
                continue
            prefix=list(bank)[:int(k[6:])]
            choices={p:[bank[a].path for a in prefix if a[0]==p] for p in 'DPT'}
            out=recognize.run(choices,[bank[a].path for a in g['queries']],['only_time'],'L2')
            assert [v['folder'] for v in out['selected'].values()]==[str(bank[a].path) for a in g['ref']]
            assert [v['results']['only_time']['winner'] for v in out['queries']]==[lookup[tuple(g['ref']),q] for q in g['queries']]
    assert len(preds)==240 and sum(r['live'] for r in preds)==61
    (OUT/f'{n}.json').write_bytes(encode(preds))


def run():
    manifest=read(DEST/'SHA256.json')
    for n in COUNTS:
        z=DEST/f'J3_time_{n:03}.zip'
        assert digest(z.read_bytes())==manifest[z.name]
        with TemporaryDirectory(dir=OUT) as tmp:
            with ZipFile(z) as pack:
                pack.extractall(tmp)
            subprocess.run([sys.executable,'-B','-X','utf8',str(HERE/'replay.py'),str(n),tmp],check=True)
        print(n,'OK',flush=True)


if __name__=='__main__':
    if len(sys.argv)>1:
        test_zip(int(sys.argv[1]),Path(sys.argv[2]))
    else:
        run()
