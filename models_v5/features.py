"""Build a 48-feature baseline context while preserving ResCNN64 input units."""

import csv
from functools import partial
from pathlib import Path

import numpy as np
import torch

from models_v2.learned import BaselineCorrector
from robonose_s3.rescnn64 import MODEL_CHANNELS, prepare_trial


CORRECTOR = partial(BaselineCorrector, input_features=48)
GAS_INDEX = next(i for i, (key, _) in enumerate(MODEL_CHANNELS) if key == "gas_resistance_ohm")
PAIR_START, PAIR_END = np.triu_indices(60, k=1)
WINDOW_STATISTICS = {"mean": np.mean, "median": np.median}


def phase_trace(folder, phase):
    with (Path(folder) / "raw.csv").open(encoding="utf-8-sig", newline="") as handle:
        rows = [row for row in csv.DictReader(handle, strict=True) if row["phase"] == phase]
    times = np.asarray([float(row["mono_s"]) for row in rows])
    values = np.asarray([[float(row[key]) for row in rows] for key, _ in MODEL_CHANNELS])
    return times, values


def baseline_features(times, values, window_statistic):
    times = times - times[0]
    values = values.copy()
    values[GAS_INDEX] = np.log(values[GAS_INDEX])
    windows = WINDOW_STATISTICS[window_statistic](values.reshape(6, 6, 10), axis=-1).reshape(-1)
    slopes = np.median(
        (values[:, PAIR_END] - values[:, PAIR_START]) / (times[PAIR_END] - times[PAIR_START]),
        axis=1,
    )
    detrended = values - slopes[:, None] * times
    residual_mad = np.median(np.abs(detrended - np.median(detrended, axis=1, keepdims=True)), axis=1)
    return torch.from_numpy(np.concatenate((windows, slopes, residual_mad)).astype(np.float32))


def inputs(folder, encoder, *, window_statistic):
    exposure, info = prepare_trial(
        folder, baseline_warn=encoder.settings.get("baseline_warn", False),
        compatibility=encoder.artifact.get("compatibility"),
    )
    times, values = phase_trace(folder, "BASELINE")
    features = baseline_features(times, values, window_statistic)
    scaled = torch.from_numpy((exposure - encoder.center) / encoder.scale)
    return features, scaled, info
