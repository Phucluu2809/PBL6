from tempfile import TemporaryDirectory
from pathlib import Path
from hashlib import sha256
import json, re, subprocess, sys, zipfile

root=Path(__file__).resolve().parent
name="RoboNose_Delta"
with TemporaryDirectory(dir=root,prefix="verify_") as tmp:
    with zipfile.ZipFile(root/(name+".zip")) as archive:
        assert archive.testzip() is None
        assert all((Path(tmp)/p).resolve().is_relative_to(Path(tmp)) for p in archive.namelist())
        archive.extractall(tmp)
    bundle=Path(tmp)/name
    files=json.loads((bundle/"SHA256SUMS.json").read_text(encoding="utf8"))
    for rel,value in files.items():
        assert sha256((bundle/rel).read_bytes()).hexdigest()==value
    for html in bundle.glob("*.html"):
        for link in re.findall(r'href="([^"]+)"',html.read_text(encoding="utf8")):
            assert (bundle/link.split("#")[0]).is_file(), link
    print(len(files),"checksums, ZIP CRC & HTML links verified",flush=True)
    subprocess.run(["node", str(root/"verify_delta.js"),str(bundle)],cwd=bundle,check=True)
    for args in (["predict.py","--demo"],["predict.py","--demo","--model","k_l3f36-dev"],["-m","unittest","-v","test_classifier","test_open_set","test_responses"]):
        subprocess.run([sys.executable,"-B","-X","utf8",*args],cwd=bundle/"classifier",check=True)
