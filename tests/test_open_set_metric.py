import unittest

import numpy as np

from scripts.benchmark_open_set_metric import distance_matrix, metric_decision, proposal, thresholds


class TestOpenSetMetric(unittest.TestCase):
    def test_weighted_distance(self):
        x = [[0, 0], [3, 4], [6, 0]]
        euclid = distance_matrix(x, [1, 1])
        weighted = distance_matrix(x, [4, 1])
        self.assertEqual(euclid[0, 1], 5.)
        self.assertAlmostEqual(weighted[0, 1], np.sqrt(52))
        np.testing.assert_array_equal(weighted, weighted.T)
        with self.assertRaises(ValueError):
            distance_matrix(x, [0, 1])

    def test_margin_compares_with_other_identity(self):
        self.assertEqual(proposal([1., 1.1, 3.], ["A", "A", "B"])[:3], ("A", 1., 2.))
        self.assertIsNone(proposal([1., 1.], ["A", "B"])[0])
        self.assertIsNone(proposal([1.], ["A"])[0])

    def test_operating_point_caps_false_accept_per_query(self):
        def row(known, true, candidate, distance, margin):
            return dict(enrolled=known, true=true, candidate=candidate, distance=distance, margin=margin)

        good = row(True, "A", "A", 2., 2.)
        near_unknown = row(False, "C", "A", 1., .1)
        far_unknown = row(False, "C", "A", 10., 7.)
        wrong = row(True, "A", "B", 1., .5)
        cut = thresholds([good, near_unknown, far_unknown, wrong], 0.)
        self.assertEqual(metric_decision(good, cut), ("KNOWN", "A"))
        self.assertEqual(metric_decision(near_unknown, cut), ("UNCERTAIN", None))
        self.assertEqual(metric_decision(far_unknown, cut), ("NO_MATCH", None))
        self.assertEqual(metric_decision(wrong, cut), ("UNCERTAIN", None))
        self.assertIsNone(thresholds([good], 0.))
        self.assertIsNone(thresholds([good, dict(near_unknown, distance=1., margin=3.)], 0.))


if __name__ == "__main__":
    unittest.main()
