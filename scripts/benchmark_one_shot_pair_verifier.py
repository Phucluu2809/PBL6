"""Pair logistic controls fit only on November archive identities and sessions."""

from collections import Counter
from itertools import combinations

import numpy as np
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import roc_auc_score
from sklearn.preprocessing import StandardScaler


def archive_pairs(trials, indices):
    pairs = [(a, b) for a, b in combinations(indices, 2)
             if trials[a].session != trials[b].session and trials[a].day != trials[b].day]
    labels = np.array([trials[a].label == trials[b].label for a, b in pairs])
    groups = [tuple(sorted(((trials[a].label, trials[a].session), (trials[b].label, trials[b].session))))
              for a, b in pairs]
    counts = Counter(groups)
    weights = np.array([1 / counts[g] for g in groups])
    for label in (False, True):
        total = weights[labels == label].sum()
        if not total:
            return None
        weights[labels == label] *= len(pairs) / (2 * total)
    return np.asarray(pairs).T, labels, weights


def fit(matrix, pairs):
    (a, b), labels, weights = pairs
    x = matrix[a, b]
    scaler = StandardScaler().fit(x, sample_weight=weights)
    model = LogisticRegression(C=.3).fit(scaler.transform(x), labels, sample_weight=weights)
    return scaler, model


def fit_verifiers(bench):
    trials, archive = bench.inputs.trials, bench.inputs.train
    identities = sorted({trials[i].label for i in archive})
    pairs = archive_pairs(trials, archive)
    if len(identities) < 6 or pairs is None:
        return {}, {"status": "INSUFFICIENT_ARCHIVE"}
    native = bench.matrix[0]
    matrices = {"pair_logistic_f0": native,
                "pair_logistic_f2": np.concatenate([native, bench.residuals], axis=-1)}
    diagnostics = {}
    scores = {}
    for name, matrix in matrices.items():
        folds = []
        for held in np.array_split(identities, 3):
            test_people = set(held)
            train_pairs = archive_pairs(trials, [i for i in archive if trials[i].label not in test_people])
            validation = archive_pairs(trials, [i for i in archive if trials[i].label in test_people])
            if train_pairs is None or validation is None:
                continue
            scaler, model = fit(matrix, train_pairs)
            (a, b), labels, weights = validation
            values = model.decision_function(scaler.transform(matrix[a, b]))
            folds.append({"held_out_head_identities": sorted(test_people), "pairs": int(len(labels)),
                          "positives": int(labels.sum()), "auc": float(roc_auc_score(labels, values, sample_weight=weights))})
        if not folds:
            diagnostics[name] = {"status": "NO_GROUPED_VALIDATION"}
            continue
        scaler, model = fit(matrix, pairs)
        scores[name] = model.decision_function(scaler.transform(matrix.reshape(-1, matrix.shape[-1]))).reshape(native.shape[:2])
        diagnostics[name] = {"archive_people": len(identities), "archive_trials": len(archive),
                             "archive_sessions": len({trials[i].session for i in archive}),
                             "pairs": len(pairs[1]), "positives": int(pairs[1].sum()), "grouped_validation": folds,
                             "c": model.C, "center": scaler.mean_.tolist(), "scale": scaler.scale_.tolist(),
                             "coefficients": model.coef_[0].tolist(), "intercept": float(model.intercept_[0])}
    return scores, diagnostics
