"""Exploratory K2: suppress directions sensitive to baseline choice at enrollment."""
import numpy as np

PRIOR = np.array([.15,.57,.28])


class Subspace:
    def __init__(self, signatures):
        # Rows are within-trial differences, never differences between people.
        perturb = np.concatenate([v[1:]-v[0] for v in signatures], axis=0)
        _, singular, vt = np.linalg.svd(perturb, full_matrices=False)
        power = singular**2
        # If all perturbations are zero the transform is the identity.
        if power.sum() < 1e-14:
            self.shrink = np.zeros(len(power))
        else:
            ridge = (power @ power) / power.sum()
            self.shrink = 1 - np.sqrt(ridge / (ridge + power))
        self.vt = vt

    def project(self, matrix):
        return matrix - ((matrix @ self.vt.T) * self.shrink) @ self.vt


def unit_rows(x):
    return x / np.maximum(np.linalg.norm(x, axis=-1, keepdims=True),1e-12)


class K2:
    def __init__(self, references):
        if len(references)!=3 or len({r.digest for r in references})!=3:
            raise ValueError('Require three different references')
        self.ids = tuple(r.digest for r in references)
        self.spaces = []
        self.refs = []
        for j in range(3):
            matrices = [r.vectors[j] for r in references]
            space = Subspace(matrices)
            self.spaces.append(space)
            self.refs.append(space.project(np.stack([v[0] for v in matrices])))

    def match(self, query):
        if query.digest in self.ids:
            raise ValueError('Query repeats a reference')
        component = []
        for i, (space, bank) in enumerate(zip(self.spaces, self.refs)):
            q = space.project(query.vectors[i][0])
            if i < 2:
                s = unit_rows(bank) @ unit_rows(q)
            else:
                s = -np.linalg.norm(bank-q, axis=1)
            component.append(s)
        scores = np.stack(component)
        z = (scores - scores.mean(axis=1, keepdims=True))/np.maximum(
            scores.std(axis=1, keepdims=True),1e-7)
        options = {'K2':scores[1], 'K2_mix':PRIOR @ z}
        return dict(pred={m:min(range(3),key=lambda j:(-s[j], self.ids[j]))
                          for m,s in options.items()},
                    scores={m:s.tolist() for m,s in options.items()})
