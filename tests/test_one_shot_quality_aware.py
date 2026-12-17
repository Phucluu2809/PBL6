import unittest

import numpy as np

from scripts.benchmark_one_shot_quality_aware import common_mask, evaluate, fit_mode, score_pairs
from scripts.benchmark_one_shot_signal_blocks import signal_features


class QualityAwareTest(unittest.TestCase):
    def test_one_weak_channel_preserves_the_other_five(self):
        baseline = np.ones((6, 60))
        exposure = np.full((6, 120), 1.4)
        exposure[2] = 1.
        features, quality = signal_features(baseline, exposure, baseline)
        self.assertIsNone(features["shape"])
        self.assertIsNotNone(features["amplitude"])
        for block in ("shape", "recovery"):
            channels = quality["channel_features"][block]
            self.assertIsNone(channels[2])
            self.assertEqual(sum(value is not None for value in channels), 5)

    def test_four_trials_share_a_mask_and_corresponding_pair_scores(self):
        q = [[0.], [0.], [0.], [0.], [0.], [0.]]
        refs = [[None, [2.], [2.], [2.], [2.], [2.]],
                [[9.], [1.], [1.], [1.], [1.], None],
                [[9.], [3.], [3.], [3.], [3.], [9.]]]
        scales = dict.fromkeys(range(6), np.ones(1))
        mask = common_mask([q, *refs], scales)
        self.assertEqual(mask, (1, 2, 3, 4))
        np.testing.assert_allclose(score_pairs([q, *refs], mask, scales), [-2, -1, -3])
        np.testing.assert_allclose(score_pairs([q, *reversed(refs)], mask, scales), [-3, -1, -2])

    def test_unseen_mask_does_not_inherit_another_masks_threshold(self):
        def row(uid, person, session, enrolled, scores, mask="first"):
            return {"uuid": uid, "true": person, "session": session, "labels": ["A", "B", "C"], "enrolled": enrolled,
                    "fixed_candidate": "A", "mask": mask, "scores": scores}

        calibration = [row("a", "A", "s1", True, [1., .2, .1]), row("b", "B", "s2", True, [.2, 1., .1]),
                       row("x", "X", "s3", False, [.3, .2, .1]), row("y", "Y", "s4", False, [.3, .2, .1])]
        samples = [row("q1", "A", "s5", True, [1., .2, .1], "second"),
                   row("q2", "A", "s5", True, [1., .2, .1])]
        results = dict((group, rows) for group, rows, _ in evaluate({"calibration": calibration, "test": samples}, "F2", "scores"))
        self.assertEqual([r["status"] for r in results["test"]], ["UNCALIBRATED", "KNOWN"])
        counts = fit_mode([(r, None) for r in calibration])
        self.assertFalse(counts["support_ok"])
        self.assertIsNone(counts["cutoffs"])
