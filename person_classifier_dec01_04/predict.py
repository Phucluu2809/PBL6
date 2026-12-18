"""Classify one finalized RoboNose trial. Offline, closed set, research only."""
import argparse
import json
from pathlib import Path

from dataset import ROOT, DATA, load, read_trial
from model import blocks, rank

MODELS = {"m15": "all44.json", "m25": "round3_all44.json",
          "m15-dev": "frozen.json", "m25-dev": "M25_dev.json"}


def predict(path, model_name="m25", replay=False):
    model = load(ROOT / "models" / MODELS[model_name])
    if model.get("format") != "robonose.person.december.1":
        raise ValueError("Unknown model version")
    path = Path(path).resolve()
    if path.name == "raw.csv":
        path = path.parent
    signal, sha = read_trial(path)
    meta = load(path / "metadata.json")
    known = sha in model["train_sha256"] or meta["trial_id"] in model["train_uuid"]
    if known and not replay:
        raise ValueError("Mẫu đã dùng huấn luyện. Chỉ dùng --replay nếu muốn kiểm tra phần mềm.")
    ranking = rank(model, blocks(signal))
    return dict(model=model["config"]["key"], train_size=len(model["train_uuid"]),
                task="closed_set_9", training_replay=known,
                top1=ranking[0][0], margin=ranking[0][1] - ranking[1][1],
                ranking=[dict(person=k, score=v) for k, v in ranking],
                warning="Chỉ dùng cho 9 người đã đăng ký. Điểm không phải xác suất. "
                        "Kết quả có thể phụ thuộc điều kiện phiên đo.")


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("trial", type=Path, nargs="?", help="Thư mục lượt hoặc raw.csv")
    p.add_argument("--model", choices=MODELS, default=None)
    p.add_argument("--demo", action="store_true", help="Chấm lại 10 lượt bằng bản học 34 lượt")
    p.add_argument("--replay", action="store_true", help="Cho phép thử lại trên mẫu train")
    a = p.parse_args()
    try:
        if a.demo:
            if a.trial or a.replay or (a.model and not a.model.endswith("-dev")):
                p.error("Demo dùng m15-dev hoặc m25-dev, không truyền thư mục hay --replay.")
            correct = total = 0
            for row in load("manifest.json")["included"]:
                if row["split"] != "test":
                    continue
                result = predict(DATA / row["source"], a.model or "m15-dev")
                total += 1
                correct += row["person"] == result["top1"]
                print(row["uuid"][:8], row["person"], "→", result["top1"])
            print(a.model or "m15-dev", f"{correct}/{total}")
        else:
            if not a.trial:
                p.error("Cần thư mục lượt hoặc --demo.")
            result = predict(a.trial, a.model or "m25", a.replay)
            print(json.dumps(result, ensure_ascii=False, indent=2, allow_nan=False))
    except (OSError, KeyError, ValueError, TypeError, IndexError) as exc:
        p.error(str(exc))


if __name__ == "__main__":
    main()
