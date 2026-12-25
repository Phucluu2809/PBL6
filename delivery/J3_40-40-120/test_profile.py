"""Standalone tests with no device, network, raw data or external project files."""
import unittest
import numpy as np
from j3.profile import window
from j3.session import calibration, enroll, predict, from_arrays
from run import demo


def fixture(wait):
    meta=dict(intervals=[dict(phase="WAIT_EXPOSURE",start_mono_s=60)],
              started_mono_s=0,finished_mono_s=60+wait+120)
    rows=[dict(mono_s=i+.25,seq=i,air_path_commanded="SAMPLE",pump_pwm_pct=80,
               phase="BASELINE" if i<60 else "WAIT_EXPOSURE" if i<60+wait else "EXPOSURE")
          for i in range(60+wait+120)]
    return meta,rows


class Checks(unittest.TestCase):
    def test_windows(self):
        for wait in (40,90):
            meta,rows=fixture(wait)
            b,e=window(meta,rows)
            self.assertEqual([x["seq"] for x in b],list(range(20,60)))
            self.assertEqual([x["seq"] for x in e],list(range(100,220)))
            self.assertEqual(sum(x["phase"]=="WAIT_EXPOSURE" for x in e),wait-40)

    def test_no_repair_or_recovery(self):
        meta,rows=fixture(40)
        with self.assertRaises(ValueError):
            window(meta,rows[:-1])
        rows[-1]["phase"]="RECOVERY"
        with self.assertRaises(ValueError):
            window(meta,rows)

    def test_demo(self):
        self.assertEqual(demo(calibration(55))["correct"],3)

    def test_cross_session_and_self_match(self):
        def sample(i):
            gen=np.random.default_rng(i)
            return from_arrays(1000+gen.normal(size=(40,5)),1000+gen.normal(size=(120,5)),
                               "session"+str(i),str(i),str(i),"boot"+str(i),i*300,i*300+200)
        a,b,q=sample(1),sample(2),sample(0)
        cal=calibration(55)
        state=enroll({"A":[a],"B":[b]},cal)
        self.assertTrue(predict(state,cal,q)["cross_session"])
        with self.assertRaises(ValueError):
            predict(state,cal,a)


if __name__=="__main__":
    unittest.main()
