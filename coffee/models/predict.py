"""Run one or all bundled RoboNose coffee classifiers on one raw.csv."""

import argparse
import csv
from functools import partial
import hashlib
import json
from pathlib import Path
import sys


ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "_engine"))

def catalog():
    return json.loads((ROOT / "catalog.json").read_text(encoding="utf-8"))


def verify(package):
    mismatches = []
    for name, expected in package["sha256"].items():
        path = ROOT / name
        if not path.is_file() or hashlib.sha256(path.read_bytes()).hexdigest() != expected:
            mismatches.append(name)
    return mismatches


def classic(rows, artifact):
    from robonose_s3.coffee_detection import AVAILABLE_SIGNALS, SIGNALS, extract_features, predict_features

    saved = json.loads(artifact.read_text(encoding="utf-8"))
    keys = saved.get("signals", tuple(dict(SIGNALS)))
    signals = tuple((key, AVAILABLE_SIGNALS[key]) for key in keys)
    return {**predict_features(extract_features(rows, signals), saved), "signals": list(keys)}


def unavailable(error):
    return {"status": "UNAVAILABLE", "has_coffee": None, "reason": str(error)}


def run(path, ids, package):
    from coffee.predict import predict_file, read_trial
    from models_v3.coffee import predict_trial as predict_v3
    from models_v4.coffee import predict_trial as predict_v4
    from robonose_s3.coffee_detection.ml import MODEL_IDS, predict_trial as predict_ml
    from robonose_s3.schema import SCHEMA

    try:
        rows = read_trial(path)
        trial_ids = {row.get("trial_id") for row in rows}
        if len(trial_ids) != 1 or not all(trial_ids):
            raise ValueError("Cần raw.csv của đúng một lượt đo có trial_id.")
        if any(row.get("schema") != SCHEMA for row in rows):
            raise ValueError("Schema raw không tương thích.")
        trial_id = next(iter(trial_ids))
    except (OSError, ValueError, TypeError, KeyError, ArithmeticError, csv.Error) as error:
        return {name: unavailable(error) for name in ids}

    classifiers = {**{name: partial(predict_ml, model=name) for name in MODEL_IDS},
                   "smoothed_v3": predict_v3, "fusion_v4": predict_v4}
    results = {}
    for name in ids:
        artifact = ROOT / package["models"][name]["artifact"]
        try:
            if name == "fixed_m1":
                result = predict_file(path, artifact=artifact)
            elif name in classifiers:
                result = classifiers[name](rows)
            else:
                result = classic(rows, artifact)
        except (OSError, ValueError, TypeError, KeyError, ArithmeticError) as error:
            result = unavailable(error)
        results[name] = {"has_coffee": None, **result, "trial_id": trial_id}
    return results


def main():
    package = catalog()
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("raw_csv", type=Path, nargs="?")
    parser.add_argument("--model", choices=(*package["models"], "all"), default="fixed_m1")
    action = parser.add_mutually_exclusive_group()
    action.add_argument("--list", action="store_true", help="Show IDs and paths to model artifacts")
    action.add_argument("--verify", action="store_true", help="Verify SHA-256 of packaged files")
    args = parser.parse_args()
    if args.list:
        print(json.dumps(package["models"], indent=2))
        return 0
    if args.verify:
        mismatches = verify(package)
        print(json.dumps({"status": "MISMATCH" if mismatches else "VERIFIED",
                          "files": len(package["sha256"]), "mismatches": mismatches}))
        return 2 if mismatches else 0
    if args.raw_csv is None:
        parser.error("Provide raw.csv, --list, or --verify")
    ids = tuple(package["models"]) if args.model == "all" else (args.model,)
    results = run(args.raw_csv, ids, package)
    print(json.dumps(results if args.model == "all" else results[args.model], allow_nan=False))
    return 0 if all(item["status"] == "PREDICTED" for item in results.values()) else 2


if __name__ == "__main__":
    raise SystemExit(main())
