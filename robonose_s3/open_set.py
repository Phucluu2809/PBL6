"""Verify an ensemble proposal against unboosted evidence by enrolled identity."""

from dataclasses import dataclass

import numpy as np


@dataclass(frozen=True)
class Evidence:
    proposal: str | None
    proposed_score: float | None
    best_score: float
    margin: float | None


def identity_evidence(identities, scores, winner_index):
    """Aggregate fixed-scale reference scores with max, one score per person."""
    if any(not identity for identity in identities):
        raise ValueError("Every reference needs a registered identity.")
    scores = np.asarray(scores, dtype=float)
    if scores.shape != (len(identities),) or not np.isfinite(scores).all():
        raise ValueError("Expected one finite evidence score per reference.")
    by_identity = {}
    for identity, score in zip(identities, scores, strict=True):
        by_identity[identity] = max(by_identity.get(identity, -np.inf), float(score))
    if len(by_identity) < 2:
        raise ValueError("Open-set margin needs at least two enrolled identities.")
    best = max(by_identity.values())
    if winner_index is None:
        return Evidence(None, None, best, None)
    proposal = identities[winner_index]
    score = by_identity[proposal]
    rival = max(value for identity, value in by_identity.items() if identity != proposal)
    return Evidence(proposal, score, best, score - rival)


def decide(evidence, similarity, margin=None):
    """Return a decision and expose a confirmed identity only for KNOWN."""
    if not np.isfinite(similarity) or (margin is not None and
                                       (not np.isfinite(margin) or margin < 0)):
        raise ValueError("Expected a finite similarity cutoff and nonnegative margin.")
    if evidence.best_score < similarity:
        return "UNKNOWN", None
    if (evidence.proposed_score is None or evidence.proposed_score < similarity or
            (margin is not None and evidence.margin < margin)):
        return "UNCERTAIN", None
    return "KNOWN", evidence.proposal
