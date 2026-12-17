"""Refresh the standalone V5 bundle and its checksums."""

import hashlib
import json
from shutil import copyfile

from .export_models_v2 import ROOT, SOURCES


def main():
    target = ROOT / "coffee/models_v5"
    sources = {name: ROOT / name for name in SOURCES if name != "coffee/fixed_model_v2.json"}
    for name in ("coffee/predict_v5.py", "coffee/fixed_model_v5.json"):
        sources[name] = ROOT / name
    sources["verify.py"] = ROOT / "coffee/models_v4/verify.py"
    for name, source in sources.items():
        dest = target / name
        dest.parent.mkdir(parents=True, exist_ok=True)
        copyfile(source, dest)
    hashes = {name: hashlib.sha256((target / name).read_bytes()).hexdigest() for name in (*sources, "README.md")}
    (target / "SHA256SUMS.json").write_text(json.dumps(hashes, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
