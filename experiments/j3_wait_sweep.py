"""Reproduce with web_model_python -B -m experiments.j3_wait_sweep. No device access."""
import csv
import json
from dataclasses import replace
from itertools import combinations
from statistics import median

import numpy as np

from experiments.j3_pair_cuts import (CAL, ROOT, build, read, encode, digest, sha, vote,
                                      write_table, matrix, session, THRESHOLD)

OUT = ROOT/"runtime/j3_wait_sweep"
TIMES = range(270,59,-30)


def lock(data,tasks):
    """Lock genuine pairs by native result only, before generating any new window."""
    entities = []
    for day,key,refs,expected in tasks:
        query = data[day,key][0]
        bank = {ref[0]:[data[day,ref][0]] for ref in refs}
        result = session.predict(session.enroll(bank,CAL),CAL,query)
        if expected and result["winner"] != expected:
            raise ValueError("Native replay differs from historical J3")
        genuine, = [k for k in refs if k[0]==key[0]]
        ref = data[day,genuine][0]
        entities.append(dict(day=day,query=key,ref=genuine,truth=key[0],
            original=result["winner"],selected=result["winner"]==key[0],
            both_Q2=min(query.quality.quality,ref.quality.quality)>=THRESHOLD,
            ref_uuid=ref.quality.uid,query_uuid=query.quality.uid,
            candidates=" ".join(refs)))
    assert len(entities)==17 and sum(t["selected"] for t in entities)==11
    return entities


def stream(key,a,p):
    m = read(p/"metadata.json")
    start, = [s["start_mono_s"] for s in m["intervals"] if s["phase"]=="WAIT_EXPOSURE"]
    with (p/"raw.csv").open(encoding="utf-8-sig",newline="") as f:
        rows = list(csv.DictReader(f))
    # Ranges relative to the measured WAIT transition (inclusive start, exclusive end).
    ms = np.array([round(float(r["mono_s"])*1000)-round(start*1000) for r in rows])
    idx = np.where((ms>=-60000)&(ms<210000))[0]
    np.testing.assert_array_equal(ms[idx]//1000,np.arange(-60,210))
    seq = [int(rows[i]["seq"]) for i in idx]
    if np.any(np.diff(seq)!=1) or np.any(abs(np.diff(ms[idx])-1000)>101):
        raise ValueError("Missing sample")
    r = [rows[i] for i in idx]
    for j,row in enumerate(r):
        allowed = ("BASELINE",) if j<60 else ("WAIT_EXPOSURE","EXPOSURE")
        if (row["phase"] not in allowed or row["trial_id"]!=a.quality.uid
                or row["boot_id"]!=a.boot or row["air_path_commanded"]!="SAMPLE"
                or float(row["pump_pwm_pct"])!=80 or row["profile_id"]!=session.CONFIG["profile"]):
            raise ValueError("Invalid measurement context")
    x = matrix(r)[:5]
    if not np.isfinite(x).all():
        raise ValueError("Invalid channel")
    np.testing.assert_array_equal(x[:,:60],a.signals[0])
    return x,dict(day=key[0],code=key[1],name=m["name"],uuid=a.quality.uid,
        raw_sha=a.quality.sha,folder=str(p.relative_to(ROOT)),wait_mono_s=start,
        first_seq=seq[0],last_seq=seq[-1],wait_rows=sum(v["phase"]=="WAIT_EXPOSURE" for v in r))


def plan(total,b):
    # Retain up to 120 actual signal seconds immediately before each deadline.
    # All time spent in WAIT is still sample contact. Never reach past the budget.
    contact=total-b
    if not 30<=b<=60 or not 30<=contact<=210:
        return None
    return b,max(0,contact-120),min(120,contact)


def features(data,streams,cuts):
    b,w,e=cuts
    result={}
    for k,(a,p) in data.items():
        prefix = streams[k][:,:60+w+e]
        baseline = prefix[:,60-b:60]
        active = prefix[:,60+w:]
        assert baseline.shape==(5,b) and active.shape==(5,e)
        result[k] = encode(replace(a,signals=(baseline,active)),e)
    return result


def evaluate(pairs,qvec,rvec,protocol,total,b,w,e,mixed):
    rows=[]
    for t in pairs:
        d,q=t["day"],t["query"]
        refs=t["candidates"].split()
        v=np.stack([rvec[d,k] for k in refs])
        winner,details=vote(qvec[d,q],v,[k[0] for k in refs],[sha(y.tobytes()) for y in v],CAL)
        if protocol=="native" and winner!=t["original"]:
            raise ValueError("Does not reproduce native enrollment")
        gaps=[float(m if left==t["ref"] else -m)
              for (left,right),m in zip(combinations(refs,2),details["margins"])
              if t["ref"] in (left,right)]
        rows.append(dict(**t,protocol=protocol,total=total,base=b,skip_contact=w,
            signal=e,old_refs=mixed,prediction=winner,correct=winner==t["truth"],
            min_margin=min(gaps),wins=sum(g>0 for g in gaps),opponents=len(gaps)))
    return rows


def summarize(rows):
    def sub(group):
        return f"{sum(r['correct'] for r in group)}/{len(group)}"
    g=[r for r in rows if r["selected"]]
    z=rows[0]
    return dict(**{k:z[k] for k in ("protocol","total","base","skip_contact","signal","old_refs")},
        retained=sum(r["correct"] for r in g),selected=len(g),
        pct=round(100*sum(r["correct"] for r in g)/len(g),2),
        strict=sub([r for r in g if r["both_Q2"]]),all_queries=sub(rows),
        test=sub([r for r in g if r["day"]==18]),hardware21=sub([r for r in g if r["day"]==21]),
        wins=sum(r["wins"] for r in g),opponents=sum(r["opponents"] for r in g),
        median_margin=round(median(r["min_margin"] for r in g),5),
        lost=" ".join(f"{r['day']}/{r['query']}" for r in g if not r["correct"]))


def stability(data,streams,pairs,base=50,center=40):
    # Explore displacement of the 120 s window, independently for enrollment
    # and query. These are correlated repeats, not additional trials.
    starts = sorted(set(range(center-5,center+6)) | {center-10,center+10})
    variants={s:features(data,streams,(base,s,120)) for s in starts if s<=90}
    detail=[]
    scores=[]
    for w1,rv in variants.items():
        for w2,qv in variants.items():
            rows=evaluate(pairs,qv,rv,"offset",base+w2+120,base,w2,120,False)
            for r in rows:
                r["ref_start"]=w1
                r["query_start"]=w2
            detail.extend(rows)
            scores.append(dict(ref_start=w1,query_start=w2,**summarize(rows)))
    return detail,scores


def chart(summary,offsets):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.patches import Rectangle
    fig=plt.figure(figsize=(13.4,8.1),facecolor="white")
    ink,teal,gray="#152e45","#006b60","#425e70"
    def text(x,y,label,size=11,color=ink,bold=False):
        fig.text(x,y,label,fontsize=size,weight="bold" if bold else "normal",color=color)
    text(.045,.945,"ROBONOSE    /    J3 • 55 ĐOẠN    /    04, 18, 19 VÀ 21 THÁNG 12",11,teal,True)
    text(.045,.882,"3 phút 30 giây giữ được cả 11 cặp khi cắt đồng bộ",23,ink,True)
    text(.045,.84,"Đã khóa 11 lượt J3 nhận đúng trong 17 lượt ban đầu. Mỗi ô cho biết còn giữ đúng bao nhiêu lượt trong 11 lượt đó.",11,gray)
    a=fig.add_axes([.09,.315,.54,.415])
    b=fig.add_axes([.721,.412,.24,.29])
    def cell(ax,x,y,n,highlight):
        color={11:teal,10:"#b4e1d6",9:"#dfefeb",8:"#faead2",7:"#fbd4ae"}.get(n,"#f5b496")
        ax.add_patch(Rectangle((x-.48,y-.485),.96,.97,facecolor=color,
                              edgecolor=ink if highlight else "none",lw=2))
        ax.text(x,y,str(n),fontsize=12,weight="bold",ha="center",va="center",
                color="white" if n==11 else ink)
    text(.045,.775,"01    Thời gian đến kết quả, chưa tính hồi phục",14,ink,True)
    text(.673,.775,"02    Dịch cửa sổ chấm của J3",14,ink,True)
    text(.675,.736,"Giây sau đầu WAIT • nền 50s • chấm 120s",10,gray)
    for ax,xx,yy in ((a,list(range(30,61,5)),list(TIMES)),(b,[30,35,40,45,50],[30,35,40,45,50])):
        ax.set_xlim(-.5,len(xx)-.5)
        ax.set_ylim(len(yy)-.5,-.5)
        ax.set_xticks(range(len(xx)),[str(t) for t in xx])
        ax.set_yticks(range(len(yy)),[f"{t//60}:{t%60:02}" if ax is a else str(t) for t in yy])
        ax.spines[:].set_visible(False)
        ax.tick_params(length=0,pad=7,colors=gray)
    a.set_xlabel("Số giây lấy nền",labelpad=9,color=gray)
    b.set_xlabel("Bắt đầu chấm mẫu thử (s)",labelpad=8,color=gray)
    b.set_ylabel("Mẫu chuẩn (s)",labelpad=6,color=gray)
    for r in summary:
        if r["protocol"]=="timed" and not r["old_refs"]:
            cell(a,(r["base"]-30)//5,(270-r["total"])//30,r["retained"],
                 r["base"]==50 and r["total"]==210)
    for r in offsets:
        if r["base"]!=50 or r["query_start"]%5 or r["ref_start"]%5:
            continue
        cell(b,(r["query_start"]-30)//5,(r["ref_start"]-30)//5,r["retained"],
             r["query_start"]==r["ref_start"]==40)
    text(.675,.29,"Mỗi ô dùng lại cùng 11 lượt.",10,gray)
    text(.675,.262,"Đổi mốc lấy tín hiệu có thể làm đổi dự đoán.",10,gray)
    text(.045,.18,"Cách đọc ô viền đậm",13,ink,True)
    text(.045,.14,"50 giây nền + 40 giây đã đặt mẫu + 120 giây để chấm. Tính trên cả 17 lượt, J3 đúng 12/17. Dùng chuẩn gốc thì đúng 10/17.",10.5,ink)
    text(.045,.098,"Bảng trái giữ tối đa 120 giây tín hiệu gần thời điểm trả kết quả. Ô trống là cấu hình không đủ dữ liệu trong giới hạn đã đặt.",10,gray)
    text(.045,.064,"Đây là thử nghiệm hồi cứu với chuẩn cố định. Chỉ ngày 21/12 đã xác nhận đặt mẫu ngay đầu WAIT. Chưa thử trên thiết bị.",10,gray)
    fig.savefig(OUT/"wait_sweep.png",dpi=135)
    plt.close(fig)


def main():
    data,tasks,_=build()
    pairs=lock(data,tasks)
    streams,manifest={},[]
    for k,(a,p) in sorted(data.items()):
        streams[k],info=stream(k,a,p)
        manifest.append(info)
    test_ids={r["uuid"] for r in manifest if r["day"]==18}
    test=[]
    for p in sorted((ROOT/"data/test").rglob("metadata.json")):
        m=read(p)
        test.append(dict(name=m.get("name"),uuid=m["trial_id"],included=m["trial_id"] in test_ids))
    assert sum(r["included"] for r in test)==len(test_ids)==7
    orig={k:encode(a,120) for k,(a,p) in data.items()}
    trial_rows=evaluate(pairs,orig,orig,"native",270,60,90,120,False)
    summary=[summarize(trial_rows)]
    for total in TIMES:
        for base in range(60,29,-5):
            cut=plan(total,base)
            if not cut:
                continue
            b,w,e=cut
            vec=features(data,streams,cut)
            for mixed in (False,True):
                rows=evaluate(pairs,vec,orig if mixed else vec,"timed",total,b,w,e,mixed)
                trial_rows.extend(rows)
                summary.append(summarize(rows))
    detail,offsets=stability(data,streams,pairs)
    detail4,offsets4=stability(data,streams,pairs,35,85)
    detail.extend(detail4)
    offsets.extend(offsets4)
    # Control: keep the original WAIT transition and shorten only the tail.
    for total in (240,210,180):
        e=total-150
        vec=features(data,streams,(60,90,e))
        rows=evaluate(pairs,vec,vec,"fixed_wait",total,60,90,e,False)
        trial_rows.extend(rows)
        summary.append(summarize(rows))
    assert all(digest(p/"raw.csv")==a.quality.sha for a,p in data.values())
    OUT.mkdir(parents=True,exist_ok=True)
    for name,rows in (("manifest",manifest),("data_test",test),("locked",pairs),
                      ("predictions",trial_rows),("summary",summary),("offsets",offsets),
                      ("offset_details",detail)):
        write_table(OUT/(name+".csv"),rows)
    chart(summary,offsets)
    for base,center in [(35,85),(50,40)]:
        grid=[r for r in offsets if r["base"]==base and
              max(abs(r[k]-center) for k in ("ref_start","query_start"))<=5]
        assert len(grid)==121
        print(base,center,sum(r["retained"]==11 for r in grid),len(grid))
    return trial_rows,summary


if __name__=="__main__":
    main()
