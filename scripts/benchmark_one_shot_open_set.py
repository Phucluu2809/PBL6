"""Evaluate frozen one-shot verification on fixed three-person galleries."""

import argparse
from collections import Counter, defaultdict
from datetime import datetime, timedelta
from hashlib import sha256
from itertools import combinations
import json
from pathlib import Path

import numpy as np
import torch

from robonose_s3.ensemble import normalize, tied
from robonose_s3.open_set import decide, identity_evidence
from scripts.benchmark_adaptive_candidate_rescue import draft, rescue
from scripts.audit_cross_session_signal import file_manifest
from scripts.benchmark_baseline_v5 import GAS_INDEX, read_trace
from scripts.benchmark_open_set_metric import base_record
from scripts.benchmark_open_set_next import Benchmark, write_csv, write_json
from scripts.benchmark_three_model_ensemble import Case
from scripts.benchmark_unknown_softmin import SoftminEvidence


OUTPUT = Path("runtime/ensemble/one_shot_open_set")
TEST_DAY = "2026-12-04"
TARGET_FPIR = .10
F36_CHANNELS = ("a0", "a1", "a2", "a3", "bme_gas", "rh")
METHODS = {
    "v3": ("v3", "v3"), "v4": ("v4", "v4"), "features36": ("features36", "f36"),
    "gallery_bme_capped": ("gallery_bme", "capped"), "fixed_bme_capped": ("fixed_bme", "capped"),
    "v4_capped": ("v4", "capped"), "fixed_bme_radius": ("fixed_bme", "radius"),
    "verify_capped": (None, "capped"), "verify_no_a1": (None, "no_a1"),
    "verify_fixed_raw": (None, "fixed_raw"), "verify_softmin_b3": (None, "softmin_b3"),
    "fixed_raw_capped": ("fixed_raw", "capped"),
    "fixed_raw_softmin_b3": ("fixed_raw", "softmin_b3"),
    "fixed_raw_exposure_shape": ("fixed_raw", "exposure_shape"),
    "verify_exposure_shape": (None, "exposure_shape"),
    **{f"fixed_raw_capped_without_{channel}": ("fixed_raw", f"capped_without_{channel}")
       for channel in F36_CHANNELS},
}


def episodes(trials, metadata):
    december = [i for i, t in enumerate(trials) if t.day.startswith("2026-12-")]
    starts = {i: datetime.fromisoformat(metadata[trials[i].id]["started_at"]) for i in december}
    finishes = {}
    for i in december:
        record = metadata[trials[i].id]
        duration = record["finished_mono_s"] - record["started_mono_s"]
        if not np.isfinite(duration) or duration <= 0:
            raise ValueError(f"Invalid acquisition duration for {trials[i].id}.")
        finishes[i] = starts[i] + timedelta(seconds=duration)
    ordered = sorted(december, key=lambda i: (starts[i], trials[i].id))
    earlier = [i for i in ordered if trials[i].day < TEST_DAY]
    test = [i for i in ordered if trials[i].day == TEST_DAY]
    reserved = first_per_identity(trials, earlier)
    development = [i for i in earlier if i not in reserved]

    def episode(group, gallery, queries):
        names = {trials[i].label for i in gallery}
        if len(gallery) != 3 or len(names) != 3:
            raise ValueError("An episode needs three distinct enrolled identities.")
        if set(gallery) & set(queries):
            raise ValueError("A query cannot be its own reference.")
        if not queries:
            return
        yield group, gallery, [(Case(i, gallery, group), trials[i].label in names) for i in queries]

    for day in sorted({trials[i].day for i in development}):
        queries = [i for i in development if trials[i].day == day]
        sessions = {trials[i].session for i in queries}
        refs = first_per_identity(trials, (i for i in development
                                          if trials[i].day != day and trials[i].session not in sessions))
        for gallery in combinations(refs, 3):
            yield from episode("calibration", gallery, queries)

    registered = tuple(i for i in test if "_dangky_" in metadata[trials[i].id]["name"].casefold())
    if len(registered) != 3 or len({trials[i].session for i in registered}) != 1:
        raise ValueError("Expected one three-person registration session for the demo replay.")
    queries = [i for i in test if i not in registered]
    same_session = trials[registered[0]].session
    locked_at = max(finishes[i] for i in registered)
    yield from episode("demo_after_enrollment", registered, [i for i in queries if starts[i] > locked_at
                                                             and trials[i].session == same_session])
    enrolled_names = {trials[i].label for i in registered}
    yield from episode("demo_earlier_outsiders", registered, [i for i in queries if starts[i] < locked_at
                                                             and trials[i].label not in enrolled_names])
    for gallery in combinations(reserved, 3):
        sessions = {trials[i].session for i in gallery}
        locked_at = max(finishes[i] for i in gallery)
        yield from episode("cross_session", gallery, [i for i in queries if trials[i].session not in sessions
                                                      and starts[i] > locked_at])


def first_per_identity(trials, indices):
    refs = {}
    for i in indices:
        refs.setdefault(trials[i].label, i)
    return tuple(refs.values())


def pair_evidence(labels, scores, candidate=None, *, rerank=False):
    scores = np.asarray(scores, dtype=float)
    if len(labels) != 3 or len(set(labels)) != 3 or scores.shape != (3,) or not np.isfinite(scores).all():
        return None
    if rerank:
        order = np.argsort(scores)
        candidate = None if tied(scores[order[-1]], scores[order[-2]]) else labels[order[-1]]
    winner = labels.index(candidate) if candidate in labels else None
    return identity_evidence(labels, scores, winner)


def fit_cutoffs(examples, target):
    """Fit on whole-gallery decisions, with zero known wrong-name on calibration."""
    if {row["enrolled"] for row, _ in examples} != {True, False}:
        return None
    enrolled = np.array([row["enrolled"] for row, _ in examples])
    proposal = [e.proposal if e is not None else None for _, e in examples]
    right = enrolled & np.array([r["true"] == p for (r, _), p in zip(examples, proposal, strict=True)])
    absolute = np.array([e.proposed_score if p is not None else -np.inf
                         for (_, e), p in zip(examples, proposal, strict=True)])
    margin = np.array([e.margin if p is not None else -np.inf
                       for (_, e), p in zip(examples, proposal, strict=True)])
    unknown_count = int((~enrolled).sum())
    levels = np.unique(absolute[np.isfinite(absolute)])
    if not levels.size:
        return None
    margin_levels = np.unique(np.r_[0., margin[np.isfinite(margin) & (margin > 0)]])
    margin_pass = margin[None, :] >= margin_levels[:, None]
    best = None
    for cutoff in np.r_[levels, np.nextafter(levels[-1], np.inf)]:
        passed = margin_pass & (absolute >= cutoff)
        tp = (passed & right).sum(axis=1)
        fp = (passed & ~enrolled).sum(axis=1)
        wrong = (passed & enrolled & ~right).sum(axis=1)
        eligible = np.flatnonzero((tp > 0) & (fp <= target * unknown_count) & (wrong == 0))
        for j in eligible:
            rank = (int(tp[j]), -int(fp[j]), float(cutoff), float(margin_levels[j]))
            if best is None or rank > best:
                best = rank
    return best[-2:] if best is not None else None


def capped_channel_ablation(squared, caps):
    capped = np.minimum(squared, caps)
    return {
        f"capped_without_{channel}": (-np.sqrt(capped[:, np.arange(len(F36_CHANNELS)) != i].sum(axis=1))).tolist()
        for i, channel in enumerate(F36_CHANNELS)
    }


def calculate(bench, evaluator, cases, learned):
    bundle = bench.bundles["fixed_bme"]
    preset = bundle["preset"]
    for case, enrolled in cases:
        meta = base_record(bench.inputs, case, enrolled)
        item = evaluator.item(case, enrolled)
        row, soft, _ = item
        assert all(r == bench.legacy.radius for r in row.legacy_radii.values())
        scores = {key: row.raw[:, i].tolist() for i, key in enumerate(("v3", "v4", "f36"))}
        scores.update({key: [row.scores[key][row.people.index(p)] for p in row.labels]
                       for key in ("capped", "no_a1", "radius")})
        scores["fixed_raw"] = (normalize(row.raw, preset["normalization"], bundle["fixed"]) @ preset["weights"]).tolist()
        scores["softmin_b3"] = [soft["softmin_b3"][p] for p in row.labels]
        scores.update(capped_channel_ablation(bench.squared[case.query, list(case.gallery)], bench.legacy.caps))
        for key, matrix in learned.items():
            scores[key] = [float(v) if np.isfinite(v) else None for v in matrix[case.query, list(case.gallery)]]
        yield meta, item, scores


def configured_evidence(scored, selector, metric):
    _, (row, _, _), scores = scored
    if selector == "fixed_raw":
        ranked = pair_evidence(row.labels, scores["fixed_raw"], rerank=True)
        return pair_evidence(row.labels, scores[metric], ranked.proposal if ranked else None)
    order = row.candidates[selector] if selector is not None else ()
    return pair_evidence(row.labels, scores[metric], order[0] if order else None, rerank=selector is None)


def exposure_shape(exposure):
    """Return the three successive 30-second median changes for each channel."""
    values = np.asarray(exposure, dtype=float).copy()
    if values.shape != (len(F36_CHANNELS), 120) or not np.isfinite(values).all():
        raise ValueError("Expected six valid exposure channels with 120 samples.")
    if np.any(values[GAS_INDEX] <= 0):
        raise ValueError("BME gas resistance must be positive for the log transform.")
    values[GAS_INDEX] = np.log(values[GAS_INDEX])
    windows = np.median(values.reshape(len(F36_CHANNELS), 4, 30), axis=-1)
    return np.diff(windows, axis=-1)


def exposure_shape_scores(bench, data):
    paths, _, _ = file_manifest(data)
    features = np.stack([exposure_shape(read_trace(paths[t.id][0].parent)[1]) for t in bench.inputs.trials])
    archive = features[bench.inputs.train]
    low, high = np.quantile(archive, [.25, .75], axis=0)
    resolution_floor = np.array([.000375] * 4 + [.001, .05])[:, None]
    scales = np.maximum(high - low, resolution_floor)
    standardized = features / scales
    scores = -np.linalg.norm((standardized[:, None] - standardized[None, :]).reshape(len(features), len(features), -1),
                             axis=-1)
    provenance = {"fit_trials": len(archive), "channels": F36_CHANNELS, "scales": scales.tolist(),
                  "resolution_floor": resolution_floor.ravel().tolist(), "exposure_window_points": 30}
    return scores, provenance


def decisions(rows, method, cutoffs, bench, methods, *, r1_eligible=True):
    if method == "r1":
        controls = list(draft(bench, [(meta, item) for meta, item, _ in rows], cutoffs[method]))
    else:
        selector, key = methods[method]
    for i, entry in enumerate(rows):
        meta, (row, _, _), scores = entry
        if method == "r1":
            status, route, name, reason = rescue(controls[i], "R1")
            if not r1_eligible:
                status, route, name, reason = "UNCALIBRATED", "NONE", None, "r1_calibration_budget_unmet"
            candidate = controls[i]["v4_candidate"]
            oracle = cutoffs[method]["capped"] if r1_eligible else None
            trace = {"bme_changed_identity": controls[i]["bme_changed_identity"], "route": route, "reason": reason,
                     "fixed_evidence": controls[i]["fixed_evidence"]}
            key = "capped"
        else:
            e = configured_evidence(entry, selector, key)
            candidate = e.proposal if e is not None else None
            oracle = cutoffs[method]
            status, name = decide(e, *oracle) if e is not None and oracle else ("UNCERTAIN" if oracle else "UNCALIBRATED", None)
            trace = {}
            if key.startswith("signal_"):
                trace["block_available"] = all(value is not None for value in scores[key])
        signed = pair_evidence(row.labels, scores[key], candidate)
        genuine = pair_evidence(row.labels, scores[key], row.label) if meta["enrolled"] else None
        oracle_pass = genuine is not None and oracle is not None and decide(genuine, *oracle)[0] == "KNOWN"
        yield {**meta, **trace, "candidate": candidate, "status": status, "name": name,
               "query_hash": row.trial.raw_hash, "day": row.trial.day, "identities": row.labels,
               "scores": scores, "class": "ABC"[row.labels.index(name)] if name else None, "oracle_pass": oracle_pass,
               "absolute": signed.proposed_score if signed is not None else None,
               "margin": signed.margin if signed is not None else None,
               "oracle_absolute": genuine.proposed_score if genuine is not None else None,
               "oracle_margin": genuine.margin if genuine is not None else None}


def summarize(rows):
    counts = Counter(dict.fromkeys(("known", "unknown", "known_correct", "unknown_false_accept", "known_wrong_accept",
                                    "known_no_name", "top1_correct", "oracle_pass", "unknown_no_name", "uncalibrated"), 0))
    by_person = defaultdict(lambda: [0, 0])
    by_status = Counter()
    for row in rows:
        known, name, truth = row["enrolled"], row["name"], row["true"]
        counts["known" if known else "unknown"] += 1
        counts["known_correct"] += known and name == truth
        counts["unknown_false_accept"] += not known and name is not None
        counts["known_wrong_accept"] += known and name is not None and name != truth
        counts["known_no_name"] += known and name is None
        counts["unknown_no_name"] += not known and name is None
        counts["top1_correct"] += known and row["candidate"] == truth
        counts["oracle_pass"] += bool(row["oracle_pass"])
        counts["uncalibrated"] += row["status"] == "UNCALIBRATED"
        by_status[row["status"]] += 1
        by_person[known, truth][0] += 1
        by_person[known, truth][1] += (name == truth) if known else (name is not None)
    macro = {known: [count / n for (enrolled, _), (n, count) in by_person.items() if enrolled == known]
             for known in (True, False)}
    return {**counts, "tpir": counts["known_correct"] / counts["known"] if counts["known"] else None,
            "fpir": counts["unknown_false_accept"] / counts["unknown"] if counts["unknown"] else None,
            "person_macro_tpir": float(np.mean(macro[True])) if macro[True] else None,
            "person_macro_fpir": float(np.mean(macro[False])) if macro[False] else None,
            "unique_queries": len({r["uuid"] for r in rows}), "query_sessions": len({r["session"] for r in rows}),
            "by_status": dict(by_status),
            "by_person": [{"enrolled": enrolled, "identity": person, "queries": n, "accepted": count}
                          for (enrolled, person), (n, count) in sorted(by_person.items())]}


def threshold_conflicts(known, outsiders):
    """Audit cases a shared absolute/margin gate cannot separate at zero false accepts."""
    def coordinates(row):
        return row["absolute"], row["margin"]

    eligible = [row for row in outsiders if None not in coordinates(row)]
    return [
        {"known_query": row["uuid"],
         "outsiders_at_least_as_strong": [other["uuid"] for other in eligible
                                        if other["absolute"] >= row["absolute"] and other["margin"] >= row["margin"]]}
        for row in known if row["candidate"] == row["true"] and None not in coordinates(row)
    ]


def demo_channel_evidence(bench, rows):
    indices = {t.id: i for i, t in enumerate(bench.inputs.trials)}
    audit = []
    for row in rows:
        squared = bench.squared[indices[row["uuid"]], [indices[ref] for ref in row["gallery"]]]
        audit.append({
            "uuid": row["uuid"], "true": row["true"], "candidate": row["candidate"],
            "references": [
                {"identity": identity, "squared_distance": dict(zip(F36_CHANNELS, distances.tolist(), strict=True))}
                for identity, distances in zip(row["identities"], squared, strict=True)
            ],
        })
    return {"caps": dict(zip(F36_CHANNELS, bench.legacy.caps, strict=True)), "queries": audit}


def run(bench, metadata, output, data, *, signal_blocks=False):
    from scripts.benchmark_one_shot_pair_verifier import fit_verifiers

    trials = bench.inputs.trials
    evaluator = SoftminEvidence(bench)
    learned, pair_diagnostics = fit_verifiers(bench)
    learned["exposure_shape"], shape_provenance = exposure_shape_scores(bench, data)
    methods = {**METHODS, **{name: (None, name) for name in learned if name != "exposure_shape"}}
    if signal_blocks:
        from scripts.benchmark_one_shot_signal_blocks import score_blocks

        matrices, block_provenance = score_blocks(bench, data, output)
        for block, matrix in matrices.items():
            key = f"signal_{block}"
            learned[key] = matrix
            methods[f"fixed_raw_{key}"] = ("fixed_raw", key)
            methods[f"verify_{key}"] = (None, key)
    grouped, manifest, split_ids = defaultdict(list), [], defaultdict(set)
    for group, gallery, pairs in episodes(trials, metadata):
        refs = [trials[i] for i in gallery]
        gallery_hash = sha256("/".join(t.id + t.raw_hash for t in refs).encode()).hexdigest()
        episode_id = f"{group}-{len(manifest):03d}"
        split = "calibration" if group == "calibration" else "test"
        split_ids[split].update(trials[i].id for i in (*gallery, *(c.query for c, _ in pairs)))
        grouped[group].extend(({**meta, "episode_id": episode_id, "gallery_hash": gallery_hash}, item, scores)
                              for meta, item, scores in calculate(bench, evaluator, pairs, learned))
        manifest.append({"episode_id": episode_id, "group": group, "gallery_hash": gallery_hash,
                         "known_queries": sum(k for _, k in pairs), "unknown_queries": sum(not k for _, k in pairs),
                         "references": {slot: {"uuid": t.id, "raw_hash": t.raw_hash, "name": t.label,
                                                "session": t.session, "started_at": metadata[t.id]["started_at"]}
                                        for slot, t in zip("ABC", refs, strict=True)},
                         "queries": [{"uuid": trials[c.query].id, "enrolled": k} for c, k in pairs]})
    if split_ids["calibration"] & split_ids["test"]:
        raise ValueError("Calibration and test reuse a trial.")
    training = grouped["calibration"]
    thresholds = {method: fit_cutoffs([(r[0], configured_evidence(r, selector, key)) for r in training], TARGET_FPIR)
                  for method, (selector, key) in methods.items()}
    thresholds["r1"] = {"capped": thresholds["v4_capped"], "radius": thresholds["fixed_bme_radius"],
                        "no_a1": fit_cutoffs([(r[0], configured_evidence(r, "fixed_bme", "no_a1")) for r in training], TARGET_FPIR)}
    # R1 composes separately fitted branches. Check the budget again on the final decision.
    r1 = summarize(list(decisions(training, "r1", thresholds, bench, methods)))
    r1_eligible = (r1["fpir"] is not None and r1["fpir"] <= TARGET_FPIR and not r1["known_wrong_accept"]
                   and bool(r1["known_correct"]))
    outputs, summaries = {}, []
    for group, entries in grouped.items():
        outputs[group] = {}
        for method in thresholds:
            rows = list(decisions(entries, method, thresholds, bench, methods, r1_eligible=r1_eligible))
            outputs[group][method] = rows
            summaries.append({"group": group, "method": method, **summarize(rows)})
    if signal_blocks:
        block_provenance["episode_coverage"] = [
            {"group": group, "method": method, "known_available": sum(r["enrolled"] and r["block_available"] for r in rows),
             "unknown_available": sum(not r["enrolled"] and r["block_available"] for r in rows),
             "known_positive_separation": sum(r["oracle_margin"] is not None and r["oracle_margin"] > 0 for r in rows)}
            for group, variants in outputs.items() for method, rows in variants.items() if "_signal_" in method
        ]
        write_json(output / "feature_artifact.json", block_provenance)
    output.mkdir(parents=True, exist_ok=True)
    calibration_sessions = {t.session for t in trials if t.id in split_ids["calibration"]}
    test_sessions = {t.session for t in trials if t.id in split_ids["test"]}
    demo_known = outputs.get("demo_after_enrollment", {})
    demo_outsiders = outputs.get("demo_earlier_outsiders", {})
    capped_methods = ("fixed_raw_capped", *(f"fixed_raw_capped_without_{channel}" for channel in F36_CHANNELS))
    capped_candidates = [r for r in summaries if r["group"] == "calibration" and r["method"] in capped_methods
                         and thresholds[r["method"]] is not None]
    preferred = max(capped_candidates, key=lambda r: (r["known_correct"], -r["unknown_false_accept"],
                                                     -capped_methods.index(r["method"])), default=None)
    conflicts = {
        method: threshold_conflicts(demo_known.get(method, []), demo_outsiders.get(method, []))
        for method in methods
    }
    write_json(output / "episode_manifest.json", manifest)
    write_json(output / "calibration.json", {"target_fpir": TARGET_FPIR, "thresholds": thresholds,
               "model_sha256": bench.parameters["base_sha256"], "preset_sha256": bench.parameters["preset_sha256"],
               "pooled_radius": bench.legacy.radius, "r1_within_calibration_budget": r1_eligible,
               "protocol": "3-way-1-shot", "archive_fit": bench.inputs.archive_manifest, "pair_verifiers": pair_diagnostics,
               "exposure_shape": shape_provenance,
               "capped_variant_from_calibration": preferred["method"] if preferred else None,
               "calibration_trials": sorted(split_ids["calibration"]), "test_trials": sorted(split_ids["test"]),
               "calibration_test_session_overlap": sorted(calibration_sessions & test_sessions)})
    write_json(output / "results.json", {"summaries": summaries, "queries": outputs,
               "demo_threshold_conflicts": conflicts, "excluded_qc": bench.inputs.excluded,
               "demo_channel_evidence": demo_channel_evidence(
                   bench, demo_known.get("fixed_raw_capped", []) + demo_outsiders.get("fixed_raw_capped", []))})
    write_csv(output / "results.csv", [{k: v for k, v in row.items() if k not in {"by_person", "by_status"}}
                                      for row in summaries])
    return summaries


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data", type=Path, default=Path("data"))
    parser.add_argument("--output", type=Path)
    parser.add_argument("--signal-blocks", action="store_true", help="Audit and evaluate amplitude, shape and recovery")
    args = parser.parse_args()
    torch.set_num_threads(1)
    torch.manual_seed(42)
    data = args.data.resolve(strict=True)
    bench = Benchmark(data)
    metadata = {}
    for path in sorted(data.glob("2026-12-*/**/trials/*/metadata.json")):
        row = json.loads(path.read_text(encoding="utf-8-sig"))
        metadata[row["trial_id"]] = row
    output = args.output or (OUTPUT / "signal_repeatability" if args.signal_blocks else OUTPUT)
    summaries = run(bench, metadata, output, data, signal_blocks=args.signal_blocks)
    for row in summaries:
        print(row["group"], row["method"], row["known_correct"], row["unknown_false_accept"], row["known_wrong_accept"])


if __name__ == "__main__":
    main()
