import unittest

import numpy as np

from scripts.benchmark_dsrm_multi_anchor import fuse_scores, scored_row


class MultiAnchorTest(unittest.TestCase):
    def test_energy_and_midpoint_replay_direct_tensor(self):
        rng = np.random.default_rng(41)
        q, r = rng.normal(size=(2, 6, 120))
        hq, hr = rng.normal(size=(2, 6))
        midpoint = (q + q - hq[:, None])/2 - (r + r - hr[:, None])/2

        def rms(delta):
            return -float(np.sqrt(np.mean(delta**2)))

        m, p = rms(q-r), rms((q-hq[:, None])-(r-hr[:, None]))
        f1, f2, penalty = fuse_scores(m, p, hq, hr)
        self.assertAlmostEqual(f1, rms(np.stack((q-r, q-r-(hq-hr)[:, None]))))
        self.assertAlmostEqual(f2, rms(midpoint))
        self.assertAlmostEqual(f1**2 - f2**2, penalty)
        self.assertEqual((f1, f2, penalty), fuse_scores(m, p, hr, hq))
        self.assertEqual(fuse_scores(0, 0, hq, hq), (0., 0., 0.))
        factor = 3.
        np.testing.assert_allclose(fuse_scores(m*factor, p*factor, hq*factor, hr*factor),
                                   (f1*factor, f2*factor, penalty*factor**2))

    def test_invalid_energy_is_rejected(self):
        zero = np.zeros(6)
        with self.assertRaisesRegex(ValueError, "Negative midpoint"):
            fuse_scores(-.1, -.1, np.ones(6), zero)
        with self.assertRaisesRegex(ValueError, "finite"):
            fuse_scores(np.nan, -.1, zero, zero)

    def test_gallery_order_ties_and_unknown_true_score(self):
        outside = {"query": "q", "refs": ["a", "b", "c"], "labels": ["A", "B", "C"], "true": "Other",
                   "enrolled": False, "session": "s", "episode_id": "e", "gallery_hash": "g"}
        row = scored_row(outside, [-.2, -.3, -.9])
        permuted = scored_row({**outside, "labels": ["B", "C", "A"], "refs": ["b", "c", "a"]}, [-.3, -.9, -.2])
        self.assertEqual(row["candidate"], permuted["candidate"])
        self.assertIsNone(row["true_score"])
        self.assertEqual(len(row["scores"]), 3)
        self.assertFalse(row["correct"])
        self.assertIsNone(scored_row(outside, [-.2, -.2, -.9])["candidate"])
        self.assertIsNone(scored_row(outside, [-.2, None, -.9])["maximum"])

    def test_known_wrong_is_not_counted_as_correct(self):
        known = {"query": "q", "refs": ["a", "b", "c"], "labels": ["A", "B", "C"], "true": "A",
                 "enrolled": True, "session": "s", "episode_id": "e", "gallery_hash": "g"}
        wrong = scored_row(known, [-.5, -.1, -.7])
        self.assertFalse(wrong["correct"])
        self.assertAlmostEqual(wrong["separation"], -.4)
