"""Replay one-shot episodes with archive-fitted, gallery-wide channel masks."""

import argparse
from collections import Counter, defaultdict
import json
from pathlib import Path
from time import perf_counter

import numpy as np
from sklearn.metrics import roc_auc_score

from robonose_s3.open_set import decide
from scripts.benchmark_one_shot_open_set import OUTPUT, TARGET_FPIR, fit_cutoffs, pair_evidence, summarize
from scripts.benchmark_one_shot_signal_blocks import FLOOR
from scripts.benchmark_open_set_next import write_csv, write_json


ROOT = OUTPUT / "quality_aware"
CHANNELS = ("A0", "A1", "A2", "A3", "BME", "RH")
MIN_CHANNELS = 4


def load(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def archive_scales(block, audit, archive):
    scales, provenance = {}, {}
    for c, channel in enumerate(CHANNELS):
        valid = [audit[uid] for uid in sorted(archive)
                 if audit[uid].get("channel_features", {}).get(block, [None] * 6)[c] is not None]
        sessions = {row["session"] for row in valid}
        people = {row["identity"] for row in valid}
        provenance[channel] = {"trials": len(valid), "sessions": len(sessions), "people": len(people)}
        if len(people) < 2 or len(sessions) < 2:
            continue
        low, high = np.quantile([row["channel_features"][block][c] for row in valid], [.25, .75], axis=0)
        scales[c] = np.maximum((high - low) / 1.349, FLOOR[c] if block == "amplitude" else .05)
        provenance[channel]["scale"] = scales[c].tolist()
    return scales, provenance


def common_mask(four_trials, scales):
    if len(four_trials) != 4:
        raise ValueError("Expected one query and three references")
    return tuple(c for c in sorted(scales) if all(trial[c] is not None for trial in four_trials))


def score_pairs(four_trials, mask, scales):
    if not mask:
        raise ValueError("Pair scores require a nonempty common mask")
    vector = np.concatenate([np.asarray([trial[c] for trial in four_trials]) / scales[c] for c in mask], axis=1)
    return -np.sqrt(np.mean((vector[0] - vector[1:]) ** 2, axis=1))


def support(examples):
    counts = {}
    for known in (True, False):
        rows = [row for row, e in examples if row["enrolled"] == known and e is not None and e.proposal is not None]
        counts["known" if known else "unknown"] = {"queries": len({r["uuid"] for r in rows}),
            "sessions": len({r["session"] for r in rows}), "people": len({r["true"] for r in rows})}
    return counts


def fit_mode(examples):
    counts = support(examples)
    eligible = all(min(group.values()) >= 2 for group in counts.values())
    return {"support": counts, "cutoffs": fit_cutoffs(examples, TARGET_FPIR) if eligible else None,
            "support_ok": eligible}


def scored_rows(rows, audit, block, scales, amplitude_scales, core):
    for source in rows:
        refs = source["gallery"]
        if len(refs) != 3 or len(set(source["identities"])) != 3 or source["uuid"] in refs:
            raise ValueError("Quality benchmark requires a locked gallery of three distinct references")
        inputs = [audit[uid].get("channel_features", {}) for uid in (source["uuid"], *refs)]
        start = perf_counter()
        features = [item.get(block, [None] * 6) for item in inputs]
        available = common_mask(features, scales)
        mask = available if core is None else core if set(core).issubset(available) else ()
        mask_key = "+".join(CHANNELS[c] for c in mask) if len(mask) >= MIN_CHANNELS else None
        scores = score_pairs(features, mask, scales).tolist() if mask_key else None
        # Matched comparator uses the same query, references and effective channels.
        a_features = [item.get("amplitude", [None] * 6) for item in inputs]
        a_mask = common_mask(a_features, amplitude_scales)
        amp = score_pairs(a_features, mask, amplitude_scales).tolist() if mask_key and set(mask).issubset(a_mask) else None
        yield {"uuid": source["uuid"], "query_hash": source["query_hash"], "session": source["session"],
               "true": source["true"], "enrolled": source["enrolled"], "episode_id": source["episode_id"],
               "gallery": refs, "gallery_hash": source["gallery_hash"], "labels": source["identities"],
               "fixed_candidate": source["candidate"], "available_mask": [CHANNELS[c] for c in available],
               "mask": mask_key, "scores": scores, "amplitude_scores": amp,
               "scoring_ms": (perf_counter()-start) * 1000}


def compare_separation(rows, key):
    pairs = {}
    separations = []
    for row in rows:
        if row["scores"] is None or row["amplitude_scores"] is None:
            continue
        scores = row[key]
        for ref, label, score in zip(row["gallery"], row["labels"], scores, strict=True):
            pairs[row["uuid"], ref, row["mask"]] = (row["true"] == label, score)
        if row["enrolled"]:
            e = pair_evidence(row["labels"], scores, row["true"])
            separations.append(e.margin)
    known = [(k, -s) for k, s in pairs.values() if k]
    unknown = [(k, -s) for k, s in pairs.values() if not k]
    groups = known + unknown
    return {"genuine_pairs": len(known), "impostor_pairs": len(unknown),
            "rho": float(np.median([v for _, v in known]) / max(np.median([v for _, v in unknown]), 1e-12))
            if known and unknown else None,
            "auc": float(roc_auc_score([k for k, _ in groups], [-v for _, v in groups])) if known and unknown else None,
            "known_positive_margin": sum(s > 0 for s in separations), "known_scored": len(separations)}


def evaluate(cohorts, method, score_key):
    def evidence(row):
        if row[score_key] is None:
            return None
        return pair_evidence(row["labels"], row[score_key], row["fixed_candidate"], rerank=method != "F1")

    examples = defaultdict(list)
    for row in cohorts["calibration"]:
        if row["mask"]:
            examples[row["mask"]].append((row, evidence(row)))
    calibration = {mask: fit_mode(items) for mask, items in examples.items()}
    for group, rows in cohorts.items():
        results = []
        for row in rows:
            e = evidence(row)
            bounds = calibration.get(row["mask"], {}).get("cutoffs")
            status, name = decide(e, *bounds) if e is not None and bounds else ("UNCALIBRATED", None)
            oracle = pair_evidence(row["labels"], row[score_key], row["true"]) if row["enrolled"] and e else None
            results.append({**row, "status": status, "name": name, "candidate": e.proposal if e else None,
                            "absolute": e.proposed_score if e else None, "margin": e.margin if e else None,
                            "oracle_pass": bool(oracle and bounds and decide(oracle, *bounds)[0] == "KNOWN"),
                            "thresholds": bounds, "reason": "insufficient_channels" if not row["mask"] else
                            "mask_uncalibrated" if not bounds else status.lower()})
        yield group, results, calibration


def run(root, baseline):
    audit_doc = load(baseline / "signal_audit.json")
    audit = {row["uuid"]: row for row in audit_doc["trials"]}
    provenance = load(baseline / "calibration.json")
    archive = {row["id"] for row in provenance["archive_fit"]}
    if any(audit[row["id"]]["raw_sha256"] != row["raw"] for row in provenance["archive_fit"]):
        raise ValueError("Archive raw hash mismatch")
    if archive & (set(provenance["calibration_trials"]) | set(provenance["test_trials"])):
        raise ValueError("Archive overlaps the episode splits")
    base = load(baseline / "results.json")
    source = {g: methods["verify_fixed_raw"] for g, methods in base["queries"].items()}
    for rows in source.values():
        for row in rows:
            if audit[row["uuid"]]["raw_sha256"] != row["query_hash"]:
                raise ValueError("Query raw hash mismatch")
    manifest = load(baseline / "episode_manifest.json")
    for episode in manifest:
        for row in episode["references"].values():
            if audit[row["uuid"]]["raw_sha256"] != row["raw_hash"]:
                raise ValueError("Reference raw hash mismatch")

    amplitude, a_provenance = archive_scales("amplitude", audit, archive)
    calibration, summaries, traces, coverage, separation = {}, [], {}, [], []
    feature_scales = {"amplitude": a_provenance}
    for block in ("shape", "recovery"):
        scales, info = archive_scales(block, audit, archive)
        core = tuple(sorted(sorted(scales, key=lambda c: (-info[CHANNELS[c]]["trials"], c))[:MIN_CHANNELS]))
        feature_scales[block] = {"channels": info, "fixed_core": [CHANNELS[c] for c in core]}
        for mode in ("fixed_core", "dynamic"):
            cohort = {g: list(scored_rows(rows, audit, block, scales, amplitude, core if mode == "fixed_core" else None))
                      for g, rows in source.items()}
            for g, rows in cohort.items():
                separation.append({"block": block, "mode": mode, "group": g,
                                   **{k: compare_separation(rows, k) for k in ("scores", "amplitude_scores")}})
                for (mask, enrolled), n in Counter((r["mask"], r["enrolled"]) for r in rows).items():
                    coverage.append({"block": block, "mode": mode, "group": g, "mask": mask, "enrolled": enrolled, "count": n})
            for method, key in (("F1", "scores"), ("F2", "scores"), ("A_matched", "amplitude_scores")):
                variant = f"{block}_{mode}_{method}"
                traces[variant] = {}
                for group, rows, cuts in evaluate(cohort, method, key):
                    calibration[variant] = cuts
                    traces[variant][group] = rows
                    available = [r for r in rows if r[key] is not None]
                    matched = summarize(available)
                    summaries.append({"variant": variant, "group": group, **summarize(rows),
                                      "available_known": matched["known"], "available_unknown": matched["unknown"],
                                      "conditional_tpir": matched["tpir"], "conditional_fpir": matched["fpir"],
                                      "scoring_p50_ms": float(np.median([r["scoring_ms"] for r in rows]))})
    root.mkdir(parents=True, exist_ok=True)
    write_json(root / "feature_scales.json", feature_scales)
    write_json(root / "mode_calibration.json", calibration)
    write_json(root / "diagnostics.json", {"separation": separation, "traces": traces,
               "controls_marked": audit_doc["controls_marked"], "recovery_extra_s_q10_q50_q90": audit_doc["recovery_extra_s_q10_q50_q90"]})
    write_csv(root / "mask_coverage.csv", coverage)
    write_csv(root / "results.csv", [{k: v for k, v in r.items() if k not in {"by_status", "by_person"}} for r in summaries])
    return summaries


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=ROOT)
    parser.add_argument("--baseline", type=Path, default=ROOT / "baseline")
    args = parser.parse_args()
    for row in run(args.output, args.baseline):
        if row["variant"].endswith("_F2"):
            print(row["variant"], row["group"], row["available_known"], row["available_unknown"],
                  row["known_correct"], row["unknown_false_accept"], row["known_wrong_accept"])


if __name__ == "__main__":
    main()
