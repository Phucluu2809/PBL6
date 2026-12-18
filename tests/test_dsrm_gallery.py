"""Variable gallery regression tests. Synthetic IDs test scale, not accuracy."""
from dataclasses import replace
import json
import subprocess
import sys
import tempfile
from pathlib import Path
import unittest

from BAN_GIAO_ROBONOSE_DSRM.dsrm import ROOT, Matcher, load_trial
from BAN_GIAO_ROBONOSE_DSRM.dsrm.session_match import SessionMatcher
from BAN_GIAO_ROBONOSE_DSRM.dsrm.v2 import match_v2


class GalleryTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.demo = ROOT / "demo"
        cls.a, cls.b, cls.c = [load_trial(cls.demo / label) for label in "ABC"]
        cls.query, *cls.controls, cls.outside = [
            load_trial(cls.demo / f"query_{i:02}") for i in (1, 5, 6, 7, 8)]

    def test_single_absolute_verification(self):
        refs = {"Duong": self.a}
        rank = Matcher().rank(self.query, refs, "F2")
        self.assertIsNone(rank["margin"])
        model = SessionMatcher(refs, self.controls)
        self.assertEqual(model.match(self.query)["research_decision"], "KNOWN_Duong")
        other = model.match(self.outside)
        self.assertEqual(other["research_decision"], "UNKNOWN")
        self.assertEqual(other["agreement_count"], 0)
        no_controls = SessionMatcher(refs, []).match(self.query)
        self.assertEqual(no_controls["research_decision"], "UNCERTAIN")
        self.assertEqual(no_controls["agreement_count"], 0)

    def test_verify_does_not_expose_nearest_name_as_identity(self):
        def run(query, *options):
            return subprocess.run([sys.executable, "-B", "-S", "run.py", "verify",
                                   "--query", "demo/" + query, "--a", "demo/A",
                                   "--b", "demo/B", "--c", "demo/C", *options],
                                  cwd=ROOT, capture_output=True, text=True)
        controls = ["--outside", "demo/query_05", "demo/query_06", "demo/query_07"]
        for query, expected, person in [("query_08", "UNKNOWN", None),
                                        ("query_02", "UNKNOWN", None),
                                        ("query_04", "KNOWN", "C")]:
            output = json.loads(run(query, *controls).stdout)
            self.assertEqual((output["decision"], output["person_id"]), (expected, person))
            self.assertNotIn("candidate", output)
        missing = run("query_08")
        self.assertEqual(missing.returncode, 2)
        self.assertIn("--outside", missing.stderr)
        self.assertFalse(missing.stdout)
        reverse = ["--outside", *[f"demo/query_{i:02}" for i in range(8, 12)]]
        for i in (5, 6, 7):
            row = json.loads(run(f"query_{i:02}", *reverse).stdout)
            self.assertEqual(row["decision"], "UNKNOWN")
            self.assertIsNone(row["person_id"])
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "check.json"
            args = ["query_08", *controls, "--diagnostics", str(path)]
            self.assertEqual(run(*args).returncode, 0)
            detail = json.loads(path.read_text(encoding="utf-8"))
            self.assertEqual(detail["candidate"], "C")
            self.assertEqual(detail["display"]["decision"], "UNKNOWN")
            self.assertIsNone(detail["display"]["person_id"])
            self.assertEqual(run(*args).returncode, 2)

    def test_two_people_unicode_and_recalibration(self):
        refs = {"Phúc": self.b, "Dương": self.a}
        model = SessionMatcher(refs, self.controls)
        self.assertEqual(model.match(self.query)["research_decision"], "KNOWN_Dương")
        for method in ("F2", "D1"):
            expected = max(Matcher().rank(t, refs, method)["maximum"] for t in self.controls)
            self.assertEqual(model.limits[method], expected)

    def test_many_entries_and_ties(self):
        refs = {str(i): replace(self.b, uuid=str(i), raw_sha256=str(i)) for i in range(32)}
        refs["last"] = self.a
        result = SessionMatcher(refs, self.controls).match(self.query)
        self.assertEqual(len(result["ranking"]), 33)
        self.assertEqual(result["research_decision"], "KNOWN_last")
        refs["tie"] = replace(self.a, uuid="tie", raw_sha256="tie")
        tied = SessionMatcher(refs, []).match(self.query)
        self.assertIsNone(tied["candidate"])
        self.assertIn("F2_TIE", tied["reasons"])

    def test_invalid_gallery(self):
        for refs in ({}, {"query": self.a}, {" ": self.a}, {"x": self.a, "y": self.a}):
            with self.assertRaises(ValueError):
                SessionMatcher(refs, [])

    def test_v2_no_three_person_threshold_transfer(self):
        for names in (["A"], ["A", "B", "C", "query_05"]):
            result = match_v2(self.demo / "query_01", {k: self.demo / k for k in names})
            self.assertEqual(len(result["ranking"]), len(names))
            self.assertIsNone(result["thresholds"])
            self.assertEqual(result["research_decision"], "UNCERTAIN")

    def test_cli(self):
        def run(*args):
            return subprocess.run([sys.executable, "-B", "-S", "run.py", "match-session",
                                   "--query", "demo/query_01", *args], cwd=ROOT,
                                  capture_output=True, text=True)
        for args in ([], ["--ref", "A", "demo/A", "--a", "demo/B"],
                     ["--ref", "id", "demo/A", "--ref", "id", "demo/B"]):
            self.assertEqual(run(*args).returncode, 2)
        result = run("--ref", "Dương", "demo/A", "--ref", "Phúc", "demo/B",
                     "--outside", "demo/query_05", "demo/query_06", "demo/query_07")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(json.loads(result.stdout)["research_decision"], "KNOWN_Dương")
