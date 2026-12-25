"""Public, filesystem-independent Python API for one frozen RoboNose variant."""
import hashlib
import json
from pathlib import Path
import numpy as np
from .j3 import session
from .j3.config import sha, clean
from .matcher import MODEL, CAL, encode, score

VERSION = "robonose-single-v1"


def _trial(value):
    return value if isinstance(value,session.Trial) else session.load(Path(value))


def enroll(references):
    """Map identity strings to lists of completed trial directories."""
    banks={}
    for name,items in references.items():
        if isinstance(items,(str,Path,session.Trial)):
            items=[items]
        banks[name]=[_trial(item) for item in items]
    base=session.enroll(banks,CAL,test_mode=True)
    pool={t.quality.uid:t for group in banks.values() for t in group}
    ordered=[pool[r["id"]] for r in base["body"]["state"]["refs"]]
    body=clean(dict(version=VERSION,model=MODEL,base=base,
                    features=[encode(t) for t in ordered]))
    return dict(body=body,checksum=sha(body))


def _validate(record):
    body=record["body"]
    if body.get("model")!=MODEL or body.get("version")!=VERSION:
        raise ValueError("Bộ chuẩn khác model hoặc phiên bản. Hãy đăng ký lại.")
    if sha(body)!=record["checksum"]:
        raise ValueError("Bộ chuẩn đã thay đổi.")
    return body


def predict(record,query):
    """Score a saved trial without updating the enrollment."""
    body=_validate(record)
    trial=_trial(query)
    base=body["base"]
    result=session.validate_query(base,CAL,trial,test_mode=True)
    result.update(score(body,trial))
    return dict(model=MODEL,preview=False,**result)


def preview(record,snapshot):
    """Score an immutable application snapshot after exposure."""
    out=predict(record,session.preview_trial(snapshot))
    out["preview"]=True
    return out


def check(folder):
    return session.quality_info(session.load(Path(folder)))


def save(record,path):
    _validate(record)
    text=json.dumps(record,ensure_ascii=False,allow_nan=False)
    with Path(path).open("x",encoding="utf-8") as file:
        file.write(text)


def load(path):
    record=session.read_json(path)
    session.restore(_validate(record)["base"],CAL)
    return record


def verify():
    folder=Path(__file__).resolve().parent
    lines=(folder/"SHA256SUMS.txt").read_text(encoding="utf8").splitlines()
    for line in lines:
        expected,name=line.split("  ",1)
        if hashlib.sha256((folder/name).read_bytes()).hexdigest()!=expected:
            raise ValueError("Sai mã kiểm tra của "+name)
    return dict(model=MODEL,files=len(lines),status="OK")


def synthetic(i,j):
    """Deterministic simulated inputs for smoke tests only."""
    rng=np.random.default_rng(100*i+10*j+7)
    center=np.array([1100.,650.,890.,1650.,100000.])
    noise=np.array([.35,.4,.4,.5,80.])
    b=center+rng.normal(size=(40,5))*noise
    shape=1-np.exp(-np.arange(1,161)[:,None]/25)
    shift=np.array([[40,-10,12,-35,1800],[-32,12,-18,41,-1700],[8,30,33,15,3100]])[i]
    y=center+shape*shift*(1+j/30)+rng.normal(size=(160,5))*noise
    uid=f"sim-{i}-{j}"
    t=session.from_arrays(b,y[40:],"SIM",uid,uid,"SIM",0,200)
    t.wait=y[:40].T
    return t


def demo():
    names="ABC"
    state=enroll({k:[synthetic(i,0)] for i,k in enumerate(names)})
    results=[dict(expected=k,**predict(state,synthetic(i,1))) for i,k in enumerate(names)]
    return dict(model=MODEL,mode="SIMULATED",correct=sum(r['winner']==r['expected'] for r in results),
                total=len(results),queries=results)
