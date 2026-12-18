from pathlib import Path
import shutil

src=Path("RoboNose_10_OpenSet")
dst=Path("RoboNose_Delta")
def convert(s):
    for old,new in [("M15E","D30"),("M25","D60"),("m15e","d30"),("m25","d60"),("robonose.person.ten.1","robonose.person.delta.1"),(src.name,dst.name)]:
        s=s.replace(old,new)
    return s

def prepare():
    folder=dst/"classifier"
    if (folder/"responses.py").exists():
        raise FileExistsError("Delta already initialized. Use classifier/train.py and evaluate_external.py.")
    folder.mkdir(parents=True,exist_ok=True)
    for name in ("data","TEST_3_NGUOI","TEST_18_12"):
        if not (dst/name).exists():
            shutil.copytree(src/name,dst/name)
    for name in ("manifest.json","requirements.txt"):
        shutil.copyfile(src/"classifier"/name,folder/name)
    for file in (src/"classifier").glob("*.py"):
        code=convert(file.read_text(encoding="utf8"))
        if file.name=="model.py":
            code=code[:code.index("CONFIGS =")]+'''WINDOWS = {"D30": 30, "D60": 60}
CONFIGS = {key: [(f"delta{n}", "012345", 1.)] for key,n in WINDOWS.items()}


def features(key, signal):
    baseline, exposure = signal  # volts, ln(gas resistance), RH
    if baseline.shape != (60, 6) or exposure.shape != (120, 6):
        raise ValueError("Expected 60 baseline and 120 exposure samples")
    reference = baseline[-WINDOWS[key]:].mean(axis=0)
    corrected = exposure - reference
    return corrected.reshape(8, 15, 6).mean(axis=1).ravel()


def weights(key):
    return np.full(48, 1 / np.sqrt(48))


'''+code[code.index("def fit("):]
        if file.name=="train.py":
            code=code.replace("B00 là đối chứng chỉ dùng nền. ","").replace('        if key!="B00":\n','').replace("            save(f\"models/", "        save(f\"models/")
        (folder/file.name).write_text(code,encoding="utf8")

if __name__=="__main__":
    prepare()
