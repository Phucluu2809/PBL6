"""Score V4 against explicitly labeled trials outside its development manifest."""

import argparse
import csv
import hashlib
import json
from pathlib import Path

from .predict import read_trial
from .predict_v4 import ARTIFACT, predict_file


EXCLUSIONS = Path(__file__).with_name("v4_development_ids.json")
OUTCOMES = {(True, True): "tp", (True, False): "fn", (False, True): "fp", (False, False): "tn"}


def sha256(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def evaluate(labels_path, *, binary=False):
    labels_path = Path(labels_path)
    known = json.loads(EXCLUSIONS.read_text(encoding="utf-8"))
    model = json.loads(ARTIFACT.read_text(encoding="utf-8"))
    if known["manifest_sha256"] != model["manifest_sha256"]:
        raise ValueError("Development exclusions do not match this model")
    seen_ids, seen_hashes = set(known["trial_ids"]), set(known["raw_hashes"])
    with labels_path.open(encoding="utf-8-sig", newline="") as file:
        reader = csv.DictReader(file, strict=True)
        if not {"raw_path", "has_coffee"}.issubset(reader.fieldnames or ()):
            raise ValueError("Expected CSV columns raw_path,has_coffee")
        labels = list(reader)

    cases = []
    totals = {key: 0 for key in ("tp", "fp", "tn", "fn", "uncertain_positive", "uncertain_negative",
                                  "unavailable_positive", "unavailable_negative")}
    for number, row in enumerate(labels, 2):
        if row["has_coffee"] not in ("true", "false") or not row.get("raw_path"):
            raise ValueError(f"Label row {number} needs a path and true or false")
        expected = row["has_coffee"] == "true"
        path = labels_path.parent / row["raw_path"]
        file_hash = sha256(path)
        ids = {r.get("trial_id") for r in read_trial(path)}
        if len(ids) != 1 or not all(ids):
            raise ValueError(f"Label row {number} needs exactly one identifiable trial")
        trial_id = next(iter(ids))
        if file_hash in seen_hashes or trial_id in seen_ids:
            raise ValueError(f"Duplicate or development trial on label row {number}: {trial_id}")
        seen_hashes.add(file_hash)
        seen_ids.add(trial_id)
        result = predict_file(path, binary=binary)
        if result["status"] == "PREDICTED":
            bucket = OUTCOMES[expected, result["has_coffee"]]
        else:
            category = "positive" if expected else "negative"
            bucket = f"{result['status'].lower()}_{category}"
        totals[bucket] += 1
        cases.append({"trial_id": trial_id, "raw_sha256": file_hash, "expected_has_coffee": expected,
                      "bucket": bucket, "prediction": result})

    positives = sum(totals[k] for k in ("tp", "fn", "uncertain_positive", "unavailable_positive"))
    negatives = len(cases) - positives
    if not positives or not negatives:
        raise ValueError("Evaluation needs both confirmed positive and confirmed negative trials")
    decided = sum(totals[k] for k in ("tp", "tn", "fp", "fn"))
    return {"model": model["version"], "artifact_sha256": sha256(ARTIFACT), "binary": binary,
            "total": len(cases), "positives": positives, "negatives": negatives, **totals,
            "recall_all_positive": totals["tp"] / positives,
            "false_positive_rate_all_negative": totals["fp"] / negatives,
            "decision_coverage": decided / len(cases), "cases": cases}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("labels_csv", type=Path)
    parser.add_argument("--binary", action="store_true")
    args = parser.parse_args()
    try:
        result = evaluate(args.labels_csv, binary=args.binary)
    except (OSError, ValueError, csv.Error) as error:
        parser.exit(2, f"Evaluation rejected: {error}\n")
    print(json.dumps(result, indent=2, allow_nan=False))


if __name__ == "__main__":
    main()
