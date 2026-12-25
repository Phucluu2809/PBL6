"""Command line for the offline six-way comparison."""
import argparse
import csv
import hashlib
import json
from pathlib import Path
import sys
import numpy as np
from j3 import session
from j3.profile import PROFILE
from variants import MODELS, enroll, predict


def demo():
    rng=np.random.default_rng(40)
    def make(i,j):
        center=np.array([1100.,650.,890.,1650.,100000.])
        noise=np.array([.35,.4,.4,.5,80.])
        b=center+rng.normal(size=(40,5))*noise
        shape=1-np.exp(-np.arange(1,161)[:,None]/25)
        shift=np.array([[40,-10,12,-35,1800],[-32,12,-18,41,-1700],[8,30,33,15,3100]])[i]
        e=center+shape*shift*(1+j/30)+rng.normal(size=(160,5))*noise
        uid=f"sim-{i}-{j}"
        t=session.from_arrays(b,e[40:],"SIM",uid,uid,"SIM",0,200)
        t.wait=e[:40].T
        return t
    labels="ABC"
    record=enroll({k:[make(i,0),make(i,1)] for i,k in enumerate(labels)})
    return evaluate(record,[(k,make(i,2)) for i,k in enumerate(labels)],list(labels))


def ranking(correct,total):
    return [dict(rank=1+sum(n>correct[m] for n in correct.values()),model=m,
                 correct=correct[m],total=total,percent=round(100*correct[m]/total,2))
            for m in sorted(correct,key=correct.get,reverse=True)]


def evaluate(record,trials,expected):
    selected=record["body"]["base"]["body"]["selected"]
    if expected and (len(expected)!=len(trials) or any(k not in selected for k in expected)):
        raise ValueError("Ghi --expect cho từng --query theo thứ tự, dùng đúng tên đã đăng ký.")
    results=[]
    seen=set()
    for i,(path,t) in enumerate(trials):
        if t.signal_id in seen or t.quality.uid in seen:
            raise ValueError("Trùng mẫu thử.")
        seen.update((t.signal_id,t.quality.uid))
        row=dict(folder=str(path),**predict(record,t))
        if expected:
            row["expected"]=expected[i]
        results.append(row)
    out=dict(selected=selected,queries=results)
    if expected:
        out["correct"]={m:sum(q["models"][m]["winner"]==q["expected"] for q in results) for m in MODELS}
        out["ranking"]=ranking(out["correct"],len(results))
    return out


def table(out):
    names=out["models"]
    lines=[["Lượt","Thật",*names,"Q"]]
    for i,q in enumerate(out["queries"],1):
        lines.append([str(i),q.get("expected","-"),*[q["models"][m]["winner"] for m in names],
                      str(q["Q"])+("*" if q["weak"] else "")])
    if "correct" in out:
        lines.append(["Đúng","",*[str(out["correct"][m])+"/"+str(len(out["queries"])) for m in names],""])
    widths=[max(map(len,col)) for col in zip(*lines)]
    print(out["action"],"40-40-120")
    for line in lines:
        print("  ".join(x.ljust(w) for x,w in zip(line,widths)))
    for i,q in enumerate(out["queries"],1):
        print(i,q["folder"])
    weak=[k for k,info in out["selected"].items() if info["weak"]]
    if weak:
        print("Chuẩn yếu (Q < 2)",", ".join(weak))
    if any(q["weak"] for q in out["queries"]):
        print("* Mẫu thử yếu (Q < 2)")
    if "ranking" in out:
        print("\nXếp hạng theo số lượt đúng trong lần chạy này")
        for row in out["ranking"]:
            print("#{rank}  {model:10} {correct}/{total}  {percent:.2f}%".format(**row))


def verify():
    root=Path(__file__).resolve().parent
    lines=(root/"SHA256SUMS.txt").read_text(encoding="utf8").splitlines()
    for line in lines:
        checksum,name=line.split("  ",1)
        if hashlib.sha256((root/name).read_bytes()).hexdigest()!=checksum:
            raise ValueError(f"Sai SHA-256 ở {name}.")
    return dict(status="OK",checked=len(lines))


def main():
    ap=argparse.ArgumentParser(description="So sánh 4 biến thể với J3 55 và 120 đoạn")
    sub=ap.add_subparsers(dest="action",required=True)
    sub.add_parser("verify")
    sub.add_parser("check").add_argument("folders",type=Path,nargs="+")
    for action in ("compare","enroll","predict","demo"):
        cmd=sub.add_parser(action)
        if action in ("compare","enroll"):
            cmd.add_argument("--ref",action="append",nargs=2,metavar=("TEN","THU_MUC"),required=True)
        if action=="enroll":
            cmd.add_argument("--save",type=Path,required=True)
            continue
        if action=="predict":
            cmd.add_argument("--session",type=Path,required=True)
        if action!="demo":
            cmd.add_argument("--query",action="append",type=Path,required=True)
            cmd.add_argument("--expect",action="append",help="Tên thật, theo thứ tự --query")
        cmd.add_argument("--json",action="store_true",help="In chi tiết dạng JSON")
        cmd.add_argument("--out",type=Path,help="Lưu chi tiết JSON vào file mới")
    args=ap.parse_args()
    out=dict(profile=PROFILE,models=MODELS,action=args.action)
    if args.action=="verify":
        out.update(verify())
    elif args.action=="demo":
        out.update(demo())
    elif args.action=="check":
        out["samples"]=[dict(folder=str(p),**session.quality_info(session.load(p))) for p in args.folders]
    else:
        if args.action=="predict":
            record=session.read_json(args.session)
        else:
            banks={}
            for label,p in args.ref:
                banks.setdefault(label.strip(),[]).append(session.load(p))
            record=enroll(banks)
        if args.action=="enroll":
            content=json.dumps(record,ensure_ascii=False,allow_nan=False)
            with args.save.open("x",encoding="utf8") as f:
                f.write(content)
            out.update(saved=str(args.save),selected=record["body"]["base"]["body"]["selected"])
        else:
            out.update(evaluate(record,[(p,session.load(p)) for p in args.query],args.expect))
    content=json.dumps(out,ensure_ascii=False,allow_nan=False,indent=2)
    if getattr(args,"out",None):
        with args.out.open("x",encoding="utf8") as f:
            f.write(content)
    if "queries" in out and not args.json:
        table(out)
    else:
        print(content)


if __name__=="__main__":
    try:
        main()
    except FileExistsError:
        sys.exit("Tệp đã tồn tại. Chọn tên khác để tránh ghi đè.")
    except (ValueError,KeyError,TypeError,OSError,csv.Error) as e:
        sys.exit("Không chạy được. Kiểm tra cấu hình và dữ liệu. "+str(e))
