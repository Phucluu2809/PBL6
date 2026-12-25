"""Build the documentation and byte-verified delivery bundle."""
from build import (ROOT, OUT, SRC, PAIRED, MODELS, GROUPS, csv_rows, csv_write, write, render,
                   checksum, digest, package, code, shutil, sys, subprocess, zipfile)
from pathlib import Path
import tempfile

TIMELINE=render('TIMELINE.md')
BENCH=csv_rows(PAIRED/'models.csv')
DAYS=csv_rows(PAIRED/'by_day.csv')
PAIRS=csv_rows(PAIRED/'paired_trials.csv')
STRESS=csv_rows(ROOT/'runtime/j3_compare/summary.csv')
PSEUDO={name:f'ID{i:02d}' for i,name in enumerate(sorted({r[k] for r in PAIRS for k in ['truth','before','after']}),1)}
DEMO='''"""Run every installed RoboNose model on synthetic inputs."""
from importlib import import_module
import json

for folder in @MODULES@:
    api=import_module(folder)
    api.verify()
    result=api.demo()
    if result["correct"]!=result["total"]:
        raise RuntimeError(api.MODEL)
    print(json.dumps({k:result[k] for k in ("model","mode","correct","total")}))
'''


def metrics(model):
    return {r['group']:r for r in BENCH if r['model']==model}


def docs(dest,model):
    folder=dest/package(model)
    short,summary,arch=MODELS[model]
    stats=metrics(model)
    csv_write(folder/'results/summary.csv',[stats[g] for g in GROUPS])
    csv_write(folder/'results/by_day.csv',[r for r in DAYS if r['model']==model])
    details=[]
    for r in PAIRS:
        if r['group'] not in ('Nov_day','Dec_calibration','previous17') or r['model']!=model:continue
        details.append(dict(group=r['group'],day=r['test_date'],trial=f'Q{len(details)+1:03d}',
                            truth=PSEUDO[r['truth']],before=PSEUDO[r['before']],after=PSEUDO[r['after']],
                            change=r['change'],wait_s=r['wait_s']))
    assert len(details)==95 and sum(r['after']==r['truth'] for r in details)==int(stats['all95']['after'])
    csv_write(folder/'results/trials.csv',details)
    series={r['scenario']:r for r in STRESS if r['model']==model}
    delay=series['delay']['all11']
    shift=series.get('window')
    window=(f"Khi dịch riêng cửa sổ của chuẩn và mẫu thử trong ±5 giây, có {shift['all11']}/121 tổ hợp giữ đủ 11 lượt. Tình huống thấp nhất đúng {shift['worst']}/17."
            if shift else "Không chấm phép dịch riêng cửa sổ ±5 giây cho Onset vì dịch sớm sẽ trùng một phần dữ liệu của nhánh WAIT.")
    native=model.startswith('J3_')
    baseline=("Trước cắt dùng mã J3 gốc với 60 giây nền và 120 giây EXPOSURE đã ghi. Sau cắt dùng lịch 40–40–120. Khi giữ nguyên chuẩn, hai độ dài nền cho cùng mốc trung vị 30 giây cuối." if native else
              "Biến thể này được xây cho lịch mới. Để đối chiếu trước cắt, giữ 40 giây cuối nền, 40 giây đầu WAIT và dùng đủ 120 giây EXPOSURE đã ghi. Sau cắt, cửa sổ 120 giây bắt đầu đúng 40 giây sau đầu WAIT. Đây là phép thử đổi cửa sổ trên cùng thuật toán.")
    tie="J3 tiếp tục xét khoảng cách toàn cục nếu tổng margin bằng nhau." if native else "Biến thể này bỏ qua bước khoảng cách toàn cục."
    rows=[]
    for key,title in GROUPS.items():
        r=stats[key]
        rows.append(f"| {title} | {r['before']}/{r['n']} | {r['after']}/{r['n']} | {r['lost']} | {r['gained']} |")
    a=stats['all95']
    result=f"Trên 95 lượt, {model} đạt **{a['after_pct'].replace('.',',')}%** sau cắt. Trong {a['before']} lượt đúng ban đầu, {a['kept']} lượt vẫn đúng. Trên bộ 17 lượt, model đúng 12/17 sau cắt và không mất lượt nào trước đó đã nhận đúng."
    if model in ('Onset','Contrast','Motion'):
        result+=' Trọng số nhánh phụ đã được đổi về 10% sau khi xem bộ 17 lượt nên bộ này không phải phép đánh giá độc lập.'
    text=render('README.md',MODEL=model,PACKAGE=package(model),SUMMARY=summary,ARCH=arch,TIMELINE=TIMELINE,
                TIE=tie,BASELINE=baseline,ROWS='\n'.join(rows),RESULT=result,DELAY=delay,WINDOW=window,
                CAVEAT='Các cột kept, lost, gained và wrong_both lần lượt chỉ đúng cả hai, đúng thành sai, sai thành đúng và sai cả hai. Không cộng các tập con. Cần đánh giá trên phiên thu mới trước khi chọn model chính thức.')
    text=text.replace('Mã D, P, T, L lần lượt chỉ Dương, Phúc, Tài. ','')
    write(folder/'README.md',text)
    checksum(folder)
    return f"| [{model}]({package(model)}/README.md) | {short} | {a['before']}/95 → {a['after']}/95 | {stats['previous17']['before']}/17 → 12/17 | {delay}/36 |"


def assemble(dest):
    with zipfile.ZipFile(SRC.with_suffix('.zip')) as z:
        assert z.testzip() is None
        for f in z.namelist():
            assert (ROOT/'delivery'/f).read_bytes()==z.read(f)
    dest.mkdir()
    table=[]
    for model in MODELS:
        code(dest/package(model),model)
        table.append(docs(dest,model))
    imports='~~~python\n'+''.join('import '+package(m)+'\n' for m in MODELS)+'\nengine = robonose_j3_120\nprint(engine.demo()["correct"])\n~~~'
    write(dest/'TICH_HOP_WEB.md',render('WEB.md',IMPORTS=imports,TIMELINE=TIMELINE))
    write(dest/'README.md',render('ROOT.md',TABLE='\n'.join(table),TIMELINE=TIMELINE))
    write(dest/'demo_all.py',DEMO.replace('@MODULES@',repr(tuple(package(m) for m in MODELS))))
    shutil.copyfile(SRC/'requirements.txt',dest/'requirements.txt')
    csv_write(dest/'results.csv',[r for r in BENCH if r['group'] in GROUPS])
    checksum(dest)


def main():
    with tempfile.TemporaryDirectory(dir=ROOT/'runtime') as tmp:
        folder=Path(tmp)/OUT.name
        assemble(folder)
        stage=folder.with_suffix('.zip')
        with zipfile.ZipFile(stage,'x',compression=zipfile.ZIP_DEFLATED,compresslevel=9) as z:
            for path in sorted(folder.rglob('*')):
                if path.is_file():
                    assert path.suffix in {'.json','.md','.py','.txt','.csv'}
                    z.write(path,path.relative_to(folder.parent).as_posix())
        with zipfile.ZipFile(stage) as z:
            assert z.testzip() is None
            z.extractall(Path(tmp)/'test')
        check=Path(tmp)/'test'/OUT.name
        for file in folder.rglob('*'):
            if file.is_file():
                assert (check/file.relative_to(folder)).read_bytes()==file.read_bytes()
        subprocess.run([sys.executable,'-B','-X','utf8',str(Path(__file__).with_name('validate.py')),str(check)],check=True)
        assert not OUT.exists() and not OUT.with_suffix('.zip').exists()
        folder.rename(OUT)
        stage.rename(OUT.with_suffix('.zip'))
        print(OUT,digest(OUT.with_suffix('.zip')))


if __name__=='__main__':
    main()
