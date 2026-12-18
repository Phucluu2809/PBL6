import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
import json
import numpy as np

from responses import CONFIGS
from dataset import DATA, ROOT, dataset, load, read_trial
from predict import predict
from model import features, export
from train import splits, summarize


class ClassifierTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rows, cls.signals=dataset("all")
        cls.doc=load("manifest.json")
        cls.results=load("results/evaluation.json")

    def test_inventory(self):
        self.assertEqual((len(self.rows),len(self.doc["excluded"]),len(self.doc["duplicates"])),(146,49,72))
        self.assertEqual(len(set(t["person"] for t in self.rows)),10)
        self.assertEqual(sum(t["day"].startswith("2026-11") for t in self.rows),105)
        self.assertEqual(sum(t["recovery_rows"]<60 for t in self.rows),34)

    def test_outsiders(self):
        folder=ROOT.parent/"TEST_3_NGUOI"
        others=load(folder/"manifest.json")["held_out"]
        from collections import Counter
        from dataset import digest
        self.assertEqual(Counter(i["person"] for i in others),{"Quốc":1,"Cúc":2,"Anh":3})
        for i in others:
            self.assertEqual(digest((folder/i["source"]/"raw.csv").read_bytes()),i["sha256"])
            read_trial(folder/i["source"])
        for field in ("person","uuid","sha256"):
            self.assertTrue({i[field] for i in others}.isdisjoint(i[field] for i in self.rows))
        for path in (ROOT/"models").glob("*.json"):
            model=load(path)
            for k,f in (("classes","person"),("train_uuid","uuid"),("train_sha256","sha256")):
                self.assertTrue(set(model[k]).isdisjoint(i[f] for i in others))

    def test_order(self):
        for t in self.rows:
            if t["split"]=="test":
                prior=[x for x in self.rows if x["person"]==t["person"] and x["split"]=="dev"]
                self.assertTrue(prior and all(x["time"]<t["time"] for x in prior))

    def test_splits(self):
        for mode in ["uuid","session","day","dev_session","forward","dev"]:
            for a,b in splits(self.rows,mode):
                self.assertTrue(set(a).isdisjoint(b))
                if mode in ["day","session","dev_session","uuid"]:
                    key=mode.replace("dev_","")
                    self.assertFalse({self.rows[i][key] for i in a}&{self.rows[i][key] for i in b})
                if mode=="forward":
                    self.assertTrue(all(self.rows[i]["day"]<"2026-12-01" for i in a))
                    self.assertTrue(all(self.rows[i]["day"]>="2026-12-01" for i in b))

    def test_counts_and_metrics(self):
        for name, checks in self.results.items():
            for mode,n in dict(dev_session=131,dev=11,uuid=146,session=141,day=134,forward=34).items():
                rows=checks[mode]["predictions"]
                self.assertEqual(len(set(t["uuid"] for t in rows)),n)
                self.assertEqual(summarize(rows),checks[mode]["metrics"])

    def test_models_reproducible(self):
        for key in CONFIGS:
            for split in ("full","dev"):
                idx=[i for i,t in enumerate(self.rows) if split=="full" or t["split"]=="dev"]
                x=np.stack([features(key,self.signals[i]) for i in idx])
                saved=load(f"models/{key}_{split}.json")
                model=export(key,x,[self.rows[i] for i in idx])
                self.assertEqual(len(saved["train_uuid"]),146 if split=="full" else 135)
                for field in ("z","center","mult","y"):
                    np.testing.assert_allclose(saved[field],model[field],rtol=1e-10,atol=1e-10)
                if key.startswith("K_"):
                    np.testing.assert_allclose(saved["alpha"],model["alpha"],rtol=1e-10,atol=1e-10)
                for field in ("train_uuid","train_sha256","classes"):
                    self.assertEqual(saved[field],model[field])

    def test_demo_and_replay(self):
        for key in CONFIGS:
            for r in self.results[key]["dev"]["predictions"]:
                path=DATA/next(x["source"] for x in self.rows if x["uuid"]==r["uuid"])
                with self.assertRaises(ValueError):
                    predict(path,key.lower())
                result=predict(path,key.lower()+"-dev")
                self.assertEqual(result["top1"],r["predicted"])
                for v in result["ranking"]:
                    self.assertAlmostEqual(v["score"],r["ranking"][v["person"]])

    def test_bad_signal_or_label(self):
        path=DATA/next(x["source"] for x in self.rows if x["split"]=="test")
        with TemporaryDirectory(dir=ROOT) as tmp:
            p=Path(tmp)
            m=load(path/"metadata.json")
            m["name"]="Other"
            (p/"metadata.json").write_text(json.dumps(m),encoding="utf8")
            raw=(path/"raw.csv").read_bytes()
            (p/"raw.csv").write_bytes(raw)
            self.assertEqual(predict(path,"d60-dev"),predict(p,"d60-dev"))
            (p/"raw.csv").write_bytes(raw.replace(b",EXPOSURE,",b",MISSING,",1))
            with self.assertRaises(ValueError):
                read_trial(p)


if __name__=="__main__":
    unittest.main()
