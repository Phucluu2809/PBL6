import unittest
from collections import Counter
from pathlib import Path

from responses import CONFIGS
from dataset import ROOT, load, digest, dataset
from model import features
from open_set import decide, calibrate, UNKNOWN
from predict import predict
from evaluate_external import cases
import numpy as np


class OpenSetTest(unittest.TestCase):
    def test_boundaries(self):
        gate=dict(power=1,cutoff=.25)
        self.assertEqual(decide([("a",-.5),("b",-1)],gate)["decision"],UNKNOWN)
        self.assertEqual(decide([("a",-.1),("b",-.1)],gate)["decision"],UNKNOWN)
        self.assertEqual(decide([("a",0),("b",0)],gate)["decision"],UNKNOWN)
        self.assertEqual(decide([("a",-.01),("b",-.8)],gate)["decision"],"a")

    def test_thresholds_rebuilt_without_tests(self):
        rows,signals=dataset("all")
        for key in CONFIGS:
            for split in ("dev","full"):
                idx=[i for i,t in enumerate(rows) if split=="full" or t["split"]=="dev"]
                x=np.stack([features(key,signals[i]) for i in idx])
                gate,_=calibrate(key,x,[rows[i] for i in idx])
                ref=load(f"models/{key}_{split}.json")["gate"]
                self.assertAlmostEqual(gate["cutoff"],ref["cutoff"])
                self.assertEqual(gate["power"],ref["power"])
                self.assertGreater(gate["correct"],0)
                self.assertLessEqual(gate["false_accepts"]/gate["n"],.05)

    def test_external(self):
        result=load("results/external.json")
        self.assertEqual(result["calibration_sha256"],digest((ROOT/"results/calibration.json").read_bytes()))
        expected={r["uuid"]:r for r in result["rows"]}
        seen=set()
        for p,truth,group in cases(ROOT.parent/"TEST_18_12"):
            uid=load(p/"metadata.json")["trial_id"]
            self.assertNotIn(uid,seen)
            seen.add(uid)
            row=expected[uid]
            self.assertEqual((group,truth),(row["group"],row["truth"]))
            self.assertEqual(digest((p/"raw.csv").read_bytes()),row["sha256"])
            for k in CONFIGS:
                r=predict(p,k.lower()+("-dev" if group=="demo" else ""))
                self.assertEqual(row["outputs"][k]["decision"],r["decision"])
                self.assertFalse(r["training_replay"])
                if group=="outside" and k in ("D30","D60"):
                    self.assertEqual(r["decision"],UNKNOWN)
                    self.assertEqual(r["display"],"Người lạ")
        self.assertEqual(len(seen),24)
        self.assertEqual(Counter(r["truth"] for r in result["rows"] if r["group"]=="known"),
                         {"Dương":2,"Phúc":3,"Tài":2})


if __name__=="__main__":
    unittest.main()
