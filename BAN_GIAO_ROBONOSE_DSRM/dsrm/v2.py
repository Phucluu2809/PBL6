"""Experimental three-reference DSRM verifier, using only the Python standard library."""
from dataclasses import dataclass
from datetime import datetime
import json
import math
from pathlib import Path
import statistics

from . import Matcher, MODEL_DIR, SLOTS, load_trial, negative_rms
from .preprocessing import CHANNELS, Trial


def baseline_change(trial, scale):
    return [(statistics.mean(c[30:]) - statistics.mean(c[:30])) / divisor
            for c, divisor in zip(trial.baseline, scale, strict=True)]


def fit_cholesky(changes):
    """OAS using the scikit-learn convention with ML covariance, six channels."""
    n = len(changes)
    if n < 2 or any(len(row) != 6 or not all(map(math.isfinite, row)) for row in changes):
        raise ValueError('Need at least two finite six-channel baseline changes')
    columns = list(zip(*changes, strict=True))
    p = len(columns)
    covariance = [[statistics.covariance(x, y) * (n - 1) / n for y in columns]
                  for x in columns]
    mu = statistics.mean(covariance[i][i] for i in range(p))
    if not math.isfinite(mu) or mu <= 0:
        raise ValueError("No baseline variation to estimate covariance")
    alpha = statistics.mean(x * x for row in covariance for x in row)
    denominator = (n + 1) * (alpha - mu * mu / p)
    shrink = min(1.0, (alpha + mu * mu) / denominator) if denominator > 0 else 1.0
    factor = [[0.0] * p for _ in range(p)]
    for i in range(p):
        for j in range(i + 1):
            value = (1 - shrink) * covariance[i][j]
            if i == j:
                value += shrink * mu
            value -= sum(factor[i][k] * factor[j][k] for k in range(j))
            factor[i][j] = math.sqrt(value) if i == j else value / factor[j][j]
    return factor, shrink


def whiten(response, factor):
    output = []
    for i, channel in enumerate(response):
        residual = []
        for t, value in enumerate(channel):
            shared = sum(factor[i][j] * output[j][t] for j in range(i))
            residual.append((value - shared) / factor[i][i])
        output.append(residual)
    return output


def _templates():
    # Delays and time constants are in seconds on the 1 Hz exposure grid.
    for onset in (0, 5, 10, 20, 30):
        for tau in (5, 10, 20, 40, 80):
            curve = tuple(-math.expm1(-max(0, t - onset) / tau) for t in range(120))
            norm = math.sqrt(sum(x*x for x in curve))
            yield onset, tau, tuple(x / norm for x in curve), norm


TEMPLATES = tuple(_templates())


def kinetic_fit(channel):
    """Fit signed amplitude by least squares and report the fraction of energy explained."""
    energy = sum(x*x for x in channel)
    if energy == 0:
        return tuple(channel), {"onset_s": None, "tau_s": None, "amplitude": 0, "fit_fraction": None}
    projections = [sum(x*y for x, y in zip(channel, curve, strict=True))
                   for _, _, curve, _ in TEMPLATES]
    index = max(range(len(projections)), key=lambda i: abs(projections[i]))
    onset, tau, curve, norm = TEMPLATES[index]
    coef = projections[index]
    return tuple(coef*x for x in curve), {
        "onset_s": onset, "tau_s": tau, "amplitude": coef / norm,
        "fit_fraction": min(1.0, coef**2 / energy),
    }


@dataclass
class Prepared:
    trial: Trial
    response: tuple
    whitened: list
    kinetic: list
    qc: dict
    blank_id: str | None


def prepare(trial, scale, factor, blank=None):
    response = trial.response("pre30", scale)
    if not all(math.isfinite(v) for c in response for v in c):
        raise ValueError("Invalid scaled response")
    if blank is not None:
        if (not trial.session or trial.session != blank.session or trial.uuid == blank.uuid
                or trial.raw_sha256 == blank.raw_sha256 or not blank.started_at or not trial.started_at):
            raise ValueError("Blank must be a separate trial in the same session")
        before, after = map(datetime.fromisoformat, (blank.started_at, trial.started_at))
        if not before.tzinfo or not after.tzinfo or before >= after:
            raise ValueError("Blank must precede the trial")
        control = blank.response("pre30", scale)
        response = tuple(tuple(x-y for x, y in zip(c, b, strict=True))
                         for c, b in zip(response, control, strict=True))
    fitted, diagnostics = zip(*(kinetic_fit(c) for c in response))
    for (key, _), base, trace, detail in zip(CHANNELS, trial.baseline, response, diagnostics, strict=True):
        center = statistics.median(base)
        detail.update(channel=key, baseline_mad=statistics.median(abs(x-center) for x in base),
                      baseline_slope_per_s=statistics.linear_regression(range(60), base).slope,
                      signed_auc=math.fsum(trace) - (trace[0] + trace[-1]) / 2)
    energy = statistics.mean(x*x for c in response for x in c)
    noise = statistics.mean(statistics.pvariance(c) / s**2
                            for c, s in zip(trial.baseline, scale, strict=True))
    qc = {"rms": math.sqrt(energy), "baseline_rms": math.sqrt(noise),
          "weak": energy <= noise, "kinetics": diagnostics,
          "pre30_fallback": trial.pre30_fallback,
          "blank_pre30_fallback": blank.pre30_fallback if blank else None}
    return Prepared(trial, response, whiten(response, factor), whiten(fitted, factor), qc,
                    blank.uuid if blank else None)


def compare(query, references):
    if set(references) != set(SLOTS):
        raise ValueError("Expected three slots A/B/C")
    samples = [query, *references.values()]
    ids = {sample.trial.uuid for sample in samples}
    hashes = {sample.trial.raw_sha256 for sample in samples}
    if len(ids) != 4 or len(hashes) != 4:
        raise ValueError("Expected four distinct trials")
    blanks = {sample.blank_id for sample in samples}
    if ids & blanks or (None in blanks and len(blanks) > 1):
        raise ValueError("Inconsistent blank controls")
    ranking = []
    for slot in SLOTS:
        ref = references[slot]
        ranking.append({"slot": slot, "reference_id": ref.trial.uuid,
                        "rms": negative_rms(query.response, ref.response),
                        "mahalanobis": negative_rms(query.whitened, ref.whitened),
                        "kinetic": negative_rms(query.kinetic, ref.kinetic)})
    ranking.sort(key=lambda r: -r["rms"])
    first, second = ranking[:2]
    margin = first["rms"] - second["rms"]
    tied = margin <= 1e-7 + 1e-6 * max(abs(first["rms"]), abs(second["rms"]))
    reasons = []
    if tied:
        reasons.append("TIED")
    if any(s.qc["weak"] for s in samples):
        reasons.append("WEAK_RESPONSE")
    if any(s.qc["pre30_fallback"] or s.qc["blank_pre30_fallback"] for s in samples):
        reasons.append("PRE30_FALLBACK")
    return {"candidate": None if tied else first["slot"], "ranking": ranking, "margin": margin,
            "reasons": reasons, "rms": first["rms"], "mahalanobis": first["mahalanobis"],
            "combined": -math.hypot(first["mahalanobis"], first["kinetic"]) / math.sqrt(2)}


def research_decision(result, score, thresholds):
    if result["reasons"] or result["candidate"] is None or thresholds is None:
        return "UNCERTAIN"
    if not all(math.isfinite(x) for x in (score, thresholds["5"], thresholds["10"])):
        raise ValueError("Invalid score or threshold")
    if thresholds["5"] < thresholds["10"]:
        raise ValueError("Invalid threshold order")
    if score >= thresholds["5"]:
        return "KNOWN_" + result["candidate"]
    return "UNKNOWN" if score < thresholds["10"] else "UNCERTAIN"


def previous_blanks(check_path, data, trials):
    """Match only controls bound by the validated pilot to earlier same-session slots."""
    report = json.loads(Path(check_path).read_text(encoding="utf-8-sig"))
    if report.get("status") != "COLLECTION_VALIDATED":
        raise ValueError("Expected a validated pilot check")
    latest, bindings = {}, {}
    requested = {t.uuid: t for t in trials}
    seen = set()
    for row in report["slots"]:
        uid = row["uuid"]
        if uid in seen or row["errors"]:
            raise ValueError("Duplicate or invalid pilot slot")
        seen.add(uid)
        session = row["session"]
        if row["role"] == "blank":
            latest[session] = row
        elif uid in requested:
            sample = requested[uid]
            if (sample.session != session or sample.raw_sha256 != row["raw_sha256"]
                    or session not in latest):
                raise ValueError("Missing or mismatched pilot binding")
            bindings[uid] = latest[session]
    if set(bindings) != set(requested):
        raise ValueError("Trials missing from pilot check")
    required = {row["uuid"]: row["raw_sha256"] for row in bindings.values()}
    controls = {}
    for path in Path(data).rglob("metadata.json"):
        meta = json.loads(path.read_text(encoding="utf-8-sig"))
        uid = meta.get("trial_id")
        if uid in required:
            trial = load_trial(path.parent)
            if trial.raw_sha256 == required[uid]:
                controls[uid] = trial
    if set(controls) != set(required):
        raise ValueError("Missing blank raw or SHA-256 mismatch")
    return {uid: controls[row["uuid"]] for uid, row in bindings.items()}


def load_verifier(matcher):
    model = json.loads((MODEL_DIR / "v2.json").read_text(encoding="utf-8"))
    factor = model["factor"]
    if (model["schema"] != "dsrm.v2.research.1" or tuple(model["scale"]) != matcher.scale
            or len(factor) != 6 or any(len(row) != 6 or not all(map(math.isfinite, row))
                                      or row[i] <= 0 or any(row[i+1:]) for i, row in enumerate(factor))):
        raise ValueError("Invalid verifier artifact")
    return model


def match_v2(query, references, *, kinetic=False, pilot_check=None, data=None):
    matcher = Matcher()
    model = load_verifier(matcher)
    factor = model["factor"]
    trials = {key: load_trial(path) for key, path in {"query": query, **references}.items()}
    if bool(pilot_check) != bool(data):
        raise ValueError("Provide --pilot-check and --data together")
    blanks = previous_blanks(pilot_check, data, trials.values()) if pilot_check else {}
    samples = {key: prepare(t, matcher.scale, factor, blanks.get(t.uuid)) for key, t in trials.items()}
    result = compare(samples["query"], {k: samples[k] for k in references})
    metric = "combined" if kinetic else "mahalanobis"
    if blanks:
        result["reasons"].append("BLANK_THRESHOLD_UNAVAILABLE")
    thresholds = None if blanks else model["thresholds"][metric]
    return {**result, "status": "RESEARCH_ONLY_UNCALIBRATED", "decision": None,
            "metric": metric, "score": result[metric], "thresholds": thresholds,
            "research_decision": research_decision(result, result[metric], thresholds),
            "inputs": {k: {"uuid": s.trial.uuid, "raw_sha256": s.trial.raw_sha256,
                           "blank_id": s.blank_id, "qc": s.qc} for k, s in samples.items()}}
