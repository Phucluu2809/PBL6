"""Verify the portable V4 files against the included SHA-256 manifest."""

import hashlib
import json
from pathlib import Path


ROOT = Path(__file__).resolve().parent


def main():
    hashes = json.loads((ROOT / "SHA256SUMS.json").read_text(encoding="utf-8"))
    mismatches = [name for name, expected in hashes.items() if not (ROOT / name).is_file() or
                  hashlib.sha256((ROOT / name).read_bytes()).hexdigest() != expected]
    print(json.dumps({"status": "MISMATCH" if mismatches else "VERIFIED", "files": len(hashes),
                      "mismatches": mismatches}))
    return 2 if mismatches else 0


if __name__ == "__main__":
    raise SystemExit(main())
