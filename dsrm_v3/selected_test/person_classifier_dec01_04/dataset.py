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
DAYS = tuple(f"2026-12-{i:02d}" for i in range(1, 5))
PEOPLE = dict(anh="Anh", chau="Châu", duong="Dương", huy="Huy", phuc="Phúc",
              son="Sơn", tai="Tài", toan="Toàn", tuan="Tuấn")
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


def label(name):
    found = re.fullmatch(r"([a-z]+)_(phongtai|(?:dangky|xacminh)_\d+)", name.casefold().strip())
    if not found or found[1] not in PEOPLE:
        raise ValueError(f"Unknown label {name!r}")
    return PEOPLE[found[1]]


def read_trial(path, use_recovery=True):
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
    for phase, n in (("BASELINE", 60), ("EXPOSURE", 120), ("RECOVERY", 60)):
        if phase == "RECOVERY" and not use_recovery:
            continue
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
    return tuple(traces), checksum


def manifest():
    included, excluded = [], []
    for day in DAYS:
        for p in sorted((DATA / day).rglob("trials/*/metadata.json")):
            m = json.loads(p.read_text(encoding="utf-8-sig"))
            name = m["name"] or ""
            item = dict(uuid=m["trial_id"], session=m["session_id"], day=day,
                        time=m["started_at"], source=p.parent.relative_to(DATA).as_posix(),
                        sha256=digest((p.parent / "raw.csv").read_bytes()), metadata_sha256=digest(p.read_bytes()))
            if item["time"][:10] != day:
                raise ValueError("Date mismatch")
            if m["status"] != "COMPLETE" or m["mode"] != "HARDWARE":
                reason = m["status"] + "/" + m["mode"]
            elif m["export_finalized"] is not True:
                reason = "not_finalized"
            elif name.casefold() == "kk_phongtai":
                reason = "air_control"
            else:
                item.update(person=label(name), split="test" if "_xacminh_" in name.casefold() else "dev")
                included.append(item)
                continue
            excluded.append(dict(item, reason=reason))
    included.sort(key=lambda x: x["time"])
    for k in ("uuid", "sha256"):
        if len(set(i[k] for i in included)) != len(included):
            raise ValueError(f"Repeated {k}")
    for person in PEOPLE.values():
        group = [i for i in included if i["person"] == person]
        group[-1]["split"] = "test"
    if Counter(i["split"] for i in included) != {"test": 10, "dev": 34} or len(excluded) != 6:
        raise ValueError("Dataset changed: audit the inventory again")
    return dict(included=included, excluded=excluded)


def dataset(split="dev"):
    doc = load("manifest.json")
    if doc != manifest():
        raise ValueError("Input changed since inventory")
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


if __name__ == "__main__":
    inv = manifest()
    if (ROOT / "manifest.json").exists() and load("manifest.json") != inv:
        raise ValueError("Existing inventory differs")
    save("manifest.json", inv)
    dev, signals = dataset()
    print(Counter(i["person"] for i in dev), "development trials")
    print(Counter(i["reason"] for i in inv["excluded"]), "excluded")
