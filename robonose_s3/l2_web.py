"""Read-only J3 test bench for exports and a snapshot after EXPOSURE."""
import json
from pathlib import Path
import subprocess
import sys
import threading

ROOT = Path(__file__).resolve().parents[1]
MODEL = ROOT / "delivery/RoboNose_J3_55"
BUSY = threading.Lock()


def read(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def catalog():
    root = (ROOT / "data").resolve()
    rows, folders = {}, {}
    history = ROOT / "runtime/session_quality/results.json"
    preset = {}
    if history.exists():
        for day in read(history).values():
            for name, group in zip(("Dương", "Phúc", "Tài"), day["prior"]):
                for key in group:
                    preset[day["ids"][key]] = name
            for key in day["groups"]["L2"]["queries"]:
                preset[day["ids"][key]] = "?"
    for path in sorted(root.rglob("metadata.json")):
        try:
            folder = path.parent.resolve()
            if not folder.is_relative_to(root) or not (folder / "raw.csv").is_file():
                continue
            if any((folder / f).is_symlink() for f in ("metadata.json", "raw.csv")):
                continue
            m = read(path)
            if (m.get("mode") != "HARDWARE" or m.get("status") != "COMPLETE"
                    or m.get("export_finalized") is not True or m.get("schema") != "robonose.dataset.v1"):
                continue
            uid = m["trial_id"]
            rows[uid] = dict(id=uid, session=m["session_id"], name=m.get("name") or folder.name,
                             time=m["started_at"], start=m["started_mono_s"], preset=preset.get(uid))
            folders[uid] = str(folder)
        except (OSError, KeyError, TypeError, ValueError, AttributeError):
            continue
    return sorted(rows.values(), key=lambda r: r["time"], reverse=True), folders


def live_input(session, uid=None):
    """Keep raw rows on the server. Use the published snapshot, never writer files."""
    snap = session.snapshot() if session is not None else {}
    trial = snap.get("trial") or {}
    phase = snap.get("phase")
    current = trial.get("trial_id")
    ready = (snap.get("mode") == "HARDWARE" and not snap.get("fault") and current
             and phase in ("WAIT_RECOVERY","RECOVERY","WAIT_FINISH","WAIT_NAME")
             and trial.get("status") in ("ACTIVE","COMPLETE"))
    # The final measurement may still be in flight when the phase event arrives.
    exposure = next((x for x in trial.get("intervals",[]) if x["phase"]=="EXPOSURE"),None)
    if ready and exposure and exposure.get("end_mono_s") is not None:
        elapsed = snap["now"] - exposure["end_mono_s"]
        ready = elapsed>=1 or sum(r.get("trial_id")==current and r.get("phase")=="EXPOSURE"
                                  for r in snap.get("history",())) >= round(
                                      exposure["end_mono_s"]-exposure["start_mono_s"])
    if uid is None:
        return dict(phase=phase, trial_id=current, ready=bool(ready))
    if not ready or uid != current:
        raise ValueError("Lượt đã đổi hoặc chưa kết thúc Exposure.")
    rows = [r for r in snap.get("history", ()) if r.get("trial_id")==uid
            and r.get("phase") in ("BASELINE","EXPOSURE")]
    if not rows or not trial.get("intervals"):
        raise ValueError("Bộ nhớ chưa có đủ dữ liệu của lượt này.")
    meta = dict(trial,session_id=rows[0]["session_id"],rows=len(rows),
                finished_mono_s=snap["now"])
    return meta,rows


def evaluate(payload, session=None):
    segments = payload.get("segments")
    if type(segments) is not int or not 6 <= segments <= 120:
        raise ValueError("Chọn số đoạn từ 6 đến 120.")
    choices = payload.get("choices")
    if not isinstance(choices, dict) or not choices:
        raise ValueError("Chưa chọn mẫu.")
    live_id = payload.get("live_trial_id")
    if live_id is not None and (not isinstance(live_id,str) or not live_id or live_id in choices):
        raise ValueError("Mã lượt đang đo không hợp lệ hoặc đã được chọn.")
    if not live_id and not any(isinstance(v,str) and v.strip()=="?" for v in choices.values()):
        raise ValueError("Chọn ít nhất một mẫu thử.")
    if not BUSY.acquire(False):
        raise RuntimeError("Đang chạy một lượt khác. Hãy thử lại sau.")
    try:
        live = live_input(session,live_id) if live_id else None
        _, folders = catalog()
        samples = []
        for uid, label in choices.items():
            if uid not in folders or not isinstance(label, str) or not label.strip():
                raise ValueError("Kiểm tra tên người và mẫu đã chọn.")
            samples.append([uid, label.strip(), folders[uid]])
        exe = read(ROOT / "configs/paths.local.json").get("web_model_python") or sys.executable
        try:
            result = subprocess.run([exe, "-B", "-X", "utf8", str(Path(__file__).resolve())],
                                    input=json.dumps([segments, samples, live],allow_nan=False), cwd=MODEL,
                                    capture_output=True, encoding="utf8", timeout=90)
        except subprocess.TimeoutExpired as exc:
            raise ValueError("Quá thời gian 90 giây. Hãy giảm số ứng viên.") from exc
        if result.returncode:
            raise ValueError((result.stderr.strip() or "Lỗi chạy L2.").splitlines()[-1])
        return json.loads(result.stdout)
    finally:
        BUSY.release()


if __name__ == "__main__":
    sys.path.insert(0, str(MODEL))
    from j3.session import load, calibration, enroll, predict, from_rows, sha
    segments, samples, live = json.load(sys.stdin)
    cal = calibration(segments)
    banks, queries = {}, []
    def checked(uid, path):
        t = load(path,test_mode=True)
        if uid != t.quality.uid:
            raise ValueError("Mẫu đã thay đổi. Hãy tải lại.")
        return t

    for uid, label, path in samples:
        if label == "?":
            queries.append((uid, path))
        else:
            banks.setdefault(label, []).append(checked(uid, path))
    record = enroll(banks, cal, test_mode=True)
    body = record["body"]
    results = []
    if live:
        queries.append((live[0]["trial_id"],None))
    for uid, path in queries:
        try:
            q = checked(uid, path) if path else from_rows(*live,sha(live[1]),test_mode=True)
            result = predict(record, cal, q, test_mode=True)
            mixed = (q.quality.session,q.boot)!=(body["session"],body["boot"])
            result.update(early=not mixed and q.start<=body["cutoff"],mixed=mixed,
                          preview=path is None,baseline=q.signals[0].shape[1],
                          exposure=q.signals[1].shape[1])
        except (ValueError, KeyError, TypeError, OSError) as exc:
            result = dict(trial_id=uid, error=str(exc).replace(path,"Mẫu") if path else str(exc))
        results.append(result)
    print(json.dumps(dict(selected=body["selected"], selection=body["selection"],
                          results=results), allow_nan=False))
