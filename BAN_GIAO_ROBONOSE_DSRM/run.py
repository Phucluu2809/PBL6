"""Run the bundled demo or score one raw query against three enrolled trials."""

import argparse
import csv
import json
import math
from pathlib import Path
import sys

from dsrm import METHODS, SLOTS, Matcher, load_trial
from dsrm.session_match import SessionMatcher


DEMO = Path(__file__).resolve().parent / "demo"


def demo(matcher, methods=METHODS):
    refs = {slot: load_trial(DEMO / slot) for slot in SLOTS}
    with (DEMO / "expected_scores.csv").open(encoding="utf-8", newline="") as handle:
        expected = [row for row in csv.DictReader(handle) if row["method"] in methods]
    by_method = {method: {"top1_correct": 0, "known": 0, "outside": 0} for method in methods}
    checks = 0
    max_error = 0.0
    for folder in dict.fromkeys(row["trial"] for row in expected):
        trial = load_trial(DEMO / folder)
        for row in (row for row in expected if row["trial"] == folder):
            method = row["method"]
            result = matcher.rank(trial, refs, method)
            actual = {entry["slot"]: entry["score"] for entry in result["ranking"]}
            for slot in SLOTS:
                error = abs(actual[slot] - float(row[slot]))
                max_error = max(error, max_error)
                if not math.isfinite(error) or error > 1e-10:
                    raise ValueError(f"Demo score mismatch: {folder}/{method}/{slot}")
                checks += 1
            if (result["candidate"] or "") != row["candidate"]:
                raise ValueError(f"Demo candidate mismatch: {folder}/{method}")
            truth = row["truth"]
            summary = by_method[method]
            summary["known" if truth else "outside"] += 1
            if truth and result["candidate"] == truth:
                summary["top1_correct"] += 1
    if checks != 33 * len(methods):
        raise ValueError("Incomplete demo fixture")
    return {"status": "DEMO_PASS", "pair_score_checks": checks, "max_abs_error": max_error,
            "methods": by_method, "decision_mode": "RESEARCH_ONLY_UNCALIBRATED"}


def session_demo():
    """The two earlier outsider sessions alternate roles. Known queries are reused."""
    refs = {slot: load_trial(DEMO / slot) for slot in SLOTS}
    with (DEMO / "expected_scores.csv").open(encoding="utf-8", newline="") as handle:
        truth = {r["trial"]: r["truth"] for r in csv.DictReader(handle) if r["method"] == "F2"}
    samples = {key: load_trial(DEMO / key) for key in truth}
    first = ["query_05", "query_06", "query_07"]
    second = ["query_08", "query_09", "query_10", "query_11"]
    output = {"status": "RETROSPECTIVE_LOCAL_REPLAY"}
    for name, controls in (("earlier_calibration", first), ("reverse", second)):
        matcher = SessionMatcher(refs, [samples[key] for key in controls])
        rows = []
        for key, sample in samples.items():
            if key in controls:
                continue
            result = matcher.match(sample)
            rows.append({"trial": key, "truth": truth[key] or "UNKNOWN",
                         "candidate": result["candidate"], "call": result["research_decision"],
                         "before_window_check": result["before_window_check"],
                         "agreement_count": result["agreement_count"],
                         "support": result["support"], "reasons": result["reasons"]})
        known = [r for r in rows if r["truth"] != "UNKNOWN"]
        outside = [r for r in rows if r["truth"] == "UNKNOWN"]
        output[name] = {
            "calibration": controls, "limits": matcher.limits,
            "known": len(known), "top1": sum(r["candidate"] == r["truth"] for r in known),
            "correct": sum(r["call"] == "KNOWN_" + r["truth"] for r in known),
            "wrong_name": sum(r["call"].startswith("KNOWN_") and r["call"] != "KNOWN_" + r["truth"]
                              for r in known),
            "known_uncertain": sum(r["call"] == "UNCERTAIN" for r in known),
            "outside": len(outside), "outside_rejected": sum(r["call"] == "UNKNOWN" for r in outside),
            "false_accept": sum(r["call"].startswith("KNOWN_") for r in outside),
            "outside_uncertain": sum(r["call"] == "UNCERTAIN" for r in outside),
            "rows": rows,
        }
    return output


def main():
    app = argparse.ArgumentParser(description=__doc__)
    commands = app.add_subparsers(dest="command")
    replay = commands.add_parser("demo", help="replay the bundled recorded trials")
    commands.add_parser("demo-session", help="replay the two outsider sessions separately")
    replay.add_argument("--method", choices=("all", *METHODS), default="all")
    match = commands.add_parser("match", help="rank three reference folders for one query")
    match.add_argument("--query", required=True, type=Path)
    for slot in SLOTS:
        match.add_argument(f"--{slot.lower()}", required=True, type=Path)
    match.add_argument("--method", choices=("all", *METHODS), default="all")
    verify = commands.add_parser("match-v2", help="experimental D3 ranking and covariance verification")
    local = commands.add_parser("match-session", help="F2 ranking with local D1 and Mahalanobis checks")
    for key in ("query", "a", "b", "c"):
        verify.add_argument("--" + key, required=True, type=Path)
        local.add_argument("--" + key, required=True, type=Path)
    local.add_argument("--outside", type=Path, nargs="+", default=[],
                       help="separate trials from people outside the registered gallery")
    verify.add_argument("--kinetic", action="store_true", help="include the fitted response distance")
    verify.add_argument("--pilot-check", type=Path, help="validated pilot check for blank subtraction")
    verify.add_argument("--data", type=Path, help="root of pilot trials")
    args = app.parse_args()
    selected = getattr(args, "method", "all")
    methods = METHODS if selected == "all" else (selected,)
    try:
        matcher = Matcher()
        if args.command == "demo-session":
            result = session_demo()
        elif args.command == "match-session":
            refs = {slot: load_trial(getattr(args, slot.lower())) for slot in SLOTS}
            local_matcher = SessionMatcher(refs, [load_trial(path) for path in args.outside])
            result = local_matcher.match(load_trial(args.query))
        elif args.command == "match-v2":
            from dsrm.v2 import match_v2
            refs = {slot: getattr(args, slot.lower()) for slot in SLOTS}
            result = match_v2(args.query, refs, kinetic=args.kinetic,
                              pilot_check=args.pilot_check, data=args.data)
        elif args.command == "match":
            refs = {slot: getattr(args, slot.lower()) for slot in SLOTS}
            result = matcher.match(args.query, refs, methods)
        else:
            result = demo(matcher, methods)
    except (OSError, ValueError, OverflowError, csv.Error, KeyError, TypeError) as error:
        print(f"DSRM: {error}", file=sys.stderr)
        return 2
    print(json.dumps(result, indent=2, allow_nan=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
