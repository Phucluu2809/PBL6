from prepare import OLD, ROOT, ENGINE, BUNDLE, put
from pathlib import Path

def old(path):
    return (OLD/path).read_text(encoding="utf8")

cli=old("predict.py")
cli=cli[:cli.index("MODELS =")]+'''MODELS = {"m15e": "M15E_full.json", "m25": "M25_full.json",
          "m15e-dev": "M15E_dev.json", "m25-dev": "M25_dev.json"}


'''+cli[cli.index("def predict"):]
cli=cli.replace("m15-dev","m15e-dev").replace('model_name="m25"','model_name="m15e"').replace('a.model or "m25"', 'a.model or "m15e"')
cli=cli.replace('from model import blocks','from model import features').replace('rank(model, blocks(signal))','rank(model, features(model["config"]["key"],signal))')
cli=cli.replace('december.1','nov_dec.1').replace('closed_set_9','closed_set_13').replace('9 người','13 người').replace('10 lượt','13 lượt').replace('34 lượt','139 lượt')
put(ENGINE/"predict.py",cli)
source=old("packaging/engine.js")
source=source.replace(', r=phase("RECOVERY",60)','').replace('sub(mean(r.slice(-30)),tail)','sub(tail,mean(level.slice(0,2)))')
source=source.replace('M15','M15E').replace('===10','===13').replace('===9','===13').replace('===180','===338')
put(ROOT/'engine.js',source)
template=old("packaging/start.html")
template=template.replace("01–04 / 12 / 2026","07/11 – 04/12/2026").replace("9 người","13 người")
template=template.replace("10 lượt","13 lượt").replace("34 lượt","139 lượt").replace("44 lượt","152 lượt")
template=template.replace("M15","M15E").replace("<option>M25</option><option>M15E</option>","<option>M15E</option><option>M25</option>")
template=template.replace('180 điểm','338 điểm').replace('/180','/338').replace('hits+"/10"','hits+"/13"').replace('name+(j?" · Chấm lại  ":" · Lần đầu  ")','name+" · "')
template=template[:template.index("<footer>")]+'''<footer><b>Giới hạn sử dụng</b><br>12/13 lượt demo có mẫu cùng người, cùng phiên trong tập học. Khi giữ lại cả ngày, M15E đúng 12/136 và M25 đúng 16/136. Hai model luôn chọn một trong 13 người, kể cả khi người đo nằm ngoài danh sách. Chỉ dùng để nghiên cứu.</footer>
'''+template[template.index("<noscript>"):]
put(ROOT/'start.html',template)
verify=old('packaging/verify.js').replace('M15','M15E').replace('length,11','length,14').replace("180/180","338/338").replace('length,10','length,14').replace('88 full-model feature checks; 88 replay','304 full-model feature checks; 304 replay')
put(ROOT/'verify.js',verify)
check=old("packaging/check.py").replace('parents[1]','parent').replace('RoboNose_9_nguoi_01-04_12','RoboNose_11_12_2026').replace('packaging/verify.js','verify.js')
put(ROOT/'check.py',check)
code=old("packaging/build.py")
code=code[:code.index("HERE =")]+'''HERE = Path(__file__).resolve().parent
NAME = "RoboNose_11_12_2026"
BUNDLE = HERE / NAME
ROOT = ENGINE = BUNDLE / 'classifier'
DATA = BUNDLE / 'data'
FILES = set()


'''+code[code.index("def put"):]
code=code[:code.index('    expected=')]+'''    metrics=load("results/evaluation.json")
    expected=[metrics[k]["dev"] for k in ("M15E","M25")]
    for k in ("M15E","M25"):
        payload["models"][k+"dev"]=load("models/"+k+"_dev.json")
        payload["models"][k]=load("models/"+k+"_full.json")
    for i,t in enumerate(inv["included"],1):
        src=DATA/t["source"]
        for name,key in [("metadata.json","metadata_sha256"),("raw.csv","sha256")]:
            if hash_file(src/name)!=t[key]: raise ValueError(src)
            FILES.add(src/name)
'''+code[code.index('        if t["split"]'):code.index('    put(ENGINE/"manifest.json"')]+'''    for pattern in ("models/*.json","results/*.json","*.md","*.py","manifest.json"):
        FILES.update(ENGINE.glob(pattern))
'''+code[code.index("    put(ENGINE/"+'"requirements.txt"'):]
code=code.replace('render("RANKING.md")+\'<hr id="round3">\'+render("RANKING_3.md")','render("RANKING.md")').replace('out=ROOT/','out=HERE/').replace('p.relative_to(ROOT).as_posix()','p.relative_to(HERE).as_posix()')
put(ROOT/'build.py',code)
