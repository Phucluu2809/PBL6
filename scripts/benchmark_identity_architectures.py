"""Compare compact identity encoders with V4 on the same exposure tensors."""

import json
from pathlib import Path
from statistics import median
from time import perf_counter

import numpy as np
import torch
from torch import nn
from torch.nn import functional as F

from models_v2.improve import ranks, summarize
from models_v4.identity import fuse, load as load_v4
from models_v5.benchmark_head_features import features
from models_v5.december import evaluate_scores, load_holdout
from models_v5.final import MODEL_DIR, hardware_trials, training_trials
from robonose_s3.rescnn64 import ResCNN64Predictor
from scripts.benchmark_baseline_v5 import GAS_INDEX, align, baseline_levels, pair_metrics, read_trace, response
from scripts.benchmark_models_preprocessing import CALIBRATION_END


OUTPUT = Path("runtime/benchmark_identity_architectures.json")
SEEDS = (13, 42, 81)


def whiten_within_label(train, labels):
    residuals = train.clone()
    for label in set(labels):
        index = [i for i, item in enumerate(labels) if item == label]
        residuals[index] -= train[index].mean(0)
    cov = residuals.T @ residuals / (len(train) - len(set(labels)))
    identity = torch.eye(cov.shape[0])
    covariance = .5 * cov + (.5 * cov.diag().mean().clamp_min(.05) + .05) * identity
    eigenvalues, eigenvectors = torch.linalg.eigh(covariance)
    return (eigenvectors * eigenvalues.rsqrt()) @ eigenvectors.T


def fit_mlp(train, archive, seed):
    """Learn a shared embedding from cross-day labeled pairs."""
    torch.manual_seed(seed)
    model = nn.Sequential(nn.Linear(36, 24), nn.GELU(), nn.Linear(24, 12))
    optimizer = torch.optim.AdamW(model.parameters(), lr=.003, weight_decay=.02)
    different_day = torch.tensor([[a.day != b.day for b in archive] for a in archive])
    same_label = torch.tensor([[a.label == b.label for b in archive] for a in archive])
    positive, negative = different_day & same_label, different_day & ~same_label
    for _ in range(40):
        embedding = F.normalize(model(train), dim=-1)
        cosine = embedding @ embedding.T
        loss = (1 - cosine[positive]).mean() + F.relu(cosine[negative] - .2).mean()
        optimizer.zero_grad(set_to_none=True)
        loss.backward()
        optimizer.step()
    return model.eval()


def measure(action):
    action()
    durations = []
    for _ in range(5):
        start = perf_counter()
        action()
        durations.append((perf_counter() - start) * 1e3)
    return median(durations)


def main():
    torch.set_num_threads(1)
    data = Path("data").resolve()
    encoder = ResCNN64Predictor(MODEL_DIR, [data])
    archive = training_trials(data, encoder, None)
    hardware = hardware_trials(data, encoder, archive)
    records, excluded = load_holdout(data, encoder, archive)
    december = [row.trial for row in records]
    trials = [*archive, *hardware, *december]
    a, h = len(archive), len(archive) + len(hardware)
    paths = {}
    for path in sorted(data.rglob("trials/*/metadata.json"), key=lambda p: p.is_relative_to(data / "hardware")):
        meta = json.loads(path.read_text(encoding="utf-8-sig"))
        paths.setdefault(meta["trial_id"], path.parent)
    traces = [read_trace(paths[row.id]) for row in trials]
    baseline, exposure = (np.stack([trace[i] for trace in traces]) for i in (0, 1))
    levels = baseline_levels(baseline, traces)
    native = response(exposure, baseline, levels["median30"], "mixed")
    calibrate = [i for i, row in enumerate(archive) if row.day <= CALIBRATION_END]
    logged = baseline.copy()
    logged[:, GAS_INDEX] = np.log(logged[:, GAS_INDEX])
    contexts = torch.from_numpy(logged.reshape(-1, 6, 6, 10).mean(-1).astype(np.float32).reshape(-1, 36))
    v4, corrector, filtered = load_v4(encoder)
    result = {}

    def evaluate(matrix, cosine):
        scores = matrix[h:, h:]
        dec = evaluate_scores(records, scores.tolist())
        pairs = pair_metrics(scores, december, cosine=cosine)
        hw = summarize(ranks(hardware, hardware, matrix[a:h, a:h], cross_session=True))
        return {"december": dec, "hardware": hw, "pairs": pairs}

    for anchor in ("median60", "pre30"):
        scaled = response(exposure, baseline, levels[anchor], "std_base")
        aligned = align(scaled, native, calibrate)
        x = torch.from_numpy(((aligned - encoder.center) / encoder.scale).astype(np.float32))
        with torch.inference_mode():
            def v4_encode():
                cnn = encoder.model.encode
                return fuse((cnn(x), cnn(corrector(contexts, x)), cnn(filtered(contexts, x))), v4["fusion_weights"])

            embedding = v4_encode()
            result[f"{anchor}/V4"] = evaluate((embedding @ embedding.T).clamp(-1, 1), True)
            result[f"{anchor}/V4"]["encode_ms_per_trial"] = measure(v4_encode) / len(trials)
            raw = features(x)
            fit = raw[:a]
            center = fit.quantile(.5, dim=0)
            spread = ((fit.quantile(.75, dim=0) - fit.quantile(.25, dim=0)) / 1.349).clamp_min(.05)
            normalized = (raw - center) / spread
            whiten = whiten_within_label(normalized[:a], [row.label for row in archive])
            for name, transform in (("Features36", lambda: (features(x) - center) / spread),
                                    ("Features36-Mahalanobis", lambda: ((features(x) - center) / spread) @ whiten)):
                vector = transform()
                result[f"{anchor}/{name}"] = evaluate(-torch.cdist(vector, vector), False)
                result[f"{anchor}/{name}"]["encode_ms_per_trial"] = measure(transform) / len(trials)

        normalized = normalized.clone()
        for seed in SEEDS:
            model = fit_mlp(normalized[:a], archive, seed)
            with torch.inference_mode():
                def mlp_encode():
                    return F.normalize(model((features(x) - center) / spread), dim=-1)

                z = mlp_encode()
                result[f"{anchor}/MLP-{seed}"] = evaluate((z @ z.T).clamp(-1, 1), True)
                result[f"{anchor}/MLP-{seed}"]["encode_ms_per_trial"] = measure(mlp_encode) / len(trials)

    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_text(json.dumps({"archive": a, "hardware": len(hardware), "december": len(december),
                                  "excluded": excluded, "mlp_parameters": sum(p.numel() for p in model.parameters()),
                                  "results": result}, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(OUTPUT)
    for name, row in result.items():
        print(name, *(row["december"][key]["top1"] for key in ("cross_session", "verification")),
              row["hardware"]["top1"], round(row["pairs"]["auc"], 3), round(row["encode_ms_per_trial"], 3))


if __name__ == "__main__":
    main()
