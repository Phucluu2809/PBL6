"""Signal audit and frozen amplitude, shape and recovery distances for 3-way episodes."""

import csv
from hashlib import sha256
from itertools import combinations
from collections import Counter

import numpy as np
from sklearn.metrics import roc_auc_score

from models_v5.preprocessing import KEYS
from robonose_s3.rescnn64 import _phase_values, _values
from scripts.audit_cross_session_signal import domain, file_manifest


FLOOR = np.array([.000375] * 4 + [.001, .05])
MIN_SNR = 3.0
BLOCKS = ("amplitude", "shape", "recovery")
RECOVERY_WINDOWS = ((0, 15), (45, 60))


def signal_features(baseline, exposure, recovery=None):
    baseline = domain(baseline)[:, -30:]
    anchor = np.median(baseline, axis=1)
    noise = 1.4826 * np.median(np.abs(baseline - anchor[:, None]), axis=1)
    response = domain(exposure) - anchor[:, None]
    amplitude = np.quantile(np.abs(response), .9, axis=1)
    snr = amplitude / np.maximum(noise, FLOOR)
    valid = (amplitude > FLOOR) & (snr >= MIN_SNR)
    features = {"amplitude": np.median(response.reshape(6, 4, 30), axis=-1)[:, [0, 3]],
                "shape": None, "recovery": None}
    shape = np.full((6, 4), np.nan)
    shape[valid] = np.median(response[valid].reshape(-1, 4, 30), axis=-1) / amplitude[valid, None]
    recovered = np.full((6, 2), np.nan)
    if recovery is not None:
        recovery_response = domain(recovery)[valid] - anchor[valid, None]
        recovered[valid] = np.column_stack([np.median(recovery_response[:, a:b], axis=1)
                                             for a, b in RECOVERY_WINDOWS]) / amplitude[valid, None]
    if valid.all():
        features["shape"] = shape
        if recovery is not None:
            features["recovery"] = recovered
    partial = {"amplitude": features["amplitude"].tolist(),
               "shape": [row.tolist() if ok else None for row, ok in zip(shape, valid, strict=True)],
               "recovery": [row.tolist() if ok and recovery is not None else None
                            for row, ok in zip(recovered, valid, strict=True)]}
    return features, {"baseline_median": anchor.tolist(), "baseline_mad_scaled": noise.tolist(),
                      "baseline_noise_floor_hit": (noise < FLOOR).tolist(),
                      "exposure_q90_abs": amplitude.tolist(), "snr": snr.tolist(),
                      "shape_channels_valid": valid.tolist(), "channel_features": partial}


def phase(rows, label, count, route):
    selected, times = _phase_values(rows, label, count)
    if {row.get("air_path_commanded") for row in selected} != {route}:
        raise ValueError(f"{label}: route must be {route}.")
    return _values(selected, label), times


def read_trial(path, metadata, trial):
    raw = path.parent / "raw.csv"
    if sha256(raw.read_bytes()).hexdigest() != trial.raw_hash:
        raise ValueError(f"Raw provenance mismatch for {trial.id}")
    with raw.open(encoding="utf-8-sig", newline="") as handle:
        rows = list(csv.DictReader(handle))
    phases = {label: {"count": sum(row["phase"] == label for row in rows),
                      "routes": sorted({row.get("air_path_commanded") or "missing" for row in rows if row["phase"] == label})}
              for label in ("BASELINE", "EXPOSURE", "RECOVERY")}
    baseline_rows = [r for r in rows if r["phase"] == "BASELINE"]
    temperatures = [float(r["temperature_c"]) for r in baseline_rows if r.get("temperature_c") not in (None, "", "null")]
    audit = {"uuid": trial.id, "raw_sha256": trial.raw_hash, "identity": trial.label,
             "session": trial.session, "day": trial.day, "boot_ids": sorted({r["boot_id"] for r in rows}),
             "trial_index": metadata.get("index"), "started_at": metadata.get("started_at"), "phases": phases,
             "sensor_status": {key: dict(Counter(r.get(key) or "missing" for r in rows))
                               for key in ("tgs2602_status", "mq3_1_status", "mq135_2_status", "mq3_2_status", "bme688_status")},
             "adc_rail_count": {key: sum(r.get(key) in {"32767", "-32768"} for r in rows)
                                for key in ("tgs2602_adc_count", "mq3_1_adc_count", "mq135_2_adc_count", "mq3_2_adc_count")},
             "baseline_temperature_median_c": float(np.median(temperatures)) if temperatures else None}
    try:
        baseline, bt = phase(rows, "BASELINE", 60, "SAMPLE")
        exposure, et = phase(rows, "EXPOSURE", 120, "SAMPLE")
        if bt[-1] >= et[0]:
            raise ValueError("Exposure must follow baseline.")
    except ValueError as error:
        return dict.fromkeys(BLOCKS), {**audit, "qc_error": str(error)}, None
    recovery, rt = None, None
    try:
        recovery, rt = phase(rows, "RECOVERY", 60, "FILTERED_AIR")
        if rt[0] <= et[-1]:
            raise ValueError("Recovery must follow exposure.")
    except ValueError as error:
        audit["recovery_error"] = str(error)
        recovery, rt = None, None
    features, diagnostics = signal_features(baseline, exposure, recovery)
    audit.update(diagnostics, baseline_to_exposure_s=float(et[0] - bt[-1]),
                 recovery_extra_s=float(rt[-1] - et[-1]) if rt is not None else None,
                 available_blocks=[b for b in BLOCKS if features[b] is not None],
                 features={b: value.tolist() if value is not None else None for b, value in features.items()})
    return features, audit, (baseline, exposure, recovery, bt-et[0], et-et[0], None if rt is None else rt-et[0])


def fit_block(values, archive, floor):
    """Use one common dimensionality. A missing block stays missing."""
    fit = [values[i] for i in archive if values[i] is not None]
    matrix = np.full((len(values), len(values)), np.nan)
    if len(fit) < 2:
        return matrix, {"fit_count": len(fit), "scale": None}
    q25, q75 = np.quantile(fit, [.25, .75], axis=0)
    scale = np.maximum((q75 - q25) / 1.349, floor)
    indices = [i for i, value in enumerate(values) if value is not None]
    z = np.stack([values[i] / scale for i in indices]).reshape(len(indices), -1)
    matrix[np.ix_(indices, indices)] = -np.sqrt(np.mean((z[:, None] - z[None, :]) ** 2, axis=-1))
    return matrix, {"fit_count": len(fit), "scale": scale.tolist()}


def repeatability(trials, archive, matrices):
    result = {}
    for block, matrix in matrices.items():
        groups = {key: {} for key in ("same_session", "cross_session", "impostor")}
        for i, j in combinations(archive, 2):
            a, b = trials[i], trials[j]
            if a.label == b.label:
                kind = "same_session" if a.session == b.session else "cross_session"
            elif a.session != b.session:
                kind = "impostor"
            else:
                continue
            if not np.isfinite(matrix[i, j]):
                continue
            unit = tuple(sorted(((a.label, a.session), (b.label, b.session))))
            groups[kind].setdefault(unit, []).append(float(-matrix[i, j]))
        values = {k: [float(np.median(v)) for v in items.values()] for k, items in groups.items()}
        summary = {k: {"pairs": sum(map(len, groups[k].values())), "groups": len(v),
                       "q10_q50_q90": np.quantile(v, [.1, .5, .9]).tolist() if v else None}
                   for k, v in values.items()}
        known, unknown = values["cross_session"], values["impostor"]
        if known and unknown:
            summary["rho"] = float(np.median(known) / max(np.median(unknown), 1e-12))
            summary["auc"] = float(roc_auc_score([1] * len(known) + [0] * len(unknown), -np.array(known + unknown)))
        result[block] = summary
    return result


def plot_demo(output, trials, traces):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    directory = output / "plots"
    directory.mkdir(parents=True, exist_ok=True)
    for group in (("09d5a2be", "031ec545", "2c98945e", "24c5e36a"),
                  ("24c5e36a", "ae4c9651", "214b8fbb", "d938cc62")):
        fig, axes = plt.subplots(6, 2, figsize=(12, 13), sharex=True)
        for trial, trace in zip(trials, traces, strict=True):
            if trace is None or not trial.id.startswith(group):
                continue
            baseline, exposure, recovery, bt, et, rt = trace
            anchor = np.median(domain(baseline)[:, -30:], axis=1)
            for c, key in enumerate(KEYS):
                for values, times in ((baseline, bt), (exposure, et), (recovery, rt)):
                    if values is None:
                        continue
                    color = f"C{group.index(trial.id[:8])}"
                    axes[c, 0].plot(times, values[c], color=color, label=trial.id[:8] if times is bt else None)
                    axes[c, 1].plot(times, domain(values)[c] - anchor[c], color=color)
                axes[c, 0].set_ylabel(key)
        for ax in axes[-1]:
            ax.set_xlabel("Seconds from exposure start")
        axes[0, 0].legend(fontsize=8)
        axes[0, 0].set_title("Raw (channel units)")
        axes[0, 1].set_title("Response (log ratio for BME gas)")
        fig.tight_layout()
        fig.savefig(directory / f"{group[0]}_comparison.png", dpi=130)
        plt.close(fig)


def score_blocks(bench, data, output):
    paths, _, controls = file_manifest(data)
    trials, archive = bench.inputs.trials, bench.inputs.train
    extracted, audits, traces = zip(*(read_trial(*paths[t.id], t) for t in trials), strict=True)
    matrices, config = {}, {}
    for block in BLOCKS:
        floor = FLOOR[:, None] if block == "amplitude" else .05
        matrices[block], config[block] = fit_block([row[block] for row in extracted], archive, floor)
    plot_demo(output, trials, traces)
    extra = [r["recovery_extra_s"] for r in audits if r.get("recovery_extra_s") is not None]
    from scripts.benchmark_open_set_next import write_json

    write_json(output / "signal_audit.json", {"trials": audits, "controls_marked": len(controls),
               "recovery_extra_s_q10_q50_q90": np.quantile(extra, [.1, .5, .9]).tolist() if extra else None})
    return matrices, {"channels": KEYS, "minimum_snr": MIN_SNR, "noise_floor": FLOOR.tolist(),
                      "normalized_feature_floor": .05, "recovery_windows_s": RECOVERY_WINDOWS,
                      "fitted_blocks": config, "archive_repeatability": repeatability(trials, archive, matrices)}
