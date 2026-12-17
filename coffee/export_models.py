"""Refresh the standalone bundle from the canonical coffee code and artifacts."""

import hashlib
import json
from pathlib import Path
from shutil import copyfile


COFFEE = Path(__file__).resolve().parent
ROOT = COFFEE.parent
BUNDLE = COFFEE / "models"
ENGINE_FILES = (
    "coffee/__init__.py", "coffee/features.py", "coffee/predict.py",
    "robonose_s3/__init__.py", "robonose_s3/config.py", "robonose_s3/schema.py",
    "robonose_s3/coffee_detection/__init__.py", "robonose_s3/coffee_detection/ml.py",
    "models_v3/__init__.py", "models_v3/coffee.py", "models_v3/smoothing.py",
    "models_v4/__init__.py", "models_v4/coffee.py",
)
DETECTOR = "robonose_s3/coffee_detection"
MODELS = {
    "fixed_m1": ("coffee/fixed_model.json", "Frozen M1: A1-A3 plus three log-ratio BME features"),
    "legacy_v1": (f"{DETECTOR}/model.json", "Historical logistic: A1 and BME"),
    "legacy_v2": (f"{DETECTOR}/model_sensor_v2.json", "Legacy API default: logistic A1-A3"),
    "logistic": (f"{DETECTOR}/ml_logistic.json", "Dashboard logistic A1-A3"),
    "random_forest": (f"{DETECTOR}/ml_random_forest.json", "Dashboard Random Forest A1-A3"),
    "svm": (f"{DETECTOR}/ml_svm.json", "Dashboard SVM RBF A1-A3"),
    "smoothed_v3": ("models_v3/coffee_model.json", "V3 logistic with phase-local light smoothing"),
    "fusion_v4": ("models_v4/coffee_ensemble.json", "V4 weighted fusion of logistic branches"),
}


def main():
    sources = (*ENGINE_FILES, *(path for path, _ in MODELS.values()))
    missing = [name for name in sources if not (ROOT / name).is_file()]
    if missing:
        raise FileNotFoundError(f"Missing bundle inputs: {', '.join(missing)}")
    # Preserve the module layout used by the original inference code and its loaders.
    for relative in sources:
        target = BUNDLE / "_engine" / relative
        target.parent.mkdir(parents=True, exist_ok=True)
        copyfile(ROOT / relative, target)
    catalog = {"schema": "robonose.coffee.bundle.v1", "default": "fixed_m1", "models": {}, "sha256": {}}
    for model_id, (relative, description) in MODELS.items():
        artifact = json.loads((ROOT / relative).read_text(encoding="utf-8"))
        catalog["models"][model_id] = {"version": artifact["version"], "description": description,
                                       "artifact": f"_engine/{relative}"}
    for name in ("README.md", "predict.py", *(f"_engine/{name}" for name in sources)):
        catalog["sha256"][name] = hashlib.sha256((BUNDLE / name).read_bytes()).hexdigest()
    (BUNDLE / "catalog.json").write_text(json.dumps(catalog, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
