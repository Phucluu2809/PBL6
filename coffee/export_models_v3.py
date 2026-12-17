"""Refresh a standalone V3 or V4 folder from the frozen inference sources."""

import argparse
import hashlib
import json
from shutil import copyfile

from .export_models_v2 import ROOT, SOURCES


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--version", type=int, choices=(3, 4), default=3)
    version = parser.parse_args().version
    target = ROOT / f"coffee/models_v{version}"
    sources = [name for name in SOURCES if name != "coffee/fixed_model_v2.json"]
    sources.extend(("coffee/predict_v3.py", "coffee/fixed_model_v3.json"))
    if version == 4:
        sources.remove("coffee/fixed_model_v3.json")
        sources.extend(("coffee/predict_v4.py", "coffee/fixed_model_v4.json", "coffee/evaluate_v4.py"))
    for name in sources:
        if not (ROOT / name).is_file():
            raise FileNotFoundError(name)
    for name in sources:
        destination = target / name
        destination.parent.mkdir(parents=True, exist_ok=True)
        copyfile(ROOT / name, destination)
    if version == 4:
        manifest = (ROOT / "coffee/manifest.json").read_bytes()
        manifest_hash = hashlib.sha256(manifest).hexdigest()
        model = json.loads((target / "coffee/fixed_model_v4.json").read_text(encoding="utf-8"))
        if model["manifest_sha256"] != manifest_hash:
            raise ValueError("Cannot package an artifact trained with a different manifest")
        trials = json.loads(manifest)["trials"]
        excluded = {"manifest_sha256": manifest_hash, "trial_ids": [trial["uuid"] for trial in trials],
                    "raw_hashes": [trial["raw_sha256"] for trial in trials]}
        exclusion_path = "coffee/v4_development_ids.json"
        (target / exclusion_path).write_text(json.dumps(excluded, indent=2) + "\n", encoding="utf-8")
        checksums = {name: hashlib.sha256((target / name).read_bytes()).hexdigest()
                     for name in (*sources, exclusion_path, "README.md", "verify.py")}
        (target / "SHA256SUMS.json").write_text(json.dumps(checksums, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
