"""Rank enrolled people, then reject weak or ambiguous matches."""
import argparse
import json
from pathlib import Path

from dataset import ROOT, DATA, load, read_trial
from model import features, rank
from open_set import decide

from responses import CONFIGS
MODELS = {key.lower()+("-dev" if split=="dev" else ""): f"{key}_{split}.json"
          for key in CONFIGS for split in ("dev","full")}


def predict(path, model_name="k_l3f36", replay=False):
    model = load(ROOT / "models" / MODELS[model_name])
    if model.get("format") != "robonose.person.delta.1":
        raise ValueError("Unknown model version")
    path = Path(path).resolve()
    if path.name == "raw.csv":
        path = path.parent
    signal, sha = read_trial(path)
    meta = load(path / "metadata.json")
    known = sha in model["train_sha256"] or meta["trial_id"] in model["train_uuid"]
    if known and not replay:
        raise ValueError("Mẫu đã dùng huấn luyện. Chỉ dùng --replay nếu muốn kiểm tra phần mềm.")
    ranking = rank(model, features(model["config"]["key"],signal))
    return dict(model=model["config"]["key"], train_size=len(model["train_uuid"]),
                pre_available=signal[2] is not None, task="open_set_10", training_replay=known, **decide(ranking, model["gate"]),
                top1=ranking[0][0], margin=ranking[0][1] - ranking[1][1],
                ranking=[dict(person=k, score=v) for k, v in ranking],
                warning="decision là kết luận thử nghiệm. top1 chỉ là ứng viên gần nhất. "
                        "Người lạ cũng có thể là người đã đăng ký bị từ chối nhầm.")


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("trial", type=Path, nargs="?", help="Thư mục lượt hoặc raw.csv")
    p.add_argument("--model", choices=MODELS, default=None)
    p.add_argument("--demo", action="store_true", help="Chấm lại 11 lượt bằng bản học 135 lượt")
    p.add_argument("--replay", action="store_true", help="Cho phép thử lại trên mẫu train")
    a = p.parse_args()
    try:
        if a.demo:
            if a.trial or a.replay or (a.model and not a.model.endswith("-dev")):
                p.error("Demo dùng model có đuôi -dev, không truyền thư mục hay --replay.")
            correct = total = 0
            for row in load("manifest.json")["included"]:
                if row["split"] != "test":
                    continue
                result = predict(DATA / row["source"], a.model or "k_l3f36-dev")
                total += 1
                correct += row["person"] == result["decision"]
                print(row["uuid"][:8], row["person"], "→", result["display"], "| Top-1",result["top1"])
            print(a.model or "k_l3f36-dev", f"{correct}/{total}")
        else:
            if not a.trial:
                p.error("Cần thư mục lượt hoặc --demo.")
            result = predict(a.trial, a.model or "k_l3f36", a.replay)
            print(json.dumps(result, ensure_ascii=False, indent=2, allow_nan=False))
    except (OSError, KeyError, ValueError, TypeError, IndexError) as exc:
        p.error(str(exc))


if __name__ == "__main__":
    main()
