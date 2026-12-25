"""Replay every fixed gallery using the CLI from the ranked release."""
import json
import subprocess
import sys
from pathlib import Path
from collections import Counter


def run(root,paths=None):
    def cli(*args):
        proc=subprocess.run([sys.executable,'-B','-X','utf8','model/run.py',*args],
                            cwd=root,encoding='utf8',capture_output=True)
        if proc.returncode:
            raise RuntimeError(proc.stderr or proc.stdout)
        return json.loads(proc.stdout)

    assert cli('verify')['status']=='OK'
    groups=json.loads((root/'cases.json').read_bytes())
    results=[]
    for group in groups:
        day=group['day']
        def folder(k):
            return paths[day,k] if paths else f'cuts/{day}/{k}'
        args=['compare','--json']
        for k in group['refs']:
            args.extend(['--ref',k[0],folder(k)])
        for q in group['queries']:
            args.extend(['--query',folder(q['code'])])
        # Never pass expected labels into the predictor.
        output=cli(*args)
        assert len(output['queries'])==len(group['queries'])
        for q,pred in zip(group['queries'],output['queries']):
            assert q['uid']==pred['trial_id']
            results.append(dict(day=day,code=q['code'],truth=q['truth'],original=q['original'],
                                references=group['refs'],Q=pred['Q'],weak=pred['weak'],
                                weak_refs=pred['weak_refs'],models=pred['models']))
    assert len(results)==17
    return results


def show(results):
    models=list(results[0]['models'])
    print('Ngày  Lượt  Thật  '+' '.join(f'{k:>9}' for k in models))
    for row in results:
        print(f"{row['day']:>2}/12 {row['code']:<5} {row['truth']:<4}  "+
              ' '.join(f"{row['models'][k]['winner']:>9}" for k in models))
    print('Đúng             '+' '.join(f'{v:>9}' for v in [
        str(sum(r['models'][k]['winner']==r['truth'] for r in results))+'/'+str(len(results)) for k in models]))


if __name__=='__main__':
    show(run(Path(__file__).resolve().parent))
