"""Inventory recorded attempts and evaluate a scored two-trial manifest offline.

Use --attempts with a JSON array. Each attempt has split (calibration or test),
identity, enrolled, and first/second trial records carrying R1 status, candidate,
slack, UUID/raw hash, session/attempt IDs and timestamps. Slack is a signed
distance from the acceptance boundary, precomputed on a shared scale for the
primary and rescue paths. The second trial also
carries recovery_verified. Both records declare the same gallery_hash and
policy_id for the frozen scorer and slack definition used to produce their
evidence. This benchmark consumes scores and recovery flags supplied by the
caller.
"""

import argparse
from collections import defaultdict
from itertools import product
import json
from math import isfinite
from numbers import Real
from pathlib import Path

from scripts.audit_cross_session_signal import OUTPUT, file_manifest
from scripts.benchmark_open_set_next import write_json


def pair_slacks(first, second):
    required = ("uuid", "raw_hash", "attempt_id", "session", "candidate")
    if any(not t.get(k) for t in (first, second) for k in required):
        return None
    if any(first[k] != second[k] for k in ("attempt_id", "session", "candidate")):
        return None
    if first["uuid"] == second["uuid"] or first["raw_hash"] == second["raw_hash"]:
        return None
    if not all(flag is True for flag in (first.get("qc_ok"), second.get("qc_ok"), second.get("recovery_verified"))):
        return None
    a, b = first.get("slack"), second.get("slack")
    end, start = first.get("ended_mono_s"), second.get("started_mono_s")
    frozen = ("gallery_hash", "policy_id")
    if any(k in t for k in frozen for t in (first, second)) and any(
        not first.get(k) or first[k] != second.get(k) for k in frozen
    ):
        return None
    if any(isinstance(v, bool) or not isinstance(v, Real) or not isfinite(v) for v in (a, b, end, start)) or start <= end:
        return None
    return a, b


def confirm_retry(first, second, *, floor, threshold):
    scores = pair_slacks(first, second)
    if scores is None or any(v is None or not isfinite(v) for v in (floor, threshold)):
        return None
    a, b = scores
    return first["candidate"] if min(a, b) >= floor and (a + b) / 2 >= threshold else None


def validate_manifest(attempts):
    if not isinstance(attempts, list) or not attempts:
        raise ValueError("Expected a nonempty JSON array of labeled attempts.")
    seen = {key: set() for key in ("uuid", "raw_hash", "attempt_id")}
    development_sessions, test_sessions = set(), set()
    development_people, test_unknowns = set(), set()
    enrollment = {}
    frozen = set()
    for a in attempts:
        first, second = a["first"], a["second"]
        if a["split"] not in {"calibration", "test"} or type(a["enrolled"]) is not bool or not a["identity"]:
            raise ValueError("Invalid attempt split or truth label.")
        if enrollment.setdefault(a["identity"], a["enrolled"]) != a["enrolled"]:
            raise ValueError("Enrollment labels must agree for the same identity and frozen gallery.")
        if not first.get("attempt_id") or first["attempt_id"] != second.get("attempt_id"):
            raise ValueError("Each pair must share a recorded attempt_id.")
        if first["attempt_id"] in seen["attempt_id"]:
            raise ValueError("An attempt cannot appear twice.")
        seen["attempt_id"].add(first["attempt_id"])
        for t in (first, second):
            if any(not t.get(k) for k in ("session", "gallery_hash", "policy_id")):
                raise ValueError("Each trial requires its recorded session and frozen gallery/scorer provenance.")
            frozen.add((t["gallery_hash"], t["policy_id"]))
            for key in ("uuid", "raw_hash"):
                if not t.get(key) or t[key] in seen[key]:
                    raise ValueError(f"Missing or repeated trial {key}.")
                seen[key].add(t[key])
            (development_sessions if a["split"] == "calibration" else test_sessions).add(t["session"])
        if a["split"] == "calibration":
            development_people.add(a["identity"])
        elif not a["enrolled"]:
            test_unknowns.add(a["identity"])
    if development_sessions & test_sessions or development_people & test_unknowns:
        raise ValueError("Calibration and test must have disjoint sessions and unseen test-unknown identities.")
    if len(frozen) != 1:
        raise ValueError("Evaluate each frozen gallery and scorer combination separately.")


def decision(attempt, method, bounds=None):
    first, second = attempt["first"], attempt["second"]
    first_name = first.get("candidate") if first.get("qc_ok") is True and first.get("status") == "KNOWN" else None
    if method == "M0" or (method == "M2" and first_name is not None):
        return first_name, False
    if method == "M1":
        if first_name and second.get("status") == "KNOWN" and pair_slacks(first, second) is not None:
            return first_name, True
        return None, bool(first_name)
    eligible = first.get("status") == "UNCERTAIN" or (method == "M3" and first_name is not None)
    if bounds is None:
        return first_name, False
    if not eligible:
        return None, False
    return confirm_retry(first, second, floor=bounds[0], threshold=bounds[1]), True


def measure(attempts, method, bounds=None):
    counts = dict.fromkeys(("known", "unknown", "known_correct", "false_accept", "wrong_known", "retry", "no_name",
                            "invalid_pair", "rescued", "new_false_accept", "primary_false_accept_blocked"), 0)
    for a in attempts:
        name, retry = decision(a, method, bounds)
        base, _ = decision(a, "M0")
        known, truth = a["enrolled"], a["identity"]
        counts["known" if known else "unknown"] += 1
        counts["known_correct"] += known and name == truth
        counts["false_accept"] += not known and name is not None
        counts["wrong_known"] += known and name is not None and name != truth
        counts["retry"] += retry
        counts["no_name"] += name is None
        counts["invalid_pair"] += retry and pair_slacks(a["first"], a["second"]) is None
        counts["rescued"] += known and name == truth and base != truth
        counts["new_false_accept"] += not known and name is not None and base is None
        counts["primary_false_accept_blocked"] += not known and name is None and base is not None
    return {**counts, "tpir": counts["known_correct"] / counts["known"] if counts["known"] else None,
            "fpir": counts["false_accept"] / counts["unknown"] if counts["unknown"] else None}


def calibrate(attempts, method):
    base = measure(attempts, "M0")
    if not base["known"] or not base["unknown"]:
        return None
    scores = {True: [], False: []}
    for a in attempts:
        status = a["first"].get("status")
        if status == "UNCERTAIN" or (method == "M3" and status == "KNOWN"):
            pair = pair_slacks(a["first"], a["second"])
            if pair is not None:
                scores[a["enrolled"]].append((min(pair), sum(pair) / 2))
    if not scores[True] or not scores[False]:
        return None
    values = scores[True] + scores[False]
    best = None
    for floor, threshold in product(*(sorted(set(group)) for group in zip(*values))):
        metrics = measure(attempts, method, (floor, threshold))
        if (metrics["false_accept"] > base["false_accept"] or metrics["wrong_known"] > base["wrong_known"]
                or metrics["known_correct"] < base["known_correct"] or metrics["new_false_accept"]):
            continue
        if metrics["known_correct"] == base["known_correct"] and metrics["false_accept"] == base["false_accept"]:
            continue
        rank = (metrics["known_correct"], -metrics["false_accept"], -metrics["wrong_known"], floor, threshold)
        if best is None or rank > best[0]:
            best = rank, (floor, threshold)
    return best[1] if best else None


def evaluate_attempts(attempts):
    validate_manifest(attempts)
    training = [a for a in attempts if a["split"] == "calibration"]
    test = [a for a in attempts if a["split"] == "test"]
    if not training or not test:
        raise ValueError("Both calibration and independent test attempts are required.")
    output = {}
    for method in ("M0", "M1", "M2", "M3"):
        bounds = calibrate(training, method) if method in ("M2", "M3") else None
        output[method] = {"thresholds": bounds, "fallback_m0": method in ("M2", "M3") and bounds is None,
                          "calibration": measure(training, method, bounds), "test": measure(test, method, bounds)}
    return output


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--attempts", type=Path, help="JSON manifest of scored, explicitly linked attempts")
    args = parser.parse_args()
    OUTPUT.mkdir(parents=True, exist_ok=True)
    if args.attempts:
        results = evaluate_attempts(json.loads(args.attempts.read_text(encoding="utf-8-sig")))
        write_json(OUTPUT / "multitrial_attempt_evaluation.json", {"source": str(args.attempts), "results": results})
        print(json.dumps(results))
        return
    paths, attempt_ids, _ = file_manifest(Path("data").resolve(strict=True))
    groups = defaultdict(list)
    for uid in attempt_ids:
        _, m = paths[uid]
        groups[m.get("session_id"), m["attempt_id"]].append(uid)
    paired = sum(len(rows) >= 2 for rows in groups.values())
    status = "NO_EXPLICIT_LINKED_ATTEMPTS" if not paired else "NEEDS_VALIDATED_RECOVERY_AND_ATTEMPT_CALIBRATION"
    write_json(OUTPUT / "multitrial_results.json", {"status": "UNAVAILABLE", "reason": status,
               "metadata_count": len(paths), "explicit_attempt_count": len(groups), "potential_pairs": paired,
               "results": None})
    print(f"Multi-trial unavailable: {status}.")


if __name__ == "__main__":
    main()
