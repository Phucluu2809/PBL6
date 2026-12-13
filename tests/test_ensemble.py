import numpy as np
import pytest

from robonose_s3.ensemble import fuse, midranks, normalize
from scripts.ensemble_weight_grid import PERCENTAGES, query_results


def test_hand_calculated_example_uses_negative_euclidean():
    scores = [[.8, .6, -6], [.7, .9, -2], [.2, .3, -10]]
    vote, winners, state = fuse(scores, "vote")
    np.testing.assert_allclose(vote, [1 / 3, 2 / 3, 0])
    assert winners == [1] and state == "CONSENSUS"
    rrf, winners, state = fuse(scores, "rrf", k=60)
    np.testing.assert_allclose(rrf, [(1 / 61 + 2 / 62) / 3, (2 / 61 + 1 / 62) / 3, 1 / 63])
    assert winners == [1] and state == "RANKED"
    combined, winners, _ = fuse(scores, "gallery_minmax")
    np.testing.assert_allclose(combined, [2 / 3, 17 / 18, 0])
    assert winners == [1]


def test_vote_abstains_at_member_ties_and_requires_majority():
    split = [[1, 0, 0], [0, 1, 0], [0, 0, 1]]
    votes, winners, state = fuse(split, "vote")
    np.testing.assert_allclose(votes, np.ones(3) / 3)
    assert winners == [] and state == "NO_CONSENSUS"

    near_tie = [[1, 1, 1], [1 - 1e-8, 0, 0]]
    votes, winners, state = fuse(near_tie, "vote")
    np.testing.assert_allclose(votes, [2 / 3, 0])
    assert winners == [0] and state == "CONSENSUS"


def test_midrank_groups_against_the_best_score_and_is_permutation_invariant():
    near_tie = np.array([1.0, 1 - 7e-7, 1 - 1.4e-6])
    np.testing.assert_allclose(midranks(near_tie), [1.5, 1.5, 3])
    scores = np.array([[.8, .1, -3], [.4, .9, -2], [.4, .5, -1]])
    original, _, _ = fuse(scores, "borda")
    perm = [2, 0, 1]
    changed, _, _ = fuse(scores[perm], "borda")
    np.testing.assert_allclose(changed, original[perm])


def test_fixed_zscore_is_independent_of_other_candidate_rows():
    scores = [[.8, .6, -6], [.7, .9, -2]]
    extended = [*scores, [.1, .5, -8]]
    calibration = ([.3, .3, -3], [.5, .5, 3])
    before, _, _ = fuse(scores, "fixed_zscore", calibration=calibration)
    after, _, _ = fuse(extended, "fixed_zscore", calibration=calibration)
    np.testing.assert_allclose(before, after[:2])
    assert not np.allclose(normalize(np.array(scores), "gallery_minmax"),
                           normalize(np.array(extended), "gallery_minmax")[:2])


def test_constant_columns_and_one_candidate_do_not_produce_false_winner():
    z, winners, state = fuse([[1, 1, -4], [1, 1, -4]], "gallery_minmax")
    np.testing.assert_allclose(z, [0, 0])
    assert winners == [0, 1] and state == "TIED"
    for method in ("vote", "rrf", "borda", "gallery_minmax"):
        _, winners, state = fuse([[.5, .3, -2]], method)
        assert winners == [] and state == "INSUFFICIENT_COMPETITION"


def test_invalid_score_and_calibration_are_rejected():
    with pytest.raises(ValueError):
        fuse([[1, 1, float("nan")]], "vote")
    with pytest.raises(ValueError):
        fuse([[1, 1, -2]], "rrf", weights=(.2, .1, .4))
    with pytest.raises(ValueError):
        fuse([[1, 1, -2]], "fixed_zscore")
    with pytest.raises(ValueError):
        fuse([[1, 1, -2]], "fixed_zscore", calibration=([0, 0, 0], [1, 0, 1]))


def test_percentage_grid_covers_all_integer_splits_once():
    assert len(PERCENTAGES) == 5151
    assert len(np.unique(PERCENTAGES, axis=0)) == 5151
    assert np.all(PERCENTAGES >= 0)
    assert np.all(PERCENTAGES.sum(axis=1) == 100)


def test_weight_grid_reproduces_midrank_for_near_ties():
    scores = np.array([[1, .09, 1], [1 - 7e-7, .1, 1 - 1.4e-6], [1 - 1.4e-6, .2, 1 - 7e-7], [.5, .0, .7]])
    positive = np.array([False, True, True, False])
    hits, reciprocal, coverage = query_results(scores, positive)
    expected = [midranks(column) for column in scores.T]
    np.testing.assert_array_equal(hits, [np.any(r[positive] == 1) for r in expected])
    np.testing.assert_array_equal(coverage, [np.any(r == 1) for r in expected])
    np.testing.assert_allclose(reciprocal, [1 / r[positive].min() for r in expected])
