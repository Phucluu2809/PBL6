import unittest

import numpy as np

from scripts.benchmark_unknown_softmin import end_to_end_cutoff, score_records, session_fusion, softmin


class TestUnknownSoftmin(unittest.TestCase):
    def test_softmin_extremes_and_limits(self):
        self.assertEqual(softmin(2., 6., 0.), 4.)
        self.assertAlmostEqual(float(softmin(2., 6., 1e6)), 2., places=5)
        finite = softmin(np.array([1e6, -1e6]), np.array([1e6 + 2, 1e6]), 3.)
        self.assertTrue(np.isfinite(finite).all())
        self.assertTrue(np.all(finite >= [1e6, -1e6]))
        self.assertTrue(np.all(finite <= [1e6 + 1, 0.]))
        self.assertLess(softmin(1., 2., 3.), softmin(2., 2., 3.))

    def test_session_mean_weights_sessions_not_reference_count(self):
        score = session_fusion(["A", "A", "A", "B"], ["s1", "s1", "s2", "s1"], [4., 3., 0., 6.], .5)
        self.assertEqual(score, {"A": 3., "B": 6.})

    def test_final_calibration_uses_only_verifier_passes_and_query_denominators(self):
        def record(enrolled, score, passed, candidate):
            return {"enrolled": enrolled, "score": score, "passed": passed, "candidate": candidate, "true": "A",
                    "verifier_state": "KNOWN" if passed else "UNCERTAIN"}

        rows = [record(True, .7, True, "A"), record(True, .95, True, "A"),
                record(False, .8, True, "B"), record(False, 2., False, "B"),
                record(True, 5., False, "A"), record(True, .9, True, "B"),
                record(True, None, False, None)]
        strict = end_to_end_cutoff(rows, 0.)
        self.assertEqual(strict, .95)
        stats, report = score_records(rows, strict)
        self.assertEqual((stats["known_correct"], stats["unknown_false_accept"], stats["known_wrong_accept"]),
                         (1, 0, 0))
        self.assertEqual(stats["unknown"], 2)
        self.assertTrue(all(trace["passed"] for trace in report if trace["state"] == "KNOWN"))
        self.assertIsNone(end_to_end_cutoff(rows[:2], 0.))
