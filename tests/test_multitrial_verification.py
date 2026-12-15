import unittest

from scripts.benchmark_multitrial_verification import confirm_retry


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


if __name__ == "__main__":
    unittest.main()
