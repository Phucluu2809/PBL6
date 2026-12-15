"""Retry validation contract and local inventory of explicitly linked attempts."""

from collections import defaultdict
from math import isfinite
from pathlib import Path

from scripts.audit_cross_session_signal import OUTPUT, file_manifest
from scripts.benchmark_open_set_next import write_json


def confirm_retry(first, second, *, floor, threshold):
    required = ("uuid", "raw_hash", "attempt_id", "session", "candidate")
    if any(not t.get(k) for t in (first, second) for k in required):
        return None
    if any(first[k] != second[k] for k in ("attempt_id", "session", "candidate")):
        return None
    if first["uuid"] == second["uuid"] or first["raw_hash"] == second["raw_hash"]:
        return None
    if not (first.get("qc_ok") and second.get("qc_ok") and second.get("recovery_verified")):
        return None
    a, b = first.get("slack"), second.get("slack")
    end, start = first.get("ended_mono_s"), second.get("started_mono_s")
    if any(v is None or not isfinite(v) for v in (a, b, floor, threshold, end, start)) or start <= end:
        return None
    return first["candidate"] if min(a, b) >= floor and (a + b) / 2 >= threshold else None


def main():
    paths, attempt_ids, _ = file_manifest(Path("data").resolve(strict=True))
    groups = defaultdict(list)
    for uid in attempt_ids:
        _, m = paths[uid]
        groups[m.get("session_id"), m["attempt_id"]].append(uid)
    paired = sum(len(rows) >= 2 for rows in groups.values())
    status = "NO_EXPLICIT_LINKED_ATTEMPTS" if not paired else "NEEDS_VALIDATED_RECOVERY_AND_ATTEMPT_CALIBRATION"
    OUTPUT.mkdir(parents=True, exist_ok=True)
    write_json(OUTPUT / "multitrial_results.json", {"status": "UNAVAILABLE", "reason": status,
               "metadata_count": len(paths), "explicit_attempt_count": len(groups), "potential_pairs": paired,
               "results": None})
    print(f"Multi-trial unavailable: {status}.")


if __name__ == "__main__":
    main()
