"""Build the offline open-set kit, preserving the original closed-set artifact."""
from pathlib import Path
from build import read, put, js
import build

HERE=Path(__file__).resolve().parent
NAME="RoboNose_Delta"
build.NAME=NAME
build.BUNDLE=HERE/NAME
build.ROOT=build.ENGINE=build.BUNDLE/"classifier"
build.DATA=build.BUNDLE/"data"
build.FILES.clear()
load=build.load


def package():
    bundle=build.BUNDLE
    engine=build.ENGINE
    results=load("results/external.json")
    if results["calibration_sha256"]!=build.hash_file(engine/"results/calibration.json"):
        raise ValueError("Calibration changed since test")
    content={"models":{}, "trials":[], "outside":[], "known":[]}
    for key in results["rows"][0]["outputs"]:
        for split in ("dev","full"):
            content["models"][key+("dev" if split=="dev" else "")]=load(f"models/{key}_{split}.json")
    for source in ["data","TEST_3_NGUOI","TEST_18_12"]:
        for p in (bundle/source).rglob("*"):
            if p.is_file() and p.name in ("raw.csv","metadata.json","manifest.json"):
                build.FILES.add(p)
    for pattern in ("models/*.json","results/*.json","*.md","*.py","manifest.json","requirements.txt"):
        build.FILES.update(engine.glob(pattern))
    by_id={load(p)["trial_id"]:p.parent for p in build.FILES if p.name=="metadata.json"}
    if len(by_id)!=159: raise ValueError("Wrong number of trial IDs")
    for t in results["rows"]:
        src=by_id[t["uuid"]]
        if build.hash_file(src/"raw.csv")!=t["sha256"]:raise ValueError("Changed test file")
        group="trials" if t["group"]=="demo" else t["group"]
        content[group].append(dict(raw=read(src/"raw.csv"),meta=load(src/"metadata.json"),
                                   sha=t["sha256"],label=t["truth"],expected=t["outputs"]))
    put(bundle/"00_DOC_TRUOC.txt",b"\xef\xbb\xbf"+read(HERE/"delta_assets"/"open_start.txt").encode("utf8"))
    template=read(HERE/"delta_assets"/"start.html")
    template=template[:template.index('<section>')]+read(HERE/"delta_assets"/"open_panels.html")+template[template.index("<noscript>"):]
    template=template[:template.index('el("outsideWho").onchange')]+read(HERE/"delta_assets"/"open_ui.js")+'\n</script></main></html>'
    code=read(HERE/"delta_assets"/"engine.js").split("function demo(data)")[0]+read(HERE/"delta_assets"/"open_engine.js")
    payload=build.json.dumps(content,ensure_ascii=False,allow_nan=False,separators=(",",":")).replace("<",r"\u003c")
    put(bundle/"01_MO_DEMO.html",template.replace("@@ENGINE@@",code).replace("@@DATA@@",payload))
    prefix=template.split("<!--START-->")[0]
    for page,title,md in [("02_BAO_CAO","Kết quả kiểm tra","BAO_CAO.md"),("03_XEP_HANG","Xếp hạng","RANKING.md")]:
        put(bundle/(page+".html"),prefix.replace("Phân loại người",title)+"<article>"+build.render(md)+"</article></main></html>")
    put(bundle/"SHA256SUMS.json",js({p.relative_to(bundle).as_posix():build.hash_file(p) for p in sorted(build.FILES)}))
    out=HERE/(NAME+".zip")
    with build.zipfile.ZipFile(out,"w",build.zipfile.ZIP_DEFLATED,compresslevel=9) as z:
        for p in sorted(build.FILES):
            z.write(p,p.relative_to(HERE).as_posix())
    print(out,len(build.FILES),out.stat().st_size,build.hash_file(out))


if __name__=="__main__":
    package()
