import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from dataset import DATA, ROOT, dataset, load, read_trial, digest
from develop import folds, criterion, metrics
from predict import predict


class ClassificationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.items, _ = dataset("all")
        cls.dev = [r for r in cls.items if r["split"] == "dev"]
        cls.test = [r for r in cls.items if r["split"] == "test"]

    def test_split(self):
        self.assertEqual((len(self.dev), len(self.test)), (34, 10))
        for key in ("uuid", "sha256"):
            self.assertEqual(len({t[key] for t in self.items}), 44)
        self.assertEqual(len(set(t["person"] for t in self.test)), 9)
        for t in self.test:
            self.assertTrue(all(r["time"] < t["time"] for r in self.dev if r["person"] == t["person"]))

    def test_group_exclusion(self):
        for key, n in [("uuid", 44), ("session", 21), ("day", 14)]:
            parts = list(folds(self.items, key))
            self.assertEqual(len(parts), n)
            for train, j in parts:
                self.assertNotIn(self.items[j][key], {self.items[k][key] for k in train})
                self.assertIn(self.items[j]["person"], {self.items[k]["person"] for k in train})

    def test_selection(self):
        for filename, n, key in [("dev", 24, "M15"), ("round3", 6, "M25")]:
            rows = load("results/" + filename + ".json")
            self.assertEqual(len(rows), n)
            self.assertEqual(rows, sorted(rows, key=criterion, reverse=True))
            self.assertEqual(rows[0]["config"]["key"], key)
            for row in rows:
                self.assertEqual(metrics(row["predictions"]), row["metrics"])
                self.assertEqual(len(row["predictions"]), 32)
        lock = load("results/lock.json")
        self.assertEqual(lock["config"], load("models/frozen.json")["config"])
        self.assertEqual(lock["development"], digest((ROOT / "results/dev.json").read_bytes()))

    def test_saved_predictions(self):
        for model, result in [("m15-dev", load("results/holdout.json")),
                              ("m25-dev", load("results/stress_M25.json")["retest"])]:
            self.assertEqual(result["metrics"], metrics(result["predictions"]))
            for row, ref in zip(self.test, result["predictions"], strict=True):
                self.assertEqual(row["uuid"], ref["uuid"])
                prediction = predict(DATA / row["source"], model)
                self.assertFalse(prediction["training_replay"])
                self.assertEqual(prediction["top1"], ref["predicted"])
                for score in prediction["ranking"]:
                    self.assertAlmostEqual(score["score"], ref["ranking"][score["person"]])

    def test_guard_training_replay(self):
        for model in ("m15", "m25"):
            path = DATA / self.test[0]["source"]
            with self.assertRaises(ValueError):
                predict(path, model)
            result = predict(path / "raw.csv", model, True)
            self.assertTrue(result["training_replay"])
            self.assertEqual(result["train_size"], 44)

    def test_renaming_and_missing_signal(self):
        src = DATA / self.test[0]["source"]
        with TemporaryDirectory(dir=ROOT) as tmp:
            p = Path(tmp)
            meta = load(src / "metadata.json")
            meta["name"] = "fake_label"
            (p / "metadata.json").write_text(json.dumps(meta), encoding="utf8")
            raw = (src / "raw.csv").read_bytes()
            (p / "raw.csv").write_bytes(raw)
            self.assertEqual(predict(p, "m15-dev"), predict(src, "m15-dev"))
            (p / "raw.csv").write_bytes(raw.replace(b",BASELINE,", b",MISSING,", 1))
            with self.assertRaises(ValueError):
                read_trial(p)

    def test_nested_predictions(self):
        for path in ("results/nested.json", "results/nested3.json"):
            result = load(path)
            self.assertEqual(result["metrics"], metrics(result["predictions"]))
            self.assertEqual({r["uuid"] for r in result["predictions"]}, {r["uuid"] for r in self.items})
            for r in result["predictions"]:
                self.assertEqual(max(r["inner_correct"].values()), r["inner_correct"][r["selected"]])


if __name__ == "__main__":
    unittest.main()
