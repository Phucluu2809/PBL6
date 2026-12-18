"""Local, experimental verification for a fixed three-person gallery."""
import math

from . import Matcher, SLOTS, negative_rms
from .v2 import load_verifier, prepare


def _winner(scores):
    first, second, _ = sorted(SLOTS, key=scores.get, reverse=True)
    if math.isclose(scores[first], scores[second], rel_tol=1e-6, abs_tol=1e-7):
        return None
    return first


def _window_winners(query, refs, anchor, scale):
    response = query.response(anchor, scale)
    templates = {s: ref.response(anchor, scale) for s, ref in refs.items()}
    votes = []
    for start in range(0, 120, 30):
        span = slice(start, start + 30)
        window = [channel[span] for channel in response]
        scores = {s: negative_rms(window, [channel[span] for channel in template])
                  for s, template in templates.items()}
        votes.append(_winner(scores))
    return votes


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
        if set(refs) != set(SLOTS):
            raise ValueError("Expected exactly A, B and C")
        self.matcher = Matcher()
        self.factor = load_verifier(self.matcher)["factor"]
        self.refs = dict(refs)
        self.prepared = {slot: prepare(t, self.matcher.scale, self.factor) for slot, t in refs.items()}
        self.controls = []
        self.limits = {}
        for trial in outsiders:
            evidence = self._measure(trial)
            if evidence["reasons"]:
                raise ValueError(f"Unsuitable outside calibration trial {trial.uuid}: {evidence['reasons']}")
            self.controls.append(trial)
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
                   "M": _winner({s: scores[s]["M"] for s in SLOTS})}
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

    def match(self, query):
        evidence = self._measure(query)
        if not self.controls:
            evidence["reasons"].append("NO_OUTSIDE_CALIBRATION")
        preliminary, support = decide(evidence, self.limits)
        votes = {method: _window_winners(query, self.refs, anchor, self.matcher.scale)
                 for method, anchor in (("F2", "midpoint"), ("D1", "mean30"))}
        agreements = sum(f2 == d1 == evidence["candidate"] and f2 is not None
                         for f2, d1 in zip(votes["F2"], votes["D1"], strict=True))
        call = preliminary
        if support and agreements <= len(votes["F2"]) // 2:
            evidence["reasons"].append("UNSTABLE_WINDOWS")
            call = "UNCERTAIN"
        elif call == "UNCERTAIN" and not evidence["reasons"]:
            evidence["reasons"].append("VERIFIER_DISAGREEMENT")
        return {**evidence, "status": "RESEARCH_ONLY_LOCAL", "decision": None,
                "research_decision": call, "support": support, "limits": dict(self.limits),
                "before_window_check": preliminary, "window_winners": votes, "agreement_count": agreements,
                "calibration_ids": [t.uuid for t in self.controls]}
