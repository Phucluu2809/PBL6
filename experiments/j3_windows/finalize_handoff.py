"""Ensure that the final published archive contains exactly the tested code and models."""
import sys,subprocess,re
from tempfile import TemporaryDirectory
from zipfile import ZipFile
from pathlib import Path
from verify_handoff import HAND,OUT,pack,read
from collections import Counter


def finalize():
    # Save the tested runtime in memory before adding the manual and charts.
    with ZipFile(HAND.with_suffix('.zip')) as before:
        baseline={name:before.read(name) for name in before.namelist()
                  if name.endswith(('.py','.txt')) or '/models/' in name or name.endswith('CAU_HINH.json')}
    path=pack()
    with TemporaryDirectory(dir=OUT) as tmp:
        with ZipFile(path) as z:
            final={name:z.read(name) for name in z.namelist()
                   if name.endswith(('.py','.txt')) or '/models/' in name or name.endswith('CAU_HINH.json')}
            assert final==baseline and len(final)>120
            z.extractall(tmp)
        dst=Path(tmp)/HAND.name
        count=0
        for md in dst.rglob('*.md'):
            for target in re.findall(r'\]\(([^)]+)\)',md.read_text(encoding='utf8')):
                local=(md.parent/target).resolve()
                assert local.is_relative_to(dst.resolve()) and local.exists(), (md.name,target)
                count+=1
        assert read(dst/'results/cases55.json')==read(OUT/'cases55.json')
        assert len(list((dst/'models').glob('J3_*.json')))==115
        assert read(dst/'CAU_HINH.json')=={'SO_DOAN':55}
        for args in [['run.py','verify'],['run.py','demo'],['test_handoff.py']]:
            cp=subprocess.run([sys.executable,'-B','-X','utf8',*args],cwd=dst,capture_output=True,encoding='utf8')
            assert cp.returncode==0,cp.stderr
            print('OK',*args)
        print('Verified',count,'internal links and identical tested runtime',len(final),'files')
        print(Counter(p.suffix for p in dst.rglob('*') if p.is_file()))


if __name__=='__main__':
    finalize()
