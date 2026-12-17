import unittest

from scripts.benchmark_multitrial_verification import confirm_retry, evaluate_attempts


def attempt(uid, split, identity, enrolled, status, first_slack, second_slack):
    first = {"uuid": f"{uid}-1", "raw_hash": f"raw-{uid}-1", "attempt_id": uid, "session": uid,
             "candidate": "A", "status": status, "qc_ok": True, "ended_mono_s": 100, "slack": first_slack,
             "gallery_hash": "fixed-gallery", "policy_id": "R1"}
    second = {**first, "uuid": f"{uid}-2", "raw_hash": f"raw-{uid}-2", "started_mono_s": 200,
              "status": "KNOWN", "recovery_verified": True, "slack": second_slack}
    return {"split": split, "identity": identity, "enrolled": enrolled, "first": first, "second": second}


class TestRetry(unittest.TestCase):
    def test_confirm_only_same_candidate_with_new_valid_trial_and_recovery(self):
        first = {"uuid": "u1", "raw_hash": "h1", "attempt_id": "a", "session": "s", "candidate": "A",
                 "qc_ok": True, "ended_mono_s": 100, "slack": -.1}
        second = {**first, "uuid": "u2", "raw_hash": "h2", "started_mono_s": 200,
                  "qc_ok": True, "recovery_verified": True, "slack": .6}
        self.assertEqual(confirm_retry(first, second, floor=-.2, threshold=.2), "A")
        for k, v in (("candidate", "B"), ("uuid", "u1"), ("raw_hash", "h1"), ("session", "other"),
                     ("attempt_id", None), ("recovery_verified", False), ("qc_ok", False),
                     ("started_mono_s", 90), ("slack", float("nan"))):
            self.assertIsNone(confirm_retry(first, {**second, k: v}, floor=-.2, threshold=.2))
        self.assertIsNone(confirm_retry(first, second, floor=0., threshold=.2))
        self.assertIsNone(confirm_retry(first, second, floor=-.2, threshold=.3))

    def test_retry_uncertainty_and_recheck_first_pass_have_different_effects(self):
        calibration = [attempt("c1", "calibration", "A", True, "UNCERTAIN", .4, .7),
                       attempt("c2", "calibration", "X", False, "KNOWN", .7, .1),
                       attempt("c3", "calibration", "Y", False, "UNCERTAIN", .1, .1)]
        genuine = attempt("t1", "test", "A", True, "UNCERTAIN", .5, .8)
        impostor = attempt("t2", "test", "Z", False, "KNOWN", .7, .12)
        results = evaluate_attempts([*calibration, genuine, impostor])
        self.assertEqual([results[key]["test"]["known_correct"] for key in results], [0, 0, 1, 1])
        self.assertEqual([results[key]["test"]["false_accept"] for key in results], [1, 1, 1, 0])
        self.assertEqual(results["M3"]["test"]["primary_false_accept_blocked"], 1)
        genuine["second"]["recovery_verified"] = False
        self.assertEqual(evaluate_attempts([*calibration, genuine, impostor])["M3"]["test"]["invalid_pair"], 1)

    def test_missing_calibration_uses_first_decision(self):
        calibration = attempt("c1", "calibration", "A", True, "UNCERTAIN", .4, .7)
        impostor = attempt("t1", "test", "Z", False, "KNOWN", .7, .1)
        results = evaluate_attempts([calibration, impostor])
        self.assertTrue(results["M3"]["fallback_m0"])
        self.assertEqual(results["M3"]["test"], results["M0"]["test"])

    def test_rejects_split_leakage_and_mixed_gallery(self):
        calibration = attempt("c1", "calibration", "X", False, "UNCERTAIN", .4, .7)
        test = attempt("t1", "test", "X", False, "UNCERTAIN", .4, .7)
        with self.assertRaisesRegex(ValueError, "unseen test-unknown"):
            evaluate_attempts([calibration, test])
        test["identity"] = "Z"
        test["first"]["raw_hash"] = calibration["first"]["raw_hash"]
        with self.assertRaisesRegex(ValueError, "repeated trial raw_hash"):
            evaluate_attempts([calibration, test])
        test["first"]["raw_hash"] = "different"
        test["second"]["gallery_hash"] = "different"
        with self.assertRaisesRegex(ValueError, "frozen gallery"):
            evaluate_attempts([calibration, test])


if __name__ == "__main__":
    unittest.main()
