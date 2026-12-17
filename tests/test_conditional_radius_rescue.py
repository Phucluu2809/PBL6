import unittest

from scripts.benchmark_conditional_radius_rescue import apply, calibrate, margin_case


class TestConditionalRadius(unittest.TestCase):
    evidence = {"gallery": ["r"], "identities": ["A", "B"], "v4_candidate": "A", "v4_verified": None,
                "v4_status": "UNCERTAIN", "primary_evidence": {"capped": (-4., -.5)},
                "fixed_candidate": "B", "fixed_before_bme": "A", "bme_changed_identity": True,
                "fixed_evidence": {"capped": (-3., .2), "radius": (-.3, -.02), "no_a1": (-3., .2)},
                "fixed_capped_pass": True, "fixed_no_a1_pass": True, "fixed_radius_pass": False}
    cuts = {"radius": (-.4, 0.)}

    def test_radius_margin_is_the_only_relaxed_condition(self):
        row = self.evidence
        self.assertEqual(margin_case(row, self.cuts), (.02, "radius_margin_only"))
        farther = {**row, "fixed_evidence": {**row["fixed_evidence"], "radius": (-.5, -.01)}}
        self.assertEqual(margin_case(farther, self.cuts), (None, "radius_absolute_failed"))
        for k, v in (("v4_verified", "A"), ("bme_changed_identity", False), ("fixed_capped_pass", False),
                     ("fixed_no_a1_pass", False), ("fixed_radius_pass", True)):
            self.assertIsNone(margin_case({**row, k: v}, self.cuts)[0])
        self.assertIsNone(margin_case(row, {"radius": None})[0])

    def test_calibration_requires_positive_negative_and_keeps_boundary_strict(self):
        genuine = {"enrolled": True, "true": "B", "fixed_candidate": "B", "radius_margin_deficit": .02}
        later = {**genuine, "radius_margin_deficit": .03}
        impostor = {**genuine, "enrolled": False, "radius_margin_deficit": .03}
        self.assertEqual(calibrate([genuine, later, impostor])[0], .02)
        self.assertIsNone(calibrate([genuine])[0])
        self.assertIsNone(calibrate([later, impostor])[0])
        known_wrong = {**genuine, "true": "A", "radius_margin_deficit": .01}
        self.assertIsNone(calibrate([genuine, known_wrong])[0])

    def test_fallback_keeps_r1_and_accepts_at_exact_tolerance(self):
        row = {**self.evidence, "radius_margin_deficit": .02,
               "r1_decision": ("UNCERTAIN", "BME", None, "alternative_verify_fail")}
        self.assertIsNone(apply([row])[0]["name"])
        self.assertIsNone(apply([row], .019)[0]["name"])
        self.assertEqual(apply([row], .02)[0]["name"], "B")
        self.assertEqual(apply([row], diagnostic=True)[0]["name"], "B")
        self.assertIsNone(apply([{**row, "radius_margin_deficit": None}], diagnostic=True)[0]["name"])


if __name__ == "__main__":
    unittest.main()
