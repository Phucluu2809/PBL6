import unittest
from types import SimpleNamespace

import numpy as np

from robonose_s3.open_set import decide
from scripts.benchmark_one_shot_open_set import (
    capped_channel_ablation, configured_evidence, episodes, exposure_shape, fit_cutoffs, pair_evidence,
)


class OneShotTest(unittest.TestCase):
    def test_exposure_shape_discards_channel_offsets_and_gas_gain(self):
        windows = np.array([1., 3., 2., 6.])
        values = np.repeat(np.tile(windows, (6, 1)), 30, axis=1)
        values[4] = np.exp(values[4])
        shifted = values.copy()
        shifted[[0, 1, 2, 3, 5]] += 20
        shifted[4] *= 3
        np.testing.assert_allclose(exposure_shape(values), np.tile([2., -1., 4.], (6, 1)))
        np.testing.assert_allclose(exposure_shape(shifted), exposure_shape(values))
        shifted[4, 0] = 0
        with self.assertRaisesRegex(ValueError, "positive"):
            exposure_shape(shifted)

    def test_channel_ablation_drops_only_the_named_capped_component(self):
        squared = np.array([[4., 16., 0., 0., 0., 0.]])
        scores = capped_channel_ablation(squared, [1., 9., 1., 1., 1., 1.])
        self.assertEqual(scores["capped_without_a0"], [-3.])
        self.assertEqual(scores["capped_without_a1"], [-1.])
        self.assertAlmostEqual(scores["capped_without_rh"][0], -np.sqrt(10.))

    def test_fixed_selector_is_verified_without_falling_back_to_second_identity(self):
        row = SimpleNamespace(labels=("A", "B", "C"))
        entry = ({}, (row, {}, {}), {"fixed_raw": [.8, .6, .4], "capped": [.3, .9, .2]})
        evidence = configured_evidence(entry, "fixed_raw", "capped")
        self.assertEqual(evidence.proposal, "A")
        self.assertAlmostEqual(evidence.margin, -.6)
        self.assertEqual(decide(evidence, .5, .1), ("UNCERTAIN", None))

    def test_verify_all_is_order_invariant_and_rejects_ties(self):
        a = pair_evidence(("A", "B", "C"), (.7, .4, .1), rerank=True)
        b = pair_evidence(("C", "A", "B"), (.1, .7, .4), rerank=True)
        self.assertEqual(a, b)
        self.assertEqual(decide(a, .6, .2), ("KNOWN", "A"))
        tie = pair_evidence(("A", "B", "C"), (.7, .7, .1), rerank=True)
        self.assertEqual(decide(tie, .6, 0), ("UNCERTAIN", None))
        self.assertIsNone(pair_evidence(("A", "B", "C"), (float("nan"), .4, .1), rerank=True))
        self.assertIsNone(pair_evidence(("A", "A", "C"), (.7, .4, .1), rerank=True))

    def test_calibration_requires_useful_and_zero_wrong_known(self):
        def sample(enrolled, truth, values):
            return {"enrolled": enrolled, "true": truth}, pair_evidence(("A", "B", "C"), values, rerank=True)

        known = sample(True, "A", (.8, .3, .2))
        stranger = sample(False, "Z", (.7, .3, .2))
        wrong = sample(True, "B", (.9, .8, .4))
        cutoff = fit_cutoffs([known, stranger, wrong], 0.)
        self.assertEqual(decide(known[1], *cutoff), ("KNOWN", "A"))
        self.assertIsNone(decide(stranger[1], *cutoff)[1])
        self.assertIsNone(decide(wrong[1], *cutoff)[1])
        self.assertIsNone(fit_cutoffs([stranger], 0.))

    def test_demo_keeps_same_three_people_for_outsider_replay(self):
        info = [("a", "A", 10, "A_dangky_01"), ("b", "B", 11, "B_dangky_01"),
                ("c", "C", 12, "C_dangky_01"), ("k", "A", 13, "A_xacminh_01"), ("u", "Z", 9, "Z")]
        trials = [SimpleNamespace(id=uid, label=label, day="2026-12-04", session="session")
                  for uid, label, _, _ in info]
        metadata = {uid: {"name": name, "started_at": f"2026-12-04T{hour:02d}:00:00+07:00",
                          "started_mono_s": 0., "finished_mono_s": 240.}
                    for uid, _, hour, name in info}
        same, earlier = list(episodes(trials, metadata))
        self.assertEqual(same[1], earlier[1])
        self.assertEqual(same[1], (0, 1, 2))
        self.assertTrue(same[2][0][1])
        self.assertFalse(earlier[2][0][1])
