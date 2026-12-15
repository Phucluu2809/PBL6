import unittest
from types import SimpleNamespace
from unittest.mock import patch

import numpy as np

from robonose_s3.open_set import decide, identity_evidence
from scripts.benchmark_open_set import build_searches, reference_evidence
from scripts.benchmark_open_set_amev import band_dtw, shape_similarity
from scripts.benchmark_three_model_ensemble import Case


class OpenSetTest(unittest.TestCase):
    def test_margin_compares_distinct_people(self):
        evidence = identity_evidence(["A", "A", "B"], [1.2, 1.19, .7], 1)
        self.assertAlmostEqual(evidence.margin, .5)
        self.assertEqual(decide(evidence, 1., .4), ("KNOWN", "A"))

    def test_promoted_candidate_cannot_borrow_rivals_evidence(self):
        evidence = identity_evidence(["A", "B"], [.6, 1.3], 0)
        self.assertEqual(decide(evidence, 1., .1), ("UNCERTAIN", None))
        self.assertEqual(decide(evidence, .5, 0.), ("UNCERTAIN", None))

    def test_weak_gallery_is_unknown_even_with_large_margin(self):
        evidence = identity_evidence(["A", "B"], [.2, -3.], 0)
        self.assertEqual(decide(evidence, 1., .1), ("UNKNOWN", None))

    def test_tie_and_insufficient_distinct_people(self):
        evidence = identity_evidence(["A", "B"], [1.2, 1.2], None)
        self.assertEqual(decide(evidence, 1., .1), ("UNCERTAIN", None))
        with self.assertRaises(ValueError):
            identity_evidence(["A", "A"], [1., .8], 0)

    def test_top_two_mean_and_model_margins_use_the_proposed_person(self):
        mean, features = reference_evidence(
            ["A", "A", "B"], [1.8, .2, 1.2],
            [[.9, .2, -5.], [.1, .3, -6.], [.8, .7, -4.]], 0,
        )
        self.assertEqual(mean.proposal, "A")
        self.assertAlmostEqual(mean.proposed_score, 1.)
        self.assertAlmostEqual(mean.margin, -.2)
        self.assertAlmostEqual(dict(features)["A"][3], .1)
        self.assertAlmostEqual(dict(features)["A"][4], -.4)

    def test_native_rankers_use_their_own_columns_and_remove_unknown_identity(self):
        trials = [SimpleNamespace(id=str(i), label=label, day="day", session=str(i))
                  for i, label in enumerate(("A", "A", "B", "C"))]
        matrix = np.zeros((4, 4, 3))
        matrix[0, 1:] = [[.9, .1, -5.], [.8, .9, -6.], [.7, .8, -3.]]
        # Use the existing Fixed Z preset contract with a synthetic scorer.
        bundles = {"fixed_bme": {"fixed": ([0., 0., 0.], [1., 1., 1.])}}
        with patch("scripts.benchmark_open_set.score_case",
                   side_effect=lambda _inputs, case, *_: {"fixed_bme": (np.arange(len(case.gallery)), {})}):
            rows = build_searches(SimpleNamespace(trials=trials), (matrix,), bundles,
                                  [Case(0, (1, 2, 3), "test")], {"day"}, include_base_models=True)
        self.assertEqual([rows[m][0].evidence.proposal for m in ("v3", "v4", "features36")], ["A", "B", "C"])
        self.assertEqual([rows[m][1].evidence.proposal for m in ("v3", "v4", "features36")], ["B", "B", "C"])

    def test_pearson_is_invariant_to_positive_affine_change(self):
        x = np.array([[0., 1., 3., 2.]])
        scores = shape_similarity(np.stack([x, 2 * x + 5, -x]))
        np.testing.assert_allclose(scores[0], [1., 1., -1.])

    def test_dtw_without_warp_matches_aligned_distance(self):
        x = np.array([[[0., 1., 2.]], [[0., 2., 2.]]])
        scores = band_dtw(x, radius=0)
        np.testing.assert_allclose(np.diag(scores), [0., 0.])
        self.assertAlmostEqual(scores[0, 1], -np.sqrt(1 / 3))
