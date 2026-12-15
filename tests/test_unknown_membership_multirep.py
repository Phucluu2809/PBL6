from types import SimpleNamespace
import unittest

from scripts.benchmark_three_model_ensemble import Case
from scripts.benchmark_unknown_membership_multirep import combine_identity_scores, restrict_gallery, veto_rule


class TestMembershipMultirep(unittest.TestCase):
    def test_fusion_never_mixes_three_different_identities(self):
        scales = dict.fromkeys(("v3", "v4", "f36"), (0., 1.))
        mean, conservative = combine_identity_scores({"A": 1., "B": 0.}, {"A": 0., "B": 1.},
                                                     {"A": 0., "B": 1.}, scales)
        self.assertEqual(mean, {"A": .25, "B": .75})
        self.assertEqual(conservative, {"A": 0., "B": .5})
        with self.assertRaises(ValueError):
            combine_identity_scores({"A": 1.}, {"B": 1.}, {"A": 1.}, scales)

    def test_vetoes_have_distinct_meanings(self):
        self.assertTrue(veto_rule("gallery_pass", "A", ("B",)))
        self.assertFalse(veto_rule("candidate_pass", "A", ("B",)))
        self.assertTrue(veto_rule("candidate_pass", "A", ("A", "B")))
        self.assertFalse(veto_rule("candidate_unique", "A", ("A", "B")))

    def test_gallery_subsample_preserves_known_and_disallows_novel_leakage(self):
        trials = [SimpleNamespace(label=p, session=s, id=uid) for p, s, uid in
                  (("A", "query", "q"), ("B", "one", "1"), ("B", "one", "2"), ("B", "two", "3"),
                   ("C", "one", "4"), ("A", "one", "5"))]
        inputs = SimpleNamespace(trials=trials)
        known = restrict_gallery(inputs, Case(0, (1, 2, 3, 4, 5), "cross"), True,
                                 people_limit=2, references_per_person=2)
        unknown = restrict_gallery(inputs, Case(0, (1, 2, 3, 4), "cross"), False,
                                   people_limit=2, references_per_person=2)
        self.assertEqual(known.gallery, (1, 3, 5))
        self.assertEqual(unknown.gallery, (1, 3, 4))
