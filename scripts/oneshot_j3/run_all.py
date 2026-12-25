import argparse
import platform
import subprocess
import sys
from datetime import datetime
from pathlib import Path
import torch
import numpy as np
from .config import ROOT, CONFIG, save, sha
from .dataset import inventory
from .calibration import fit_development
from .evaluation import evaluate


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--output',type=Path,default=ROOT/'runtime/oneshot_j3')
    args=parser.parse_args()
    out=args.output/datetime.now().strftime('%Y%m%d_%H%M%S_%f')
    out.mkdir(parents=True,exist_ok=False)
    print(out,flush=True)
    torch.set_num_threads(1)
    tests=subprocess.run([sys.executable,'-B','-X','utf8','-m','unittest','discover','-s','tests','-p','test_oneshot_j3.py','-v'],
                         capture_output=True,encoding='utf8')
    (out/'tests.txt').write_text(tests.stderr+tests.stdout,encoding='utf8')
    if tests.returncode or 'Ran 0 tests' in tests.stderr:
        raise RuntimeError(tests.stderr)
    data=inventory()
    dev=[t for t in data if t['role']=='dev']
    test=[t for t in data if t['role']=='test']
    assert (len(dev),len(test))==(30,23)
    manifest=[{k:v for k,v in t.items() if k not in ('signals','diag')} for t in data]
    save(out/'timeline.json',manifest)
    cals={n:fit_development(dev,n=n) for n in (5,6)}
    for n,c in cals.items():
        save(out/f'calibration{n}.json',c)
    files=list(Path(__file__).parent.glob('*.py'))+[ROOT/'tests/test_oneshot_j3.py',ROOT/'scripts/oneshot_dec/pi_reference.json']
    lock=dict(config=CONFIG,manifest=sha(manifest),calibration=[sha(c) for c in cals.values()],
              code={p.name:sha(p.read_bytes()) for p in files},
              commit=subprocess.check_output(['git','rev-parse','HEAD'],text=True).strip(),
              python=platform.python_version(),numpy=np.__version__,torch=torch.__version__,
              cpu=platform.processor(),os=platform.platform(),
              command='$ml = (Get-Content configs/paths.local.json -Raw | ConvertFrom-Json).web_model_python\n& $ml -B -X utf8 -m scripts.oneshot_j3.run_all --output runtime/oneshot_j3')
    save(out/'lock.json',lock)
    rows=evaluate(test,cals,out)
    from .report import generate
    generate(out,data,rows)


if __name__=='__main__':
    main()
