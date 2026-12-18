"""Closed-set nearest-neighbour classifier for complete hardware trials."""
import numpy as np

CONFIGS = {
    "M15E": [("level", "01234", .95), ("rise", "13", .05)],
    "M25": [("level", "01234", .75), ("response", "012345", .25)],
    "B00": [("base", "012345", 1.)],
}


def blocks(signal):
    b, e = signal
    level = e.reshape(8,15,6).mean(1)
    median = np.median(b[-30:],axis=0)
    first, middle, last = [x.mean(0) for x in (level[:2], level[2:6], level[6:])]
    return dict(base=median[None], level=level, response=level-b[-30:].mean(0),
                rise=np.stack([first-median,middle-median,last-median,last-first]))


def features(key, signal):
    values = blocks(signal)
    return np.concatenate([values[name][:, list(map(int, cols))].ravel()
                           for name,cols,_ in CONFIGS[key]])


def weights(key):
    sizes = dict(base=1,level=8,rise=4,response=8)
    result = []
    for name,cols,w in CONFIGS[key]:
        n = sizes[name]*len(cols)
        result.extend([np.sqrt(w/n)]*n)
    return np.asarray(result)


def fit(key, x, y):
    center, sd = x.mean(0), x.std(0)
    mult = weights(key)/np.where(sd>1e-10,sd,1.)
    names, ids = np.unique(y, return_inverse=True)
    return dict(config=dict(key=key, method="nn", parts=CONFIGS[key]),
                classes=names.tolist(), y=ids, center=center, mult=mult, z=(x-center)*mult)


def rank(model, x):
    z = (x - np.asarray(model["center"])) * model["mult"]
    distances = np.sum((np.asarray(model["z"])-z)**2, axis=1)
    nearest = np.full(len(model["classes"]),np.inf)
    np.minimum.at(nearest, model["y"], distances)
    return sorted(zip(model["classes"],map(float,-nearest)),key=lambda p:-p[1])


def export(key, x, items):
    m = fit(key,x,[i["person"] for i in items])
    m.update(format="robonose.person.nov_dec.1",train_uuid=[i["uuid"] for i in items],
             train_sha256=[i["sha256"] for i in items])
    return {k:v.tolist() if isinstance(v,np.ndarray) else v for k,v in m.items()}
