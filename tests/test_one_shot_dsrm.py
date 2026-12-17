import unittest

import numpy as np
import torch

from models_v5.benchmark_head_features import features
from scripts.audit_cross_session_signal import domain
from scripts.benchmark_one_shot_dsrm import evaluate, gallery_evidence, oscr, response_levels, rms_matrix


class DirectSensorResponseTest(unittest.TestCase):
    def test_anchor_fallback_log_domain_and_signed_features(self):
        baseline = np.tile(np.arange(60, dtype=float), (6, 1))
        pre = np.full((6, 30), 41.)
        self.assertEqual([x[0] for x in response_levels(baseline, pre)], [44.5, 29.5, 41.])
        self.assertEqual(response_levels(baseline, None)[2][0], 44.5)
        raw = np.full((6, 120), 2.)
        np.testing.assert_allclose(domain(raw)[[0, 1, 2, 3, 5]], 2.)
        np.testing.assert_allclose(domain(raw)[4], np.log(2.))
        raw[4, 0] = 0.
        with self.assertRaisesRegex(ValueError, "positive"):
            domain(raw)
        x = torch.linspace(-1, 1, 120)[None, None, :].expand(1, 6, 120)
        y = features(x).reshape(6, 6)
        self.assertEqual(tuple(y.shape), (6, 6))
        self.assertTrue((y[:, 0] < 0).all())
        np.testing.assert_allclose(y[:, -1], 1., atol=1e-6)
        scores = rms_matrix(torch.cat((x, 2*x)).numpy())
        np.testing.assert_allclose(scores, scores.T)
        np.testing.assert_allclose(scores.diagonal(), 0.)

    def test_permutation_tie_and_missing(self):
        a = gallery_evidence([.1, .6, .3], ["A", "B", "C"])
        b = gallery_evidence([.3, .1, .6], ["C", "A", "B"])
        self.assertEqual(a, b)
        self.assertIsNone(gallery_evidence([.4, .4, .1], ["A", "B", "C"])["candidate"])
        self.assertIsNone(gallery_evidence([.4, None, .1], ["A", "B", "C"]))
        self.assertIsNone(gallery_evidence([.4, .2, .1], ["A", "A", "C"]))

    def test_oscr_batches_ties_and_counts_wrong_known_and_missing(self):
        rows = [{"enrolled": True, "maximum": .8, "correct": True},
                {"enrolled": True, "maximum": .9, "correct": False},
                {"enrolled": False, "maximum": .8, "correct": False},
                {"enrolled": False, "maximum": None, "correct": False}]
        area, points = oscr(rows)
        self.assertAlmostEqual(area, .125)
        self.assertEqual(points[-1], {"fpir": .5, "ccr": .5, "false_accept": 1, "correct": 1})
        self.assertEqual(oscr(rows[:2]), (None, []))

    def test_pair_metrics_deduplicate_repeated_galleries(self):
        row = {"query": "p", "session": "s", "true": "A", "refs": ["a", "b", "c"],
               "labels": ["A", "B", "C"], "scores": [.7, .4, .1], "enrolled": True, "maximum": .7,
               "margin": .3, "gallery_hash": "g", "correct": True, "true_score": .7, "separation": .3}
        outsider = {**row, "query": "q", "true": "Z", "correct": False, "enrolled": False,
                    "true_score": None, "separation": None}
        metrics, _, roc, dominated = evaluate([row, row, outsider])
        self.assertEqual((metrics["pair_genuine"], metrics["pair_impostor"], metrics["known"]), (1, 5, 2))
        self.assertEqual(roc[-1], {"fpir": 1., "known_tpr": 1.})
        self.assertEqual(dominated[0]["unknown_at_least_as_strong"], ["q"])
