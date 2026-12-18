from prepare import OLD, ROOT, BUNDLE, NAME, ENGINE, TEST, put, read
import zipfile
from pathlib import Path

def adapt():
    tests = read(ENGINE/"test_classifier.py").replace("dev=13,uuid=151,session=143,day=136","dev=11,uuid=146,session=141,day=134")
    if "def test_outsiders" not in tests:
        tests=tests.replace("    def test_order",'''    def test_outsiders(self):
        folder=ROOT.parent/"TEST_3_NGUOI"
        others=load(folder/"manifest.json")["held_out"]
        from collections import Counter
        from dataset import digest
        self.assertEqual(Counter(i["person"] for i in others),{"Quốc":1,"Cúc":2,"Anh":3})
        for i in others:
            self.assertEqual(digest((folder/i["source"]/"raw.csv").read_bytes()),i["sha256"])
            read_trial(folder/i["source"])
        for field in ("person","uuid","sha256"):
            self.assertTrue({i[field] for i in others}.isdisjoint(i[field] for i in self.rows))
        for path in (ROOT/"models").glob("*.json"):
            model=load(path)
            for k,f in (("classes","person"),("train_uuid","uuid"),("train_sha256","sha256")):
                self.assertTrue(set(model[k]).isdisjoint(i[f] for i in others))

    def test_order''')
    put(ENGINE/"test_classifier.py",tests)
    js=read(OLD/"engine.js").replace('ranking.length===13','ranking.length===10').replace('===13','===11').replace('===338','===220')
    put(ROOT/"engine.js",js)
    html=read(OLD/"start.html").replace('13 người','10 người').replace('13 lượt','11 lượt').replace('139 lượt','135 lượt').replace('152 lượt','146 lượt').replace('338','220').replace('hits+"/13"','hits+"/11"')
    html=html[:html.index('<footer>')]+'''<footer><b>Giới hạn sử dụng</b><br>Cả 11 lượt demo đều có mẫu cùng người, cùng phiên trong tập học. Khi bỏ cả ngày, M15E đúng 14/134 và M25 đúng 17/134. Đây là bộ xếp hạng trong 10 người, chưa có ngưỡng phát hiện người lạ.</footer>
'''+html[html.index('<noscript>'):]
    html=html.replace('<section><h2>Đối chiếu 11 lượt đo</h2>', '''<section><h2>Thử 3 người ngoài danh sách</h2>
<p>Quốc (1 lượt), Cúc (2 lượt) và Anh (3 lượt) được giữ riêng. Cả hai model đã học 146 lượt từ 10 người khác. Mỗi tên dưới đây chỉ cho biết ai có tín hiệu gần nhất. Model luôn chọn trong 10 người đã học.</p>
<div class="row"><select id="outsideWho" aria-label="Người cần thử"><option value="all">Cả 6 lượt</option><option>Quốc</option><option>Cúc</option><option>Anh</option></select>
<button class="primary" id="outsideRun">Chạy thử người ngoài</button></div>
<div id="outsideTable" class="scroll" aria-live="polite"></div></section>
<section><h2>Đối chiếu 11 lượt của người đã đăng ký</h2>''')
    html=html.replace('el("run").onclick=', '''el("outsideWho").onchange=()=>el("outsideTable").replaceChildren();
el("outsideRun").onclick=()=>{
  const out=el("outsideTable");out.replaceChildren();
  try {
    const who=el("outsideWho").value;
    const rows=data.outside.filter(t=>who==="all" || t.label===who).map(t=>{
      const v=trial(t.raw,t.meta);
      return [t.label,t.meta.trial_id.slice(0,8),...["M15E","M25"].flatMap(id=>{
        const a=classify(data.models[id],v,t.meta,t.sha);
        return [a[0].name,a[0].score.toFixed(4)];
      })];
    });
    grid("outsideTable",["Người ngoài","UUID đầu","Gần nhất · M15E","Điểm","Gần nhất · M25","Điểm"],rows);
    const p=document.createElement("p");p.textContent="Điểm cao hơn là gần hơn trong cùng model. Không so sánh trực tiếp điểm giữa hai model. Không có kết luận xác nhận danh tính.";out.append(p);
  } catch(e){message("outsideTable",e.message,true)}
};
el("run").onclick=''')
    put(ROOT/"start.html",html)
    build=read(OLD/"build.py").replace("RoboNose_11_12_2026",NAME)
    build=build.replace('    for pattern in (', '''    outside=BUNDLE/"TEST_3_NGUOI"
    FILES.add(outside/"manifest.json")
    payload["outside"]=[]
    for t in load(outside/"manifest.json")["held_out"]:
        src=outside/t["source"]
        for name,key in [("metadata.json","metadata_sha256"),("raw.csv","sha256")]:
            if hash_file(src/name)!=t[key]:raise ValueError(src)
            FILES.add(src/name)
        payload["outside"].append(dict(label=t["person"],raw=read(src/"raw.csv"),meta=json.loads(read(src/"metadata.json")),sha=t["sha256"]))
    for pattern in (''')
    put(ROOT/"build.py",build)
    verify=read(OLD/"verify.js").replace('length,14);','length,12);',1).replace('length,14);','length,11);').replace('338/338','220/220').replace('304','292')
    verify=verify.replace('const samples=', '''assert.strictEqual(data.outside.length,6);
for(const m of Object.values(data.models)) {
  assert.strictEqual(m.classes.length,10);
  for(const row of data.outside) {
    assert(!m.train_uuid.includes(row.meta.trial_id) && !m.train_sha256.includes(row.sha) && !m.classes.includes(row.label));
  }
}
// Exercise the button with a substitute fixture, without ranking any held-out person.
vm.runInContext("globalThis.backup=data.outside; data.outside=data.trials.slice(0,1); globalThis.modelsBefore=data.models;data.models={...data.models,M15E:data.models.M15Edev,M25:data.models.M25dev}",ctx);
ids.outsideWho.value="all";ids.outsideRun.onclick();
assert.strictEqual(ids.outsideTable.children[0].children.length,2);
vm.runInContext("data.outside=backup;data.models=modelsBefore",ctx);
const samples=''')
    put(ROOT/"verify.js",verify)
    put(ROOT/"check.py",read(OLD/"check.py").replace("RoboNose_11_12_2026",NAME))


if __name__=="__main__":
    adapt()
    import build
    build.build()
    with zipfile.ZipFile(ROOT/"TEST_3_NGUOI.zip","w",zipfile.ZIP_DEFLATED) as z:
        for f in sorted(TEST.rglob("*")):
            if f.is_file():z.write(f,f.relative_to(BUNDLE))
    with zipfile.ZipFile(ROOT/"TEST_3_NGUOI.zip") as z:
        assert len(z.namelist())==13 and z.testzip() is None
