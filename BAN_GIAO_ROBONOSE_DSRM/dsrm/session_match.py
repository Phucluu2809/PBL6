"""Local, experimental verification for one or more enrolled people."""
import math

from . import Matcher, negative_rms, validate_gallery, validate_trials
from .v2 import load_verifier, prepare


def demo_result(result):
    """Binary presentation for calibrated trials. Keep research diagnostics separate."""
    if "NO_OUTSIDE_CALIBRATION" in result["reasons"]:
        return {"decision": None, "person_id": None,
                "message": "Thiếu mẫu đối chứng người ngoài. Cần cung cấp --outside."}
    call = result["research_decision"]
    if call.startswith("KNOWN_"):
        return {"decision": "KNOWN", "person_id": call[len("KNOWN_"):],
                "message": "Người quen"}
    return {"decision": "UNKNOWN", "person_id": None, "message": "Người lạ"}


def _winner(scores):
    if len(scores) == 1:
        return next(iter(scores))
    first, second = sorted(scores, key=scores.get, reverse=True)[:2]
    if math.isclose(scores[first], scores[second], rel_tol=1e-6, abs_tol=1e-7):
        return None
    return first


def _window_scores(query, refs, anchor, scale):
    response = query.response(anchor, scale)
    templates = {s: ref.response(anchor, scale) for s, ref in refs.items()}
    windows = []
    for start in range(0, 120, 30):
        span = slice(start, start + 30)
        window = [channel[span] for channel in response]
        scores = {s: negative_rms(window, [channel[span] for channel in template])
                  for s, template in templates.items()}
        windows.append(scores)
    return windows


def decide(evidence, limits):
    candidate = evidence["candidate"]
    if evidence["reasons"] or not candidate or not limits:
        return "UNCERTAIN", []
    scores = evidence["scores"][candidate]
    winners = evidence["winners"]
    support = []
    if (winners["D1"] == candidate and scores["D1"] > limits["D1"]
            and scores["F2"] > limits["F2"]):
        support.append("F2+D1")
    if winners["M"] == candidate and scores["M"] > limits["M"]:
        support.append("M")
    if support:
        return "KNOWN_" + candidate, support
    if any(winner != candidate for winner in winners.values()):
        return "UNCERTAIN", []
    return "UNKNOWN", []


class SessionMatcher:
    """Use only measured background examples to set strict per-method score limits."""

    def __init__(self, refs, outsiders):
        validate_gallery(refs)
        validate_trials(list(refs.values()))
        self.matcher = Matcher()
        self.factor = load_verifier(self.matcher)["factor"]
        self.refs = dict(refs)
        self.prepared = {slot: prepare(t, self.matcher.scale, self.factor) for slot, t in refs.items()}
        self.controls = []
        self.limits = {}
        self.window_limits = {}
        for trial in outsiders:
            evidence = self._measure(trial)
            if evidence["reasons"]:
                raise ValueError(f"Unsuitable outside calibration trial {trial.uuid}: {evidence['reasons']}")
            self.controls.append(trial)
            if len(refs) == 1:
                # A lone candidate wins every rank. Require actual separation per window.
                for method, windows in self._windows(trial).items():
                    limits = self.window_limits.setdefault(method, [-math.inf] * len(windows))
                    for i, scores in enumerate(windows):
                        limits[i] = max(limits[i], max(scores.values()))
            for method in evidence["winners"]:
                best = max(scores[method] for scores in evidence["scores"].values())
                self.limits[method] = max(best, self.limits.get(method, -math.inf))

    def _measure(self, query):
        if any(query.uuid == t.uuid or query.raw_sha256 == t.raw_sha256 for t in self.controls):
            raise ValueError("Repeated calibration trial or calibration/query overlap")
        f2 = self.matcher.rank(query, self.refs, "F2")
        d1 = self.matcher.rank(query, self.refs, "D1")
        prepared = prepare(query, self.matcher.scale, self.factor)
        scores = {s: {"M": negative_rms(prepared.whitened, ref.whitened)}
                  for s, ref in self.prepared.items()}
        for method, rank in (("F2", f2), ("D1", d1)):
            for entry in rank["ranking"]:
                scores[entry["slot"]][method] = entry["score"]
        if not all(math.isfinite(v) for row in scores.values() for v in row.values()):
            raise ValueError("Invalid session score")
        winners = {"F2": f2["candidate"], "D1": d1["candidate"],
                   "M": _winner({s: scores[s]["M"] for s in self.refs})}
        reasons = []
        if f2["candidate"] is None:
            reasons.append("F2_TIE")
        for key, sample in {"query": prepared, **self.prepared}.items():
            if sample.qc["weak"]:
                reasons.append(f"WEAK_RESPONSE:{key}")
            if sample.qc["pre30_fallback"]:
                reasons.append(f"PRE30_FALLBACK:{key}")
        return {"query_id": query.uuid, "candidate": f2["candidate"], "ranking": f2["ranking"],
                "scores": scores, "winners": winners, "reasons": reasons}

    def _windows(self, query):
        return {method: _window_scores(query, self.refs, self.matcher._model(method)[0],
                                       self.matcher.scale)
                for method in ("F2", "D1")}

    def match(self, query):
        evidence = self._measure(query)
        if not self.controls:
            evidence["reasons"].append("NO_OUTSIDE_CALIBRATION")
        preliminary, support = decide(evidence, self.limits)
        votes = {}
        for method, windows in self._windows(query).items():
            if len(self.refs) == 1:
                limits = self.window_limits.get(method)
                votes[method] = [_winner(row) if limits and max(row.values()) > limits[i] else None
                                 for i, row in enumerate(windows)]
            else:
                votes[method] = [_winner(row) for row in windows]
        agreements = sum(f2 == d1 == evidence["candidate"] and f2 is not None
                         for f2, d1 in zip(votes["F2"], votes["D1"], strict=True))
        call = preliminary
        if support and agreements <= len(votes["F2"]) // 2:
            evidence["reasons"].append("UNSTABLE_WINDOWS")
            call = "UNCERTAIN"
        elif call == "UNCERTAIN" and not evidence["reasons"]:
            evidence["reasons"].append("VERIFIER_DISAGREEMENT")
        result = {**evidence, "status": "RESEARCH_ONLY_LOCAL", "decision": None,
                "research_decision": call, "support": support, "limits": dict(self.limits),
                "window_limits": self.window_limits, "before_window_check": preliminary, "window_winners": votes, "agreement_count": agreements,
                "calibration_ids": [t.uuid for t in self.controls]}
        result["display"] = demo_result(result)
        return result
