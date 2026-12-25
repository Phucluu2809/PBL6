"""Read-only replay of 21 Dec hardware data. Run with the project's web_model_python.

python -B -m experiments.short_trials
No model fitting, acquisition, raw exports or session state changes.
"""
from __future__ import annotations

import csv
import hashlib
import json
import sys
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import torch

from robonose_s3.rescnn64 import ResCNN64Predictor, _values
from robonose_s3.ensemble import midranks
from scripts.benchmark_learned_ensemble import FusionInputs
from scripts.benchmark_robust_ensemble import score_case
from scripts.benchmark_three_model_ensemble import Case
from scripts.compare_ensemble_trials import MODEL_DIR, check_bundle, compare_trials, read_comparison_trial

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "delivery/RoboNose_J3_55"))
from j3 import session
from j3.pairwise_model import decide, distances, weights

DAY = ROOT / "data/hardware/2026-12-21"
OUT = ROOT / "runtime/short_trials_20261221"
SESSION = "88f8a2db-d9f6-47ad-bd9d-16b407e1dcff"
LABELS = {1: "Dương", 2: "Phúc", 3: "Tài", 4: "Dương", 5: "Phúc",
          7: "Dương", 8: "Phúc", 9: "Dương", 10: "Tài", 11: "Luân",
          12: "Dương", 13: "Luân"}
REGISTRATIONS = {1, 2, 3, 7, 11}
PHASES = ("BASELINE", "WAIT_EXPOSURE", "EXPOSURE", "RECOVERY")


@dataclass(frozen=True)
class Plan:
    base: int
    wait: int
    exposure: int
    recovery: int = 30

    @property
    def key(self):
        return f"{self.base}/{self.wait}/{self.exposure}/{self.recovery}"

    @property
    def seconds(self):
        return self.base + self.wait + self.exposure + self.recovery

    def split(self, data):
        # Time zero for placement is pinned to the recorded start of WAIT.
        # Shorter baseline means retaining its last seconds, never a later exposure.
        start = 60 + self.wait
        end = start + self.exposure
        if not (30 <= self.base <= 60 and 0 <= self.wait <= 90
                and 20 <= self.exposure <= 120 and end <= 270):
            raise ValueError("Invalid signal window")
        return data[:, 60-self.base:60], data[:, start-30:start], data[:, start:end]


FULL = Plan(60, 90, 120)
PLANS = [FULL, Plan(60, 30, 90), Plan(60, 30, 60),
         Plan(60, 0, 120), Plan(60, 0, 90), Plan(60, 60, 60), Plan(60, 60, 30),
         Plan(30, 30, 120), Plan(30, 30, 90), Plan(30, 0, 120)]
JITTER = [Plan(60, w, total-90-w) for total, w in [
    (210, 25), (210, 35), (180, 25), (180, 35), (180, 55), (180, 65)]]
CHECKPOINTS = {name: ROOT / f"models/ensemble/gallery_fixed_bme/{name.lower()}_z_bme.pt"
               for name in ("Gallery", "Fixed")}


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def read_data(encoder):
    samples, excluded = {}, []
    for p in DAY.glob("*/trials/*/metadata.json"):
        m = json.loads(p.read_text(encoding="utf-8-sig"))
        i = m["index"]
        if m["session_id"] != SESSION or m["status"] != "COMPLETE" or not m["export_finalized"]:
            excluded.append([m["name"], m["trial_id"], m["status"], m["session_id"]])
            continue
        if i not in LABELS or i in samples:
            raise ValueError(f"Unexpected trial {i}")
        folder = p.parent
        native = session.load(folder)
        trial, trace, info = read_comparison_trial(encoder, folder)
        summary = json.loads((folder / "summary.json").read_text(encoding="utf-8-sig"))
        if digest(folder / "raw.csv") != summary["raw_sha256"]:
            raise ValueError(f"Raw hash mismatch {i}")
        with (folder / "raw.csv").open(encoding="utf-8-sig", newline="") as f:
            rows = list(csv.DictReader(f))
        groups = [[r for r in rows if r["phase"] == phase] for phase in PHASES]
        if [len(g) for g in groups] != [60, 90, 120, 30]:
            raise ValueError(f"Unexpected phase lengths {i}")
        used = sum(groups[:3], [])
        if used != rows[:270] or any(r["air_path_commanded"] != "SAMPLE"
            or float(r["pump_pwm_pct"]) != 80 or r["profile_id"] != session.CONFIG["profile"]
            for r in used):
            raise ValueError(f"Discontinuous or incompatible sample path {i}")
        if any(r["air_path_commanded"] != "FILTERED_AIR" for r in groups[3]):
            raise ValueError("Unexpected recovery route")
        if any(int(b["seq"]) != int(a["seq"])+1 or
               abs(float(b["mono_s"])-float(a["mono_s"])-1) > .101
               for a, b in zip(rows, rows[1:])):
            raise ValueError(f"Timing/sequence gap {i}")
        data = np.hstack([_values(g, ph) for g, ph in zip(groups, PHASES)])
        samples[i] = dict(m=m, native=native, trial=trial, trace=trace, info=info,
                          folder=folder, data=data, meta_sha=digest(p))
    if (set(samples) != set(LABELS) or len({s["native"].boot for s in samples.values()}) != 1
            or len({s["native"].quality.sha for s in samples.values()}) != len(samples)
            or len({s["trial"].id for s in samples.values()}) != len(samples)):
        raise ValueError("Trial manifest changed, mixed boots or duplicate data")
    return dict(sorted(samples.items())), excluded


def cases(samples, replace):
    bank = {}
    for i, s in samples.items():
        if i in REGISTRATIONS:
            if replace or LABELS[i] not in bank:
                bank[LABELS[i]] = i
            continue
        refs = list(bank.values())
        if LABELS[i] not in bank or any(samples[j]["native"].end >= s["native"].start for j in refs):
            raise ValueError("Invalid enrollment order")
        yield i, refs


def resize(x, size):
    # Exploratory adapter only. All points inside a valid recorded prefix.
    if x.shape[1] == size:
        return x
    t = np.arange(x.shape[1])
    return np.stack([np.interp(np.linspace(0, t[-1], size), t, row) for row in x])


def fusion_trace(data, plan):
    b, pre, e = plan.split(data)
    return (resize(b, 60), resize(e, 120), np.arange(-60, 0)-plan.wait,
            np.arange(120), (np.median(pre, axis=1), pre))


def j3_vector(data, plan, cal):
    b, _, e = plan.split(data)
    anchor = np.median(b[:5, -30:], axis=1)
    y = 1000 * (e[:5] - anchor[:, None])
    y[4] = 100 * np.log(e[4] / anchor[4])
    # Keep complete, original J3 time bins. Do not invent a suffix.
    f = np.full(len(cal["columns"]), np.nan)
    for k, col in enumerate(cal["columns"]):
        a, z = col["window"]
        if z <= plan.exposure:
            f[k] = np.median(y[col["ids"][0], a:z])
    return (f - np.array(cal["center"])) / np.array(cal["scale"])


def vote(q, ref, names, hashes, cal):
    groups = [np.ones(len(q), bool)]
    r = np.array(cal["r"])
    gaps, margins = [], []
    for i, j in session.pairs_for(len(ref)):
        gap = np.abs(ref[i]-ref[j])
        gaps.append(gap)
        w = weights(gap, r, groups, "only_time")["w"]
        margins.append(distances(q, ref[i], ref[j], w, groups)["margin"])
    w = weights(np.min(gaps, axis=0), r, groups, "only_time")["w"]
    mask = (w > 0) & np.isfinite(q)
    global_d = np.abs(ref[:, mask]-q[mask]) @ w[mask] / w[mask].sum()
    k, votes, _, rule = decide(margins, global_d, hashes)
    return names[k], dict(votes=votes.tolist(), margins=margins, rule=rule)


def run_plan(samples, encoder, bundles, cal, plan, old_refs=False):
    plans = {i: FULL if old_refs and i in REGISTRATIONS else plan for i in samples}
    vectors = {i: j3_vector(s["data"], plans[i], cal) for i, s in samples.items()}
    traces = [fusion_trace(s["data"], plans[i]) for i, s in samples.items()]
    if plan == FULL:
        for s, t in zip(samples.values(), traces):
            for a, b in [(t[0], s["trace"][0]), (t[1], s["trace"][1]),
                         (t[4][0], s["trace"][4][0])]:
                np.testing.assert_allclose(a, b, rtol=0, atol=0)
    inputs = FusionInputs(encoder, [s["trial"] for s in samples.values()], traces)
    for bundle in bundles.values():
        check_bundle(inputs, bundle)
    matrix = inputs.matrices(states=bundles["Gallery"]["fronts"])
    pos = {i: n for n, i in enumerate(samples)}
    records = []
    for replace in (False, True):
        for i, refs in cases(samples, replace):
            names = [LABELS[j] for j in refs]
            hashes = [samples[j]["native"].signal_id if plans[j] == FULL else
                      hashlib.sha256(vectors[j].tobytes()).hexdigest() for j in refs]
            winner, details = vote(vectors[i], np.stack([vectors[j] for j in refs]), names, hashes, cal)
            if plan == FULL:
                bank = {LABELS[j]: [samples[j]["native"]] for j in refs}
                check = session.predict(session.enroll(bank, cal), cal, samples[i]["native"])
                if winner != check["winner"]:
                    raise ValueError("Full replay disagrees with original J3")
                np.testing.assert_allclose(details["margins"], [p["margin"] for p in check["pairs"]], atol=1e-6)
            case = Case(pos[i], tuple(pos[j] for j in refs), "short_trial")
            outcomes = {"J3": (winner, details)}
            for name, bundle in bundles.items():
                [(scores, extra)] = score_case(inputs, case, matrix, bundle).values()
                winners = np.flatnonzero(midranks(scores) == 1)
                result = names[winners[0]] if len(winners) == 1 else "TIE"
                if plan == FULL:
                    original = compare_trials(CHECKPOINTS[name], samples[i]["folder"],
                                              [samples[j]["folder"] for j in refs])
                    ordered = {r["uuid"]: r["score"] for r in original["ranking"]}
                    np.testing.assert_allclose(scores, [ordered[samples[j]["trial"].id] for j in refs],
                                               atol=2e-4, rtol=1e-4)
                    if original["winner_uuid"] != samples[refs[winners[0]]]["trial"].id:
                        raise ValueError("Full replay disagrees with original ensemble")
                outcomes[name] = (result, dict(scores=scores.tolist(), **extra))
            for model, (pred, info) in outcomes.items():
                records.append(dict(plan=plan.key, seconds=plan.seconds, model=model,
                    replace=replace, old_refs=old_refs, query=i, trial_id=samples[i]["trial"].id,
                    name=samples[i]["m"]["name"], label=LABELS[i], refs=refs, prediction=pred,
                    correct=pred == LABELS[i], detail=info))
    return records


def summarize(records):
    groups = {}
    for r in records:
        group = (r["plan"], r["old_refs"], r["replace"], r["model"])
        groups.setdefault(group, []).append(r)
    summary = []
    for (plan, old, replace, model), rows in groups.items():
        baseline = groups[FULL.key, False, replace, model]
        if [r["query"] for r in rows] != [r["query"] for r in baseline]:
            raise ValueError("Unpaired queries")
        pairs = list(zip(rows, baseline))
        summary.append(dict(plan=plan, seconds=rows[0]["seconds"], old_refs=old, replace=replace,
            model=model, correct=sum(r["correct"] for r in rows), n=len(rows),
            same=sum(r["prediction"] == b["prediction"] for r, b in pairs),
            gains=[r["query"] for r, b in pairs if r["correct"] and not b["correct"]],
            losses=[r["query"] for r, b in pairs if not r["correct"] and b["correct"]],
            without_9=sum(r["correct"] for r in rows if r["query"] != 9),
            macro=float(np.mean([np.mean([r["correct"] for r in rows if r["label"] == label])
                                for label in sorted({r["label"] for r in rows})]))))
    return summary


def diagnostic(i, s):
    data = s["data"]
    ref = np.median(data[:, 30:60], axis=1)
    x = data - ref[:, None]
    x[:4] *= 1000
    x[4] = 100*np.log(data[4] / ref[4])
    m = s["m"]
    return dict(index=i, name=m["name"], label=LABELS[i], id=m["trial_id"],
        registered=i in REGISTRATIONS, start=m["started_at"], hash=s["info"]["raw_sha256"],
        seconds=m["finished_mono_s"]-m["started_mono_s"], quality=s["native"].quality.quality,
        warnings=s["info"]["warnings"],
        phase_seconds={a["phase"]: a["end_mono_s"]-a["start_mono_s"] for a in m["intervals"]},
        medians_15s=np.median(x.reshape(6,20,15),axis=2).tolist())


def write_table(path, rows):
    with path.open("w", encoding="utf-8-sig", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def plot(meta):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.patches import FancyBboxPatch

    ink, muted, teal = "#142e45", "#415e73", "#006d66"
    fig = plt.figure(figsize=(13, 10), facecolor="white")
    def note(x, y, title, size=11, color=ink, bold=False):
        fig.text(x, y, title, fontsize=size, color=color, weight="bold" if bold else "normal")

    note(.055, .955, "ROBONOSE    /    PHIÊN SÁNG 21.12.2026    /    12 LƯỢT HOÀN TẤT", 11, teal, True)
    note(.055, .908, "Có thể rút từ 5 phút xuống 3 phút?", 24, ink, True)
    note(.055, .877, "Cùng 7 lượt thử, chỉ dùng chuẩn đã đăng ký trước đó. Kết quả phát lại trên một phiên đo.", 12, muted)
    note(.055, .827, "01    Mẫu đã ở đầu hút trong cả 90 giây WAIT_EXPOSURE", 15, ink, True)
    a = fig.add_axes([.09, .592, .85, .177])
    series = np.array([t["medians_15s"][3] for t in meta["trials"]])
    x = np.arange(20)*15+7.5-60
    for l, h, phase, color in [(-60, 0, "Nền", "#edf3f7"), (0, 90, "Đã đặt mẫu • WAIT", "#ffefd5"),
                               (90, 210, "EXPOSURE gốc", "#e6f4ef"), (210, 240, "Lọc", "#edf3f7")]:
        a.axvspan(l,h,color=color,linewidth=0)
        a.text((l+h)/2,1.045,phase,ha="center",transform=a.get_xaxis_transform(),color=muted)
    low, mid, high = np.percentile(abs(series), [25, 50, 75], axis=0)
    a.fill_between(x, low, high, color=teal, alpha=.14)
    a.plot(x, mid, color=teal, linewidth=2.5, marker="o", markersize=4)
    a.axvline(0, color=ink, lw=1, ls="--")
    a.set(xlim=(-60,240), ylim=(0,max(high)*1.12), xticks=np.arange(-60,241,30), ylabel="|Δ A3| (mV)")
    a.spines[:].set_visible(False)
    a.tick_params(colors=muted, length=0, pad=6)
    a.grid(axis="y", alpha=.28)
    note(.09, .541, "Giây từ lúc đặt mẫu (đầu WAIT). Đường biểu diễn trung vị độ lệch tuyệt đối của MQ3 #2 so với nền.", 10, muted)
    note(.09, .520, "Mỗi điểm tóm tắt 15 giây. Vùng xanh là khoảng tứ phân vị. Với lượt 3 phút, mô hình chỉ thấy 90 giây sau đặt mẫu.", 10, muted)
    note(.055, .468, "02    J3 giữ chuẩn đầu của từng người trong suốt phiên", 15, ink, True)
    note(.055, .435, "Giây theo thứ tự nền / đã đặt mẫu trước khi chấm / đoạn chấm / hồi phục. Xanh là đúng, cam là sai.", 10.5, muted)
    ax = fig.add_axes([.055,.163,.89,.252])
    ax.set(xlim=(-3.15,8.1),ylim=(0,5.12))
    ax.axis("off")
    plans = [FULL, PLANS[1], PLANS[2], PLANS[6]]
    for row, plan in enumerate(plans):
        results = [r for r in meta["records"] if r["plan"] == plan.key and r["model"] == "J3"
                   and not r["replace"] and not r["old_refs"]]
        y = 3-row
        ax.text(-3.13, y+.46, f"{plan.seconds//60}:{plan.seconds%60:02d}", color=ink,
                fontsize=13, weight="bold", va="center")
        ax.text(-2.32, y+.46, plan.key, color=muted, fontsize=11, va="center")
        for col, r in enumerate(results):
            if not row:
                ax.text(col+.47,4.42,f"#{r['query']:02d} {r['label']}",ha="center",color=ink,fontsize=10)
            ok = r["correct"]
            ax.add_patch(FancyBboxPatch((col+.025,y+.05),.91,.8,
                boxstyle="round,pad=0.012,rounding_size=.08", linewidth=0,
                facecolor="#d8f1e9" if ok else "#ffebd7"))
            ax.text(col+.48, y+.45, r["prediction"], ha="center", va="center",
                    color=teal if ok else "#984012", fontsize=11, weight="bold")
        ax.text(7.48, y+.45, f"{sum(r['correct'] for r in results)}/7",
                color=ink, weight="bold", fontsize=13, va="center", ha="center")
    note(.055,.119, "Hai phương án 3 phút dùng cùng 90 giây tiếp xúc. J3 chấm giây 30–90 hoặc 60–90 sau đặt mẫu.", 11, ink, True)
    note(.055,.085, "Chuẩn Dương, Phúc, Tài lần lượt là #01, #02, #03. Thêm Luân từ #11. Không đổi chuẩn ở #07. #09 là Dương.", 10.5, muted)
    note(.055,.058, "30 giây hồi phục là thời gian dự kiến. Chưa kiểm tra chuyển van sớm và ảnh hưởng lên mẫu kế tiếp.", 10.5, muted)
    fig.savefig(OUT/"comparison.png", dpi=148)
    plt.close(fig)


def main():
    torch.set_num_threads(1)
    enc = ResCNN64Predictor(MODEL_DIR, [DAY])
    samples, excluded = read_data(enc)
    bundles = {k: torch.load(p, map_location="cpu", weights_only=True) for k, p in CHECKPOINTS.items()}
    if bundles["Gallery"]["fronts"] != bundles["Fixed"]["fronts"]:
        raise ValueError("Ensembles require different transforms")
    cal = session.calibration(55)
    records = []
    for plan in PLANS + JITTER:
        records.extend(run_plan(samples, enc, bundles, cal, plan))
        if plan != FULL and plan in PLANS:
            records.extend(run_plan(samples, enc, bundles, cal, plan, old_refs=True))
        # A change after the decision cutoff cannot alter either model input.
        x = samples[1]["data"].copy()
        x[:, 60+plan.wait+plan.exposure:] = np.nan
        np.testing.assert_equal(j3_vector(x, plan, cal), j3_vector(samples[1]["data"], plan, cal))
        for a, b in zip(fusion_trace(x, plan), fusion_trace(samples[1]["data"], plan)):
            if isinstance(a, tuple):
                for t, u in zip(a, b):
                    np.testing.assert_equal(t, u)
            else:
                np.testing.assert_equal(a, b)
    for s in samples.values():
        if (digest(s["folder"]/"raw.csv") != s["info"]["raw_sha256"] or
                digest(s["folder"]/"metadata.json") != s["meta_sha"]):
            raise ValueError("Input data changed during replay")
    summary = summarize(records)
    meta = dict(session=SESSION, excluded=excluded, trials=[diagnostic(i, s) for i,s in samples.items()],
        order="baseline/wait/exposure/recovery (s)", models={k:digest(v) for k,v in CHECKPOINTS.items()},
        j3_model=digest(ROOT/"delivery/RoboNose_J3_55/model/J3.json"),
        interpretation=[
            "Operator confirmed placement at WAIT onset. WAIT and EXPOSURE are one continuous sample route.",
            "30 s recovery is a budget, not observed at early cutoff. No carryover validation.",
            "Short baseline uses last 30 s. Gallery and Fixed +BME use linear time rescaling to 60/120.",
            "J3 uses complete original time bins within each exposure, no stretching.",
            "Primary: keep #1, #2, #3 and add #11 for later queries. #9 confirmed Duong.",
            "Sensitivity only: replace=True updates Duong at #7. old_refs=True keeps 5 min enrollment signals.",
            "Full replay agrees with native model APIs. One session, exploratory only."],
        perturbations=[p.key for p in JITTER], summary=summary, records=records)
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT/"results.json").write_text(json.dumps(meta, ensure_ascii=False, allow_nan=False, indent=2),
                                    encoding="utf-8")
    write_table(OUT/"summary.csv", summary)
    write_table(OUT/"predictions.csv", records)
    primary = []
    for p in PLANS + JITTER:
        group = [r for r in summary if r["plan"] == p.key and not r["replace"] and not r["old_refs"]]
        primary.append(dict(plan=p.key, seconds=p.seconds, contact_s=p.wait+p.exposure,
                            start_after_placement_s=p.wait, stop_after_placement_s=p.wait+p.exposure,
                            queries=group[0]["n"], **{r["model"]:r["correct"] for r in group}))
    write_table(OUT/"confirmed.csv", primary)
    plot(meta)
    for plan in PLANS + JITTER:
        scores = [r["correct"] for r in summary if r["plan"] == plan.key and not r["old_refs"]]
        print(plan.key, "J3/Gallery/Fixed, first then replaced:", scores)
    print("Full-model parity, prefix isolation and raw/metadata hashes verified.")


if __name__ == "__main__":
    main()
