"""Assemble the standalone research bundle, keeping the prior release immutable."""
from pathlib import Path
base=Path(__file__).resolve().parent
def read(f):return (base/f).read_text(encoding="utf-8-sig")
def write(f,s):(base/f).write_text(s,encoding="utf8")
folder=base/"multi_assets"
folder.mkdir(exist_ok=True)
def asset(name,s):write(folder/name,s)
asset("engine.js",read("delta_assets/engine.js").split("function features(")[0]+read("multi_logic.js")+"\n")
asset("open_engine.js","")
asset("start.html",read("delta_assets/start.html").replace("Trừ nền và nhận diện 10 người","Thử nghiệm nhận diện 10 người"))
asset("open_start.txt","""ROBONOSE · SO SÁNH KIẾN TRÚC · CHƯA ĐẠT YÊU CẦU
Giải nén toàn bộ. Mở 01_MO_DEMO.html bằng Edge hoặc Chrome. Không cần Python, mạng hay thiết bị.
Chọn một trong năm model, bấm chạy 7 lượt ngày 18/12 hoặc thử 6 lượt người ngoài.
Với lượt mới, chọn đồng thời raw.csv và metadata.json của một lượt đo S3 đã chốt.
Mở 02_BAO_CAO.html để xem số liệu sau ngưỡng và 03_XEP_HANG.html để so sánh trước ngưỡng.
Không dùng để xác thực danh tính. Các mô hình mới chưa vượt bản cũ trên 7 lượt kiểm tra.
Gói chứa tên và dữ liệu cá nhân. Chỉ chuyển cho người có quyền truy cập.
""")
panels=read("delta_assets/open_panels.html")
asset("open_panels.html",'''<section><h2>Thử nghiệm ba vòng · Chưa đạt</h2>
<p>Cả năm model đều xác nhận đúng 0/7 lượt ngày 18/12 sau ngưỡng. Forest dẫn đầu khi giữ riêng phiên trong tập phát triển. Kết quả trên ngày đo mới chưa đủ để sử dụng.</p>
<label>Chọn model &nbsp; <select id="choice"><option>Forest</option><option>MKL</option><option>Fisher</option><option>TCN</option><option>Pair</option></select></label>
<p>Top-1 là ứng viên đứng đầu. Chỉ xác nhận tên khi chênh lệch điểm giữa hai người đứng đầu vượt ngưỡng riêng của model.</p></section>
<section><h2>Ngày 18/12 · 7 lượt người quen</h2><p>Dương 2, Phúc 3 và Tài 2. Đã loại hai mẫu không khí.</p>
'''+panels[panels.index('<button id="knownRun"'):panels.index('<section><h2>Đối chứng')]+'''<section><h2>Kiểm tra phần mềm</h2>
<p>So sánh 650 điểm và 65 kết luận với kết quả Python trên 13 lượt.</p>
<button id="test">Kiểm thử model</button><div id="status" aria-live="polite"></div></section>
<footer>Chỉ dùng để nghiên cứu. Không dùng để xác thực danh tính.</footer>''')
ui=read("delta_assets/open_ui.js")
ui=ui.replace('el("run").onclick=()=>showGroup("table","trials");','').replace(',"table","result"',',"result"').replace('key+(group==="trials"?"dev":"")','key')
asset("open_ui.js",ui.replace('3600','650').replace('/360 ','/65 ').replace('15 cấu hình','5 cấu hình').replace("Điểm xét","Chênh lệch").replace("giá trị nhỏ hơn ngưỡng và không hòa điểm","chênh lệch lớn hơn ngưỡng"))
pack=read("pack_delta.py").replace("RoboNose_Delta","RoboNose_Multi").replace("delta_assets","multi_assets").replace('calibration_sha256','selection_sha256').replace('results/calibration','results/selection').replace("Calibration changed","Selection changed")
pack=pack[:pack.index('        for split in')]+'''        content["models"][key]=load(f"models/{key}.json")
'''+pack[pack.index('    for source in'):]
write("pack_multi.py",pack)
verify=read("verify_delta.js").replace("K_L3F36","Forest").replace(',["run","table",11]','').replace("3600","650").replace("195","65")
write("verify_multi.js",verify)
check=read("check_delta.py").replace("RoboNose_Delta","RoboNose_Multi").replace('verify_delta.js','verify_multi.js')
write("check_multi.py",check[:check.index("    for args in")]+'''    subprocess.run([sys.executable,"-B","-X","utf8","-m","unittest","-v","test_multi"],cwd=bundle/"classifier",check=True)
''')
