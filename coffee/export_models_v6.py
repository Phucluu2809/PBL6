"""Refresh the standard-library-only V6 handover folder."""

import hashlib
import json
from shutil import copyfile

from .export_models_v2 import ROOT, SOURCES


def main():
    target = ROOT / "coffee/models_v6"
    names = [name for name in SOURCES if name not in {"coffee/fixed_model_v2.json"}]
    names.extend(("coffee/predict_v5.py", "coffee/features_v6.py", "coffee/predict_v6.py",
                  "coffee/experiments/v6/fixed_model_v6.json"))
    sources = {name: ROOT / name for name in names}
    sources["verify.py"] = ROOT / "coffee/models_v4/verify.py"
    for name, source in sources.items():
        destination = target / name
        destination.parent.mkdir(parents=True, exist_ok=True)
        copyfile(source, destination)
    hashes = {name: hashlib.sha256((target / name).read_bytes()).hexdigest()
              for name in (*sources, "README.md")}
    (target / "SHA256SUMS.json").write_text(json.dumps(hashes, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
