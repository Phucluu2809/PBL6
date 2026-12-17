import unittest

import numpy as np

from scripts.benchmark_one_shot_open_set import pair_evidence
from scripts.benchmark_one_shot_signal_blocks import fit_block, phase, signal_features


class SignalBlocksTest(unittest.TestCase):
    def test_signed_response_and_recovery_use_same_exposure_amplitude(self):
        baseline = np.ones((6, 60))
        exposure = np.repeat(baseline, 2, axis=1)
        exposure[:4] += .1
        exposure[4] *= np.exp(-.2)
        exposure[5] += .3
        features, audit = signal_features(baseline, exposure, baseline)
        self.assertTrue(all(audit["shape_channels_valid"]))
        np.testing.assert_allclose(features["amplitude"][4], [-.2, -.2])
        np.testing.assert_allclose(features["shape"][4], [-1.] * 4)
        np.testing.assert_allclose(features["recovery"], 0.)
        exposure[4, 0] = 0.
        with self.assertRaisesRegex(ValueError, "positive"):
            signal_features(baseline, exposure)

    def test_weak_channel_and_missing_recovery_remain_unavailable(self):
        baseline = np.ones((6, 60))
        exposure = np.ones((6, 120))
        features, _ = signal_features(baseline, exposure)
        self.assertIsNotNone(features["amplitude"])
        self.assertIsNone(features["shape"])
        self.assertIsNone(features["recovery"])
        scores, cfg = fit_block([np.array([[1.]]), np.array([[2.]]), None], [0, 1], .05)
        self.assertEqual(cfg["fit_count"], 2)
        self.assertTrue(np.allclose(scores, scores.T, equal_nan=True))
        self.assertIsNone(pair_evidence(("A", "B", "C"), scores[0], rerank=True))

    def test_route_and_timing_checks(self):
        rows = [{"phase": "RECOVERY", "mono_s": 0, "air_path_commanded": "SAMPLE"},
                {"phase": "RECOVERY", "mono_s": 1, "air_path_commanded": "SAMPLE"}]
        with self.assertRaisesRegex(ValueError, "route must be"):
            phase(rows, "RECOVERY", 2, "FILTERED_AIR")
        rows[1]["mono_s"] = 2
        with self.assertRaisesRegex(ValueError, "uniformly sampled"):
            phase(rows, "RECOVERY", 2, "FILTERED_AIR")
