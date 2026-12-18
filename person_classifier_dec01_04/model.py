"""Small-sample multiclass models. Numpy only, no pretrained inputs."""
import numpy as np

# A tuple is a block (representation, columns, weight).
MOS, ALL, GAS = "0123", "012345", "01234"


def blocks(trial):
    b, e, r = trial
    base = np.median(b[-30:], axis=0)
    ex = e.reshape(8, 15, 6).mean(axis=1)
    rec = r.reshape(4, 15, 6).mean(axis=1)
    onset = ex[:1]
    pre = np.median(b[:30], axis=0)
    # Independent channel slopes, in original units, per 30 seconds.
    slope = np.stack([np.linspace(-1, 1, 30) @ part / 5.345
                      for part in e.reshape(4, 30, 6)])
    return {
        "base": base[None],
        "level": ex,
        "delta": ex - base,
        "response": ex - b[-30:].mean(0),
        "cycle": np.vstack((ex, rec)) - base,
        "release": rec - ex[-2:].mean(0),
        "shape": ex - onset,
        "slope": slope,
        "early": ex - pre,
        "rise": np.vstack((ex[:2].mean(0) - base, ex[2:6].mean(0) - base,
                           ex[-2:].mean(0) - base, rec[-2:].mean(0) - ex[-2:].mean(0))),
        "contrast": ex - rec[-1:],
        "mean": ex.mean(0, keepdims=True),
        "drift": np.stack((b[-15:].mean(0) - b[:15].mean(0), ex[-1] - ex[0],
                           rec[-1] - rec[0])),
    }


def config(key, method, *parts, **options):
    return dict(key=key, method=method, parts=list(parts), **options)


def candidates():
    return [
        config("M01", "centroid", ("delta", ALL, 1)),
        config("M02", "nn", ("delta", ALL, 1)),
        config("M03", "ridge", ("cycle", ALL, 1)),
        config("M04", "nn", ("shape", ALL, 1)),
        config("M05", "nn", ("level", ALL, 1)),
        config("M06", "nn", ("level", GAS, 1)),
        config("M07", "ridge", ("level", GAS, 1)),
        config("M08", "nn", ("level", MOS, 1)),
        config("M09", "nn", ("level", GAS, .95), ("delta", ALL, .05)),
        config("M10", "nn", ("level", GAS, .95), ("contrast", GAS, .05)),
        config("M11", "nn", ("level", ALL, .97), ("cycle", ALL, .03)),
        config("M12", "nn", ("level", MOS, .98), ("shape", GAS, .02)),
        config("M13", "nn", ("level", ALL, .9), ("cycle", ALL, .1)),
        config("M14", "nn", ("level", ALL, .8), ("delta", ALL, .2)),
        config("M15", "nn", ("level", GAS, .95), ("rise", "13", .05)),
        config("M16", "nn", ("level", ALL, .95), ("rise", "1", .05)),
        config("M17", "nn", ("level", ALL, .95), ("slope", GAS, .05)),
        config("M18", "nn", ("level", ALL, .95), ("early", ALL, .05)),
        config("M19", "nn", ("level", "1234", .95), ("delta", ALL, .05)),
        config("M20", "nn", ("level", "1234", .95), ("rise", "13", .05)),
        config("M21", "nn", ("level", "12345", .95), ("cycle", ALL, .05)),
        config("M22", "nn", ("level", ALL, .9), ("rise", "1345", .1)),
        config("M23", "nn", ("level", ALL, .9), ("rise", "13", .05), ("delta", ALL, .05)),
        config("M24", "nn", ("level", "1234", .9), ("rise", "13", .05), ("delta", ALL, .05)),
    ]


CONTROL = config("B00", "nn", ("base", ALL, 1))


def followups():
    # A separate bank. Never change the original development leaderboard or lock.
    return [config(f"M{25+i:02d}", method, ("level", GAS, 1-w), ("response", ALL, w))
            for i, (method, w) in enumerate((m, w) for m in ("nn", "robust") for w in (.25, .5, .75))]


def feature(parts, views):
    return np.concatenate([views[name][:, list(map(int, cols))].ravel() for name, cols, _ in parts])


def fit(cfg, views, labels):
    parts = cfg["parts"]
    x = np.stack([feature(parts, v) for v in views])
    center = x.mean(axis=0)
    scale = x.std(axis=0)
    weights = []
    for name, cols, weight in parts:
        n = views[0][name].shape[0] * len(cols)
        weights.extend([np.sqrt(weight / n)] * n)
    mult = np.array(weights) / np.where(scale > 1e-10, scale, 1.)
    z = (x - center) * mult
    names, y = np.unique(labels, return_inverse=True)
    target = np.eye(len(names))[y]
    model = dict(config=cfg, classes=names.tolist(), center=center.tolist(), mult=mult.tolist())
    if cfg["method"] == "centroid":
        z = (target.T @ z) / target.sum(0)[:, None]
    elif cfg["method"] == "ridge":
        gram = np.exp(-np.sum((z[:, None] - z[None]) ** 2, axis=-1))
        model["weights"] = np.linalg.solve(gram + np.eye(len(z)) * .1, target).tolist()
    else:
        model["y"] = y.tolist()
    model["z"] = z.tolist()
    return model


def rank(model, view):
    cfg = model["config"]
    x = feature(cfg["parts"], view)
    z = np.asarray(model["z"])
    q = (x - model["center"]) * model["mult"]
    d = np.sum((z - q) ** 2, axis=1)
    if cfg["method"] == "robust":
        # Cauchy loss on standardized coordinates, then average within each block.
        d = np.zeros(len(z))
        offset = 0
        for name, cols, weight in cfg["parts"]:
            n = view[name].shape[0] * len(cols)
            sl = slice(offset, offset + n)
            d += weight * np.log1p((z[:, sl] - q[sl]) ** 2 * n / weight).mean(axis=1)
            offset += n
    if cfg["method"] == "centroid":
        scores = -d
    elif cfg["method"] == "ridge":
        scores = np.exp(-d) @ model["weights"]
    else:
        y = np.asarray(model["y"])
        scores = [-float(d[y == c].min()) for c in range(len(model["classes"]))]
    return sorted(zip(model["classes"], map(float, scores)), key=lambda v: -v[1])
