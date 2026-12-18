"""Build the portable release inside the classifier directory only."""
from pathlib import Path
from hashlib import sha256
import html
import json
import re
import zipfile

HERE = Path(__file__).resolve().parent
NAME = "RoboNose_10_nguoi"
BUNDLE = HERE / NAME
ROOT = ENGINE = BUNDLE / 'classifier'
DATA = BUNDLE / 'data'
FILES = set()


def put(path, data):
    if not path.resolve().is_relative_to(BUNDLE.resolve()):
        raise ValueError(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(data if isinstance(data, bytes) else data.encode("utf8"))
    FILES.add(path)


def js(obj):
    return json.dumps(obj, ensure_ascii=False, indent=2) + "\n"


def read(path):
    return path.read_text(encoding="utf-8-sig")


def load(path):
    return json.loads(read(ROOT / path))


def hash_file(path):
    return sha256(path.read_bytes()).hexdigest()


def inline(s):
    s = html.escape(s)
    s = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", s)
    s = re.sub(r"\x60([^\x60]+)\x60", r"<code>\1</code>", s)
    def link(match):
        name, href = match.groups()
        paths = {"README.md":"00_DOC_TRUOC.txt", "RANKING.md":"03_XEP_HANG.html",
                 "RANKING_3.md":"03_XEP_HANG.html#round3", "BAO_CAO.md":"02_BAO_CAO.html"}
        return f'<a href="{paths.get(href, "classifier/"+href)}">{name}</a>'
    return re.sub(r"\[(.+?)\]\(([^)]+)\)", link, s)


def render(path):
    rows = []
    table = False
    for s in read(ROOT / path).splitlines()+[""]:
        if s.startswith("|"):
            if re.match(r"^\|[-: |]+\|$",s):
                continue
            tag="td" if table else "th"
            if not table:
                rows.append('<div class="scroll"><table>')
                table=True
            rows.append("<tr>"+"".join(f"<{tag}>{inline(cell.strip())}</{tag}>" for cell in s.strip("|").split("|"))+"</tr>")
            continue
        if table:
            table=False
            rows.append("</table></div>")
        if s:
            tag = "h1" if s.startswith("# ") else "h2" if s.startswith("## ") else "p"
            rows.append(f"<{tag}>"+inline(s.lstrip("# ").replace("- ","• ",1) if s.startswith("- ") else s.lstrip("# "))+f"</{tag}>")
    return "\n".join(rows)


def build():
    inv=load("manifest.json")
    payload={"models":{}, "trials":[]}
    metrics=load("results/evaluation.json")
    expected=[metrics[k]["dev"] for k in ("M15E","M25")]
    for k in ("M15E","M25"):
        payload["models"][k+"dev"]=load("models/"+k+"_dev.json")
        payload["models"][k]=load("models/"+k+"_full.json")
    for i,t in enumerate(inv["included"],1):
        src=DATA/t["source"]
        for name,key in [("metadata.json","metadata_sha256"),("raw.csv","sha256")]:
            if hash_file(src/name)!=t[key]: raise ValueError(src)
            FILES.add(src/name)
        if t["split"]=="test":
            refs=[next(r for r in m["predictions"] if r["uuid"]==t["uuid"]) for m in expected]
            payload["trials"].append(dict(raw=read(src/"raw.csv"),meta=json.loads(read(src/"metadata.json")),
                                          label=t["person"],sha=t["sha256"],expected=refs))
    outside=BUNDLE/"TEST_3_NGUOI"
    FILES.add(outside/"manifest.json")
    payload["outside"]=[]
    for t in load(outside/"manifest.json")["held_out"]:
        src=outside/t["source"]
        for name,key in [("metadata.json","metadata_sha256"),("raw.csv","sha256")]:
            if hash_file(src/name)!=t[key]:raise ValueError(src)
            FILES.add(src/name)
        payload["outside"].append(dict(label=t["person"],raw=read(src/"raw.csv"),meta=json.loads(read(src/"metadata.json")),sha=t["sha256"]))
    for pattern in ("models/*.json","results/*.json","*.md","*.py","manifest.json"):
        FILES.update(ENGINE.glob(pattern))
    put(ENGINE/"requirements.txt","numpy==2.4.6\n")
    put(BUNDLE/"00_DOC_TRUOC.txt",b"\xef\xbb\xbf"+read(HERE/"start.txt").encode("utf8"))
    template=read(HERE/"start.html")
    bundle=json.dumps(payload,ensure_ascii=False,separators=(",",":"),allow_nan=False).replace("<",r"\u003c")
    put(BUNDLE/"01_MO_DEMO.html",template.replace("@@ENGINE@@",read(HERE/"engine.js")).replace("@@DATA@@",bundle))
    prefix=template.split("<!--START-->")[0]
    for page,title,body in [
        ("02_BAO_CAO","Báo cáo",render("BAO_CAO.md")),
        ("03_XEP_HANG","Xếp hạng",render("RANKING.md"))]:
        put(BUNDLE/(page+".html"),prefix.replace("Phân loại người",title)+"<article>"+body+"</article></main></html>")
    put(BUNDLE/"SHA256SUMS.json",js({p.relative_to(BUNDLE).as_posix():hash_file(p) for p in sorted(FILES)}))
    out=HERE/(NAME+".zip")
    with zipfile.ZipFile(out,"w",zipfile.ZIP_DEFLATED,compresslevel=9) as z:
        for p in sorted(FILES):
            z.write(p,p.relative_to(HERE).as_posix())
    print(out,len(FILES),out.stat().st_size,hash_file(out))


if __name__=="__main__":
    build()
