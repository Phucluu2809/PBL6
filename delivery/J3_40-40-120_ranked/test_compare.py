import json
import unittest
import numpy as np
from j3 import session
from j3.profile import window
from run import demo, evaluate, ranking
from variants import enroll, predict, MODELS, encode, pair


def sample(i):
    gen=np.random.default_rng(i)
    raw=1000+gen.normal(size=(200,5))
    t=session.from_arrays(raw[:40],raw[80:],str(i),str(i),str(i),str(i),0,200)
    t.wait=raw[40:80].T
    return t


def fixture(wait):
    meta=dict(intervals=[dict(phase="WAIT_EXPOSURE",start_mono_s=40)],
              started_mono_s=0,finished_mono_s=40+wait+120)
    rows=[dict(mono_s=i+.25,seq=i,air_path_commanded="SAMPLE",pump_pwm_pct=80,
               phase="BASELINE" if i<40 else "WAIT_EXPOSURE" if i<40+wait else "EXPOSURE")
          for i in range(40+wait+120)]
    return meta,rows


class Checks(unittest.TestCase):
    def test_ranking(self):
        rows=ranking({"A":2,"B":4,"C":2,"D":0},4)
        self.assertEqual([(r["rank"],r["model"],r["percent"]) for r in rows],
                         [(1,"B",100),(2,"A",50),(2,"C",50),(4,"D",0)])

    def test_windows(self):
        for wait in (40,90):
            meta,rows=fixture(wait)
            b,e,w=window(meta,rows,include_wait=True)
            self.assertEqual([x["seq"] for x in b+w+e],list(range(200)))
            self.assertEqual((len(b),len(w),len(e)),(40,40,120))
            self.assertEqual(sum(x["phase"]=="WAIT_EXPOSURE" for x in e),wait-40)

    def test_gaps_and_recovery(self):
        meta,rows=fixture(40)
        with self.assertRaises(ValueError):
            window(meta,rows[:55]+rows[56:])
        rows[-1]["phase"]="RECOVERY"
        with self.assertRaises(ValueError):
            window(meta,rows)

    def test_demo(self):
        self.assertEqual(demo()["correct"],dict.fromkeys(MODELS,3))

    def test_guards(self):
        a,b,q=map(sample,range(3))
        state=json.loads(json.dumps(enroll({"A":[a],"B":[b]})))
        self.assertTrue(predict(state,q)["cross_session"])
        with self.assertRaises(ValueError):
            predict(state,a)
        with self.assertRaises(ValueError):
            evaluate(state,[("x",q),("y",q)],None)
        state["body"]["features"][0]["early"][0]+=1
        with self.assertRaises(ValueError):
            predict(state,q)

    def test_invariance(self):
        a,b,q=map(sample,range(3))
        rec=enroll({"A":[a],"B":[b]})
        u=predict(rec,q)["models"]
        v=predict(enroll({"B":[b],"A":[a]}),q)["models"]
        for m in MODELS:
            self.assertEqual(u[m]["winner"],v[m]["winner"])
            self.assertAlmostEqual(u[m]["pairs"][0]["margin"],-v[m]["pairs"][0]["margin"])
        for n in (55,120):
            cal=session.calibration(n)
            out=session.predict(session.enroll({"A":[a],"B":[b]},cal),cal,q)
            self.assertEqual(out["pairs"],u["J3_"+str(n)]["pairs"])

    def test_wait(self):
        a,b,q=map(sample,range(3))
        def enc(t):
            return encode(*t.signals,t.wait)
        x,y=enc(a),enc(b)
        old=pair(x,y,enc(q))
        q.wait[0]+=100
        new=pair(x,y,enc(q))
        self.assertEqual([k for k in MODELS if old[k]!=new[k]],["Onset"])
        q.wait[0,0]=np.nan
        with self.assertRaises(ValueError):
            enc(q)


if __name__=="__main__":
    unittest.main()
