import unittest
from types import SimpleNamespace

from scripts.benchmark_adaptive_candidate_rescue import alternative, apply_policy, fit_guard, rescue, seeded_gallery
from scripts.benchmark_three_model_ensemble import Case


class TestAdaptiveRescue(unittest.TestCase):
    example = {"uuid": "q", "true": "B", "enrolled": True, "session": "s", "gallery": ["r"],
               "identities": ["A", "B", "C"], "v4_candidate": "A", "v4_verified": None, "v4_status": "UNCERTAIN",
               "primary_evidence": {"capped": [-4., -.5]}, "primary_reject": "margin_fail", "primary_oracle": "B",
               "gallery_candidate": "B", "fixed_candidate": "B", "fixed_before_bme": "A",
               "bme_changed_identity": True, "bme_reference_changed": True,
               "fixed_evidence": {j: [-3., .5] for j in ("capped", "radius", "no_a1")},
               "fixed_capped_pass": True, "fixed_radius_pass": True, "fixed_no_a1_pass": True,
               "slack": .2, "delta": .3}

    def test_primary_and_qc_precede_alternative(self):
        row = self.example
        self.assertEqual(rescue({**row, "v4_verified": "A"}, "R1")[1:3], ("PRIMARY", "A"))
        self.assertEqual(rescue(row, "R1", qc_ok=False)[0], "INVALID")
        self.assertEqual(rescue(row, "R1", compatible=False)[0], "UNCALIBRATED")
        self.assertEqual(rescue({**row, "gallery": []}, "R1")[0], "EMPTY_GALLERY")
        self.assertIsNone(rescue({**row, "primary_evidence": {"capped": None}}, "R1")[2])
        self.assertIsNone(rescue({**row, "fixed_evidence": {**row["fixed_evidence"], "capped": None}}, "R1")[2])

    def test_bme_identity_and_single_alternative(self):
        row = self.example
        self.assertEqual(rescue(row, "R1")[1:3], ("BME", "B"))
        no_change = {**row, "fixed_before_bme": "B", "bme_changed_identity": False}
        self.assertIsNone(alternative(no_change))
        self.assertEqual(alternative(no_change, cross_selector=True), "CROSS_SELECTOR")
        self.assertEqual(rescue(no_change, "R3", .1)[1:3], ("CROSS_SELECTOR", "B"))
        self.assertIsNone(rescue(no_change, "R3")[2])
        self.assertEqual(rescue({**row, "fixed_radius_pass": False}, "R3", .1)[1:3], ("BME", None))
        self.assertIsNone(rescue({**row, "fixed_candidate": "A"}, "R3", .1)[2])

    def test_veto_subset_and_calibration(self):
        row = self.example
        unknown = {**row, "uuid": "l", "enrolled": False, "true": "X", "slack": .05}
        self.assertIsNone(rescue(row, "R2a", .21)[2])
        self.assertEqual(rescue(row, "R2a", .2)[2], "B")
        self.assertIsNone(rescue(row, "R2b", .31)[2])
        cutoff, _ = fit_guard([row, unknown], "R2a", 0.)
        trace = apply_policy([row, unknown], "R2a", cutoff)
        self.assertEqual([r["name"] for r in trace], ["B", None])
        self.assertIsNone(fit_guard([row], "R2a", 0.)[0])

    def test_seeded_gallery_never_reintroduces_identity(self):
        trials = [SimpleNamespace(id=f"u{i}", label=label, session=f"s{i}")
                  for i, label in enumerate("AAABBBCCCDDD")]
        inputs = SimpleNamespace(trials=trials)
        known = seeded_gallery(inputs, Case(0, tuple(range(1,12)), "cross"), True, 3, 2, 11)
        unknown = seeded_gallery(inputs, Case(0, tuple(range(3,12)), "cross"), False, 3, 2, 11)
        self.assertEqual(len(known.gallery), len(unknown.gallery))
        self.assertTrue(any(trials[j].label == "A" for j in known.gallery))
        self.assertTrue(all(trials[j].label != "A" for j in unknown.gallery))
        self.assertNotIn(0, known.gallery)


if __name__ == "__main__":
    unittest.main()
