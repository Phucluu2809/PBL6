from prepare_delta import prepare,dst
prepare()
folder=dst/"classifier"
def change(name,*pairs):
    path=folder/(name+".py")
    code=path.read_text(encoding="utf8")
    for a,b in pairs:
        assert a in code,a
        code=code.replace(a,b)
    path.write_text(code,encoding="utf8")

p=folder/"model.py"
s=p.read_text(encoding="utf8")
s=s[:s.index("WINDOWS =")]+"from responses import CONFIGS, features\n\n\n"+s[s.index("def fit("):]
p.write_text(s.replace("weights(key)","(1/np.sqrt(x.shape[1]))"),encoding="utf8")
change("dataset",('    return tuple(traces), checksum','''    # Keep WAIT as a separate context. It is only used to form the PRE anchor.
    start=groups["EXPOSURE"][0]
    zero=float(rows[start]["mono_s"])
    if zero<=float(rows[groups["BASELINE"][-1]]["mono_s"]):
        raise ValueError("Reversed phase timestamps")
    pre=None
    try:
        window=[r for r in rows[:start] if r["phase"] in ("BASELINE","WAIT_EXPOSURE")
                and zero-30.000001<=float(r["mono_s"])<zero]
        times=[float(r["mono_s"]) for r in window]+[zero]
        if (24<=len(window)<=30 and np.all(abs(np.diff(times)-1)<=.1)
                and all(r["air_path_commanded"]=="SAMPLE" and r["profile_id"]==PROFILE
                        and float(r["pump_pwm_pct"])==80
                        and all(r[k].lower() in ("true","1") for k in FLAGS)
                        and all(r[c+"_status"]=="OK" for c in (*ANALOG,"bme688"))
                        and not any(k in r["quality_flags"] for k in ("ADC_LIMIT","NEGATIVE"))
                        for r in window)):
            v=np.asarray([[float(r[k]) for k in FIELDS] for r in window])
            if (np.isfinite(v).all() and (v[:,:5]>0).all() and (v[:,:4]<=5).all()
                    and (v[:,5]>=0).all() and (v[:,5]<=100).all()):
                v[:,4]=np.log(v[:,4])
                pre=v
    except (ValueError,TypeError,KeyError):
        pass
    return (*traces,pre), checksum'''))
for name in ("open_set","evaluate_external","test_open_set","test_classifier"):
    change(name, ('from dataset import','from responses import CONFIGS\nfrom dataset import'),
           ( '["D30","D60"]' if name=="test_open_set" else '("D30","D60")','CONFIGS'))
change("test_open_set",('("D30","D60")','CONFIGS'),
       ('                if group=="outside":','                if group=="outside" and k in ("D30","D60"):'))
s=(folder/"predict.py").read_text(encoding="utf8")
change("predict",(s[s.index("MODELS ="):s.index("def predict")],'''from responses import CONFIGS
MODELS = {key.lower()+("-dev" if split=="dev" else ""): f"{key}_{split}.json"
          for key in CONFIGS for split in ("dev","full")}


'''),('task="open_set_10",','pre_available=signal[2] is not None, task="open_set_10",'),
       ('Demo dùng d30-dev hoặc d60-dev','Demo dùng model có đuôi -dev'))
change("train",('for order,k in enumerate(keys,1):','for k in keys:\n        order=1+sum(results[t]["dev_session"]["metrics"]["correct"]>results[k]["dev_session"]["metrics"]["correct"] for t in keys)'))
change("evaluate_external",('        for r in sub:', '''        for key in CONFIGS:
            out=[r["outputs"][key] for r in sub]
            print(key, "top1", sum(p["top1"]==r["truth"] for p,r in zip(out,sub)),
                  "decision",sum(p["decision"]==("UNKNOWN" if g=="outside" else r["truth"]) for p,r in zip(out,sub)),
                  "rejected",sum(p["decision"]=="UNKNOWN" for p in out))
        for r in []:'''))
p=folder/"evaluate_external.py"
s=p.read_text(encoding="utf8")
p.write_text(s[:s.index("        for r in []:")]+s[s.index("    assert Counter"):],encoding="utf8")
