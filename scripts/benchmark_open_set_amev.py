"""Benchmark the proposed open-set verification evidence on held December days."""

import argparse
from collections import defaultdict
from itertools import combinations
import json
from pathlib import Path

import numpy as np
import torch
from torch import nn
from torch.nn import functional as F

from models_v5.benchmark_head_features import features
from robonose_s3.ensemble import normalize
from scripts.benchmark_baseline_v5 import apply_alignment
from scripts.benchmark_learned_ensemble import Inputs
from scripts.benchmark_open_set import CHECKPOINT_DIR
from scripts.benchmark_open_set_alternatives import run
from scripts.benchmark_robust_ensemble import FIXED_PRIOR, channel_distances


OUTPUT = Path("runtime/ensemble/open_set_december")
METHODS = ("capped", "huber", "adaptive", "radius", "pearson", "derivative", "dtw",
           "relative", "llr", "soft_cnn", "amev", "siamese", "pearson_amplitude", "radius_capped")


def shape_similarity(x):
    x = x - x.mean(axis=-1, keepdims=True)
    norm = np.linalg.norm(x, axis=-1, keepdims=True)
    x = x / np.maximum(norm, 1e-9)
    return np.einsum("nct,mct->nm", x, x) / x.shape[1]


def band_dtw(x, radius=3):
    """Mean squared multichannel cost with a three-bin Sakoe–Chiba band."""
    n, _, steps = x.shape
    prev = np.full((steps + 1, n, n), np.inf)
    prev[0] = 0
    for i in range(1, steps + 1):
        curr = np.full_like(prev, np.inf)
        q = x[:, :, i - 1]
        for j in range(max(1, i - radius), min(steps, i + radius) + 1):
            difference = q[:, None, :] - x[None, :, :, j - 1]
            cost = np.mean(difference ** 2, axis=-1)
            curr[j] = cost + np.minimum(np.minimum(prev[j], curr[j - 1]), prev[j - 1])
        prev = curr
    return -np.sqrt(prev[-1] / steps)


def archive_pairs(trials, indices, fixed):
    positive, hard_negative = [], []
    for q in indices:
        query = trials[q]
        others = [j for j in indices if trials[j].day != query.day and trials[j].session != query.session]
        positive.extend((q, j) for j in others if trials[j].label == query.label)
        negative = [j for j in others if trials[j].label != query.label]
        ordered = sorted(negative, key=lambda j: (-fixed[q, j], trials[j].id))
        hard_negative.extend((q, j) for j in ordered[:3])
    return np.asarray(positive), np.asarray(hard_negative)


def train_llr(values, positive, negative):
    """Diagonal Gaussian evidence with pooled, regularized variances."""
    p, n = values[tuple(positive.T)], values[tuple(negative.T)]
    all_values = np.concatenate([p, n])
    center, scale = all_values.mean(0), np.maximum(all_values.std(0), 1e-6)
    p, n = (p - center) / scale, (n - center) / scale
    mu_p, mu_n = p.mean(0), n.mean(0)
    var = .8 * (p.var(0) + n.var(0)) / 2 + .2
    z = (values - center) / scale
    return .5 * (((z - mu_n) ** 2 - (z - mu_p) ** 2) / var).sum(-1)


def siamese_scores(embedding, positive, negative):
    q, r = embedding[:, None], embedding[None]
    paired = torch.cat(((q - r).abs(), q * r), dim=-1)
    p, n = paired[tuple(positive.T)], paired[tuple(negative.T)]
    model = nn.Sequential(nn.Linear(128, 16), nn.ReLU(), nn.Linear(16, 1))
    optimizer = torch.optim.AdamW(model.parameters(), lr=.005, weight_decay=.05)
    for _ in range(150):
        optimizer.zero_grad()
        loss = .5 * (F.softplus(-model(p)).mean() + F.softplus(model(n)).mean())
        loss.backward()
        optimizer.step()
    with torch.no_grad():
        return model(paired).squeeze(-1).numpy()


class Experiment:
    methods = METHODS

    def __init__(self, inputs, matrix, bundle):
        self.trials = inputs.trials
        archive = inputs.train
        native, _, _, near, f36, states = matrix
        fixed = normalize(native.reshape(-1, 3), "fixed_zscore", bundle["fixed"]).reshape(native.shape) @ FIXED_PRIOR
        positive, negatives = archive_pairs(self.trials, archive, fixed)
        self.pair_counts = {"positive": len(positive), "hard_negative": len(negatives)}
        sq = channel_distances(f36[:, None], f36[None])
        caps = np.maximum(np.quantile(sq[tuple(positive.T)], .9, axis=0), 1e-6)
        self.caps = caps.tolist()
        self.distance = np.sqrt(sq.sum(-1))
        self.radius = max(float(np.median(self.distance[tuple(positive.T)])), 1e-6)
        capped = -np.sqrt(np.minimum(sq, caps).sum(-1))
        scaled = np.sqrt(sq / caps)
        huber = -np.sqrt((caps * np.where(scaled <= 1., scaled ** 2, 2 * scaled - 1)).sum(-1))

        # Reliability depends on the baseline itself, before candidate selection.
        baseline = inputs.baseline
        noise = np.median(np.abs(np.diff(baseline, axis=-1)), axis=-1)
        drift = np.abs(np.median(baseline[:, :, -15:], -1) - np.median(baseline[:, :, :15], -1))
        noise_scale = np.maximum(np.median(noise[archive], axis=0), 1e-9)
        drift_scale = np.maximum(np.median(drift[archive], axis=0), 1e-9)
        weights = 1 / (1 + noise / noise_scale + drift / drift_scale)
        joint = np.sqrt(weights[:, None] * weights[None])
        adaptive = -np.sqrt((sq * joint).sum(-1) / joint.sum(-1))

        # Average consecutive four-sample windows before shape comparisons.
        response = inputs.fronts[2]
        bins = response.reshape(len(response), 6, 30, 4).mean(-1)
        pearson = shape_similarity(bins)
        derivative = shape_similarity(np.diff(bins, axis=-1))
        standardized = (bins - bins.mean(-1, keepdims=True)) / np.maximum(bins.std(-1, keepdims=True), 1e-9)
        dtw = band_dtw(standardized)
        no_a1 = -np.sqrt(np.maximum(0., sq.sum(-1) - sq[..., 1]))
        channel_scale = np.maximum(np.quantile(np.abs(response[archive]), .75, axis=(0, 2)), 1e-6)
        compatible = torch.from_numpy((response / channel_scale[None, :, None]).astype("float32"))
        relative = features(compatible).numpy().reshape(-1, 6, 6)
        relative = relative / np.maximum(np.abs(relative).sum(axis=1, keepdims=True), 1e-6)
        relative = -np.sqrt(channel_distances(relative.reshape(-1, 36)[:, None],
                                              relative.reshape(-1, 36)[None]).sum(-1))

        # Use a fixed archive scale for every mixed evidence component.
        def z(score):
            archive_scores = score[np.ix_(archive, archive)]
            off_diagonal = archive_scores[~np.eye(len(archive), dtype=bool)]
            return (score - off_diagonal.mean()) / max(float(off_diagonal.std()), 1e-6)

        amplitude = z(no_a1)
        cnn_z = z(near)
        shape = .7 * amplitude + .3 * z(pearson)
        likelihood = train_llr(np.stack([no_a1, near, pearson], axis=-1), positive, negatives)
        aligned = apply_alignment(response, tuple(np.asarray(row) for row in states[2]["alignment"]))
        tensor = torch.from_numpy(((aligned - inputs.encoder.center) / inputs.encoder.scale).astype("float32"))
        with torch.no_grad():
            embedding = inputs.encoder.model.eval().encode(tensor)
        siamese = siamese_scores(embedding, positive, negatives)
        self.static = {"capped": capped, "huber": huber, "adaptive": adaptive,
                       "pearson": pearson, "pearson_amplitude": shape, "derivative": derivative,
                       "dtw": dtw, "relative": relative, "llr": likelihood, "siamese": siamese}
        self.amplitude, self.cnn_z = amplitude, cnn_z
        self.near_valid = inputs.near_valid
        self.combined = .4 * z(capped) + .25 * z(adaptive) + .2 * z(pearson)

    def gallery_radii(self, gallery, labels):
        groups = defaultdict(list)
        for j, label in zip(gallery, labels, strict=True):
            groups[label].append(j)
        radii = {}
        for label, members in groups.items():
            pairs = defaultdict(list)
            for a, b in combinations(members, 2):
                sa, sb = self.trials[a].session, self.trials[b].session
                if sa != sb:
                    pairs[tuple(sorted((sa, sb)))].append(self.distance[a, b])
            estimates = [np.median(values) for values in pairs.values()]
            radii[label] = (sum(estimates) + 4 * self.radius) / (len(estimates) + 4)
        return radii

    def scores(self, q, gallery, labels):
        result = {name: matrix[q, gallery] for name, matrix in self.static.items()}
        radii = self.gallery_radii(gallery, labels)
        distance = self.distance[q, gallery]
        result["radius"] = -np.maximum(distance / np.array([radii[p] for p in labels]),
                                       distance / (1.5 * self.radius))
        result["radius_capped"] = .5 * (result["radius"] + result["capped"] / self.radius)
        amplitude = self.amplitude[q, gallery]
        cnn = self.cnn_z[q, gallery]
        valid = self.near_valid[q] & self.near_valid[gallery]
        maxima = {p: cnn[[i for i, label in enumerate(labels) if label == p and valid[i]]].max()
                  for p in radii if any(label == p and valid[i] for i, label in enumerate(labels))}
        margin = np.array([maxima.get(p, 0.) - max((s for k, s in maxima.items() if k != p), default=0.)
                           if p in maxima and len(maxima) >= 2 else 0. for p in labels])
        result["soft_cnn"] = np.where(valid, .65 * amplitude + .25 * cnn + .1 * margin, amplitude)
        result["amev"] = (self.combined[q, gallery] + .15 * np.where(valid, cnn, amplitude))
        return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data", type=Path, default=Path("data"))
    parser.add_argument("--targets", type=float, nargs="+", default=(.10, .25, .50))
    args = parser.parse_args()
    if any(not 0 <= target <= 1 for target in args.targets):
        parser.error("--targets must be between 0 and 1")
    torch.set_num_threads(1)
    torch.manual_seed(42)
    inputs = Inputs(args.data.resolve(strict=True))
    bundles = {name: torch.load(CHECKPOINT_DIR / filename, weights_only=True, map_location="cpu")
               for name, filename in (("gallery_bme", "gallery_z_bme.pt"), ("fixed_bme", "fixed_z_bme.pt"))}
    fixed = bundles["fixed_bme"]
    if any(bundle["base_sha256"] != inputs.hashes or bundle["fronts"] != fixed["fronts"]
           for bundle in bundles.values()):
        raise ValueError("Checkpoints disagree on frozen preprocessing or base models.")
    matrix = inputs.matrices(states=fixed["fronts"])
    experiment = Experiment(inputs, matrix, fixed)
    OUTPUT.mkdir(parents=True, exist_ok=True)
    for target in args.targets:
        result = run(inputs, matrix, bundles, target, full=True, experiment=experiment)
        result.update(pair_counts=experiment.pair_counts, channel_caps=experiment.caps)
        output = OUTPUT / f"amev_fpir_{target:g}.json"
        output.write_text(json.dumps(result, ensure_ascii=False, indent=2, allow_nan=False) + "\n",
                          encoding="utf-8")
        print(output, flush=True)


if __name__ == "__main__":
    main()
