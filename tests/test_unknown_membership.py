from types import SimpleNamespace
import unittest

import numpy as np

from scripts.benchmark_three_model_ensemble import Case
from scripts.benchmark_unknown_membership import (
    fit_policy, memberships, novel_cases, outcomes, prototypes, shrink_covariance, system_decision,
)


class TestUnknownMembership(unittest.TestCase):
    def test_veto_requires_candidate_to_be_uniquely_supported(self):
        self.assertEqual(system_decision("A", ("B",), True, mode="veto"), ("UNCERTAIN", None))
        self.assertEqual(system_decision("A", ("A", "B"), True, mode="veto"), ("UNCERTAIN", None))
        self.assertEqual(system_decision("A", ("A",), False, mode="veto"), ("UNCERTAIN", None))
        self.assertEqual(system_decision("A", ("A",), True, mode="veto"), ("KNOWN", "A"))
        self.assertEqual(system_decision("A", (), True, mode="veto"), ("UNKNOWN", None))
        self.assertEqual(system_decision("A", ("A",), True, mode="detector"), ("MEMBER_EVIDENCE", None))

    def test_memberships_respects_threshold_and_empty_gallery(self):
        self.assertEqual(memberships({"A": .5, "B": .4}, .5), ("A",))
        self.assertEqual(memberships({}, .5), ())
        self.assertEqual(memberships({"A": .5}, None), ())

    def test_session_prototype_balances_counts_and_excludes_query(self):
        trials = [SimpleNamespace(label="A", session=s) for s in ("query", "one", "one", "two")]
        features = np.array([[99.], [0.], [2.], [5.]])
        session = prototypes(trials, features, (1, 2, 3))
        np.testing.assert_allclose([p[0] for p, _ in session["A"]], [1., 5.])
        merged = prototypes(trials, features, (1, 2, 3), per_session=False)
        np.testing.assert_allclose(merged["A"][0][0], [3.])
        self.assertNotIn(0, merged["A"][0][1])

    def test_singular_covariance_is_solvable(self):
        covariance = shrink_covariance(np.zeros((3, 6)), [1., 1., 1.], .75)
        assert np.isfinite(np.linalg.solve(covariance, np.ones(6))).all()
        self.assertGreater(np.linalg.eigvalsh(covariance).min(), 0.)

    def test_unknown_only_requires_absent_identity_and_other_sessions(self):
        trials = [SimpleNamespace(label=p, day=d, session=s) for p, d, s in
                  (("A", "test", "t"), ("B", "fit", "b"), ("C", "fit", "c"),
                   ("A", "fit", "t"), ("D", "test", "t"))]
        inputs = SimpleNamespace(trials=trials,
                                 protocols={"december_cross": [Case(0, (1, 2, 3, 4), "old")]})
        self.assertEqual([c.gallery for c in novel_cases(inputs, "test")], [(1, 2)])
        trials[3].session = "unheld"
        self.assertEqual(novel_cases(inputs, "test"), [])

    def test_or_control_calibrates_without_a_membership_gate(self):
        searches = [SimpleNamespace(row=SimpleNamespace(enrolled=enrolled, label="A", people=("A", "B"),
                                                        candidates={"s": ("A",)},
                                                        scores={"no_a1": (score, 0.), "radius": (score, 0.)}))
                    for enrolled, score in ((True, 3.), (False, 1.))]
        anchors = {"no_a1": (0., 0.), "radius": (0., 0.)}
        scales = {"no_a1": (1., 1.), "radius": (1., 1.)}
        cutoffs = fit_policy(searches, "s", None, "margin_or", anchors, scales, 0., "margin")
        self.assertEqual(cutoffs, (None, 3.))
        self.assertEqual([r[0] for r in outcomes(searches, "s", None, "margin_or",
                                                anchors, scales, cutoffs, mode="margin")], ["KNOWN", "UNCERTAIN"])
