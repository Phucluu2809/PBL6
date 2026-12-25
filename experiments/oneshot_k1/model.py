"""K1 - frozen encoders with baseline sensitivity measured separately per channel.
No trial names, timestamps, subjects or previously classified queries are inputs.
"""
from dataclasses import dataclass
from hashlib import sha256
import numpy as np
import torch

MEMBERS = ('v3', 'v4', 'features36')
PRIOR = np.array([.15, .57, .28])
FLOOR = np.array([.000375]*4 + [.001, .05])[:, None]
N = 6


def check(x, shape):
    if x.shape != shape or not np.isfinite(x).all() or (x[:5] <= 0).any() or (
            (x[5] < 0) | (x[5] > 100)).any():
        raise ValueError("Invalid trial signal")


def leave_block(x, j):
    return np.delete(x, np.arange(x.shape[1]).reshape(N, -1)[j], axis=1)


def logged(x):
    z = x.copy()
    z[4] = np.log(z[4])
    return z


@dataclass(frozen=True)
class Signature:
    digest: str
    vectors: tuple
    diagnostics: dict


class Encoder:
    def __init__(self, models, feature_function):
        self.models = models
        self.feature_function = feature_function

    @torch.inference_mode()
    def encode(self, baseline, exposure, pre):
        b, e, near = [np.asarray(v, dtype=np.float64) for v in (baseline, exposure, pre)]
        for a, n in zip((b, e, near), (60, 120, 30)):
            check(a, (6, n))
        if np.any(np.ptp(e[:5], axis=1) == 0):
            raise ValueError('Flat exposure')
        # Context is always measured, including in the sensitivity calculation.
        context = logged(b).reshape(6,6,10).mean(-1).astype('float32').ravel()
        views = [[] for _ in MEMBERS]
        for j in [None, *range(N)]:
            sub = b if j is None else leave_block(b, j)
            tail = b[:, -30:] if j is None else leave_block(b[:, -30:], j)
            wait = near if j is None else leave_block(near, j)
            std = np.maximum(FLOOR, logged(sub).std(1, keepdims=True))
            anchors = (tail.mean(1), np.median(sub, axis=1), np.median(wait, axis=1))
            for i, (name, anchor) in enumerate(zip(MEMBERS, anchors)):
                m = self.models[name]
                preproc = m.preprocessor
                delta = e - anchor[:, None]
                ids = [0, 2, 3, 4] if name == 'v3' else [4]
                delta[ids] = np.log(e[ids] / anchor[ids, None])
                response = delta if name == 'v3' else delta/std
                src, gain, dst = preproc.alignment
                x = (((response-src)*gain+dst-preproc.center)/preproc.scale).astype('float32')
                if name == 'features36':
                    raw = self.feature_function(torch.from_numpy(x[None]))[0]
                    vec = (raw-preproc.feature_center)/preproc.feature_scale
                else:
                    vec = m.encode_prepared(dict(model_input=x, baseline_context=context))
                views[i].append(vec.numpy().astype(float))
        vectors = tuple(np.stack(v) for v in views)
        for v in vectors:
            if not np.isfinite(v).all():
                raise ValueError("Nonfinite embedding")
            v.setflags(write=False)
        sigma = np.maximum(FLOOR[:,0], logged(b).std(axis=1))
        drift = np.median(logged(b[:, -15:]), axis=1)-np.median(logged(b[:, :15]), axis=1)
        step = np.max(abs(np.diff(logged(b),axis=1)),axis=1)
        noise = np.maximum(FLOOR[:,0], np.median(abs(np.diff(logged(b),axis=1)),axis=1))
        diag = dict(drift_over_sd=(drift/sigma).tolist(), step_over_noise=(step/noise).tolist(),
                    v4_min_cos=float(np.min(vectors[1][1:] @ vectors[1][0])))
        digest = sha256(b.tobytes()+e.tobytes()+near.tobytes()).hexdigest()
        return Signature(digest, vectors, diag)


def normalize(scores):
    centered = scores - scores.mean(axis=-1, keepdims=True)
    sd = centered.std(axis=-1, keepdims=True)
    return centered / np.maximum(sd, 1e-7)


class Matcher:
    """References are opaque. Only the calling application knows their names."""
    def __init__(self, references):
        if len(references) != 3 or len({r.digest for r in references}) != 3:
            raise ValueError("Require three distinct references")
        self.refs = tuple(references)

    def match(self, query):
        if query.digest in {r.digest for r in self.refs}:
            raise ValueError("Query repeats a reference")
        # Full/full and all 36 pairs of independently reduced baseline estimates.
        branches = []
        for i in range(3):
            v = query.vectors[i]
            ref = np.stack([r.vectors[i] for r in self.refs])
            if i < 2:
                scores = np.einsum('qi,rbi->qbr', v, ref)
            else:
                scores = -np.linalg.norm(v[:,None,None,:]-ref.transpose(1,0,2)[None,:,:,:],axis=-1)
            branches.append(np.vstack([scores[0,0],scores[1:,1:].reshape(N*N,3)]))
        raw = np.stack(branches)
        center = np.median(raw, axis=1)
        # Subtract row means so a common shift does not count as a rank instability.
        relative = raw - raw.mean(axis=2,keepdims=True)
        jitter = np.sqrt(np.mean(np.var(relative,axis=1),axis=1))
        spread = center.std(axis=1)
        trust = spread / np.maximum(np.hypot(spread,jitter),1e-7)
        weights = PRIOR*trust
        if weights.sum() < 1e-10:
            raise ValueError("No separation")
        weights /= weights.sum()
        score = weights @ normalize(center)
        alternatives = np.einsum('i,ijk->jk', weights, normalize(raw))
        candidates = dict(K1=score, median_only=PRIOR@normalize(center),
                          v4_only=center[1], fixed=PRIOR@normalize(raw[:,0]),
                          V4=raw[1,0])
        def winner(s):
            return min(range(3),key=lambda i:(-s[i],self.refs[i].digest))
        predictions = {k:winner(s) for k,s in candidates.items()}
        order = np.argsort(-score)
        votes = np.bincount([winner(s) for s in alternatives],minlength=3)
        return dict(pred=predictions, scores={k:s.tolist() for k,s in candidates.items()},
                    stability=float(votes[predictions['K1']]/len(alternatives)),
                    votes=votes.tolist(), gap=float(score[order[0]]-score[order[1]]),
                    weights=weights.tolist(), trust=trust.tolist(), medians=center.tolist(),
                    disagreement=predictions['K1']!=predictions['V4'])
