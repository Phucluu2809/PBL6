import json
import unittest
from pathlib import Path

from . import test_predict as v1_tests
from .predict_v2 import ARTIFACT, decide, predict_file


class V2Tests(unittest.TestCase):
    def test_guard_boundaries_and_positive_precedence(self):
        self.assertEqual(decide(0., 0., 6., {"A0": 6., "BME": 6.}), ("UNCERTAIN", None))
        self.assertEqual(decide(-1., 0., 6., {"A0": 6., "BME": 5.9}), ("PREDICTED", False))
        self.assertEqual(decide(0.01, 0., 6., None), ("PREDICTED", True))
        self.assertEqual(decide(-1., 0., None, None), ("PREDICTED", False))

    def test_artifact_and_quality_contract(self):
        test_case = v1_tests.FixedModelTests()
        test_case.setUp()
        self.addCleanup(test_case.doCleanups)
        self.assertEqual(json.loads(ARTIFACT.read_text(encoding="utf-8"))["channels"], ["A2", "A3", "BME"])
        rows = test_case.make_rows()
        test_case.write_rows(rows)
        measured = predict_file(test_case.path)
        self.assertEqual(measured["status"], "PREDICTED")
        self.assertIs(measured["has_coffee"], False)
        for row in rows:
            row["tgs2602_valid"] = "False"
        test_case.write_rows(rows)
        self.assertEqual(predict_file(test_case.path)["status"], "UNAVAILABLE")
        self.assertIsNone(predict_file(Path(test_case.path.parent) / "missing.csv")["has_coffee"])
