"""Construct offline HTML, pack and verify the independent 15-configuration experiment."""
from pathlib import Path
import json
from prepare_delta import dst
base=Path(__file__).resolve().parent
def read(f): return (base/f).read_text(encoding="utf-8-sig")
def write(f,s): (base/f).write_text(s,encoding="utf8")
assets=base/"delta_assets"
assets.mkdir(exist_ok=True)
def asset(f,s): write(assets/f,s)
keys=list(json.loads(read(dst/"classifier/results/evaluation.json")))
assert len(keys)==15
ordered=["K_L3F36"]+[k for k in keys if k!="K_L3F36"]
code=read("engine.js").split('  const b=phase(')[0]
code=code.replace("    return part.map((r,i)=>{","    return decode(part,name);\n  }\n  function decode(part,name){\n    return part.map((r,i)=>{")
asset("engine.js",code+read("delta_infer.js")+"\n")
asset("open_engine.js",read("open_engine.js").replace('["M15E","M25"]',json.dumps(keys)).replace("n===480 && count===48","n===3600 && count===360"))
asset("open_ui.js",read("delta_ui.js")+"\n"+read("open_ui.js")[read("open_ui.js").index('el("predict").onclick'):].replace('detail.textContent="Giá trị kiểm tra "', 'detail.textContent="Ứng viên gần nhất "+top[0].name+" · Điểm xét "'))
asset("start.html",read("start.html").replace("Phân loại 10 người theo tín hiệu mùi","Trừ nền và nhận diện 10 người"))
panels=read("open_panels.html")
pick=panels[panels.index('<select aria-label="Chọn model"'):panels.index('<input type="file"')]
panels=panels.replace(pick,"").replace("Cả hai model đều từ chối nhầm 7/7 lượt. Mỗi model học 146 lượt đến ngày 04/12.","Mỗi bản chính học 146 lượt đến ngày 04/12. K_L3F36 đúng 2 lượt, nhầm tên 1 lượt và từ chối 4 lượt.").replace("điểm và quyết định của cả ba tập","điểm và quyết định của 15 cấu hình trên cả ba tập")
asset("open_panels.html",'''<section><h2>Chọn cấu hình cho các phép thử</h2>
<label>Model &nbsp; <select id="choice">'''+''.join(f'<option>{k}</option>' for k in ordered)+'''</select></label>
<p>Tiền xử lý riêng từng lượt trước khi phân loại. K_L3F36 dùng trung vị 30 giây cuối của nền, lọc nhẹ và 36 đặc trưng. Xem chi tiết từng cấu hình trong <a href="02_BAO_CAO.html">báo cáo</a>.</p>
<p>Top-1 là người gần nhất. Chỉ chấp nhận tên khi điểm xét nhỏ hơn ngưỡng và hai vị trí đầu không hòa. Điểm xét không phải xác suất.</p></section>
'''+panels)
asset("open_start.txt",'''ROBONOSE · THỬ NGHIỆM TIỀN XỬ LÝ · 15 CẤU HÌNH

Giải nén toàn bộ và mở 01_MO_DEMO.html trong Chrome hoặc Edge. Chạy ngoại tuyến.
Chọn model rồi bấm chạy 7 lượt ngày 18/12 và 6 lượt người ngoài danh sách.
Muốn thử lượt mới, chọn cùng lúc raw.csv và metadata.json đã chốt của lượt đó.
Nút Kiểm thử model đối chiếu cả 15 cấu hình với kết quả Python đã lưu.

02_BAO_CAO.html trình bày thuật toán, phép thử và từng lỗi.
03_XEP_HANG.html so sánh các cách chia dữ liệu trước ngưỡng.
K_L3F36 được đặt đầu danh sách để xem lại kết quả 18/12. Chỉ đúng 2/7 lượt
người quen. Chưa dùng để xác thực. Gói chứa dữ liệu cá nhân, chỉ chia sẻ nội bộ.
''')
write("pack_delta.py",read("pack_open.py").replace("RoboNose_10_OpenSet",dst.name).replace('("M15E","M25")','results["rows"][0]["outputs"]').replace('read(HERE/','read(HERE/"delta_assets"/'))
write("check_delta.py",read("check_open.py").replace("RoboNose_10_OpenSet",dst.name).replace("verify_open.js","verify_delta.js").replace("m25-dev","k_l3f36-dev").replace('"test_classifier","test_open_set"','"test_classifier","test_open_set","test_responses"'))
verification=read("verify_open.js").replace('ids.outsideWho.value="all";','ids.outsideWho.value="all";ids.choice.value="K_L3F36";').replace("480/480","3600/3600")
verification=verification[:verification.index('  const rows=JSON.parse')]+'''  let n=0;
  for(const group of ["known","outside"]){
    const foldername=group==="known"?"TEST_18_12":"TEST_3_NGUOI";
    const dirs=group==="known"?fs.readdirSync(path.join(folder,foldername)):JSON.parse(fs.readFileSync(path.join(folder,foldername,"manifest.json"),"utf8")).held_out.map(r=>r.source);
    for(const dir of dirs){
      const root=path.join(folder,foldername,dir);
      if(!fs.statSync(root).isDirectory()) continue;
      const uid=JSON.parse(fs.readFileSync(path.join(root,"metadata.json"),"utf8").replace(/^\\uFEFF/,"")).trial_id;
      const sample=data[group].find(t=>t.meta.trial_id===uid);
      ids.files.files=["raw.csv","metadata.json"].map(name=>new File([fs.readFileSync(path.join(root,name))],name));
      for(const [key,ref] of Object.entries(sample.expected)){
        ids.choice.value=key;
        await ids.predict.onclick();
        assert.strictEqual(ids.result.children[0]?.textContent,"Kết luận · "+ref.display,key+" "+uid+" "+ids.result.textContent);
        n++;
      }
    }
  }
  assert.strictEqual(n,195);
  console.log("195/195 file-input decisions OK");
})().catch(e=>{console.error(e);process.exitCode=1})
'''
write("verify_delta.js",verification)
