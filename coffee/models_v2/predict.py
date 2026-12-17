"""Single-sample CLI for the portable RoboNose coffee V2 bundle."""

import hashlib
import json
from pathlib import Path
import sys


ROOT = Path(__file__).resolve().parent


def main():
    if sys.argv[1:] == ["--verify"]:
        hashes = json.loads((ROOT / "SHA256SUMS.json").read_text(encoding="utf-8"))
        mismatches = [name for name, expected in hashes.items() if not (ROOT / name).is_file() or
                      hashlib.sha256((ROOT / name).read_bytes()).hexdigest() != expected]
        print(json.dumps({"status": "MISMATCH" if mismatches else "VERIFIED", "mismatches": mismatches}))
        return 2 if mismatches else 0
    sys.path.insert(0, str(ROOT / "_engine"))
    from coffee.predict_v2 import main as predict
    return predict()


if __name__ == "__main__":
    raise SystemExit(main())
