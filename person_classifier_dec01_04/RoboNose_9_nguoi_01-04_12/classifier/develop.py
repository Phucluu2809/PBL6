"""Incremental leaderboard. Run only on the development part of the locked inventory."""
from collections import Counter
from dataset import ROOT, dataset, save
from model import CONTROL, blocks, candidates, fit, rank


def folds(items, mode="uuid"):
    for j, row in enumerate(items):
        train = [k for k, t in enumerate(items) if t[mode] != row[mode]]
        if row["person"] in {items[k]["person"] for k in train}:
            yield train, j


def predict_one(cfg, items, views, train, j):
    labels = [items[k]["person"] for k in train]
    model = fit(cfg, [views[k] for k in train], labels)
    return record(items[j], rank(model, views[j]))


def record(item, ranking):
    return dict(uuid=item["uuid"], time=item["time"], true=item["person"],
                predicted=ranking[0][0], ranking=dict(ranking))


def metrics(rows):
    counts = Counter(r["true"] for r in rows)
    guesses = Counter(r["predicted"] for r in rows)
    hit = Counter(r["true"] for r in rows if r["true"] == r["predicted"])
    top2 = sum(r["true"] in list(r["ranking"])[:2] for r in rows)
    recalls = {k: hit[k] / n for k, n in counts.items()}
    f1 = {k: 2 * hit[k] / (n + guesses[k]) for k, n in counts.items()}
    return dict(n=len(rows), correct=sum(hit.values()), accuracy=sum(hit.values()) / len(rows),
                macro_recall=sum(recalls.values()) / len(counts),
                macro_f1=sum(f1.values()) / len(counts), top2=top2, support=dict(counts),
                recall=recalls, f1=f1)


def criterion(row):
    m = row["metrics"]
    return m["correct"], round(m["macro_recall"], 10), m["top2"]


def description(cfg):
    return cfg["method"] + " " + " + ".join(f"{v}({cols})×{w:g}" for v, cols, w in cfg["parts"])


def update(board):
    ordered = sorted(board, key=criterion, reverse=True)
    save("results/dev.json", ordered)
    lines = ["# Xếp hạng phát triển", "",
             "Mỗi query là một lượt hoàn chỉnh. 32 lượt có thể làm query trong 34 lượt phát triển. "
             "Dương và Phúc có một lượt mỗi người nên chỉ xuất hiện trong phần huấn luyện. "
             "Sáu chữ số 0–5 lần lượt là A0, A1, A2, A3, log gas, RH. "
             "Kết quả mười lượt để riêng nằm trong báo cáo.", "",
             "| Hạng | ID | Model và đặc trưng | Top-1 | Accuracy | Macro recall | Macro F1 | Top-2 |",
             "|---:|---|---|---:|---:|---:|---:|---:|"]
    for pos, row in enumerate(ordered, 1):
        cfg, m = row["config"], row["metrics"]
        lines.append(f"| {pos} | {cfg['key']} | {description(cfg)} | {m['correct']}/{m['n']} | "
                     f"{m['accuracy']:.2%} | {m['macro_recall']:.2%} | {m['macro_f1']:.2%} | {m['top2']} |")
    lines.extend(["", "Đối chứng chỉ dùng nền được ghi riêng trong results/control_dev.json. "
                  "Đồng hạng hoàn toàn thì giữ thứ tự thử. Chi tiết từng dự đoán nằm trong results/dev.json."])
    (ROOT / "RANKING.md").write_text("\n".join(lines) + "\n", encoding="utf8")


def run():
    items, signals = dataset()
    views = list(map(blocks, signals))
    board = []
    for cfg in [CONTROL, *candidates()]:
        rows = [predict_one(cfg, items, views, train, j) for train, j in folds(items)]
        result = dict(config=cfg, metrics=metrics(rows), predictions=rows)
        if cfg is CONTROL:
            save("results/control_dev.json", result)
        else:
            board.append(result)
            update(board)
        print(cfg["key"], result["metrics"]["correct"], description(cfg), flush=True)


if __name__ == "__main__":
    run()
