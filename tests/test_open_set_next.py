from types import SimpleNamespace
import unittest

import numpy as np

from scripts.benchmark_open_set_next import (
    Rule, candidate_order, channel_scores, check_unique_trials, decide_row, find_cutoffs,
    fit_channel_radius, gallery_scenarios, score_vector, summarize,
)
from scripts.benchmark_three_model_ensemble import Case


def row(scores, enrolled=True, people=("A", "B"), order=("A", "B")):
    return SimpleNamespace(scores=scores, enrolled=enrolled, people=people, candidates={"s": order}, label="A")


class TestOpenSetNext(unittest.TestCase):
    def test_joint_cutoffs_and_reject_all(self):
        known = row({"a": (1., 0.), "b": (3., 0.)})
        unknown = row({"a": (2., 0.), "b": (1., 0.)}, enrolled=False)
        for mode in ("or", "and"):
            rule = Rule(("a", "b"), mode)
            cutoffs = find_cutoffs([known, unknown], "s", rule, 0.)
            self.assertEqual(decide_row(known, "s", rule, cutoffs), ("KNOWN", "A"))
            self.assertNotEqual(decide_row(unknown, "s", rule, cutoffs)[0], "KNOWN")
        self.assertIsNone(find_cutoffs([known], "s", rule, 0.))

    def test_radius_shrinkage_caps_and_missing_identity_fallback(self):
        trials = [SimpleNamespace(label=p, day=str(i), session=str(i))
                  for i, p in enumerate(("A", "A", "B", "B"))]
        residual = np.zeros((4, 4, 6))
        residual[0, 1] = 2.
        residual[2, 3] = 6.
        common, radii, caps, counts = fit_channel_radius(trials, residual, range(4))
        np.testing.assert_allclose(common, 4.)
        np.testing.assert_allclose(radii["A"], 10 / 3)
        np.testing.assert_allclose(radii.get("new", common), 4.)
        self.assertEqual(counts, {"A": 2, "B": 2})
        raw, capped, changed = channel_scores(np.full((1, 6), 20.), common[None], caps)
        self.assertGreater(capped[0], raw[0])
        self.assertEqual(changed[0], 6)

    def test_identity_margin_tie_and_empty_gallery(self):
        example = row({"a": (.5, 1.)})
        self.assertEqual(score_vector(example, Rule(("a",), margin=True), "A"), (.5, -.5))
        self.assertEqual(candidate_order(np.array([.99, .95, .8]), ("A", "A", "B")), ("A", "B"))
        self.assertEqual(candidate_order(np.array([.99, .99, .8]), ("A", "A", "B")), ())
        self.assertEqual(decide_row(row({}, people=(), order=()), "s", Rule(("a",)), (.5,)),
                         ("EMPTY_GALLERY", None))
        self.assertEqual(decide_row(row({}, people=("A",), order=("A",)), "s", Rule(("a",)), (.5,)),
                         ("UNCERTAIN", None))

    def test_missing_identity_removes_all_references_and_held_sessions(self):
        trials = [SimpleNamespace(id=str(i), label=p, day=d, session=s, raw_hash=f"raw-{i}")
                  for i, (p, d, s) in enumerate((("A", "test", "test"), ("A", "fit", "a"),
                     ("A", "fit", "a2"), ("B", "fit", "b"), ("C", "fit", "c"), ("B", "fit", "test")))]
        check_unique_trials(trials)
        calibration, excluded = gallery_scenarios(SimpleNamespace(trials=trials),
                                                   [Case(0, (1, 2, 3, 4, 5), "test")], {"fit"}, {"test"})
        self.assertEqual([(c.gallery, e) for c, e in calibration], [((1, 2, 3, 4), True), ((3, 4), False)])
        self.assertFalse(excluded)
        trials[-1].raw_hash = trials[0].raw_hash
        with self.assertRaises(ValueError):
            check_unique_trials(trials)
        trials[-1].raw_hash = "unique"
        trials[-1].id = trials[0].id
        with self.assertRaises(ValueError):
            check_unique_trials(trials)

    def test_multicandidate_conflict_and_query_metrics(self):
        rule = Rule(("a",))
        conflict = row({"a": (2., 2.)}, enrolled=False)
        no_candidate = row({"a": (2., 2.)}, order=())
        self.assertEqual(decide_row(conflict, "s", rule, (1.,), k=2), ("UNCERTAIN", None))
        self.assertEqual(decide_row(conflict, "s", rule, (1.,), k=1), ("KNOWN", "A"))
        metrics = summarize([conflict, no_candidate], "s", rule, (1.,), k=2)
        self.assertEqual((metrics["known"], metrics["unknown"], metrics["unknown_false_accept"],
                          metrics["no_candidate"]), (1, 1, 0, 1))
