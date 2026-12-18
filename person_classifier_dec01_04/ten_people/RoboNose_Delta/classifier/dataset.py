"""RoboNose read-only dataset-v1 loader. Inference never consumes label fields."""
import csv
import hashlib
import io
import json
import re
from collections import Counter
from pathlib import Path
from uuid import UUID

import numpy as np

ROOT = Path(__file__).resolve().parent
DATA = ROOT.parent / "data"
ANALOG = ("tgs2602", "mq3_1", "mq135_2", "mq3_2")
FIELDS = tuple(c + "_voltage_v" for c in ANALOG) + ("gas_resistance_ohm", "humidity_pct")
FLAGS = tuple(p + s for p in (*ANALOG, "bme688") for s in ("_valid", "_fresh")) + (
    "gas_valid", "heater_stable", "new_data")
PROFILE = "s3_bringup_300_100_t2h2p4.v1"
SCHEMA = "robonose.dataset.v1"


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def save(path, obj):
    path = ROOT / path
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = path.with_suffix(".tmp")
    temp.write_text(json.dumps(obj, ensure_ascii=False, indent=2, allow_nan=False) + "\n", encoding="utf8")
    temp.replace(path)


def load(path):
    return json.loads((ROOT / path).read_text(encoding="utf-8-sig"))


# Aliases from scripts/clean_with_v3.py and models_v2/improve.py.
GROUPS = {
    "Anh": "anh_phongtai", "Huy": "huy_phongtai", "Cúc": "cuc cuc_phongtai", "Quốc": "quoc_f209",
    "Dương": "duong aduong duong_ktx duong_phongtai duong_e205 anhduong_warn_phongtai duong_cf_ktx",
    "Phúc": "phucluu phucluu_e304 phuc_f209 phuc_phongtai phuc_cf_phongtai",
    "Tài": "tai tai&cf taivscf tai_cf tai_phongtai tai_e205 tai_e304 tai_f209",
    "Châu": "chau chau_phongtai", "Lam": "lam lam_phongtai", "Sơn": "son son_phongtai",
    "Tan": "tan tan_phongtai tan_cf_phongtai", "Tuấn": "tuan tuan_phongtai",
    "Toàn": "toan toan_phongtai toan_cf_phongtai toan_muikhakila_phongtai",
}
ALIASES = {alias: who for who, names in GROUPS.items() for alias in names.split()}


def label(name):
    key = name.strip().casefold()
    reg = re.fullmatch(r"(duong|phuc|tai)_(?:dangky|xacminh)_\d+", key)
    if reg:
        return {"duong":"Dương", "phuc":"Phúc", "tai":"Tài"}[reg[1]]
    return ALIASES[key]


def read_trial(path):
    path = Path(path)
    if path.name == "raw.csv":
        path = path.parent
    m = json.loads((path / "metadata.json").read_text(encoding="utf-8-sig"))
    if (m["schema"] != SCHEMA or m["mode"] != "HARDWARE" or m["status"] != "COMPLETE"
            or m["export_finalized"] is not True):
        raise ValueError("Expected finalized COMPLETE HARDWARE dataset v1")
    cfg = m["config"]
    if (cfg["channel_map"] != {f"A{i}": a for i, a in enumerate(ANALOG)}
            or cfg["ads_lsb_v"] != .0001875 or cfg["divider_factor"] != 1 or cfg["sampling_hz"] != 1):
        raise ValueError("Incompatible ADC mapping or sampling rate")
    UUID(m["trial_id"])
    UUID(m["session_id"])
    raw = (path / "raw.csv").read_bytes()
    checksum = digest(raw)
    if m.get("raw_sha256", checksum) != checksum:
        raise ValueError("Raw checksum mismatch")
    rows = list(csv.DictReader(io.StringIO(raw.decode("utf-8-sig"))))
    groups = {}
    for i, r in enumerate(rows):
        if any(r[key] != m[key] for key in ("trial_id", "session_id", "schema", "mode")):
            raise ValueError("Mixed trial, session or schema")
        groups.setdefault(r["phase"], []).append(i)
    traces = []
    previous = -1
    for phase, n in (("BASELINE", 60), ("EXPOSURE", 120)):
        ix = groups.get(phase, [])
        if len(ix) != n or ix[0] <= previous or ix[-1] - ix[0] != n - 1:
            raise ValueError(f"Expected {n} consecutive points for {phase}")
        previous = ix[-1]
        part = [rows[i] for i in ix]
        times = np.array([float(r["mono_s"]) for r in part])
        if not np.isfinite(times).all() or np.any(abs(np.diff(times) - 1) > .1):
            raise ValueError(f"Invalid sampling interval in {phase}")
        route = "FILTERED_AIR" if phase == "RECOVERY" else "SAMPLE"
        for r in part:
            if (r["profile_id"] != PROFILE or float(r["pump_pwm_pct"]) != 80
                    or r["air_path_commanded"] != route):
                raise ValueError(f"Profile, pump or route mismatch in {phase}")
            if (not all(r[k].lower() in ("true", "1") for k in FLAGS)
                    or any(r[p + "_status"] != "OK" for p in (*ANALOG, "bme688"))
                    or any(k in r["quality_flags"] for k in ("ADC_LIMIT", "NEGATIVE"))):
                raise ValueError(f"Invalid sample in {phase}, seq {r['seq']}")
        trace = np.array([[float(r[k]) for k in FIELDS] for r in part])
        if (not np.isfinite(trace).all() or (trace[:, :5] <= 0).any()
                or (trace[:, :4] > 5).any() or (trace[:, 5] < 0).any() or (trace[:, 5] > 100).any()):
            raise ValueError(f"Invalid values in {phase}")
        trace[:, 4] = np.log(trace[:, 4])
        traces.append(trace)
    # Keep WAIT as a separate context. It is only used to form the PRE anchor.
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
    return (*traces,pre), checksum


def validate(doc):
    items = doc['included']
    if any(len(set(i[k] for i in items)) != len(items) for k in ('uuid','sha256')):
        raise ValueError('Duplicate trials')
    for i, row in enumerate(items, 1):
        if row['source'] != f'{i:03d}' or not '2026-11-01' <= row['day'] <= '2026-12-04':
            raise ValueError('Invalid source or date')
        meta = (DATA / row['source'] / 'metadata.json').read_bytes()
        m = json.loads(meta)
        if (digest(meta) != row['metadata_sha256'] or m['trial_id'] != row['uuid']
                or m['started_at'] != row['time'] or m['session_id'] != row['session']
                or label(m['name']) != row['person']):
            raise ValueError('Metadata mismatch')


def dataset(split="dev"):
    doc = load("manifest.json")
    validate(doc)
    items = [i for i in doc["included"] if split == "all" or i["split"] == split]
    signals = []
    for i in items:
        try:
            values, checksum = read_trial(DATA / i["source"])
        except Exception as exc:
            raise ValueError(f"{i['uuid']} {exc}") from exc
        if checksum != i["sha256"]:
            raise ValueError("Raw file changed")
        signals.append(values)
    return items, signals


