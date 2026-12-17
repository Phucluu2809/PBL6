import unittest

import numpy as np

from scripts.benchmark_primary_gallery_stability import apply, calibrate, leave_one_out


class TestPrimaryGalleryStability(unittest.TestCase):
    def record(self, uuid, scenario, score, *, known=True, route="PRIMARY"):
        return {"uuid": uuid, "scenario": scenario, "enrolled": known, "true": "A" if known else "B", "name": "A",
                "route": route, "gallery_hash": scenario, "evidence": {"v4_pair": score}, "status": "KNOWN"}

    def test_calibration_preserves_original_and_can_trade_one_stress_decision(self):
        original = self.record("1", "original", .8)
        stress = self.record("1", "stress", .6)
        unknown = self.record("2", "stress", .7, known=False)
        groups = {"original": [original], "stress": [stress, unknown]}
        self.assertIsNone(calibrate(groups, "v4_pair")["threshold"])
        fit = calibrate(groups, "v4_pair", allow_stress_loss=True)
        self.assertEqual((fit["threshold"], fit["errors_removed"], fit["known_lost"]), (.8, 1, 1))
        self.assertEqual([r["name"] for r in apply([original, stress, unknown], "v4_pair", .8)], ["A", None, None])

    def test_guard_keeps_rescues_and_treats_missing_support_as_unavailable(self):
        bme = self.record("r", "original", .3, route="BME")
        unknown = self.record("u", "stress", None, known=False)
        self.assertEqual([r["name"] for r in apply([bme, unknown], "v4_pair", .8)], ["A", "A"])

    def test_leave_one_out_excludes_comparisons_without_candidate_or_competitor(self):
        self.assertIsNone(leave_one_out(np.array(["A", "B"]), "A", np.array([.9, .6]), np.array([-.2, -.5]), (-.5, 0.)))
        self.assertEqual(leave_one_out(np.array(["A", "A", "B"]), "A", np.array([.9, .5, .6]),
                                       np.array([-.2, -.3, -.5]), (-.5, 0.)), .5)


if __name__ == "__main__":
    unittest.main()
