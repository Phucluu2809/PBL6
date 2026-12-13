import unittest

import numpy as np

from scripts.benchmark_robust_ensemble import (
    GALLERY_PRIOR, MAX_LOG_CHANGE, bme_candidate, cap_a1, promote, weights_for,
)


class TestRobustEnsemble(unittest.TestCase):
    def test_bme_requires_a_shared_winner_and_a_bme_rank_flip(self):
        dist = np.zeros((3, 6))
        dist[:, 0] = [3., 1., 2.]
        dist[:, 4] = [0., 5., 4.]
        self.assertEqual(bme_candidate(np.array([.5, .3, .1]), dist, [True, True, True]), 0)
        self.assertIsNone(bme_candidate(np.array([.3, .5, .1]), dist, [True, True, True]))
        self.assertIsNone(bme_candidate(np.array([.5, .5, .1]), dist, [True, True, True]))
        self.assertIsNone(bme_candidate(np.array([.5, .3, .1]), dist, [False, True, True]))
        self.assertIsNone(bme_candidate(np.array([.5, .3, .1]), dist, [True, False, False]))

    def test_a1_contributes_at_most_half_of_capped_squared_distance(self):
        dist = np.array([[5., 30., 0., 0., 0., 0.], [5., 1., 0., 0., 0., 0.]])
        np.testing.assert_allclose(cap_a1(dist) ** 2, [10., 6.])

    def test_override_only_promotes_the_chosen_candidate(self):
        base = np.array([2., 0., 1.])
        np.testing.assert_array_equal(promote(base, None), base)
        actual = promote(base, 1)
        self.assertEqual(actual.argmax(), 1)
        np.testing.assert_array_equal(actual[[0, 2]], base[[0, 2]])

    def test_gate_has_bounded_weight_ratios_relative_to_prior(self):
        state = {"center": [0.], "scale": [1.], "weight": [[100.], [-100.], [0.]], "bias": [0., 0., 0.]}
        ratio = weights_for(state, np.array([12.])) / GALLERY_PRIOR
        self.assertLessEqual(ratio.max() / ratio.min(), np.exp(2 * MAX_LOG_CHANGE) + 1e-8)


if __name__ == "__main__":
    unittest.main()
