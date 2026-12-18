import hashlib
import json
import math
from dataclasses import replace
from pathlib import Path
import tempfile
import unittest
import uuid

from BAN_GIAO_ROBONOSE_DSRM.dsrm import Matcher, ROOT, SLOTS, load_trial
from BAN_GIAO_ROBONOSE_DSRM.dsrm.v2 import (
    compare, fit_cholesky, kinetic_fit, match_v2, prepare, previous_blanks, research_decision, whiten,
)
from scripts.benchmark_dsrm_v2 import pilot, read_json, summarize, thresholds


DEMO = ROOT / "demo"
REFS = {slot: DEMO / slot for slot in SLOTS}
MODEL = read_json(ROOT / "models/v2.json")


class VerifierTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.matcher = Matcher()
        cls.query = load_trial(DEMO / "query_03")
        cls.refs = {slot: load_trial(path) for slot, path in REFS.items()}

    def prepared(self, trial, blank=None):
        return prepare(trial, self.matcher.scale, MODEL["factor"], blank)

    def test_demo_ranks_and_uncalibrated_output(self):
        for i in range(1, 12):
            folder = DEMO / f"query_{i:02}"
            result = match_v2(folder, REFS)
            expected = self.matcher.rank(load_trial(folder), self.refs, "D3")
            self.assertEqual(result["candidate"], expected["candidate"])
            self.assertAlmostEqual(result["rms"], expected["maximum"], places=12)
            self.assertIsNone(result["decision"])
        kinetic = match_v2(DEMO / "query_03", REFS, kinetic=True)
        self.assertAlmostEqual(kinetic["score"], -2.9816441600572907)
        self.assertEqual(kinetic["research_decision"], "UNKNOWN")

    def test_permutation_and_duplicate(self):
        original = match_v2(DEMO / "query_03", REFS)
        swapped = match_v2(DEMO / "query_03", {**REFS, "A": REFS["B"], "B": REFS["A"]})
        self.assertEqual(swapped["candidate"], "B")
        self.assertEqual(swapped["score"], original["score"])
        with self.assertRaises(ValueError):
            match_v2(REFS["A"], REFS)

    def test_tie_and_weak_abstain(self):
        refs = {s: self.prepared(t) for s, t in self.refs.items()}
        refs["B"] = replace(refs["A"], trial=self.refs["B"])
        result = compare(self.prepared(self.query), refs)
        self.assertIsNone(result["candidate"])
        self.assertIn("TIED", result["reasons"])
        weak = replace(self.query, exposure=tuple((v,) * 120 for v in self.query.pre30))
        self.assertIn("WEAK_RESPONSE", compare(self.prepared(weak), refs)["reasons"])

    def test_threshold_boundaries(self):
        entry = {"candidate": "A", "reasons": []}
        cuts = {"5": -2., "10": -3.}
        self.assertEqual(research_decision(entry, -2., cuts), "KNOWN_A")
        self.assertEqual(research_decision(entry, -3., cuts), "UNCERTAIN")
        self.assertEqual(research_decision(entry, -4., cuts), "UNKNOWN")
        self.assertEqual(research_decision(entry, -1., None), "UNCERTAIN")
        self.assertEqual(research_decision(dict(entry, reasons=["WEAK_RESPONSE"]), -1., cuts), "UNCERTAIN")
        with self.assertRaises(ValueError):
            research_decision(entry, math.nan, cuts)

    def test_covariance_and_whitening(self):
        changes = [[float(i == j) * sign for i in range(6)] for j in range(6) for sign in (-1, 1)]
        factor, _ = fit_cholesky(changes)
        for channel in whiten([(1.,)] * 6, factor):
            self.assertAlmostEqual(channel[0], math.sqrt(6))
        with self.assertRaises(ValueError):
            fit_cholesky([[1.] * 6] * 3)

    def test_kinetics_signed_and_flat(self):
        values = [-2 * (1 - math.exp(-max(0, i - 10) / 20)) for i in range(120)]
        fitted, detail = kinetic_fit(values)
        self.assertEqual((detail["onset_s"], detail["tau_s"]), (10, 20))
        self.assertAlmostEqual(detail["amplitude"], -2.)
        self.assertLess(max(abs(x-y) for x, y in zip(fitted, values)), 1e-12)
        self.assertIsNone(kinetic_fit([0.] * 120)[1]["tau_s"])

    def test_score_ties_and_wrong_names(self):
        outsider = dict(query="q", candidate="A", score=-1., enrolled=False, correct=False, reasons=[])
        cuts = thresholds([outsider] * 20)
        self.assertGreater(cuts["5"], -1.)
        rows = [outsider, dict(outsider, enrolled=True, score=0.),
                dict(outsider, enrolled=True, correct=True)]
        result = summarize(rows, cuts)
        self.assertEqual(result["oscr"], 0.25)
        self.assertEqual(result["frozen"]["5"]["wrong_name"], 1)
        self.assertEqual(result["frozen"]["5"]["false_accept"], 0)

    def test_invalid_blank_session_or_time(self):
        q = replace(self.query, session="s", started_at="2026-12-04T10:00:00+07:00")
        b = replace(self.refs["B"], session="s", started_at="2026-12-04T09:00:00+07:00")
        corrected = self.prepared(q, b)
        self.assertAlmostEqual(corrected.response[0][0],
                               self.prepared(q).response[0][0] - self.prepared(b).response[0][0])
        for invalid in (replace(b, session="other"), replace(b, started_at=q.started_at)):
            with self.assertRaises(ValueError):
                self.prepared(q, invalid)

    def test_unvalidated_check(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "check.json"
            path.write_text('{"status":"BLOCKED_REAL_ACQUISITION"}', encoding="utf-8")
            with self.assertRaises(ValueError):
                previous_blanks(path, Path(temp), [self.query])


def pilot_fixture(root, split):
    """Generated IDs and pilot roles exercise file handling only, never model performance."""
    gallery, rows = {}, []
    for day in (1, 2):
        slots = [("blank", None, "query_06")]
        if day == 1:
            slots.extend(("reference", s, s) for s in SLOTS)
        slots.extend([("known", "A", "query_01"), ("unknown", "X", "query_05")])
        for i, (role, person, source) in enumerate(slots):
            uid = str(uuid.uuid4())
            folder = root / uid
            folder.mkdir()
            raw = (DEMO / source / "raw.csv").read_bytes()
            old = read_json(DEMO / source / "metadata.json")["trial_id"]
            raw = raw.replace(old.encode(), uid.encode())
            digest = hashlib.sha256(raw).hexdigest()
            (folder / "raw.csv").write_bytes(raw)
            session = f"{split}-{day}"
            start = f"2026-12-0{day}T09:{i*10:02}:00+07:00"
            meta = dict(schema="robonose.dataset.v1", status="COMPLETE", trial_id=uid,
                        raw_sha256=digest, session_id=session, started_at=start)
            (folder / "metadata.json").write_text(json.dumps(meta), encoding="utf-8")
            label = split + person if person else None
            if role == "reference":
                gallery[label] = dict(uuid=uid, raw_sha256=digest)
            rows.append(dict(slot=uid, uuid=uid, session=session, raw_sha256=digest, role=role,
                             errors=[], day=day, participant=label, gallery=gallery))
    path = root / f"{split}.json"
    path.write_text(json.dumps(dict(status="COLLECTION_VALIDATED", split=split,
                                    gallery=gallery, slots=rows)), encoding="utf-8")
    return path


class PilotTest(unittest.TestCase):
    def test_pilot_and_blank_cli_path(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            dev, test = [pilot_fixture(root, split) for split in ("development", "holdout")]
            results = pilot(dev, test, root, Matcher(), MODEL["factor"], set())
            for mode in ("blank", "uncorrected"):
                for metric in ("rms", "mahalanobis", "combined"):
                    self.assertEqual(results[mode][metric]["groups"]["holdout_day_2"]["known"], 1)
            report = read_json(test)
            query = root / report["slots"][-1]["uuid"]
            refs = dict(zip(SLOTS, [root / r["uuid"] for r in report["gallery"].values()]))
            result = match_v2(query, refs, pilot_check=test, data=root)
            self.assertEqual(result["research_decision"], "UNCERTAIN")
            self.assertIn("BLANK_THRESHOLD_UNAVAILABLE", result["reasons"])
            self.assertEqual(result["inputs"]["query"]["blank_id"], report["slots"][-3]["uuid"])
            report["slots"][-3]["raw_sha256"] = "0" * 64
            test.write_text(json.dumps(report), encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "SHA-256"):
                match_v2(query, refs, pilot_check=test, data=root)
