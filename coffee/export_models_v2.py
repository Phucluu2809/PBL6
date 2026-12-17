"""Refresh the portable V2 bundle without touching the V1 bundle."""

import hashlib
import json
from pathlib import Path
from shutil import copyfile


COFFEE = Path(__file__).resolve().parent
ROOT = COFFEE.parent
BUNDLE = COFFEE / "models_v2"
SOURCES = (
    "coffee/__init__.py", "coffee/features.py", "coffee/predict.py", "coffee/predict_v2.py",
    "coffee/fixed_model_v2.json", "robonose_s3/__init__.py", "robonose_s3/config.py",
    "robonose_s3/schema.py", "robonose_s3/coffee_detection/__init__.py",
)


def main():
    for name in SOURCES:
        if not (ROOT / name).is_file():
            raise FileNotFoundError(name)
    for name in SOURCES:
        target = BUNDLE / "_engine" / name
        target.parent.mkdir(parents=True, exist_ok=True)
        copyfile(ROOT / name, target)
    hashes = {name: hashlib.sha256((BUNDLE / name).read_bytes()).hexdigest()
              for name in ("README.md", "predict.py", *(f"_engine/{source}" for source in SOURCES))}
    (BUNDLE / "SHA256SUMS.json").write_text(json.dumps(hashes, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
