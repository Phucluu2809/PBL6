"""CLI for this model only. The Python integration API is in api.py."""
import argparse
import csv
from importlib import import_module
import json
from pathlib import Path
import sys

folder=Path(__file__).resolve().parent
if not __package__:
    sys.path.insert(0,str(folder.parent))
api=import_module((__package__ or folder.name)+".api")


def main():
    parser=argparse.ArgumentParser(description=api.MODEL+" • RoboNose 40-40-120")
    actions=parser.add_subparsers(required=True,dest="action")
    actions.add_parser("demo")
    actions.add_parser("verify")
    actions.add_parser("check").add_argument("folders",nargs="+",type=Path)
    for action in ("enroll","predict","compare","preview"):
        cmd=actions.add_parser(action)
        if action in ("enroll","compare"):
            cmd.add_argument("--ref",nargs=2,action="append",metavar=("TEN","THU_MUC"),required=True)
        else:
            cmd.add_argument("--session",type=Path,required=True)
        if action=="enroll":
            cmd.add_argument("--save",type=Path,required=True)
        elif action=="preview":
            cmd.add_argument("--snapshot",type=Path,required=True)
        else:
            cmd.add_argument("--query",action="append",type=Path,required=True)
            cmd.add_argument("--expect",action="append")
    args=parser.parse_args()
    if args.action=="demo":
        return api.demo()
    if args.action=="verify":
        return api.verify()
    if args.action=="check":
        return dict(model=api.MODEL,samples=[api.check(p) for p in args.folders])
    if args.action in ("enroll","compare"):
        banks={}
        for label,path in args.ref:
            banks.setdefault(label.strip(),[]).append(path)
        state=api.enroll(banks)
    else:
        state=api.load(args.session)
    selected=state["body"]["base"]["body"]["selected"]
    out=dict(model=api.MODEL,selected=selected)
    if args.action=="enroll":
        api.save(state,args.save)
        return dict(out,saved=str(args.save))
    if args.action=="preview":
        return api.preview(state,json.loads(args.snapshot.read_bytes()))
    if args.expect and (len(args.expect)!=len(args.query) or any(k not in selected for k in args.expect)):
        raise ValueError("Dùng một --expect cho từng --query theo thứ tự và đúng tên đã đăng ký.")
    seen=set()
    out["queries"]=[]
    for p in args.query:
        t=api.session.load(p)
        if t.quality.uid in seen or t.signal_id in seen:
            raise ValueError("Trùng mẫu thử.")
        seen.update((t.quality.uid,t.signal_id))
        out["queries"].append(api.predict(state,t))
    if args.expect:
        for q,name in zip(out["queries"],args.expect):
            q["expected"]=name
        out.update(correct=sum(q["winner"]==q["expected"] for q in out["queries"]),total=len(args.expect))
    return out


if __name__=="__main__":
    try:
        print(json.dumps(main(),ensure_ascii=False,allow_nan=False,indent=2))
    except (ValueError,KeyError,TypeError,OSError,csv.Error) as error:
        sys.exit("Không chạy được. "+str(error))
