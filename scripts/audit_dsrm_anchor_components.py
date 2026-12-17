"""Decompose the frozen D1/D3 RMS scores without changing candidate decisions."""

import argparse
import ast
from collections import Counter, defaultdict
import csv
from hashlib import sha256
from pathlib import Path
from types import SimpleNamespace

import numpy as np
from scipy.stats import spearmanr

from robonose_s3.rescnn64 import MODEL_CHANNELS
from scripts.audit_cross_session_signal import file_manifest
from scripts.audit_one_shot_signal_pipeline import quantiles
from scripts.benchmark_one_shot_dsrm import ROOT, load, phase_data, response_levels
from scripts.benchmark_open_set_next import write_csv, write_json


OUTPUT = ROOT.with_name("dsrm_anchor_audit")
CHANNELS = ("A0", "A1", "A2", "A3", "BME", "RH")
ATOL = 1e-10


def components(delta):
    delta = np.asarray(delta, dtype=float)
    if delta.shape != (6, 120) or not np.isfinite(delta).all():
        raise ValueError("Expected six finite response channels and 120 samples")
    mu = delta.mean(axis=-1)
    return mu**2, ((delta - mu[:, None])**2).mean(axis=-1)


def distance_parts(query, ref, hq, hr):
    delta = query - ref
    shifted = delta - (hq - hr)[:, None]
    level_m, dynamics_m = components(delta)
    level_p, dynamics_p = components(shifted)
    squares_m, squares_p = (np.mean(x**2, axis=-1) for x in (delta, shifted))
    residual = max(float(np.max(np.abs(level_m + dynamics_m - squares_m))),
                   float(np.max(np.abs(level_p + dynamics_p - squares_p))))
    invariant = float(np.max(np.abs(dynamics_m - dynamics_p)))
    if residual > ATOL or invariant > ATOL:
        raise ValueError("L/V reconstruction or invariant failed")
    return level_m, level_p, dynamics_m, squares_m, squares_p, residual, invariant


def frozen_ccr_macro(rows, point):
    """Read the weighted coverage at an existing published curve point."""
    known = Counter(r["query"] for r in rows if r["enrolled"])
    outsiders = Counter(r["query"] for r in rows if not r["enrolled"])
    available = [r for r in rows if r["maximum"] is not None]
    good = sorted((r["maximum"] for r in available if r["correct"]), reverse=True)
    bad = sorted((r["maximum"] for r in available if not r["enrolled"]), reverse=True)
    nc, nu = point["correct"], point["false_accept"]
    edge = min((scores[n-1] for scores, n in ((good, nc), (bad, nu)) if n), default=float("inf"))
    accepted = [r for r in available if r["maximum"] >= edge]
    if sum(r["correct"] for r in accepted) != nc or sum(not r["enrolled"] for r in accepted) != nu:
        raise ValueError("Published curve point disagrees with pair traces")
    return {"correct_raw_balanced": sum(1/known[r["query"]] for r in accepted if r["correct"]),
            "false_raw_balanced": sum(1/outsiders[r["query"]] for r in accepted if not r["enrolled"]),
            "known_raw": len(known), "unknown_raw": len(outsiders)}


def dominance_summary(root, by_method, metric):
    output = []
    with (root / "dominance_audit.csv").open(encoding="utf-8-sig") as handle:
        saved = {(r["method"], r["cohort"], r["query"], r["gallery_hash"]):
                 ast.literal_eval(r["unknown_at_least_as_strong"])
                 for r in csv.DictReader(handle) if r["method"] in {"D1", "D3"}}
    checked = set()
    for (method, cohort), rows in by_method.items():
        data = metric[method, cohort]
        unknown = defaultdict(list)
        for r in rows:
            if not r["enrolled"]:
                unknown[r["gallery_hash"]].append(r)
        out = []
        per_query = defaultdict(list)
        for r in rows:
            if not r["enrolled"]:
                continue
            outside = unknown[r["gallery_hash"]]
            worst = max(outside, key=lambda u: u["maximum"], default=None)
            per_query[r["query"]].append(r["correct"])
            dominance = sorted({u["query"] for u in outside
                                if u["maximum"] >= r["maximum"] and u["margin"] >= r["margin"]}) if r["correct"] else None
            if r["correct"]:
                key = method, cohort, r["query"], r["gallery_hash"]
                checked.add(key)
                if saved[key] != dominance:
                    raise ValueError(f"Dominance artifact mismatch: {key}")
            out.append({"query": r["query"], "gallery_hash": r["gallery_hash"], "top1_correct": r["correct"],
                        "true_score": r["true_score"], "margin": r["margin"],
                        "dominators": dominance, "worst_unknown": worst["query"] if worst else None,
                        "true_minus_worst_unknown_max": r["true_score"] - worst["maximum"] if worst else None})
        output.append({"method": method, "cohort": cohort, "oscr_micro": data["oscr_auc"],
                       "oscr_raw_balanced": data["oscr_auc_raw_balanced"],
                       "top1_by_raw_query": {k: {"correct": sum(v), "situations": len(v)} for k, v in per_query.items()},
                       "published_points": {k: {**point, **frozen_ccr_macro(rows, point)}
                                            for k, point in data["ccr_at_fpir"].items() if point},
                       "known_cases": out})
    if checked != set(saved):
        raise ValueError("Missing rows in saved dominance audit")
    return output


def plot_cases(root, paths, signals, groups):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    folder = root / "plots"
    folder.mkdir(parents=True, exist_ok=True)
    for name, prefixes in groups.items():
        fig, axes = plt.subplots(6, 3, figsize=(16, 12), sharex=True)
        for j, prefix in enumerate(prefixes):
            matches = [uid for uid in signals if uid.startswith(prefix)]
            if len(matches) != 1:
                raise ValueError(f"Invalid trace plot prefix: {prefix}")
            uid = matches[0]
            x, h, q = signals[uid]
            path, metadata = paths[uid]
            with (path.parent / "raw.csv").open(encoding="utf-8-sig", newline="") as handle:
                rows = list(csv.DictReader(handle))
            start = q["exposure_start_mcu_s"]
            exposure_t = [float(row["mono_s"]) - start for row in rows if row["phase"] == "EXPOSURE"]
            marker = metadata.get("sample_placement_marker", {}).get("applied_mcu_mono_s")
            color = f"C{j}"
            for c, (key, _) in enumerate(MODEL_CHANNELS):
                for phase in ("BASELINE", "WAIT_EXPOSURE", "EXPOSURE"):
                    points = [row for row in rows if row["phase"] == phase and row.get(key) not in ("", None)]
                    axes[c, 0].plot([float(row["mono_s"])-start for row in points],
                                    [float(row[key]) for row in points], color=color, linewidth=.8,
                                    label=prefix if phase == "EXPOSURE" else None)
                if marker is not None:
                    axes[c, 0].axvline(marker-start, color=color, linestyle=":")
                for col, y in ((1, x[c]), (2, x[c]-h[c])):
                    axes[c, col].plot(exposure_t, y, color=color, linewidth=.9)
                axes[c, 0].set_ylabel(CHANNELS[c] + (" (Ω)" if c == 4 else " (%RH)" if c == 5 else " (V)"))
        axes[0, 0].legend(fontsize=8)
        for ax, title in zip(axes[0], ("Raw baseline / WAIT / exposure", "D1 scaled response", "D3 scaled response"), strict=True):
            ax.set_title(title)
        for row in axes:
            for ax in row:
                ax.axvline(0, color="0.6", linestyle="--", linewidth=.7)
            row[0].axvspan(-30, 0, color="0.6", alpha=.12)
            lo = min(row[1].get_ylim()[0], row[2].get_ylim()[0])
            hi = max(row[1].get_ylim()[1], row[2].get_ylim()[1])
            row[1].set_ylim(lo, hi)
            row[2].set_ylim(lo, hi)
        for ax in axes[-1]:
            ax.set_xlabel("Seconds relative to first exposure sample")
        fig.tight_layout()
        fig.savefig(folder / f"{name}.png", dpi=125)
        plt.close(fig)


def run(data, source, output):
    artifact = load(source / "feature_artifacts.json")
    old_manifest = load(source / "manifest.json")
    episodes = load(source / "episode_manifest.json")
    if not old_manifest["replay"]["pair_traces_identical"] or old_manifest["replay"]["stage_rows"] != 160:
        raise ValueError("Expected verified frozen DSRM baseline")
    fit = {r["id"]: r for r in old_manifest["archive_fit"]}
    expected = {r["uuid"]: r for r in old_manifest["quality"]}
    if set(fit) != set(artifact["fitted_on"]):
        raise ValueError("Scale provenance mismatch")
    scale = np.asarray(artifact["scale_fixed"])
    if scale.shape != (6,) or not np.isfinite(scale).all() or np.any(scale <= 0):
        raise ValueError("Invalid frozen channel scale")
    for name, expected_hash in old_manifest["hashes"].items():
        if sha256(Path(name).read_bytes()).hexdigest() != expected_hash:
            raise ValueError(f"Artifact checksum mismatch: {name}")
    paths, _, controls = file_manifest(data)
    previous_events = load(source / "baseline_replay" / "acquisition.json")["session_events"]
    for uid, row in fit.items():
        path = paths[uid][0]
        if sha256((path.parent / "raw.csv").read_bytes()).hexdigest() != row["raw"] or sha256(path.read_bytes()).hexdigest() != row["metadata"]:
            raise ValueError(f"Archive checksum mismatch: {uid}")
    episode_map = {r["episode_id"]: r for r in episodes}
    traces = load(source / "pair_traces.json")
    by_method = {(x["method"], x["cohort"]): x["queries"] for x in traces
                 if x["method"] in {"D1", "D3"}}
    zero_fpir_demo = {}
    for block in traces:
        if block["cohort"] == "demo_huy_retrospective" and block["method"] in {"D1", "D4"}:
            rows = block["queries"]
            worst = max(r["maximum"] for r in rows if not r["enrolled"])
            zero_fpir_demo[block["method"]] = [r["query"] for r in rows if r["correct"] and r["maximum"] > worst]
    all_uids = {uid for rows in by_method.values() for r in rows for uid in [r["query"], *r["refs"]]}
    if set(fit) & all_uids:
        raise ValueError("Score audit unexpectedly reuses archive raw")
    signals, anchors = {}, []
    for uid in sorted(all_uids):
        old = expected[uid]
        path, meta = paths[uid]
        trial = SimpleNamespace(id=uid, raw_hash=old["raw_sha256"], session=meta["session_id"], day=old["day"])
        baseline, exposure, pre, check = phase_data(path, trial)
        if check != old:
            raise ValueError(f"Frozen signal QC/provenance mismatch: {uid}")
        mean30, _, pre30 = response_levels(baseline, pre)
        h = (pre30 - mean30) / scale
        signals[uid] = ((exposure - mean30[:, None]) / scale[:, None], h, check)
        wait = next((r for r in meta["intervals"] if r["phase"] == "WAIT_EXPOSURE"), None)
        wait_s = wait["end_mono_s"] - wait["start_mono_s"] if wait and wait["end_mono_s"] is not None else None
        with (path.parent / "raw.csv").open(encoding="utf-8-sig", newline="") as handle:
            boot_ids = sorted({row["boot_id"] for row in csv.DictReader(handle)})
        quality = meta.get("start_provenance", {}).get("quality", {}).get("overall")
        quality_source = "snapshot_before_START" if quality else None
        if quality is None:
            events = previous_events.get(meta["session_id"], {}).get("baseline_without_stability", [])
            matching = [ev for ev in events if abs(ev["effective_mono_s"] - meta["started_mono_s"]) <= .001]
            if len(matching) == 1:
                quality = matching[0]["details"]["quality"]["overall"]
                quality_source = "archived_warning_after_ACK"
        anchors.extend({"uuid": uid, "day": check["day"], "session": check["session"],
                        "boot_ids": "|".join(boot_ids), "channel": c, "b_M": float(mean30[i]), "b_P": float(pre30[i]),
                        "h": float(h[i]), "wait_s": wait_s,
                        "p30_source": "median30_fallback" if pre is None else "pre_exposure_window",
                        "p30_reason_fallback": check["P30_fallback_reason"],
                        "placement_mcu_s": meta.get("sample_placement_marker", {}).get("applied_mcu_mono_s"),
                        "start_quality": quality, "quality_source": quality_source}
                       for i, c in enumerate(CHANNELS))
    pairs, summaries = [], {}
    for method, cohort in by_method:
        if method != "D1":
            continue
        bucket = {}
        for m, p in zip(by_method["D1", cohort], by_method["D3", cohort], strict=True):
            episode = episode_map[m["episode_id"]]
            refs = [r["uuid"] for r in episode["references"].values()]
            if ((m["query"], m["refs"], m["enrolled"], m["gallery_hash"]) !=
                    (p["query"], p["refs"], p["enrolled"], p["gallery_hash"])
                    or m["refs"] != refs or m["gallery_hash"] != episode["gallery_hash"]
                    or {"uuid": m["query"], "enrolled": m["enrolled"]} not in episode["queries"]
                    or any(expected[r["uuid"]]["raw_sha256"] != r["raw_hash"] for r in episode["references"].values())):
                raise ValueError("Frozen gallery or raw provenance mismatch")
            q = m["query"]
            x, hq, qq = signals[q]
            for j, r in enumerate(refs):
                key = q, r
                y, hr, qr = signals[r]
                if key not in bucket:
                    lm, lp, v, dm, dp, err, invariant = distance_parts(x, y, hq, hr)
                    sm, sp = -float(np.sqrt(dm.mean())), -float(np.sqrt(dp.mean()))
                    bucket[key] = dict(cohort=cohort, query=q, reference=r, query_identity=m["true"],
                                       reference_identity=m["labels"][j],
                                       kind="genuine" if m["true"] == m["labels"][j] else
                                       "enrolled_rival" if m["enrolled"] else "outside",
                                       query_session=qq["session"], reference_session=qr["session"], repeats=0,
                                       outside_max_D1=0, outside_max_D3=0, L_D1=lm.tolist(), L_D3=lp.tolist(),
                                       V=v.tolist(), h_query=hq.tolist(), h_ref=hr.tolist(), D1_score=sm, D3_score=sp,
                                       D1_squared=sm**2, D3_squared=sp**2, reconstruction_error=err, V_invariance_error=invariant)
                row = bucket[key]
                if not (np.isclose(row["D1_score"], m["scores"][j], atol=ATOL, rtol=0)
                        and np.isclose(row["D3_score"], p["scores"][j], atol=ATOL, rtol=0)
                        and np.allclose(np.add(row["L_D1"], row["V"]), m["channel_mse"][j], atol=ATOL, rtol=0)
                        and np.allclose(np.add(row["L_D3"], row["V"]), p["channel_mse"][j], atol=ATOL, rtol=0)):
                    raise ValueError(f"Saved pair/channel scores mismatch: {q}/{r}")
                row["repeats"] += 1
                row["outside_max_D1"] += not m["enrolled"] and m["scores"][j] == m["maximum"]
                row["outside_max_D3"] += not p["enrolled"] and p["scores"][j] == p["maximum"]
        pairs.extend(bucket.values())
        summaries[cohort] = {}
        for kind in ("genuine", "enrolled_rival", "outside", "hard_outside"):
            rows = [r for r in bucket.values() if r["kind"] == kind or
                    kind == "hard_outside" and (r["outside_max_D1"] or r["outside_max_D3"])]
            summaries[cohort][kind] = {"pairs": len(rows), "situations": sum(r["repeats"] for r in rows),
                "identity_session_clusters": len({(r["query_identity"], r["query_session"],
                                                   r["reference_identity"], r["reference_session"]) for r in rows}),
                "level_D1": quantiles([np.mean(r["L_D1"]) for r in rows]),
                "level_D3": quantiles([np.mean(r["L_D3"]) for r in rows]),
                "dynamics": quantiles([np.mean(r["V"]) for r in rows]),
                "D3_minus_D1_squared": quantiles([r["D3_squared"] - r["D1_squared"] for r in rows])}
    wait_stats = {}
    for channel in CHANNELS:
        available = [r for r in anchors if r["channel"] == channel and r["wait_s"] is not None]
        h = [abs(r["h"]) for r in available]
        w = [r["wait_s"] for r in available]
        wait_stats[channel] = {"n": len(w), "absolute_h": quantiles(h),
                                "spearman_wait_absolute_h": float(spearmanr(w, h).statistic) if len(set(w)) > 1 and len(set(h)) > 1 else None}
    output.mkdir(parents=True, exist_ok=True)
    named = ("manifest.json", "feature_artifacts.json", "episode_manifest.json", "pair_traces.json",
             "dominance_audit.csv", "open_set_metrics.json")
    write_json(output / "manifest.json", {"source": str(source), "artifact_sha256": {n: sha256((source/n).read_bytes()).hexdigest() for n in named},
               "archive_hash_verified": len(fit), "diagnostic_raw_hash_verified": len(all_uids),
               "episode_count": len(episodes), "prior_replay_rows": old_manifest["replay"]["stage_rows"],
               "sources_with_placement_marker": len({r["uuid"] for r in anchors if r["placement_mcu_s"] is not None}),
               "marked_controls_in_inventory": len(controls), "tolerance": ATOL,
               "max_reconstruction_error": max(r["reconstruction_error"] for r in pairs),
               "max_V_invariance_error": max(r["V_invariance_error"] for r in pairs)})
    write_csv(output / "anchor_delta.csv", anchors)
    write_csv(output / "pair_distance_components.csv", [{**{k: v for k, v in r.items() if not isinstance(v, list)},
               **{f"{key}_{name}": r[key][i] for key in ("L_D1", "L_D3", "V", "h_query", "h_ref")
                  for i, name in enumerate(CHANNELS)}} for r in pairs])
    quality_groups = defaultdict(list)
    for row in anchors:
        quality_groups[row["start_quality"] or "unobserved", row["channel"]].append(abs(row["h"]))
    write_json(output / "cohort_summary.json", {"cohorts": summaries, "wait_descriptive": wait_stats,
               "absolute_h_by_logged_start_quality": [
                   {"quality": q, "channel": c, "n": len(h), "q10_q50_q90": quantiles(h)}
                   for (q, c), h in quality_groups.items()]})
    write_json(output / "dominance_summary.json", {"D1_D4_demo_correct_ahead_of_all_unknown": zero_fpir_demo,
               "cohorts": dominance_summary(source, by_method,
               {(r["method"], r["cohort"]): r for r in load(source / "open_set_metrics.json")})})
    plot_cases(output, paths, signals, {"phuc": ("48024965", "ee5096a8", "09d5a2be"),
               "tai": ("09d5a2be", "711de148", "031ec545", "2c98945e"),
               "huy": ("24c5e36a", "09d5a2be", "2909e155", "a4dbe1ea", "d938cc62")})
    return len(pairs)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--data", type=Path, default=Path("data"))
    p.add_argument("--source", type=Path, default=ROOT)
    p.add_argument("--output", type=Path, default=OUTPUT)
    args = p.parse_args()
    print(f"Reconstructed {run(args.data, args.source, args.output)} unique cohort/pair rows.")


if __name__ == "__main__":
    main()
