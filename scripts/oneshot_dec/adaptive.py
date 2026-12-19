"""One-shot encoders. No labels, times of day or other trials enter encode()."""
from dataclasses import dataclass
import itertools

import numpy as np

FLOOR = np.array([.375] * 4 + [.1])  # mV, 100*ln(ohms)
CHANNELS = ('A0', 'A1', 'A2', 'A3', 'Gas')


@dataclass
class Trace:
    offset: np.ndarray
    reliability: np.ndarray
    noise: np.ndarray
    blocks: np.ndarray
    wait: np.ndarray


def blocks(x):
    return np.median(x.reshape(-1, 5, 5), axis=1)


def describe(baseline, wait, exposure):
    """Input arrays use mV and 100*ln(ohms) in the first five columns."""
    b, w, e = [np.asarray(a, dtype=float)[:, :5] for a in (baseline, wait, exposure)]
    if b.shape != (60, 5) or e.shape != (120, 5) or w.shape not in ((90, 5), (91, 5)):
        raise ValueError("Expect 60, 90 or 91, and 120 samples in the respective phases")
    if not all(np.isfinite(a).all() for a in (b, w, e)):
        raise ValueError("Invalid channel")
    anchor = np.median(b[-30:], axis=0)
    noise = np.maximum(np.std(b, axis=0, ddof=1), FLOOR)
    trend = np.median(b[-15:], axis=0) - np.median(b[:15], axis=0)
    shift = np.median(w[-30:], axis=0) - anchor
    # Never attribute the whole WAIT response to drift.
    offset = np.where(shift * trend > 0,
                      np.sign(shift) * np.minimum.reduce([abs(shift), abs(trend), noise]), 0)
    curve = blocks(e - anchor)
    snr = np.median(abs(curve), axis=0) / noise
    reliability = .2 + .8 * snr / (snr + 2)
    return Trace(offset, reliability, noise, curve, blocks(w[-90:] - anchor))


def normalize(x, axis=0):
    return x / np.maximum(np.linalg.norm(x, axis=axis, keepdims=True), 1e-12)


def temporal_distance(a, b, weights):
    """Sakoe-Chiba radius 2, mean squared channel distance, square root at end."""
    n = len(a)
    cost = ((a[:, None] - b[None, :]) ** 2) @ weights
    d = np.full((n + 1, n + 1), np.inf)
    d[0, 0] = 0
    for i in range(1, n + 1):
        for j in range(max(1, i - 2), min(n, i + 2) + 1):
            d[i, j] = cost[i-1, j-1] + min(d[i-1, j], d[i, j-1], d[i-1, j-1])
    return d[n, n] ** .5


def multi(a, b, drift=True, weight=True, omit=None):
    """D: reliability-weighted version of the three branches from round 1."""
    x, y = [t.blocks - (t.offset if drift else 0) for t in (a, b)]
    w = np.sqrt(a.reliability * b.reliability) if weight else np.ones(5)
    if omit is not None:
        w[omit] = 0
    w /= w.sum()
    u, v = [normalize(z - z.mean(0)) for z in (x, y)]
    time = 2 * np.exp(-temporal_distance(u, v, w)) - 1
    shape = (w @ np.sum(normalize(x) * normalize(y) + u*v, axis=0) + time) / 3
    slope = w @ np.sum(normalize(np.diff(x, axis=0)) * normalize(np.diff(y, axis=0)), axis=0)
    i, j = np.triu_indices(5, 1)
    corr = 1 - np.average(abs(u.T @ u - v.T @ v)[i, j], weights=w[i] * w[j])
    return (shape + slope + corr) / 3


def v4_vectors(model, arrays, trace):
    """E: keep frozen encoder and measured context. Only transform its input."""
    pre = model.preprocessor
    source, gain, target = pre.alignment
    x = arrays['response']
    assert x.shape == (6, 120)
    # Map the incremental shift to the native V4 units and standard deviations.
    native = trace.offset / np.array([1000]*4 + [100])
    shift = native[:, None] / arrays['response_denominator'][:5].reshape(5, 1)

    def encode(z):
        a = ((z-source)*gain + target-pre.center) / pre.scale
        return model.encode_prepared(dict(arrays, model_input=a.astype('float32'))).numpy()

    original = encode(x)
    np.testing.assert_allclose(original, model.encode_prepared(arrays).numpy(), atol=1e-6)
    result = {'V4': original}
    for name, drift, weight in [('E_drift', True, False), ('E_weight', False, True),
                                ('E', True, True)]:
        z = x.copy()
        if drift:
            z[:5] -= shift
        if weight:
            z[:5] *= np.sqrt(trace.reliability[:, None])
        result[name] = encode(z)
    # Isolate two augmentation choices. Query stays unaltered for both.
    amp, time = [original], [original]
    for gain_factor in (.85, 1.15):
        z = x.copy()
        z[:4] *= gain_factor
        amp.append(encode(z))
    grid = np.arange(120)
    for speed, delay in itertools.product((.93, 1.07), (-2, 2)):
        z = x.copy()
        z[:5] = [np.interp((grid-delay)*speed, grid, row) for row in x[:5]]
        time.append(encode(z))
    result['Amp'] = normalize(np.mean(amp, axis=0))
    result['Time'] = normalize(np.mean(time, axis=0))
    return result


def phase_vector(x, noise):
    """F: compress channel peaks without losing relative magnitude or sign."""
    z = np.arcsinh(x / noise)
    # Six temporal windows, each keeping the five sensor values.
    return normalize(np.median(z.reshape(6, -1, 5), axis=1).ravel())


def encode_phases(t):
    return {'F_wait': phase_vector(t.wait, t.noise),
            'F_exp': phase_vector(t.blocks, t.noise),
            'F_change': phase_vector(t.blocks - np.median(t.wait[-6:], axis=0), t.noise)}


def compare(a, b, va, vb, pa, pb):
    scores = {'D_base': multi(a, b, False, False), 'D_drift': multi(a, b, True, False),
              'D_weight': multi(a, b, False, True), 'D': multi(a, b)}
    for i, name in enumerate(CHANNELS):
        scores['D_no_' + name] = multi(a, b, omit=i)
    for name in va:
        query = va['V4'] if name in ('Time', 'Amp') else va[name]
        scores[name] = query @ vb[name]
    scores.update({name: pa[name] @ pb[name] for name in pa})
    scores['F'] = np.mean([scores[k] for k in pa])
    return {k: float(v) for k, v in scores.items()}


class CenteredGallery:
    """G: subtract the centroid learned from three frozen V4 references only."""
    def __init__(self, refs):
        refs = np.asarray(refs, dtype=np.float64)
        if refs.ndim != 2 or len(refs) != 3 or not np.isfinite(refs).all():
            raise ValueError("Three finite reference vectors required")
        self.center = refs.mean(axis=0)
        self.residuals = refs - self.center
        self.directions = normalize(self.residuals, axis=1)

    def score(self, query):
        delta = np.asarray(query, dtype=np.float64) - self.center
        return {'G_dot': (self.residuals @ delta).tolist(),
                'G': (self.directions @ normalize(delta)).tolist()}
