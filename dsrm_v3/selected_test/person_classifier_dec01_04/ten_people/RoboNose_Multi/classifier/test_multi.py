import unittest
from collections import Counter
from pathlib import Path
import numpy as np
from dataset import dataset,load,digest,ROOT,read_trial
from model import KEYS,extract,scores,decide,kernel
from predict import predict,locked
from evaluate import cases
from temporal import sequence
from pairwise import compare

class MultiTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.models=locked()
        cls.rows,cls.signals=dataset("all")
        cls.audit=load("results/internal.json")
        cls.ext=load("results/external.json")

    def test_provenance(self):
        self.assertEqual(set(self.models),set(KEYS))
        self.assertEqual(len(self.rows),146)
        self.assertEqual(len({r["person"] for r in self.rows}),10)
        for k,m in self.models.items():
            self.assertEqual(m["train_uuid"],[r["uuid"] for r in self.rows])
            self.assertEqual(m["train_sha256"],[r["sha256"] for r in self.rows])
            self.assertFalse({"Quốc","Cúc","Anh"}&set(m["classes"]))
            self.assertEqual(len(m["classes"]),10)

    def test_bias(self):
        shifted=[t+np.arange(6)*.01 for t in self.signals[3]]
        for fn in (extract,sequence):
            np.testing.assert_allclose(fn(shifted),fn(self.signals[3]),atol=1e-8,rtol=1e-8)
            b,e,p=self.signals[3]
            np.testing.assert_allclose(fn((b,e,None)),fn((b,e,b[-30:])))
        self.assertEqual(extract(shifted).shape,(315,))
        self.assertEqual(sequence(shifted).shape,(60,18))

    def test_constant(self):
        b,e=np.ones((60,6)),np.ones((120,6))
        for fn in (extract,sequence):
            self.assertFalse(fn((b,e,None)).any())

    def test_pair_symmetry(self):
        x=np.stack([extract(s) for s in self.signals[:5]])
        np.testing.assert_allclose(compare(x,x[::-1]),compare(x[::-1],x))
        np.testing.assert_allclose(np.diag(kernel(x,x)),1,atol=1e-9)
        self.assertEqual(self.models["Pair"]["n_positive"],955)

    def test_decision_boundaries(self):
        m={"classes":["a","b"],"cutoff":.25}
        self.assertEqual(decide(m,[1,.75])["decision"],"UNKNOWN")
        self.assertEqual(decide(m,[0,0])["decision"],"UNKNOWN")
        self.assertEqual(decide(m,[0,1])["decision"],"b")

    def test_no_replay(self):
        with self.assertRaisesRegex(ValueError,"huấn luyện"):
            predict(ROOT.parent/"data"/"001",self.models)

    def test_calibration(self):
        for key,m in self.models.items():
            r=self.audit[key]["person"]["rows"]
            self.assertFalse(any(x["known"] for x in r))
            self.assertEqual(len({x["uuid"] for x in r}),146)
            self.assertEqual(m["cutoff"],sorted((x["margin"] for x in r),reverse=True)[7])
            self.assertLessEqual(sum(x["margin"]>m["cutoff"] for x in r),7)

    def test_folds(self):
        for key,audit in self.audit.items():
            for mode,n in [("day",134),("session",141),("dev_session",131),("forward",34)]:
                r=audit[mode]["rows"]
                self.assertEqual(len({x["uuid"] for x in r if x["known"]}),n)
                by_id={x["uuid"]:x for x in self.rows}
                for x in r:
                    item=by_id[x["uuid"]]
                    available=[a for a in self.rows if a["person"]==item["person"]]
                    if mode=="forward":
                        self.assertGreaterEqual(item["day"],"2026-12-01")
                        ok=any(a["day"]<"2026-12-01" for a in available)
                    else:
                        if mode=="dev_session":
                            self.assertEqual(item["split"],"dev")
                            available=[a for a in available if a["split"]=="dev"]
                        group=mode.split("_")[-1]
                        ok=any(a[group]!=item[group] for a in available)
                    self.assertEqual(x["known"],ok)

    def test_release_predictions(self):
        expected={r["uuid"]:r for r in self.ext["rows"]}
        self.assertEqual(self.ext["selection_sha256"],digest((ROOT/"results/selection.json").read_bytes()))
        for p,t,g in cases():
            uid=load(p/"metadata.json")["trial_id"]
            row=expected.pop(uid)
            self.assertEqual((t,g),(row["truth"],row["group"]))
            self.assertEqual(row["sha256"],digest((p/"raw.csv").read_bytes()))
            result=predict(p,self.models)
            for k,o in result.items():
                self.assertEqual(row["outputs"][k]["decision"],o["decision"])
                self.assertAlmostEqual(o["margin"],row["outputs"][k]["margin"])
        self.assertFalse(expected)
        self.assertEqual(self.ext["stats"]["Forest"],dict(top1=2,correct=0,wrong=0,rejected=7,outside=6))

if __name__=="__main__":unittest.main()
