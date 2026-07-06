"""Uncertainty via Test-Time Augmentation (TTA).

The trained model has NO dropout, so MC-Dropout is impossible. TTA is the honest,
published substitute: run several *invertible* augmentations (flips, 90° rotations,
additive noise), invert each prediction back to the original frame, and summarize the
ensemble per voxel as **mean fault probability, std (dispersion), and predictive
entropy**. Passes run sequentially (never batched) to stay VRAM-safe.

This is labeled truthfully everywhere as TTA uncertainty — not MC-Dropout.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Callable

import numpy as np
import torch

from seismicfaultnet.core.inference import run_inference

ProgressCb = Callable[[int, int], None]


@dataclass
class UncertaintyResult:
    mean: np.ndarray      # mean fault probability
    std: np.ndarray       # per-voxel dispersion across passes
    entropy: np.ndarray   # predictive entropy of the mean
    n_passes: int
    ops: list[str]


def _augment(vol: np.ndarray, op: str, sigma: float, rng: np.random.Generator):
    """Return (augmented_volume, inverse_function_for_prediction)."""
    if op == "identity":
        return vol, (lambda p: p)
    if op == "flip_il":
        return np.flip(vol, 0).copy(), (lambda p: np.flip(p, 0).copy())
    if op == "flip_xl":
        return np.flip(vol, 1).copy(), (lambda p: np.flip(p, 1).copy())
    if op == "flip_t":
        return np.flip(vol, 2).copy(), (lambda p: np.flip(p, 2).copy())
    if op == "rot90_ilxl":
        return np.rot90(vol, 1, axes=(0, 1)).copy(), (lambda p: np.rot90(p, -1, axes=(0, 1)).copy())
    if op == "noise":
        noisy = vol + rng.normal(0.0, sigma * (vol.std() + 1e-8), size=vol.shape).astype(np.float32)
        return noisy.astype(np.float32), (lambda p: p)
    raise ValueError(f"Unknown TTA op: {op}")


def _binary_entropy(p: np.ndarray) -> np.ndarray:
    eps = 1e-7
    p = np.clip(p, eps, 1 - eps)
    return (-(p * np.log(p) + (1 - p) * np.log(1 - p))).astype(np.float32)


def run_tta(
    model: torch.nn.Module,
    volume: np.ndarray,
    device: torch.device,
    *,
    patch_size: int = 128,
    overlap: int = 32,
    batch_size: int = 4,
    use_amp: bool = True,
    oom_ladder: list[int] | None = None,
    passes: int = 8,
    ops: list[str] | None = None,
    noise_sigma: float = 0.02,
    progress_cb: ProgressCb | None = None,
) -> UncertaintyResult:
    """Run `passes` TTA forward runs and summarize per-voxel uncertainty."""
    volume = np.asarray(volume, dtype=np.float32)
    ops = ops or ["flip_il", "flip_xl", "flip_t", "rot90_ilxl", "noise"]
    # Always include the identity pass; cycle through the ops for the rest.
    schedule = ["identity"] + [ops[i % len(ops)] for i in range(max(0, passes - 1))]
    rng = np.random.default_rng(42)

    acc = np.zeros(volume.shape, dtype=np.float64)
    acc_sq = np.zeros(volume.shape, dtype=np.float64)
    used_ops: list[str] = []

    for n, op in enumerate(schedule):
        aug, inverse = _augment(volume, op, noise_sigma, rng)
        res = run_inference(
            model, aug, device,
            patch_size=patch_size, overlap=overlap, batch_size=batch_size,
            blend="gaussian", use_amp=use_amp, oom_ladder=oom_ladder,
        )
        p = inverse(res.prob).astype(np.float64)
        acc += p
        acc_sq += p * p
        used_ops.append(op)
        if progress_cb:
            progress_cb(n + 1, len(schedule))

    n = len(schedule)
    mean = (acc / n).astype(np.float32)
    var = np.maximum(acc_sq / n - (acc / n) ** 2, 0.0)
    std = np.sqrt(var).astype(np.float32)
    entropy = _binary_entropy(mean)
    return UncertaintyResult(mean=mean, std=std, entropy=entropy, n_passes=n, ops=used_ops)
