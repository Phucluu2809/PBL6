"""Offline tests. Run with python -B -X utf8 test_model.py."""
from pathlib import Path
import tempfile
import unittest
import numpy as np
from run import api


class Checks(unittest.TestCase):
    def test_demo(self):
        self.assertEqual(api.demo()['correct'],3)

    def test_windows(self):
        for wait in (40,90):
            meta=dict(intervals=[dict(phase="WAIT_EXPOSURE",start_mono_s=60)],
                      started_mono_s=0,finished_mono_s=60+wait+120)
            rows=[dict(mono_s=i+.25,seq=i,air_path_commanded="SAMPLE",pump_pwm_pct=80,
                       phase="BASELINE" if i<60 else "WAIT_EXPOSURE" if i<60+wait else "EXPOSURE")
                  for i in range(60+wait+120)]
            b,e,w=api.session.window(meta,rows,include_wait=True)
            self.assertEqual([x["seq"] for x in b+w+e],list(range(20,220)))
            self.assertEqual((len(b),len(w),len(e)),(40,40,120))
            with self.assertRaises(ValueError):
                api.session.window(meta,rows[:75]+rows[76:])
            rows[219]["phase"]="RECOVERY"
            with self.assertRaises(ValueError):
                api.session.window(meta,rows)

    def test_saved_and_earlier(self):
        a,b,q=[api.synthetic(*ij) for ij in ((0,0),(1,0),(1,1))]
        a.start,b.start=300,600
        a.end,b.end=500,800
        record=api.enroll({"A":a,"B":b})
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/"state.json"
            api.save(record,p)
            with self.assertRaises(FileExistsError):
                api.save(record,p)
            state=api.load(p)
        self.assertEqual(api.predict(state,q)["winner"],"B")
        q.boot="other"
        self.assertTrue(api.predict(state,q)["cross_session"])
        with self.assertRaises(ValueError):
            api.predict(state,a)

    def test_guard(self):
        a,b,c=api.synthetic(0,0),api.synthetic(1,0),api.synthetic(0,1)
        with self.assertRaises(ValueError):
            api.enroll({"A":a})
        with self.assertRaises(ValueError):
            api.enroll({"A":a,"B":a})
        state=api.enroll({"A":[a,c],"B":b})
        for trial in (a,c):
            with self.assertRaises(ValueError):
                api.predict(state,trial)
        state["checksum"]="broken"
        with self.assertRaises(ValueError):
            api.predict(state,api.synthetic(0,2))

    def test_reverse(self):
        a,b,q=api.synthetic(0,0),api.synthetic(1,0),api.synthetic(0,1)
        x=api.predict(api.enroll({"A":a,"B":b}),q)
        y=api.predict(api.enroll({"B":b,"A":a}),q)
        self.assertEqual(x["winner"],y["winner"])
        self.assertAlmostEqual(x["pairs"][0]["margin"],-y["pairs"][0]["margin"])

    def test_preview_before_exposure_end(self):
        with self.assertRaises(ValueError):
            api.preview({},{"phase":"EXPOSURE"})


if __name__=="__main__":
    unittest.main()
