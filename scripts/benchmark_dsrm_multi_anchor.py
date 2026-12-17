"""Final DSRM replay: D7, F1 energy and F2 midpoint on the frozen 3-way manifest."""

import argparse
from collections import Counter
import csv
from hashlib import sha256
from pathlib import Path
from time import perf_counter
from types import SimpleNamespace

import numpy as np

from scripts.audit_cross_session_signal import file_manifest
from scripts.audit_dsrm_anchor_components import ATOL, CHANNELS, frozen_ccr_macro
from scripts.audit_one_shot_signal_pipeline import quantiles
from scripts.benchmark_one_shot_dsrm import ROOT, evaluate, gallery_evidence, load, phase_data, response_levels
from scripts.benchmark_open_set_next import write_csv, write_json


ROOT_OUT = ROOT.with_name("dsrm_multi_anchor")
ANCHOR_AUDIT = ROOT.with_name("dsrm_anchor_audit")
BASELINES = ("fixed_raw", "D1", "D2", "D3", "D4", "D6")
METHODS = ("D7", "F1", "F2")
D7_VERSION = "median_last_30_BASELINE_domain_fixed_scale_rms_v1"


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def fuse_scores(d1, d3, h_query, h_reference):
    """Use frozen negative RMS and the anchor difference in scaled units."""
    hq, hr = np.asarray(h_query), np.asarray(h_reference)
    if (not np.isfinite([d1, d3]).all() or max(d1, d3) > 0 or hq.shape != (6,) or hr.shape != (6,)
            or not np.isfinite(hq).all() or not np.isfinite(hr).all()):
        raise ValueError("Expected finite negative RMS scores and six finite anchor shifts")
    energy = (d1*d1 + d3*d3) / 2
    penalty = float(np.mean((hq - hr)**2) / 4)
    midpoint = energy - penalty
    if midpoint < -ATOL:
        raise ValueError("Negative midpoint energy: verify shared scale and pair provenance")
    return -float(np.sqrt(energy)), -float(np.sqrt(max(0., midpoint))), penalty


def scored_row(source, scores):
    evidence = gallery_evidence(scores, source["labels"])
    t = scores[source["labels"].index(source["true"])] if source["enrolled"] and evidence else None
    sep = t - max(s for s, label in zip(scores, source["labels"], strict=True) if label != source["true"]) if t is not None else None
    result = {**{k: source[k] for k in ("query", "refs", "labels", "true", "enrolled", "session", "episode_id", "gallery_hash")},
              **(evidence or dict.fromkeys(("candidate", "maximum", "margin"))),
              "scores": scores, "true_score": t, "separation": sep}
    result["correct"] = result["enrolled"] and result["candidate"] == result["true"]
    return result


def read_components(path):
    with path.open(encoding="utf-8-sig", newline="") as handle:
        rows = list(csv.DictReader(handle))
    components = {(r["cohort"], r["query"], r["reference"]): r for r in rows}
    if len(rows) != len(components):
        raise ValueError("Duplicate pair audit rows")
    return components


def complementarity(scores):
    rows, summary = [], {}
    for cohort, methods in scores.items():
        subset = []
        for entries in zip(*(methods[m] for m in ("D1", "D3", *METHODS)), strict=True):
            d1, d3, *_ = entries
            category = ("both" if d1["correct"] and d3["correct"] else
                        "D1_only" if d1["correct"] else "D3_only" if d3["correct"] else "neither")
            result = {k: d1[k] for k in ("query", "gallery_hash", "true", "enrolled")}
            result["D1_D3_top1"] = category if d1["enrolled"] else "outside"
            for method, entry in zip(("D1", "D3", *METHODS), entries, strict=True):
                for key in ("candidate", "correct", "maximum", "margin", "true_score", "separation"):
                    result[f"{method}_{key}"] = entry[key]
            subset.append({"cohort": cohort, **result})
        rows.extend(subset)
        known = [r for r in subset if r["enrolled"]]
        unknown = [r for r in subset if not r["enrolled"]]
        summary[cohort] = {
            "D1_D3_known_overlap": dict(Counter(r["D1_D3_top1"] for r in known)),
            "top1_by_raw_query": {uid: {m: sum(r[m+"_correct"] for r in known if r["query"] == uid)
                                     for m in ("D1", "D3", *METHODS)} for uid in sorted({r["query"] for r in known})},
            "new_top1_by_branch_overlap": {m: {category: sum(r[m+"_correct"] and r["D1_D3_top1"] == category for r in known)
                                               for category in ("both", "D1_only", "D3_only", "neither")} for m in METHODS},
            "unknown_max_quantiles": {m: quantiles([r[m+"_maximum"] for r in unknown if r[m+"_maximum"] is not None])
                                      for m in ("D1", "D3", *METHODS)},
            "outside_max_delta_vs_D3": {m: quantiles([r[m+"_maximum"] - r["D3_maximum"] for r in unknown
                                                     if r[m+"_maximum"] is not None and r["D3_maximum"] is not None])
                                        for m in METHODS},
        }
    return rows, summary


def run(data, source, audit, output):
    started = perf_counter()
    if output.resolve() in {source.resolve(), audit.resolve()}:
        raise ValueError("Use a separate output for the final round")
    audit_meta = load(audit / "manifest.json")
    for name, expected in audit_meta["artifact_sha256"].items():
        if digest(source / name) != expected:
            raise ValueError(f"Frozen source hash differs: {name}")
    frozen = load(source / "manifest.json")
    for name, expected in frozen["hashes"].items():
        if digest(Path(name)) != expected:
            raise ValueError(f"Frozen model/setting hash differs: {name}")
    features = load(source / "feature_artifacts.json")
    scale = np.asarray(features["scale_fixed"])
    fit = set(features["fitted_on"])
    if scale.shape != (6,) or not np.isfinite(scale).all() or (scale <= 0).any() or fit != {r["id"] for r in frozen["archive_fit"]}:
        raise ValueError("Invalid frozen Response720 scale or archive provenance")
    episodes = {r["episode_id"]: r for r in load(source / "episode_manifest.json")}
    traces = {(r["method"], r["cohort"]): r["queries"] for r in load(source / "pair_traces.json")
              if r["method"] in BASELINES}
    source_metrics = {(r["method"], r["cohort"]): r for r in load(source / "open_set_metrics.json") if r["method"] in BASELINES}
    cohorts = sorted({cohort for _, cohort in traces})
    expected = {r["uuid"]: r for r in frozen["quality"]}
    uids = {uid for rows in traces.values() for r in rows for uid in [r["query"], *r["refs"]]}
    if fit & uids:
        raise ValueError("Archive and replay share a raw trial")
    components = read_components(audit / "pair_distance_components.csv")
    paths, _, _ = file_manifest(data)
    for row in frozen["archive_fit"]:
        path = paths[row["id"]][0]
        if digest(path.parent / "raw.csv") != row["raw"] or digest(path) != row["metadata"]:
            raise ValueError(f"Archive raw/metadata mismatch: {row['id']}")
    for uid in uids:
        if digest(paths[uid][0].parent / "raw.csv") != expected[uid]["raw_sha256"]:
            raise ValueError(f"Frozen raw hash differs: {uid}")
    inputs_hashed = perf_counter()

    cache_file = output / "d7_pair_cache.json"
    components_hash = digest(audit / "pair_distance_components.csv")
    fingerprint = {"method": D7_VERSION, "source_manifest": digest(source / "manifest.json"),
                   "scale_artifact": digest(source / "feature_artifacts.json"),
                   "episodes": digest(source / "episode_manifest.json"),
                   "pair_keys_sha256": sha256(repr(sorted(components)).encode()).hexdigest()}
    cache = load(cache_file) if cache_file.is_file() else None
    reuse = cache is not None and cache["fingerprint"] == fingerprint
    cached_d7 = {(r["query"], r["reference"]): r["score"] for r in cache["pairs"]} if reuse else {}
    prior_identity = None
    if reuse and (output / "manifest.json").is_file():
        prior = load(output / "manifest.json")
        if prior.get("D7_pair_cache_sha256", digest(cache_file)) != digest(cache_file):
            raise ValueError("D7 cache checksum differs from the recorded run")
        if prior["anchor_components_sha256"] == components_hash:
            prior_identity = load(output / "identity_check.json")["errors"]["midpoint_direct_rms"]
    tensors = {}
    if not reuse:
        for uid in sorted(uids):
            old = expected[uid]
            path, meta = paths[uid]
            trial = SimpleNamespace(id=uid, raw_hash=old["raw_sha256"], session=meta["session_id"], day=old["day"])
            baseline, exposure, pre, qc = phase_data(path, trial)
            if qc != old:
                raise ValueError(f"Anchor/grid provenance differs for {uid}")
            mean30, _, pre30 = response_levels(baseline, pre)
            median30 = np.median(baseline[:, -30:], axis=-1)
            tensors[uid] = ((exposure - median30[:, None])/scale[:, None],
                            (exposure - ((mean30 + pre30)/2)[:, None])/scale[:, None])
    front_done = perf_counter()
    scores, checks = {}, {}
    identity_errors = {"energy_penalty": 0., "midpoint_direct_rms": 0. if tensors else prior_identity,
                       "energy_from_parts": 0., "invariant_V": 0.}
    for cohort in cohorts:
        scores[cohort] = {m: traces[m, cohort] for m in BASELINES} | {m: [] for m in METHODS}
        for d1, d3 in zip(traces["D1", cohort], traces["D3", cohort], strict=True):
            ep = episodes[d1["episode_id"]]
            ordered = list(ep["references"].values())
            key = ("query", "refs", "labels", "enrolled", "episode_id", "gallery_hash", "true")
            if (any(d1[k] != d3[k] for k in key) or ep["gallery_hash"] != d1["gallery_hash"]
                    or [r["uuid"] for r in ordered] != d1["refs"] or [r["name"] for r in ordered] != d1["labels"]
                    or len(set(d1["labels"])) != 3 or d1["query"] in d1["refs"]
                    or any(r["raw_hash"] != expected[r["uuid"]]["raw_sha256"] for r in ordered)
                    or {"uuid": d1["query"], "enrolled": d1["enrolled"]} not in ep["queries"]):
                raise ValueError("Frozen query or gallery mismatch")
            q = d1["query"]
            values = {method: [] for method in METHODS}
            for ref, m, p in zip(d1["refs"], d1["scores"], d3["scores"], strict=True):
                pair_key = cohort, q, ref
                row = components[pair_key]
                if not np.allclose([m, p], [float(row["D1_score"]), float(row["D3_score"])], atol=ATOL, rtol=0):
                    raise ValueError("Scores differ from saved L/V audit")
                if pair_key not in checks:
                    hq, hr, lm, lp, v = (np.array([float(row[f"{name}_{c}"]) for c in CHANNELS])
                                         for name in ("h_query", "h_ref", "L_D1", "L_D3", "V"))
                    f1, f2, penalty = fuse_scores(m, p, hq, hr)
                    if not reuse and (q, ref) not in cached_d7:
                        cached_d7[q, ref] = -float(np.sqrt(np.mean((tensors[q][0] - tensors[ref][0])**2)))
                    if (q, ref) not in cached_d7 or not np.isfinite(cached_d7[q, ref]) or cached_d7[q, ref] > 0:
                        raise ValueError("Invalid D7 pair cache")
                    if tensors:
                        direct = -float(np.sqrt(np.mean((tensors[q][1] - tensors[ref][1])**2)))
                        identity_errors["midpoint_direct_rms"] = max(identity_errors["midpoint_direct_rms"], abs(f2 - direct))
                    identity_errors["energy_penalty"] = max(identity_errors["energy_penalty"], abs(f1*f1 - f2*f2 - penalty))
                    identity_errors["energy_from_parts"] = max(identity_errors["energy_from_parts"],
                                                             abs(f1*f1 - np.mean(v + (lm + lp)/2)))
                    identity_errors["invariant_V"] = max(identity_errors["invariant_V"], float(row["V_invariance_error"]))
                    checks[pair_key] = {"D7": cached_d7[q, ref], "F1": f1, "F2": f2, "anchor_penalty": penalty}
                for method in METHODS:
                    values[method].append(checks[pair_key][method])
            for method in METHODS:
                scores[cohort][method].append(scored_row(d1, values[method]))
    if max(value for value in identity_errors.values() if value is not None) > ATOL:
        raise ValueError(f"Fusion identity failed: {identity_errors}")
    scored_at = perf_counter()

    output.mkdir(parents=True, exist_ok=True)
    if not reuse:
        write_json(cache_file, {"fingerprint": fingerprint, "pairs": [{"query": q, "reference": r, "score": s}
                                                                   for (q, r), s in cached_d7.items()]})
    metrics, curves, roc, rows, dominance = [], [], [], [], []
    for cohort, methods in scores.items():
        for method, trials in methods.items():
            if method in BASELINES:
                summary = source_metrics[method, cohort].copy()
            else:
                result, curve, roc_points, dom = evaluate(trials)
                summary = {"method": method, "cohort": cohort, **result}
                curves.extend({"method": method, "cohort": cohort, **r} for r in curve)
                roc.extend({"method": method, "cohort": cohort, **r} for r in roc_points)
                dominance.extend({"method": method, "cohort": cohort, **r} for r in dom)
            summary["known_wrong_top1"] = sum(r["enrolled"] and r["candidate"] is not None and not r["correct"] for r in trials)
            summary["ccr_raw_balanced_at_published_points"] = {
                cap: frozen_ccr_macro(trials, point) for cap, point in summary["ccr_at_fpir"].items() if point}
            metrics.append(summary)
            if method in METHODS:
                rows.extend({"method": method, "cohort": cohort, **r} for r in trials)
    paired, diagnostics = complementarity(scores)
    write_json(output / "manifest.json", {"status": "RESEARCH_ONLY", "source_hashes": audit_meta["artifact_sha256"],
               "anchor_components_sha256": components_hash, "D7_pair_cache_sha256": digest(cache_file),
               "archive_verified": len(fit), "raw_verified": len(uids), "episodes": len(episodes),
               "D7_from_cache": reuse, "D3_fallback_trials": sum(expected[k]["P30_fallback_reason"] is not None for k in uids)})
    write_json(output / "identity_check.json", {"pair_rows": len(checks), "tolerance": ATOL, "errors": identity_errors})
    write_json(output / "open_set_metrics.json", metrics)
    write_json(output / "diagnostics.json", diagnostics)
    write_json(output / "timing.json", {"verify_s": inputs_hashed-started, "D7_extraction_s": front_done-inputs_hashed,
               "assemble_scores_s": scored_at-front_done, "offline_total_s": perf_counter()-started})
    write_csv(output / "gallery_scores.csv", rows)
    write_csv(output / "paired_complementarity.csv", paired)
    write_csv(output / "pair_components.csv", [{"cohort": c, "query": q, "reference": r, **value}
                                                for (c, q, r), value in checks.items()])
    write_csv(output / "open_set_curves.csv", curves)
    write_csv(output / "gallery_roc.csv", roc)
    if dominance:
        write_csv(output / "dominance_audit.csv", dominance)
    print(f"Reused six controls, evaluated D7 (cached={reuse}), F1 and F2 on {len(episodes)} frozen episodes.")


def main():
    app = argparse.ArgumentParser(description=__doc__)
    app.add_argument("--data", type=Path, default=Path("data"))
    app.add_argument("--source", type=Path, default=ROOT)
    app.add_argument("--anchor-audit", type=Path, default=ANCHOR_AUDIT)
    app.add_argument("--output", type=Path, default=ROOT_OUT)
    args = app.parse_args()
    run(args.data, args.source, args.anchor_audit, args.output)


if __name__ == "__main__":
    main()
