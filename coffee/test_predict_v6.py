import unittest

from . import test_predict as fixtures
from .features_v6 import Channel, agreement, measure, required_channels, vector
from .predict_v6 import predict_file


def channel(values):
    return Channel(tuple(values), 0., 1., 1., 0., 0., None)


class V6Tests(unittest.TestCase):
    def test_neighboring_window_is_optional_and_aligned_to_a0(self):
        sample = {"A0": channel((10, 4, 0, 0, 0, 0)), "A3": channel((4, 0, 0, 0, 0, 0)),
                  "BME": channel((0, -3, 0, 0, 0, 0))}
        scale = {"A3": 1., "BME": 1.}
        self.assertEqual(agreement(sample, scale, 0)[0], 0.)
        self.assertEqual(agreement(sample, scale, 1)[:3], (3., 0, 1))
        self.assertEqual(vector(sample, {"peaks": (), "contrast": "window", "lag": 1}, scale), [1., 3.])

    def test_fixed_model_and_missing_a3(self):
        test_case = fixtures.FixedModelTests()
        test_case.setUp()
        self.addCleanup(test_case.doCleanups)
        rows = test_case.make_rows()
        test_case.write_rows(rows)
        self.assertEqual(predict_file(test_case.path)["decision"], "NO_COFFEE")
        for row in rows:
            row["mq3_2_valid"] = "False"
        test_case.write_rows(rows)
        self.assertEqual(predict_file(test_case.path)["decision"], "UNAVAILABLE")
        self.assertEqual(required_channels({"peaks": ("BME",)}), ("BME",))
        self.assertEqual(tuple(measure(rows, ("BME",))), ("BME",))
