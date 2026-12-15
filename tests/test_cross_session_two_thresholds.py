import unittest

from scripts.benchmark_cross_session_two_thresholds import decide, fit_policy, metrics, routed


class TestTwoThresholds(unittest.TestCase):
    evidence = {"gate_score": -4., "v4_candidate": "A", "v4_capped_agree": True, "v4_verified": None,
                "fixed_candidate": "B", "fixed_capped_pass": True, "fixed_radius_pass": True,
                "fixed_no_a1_pass": False, "enrolled": True, "true": "B"}

    def test_both_boundaries_guard_and_rescue(self):
        def route(**kwargs):
            q = {**self.evidence, **kwargs}
            return decide(q, -6., -3., guard=True, middle="cross_or")[:3]

        self.assertEqual(route(gate_score=-6.1), ("LOW", "PREDICTED_UNKNOWN", None))
        self.assertEqual(route(gate_score=-6.), ("MIDDLE", "KNOWN", "B"))
        self.assertEqual(route(gate_score=-3.), ("HIGH", "KNOWN", "A"))
        self.assertEqual(route(gate_score=-3., v4_capped_agree=False), ("MIDDLE", "KNOWN", "B"))
        self.assertEqual(route(v4_verified="A"), ("MIDDLE", "KNOWN", "A"))
        self.assertEqual(route(fixed_capped_pass=False), ("MIDDLE", "UNCERTAIN", None))
        self.assertEqual(route(gate_score=None), ("NONE", "UNCERTAIN", None))
        self.assertEqual(decide(self.evidence, -6., -3., guard=True, middle="cross_and")[2], None)

    def test_fit_counts_unknowns_per_query_and_never_labels_calibration_known_low(self):
        rows = [{**self.evidence, "gate_score": -7., "enrolled": False},
                {**self.evidence, "gate_score": -5., "enrolled": False},
                {**self.evidence, "gate_score": -4.},
                {**self.evidence, "gate_score": -2., "true": "A"}]
        fitted = fit_policy(rows, 0., guard=True, middle="v4")
        counts = metrics(routed(rows, *fitted, guard=True, middle="v4"))
        self.assertEqual((counts["known_low"], counts["unknown_low"], counts["high_false_accept"], counts["high_correct"]),
                         (0, 2, 0, 1))
        self.assertIsNone(fit_policy(rows[2:], 0., guard=True, middle="v4"))

    def test_bme_rescue_requires_an_identity_change_and_two_fixed_checks(self):
        row = {**self.evidence, "fixed_no_a1_pass": True, "bme_changed_identity": True}
        self.assertEqual(decide(row, -6., -3., guard=True, middle="bme_rescue")[2], "B")
        for key in ("bme_changed_identity", "fixed_no_a1_pass", "fixed_radius_pass"):
            self.assertIsNone(decide({**row, key: False}, -6., -3., guard=True, middle="bme_rescue")[2])


if __name__ == "__main__":
    unittest.main()
