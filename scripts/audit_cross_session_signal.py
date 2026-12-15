"""Audit raw RoboNose trials and compare fixed-gallery signal separation."""

import csv
import json
from collections import Counter
from pathlib import Path

import numpy as np
from scipy.stats import spearmanr, theilslopes

from scripts.benchmark_baseline_v5 import (
    DISPERSION_FLOOR, GAS_INDEX, KEYS, baseline_levels, read_trace, response,
)
from scripts.benchmark_open_set_next import write_csv, write_json


OUTPUT = Path("runtime/ensemble/cross_session_next")
HARD = ("711de148", "6eb8bd81", "72e8f501", "23a4ca54", "379c91a7")
PHASES = {"BASELINE", "WAIT_EXPOSURE", "EXPOSURE", "RECOVERY"}


def domain(values):
    result = np.asarray(values, dtype=float).copy()
    gas = result[..., GAS_INDEX, :]
    if not np.isfinite(result).all() or np.any(gas <= 0):
        raise ValueError("Expected finite signal and positive gas resistance for log.")
    result[..., GAS_INDEX, :] = np.log(gas)
    return result


def robust_scale(baseline):
    values = domain(baseline)
    return 1.4826 * np.median(np.abs(values - np.median(values, axis=-1, keepdims=True)), axis=-1, keepdims=True)


def mad_front(exposure, baseline, level):
    if exposure.shape[-2:] != (6, 120) or baseline.shape[-2:] != (6, 60):
        raise ValueError("Expected six channels, BASELINE 60 and EXPOSURE 120.")
    return response(exposure, baseline, level, "mixed") / np.maximum(robust_scale(baseline), DISPERSION_FLOOR)


def file_manifest(data):
    paths, attempts, controls = {}, [], []
    for path in sorted(data.rglob("trials/*/metadata.json"), key=lambda p: (p.is_relative_to(data / "hardware"), str(p))):
        meta = json.loads(path.read_text(encoding="utf-8-sig"))
        uid = meta.get("trial_id")
        if not uid or uid in paths:
            continue
        paths[uid] = (path, meta)
        if meta.get("attempt_id"):
            attempts.append(uid)
        if meta.get("sample_role") in {"blank", "standard", "reference_standard"}:
            controls.append(uid)
    return paths, attempts, controls


def capture(bench, data):
    paths, attempts, controls = file_manifest(data)
    traces, manifests, summaries = [], [], []
    for trial in bench.inputs.trials:
        path, meta = paths[trial.id]
        trace = read_trace(path.parent)
        traces.append(trace)
        with (path.parent / "raw.csv").open(encoding="utf-8-sig", newline="") as handle:
            rows = [r for r in csv.DictReader(handle) if r.get("phase") in PHASES]
        counts = Counter(r["phase"] for r in rows)
        ordered = [float(r["mono_s"]) for r in rows]
        routes = {phase: sorted({r.get("air_path_commanded") or "unavailable" for r in rows if r["phase"] == phase})
                  for phase in sorted(counts)}
        baseline, exposure = trace[:2]
        values, exp = domain(baseline), domain(exposure)
        levels = baseline_levels(baseline[None, ...], [trace])
        pre = domain(levels["pre30"][0])[:, 0]
        old = np.median(values[:, -30:], axis=-1)
        mad = robust_scale(baseline)[:, 0]
        std = values.std(axis=-1)
        raw = exp - pre[:, None]
        med_windows = np.median(raw.reshape(6, 4, 30), axis=-1)
        t = trace[2] - trace[2][0]
        dt = np.diff(t)
        flags = Counter(r.get("quality_flags") or "empty" for r in rows)
        recovery_rows = [r for r in rows if r["phase"] == "RECOVERY"]
        manifests.append({"uuid": trial.id, "raw_sha256": trial.raw_hash, "day": trial.day, "session": trial.session,
                          "identity": trial.label, "metadata": str(path.relative_to(data)),
                          "started_at": meta.get("started_at"), "started_mono_s": meta.get("started_mono_s"),
                          "finished_mono_s": meta.get("finished_mono_s"), "trial_index": meta.get("index"),
                          "device": meta.get("device_id") or (rows[0].get("boot_id") if rows else None),
                          "phase_coverage": dict(counts), "phase_air_paths": routes,
                          "wait_exposure_pre_usable": trace[4] is not None,
                          "recovery": "recorded" if recovery_rows else "unavailable",
                          "time_nonincreasing": int(np.sum(np.diff(ordered) <= 0)), "qc_flags": dict(flags),
                          "first_retained_mono_s": ordered[0], "last_retained_mono_s": ordered[-1]})
        for c, name in enumerate(KEYS):
            actual = [r for r in rows if r["phase"] in ("BASELINE", "EXPOSURE")]
            raw_vals = np.r_[baseline[c], exposure[c]]
            prefix = name.removesuffix("_voltage_v") if c < 4 else "bme688"
            status = Counter(r.get(prefix + "_status") or "unavailable" for r in actual)
            adc = (r.get(prefix + "_adc_count") for r in actual) if c < 4 else ()
            rail = sum(v in ("32767", "-32768") for v in adc)
            recovery_vals = [float(r[name]) for r in recovery_rows if r.get(name) not in (None, "", "null")]
            recovery_end = recovery_vals[-10:]
            if c == GAS_INDEX:
                recovery_end = np.log(recovery_end).tolist() if all(v > 0 for v in recovery_end) else []
            summaries.append({"uuid": trial.id, "identity": trial.label, "day": trial.day, "session": trial.session,
                              "channel": name, "baseline_mean": float(values[c].mean()),
                              "baseline_median": float(np.median(values[c])), "mad_scaled": float(mad[c]),
                              "std": float(std[c]), "std_on_floor": bool(std[c] <= DISPERSION_FLOOR[0,c,0]),
                              "mad_on_floor": bool(mad[c] <= DISPERSION_FLOOR[0,c,0]),
                              "std_over_mad": float(std[c] / max(mad[c], DISPERSION_FLOOR[0,c,0])),
                              "baseline_robust_slope_per_s": float(theilslopes(values[c], t).slope),
                              "baseline_half_shift": float(np.median(values[c, 30:]) - np.median(values[c, :30])),
                              "pre30_minus_baseline30": float(pre[c] - old[c]),
                              "median_abs_first_diff": float(np.median(np.abs(np.diff(values[c])))),
                              "cadence_max_s": float(dt.max()), "cadence_median_s": float(np.median(dt)),
                              "nonfinite_after_loader": int(np.sum(~np.isfinite(raw_vals))),
                              "baseline_flatline": bool(np.ptp(values[c]) == 0), "adc_digital_rail_hits": rail,
                              "sensor_status": json.dumps(status, sort_keys=True),
                              "recovery_end_points": len(recovery_end),
                              "recovery_end_minus_baseline": float(np.median(recovery_end) - np.median(values[c]))
                              if recovery_end else None,
                              "temperature_baseline_median": numeric_median(rows, "temperature_c"),
                              "pressure_baseline_median": numeric_median(rows, "pressure_hpa"),
                              **{f"exposure_median_{j+1}": float(v) for j, v in enumerate(med_windows[c])},
                              "exposure_q90_q10": float(np.quantile(raw[c], .9) - np.quantile(raw[c], .1)),
                              "exposure_slope_per_s": float(np.polyfit(trace[3], raw[c], 1)[0]),
                              "exposure_peak": float(np.max(raw[c])), "exposure_early_mean": float(raw[c,:30].mean()),
                              "exposure_late_mean": float(raw[c,-30:].mean())})
    by_session = {}
    for row in manifests:
        by_session.setdefault(row["session"], []).append(row)
    for rows in by_session.values():
        ordered = sorted(rows, key=lambda r: r["first_retained_mono_s"])
        for prior, current in zip(ordered, ordered[1:]):
            gap = current["first_retained_mono_s"] - prior["last_retained_mono_s"]
            if (gap > 0 and prior["device"] == current["device"] and isinstance(prior["trial_index"], int)
                    and current["trial_index"] == prior["trial_index"] + 1):
                current["previous_trial_uuid"] = prior["uuid"]
                current["gap_after_previous_export_s"] = gap
    return traces, manifests, summaries, {"metadata_count": len(paths), "attempts": attempts, "controls": controls}


def numeric_median(rows, field):
    vals = [float(r[field]) for r in rows if r["phase"] == "BASELINE" and r.get(field) not in (None, "", "null")]
    return float(np.median(vals)) if vals else None


def association(bench, summaries, matrix, archive_cases):
    audit = {(r["uuid"], r["channel"]): r for r in summaries}
    trials = bench.inputs.trials
    out = []
    for key in KEYS:
        for field in ("baseline_median", "std_over_mad", "baseline_robust_slope_per_s", "pre30_minus_baseline30"):
            values = []
            for case in archive_cases:
                trial = trials[case.query]
                same = [j for j in case.gallery if trials[j].label == trial.label]
                other = [j for j in case.gallery if trials[j].label != trial.label]
                if same and other:
                    values.append((trial.label, trial.session, abs(audit[trial.id, key][field]),
                                   float(min(matrix[case.query, j] for j in other) - min(matrix[case.query, j] for j in same))))
            groups = {}
            for who, session, value, sep in values:
                groups.setdefault((who, session), []).append((value, sep))
            paired = np.array([np.median(v, axis=0) for v in groups.values()])
            rho = spearmanr(paired[:, 0], paired[:, 1]).statistic if len(paired) >= 5 else np.nan
            out.append({"channel": key, "feature": field, "independent_identity_session_groups": len(paired),
                        "spearman_descriptive": float(rho) if np.isfinite(rho) else None})
    return out


def write_audit(output, bench, data):
    traces, manifests, summaries, availability = capture(bench, data)
    write_csv(output / "signal_audit.csv", summaries)
    write_json(output / "manifest.json", {"trials": manifests, "metadata_inventory": availability,
                                          "excluded_qc": bench.inputs.excluded, "provenance": bench.parameters})
    return traces, summaries, availability


def main():
    import torch
    from scripts.benchmark_open_set_next import Benchmark

    torch.set_num_threads(1)
    OUTPUT.mkdir(parents=True, exist_ok=True)
    data = Path("data").resolve(strict=True)
    bench = Benchmark(data)
    _, _, availability = write_audit(OUTPUT, bench, data)
    print(f"Audited {len(bench.inputs.trials)} trials; {availability}")


if __name__ == "__main__":
    main()
