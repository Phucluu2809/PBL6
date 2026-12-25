"""Run all integer segment counts without changing any of the original 14 releases."""
import sys
import subprocess
from concurrent.futures import ThreadPoolExecutor,as_completed
from tempfile import TemporaryDirectory
from pathlib import Path
from zipfile import ZipFile
import build
from build import ROOT,read,digest

COUNTS=range(6,121)
DEST=ROOT/'delivery/J3_6_120'
OUT=ROOT/'runtime/j3_6_120'
ORIGINAL=tuple(build.COUNTS)


def worker(n,folder):
    import replay
    replay.OUT=OUT
    replay.test_zip(n,folder)
    if n in ORIGINAL:
        old=read(ROOT/f'runtime/j3_windows/{n}.json')
        new=read(OUT/f'{n}.json')
        assert new==old, ('prior run mismatch',n)


def check(n):
    path=DEST/f'J3_time_{n:03}.zip'
    with TemporaryDirectory(dir=OUT) as work:
        with ZipFile(path) as pack:
            pack.extractall(work)
        subprocess.run([sys.executable,'-B','-X','utf8',str(Path(__file__).resolve()),str(n),work],check=True)
    return n


def main():
    DEST.mkdir(parents=True,exist_ok=True)
    OUT.mkdir(parents=True,exist_ok=True)
    build.DEST=DEST
    build.OUT=OUT
    build.COUNTS=COUNTS
    # Start isolated replay once the corresponding ZIP has been closed.
    original_archive=build.archive
    jobs=[]
    with ThreadPoolExecutor(max_workers=4) as pool:
        def archive_and_submit(path,files):
            original_archive(path,files)
            jobs.append(pool.submit(check,int(path.stem.split('_')[-1])))
        build.archive=archive_and_submit
        try:
            build.build()
        finally:
            build.archive=original_archive
        done=set()
        for f in as_completed(jobs):
            done.add(f.result())
            if len(done)%10==0:
                print('Checked',len(done),flush=True)
        assert done==set(COUNTS)
    manifest=read(DEST/'SHA256.json')
    assert len(manifest)==115 and all(digest((DEST/k).read_bytes())==v for k,v in manifest.items())
    print('OK: 115 archives, 27600 decisions, all 14 previous runs reproduced.',flush=True)


if __name__=='__main__':
    if len(sys.argv)>1:
        worker(int(sys.argv[1]),Path(sys.argv[2]))
    else:
        main()
