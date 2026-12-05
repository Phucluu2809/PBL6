"""V5 signal preparation and checkpoint-backed offline inference."""

from dataclasses import dataclass
from functools import partial
from pathlib import Path

import torch
from torch import nn

from models_v2.learned import BaselineCorrector, checkpoint_hash, inputs as v2_inputs
from models_v3.identity import filter_exposure

from .features import inputs as robust_inputs


class AdaptiveCorrector(BaselineCorrector):
    """Learn a small per-trial gain within the existing total correction budget."""

    def __init__(self, gain=0.5, relative_context=False):
        super().__init__(gain, relative_context, input_features=48)
        self.network[-1] = nn.Linear(16, 18)
        nn.init.zeros_(self.network[-1].weight)
        nn.init.zeros_(self.network[-1].bias)

    def forward(self, baseline, exposure):
        features = ((self.context(baseline) - self.center) / self.scale).clamp(-4, 4)
        offset, slope, gain = self.network(features).tanh().unsqueeze(-1).chunk(3, dim=1)
        additive = 0.5 * self.gain * (offset + slope * self.time)
        delta = additive + 0.10 * gain * exposure
        return exposure + delta.clamp(-0.5, 0.5)


def smooth_three(exposure, alpha):
    """Apply a symmetric filter to exposure alone and preserve its endpoints."""
    middle = exposure[..., 1:-1]
    neighbors = (exposure[..., :-2] + exposure[..., 2:]) * 0.5
    filtered = middle + alpha * (neighbors - middle)
    return torch.cat((exposure[..., :1], filtered, exposure[..., -1:]), dim=-1)


def fixed_reference(exposure):
    return smooth_three(exposure, 0.25)


class AdaptiveDenoiser(BaselineCorrector):
    """Predict offset, slope, and a bounded three-point filter for each channel."""

    def __init__(self, gain=0.5, relative_context=False, *, alpha_radius=0.25):
        super().__init__(gain, relative_context, input_features=48)
        self.alpha_radius = alpha_radius
        # The new head is zero-initialized, so preserve the RNG state used by training.
        with torch.random.fork_rng(devices=[]):
            self.network[-1] = nn.Linear(16, 18)
        nn.init.zeros_(self.network[-1].weight)
        nn.init.zeros_(self.network[-1].bias)

    def coefficients(self, baseline):
        features = ((self.context(baseline) - self.center) / self.scale).clamp(-4, 4)
        offset, slope, smoothing = self.network(features).tanh().unsqueeze(-1).chunk(3, dim=1)
        return 0.5 * offset, 0.5 * slope, 0.25 + self.alpha_radius * smoothing

    def stages(self, baseline, exposure):
        offset, slope, alpha = self.coefficients(baseline)
        filtered = smooth_three(exposure, alpha)
        return filtered, filtered + self.gain * (offset + slope * self.time)

    def forward(self, baseline, exposure):
        return self.stages(baseline, exposure)[1]


@dataclass(frozen=True)
class Pipeline:
    statistic: str | None
    smoothing: str
    adaptive_gain: bool = False
    alpha_radius: float = 0.0

    def reader(self, folder, encoder):
        if self.statistic is None:
            return v2_inputs(folder, encoder)
        return robust_inputs(folder, encoder, window_statistic=self.statistic)

    def prepare_exposure(self, exposure):
        return exposure if self.smoothing == "none" else filter_exposure(exposure, self.smoothing)

    def model_factory(self):
        if self.alpha_radius:
            return partial(AdaptiveDenoiser, alpha_radius=self.alpha_radius)
        if self.adaptive_gain:
            return AdaptiveCorrector
        return partial(BaselineCorrector, input_features=36 if self.statistic is None else 48)

    def reference_transform(self):
        return fixed_reference if self.alpha_radius else None


V3_CONTROL = "v3_refit"
PIPELINES = {
    V3_CONTROL: Pipeline(None, "light3"),
    "v5_mean_original": Pipeline("mean", "none"),
    "v5_mean_light3": Pipeline("mean", "light3"),
    "v5_median_light3": Pipeline("median", "light3"),
    "v5_median_light3_gain": Pipeline("median", "light3", adaptive_gain=True),
}
DEFAULT_CHECKPOINT = Path(__file__).parent / "bao_cao" / "upgrade" / "model_v5.pt"
FINAL_PIPELINES = {
    "v5_median_light3": PIPELINES["v5_median_light3"],
    "v5_median_adaptive": Pipeline("median", "none", alpha_radius=0.25),
    "v5_median_adaptive_narrow": Pipeline("median", "none", alpha_radius=0.125),
}


def load_selected(encoder, path=DEFAULT_CHECKPOINT):
    checkpoint = torch.load(path, map_location="cpu", weights_only=True)
    if checkpoint["schema"] != 1 or any(
        checkpoint[key] != checkpoint_hash(encoder.model_dir / name)
        for name, key in (("model.pt", "encoder_sha256"), ("model.json", "settings_sha256"))
    ):
        raise ValueError("Checkpoint V5 không khớp ResCNN64 và scaler gốc.")
    pipeline = {**PIPELINES, **FINAL_PIPELINES}[checkpoint["selected"]]
    model = pipeline.model_factory()(**checkpoint["corrector_options"])
    model.load_state_dict(checkpoint["weights"], strict=True)
    return checkpoint, pipeline, model.eval()


def transform(folder, encoder, pipeline, corrector):
    """Return the three exposure stages, plus the original QC metadata."""
    baseline, normalized, info = pipeline.reader(folder, encoder)
    with torch.inference_mode():
        if pipeline.alpha_radius:
            filtered, adjusted = corrector.stages(baseline[None], normalized[None])
            return normalized, filtered[0], adjusted[0], info
        filtered = pipeline.prepare_exposure(normalized)
        adjusted = corrector(baseline[None], filtered[None])[0]
    return normalized, filtered, adjusted, info


def embedding(folder, encoder, pipeline, corrector):
    _, _, adjusted, info = transform(folder, encoder, pipeline, corrector)
    with torch.inference_mode():
        return encoder.model.encode(adjusted[None])[0], info
