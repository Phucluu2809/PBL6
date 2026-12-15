import unittest
from types import SimpleNamespace

import numpy as np

from scripts.audit_cross_session_signal import GAS_INDEX, domain, mad_front, robust_scale
from scripts.benchmark_multisession_enrollment import matched_cohort, matched_references
from scripts.benchmark_three_model_ensemble import Case


class TestCrossSession(unittest.TestCase):
    def test_log_and_mad_floor(self):
        baseline = np.full((1, 6, 60), 2.)
        exposure = np.full((1, 6, 120), 4.)
        level = baseline[..., :1]
        result = mad_front(exposure, baseline, level)
        self.assertEqual(result.shape, (1, 6, 120))
        np.testing.assert_array_equal(robust_scale(baseline), 0.)
        self.assertAlmostEqual(result[0, GAS_INDEX, 0], np.log(2) / .001)
        self.assertAlmostEqual(result[0, 0, 0], 2 / .000375)
        self.assertAlmostEqual(domain(baseline)[0, GAS_INDEX, 0], np.log(2))
        with self.assertRaises(ValueError):
            mad_front(exposure[..., :119], baseline, level)
        baseline[:, GAS_INDEX] = 0
        with self.assertRaises(ValueError):
            domain(baseline)

    def test_enrollment_matches_counts_sessions_and_identity_removal(self):
        labels = ["A", "B", "C"]
        trials = [SimpleNamespace(id="query", label="A", session="held")]
        trials += [SimpleNamespace(id=f"{p}{i}", label=p, session=f"s{i // 2}")
                   for p in labels for i in range(3)]
        gallery = tuple(range(1, len(trials)))
        matched = matched_references(trials, gallery, 11, count=2)
        self.assertEqual(len(matched), 3)
        for same, spread in matched.values():
            self.assertEqual(len(same), len(spread))
            self.assertEqual(len({trials[j].session for j in same}), 1)
            self.assertEqual(len({trials[j].session for j in spread}), 2)
        pairs, removed = matched_cohort(SimpleNamespace(trials=trials), [(Case(0, gallery, "test"), True)], 11, 2)
        self.assertEqual(removed, [])
        for design in pairs:
            self.assertEqual(len(design[0][0].gallery), 6)
            self.assertEqual(len(design[1][0].gallery), 4)
            self.assertTrue(all(trials[j].label != "A" for j in design[1][0].gallery))


if __name__ == "__main__":
    unittest.main()
