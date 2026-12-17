"""Build the reproducible Top 3 handover folder and one portable ZIP."""

import csv
import hashlib
import json
from shutil import copyfile
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

from .export_models_v2 import ROOT, SOURCES


COFFEE = ROOT / "coffee"
TARGET = COFFEE / "handover_top3"
ORDER = ("V6A", "V5", "V4")
V6 = "coffee/experiments/v6"


def sha256(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def write_ranking():
    data = json.loads((ROOT / V6 / "04_DETAILED_RESULTS.json").read_text(encoding="utf-8"))
    specs = {"V6A": f"{V6}/fixed_model_v6.json", "V5": "coffee/fixed_model_v5.json", "V4": "coffee/fixed_model_v4.json"}
    ranking, table = [], []
    for rank, name in enumerate(ORDER, 1):
        metrics = {axis: data["archive"][name][axis]["metrics"] for axis in ("day", "session")}
        metrics["nov07"] = data["nov07"][name]["metrics"]
        for axis, result in metrics.items():
            for mode, groups in result.items():
                for group, numbers in groups.items():
                    table.append({"rank": rank, "model": name, "holdout": axis, "mode": mode, "group": group, **numbers})
        ranking.append({"rank": rank, "model": name, "id": name.lower(), "artifact": specs[name],
                        "artifact_sha256": sha256(ROOT / specs[name]), "metrics": metrics,
                        "stress_binary": {pair: trials[name]["binary"]["all"]
                                          for pair, trials in data["stress_binary"].items()}})

    def rank_key(entry):
        metrics = entry["metrics"]
        day, session = (metrics[axis]["binary"]["all"] for axis in ("day", "session"))
        return -day["tp"], -session["tp"], day["fp_air"], session["fp_air"], day["fp_proxy"], session["fp_proxy"]

    if [entry["model"] for entry in sorted(ranking, key=rank_key)] != list(ORDER):
        raise ValueError("Benchmark ranking changed; update the handover guide before exporting")
    output = TARGET / "results"
    output.mkdir(exist_ok=True)
    (output / "ranking.json").write_text(json.dumps({"manifest_sha256": data["manifest_sha256"],
        "ranking": ranking}, indent=2, allow_nan=False) + "\n", encoding="utf-8")
    with (output / "metrics.csv").open("w", encoding="utf-8-sig", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=list(table[0]))
        writer.writeheader()
        writer.writerows(table)


def main():
    sources = {name: ROOT / name for name in SOURCES if name != "coffee/fixed_model_v2.json"}
    for filename in ("predict_v3.py", "predict_v4.py", "predict_v5.py", "predict_v6.py", "features_v6.py", "fixed_model_v4.json",
                     "fixed_model_v5.json", "test_predict.py", "manifest.json", "benchmark.py", "benchmark_v2.py",
                     "benchmark_v4.py", "benchmark_v5.py", "benchmark_v6.py", "analyze_errors_v6.py", "benchmark_v2_results.json",
                     "benchmark_v3_results.json"):
        sources[f"coffee/{filename}"] = COFFEE / filename
    sources[f"{V6}/fixed_model_v6.json"] = ROOT / V6 / "fixed_model_v6.json"
    for name in ("01_ARCHITECTURE.txt", "02_PREPROCESSING.txt", "10_FINAL_REPORT.txt"):
        sources[f"research/{name}"] = ROOT / V6 / name
    for name, source in sources.items():
        dest = TARGET / name
        dest.parent.mkdir(parents=True, exist_ok=True)
        copyfile(source, dest)
    write_ranking()
    files = sorted((*sources, "README.md", "run.py", "research/12_REPRODUCE.txt", "results/ranking.json", "results/metrics.csv"))
    hashes = {name: sha256(TARGET / name) for name in files}
    (TARGET / "SHA256SUMS.json").write_text(json.dumps(hashes, indent=2) + "\n", encoding="utf-8")
    with ZipFile(COFFEE / "robonose_coffee_top3.zip", "w", ZIP_DEFLATED) as archive:
        for name in sorted((*files, "SHA256SUMS.json")):
            member = ZipInfo(f"robonose_coffee_top3/{name}", (2026, 12, 17, 0, 0, 0))
            archive.writestr(member, (TARGET / name).read_bytes(), compress_type=ZIP_DEFLATED)


if __name__ == "__main__":
    main()
