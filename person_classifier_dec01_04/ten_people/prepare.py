from pathlib import Path
import json, hashlib, collections

ROOT = Path(__file__).resolve().parent
OLD = ROOT.parent / "nov_dec"
SOURCE = OLD / "RoboNose_11_12_2026"
NAME = "RoboNose_10_nguoi"
BUNDLE = ROOT / NAME
ENGINE = BUNDLE / "classifier"
TEST = BUNDLE / "TEST_3_NGUOI"


def put(p, data):
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_bytes(data if isinstance(data,bytes) else data.encode("utf8"))


def read(p):
    return p.read_text(encoding="utf-8-sig")


def doc(x):
    return json.dumps(x,ensure_ascii=False,indent=2)+"\n"


def cohort():
    inv=json.loads(read(SOURCE/"classifier/manifest.json"))
    counts=collections.Counter(t["person"] for t in inv["included"])
    withheld=sorted(counts,key=counts.get)[:3]
    assert [counts[k] for k in withheld]==[1,2,3]
    assert withheld==["Quốc","Cúc","Anh"]
    names=dict(zip(withheld,["Quoc","Cuc","Anh"]))
    freq=collections.Counter()
    known=[]; unseen=[]
    for row in inv["included"]:
        src=SOURCE/"data"/row["source"]
        person=row["person"]
        if person in withheld:
            freq[person]+=1
            row.update(split="outside",source=f"{names[person]}/Luot_{freq[person]:02d}")
            dst=TEST/row["source"]
            unseen.append(row)
        else:
            row["source"]=f"{len(known)+1:03d}"
            dst=BUNDLE/"data"/row["source"]
            known.append(row)
        for file,k in [("raw.csv","sha256"),("metadata.json","metadata_sha256")]:
            body=(src/file).read_bytes()
            if hashlib.sha256(body).hexdigest()!=row[k]:raise ValueError(src)
            put(dst/file,body)
    for k in ["person","uuid","sha256"]:
        assert set(row[k] for row in known).isdisjoint(row[k] for row in unseen)
    print(len(known),collections.Counter(t["split"] for t in known),len(set(t['session'] for t in known)))
    print([(r['person'],r['time'][:16]) for r in known if r['split']=='test'])
    print(collections.Counter(t['day'][:7] for t in known))
    put(ENGINE/"manifest.json",doc(dict(included=known,excluded=inv["excluded"],duplicates=inv["duplicates"])))
    put(TEST/"manifest.json",doc(dict(held_out=unseen)))
    for name in ["model.py","dataset.py","predict.py","train.py","test_classifier.py"]:
        s=read(SOURCE/"classifier"/name)
        s=s.replace("person.nov_dec.1","person.ten.1").replace("closed_set_13","closed_set_10")
        s=s.replace("13 người","10 người").replace("139 lượt","135 lượt").replace("13 lượt","11 lượt")
        s=s.replace("(152,49,72)","(146,49,72)").replace(")),13)",")),10)").replace("rows),108)","rows),105)").replace("rows),35)","rows),34)").replace("152 if split==\"full\" else 139","146 if split==\"full\" else 135")
        put(ENGINE/name,s)
    print("Short recovery",sum(t["recovery_rows"]<60 for t in known))


if __name__=="__main__":
    cohort()
