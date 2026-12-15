"""Replay December controls and evaluate two-threshold, same-candidate verification."""

from collections import Counter, defaultdict
from dataclasses import asdict, dataclass
from hashlib import sha256
from itertools import product
import json
from math import isfinite

import numpy as np

from models_v5.december import TEST_DAYS
from scripts.benchmark_open_set_next import (
    OUTPUT, RULES, add_rates, candidate_order, decide_row, gallery_scenarios, legacy_cutoffs, normalize,
    score_vector, setup, write_csv, write_json,
)
from scripts.benchmark_unknown_membership import grid, native_cases
from scripts.benchmark_unknown_membership_multirep import restrict_gallery
from scripts.benchmark_unknown_softmin import (
    TARGETS, SoftminEvidence, decision_records, end_to_end_cutoff, folds,
)


SCENARIOS = {"original": (None, None), "two_refs": (None, 2), "four_people_two_refs": (4, 2)}
VARIANTS = {"S4": "G0", "S5": "G1", "S6": "G1", "S7": "G2", "R1": "G1", "R2": "G3",
            "R3": "G4", "R4": "G2"}


@dataclass(frozen=True)
class Policy:
    low: float | None
    high: float | None

    def __post_init__(self):
        if self.low is not None and self.high is not None and self.low >= self.high:
            raise ValueError("L must be below H.")
        if any(v is not None and not isfinite(v) for v in (self.low, self.high)):
            raise ValueError("Use None to disable a route.")


@dataclass(frozen=True)
class Decision:
    status: str
    route: str
    reason: str
    name: str | None = None


def selective_verify(candidate, absolute, margin, gallery_max, confidence, anchor, policy, advanced,
                     *, qc_ok=True, gallery_available=True, compatible=True, ambiguous=False, allow_high=True):
    """Apply a frozen policy. The callback supplies a verdict for this candidate only."""
    if not qc_ok:
        return Decision("INVALID", "NONE", "failed_qc")
    if not gallery_available:
        return Decision("EMPTY_GALLERY", "NONE", "empty_gallery")
    if not compatible or policy is None or anchor is None:
        return Decision("UNCALIBRATED", "NONE", "missing_or_incompatible_artifact")
    if not candidate or ambiguous or any(v is None or not isfinite(v)
                                         for v in (absolute, margin, gallery_max, confidence)):
        return Decision("UNCERTAIN", "NONE", "invalid_or_ambiguous_evidence")
    if policy.low is not None and confidence < policy.low:
        if gallery_max >= anchor[0]:
            return Decision("UNCERTAIN", "LOW", "low_gate_with_gallery_support")
        return Decision("NO_MATCH", "LOW", "low_gate_without_gallery_support")
    min_pass = absolute >= anchor[0] and margin >= anchor[1]
    if allow_high and policy.high is not None and confidence >= policy.high and min_pass:
        return Decision("KNOWN", "HIGH", "minimum_verification_pass", candidate)
    if advanced():
        return Decision("KNOWN", "MIDDLE", "advanced_pass", candidate)
    return Decision("UNCERTAIN", "MIDDLE", "advanced_reject")


def evidence_tuple(row, scores, person):
    if person is None or len(scores) < 2 or not all(isfinite(v) for v in scores):
        return None
    i = row.people.index(person)
    return scores[i], scores[i] - max(v for j, v in enumerate(scores) if j != i), max(scores)


def raw_fixed(row, bundle):
    preset = bundle["preset"]
    pair = normalize(row.raw, preset["normalization"], bundle["fixed"]) @ preset["weights"]
    scores = tuple(float(max(pair[i] for i, name in enumerate(row.labels) if name == p)) for p in row.people)
    person = next(iter(row.candidates["fixed_bme"]), None)
    return evidence_tuple(row, scores, person), next(iter(candidate_order(pair, row.labels)), None)


def archive_fit(rows, target):
    """Calibration labels are used only to select operating points offline."""
    if {known for _, known, _ in rows} != {True, False}:
        return None
    usable = [(values[:2], known, correct) for values, known, correct in rows if values is not None]
    if not usable:
        return None
    values = np.array([v for v, _, _ in usable])
    correct = np.array([c for _, _, c in usable])
    unknown = np.array([not k for _, k, _ in usable])
    n_unknown = sum(not k for _, k, _ in rows)
    margins = [0., *(v for v in grid(values[:, 1]) if v > 0)]
    best = None
    for a, m in product(grid(values[:, 0]), margins):
        chosen = (values[:, 0] >= a) & (values[:, 1] >= m)
        fa = int(np.sum(chosen & unknown))
        if fa / n_unknown > target or np.any(chosen & ~unknown & ~correct):
            continue
        key = (int(np.sum(chosen & correct)), -fa, a, m)
        best = key if best is None or key > best else best
    if best is None:
        return None
    iqr = np.quantile(values, .75, axis=0) - np.quantile(values, .25, axis=0)
    return {"anchor": best[-2:], "scale": np.maximum(iqr, 1e-6).tolist(),
            "known": len(rows) - n_unknown, "unknown": n_unknown, "usable": len(usable),
            "fit_correct": best[0], "fit_false_accept": -best[1]}


def archive_genuine_floor(rows):
    """Fix a support floor from the archive, then leave error control to the routing fit."""
    usable = [(v[:2], known, correct) for v, known, correct in rows if v is not None]
    genuine = [v for v, _, correct in usable if correct]
    if not genuine or {known for _, known, _ in rows} != {True, False}:
        return None
    values = np.array([v for v, _, _ in usable])
    anchor = np.quantile(genuine, .25, axis=0)
    q25, q75 = np.quantile(values, [.25, .75], axis=0)
    passes_floor = np.all(values >= anchor, axis=1)
    return {"anchor": anchor.tolist(), "scale": np.maximum(q75 - q25, 1e-6).tolist(),
            "known": sum(known for _, known, _ in rows), "unknown": sum(not known for _, known, _ in rows),
            "usable": len(usable), "genuine_correct_proposals": len(genuine), "anchor_quantile": .25,
            "fit_correct": sum(bool(passed) and correct for passed, (_, _, correct) in zip(passes_floor, usable)),
            "fit_false_accept": sum(bool(passed) and not known for passed, (_, known, _) in zip(passes_floor, usable))}


def hybrid_values(raw, radius):
    return (raw[0], radius[1], raw[2]) if raw is not None and radius is not None else None


def membership_values(row, radius, scores, candidate):
    membership = evidence_tuple(row, tuple(scores.get(p, np.nan) for p in row.people), candidate)
    return hybrid_values(radius, membership)


def gate(row, variant, fit):
    values = row["radius"] if variant == "G2" else row["raw_fixed"]
    if variant == "G3":
        values = hybrid_values(values, row["radius"])
    elif variant == "G4":
        values = row["radius_and_membership_margin"]
    if values is None or fit is None:
        return values, None
    a, m, _ = values
    a0, m0 = fit["anchor"]
    sa, sm = fit["scale"]
    return values, a if variant == "G0" else min((a - a0) / sa, (m - m0) / sm)


def make_record(item, radius, soft, bundle, trial_by_id):
    row, scores, _ = item
    candidate = next(iter(row.candidates["fixed_bme"]), None)
    raw, pre_bme = raw_fixed(row, bundle)
    rad = evidence_tuple(row, row.scores["radius"], candidate)
    radius_state, radius_name = decide_row(row, "fixed_bme", RULES["radius"], radius)
    membership = scores["softmin_b3"].get(candidate)
    refs = [{"uuid": uid, "raw_hash": trial_by_id[uid].raw_hash,
             "session": trial_by_id[uid].session, "identity": name}
            for uid, name in zip(row.references, row.labels, strict=True)]
    assert all(ref["uuid"] != row.trial.id and ref["raw_hash"] != row.trial.raw_hash for ref in refs)
    assert any(r["identity"] == row.label for r in refs) == row.enrolled
    return {"uuid": row.trial.id, "raw_hash": row.trial.raw_hash, "session": row.trial.session,
            "enrolled": row.enrolled, "true": row.label, "candidate": candidate, "fixed_candidate": candidate,
            "pre_bme_candidate": pre_bme,
            "bme_reference": row.promotions["fixed_bme"], "bme_promoted": row.boosted["fixed_bme"],
            "gallery": refs, "gallery_hash": sha256(json.dumps(refs, sort_keys=True).encode()).hexdigest(),
            "raw_fixed": raw, "radius": rad, "radius_state": radius_state,
            "radius_and_membership_margin": membership_values(row, rad, scores["softmin_b3"], candidate),
            "radius_pass": radius_name is not None, "softmin": membership,
            "advanced_pass": radius_name is not None and soft is not None and membership is not None
            and membership >= soft}


def outcomes(rows, variant, fit, policy, *, radius_only=False, bme_consensus=False):
    for row in rows:
        values, confidence = gate(row, variant, fit)
        a, m, gallery_max = values or (None, None, None)
        anchor = fit["anchor"] if fit else None
        advanced = row["radius_pass"] if radius_only else row["advanced_pass"]
        allow_high = not bme_consensus or (row["bme_promoted"] and m is not None and m > 0.)
        verdict = selective_verify(row["candidate"], a, m, gallery_max, confidence, anchor, policy,
                                   lambda: advanced, gallery_available=bool(row["gallery"]), allow_high=allow_high)
        yield {**row, "confidence": confidence,
               "minimum_pass": bool(allow_high and values and fit and a >= anchor[0] and m >= anchor[1]),
               "advanced_called": verdict.route == "MIDDLE", **asdict(verdict)}


def metrics(rows):
    counts = Counter(dict.fromkeys(("known", "unknown", "known_correct", "unknown_false_accept",
                                   "known_wrong_accept", "high_rescue", "high_leak", "low_sacrifice",
                                   "advanced_calls", "no_name", "uncertain", "invalid", "uncalibrated",
                                   "empty_gallery", "no_match"), 0))
    for route in ("low", "middle", "high", "none", "control"):
        counts.update(dict.fromkeys((f"{route}_{k}" for k in
                     ("known", "unknown", "correct", "false_accept", "wrong", "no_name")), 0))
    for row in rows:
        known, named = row["enrolled"], row["name"] is not None
        correct = known and named and row["name"] == row["true"]
        fa = not known and named
        wrong = known and named and not correct
        route = row["route"].lower()
        population = "known" if known else "unknown"
        counts[population] += 1
        counts[f"{route}_{population}"] += 1
        for key, flag in (("known_correct", correct), ("known_wrong_accept", wrong), ("unknown_false_accept", fa),
                          (f"{route}_correct", correct), (f"{route}_wrong", wrong), (f"{route}_false_accept", fa),
                          ("advanced_calls", row.get("advanced_called", False)), ("no_name", not named),
                          (f"{route}_no_name", not named),
                          ("high_rescue", route == "high" and correct and not row["advanced_pass"]),
                          ("high_leak", route == "high" and (fa or wrong) and not row["advanced_pass"]),
                          ("low_sacrifice", route == "low" and known and row["candidate"] == row["true"]
                           and row["advanced_pass"])):
            counts[key] += flag
        if row["status"].lower() in ("uncertain", "invalid", "uncalibrated", "empty_gallery", "no_match"):
            counts[row["status"].lower()] += 1
    return counts


def rates(counts):
    n = counts["known"] + counts["unknown"]
    return {**add_rates(dict(counts)),
            "wrong_known_rate": counts["known_wrong_accept"] / counts["known"] if counts["known"] else None,
            "high_fpir": counts["high_false_accept"] / counts["high_unknown"] if counts["high_unknown"] else None,
            "advanced_call_rate": counts["advanced_calls"] / n if n else None}


def find_policy(rows, variant, fit, target, *, radius_only=False, bme_consensus=False):
    if fit is None or {r["enrolled"] for r in rows} != {True, False}:
        return None
    edges = grid(gate(r, variant, fit)[1] for r in rows)
    if not edges:
        return None
    highs = edges if variant == "G0" else sorted({0., *(h for h in edges if h >= 0)})
    best = None
    lows = [None] if bme_consensus else [None, *edges]
    for low, high in product(lows, [None, *highs]):
        if low is not None and high is not None and low >= high:
            continue
        policy = Policy(low, high)
        c = metrics(outcomes(rows, variant, fit, policy, radius_only=radius_only, bme_consensus=bme_consensus))
        if c["unknown_false_accept"] / c["unknown"] > target or c["high_false_accept"] or c["known_wrong_accept"]:
            continue
        key = (c["known_correct"], -c["unknown_false_accept"], -c["known_wrong_accept"],
               -(c["high_false_accept"] + c["high_wrong"]), float("inf") if high is None else high,
               -c["low_known"], -c["advanced_calls"], float("inf") if low is None else -low)
        if best is None or key > best[0]:
            best = key, policy
    # A policy that recognizes nobody on calibration is diagnostic only.
    return best[1] if best is not None and best[0][0] > 0 else None


def archive_evidence(bench, scenario, bundle, ev):
    inputs = bench.inputs
    holdout = {t.session for t in inputs.trials if t.day in TEST_DAYS}
    archive_days = {inputs.trials[i].day for i in inputs.train}
    assert archive_days.isdisjoint(TEST_DAYS)
    cases, _ = gallery_scenarios(inputs, native_cases(bench), archive_days, holdout)
    people, refs = SCENARIOS[scenario]
    evidence = {"raw": [], "radius": [], "hybrid": [], "membership_margin": []}
    for case, enrolled in cases:
        query = inputs.trials[case.query]
        if query.session in holdout:
            continue
        assert all(inputs.trials[j].day != query.day and inputs.trials[j].session != query.session
                   for j in case.gallery)
        case = restrict_gallery(inputs, case, enrolled, people_limit=people, references_per_person=refs)
        row, scores, _ = ev.item(case, enrolled)
        candidate = next(iter(row.candidates["fixed_bme"]), None)
        correct = enrolled and candidate == row.label
        raw = raw_fixed(row, bundle)[0]
        radius = evidence_tuple(row, row.scores["radius"], candidate)
        evidence["raw"].append((raw, enrolled, correct))
        evidence["radius"].append((radius, enrolled, correct))
        evidence["hybrid"].append((hybrid_values(raw, radius), enrolled, correct))
        evidence["membership_margin"].append(
            (membership_values(row, radius, scores["softmin_b3"], candidate), enrolled, correct))
    return evidence, sorted(archive_days)


def control(rows, items, method, capped):
    for row, (base, _, _) in zip(rows, items, strict=True):
        candidate, state, name = row["candidate"], "UNCERTAIN", None
        if method == "S0":
            name = candidate
        elif method == "S1":
            state = row["radius_state"]
            name = candidate if row["radius_pass"] else None
        elif method == "S2":
            state = "UNCERTAIN" if row["radius_pass"] else row["radius_state"]
            name = candidate if row["advanced_pass"] else None
        else:
            candidate = next(iter(base.candidates["v4"]), None)
            state, name = decide_row(base, "v4", RULES["capped"], capped)
        yield {**row, "candidate": candidate, "status": "KNOWN" if name else state, "name": name,
               "route": "CONTROL", "reason": "control_" + method, "advanced_called": method == "S2"}


def replay(rows, saved, thresholds):
    assert len(rows) == len(saved["queries"])
    assert thresholds == saved["verifier_thresholds"]
    prior = {(r["uuid"], r["enrolled"]): r for r in saved["queries"]}
    for row in rows:
        old = prior[row["uuid"], row["enrolled"]]
        assert (row["candidate"], row["name"] is not None) == (old["candidate"], old["state"] == "KNOWN")
        if saved["method"] == "softmin_b3":
            assert row["softmin"] == old["score"] and row["radius_pass"] == old["passed"]
    return len(rows)


def run(bench, prior):
    inputs = bench.inputs
    bundle = bench.bundles["fixed_bme"]
    trials = {t.id: t for t in inputs.trials}
    ev = SoftminEvidence(bench)
    saved = {(f["scenario"], f["day"], f["cohort"], f["target"], f["method"]): f for f in prior["folds"]}
    assert prior["parameters"]["base_sha256"] == bench.parameters["base_sha256"]
    assert prior["parameters"]["preset_sha256"] == bench.parameters["preset_sha256"]
    assert prior["parameters"]["archive_manifest"] == bench.parameters["archive_manifest"]
    assert prior["parameters"]["fixed_z"] == bench.parameters["fixed_z"]
    archive = {scenario: archive_evidence(bench, scenario, bundle, ev) for scenario in SCENARIOS}
    fits = {(scenario, target, kind): archive_fit(groups[kind], target)
            for scenario, (groups, _) in archive.items() for kind in ("raw", "radius")
            for target in TARGETS}
    floors = {(scenario, kind): archive_genuine_floor(rows)
              for scenario, (groups, _) in archive.items() for kind, rows in groups.items()}
    results, traces, prepared = [], [], []
    pooled = defaultdict(Counter)
    checked = 0

    def save(key, method, calibration, test, **config):
        scenario, day, target = key
        for cohort, rows in test.items():
            c = metrics(rows)
            pooled[scenario, target, cohort, method].update(c)
            label = {"scenario": scenario, "day": day, "target": target, "cohort": cohort, "method": method}
            results.append({**label, **config, "calibration": calibration, "metrics": rates(c)})
            traces.append({**label, "queries": [{k: v for k, v in r.items() if k != "gallery"} for r in rows]})

    for day, calibration, cohorts, excluded in folds(bench):
        for scenario, (people, refs) in SCENARIOS.items():
            def prepare(cases):
                return [ev.item(restrict_gallery(inputs, c, enrolled, people_limit=people,
                                                 references_per_person=refs), enrolled) for c, enrolled in cases]

            train, test = prepare(calibration), {c: prepare(cases) for c, cases in cohorts.items()}
            for target in TARGETS if scenario == "original" else (.25,):
                radius = legacy_cutoffs([r for r, *_ in train], "fixed_bme", "radius", target)
                capped = legacy_cutoffs([r for r, *_ in train], "v4", "capped", target)
                cal_scores = list(decision_records(train, "softmin_b3", radius))
                soft = end_to_end_cutoff(cal_scores, target) if radius is not None else None
                key = scenario, day, target
                assert soft == saved[scenario, day, "cross", target, "softmin_b3"]["membership_cutoff"]
                train_rows = [make_record(item, radius, soft, bundle, trials) for item in train]
                test_rows = {c: [make_record(item, radius, soft, bundle, trials) for item in items]
                             for c, items in test.items()}
                config = {"radius_cutoffs": radius, "softmin_cutoff": soft, "capped_cutoffs": capped}
                for method, old in (("S0", None), ("S1", "fixed_radius"), ("S2", "softmin_b3"), ("S3", "v4_capped")):
                    scored = {c: list(control(rows, test[c], method, capped)) for c, rows in test_rows.items()}
                    if old:
                        thresholds = capped if method == "S3" else radius
                        for c, rows in scored.items():
                            checked += replay(rows, saved[scenario, day, c, target, old],
                                              list(thresholds) if thresholds is not None else None)
                    cal = rates(metrics(control(train_rows, train, method, capped)))
                    save(key, method, cal, scored, **config)
                prepared.append((key, train_rows, test_rows, config, excluded))
        print(f"Replayed controls for {day}", flush=True)

    def evaluate(method):
        variant = VARIANTS[method]
        for key, train, test, config, _ in prepared:
            scenario, _, target = key
            floor_kind = {"R1": "raw", "R2": "hybrid", "R3": "membership_margin", "R4": "radius"}.get(method)
            if floor_kind is not None:
                fit = floors[scenario, floor_kind]
            else:
                fit = fits[scenario, target, "radius" if variant == "G2" else "raw"]
            radius_only = method == "S6"
            options = {"radius_only": radius_only, "bme_consensus": method == "R4"}
            policy = find_policy(train, variant, fit, target, **options)
            # Fall back to the calibrated always-advanced control for zero-benefit routing.
            available = config["radius_cutoffs"] is not None and (radius_only or config["softmin_cutoff"] is not None)
            fallback = False
            if policy is None and fit is not None and available:
                all_middle = metrics(outcomes(train, variant, fit, Policy(None, None), **options))
                if (all_middle["unknown"] and all_middle["known"] and not all_middle["known_wrong_accept"]
                        and all_middle["unknown_false_accept"] / all_middle["unknown"] <= target):
                    policy = Policy(None, None)
                    fallback = True
            if not available:
                policy = None
            cal = rates(metrics(outcomes(train, variant, fit, policy, **options)))
            scored = {c: list(outcomes(rows, variant, fit, policy, **options)) for c, rows in test.items()}
            high_eligible = [row for row in outcomes(train, variant, fit, policy, **options)
                             if row["minimum_pass"]]
            high_support = {"known_correct": sum(r["enrolled"] and r["candidate"] == r["true"] for r in high_eligible),
                            "known_wrong": sum(r["enrolled"] and r["candidate"] != r["true"] for r in high_eligible),
                            "unknown": sum(not r["enrolled"] for r in high_eligible),
                            "known_correct_advanced_reject": sum(r["enrolled"] and r["candidate"] == r["true"]
                                                                 and not r["advanced_pass"] for r in high_eligible)}
            routing = ({**asdict(policy), "low_enabled": policy.low is not None,
                        "high_enabled": policy.high is not None} if policy is not None else None)
            save(key, method, cal, scored, **config, gate=variant, fit=fit, routing=routing,
                 fallback=fallback, calibration_high_support=high_support)
        print(f"Evaluated {method} ({variant})", flush=True)

    for method in ("S4", "S5", "S6"):
        evaluate(method)
    g1 = pooled["original", .25, "cross", "S5"]
    g2_needed = g1["known_correct"] < 4 or g1["unknown_false_accept"] or g1["known_wrong_accept"]
    if g2_needed:
        evaluate("S7")
    for method in ("R1", "R2", "R3", "R4"):
        evaluate(method)
    summary = [{"scenario": s, "target": t, "cohort": c, "method": m, **rates(counts)}
               for (s, t, c, m), counts in pooled.items()]
    manifests = {}
    for key, train, test, _, excluded in prepared:
        scenario, day, target = key
        manifest = manifests.setdefault((scenario, day), {"scenario": scenario, "day": day, "excluded": excluded,
                    "calibration_galleries": [], "galleries": {}})
        if not manifest["calibration_galleries"]:
            manifest["calibration_galleries"] = [gallery_record(row) for row in train]
            manifest["galleries"] = {cohort: [gallery_record(row) for row in rows] for cohort, rows in test.items()}
    diagnostics = {"excluded_qc": inputs.excluded, "manifests": list(manifests.values()), "fold_tests": traces}
    return {"baseline_decisions_replayed": checked, "g2_evaluated": bool(g2_needed),
            "provenance": bench.parameters, "softmin_archive_scales": ev.base.scales,
            "archive_days": {scenario: days for scenario, (_, days) in archive.items()},
            "results": summary, "folds": results}, diagnostics


def gallery_record(row):
    return {k: row[k] for k in ("uuid", "raw_hash", "session", "enrolled", "true", "gallery_hash", "gallery")}


def main():
    output, bench = setup()
    prior = json.loads((OUTPUT / "softmin_results.json").read_text(encoding="utf8"))
    results, diagnostics = run(bench, prior)
    write_json(output / "selective_results.json", results)
    write_csv(output / "selective_results.csv", results["results"])
    write_json(output / "selective_diagnostics.json", diagnostics)
    print(f"Replayed {results['baseline_decisions_replayed']} decisions; wrote {len(results['folds'])} fold results.")


if __name__ == "__main__":
    main()
