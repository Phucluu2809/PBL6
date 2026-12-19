"""Nearest neighbour and multiclass RBF kernel ridge on trial responses."""
import numpy as np

from responses import CONFIGS, features


def fit(key, x, y):
    center, sd = x.mean(0), x.std(0)
    mult = (1/np.sqrt(x.shape[1]))/np.where(sd>1e-10,sd,1.)
    names, ids = np.unique(y, return_inverse=True)
    model = dict(config=dict(key=key, method="nn", parts=CONFIGS[key]),
                classes=names.tolist(), y=ids, center=center, mult=mult, z=(x-center)*mult)
    if key.startswith("K_"):
        z=model["z"]
        sq=np.sum(z*z,axis=1)
        gram=np.exp(-np.maximum(0,sq[:,None]+sq[None,:]-2*z@z.T))
        model["config"].update(method="rbf",ridge=.2)
        model["alpha"]=np.linalg.solve(gram+.2*np.eye(len(z)),np.eye(len(names))[ids])
    return model


def rank(model, x):
    z = (x - np.asarray(model["center"])) * model["mult"]
    distances = np.sum((np.asarray(model["z"])-z)**2, axis=1)
    if model["config"]["method"]=="rbf":
        nearest=np.exp(-(np.exp(-distances) @ model["alpha"]))
    else:
        nearest = np.full(len(model["classes"]),np.inf)
        np.minimum.at(nearest, model["y"], distances)
    return sorted(zip(model["classes"],map(float,-nearest)),key=lambda p:-p[1])


def export(key, x, items):
    m = fit(key,x,[i["person"] for i in items])
    m.update(format="robonose.person.delta.1",train_uuid=[i["uuid"] for i in items],
             train_sha256=[i["sha256"] for i in items])
    return {k:v.tolist() if isinstance(v,np.ndarray) else v for k,v in m.items()}
