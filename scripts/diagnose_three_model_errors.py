"""Swap frozen preprocessors to separate input and encoder effects."""

import json
from pathlib import Path

import numpy as np
import torch

from models_v2.learned import load_corrector
from models_v3 import IDENTITY_ARTIFACT
from models_v4.identity import fuse as fuse_v4, load as load_v4
from models_v5.december import load_holdout
from models_v5.final import MODEL_DIR, training_trials
from robonose_s3.ensemble import MEMBERS
from robonose_s3.rescnn64 import ResCNN64Predictor
from scripts.benchmark_baseline_v5 import GAS_INDEX, align, baseline_levels, read_trace, response
from scripts.benchmark_models_preprocessing import CALIBRATION_END
from scripts.benchmark_three_model_ensemble import cases, evaluate, scaled_features


OUTPUT = Path("runtime/ensemble/three_model_diagnostics.json")
FRONTS = (("mean30", "log_a023"), ("median60", "std_base"), ("pre30", "std_base"),
          ("mean30", "std_base"), ("median60", "log_a023"))
NATIVE = dict(zip(MEMBERS, ("/".join(item) for item in FRONTS[:3]), strict=True))
CHANNELS = ("A0", "A1", "A2", "A3", "BME_gas", "RH")


def margin(case, trials, scores):
    same, different = [], []
    for j in case.gallery:
        (same if trials[j].label == trials[case.query].label else different).append(j)
    hit = max(same, key=lambda j: (scores[j], trials[j].id))
    miss = max(different, key=lambda j: (scores[j], trials[j].id))
    return hit, miss, {
        "true_reference": trials[hit].id, "true_score": float(scores[hit]),
        "wrong_reference": trials[miss].id, "wrong_label": trials[miss].label, "wrong_score": float(scores[miss]),
        "true_minus_wrong": float(scores[hit] - scores[miss]),
        "same_label_gallery_size": len(same),
    }


def main():
    torch.set_num_threads(1)
    root = Path("data").resolve()
    encoder = ResCNN64Predictor(MODEL_DIR, [root])
    archive = training_trials(root, encoder, None)
    records, _ = load_holdout(root, encoder, archive)
    a = len(archive)
    trials = [*archive, *(row.trial for row in records)]
    roles = {a + i: row.role for i, row in enumerate(records)}
    unknown = [i for i in roles if roles[i] == "ordinary"]
    gallery = [i for i in roles if roles[i] != "verification"]
    batch = cases(trials, unknown, gallery, "december_cross", cross_session=True)
    if len(batch) != 18:
        raise ValueError("Expected the established 18 cross-session queries.")

    paths, names = {}, {}
    for item in sorted(root.rglob("trials/*/metadata.json"), key=lambda path: path.is_relative_to(root / "hardware")):
        metadata = json.loads(item.read_text(encoding="utf-8-sig"))
        paths.setdefault(metadata["trial_id"], item.parent)
        names.setdefault(metadata["trial_id"], metadata.get("name"))
    traces = [read_trace(paths[row.id]) for row in trials]
    baseline, exposure = (np.stack([trace[i] for trace in traces]) for i in (0, 1))
    levels = baseline_levels(baseline, traces)
    native = response(exposure, baseline, levels["median30"], "mixed")
    early = [i for i, row in enumerate(archive) if row.day <= CALIBRATION_END]
    logged = baseline.copy()
    logged[:, GAS_INDEX] = np.log(logged[:, GAS_INDEX])
    context = torch.from_numpy(logged.reshape(-1, 6, 6, 10).mean(-1).astype(np.float32).reshape(-1, 36))
    cnn = encoder.model
    mlp_v3 = load_corrector(encoder, IDENTITY_ARTIFACT)
    saved, c4, c4_filtered = load_v4(encoder)
    comparison = {}
    diagnostic = {}

    with torch.inference_mode():
        for anchor, transform in FRONTS:
            raw = response(exposure, baseline, levels[anchor], transform)
            aligned = align(raw, native, early)
            x = torch.from_numpy(((aligned - encoder.center) / encoder.scale).astype(np.float32))
            v3 = cnn.encode(mlp_v3(context, x))
            branches = (cnn.encode(x), cnn.encode(c4(context, x)), cnn.encode(c4_filtered(context, x)))
            v4 = fuse_v4(branches, saved["fusion_weights"])
            zf = scaled_features(x, list(range(a)))
            matrix = torch.stack(((v3 @ v3.T).clamp(-1, 1), (v4 @ v4.T).clamp(-1, 1), -torch.cdist(zf, zf)),
                                 dim=-1).numpy()
            key = f"{anchor}/{transform}"
            comparison[key] = {}
            for i, member in enumerate(MEMBERS):
                metric, outcomes = evaluate(trials, batch, matrix, member)
                comparison[key][member] = {"metrics": metric, "queries": outcomes}
                if NATIVE[member] != key:
                    continue
                for case, result in zip(batch, outcomes, strict=True):
                    q = case.query
                    uid = trials[q].id
                    sample = diagnostic.setdefault(uid, {"day": trials[q].day, "name": names[uid],
                                                         "true_label": trials[q].label, "members": {}})
                    best, rival, details = margin(case, trials, matrix[q, :, i])
                    sample["members"][member] = {**result, **details}
                    if member == "features36":
                        fn, fp = (zf[q] - zf[rival]).square(), (zf[q] - zf[best]).square()
                        sample["features36_squared_margin_by_channel"] = dict(
                            zip(CHANNELS, (fn - fp).reshape(6, 6).sum(1).tolist(), strict=True))
                    if member == "v4":
                        sample["v4_margin_by_branch"] = [float(w * torch.dot(z[q], z[best] - z[rival]))
                                                        for w, z in zip(saved["fusion_weights"], branches, strict=True)]

    run = {"models": NATIVE, "query_count": len(batch), "counterfactuals": comparison, "diagnostic": diagnostic}
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_text(json.dumps(run, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    for key, row in comparison.items():
        print(key, {name: item["metrics"]["top1"] for name, item in row.items()})
    print(OUTPUT)


if __name__ == "__main__":
    main()
