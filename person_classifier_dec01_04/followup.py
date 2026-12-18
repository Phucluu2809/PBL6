"""Third and final round. Holdout results are retrospective for this round."""
from dataset import ROOT, dataset, load, save
from develop import criterion, description, folds, predict_one
from evaluate import nested, holdout, stress, summarize, export_model
from model import followups, blocks


def update(rows):
    board = sorted(rows, key=criterion, reverse=True)
    save("results/round3.json", board)
    lines = ["# Vòng 3 · Thăm dò sau khi xem lỗi", "",
             "Xếp theo Top-1 phát triển, sau đó macro recall và Top-2. "
             "Cột 10 lượt chấm lại chỉ để phân tích. Cột này không tham gia chọn model. "
             "Các model dùng cả độ lớn tín hiệu và đáp ứng so với trung bình 30 giây cuối nền. "
             "Xem [vòng 1–2](RANKING.md) và [báo cáo](BAO_CAO.md).", "",
             "| Hạng | ID | Phương pháp | Đúng phát triển | Macro F1 | Chấm lại 10 lượt | LOO | Khác phiên | Khác ngày |",
             "|---:|---|---|---:|---:|---:|---:|---:|---:|"]
    for k, row in enumerate(board, 1):
        m, cfg = row["metrics"], row["config"]
        values = [row["retest"], *row["checks"].values()]
        scores = " | ".join(f"{v['correct']}/{v['n']}" for v in values)
        lines.append(f"| {k} | {cfg['key']} | {description(cfg)} | {m['correct']}/{m['n']} | "
                     f"{m['macro_f1']:.2%} | {scores} |")
    (ROOT / "RANKING_3.md").write_text("\n".join(lines) + "\n", encoding="utf8")
    return board[0]["config"]


def run():
    items, signals = dataset()
    query, tests = dataset("test")
    full, all_signals = dataset("all")
    views = list(map(blocks, signals))
    all_views = list(map(blocks, all_signals))
    rows = []
    for cfg in followups():
        result = summarize([predict_one(cfg, items, views, ix, j) for ix, j in folds(items)])
        key = cfg["key"]
        model = export_model(f"models/{key}_dev.json", cfg, items, views)
        retest = holdout(model, query, tests)
        checks = stress(cfg, full, all_views)
        save(f"results/stress_{key}.json", dict(**checks, retest=retest))
        rows.append(dict(config=cfg, **result, retest=retest["metrics"],
                         checks={k: t["metrics"] for k,t in checks.items()}))
        choice = update(rows)
        print(key, result["metrics"]["correct"], retest["metrics"]["correct"], flush=True)
    export_model("models/round3_all44.json", choice, full, all_views)
    output = nested(full, all_views, followups())
    save("results/nested3.json", output)
    print("Round 3", choice, output["metrics"]["correct"], flush=True)


if __name__ == "__main__":
    run()
