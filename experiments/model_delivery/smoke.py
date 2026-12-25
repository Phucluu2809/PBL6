"""Exercise each individual CLI after extraction, without imports from the project."""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import json,sys,subprocess
from tempfile import TemporaryDirectory
from zipfile import ZipFile
from verify import ROOT,DEST,OUT,read

x=read(ROOT/'runtime/session_quality/results.json')['19']
timeline=read(ROOT/'runtime/oneshot_j3/20261220_061823_976193/timeline.json')
paths={t['id']:(ROOT/t['path']).parent for t in timeline if t['role']=='test'}
bank={k:str(paths[v]) for k,v in x['ids'].items()}
g=x['groups']['L2_final']


def test(path):
    with TemporaryDirectory(dir=OUT) as folder:
        with ZipFile(path) as z:
            z.extractall(folder)
        m=path.stem
        args=[sys.executable,'-B','-X','utf8','recognize.py','--policy','L2']
        for k in list(bank)[:6]:
            args+=['--ref',k[0],bank[k]]
        if m!='L2':
            for k in g['queries']:
                args+=['--query',bank[k]]
        r=subprocess.run(args,cwd=folder,encoding='utf8',capture_output=True,timeout=150)
        if r.returncode:
            return m,r.stderr[-600:]
        response=json.loads(r.stdout)
        if [t['folder'] for t in response['selected'].values()]!=[bank[k] for k in g['ref']]:
            return m,'selection mismatch'
        if m!='L2' and ''.join(a['results'][m]['winner'] for a in response['queries'])!=g['results'][m]:
            return m,'prediction mismatch'
        return m,'OK'


if __name__=='__main__':
    OUT.mkdir(exist_ok=True)
    items=[p for p in DEST.rglob('*.zip') if p.parent.name in ('models','variants')]
    with ThreadPoolExecutor(max_workers=3) as pool:
        results={}
        for name,result in pool.map(test,sorted(items)):
            results[name]=result
            if result!='OK' or len(results)%10==0:
                print(len(results),name,result,flush=True)
    (OUT/'standalone.json').write_text(json.dumps(results,indent=2),encoding='utf8')
    assert len(results)==86 and set(results.values())=={'OK'}
    print('OK 86 independent CLIs')
