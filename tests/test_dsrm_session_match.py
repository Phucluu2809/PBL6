"""Regression cases for the fixed three-person demonstration."""
from dataclasses import replace
import unittest

from BAN_GIAO_ROBONOSE_DSRM.dsrm import ROOT, SLOTS, load_trial
from BAN_GIAO_ROBONOSE_DSRM.dsrm.session_match import SessionMatcher, decide


class LocalVerificationTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        demo = ROOT / "demo"
        cls.refs = {s: load_trial(demo / s) for s in SLOTS}
        cls.queries = [load_trial(demo / f"query_{i:02}") for i in range(1, 12)]
        cls.first = cls.queries[4:7]
        cls.second = cls.queries[7:]
        cls.model = SessionMatcher(cls.refs, cls.first)

    def test_known_replay_with_both_calibration_sessions(self):
        for model in (self.model, SessionMatcher(self.refs, self.second)):
            rows = [model.match(query) for query in self.queries[:4]]
            self.assertEqual([r["candidate"] for r in rows], list("ABCC"))
            self.assertEqual([r["research_decision"] for r in rows],
                             ["KNOWN_A", "UNCERTAIN", "KNOWN_C", "KNOWN_C"])
            self.assertEqual(rows[2]["support"], ["F2+D1"])
            self.assertEqual(rows[3]["support"], ["M"])
            self.assertTrue(all(r["decision"] is None for r in rows))

    def test_outsiders_are_separate_from_calibration(self):
        for t in self.second:
            self.assertEqual(self.model.match(t)["research_decision"], "UNKNOWN")
        reverse = SessionMatcher(self.refs, self.second)
        results = [reverse.match(t) for t in self.first]
        self.assertEqual([r["research_decision"] for r in results], ["UNKNOWN", "UNCERTAIN", "UNCERTAIN"])
        self.assertEqual(results[1]["before_window_check"], "KNOWN_C")
        self.assertEqual(results[1]["agreement_count"], 2)
        self.assertIn("UNSTABLE_WINDOWS", results[1]["reasons"])

    def test_repeated_inputs_rejected(self):
        with self.assertRaises(ValueError):
            SessionMatcher(self.refs, self.first * 2)
        with self.assertRaises(ValueError):
            SessionMatcher(self.refs, [self.refs["A"]])
        with self.assertRaises(ValueError):
            self.model.match(replace(self.first[0], uuid=self.queries[0].uuid))
        with self.assertRaises(ValueError):
            self.model.match(self.refs["B"])

    def test_permutation_and_changed_identifiers(self):
        swapped = dict(self.refs, A=self.refs["C"], C=self.refs["A"])
        model = SessionMatcher(swapped, list(reversed(self.first)))
        result = model.match(replace(self.queries[0], uuid=self.queries[1].uuid))
        self.assertEqual(result["research_decision"], "KNOWN_C")
        self.assertEqual(result["limits"], self.model.limits)

    def test_abstain_without_calibration_or_on_bad_qc(self):
        self.assertEqual(SessionMatcher(self.refs, []).match(self.queries[0])["research_decision"],
                         "UNCERTAIN")
        fallback = replace(self.queries[0], pre30_fallback="coverage_or_cadence")
        self.assertEqual(self.model.match(fallback)["research_decision"], "UNCERTAIN")
        with self.assertRaises(ValueError):
            SessionMatcher(self.refs, [fallback])

    def test_equal_scores_and_wrong_candidate_cannot_confirm(self):
        evidence = self.model.match(self.queries[0])
        equal = evidence["scores"][evidence["candidate"]]
        self.assertEqual(decide(evidence, equal), ("UNKNOWN", []))
        evidence["winners"] = {"F2": "A", "D1": "C", "M": "B"}
        self.assertEqual(decide(evidence, self.model.limits), ("UNCERTAIN", []))
