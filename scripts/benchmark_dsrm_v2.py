"""Rebuild the research verifier and replay the project's frozen 3 x 1 episodes."""
import argparse
from collections import Counter, defaultdict
import hashlib
import json
import math
from pathlib import Path
import statistics

from BAN_GIAO_ROBONOSE_DSRM.dsrm import Matcher, SLOTS, load_trial, negative_rms
from BAN_GIAO_ROBONOSE_DSRM.dsrm.v2 import (
    baseline_change, compare, fit_cholesky, prepare, previous_blanks, research_decision, whiten,
)


ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "runtime/ensemble/one_shot_open_set/dsrm"
OUTPUT = SOURCE.parent / "dsrm_v2"


def read_json(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def find_trials(expected, data):
    paths = {}
    for path in data.rglob("metadata.json"):
        uid = read_json(path).get("trial_id")
        if uid in expected:
            digest = hashlib.sha256((path.parent / "raw.csv").read_bytes()).hexdigest()
            if digest == expected[uid]:
                paths[uid] = path.parent
    if paths.keys() != expected.keys():
        raise ValueError(f"Missing trials or different raw hashes: {expected.keys() - paths.keys()}")
    return paths



def thresholds(rows):
    outside = sorted((r["score"] for r in rows if not r["enrolled"]), reverse=True)
    if not outside:
        raise ValueError("Need outside-gallery development examples")
    return {str(cap): math.nextafter(outside[cap * len(outside) // 100], math.inf)
            for cap in (0, 5, 10)}


def counts(accepted):
    return {"correct": sum(r["correct"] for r in accepted),
            "wrong_name": sum(r["enrolled"] and not r["correct"] for r in accepted),
            "false_accept": sum(not r["enrolled"] for r in accepted),
            "correct_queries": sorted({r["query"] for r in accepted if r["correct"]})}


def summarize(rows, cuts):
    known = [r for r in rows if r["enrolled"]]
    outside = [r["score"] for r in rows if not r["enrolled"]]
    hits = [r["score"] for r in known if r["correct"]]
    area = sum((s > u) + 0.5 * (s == u) for s in hits for u in outside)
    summary = {
        "known": len(known), "outside": len(outside), "top1": len(hits),
        "oscr": area / (len(known) * len(outside)),
        "known_raw": len({r["query"] for r in known}),
        "retrospective_first_correct": counts([r for r in rows if r["score"] >= max(hits)]) if hits else None,
        "frozen": {cap: counts([r for r in rows if r["score"] >= cut]) for cap, cut in cuts.items()},
    }
    calls = [research_decision(r, r["score"], cuts) for r in rows]
    accepted = [r for r, call in zip(rows, calls) if call.startswith("KNOWN_")]
    summary["policy"] = counts(accepted)
    for status in ("UNKNOWN", "UNCERTAIN"):
        subset = [r for r, call in zip(rows, calls) if call == status]
        summary["policy"][status] = {"known": sum(r["enrolled"] for r in subset),
                                      "outside": sum(not r["enrolled"] for r in subset)}
    return summary


def evaluate(groups):
    cuts = thresholds(groups["development"])
    return {"thresholds": cuts, "groups": {k: summarize(v, cuts) for k, v in groups.items()}}


def collect(records, samples, matcher, replay=True):
    methods = defaultdict(lambda: defaultdict(list))
    error = 0.0
    for group, rows in records.items():
        for row in rows:
            query = samples[row["query"]]
            refs = dict(zip(SLOTS, (samples[uid] for uid in row["refs"]), strict=True))
            result = compare(query, refs)
            if replay:
                for entry in result["ranking"]:
                    old = row["scores"][SLOTS.index(entry["slot"])]
                    error = max(error, abs(old - entry["rms"]))
                winner = result["candidate"]
                if (error > 1e-10 or winner is None
                        or row["labels"][SLOTS.index(winner)] != row["candidate"]):
                    raise ValueError("D3 replay mismatch")

            def save(method, scored, value):
                slot = scored["candidate"]
                name = row["labels"][SLOTS.index(slot)] if slot else None
                methods[method][group].append({
                    "query": query.trial.uuid, "episode": row["episode_id"], "score": value,
                    "candidate": slot, "refs": row["refs"],
                    "correct": row["enrolled"] and name == row["true"],
                    "enrolled": row["enrolled"], "reasons": scored.get("reasons", []),
                })
            for metric in ("rms", "mahalanobis", "combined"):
                save(metric, result, result[metric])
            if replay:
                for name in ("D1", "F2"):
                    rank = matcher.rank(query.trial, {s: r.trial for s, r in refs.items()}, name)
                    save(name, rank, rank["maximum"])
    return methods, error


def sensitivity(records, samples, changes, sessions):
    outcomes = []
    for omitted in sorted(set(sessions.values())):
        factor, _ = fit_cholesky([v for uid, v in changes.items() if sessions[uid] != omitted])
        signals = {uid: whiten(s.response, factor) for uid, s in samples.items()}
        verification = defaultdict(list)
        for group, rows in records.items():
            for row in rows:
                winner = row["labels"].index(row["candidate"])
                ref = row["refs"][winner]
                score = negative_rms(signals[row["query"]], signals[ref])
                verification[group].append(dict(row, score=score, reasons=[]))
        outcomes.append(evaluate(verification)["groups"]["cross_session"])
    scores = [r["oscr"] for r in outcomes]
    return {"sessions": len(scores), "oscr_range": [min(scores), max(scores)],
            "correct_histogram": {cap: Counter(r["frozen"][cap]["correct"] for r in outcomes)
                                  for cap in ("0", "5", "10")}}


def pilot_records(path, data, split):
    check = read_json(path)
    if check["status"] != "COLLECTION_VALIDATED" or check["split"] != split:
        raise ValueError("Expected validated " + split + " pilot")
    gallery = check["gallery"]
    if len(gallery) != 3 or len({r["uuid"] for r in gallery.values()}) != 3:
        raise ValueError("Expected three pilot references")
    for row in check["slots"]:
        if row["role"] == "reference":
            ref = gallery[row["participant"]]
            if ref["uuid"] != row["uuid"] or ref["raw_sha256"] != row["raw_sha256"]:
                raise ValueError("Reference differs from pilot gallery")
    expected = {r["uuid"]: r["raw_sha256"] for r in check["slots"] if r["role"] != "blank"}
    trials = {uid: load_trial(folder) for uid, folder in find_trials(expected, data).items()}
    blanks = previous_blanks(path, data, trials.values())
    records = []
    for row in check["slots"]:
        if row["role"] in ("known", "unknown"):
            if row["gallery"] != gallery or (row["participant"] in gallery) != (row["role"] == "known"):
                raise ValueError("Pilot label or gallery mismatch")
            records.append({"query": row["uuid"], "day": row["day"],
                            "episode_id": row["slot"], "labels": list(gallery),
                            "refs": [r["uuid"] for r in gallery.values()], "true": row["participant"],
                            "enrolled": row["role"] == "known"})
    return trials, blanks, records


def pilot(dev, holdout, data, matcher, factor, forbidden):
    groups, prepared, corrected = {}, {}, {}
    participants, sessions = set(), set()
    for split, path in (("development", dev), ("holdout", holdout)):
        trials, blanks, rows = pilot_records(path, data, split)
        people = {row["true"] for row in rows} | set(rows[0]["labels"])
        current_sessions = {t.session for t in trials.values()}
        if participants & people or sessions & current_sessions:
            raise ValueError("Pilot splits share a participant code or session")
        participants.update(people)
        sessions.update(current_sessions)
        if split == "development":
            groups[split] = rows
        else:
            for day in (1, 2):
                groups[f"holdout_day_{day}"] = [row for row in rows if row["day"] == day]
        hashes = {t.raw_sha256 for t in [*trials.values(), *blanks.values()]}
        if forbidden & hashes:
            raise ValueError("Reused archive, development or evaluation raw")
        forbidden.update(hashes)
        for uid, trial in trials.items():
            if uid in prepared:
                raise ValueError("Reused trial UUID")
            prepared[uid] = prepare(trial, matcher.scale, factor)
            corrected[uid] = prepare(trial, matcher.scale, factor, blanks[uid])
    output = {}
    for label, samples in (("uncorrected", prepared), ("blank", corrected)):
        methods, _ = collect(groups, samples, matcher, replay=False)
        output[label] = {method: evaluate(rows) for method, rows in methods.items()}
    return output


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data", type=Path, default=ROOT / "data")
    parser.add_argument("--pilot-dev", type=Path)
    parser.add_argument("--pilot-holdout", type=Path)
    args = parser.parse_args()
    if bool(args.pilot_dev) != bool(args.pilot_holdout):
        parser.error("Both pilot checks are required")
    expected_hashes = read_json(SOURCE.parent / "dsrm_anchor_audit/manifest.json")["artifact_sha256"]
    for name in ("manifest.json", "pair_traces.json"):
        if hashlib.sha256((SOURCE / name).read_bytes()).hexdigest() != expected_hashes[name]:
            raise ValueError("Frozen input changed: " + name)
    manifest = read_json(SOURCE / "manifest.json")
    traces = read_json(SOURCE / "pair_traces.json")
    records = {t["cohort"]: t["queries"] for t in traces if t["method"] == "D3"}
    splits = {k: {uid for r in rows for uid in [r["query"], *r["refs"]]} for k, rows in records.items()}
    evaluation = set.union(*splits.values())
    archive = {r["id"]: r["raw"] for r in manifest["archive_fit"]}
    if (evaluation.intersection(archive) or splits["development"] &
            (splits["demo_huy_retrospective"] | splits["cross_session"])):
        raise ValueError("Reuse across splits")
    expected = {r["uuid"]: r["raw_sha256"] for r in manifest["quality"] if r["uuid"] in evaluation}
    paths = find_trials({**archive, **expected}, args.data)
    trials = {uid: load_trial(folder) for uid, folder in paths.items()}
    if len({t.raw_sha256 for t in trials.values()}) != len(trials):
        raise ValueError("Repeated raw input")
    matcher = Matcher()
    changes = {uid: baseline_change(trials[uid], matcher.scale) for uid in archive}
    sessions = {r["id"]: r["session"] for r in manifest["archive_fit"]}
    factor, shrink = fit_cholesky(list(changes.values()))
    samples = {uid: prepare(trials[uid], matcher.scale, factor) for uid in evaluation}
    methods, error = collect(records, samples, matcher)
    results = {name: evaluate(groups) for name, groups in methods.items()}
    model = {"schema": "dsrm.v2.research.1", "scale": matcher.scale,
             "archive_count": len(archive), "source_manifest_sha256": expected_hashes["manifest.json"],
             "shrinkage": shrink, "factor": factor,
             "thresholds": {name: results[name]["thresholds"] for name in ("mahalanobis", "combined")}}
    fits = defaultdict(list)
    for sample in samples.values():
        for detail in sample.qc["kinetics"]:
            if detail["fit_fraction"] is not None:
                fits[detail["channel"]].append(detail["fit_fraction"])
    summary = {"status": "RESEARCH_ONLY", "archive": len(archive), "evaluation": len(samples),
               "median_fit_fraction": {key: statistics.median(values) for key, values in fits.items()},
               "weak_trials": sum(s.qc["weak"] for s in samples.values()),
               "fallback_trials": sum(bool(s.qc["pre30_fallback"]) for s in samples.values()),
               "max_d3_error": error, "metrics": results,
               "sensitivity": sensitivity(records, samples, changes, sessions),
               "pilot": "NEEDS_VALIDATED_BLANKS"}
    if args.pilot_dev:
        summary["pilot"] = pilot(args.pilot_dev, args.pilot_holdout, args.data, matcher, factor,
                                 {t.raw_sha256 for t in trials.values()})
    OUTPUT.mkdir(parents=True, exist_ok=True)
    for name, obj in (("v2.json", model), ("metrics.json", summary), ("scores.json", methods)):
        payload = json.dumps(obj, indent=2, allow_nan=False) + "\n"
        temp = OUTPUT / (name + ".tmp")
        temp.write_text(payload, encoding="utf-8")
        temp.replace(OUTPUT / name)
    print(OUTPUT / "metrics.json")


if __name__ == "__main__":
    main()
