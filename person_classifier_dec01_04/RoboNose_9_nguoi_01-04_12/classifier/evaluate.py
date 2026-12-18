"""Freeze the development winner before reading the ten query signals."""
from collections import Counter
from dataset import ROOT, dataset, save, load, digest
from develop import predict_one, folds, metrics, record, criterion
from model import CONTROL, blocks, candidates, fit, rank


def export_model(path, cfg, items, views):
    model = fit(cfg, views, [r["person"] for r in items])
    model.update(format="robonose.person.december.1", train_sha256=[r["sha256"] for r in items],
                 train_uuid=[r["uuid"] for r in items])
    save(path, model)
    return model


def summarize(rows):
    return {"metrics": metrics(rows), "predictions": rows}


def stress(cfg, items, views):
    out = {}
    for key in ("uuid", "session", "day"):
        rows = [predict_one(cfg, items, views, train, j) for train, j in folds(items, key)]
        out[key] = summarize(rows)
    return out


def holdout(model, items, signals):
    rows = []
    for t, trial in zip(items, signals, strict=True):
        if t["uuid"] in model["train_uuid"] or t["sha256"] in model["train_sha256"]:
            raise ValueError("Training overlap")
        rows.append(record(t, rank(model, blocks(trial))))
    return summarize(rows)


def nested(items, views, bank=None):
    if bank is None:
        bank = candidates()
    predictions = []
    for outer, j in folds(items):
        train_items = [items[k] for k in outer]
        train_views = [views[k] for k in outer]
        inner = list(folds(train_items))
        scores = []
        for cfg in bank:
            rows = [predict_one(cfg, train_items, train_views, ix, q) for ix, q in inner]
            scores.append(dict(config=cfg, metrics=metrics(rows)))
        choice = max(scores, key=criterion)["config"]
        row = predict_one(choice, items, views, outer, j)
        row.update(selected=choice["key"], inner_correct={s["config"]["key"]:s["metrics"]["correct"] for s in scores})
        predictions.append(row)
    return dict(**summarize(predictions), selected=dict(Counter(r["selected"] for r in predictions)))


def main():
    items, signals = dataset()
    dev = load("results/dev.json")
    if {r["config"]["key"] for r in dev} != {cfg["key"] for cfg in candidates()}:
        raise ValueError("Run develop.py first")
    winner = max(dev, key=criterion)["config"]
    lock = dict(config=winner, manifest=digest((ROOT / "manifest.json").read_bytes()),
                development=digest((ROOT / "results/dev.json").read_bytes()))
    if (ROOT / "results/lock.json").exists() and load("results/lock.json") != lock:
        raise ValueError("Frozen selection changed")
    save("results/lock.json", lock)
    frozen = export_model("models/frozen.json", winner, items, list(map(blocks, signals)))
    query, trials = dataset("test")
    results = holdout(frozen, query, trials)
    save("results/holdout.json", results)
    print("Frozen", winner, results["metrics"], flush=True)
    for r in results["predictions"]:
        print(r["true"], r["time"][8:16], [(k,round(v,4)) for k,v in list(r["ranking"].items())[:3]])
    all_items, all_signals = dataset("all")
    views = list(map(blocks, all_signals))
    export_model("models/all44.json", winner, all_items, views)
    for cfg in (winner, CONTROL, *candidates()[:3]):
        table = stress(cfg, all_items, views)
        save("results/stress_" + cfg["key"] + ".json", table)
        print(cfg["key"], [(k, r["metrics"]["correct"], r["metrics"]["n"]) for k,r in table.items()],flush=True)
    result = nested(all_items, views)
    save("results/nested.json", result)
    print("Nested", result["metrics"], result["selected"])


if __name__ == "__main__":
    main()
