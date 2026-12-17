import unittest

import numpy as np

from scripts.audit_dsrm_anchor_components import components, distance_parts, frozen_ccr_macro
from scripts.prepare_dsrm_pilot import check_pilot, plan_pilot


class AnchorAuditTest(unittest.TestCase):
    def test_level_and_dynamics_reconstruct_and_only_level_changes(self):
        shape = np.tile(np.linspace(-1, 1, 120), (6, 1))
        offsets = np.arange(6, dtype=float)
        query = shape + offsets[:, None]
        lm, lp, v, dm, dp, error, invariant = distance_parts(query, np.zeros_like(query), offsets, np.zeros(6))
        np.testing.assert_allclose(lm, offsets**2, atol=1e-14)
        np.testing.assert_allclose(lp, np.zeros(6), atol=1e-14)
        np.testing.assert_allclose(dm, lm+v)
        np.testing.assert_allclose(dp, v)
        self.assertLess(max(error, invariant), 1e-12)
        order = [5, 2, 4, 0, 1, 3]
        np.testing.assert_allclose(components(query[order])[0], lm[order], atol=1e-14)
        with self.assertRaises(ValueError):
            components(query[:, :-1])
        query[0, 0] = np.nan
        with self.assertRaises(ValueError):
            components(query)

    def test_uses_existing_curve_point_and_weights_raw_not_situations(self):
        rows = [{"query": "a", "enrolled": True, "correct": True, "maximum": 2.},
                {"query": "a", "enrolled": True, "correct": False, "maximum": 1.},
                {"query": "b", "enrolled": True, "correct": True, "maximum": 1.},
                {"query": "u", "enrolled": False, "correct": False, "maximum": 1.}]
        self.assertEqual(frozen_ccr_macro(rows, {"correct": 2, "false_accept": 1}),
                         {"correct_raw_balanced": 1.5, "false_raw_balanced": 1.,
                          "known_raw": 2, "unknown_raw": 1})
        with self.assertRaisesRegex(ValueError, "disagrees"):
            frozen_ccr_macro(rows, {"correct": 2, "false_accept": 0})


class PilotPlanTest(unittest.TestCase):
    def test_order_has_fixed_gallery_repeats_and_blank_controls(self):
        plan = plan_pilot("TEST01", "holdout", 42)
        self.assertEqual(plan, plan_pilot("TEST01", "holdout", 42))
        self.assertEqual(len(plan["slots"]), 33)
        for day in (1, 2):
            rows = [s for s in plan["slots"] if s["day"] == day]
            self.assertEqual([s["blank_position"] for s in rows if s["role"] == "blank"],
                             ["before", "mid_after_recovery", "after"])
            refs = [s for s in rows if s["role"] == "reference"]
            self.assertEqual(len(refs), 3 if day == 1 else 0)
            roles = [s["role"] for s in rows if s["role"] in ("known", "unknown")]
            self.assertEqual(roles.count("known"), 6)
            self.assertEqual(roles.count("unknown"), 6)
            self.assertTrue(all(a != b for a, b in zip(roles, roles[1:])))
        result = check_pilot(plan, {"slots": {}}, {})
        self.assertEqual(result["status"], "BLOCKED_REAL_ACQUISITION")
        self.assertEqual(result["gallery"], {})

    def test_simulated_trial_cannot_be_marked_collected(self):
        plan = plan_pilot("DEV01", "development", 42)
        slot = plan["slots"][0]["slot"]
        result = check_pilot(plan, {"slots": {slot: {"uuid": "test", "raw_sha256": "unused"}}},
                             {"test": (None, {"trial_id": "test", "mode": "EMULATED"})})
        self.assertEqual(result["status"], "INCOMPLETE_OR_INVALID_EXPORTS")
        self.assertIn("hardware", result["slots"][0]["errors"][0])
