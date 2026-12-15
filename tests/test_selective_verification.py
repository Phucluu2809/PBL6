import unittest
from types import SimpleNamespace

from scripts.benchmark_open_set_next import gallery_scenarios
from scripts.benchmark_selective_verification import (
    Policy, archive_fit, archive_genuine_floor, evidence_tuple, find_policy, gate, membership_values, metrics,
    outcomes, rates, replay, selective_verify,
)


class TestSelectiveVerification(unittest.TestCase):
    def test_boundary_routes_and_lazy_callback(self):
        calls = []

        def advanced():
            calls.append(True)
            return True

        def decide(confidence, policy=Policy(-1, 1), margin=1):
            return selective_verify("Ada", 2, margin, 3, confidence, (0, 0), policy, advanced)

        self.assertEqual(decide(-2).route, "LOW")
        self.assertIsNone(decide(-2).name)
        self.assertEqual(decide(1).route, "HIGH")
        self.assertEqual(calls, [])
        self.assertEqual(decide(-1).route, "MIDDLE")
        self.assertEqual(decide(1, margin=-1).route, "MIDDLE")
        self.assertEqual(decide(99, Policy(None, None)).name, "Ada")
        self.assertEqual(decide(-99, Policy(None, 1)).route, "MIDDLE")
        self.assertEqual(decide(99, Policy(-1, None)).route, "MIDDLE")
        self.assertEqual(len(calls), 5)
        blocked = selective_verify("Ada", 2, 1, 3, 2, (0, 0), Policy(None, 1), advanced, allow_high=False)
        self.assertEqual((blocked.route, blocked.name, len(calls)), ("MIDDLE", "Ada", 6))
        with self.assertRaises(ValueError):
            Policy(1, 1)

    def test_guard_and_advanced_failure(self):
        def decide(*, absolute=1, margin=1, candidate="Ada", **kwargs):
            return selective_verify(candidate, absolute, margin, 1, 2, (0, 0), Policy(-1, 1),
                                    lambda: False, **kwargs)

        for kwargs, state in (({"qc_ok": False}, "INVALID"), ({"gallery_available": False}, "EMPTY_GALLERY"),
                              ({"compatible": False}, "UNCALIBRATED"), ({"ambiguous": True}, "UNCERTAIN"),
                              ({"margin": None}, "UNCERTAIN"), ({"candidate": None}, "UNCERTAIN"),
                              ({"absolute": float("nan")}, "UNCERTAIN")):
            self.assertEqual(decide(**kwargs).status, state)
            self.assertEqual(decide(**kwargs).route, "NONE")
        self.assertIsNone(decide(margin=-1).name)
        self.assertEqual(decide(margin=-1).route, "MIDDLE")

    def test_margin_uses_distinct_person_and_keeps_negative_value(self):
        row = SimpleNamespace(people=("A", "B", "C"))
        self.assertEqual(evidence_tuple(row, (2, 4, 1), "A"), (2, -2, 4))
        self.assertIsNone(evidence_tuple(row, (2,), "A"))

    def test_policy_optimizes_per_query_and_never_leaks_in_high_on_calibration(self):
        fit = {"anchor": (0, 0), "scale": (1, 1)}
        def row(g, known, advanced=False):
            return {"raw_fixed": (g, g, g), "candidate": "A", "true": "A" if known else "B",
                    "enrolled": known, "gallery": [1], "advanced_pass": advanced, "radius_pass": advanced}

        calibration = [row(3, True), row(2, False), row(1, True, True), row(0, False, True)]
        policy = find_policy(calibration, "G1", fit, 0.)
        counts = metrics(outcomes(calibration, "G1", fit, policy))
        self.assertEqual((counts["known_correct"], counts["high_rescue"], counts["unknown_false_accept"]), (2, 1, 0))
        self.assertEqual(counts["low_sacrifice"], 0)
        held = metrics(outcomes([row(4, False), row(1, True), row(-2, True, True)], "G1", fit, policy))
        self.assertEqual((held["high_leak"], held["low_sacrifice"]), (1, 1))
        self.assertEqual(rates(held)["fpir"], 1.)
        self.assertIsNone(rates(counts)["high_fpir"])
        self.assertIsNone(find_policy([row(3, True)], "G1", fit, .25))

    def test_archive_anchor_zero_wrong_and_positive_scale(self):
        inputs = [((2, 1, 2), True, True), ((3, -1, 4), True, False), ((1, 1, 1), False, False)]
        result = archive_fit(inputs, 0.)
        self.assertEqual(result["anchor"], (2., 1.))
        self.assertTrue(all(s > 0 for s in result["scale"]))
        self.assertIsNone(archive_fit(inputs[:1], 0.))

    def test_genuine_floor_and_hybrid_use_the_same_candidate(self):
        rows = [((1, -1, 3), True, True), ((5, 3, 6), True, True), ((99, 99, 99), False, False)]
        fit = archive_genuine_floor(rows)
        self.assertEqual(fit["anchor"], [2., 0.])
        item = {"raw_fixed": (3, -10, 3), "radius": (-9, 2, 4)}
        self.assertLess(gate(item, "G1", fit)[1], 0.)
        values, confidence = gate(item, "G3", fit)
        self.assertEqual(values, (3, 2, 3))
        self.assertGreater(confidence, 0.)
        self.assertEqual(gate({**item, "radius": None}, "G3", fit), (None, None))

    def test_membership_gap_is_signed_and_requires_a_competitor(self):
        row = SimpleNamespace(people=("A", "B", "C"))
        radius = (1., 2., 3.)
        scores = {"A": 2., "B": 5., "C": 1.}
        self.assertEqual(membership_values(row, radius, scores, "A"), (1., -3., 3.))
        self.assertIsNone(membership_values(row, radius, {"A": 2.}, "A"))

    def test_gallery_removes_true_identity_and_held_session(self):
        def trial(name, day="cal", session="open"):
            return SimpleNamespace(id=name, label=name[0], day=day, session=session)

        inputs = SimpleNamespace(trials=[trial("Aq", "test"), trial("A1"), trial("A2"), trial("B1"),
                                          trial("C1"), trial("D1", "cal", "held"), trial("E1", "test")])
        source = [SimpleNamespace(query=0, gallery=(1, 2, 3, 4, 5, 6), protocol="cross")]
        rows, excluded = gallery_scenarios(inputs, source, {"cal"}, {"held"})
        self.assertFalse(excluded)
        self.assertEqual([(c.gallery, known) for c, known in rows], [((1, 2, 3, 4), True), ((3, 4), False)])

    def test_replay_checks_candidate_and_final_state(self):
        rows = [{"uuid": "a", "enrolled": True, "candidate": "A", "name": "A"}]
        prior = {"method": "fixed_radius", "verifier_thresholds": [0, 0],
                 "queries": [{"uuid": "a", "enrolled": True, "candidate": "A", "state": "KNOWN"}]}
        self.assertEqual(replay(rows, prior, [0, 0]), 1)
        with self.assertRaises(AssertionError):
            replay([{**rows[0], "name": None}], prior, [0, 0])


if __name__ == "__main__":
    unittest.main()
