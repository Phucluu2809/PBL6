import unittest

from .predict_v3 import decide


class V3DecisionTests(unittest.TestCase):
    def test_positive_review_and_boundary(self):
        policy = {"ratio_min": .5, "weak": (6., 6., None)}
        self.assertEqual(decide(1., {"a3_a0_ratio": .49}, policy), (-1, "A3_RESPONSE_SMALL_RELATIVE_TO_A0"))
        self.assertEqual(decide(1., {"a3_a0_ratio": .5}, policy), (1, None))

    def test_negative_review_and_boundary(self):
        policy = {"ratio_min": .5, "weak": (6., 6., None)}
        self.assertEqual(decide(0., {"a0_snr": 6., "bme_snr": 6.}, policy)[0], -1)
        self.assertEqual(decide(-1., {"a0_snr": 6., "bme_snr": 5.9}, policy), (0, None))
