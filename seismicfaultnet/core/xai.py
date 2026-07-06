"""Explainable-AI overlays for the plain U-Net (no attention gates to hook).

Honest substitutes for "where the network looked":
  - Grad-CAM on the last decoder block (class-discriminative localization).
  - Gradient saliency for a single user slice (one backward pass).
  - Occlusion sensitivity (optional, heavier) — slide a blank box, measure the
    drop in fault response.

All XAI runs on a single 128³ patch (bounded memory) and returns a 2D map for the
requested slice plus a plain-language explanation string for non-ML examiners.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import torch
import torch.nn.functional as F

from seismicfaultnet.core.model_loader import get_named_module
from seismicfaultnet.core.volume_io import znorm


@dataclass
class XaiResult:
    heatmap: np.ndarray   # 2D, normalized [0,1]
    method: str
    explanation: str


def _slice2d(vol3d: np.ndarray, axis: int, index: int) -> np.ndarray:
    index = int(np.clip(index, 0, vol3d.shape[axis] - 1))
    return np.take(vol3d, index, axis=axis)


def _to_patch_tensor(patch: np.ndarray, device: torch.device) -> torch.Tensor:
    x = znorm(patch)
    return torch.from_numpy(x).unsqueeze(0).unsqueeze(0).to(device)


def gradcam(
    model: torch.nn.Module,
    patch: np.ndarray,
    device: torch.device,
    axis: int,
    index: int,
    layer_name: str = "decoder1",
) -> XaiResult:
    """Grad-CAM over the target decoder block; return the requested 2D slice."""
    model = model.to(device).eval()
    target = get_named_module(model, layer_name)

    activations: dict[str, torch.Tensor] = {}
    grads: dict[str, torch.Tensor] = {}

    def fwd_hook(_m, _i, out):
        activations["v"] = out

    def bwd_hook(_m, _gi, gout):
        grads["v"] = gout[0]

    h1 = target.register_forward_hook(fwd_hook)
    h2 = target.register_full_backward_hook(bwd_hook)
    try:
        x = _to_patch_tensor(patch, device)
        out = model(x)                      # (1,1,D,H,W) sigmoid probs
        model.zero_grad(set_to_none=True)
        score = out.mean()                  # total fault response
        score.backward()

        act = activations["v"]              # (1,C,D,H,W)
        grad = grads["v"]                   # (1,C,D,H,W)
        weights = grad.mean(dim=(2, 3, 4), keepdim=True)
        cam = F.relu((weights * act).sum(dim=1, keepdim=True))
        cam = F.interpolate(cam, size=x.shape[2:], mode="trilinear", align_corners=False)
        cam = cam.squeeze().detach().cpu().numpy()
    finally:
        h1.remove()
        h2.remove()

    cam = (cam - cam.min()) / (cam.max() - cam.min() + 1e-8)
    hm = _slice2d(cam, axis, index)
    return XaiResult(
        heatmap=hm.astype(np.float32),
        method="Grad-CAM",
        explanation=(
            "Grad-CAM highlights the regions whose features most increased the network's "
            "fault response. Bright areas are where the model 'looked' to decide a fault is "
            "present. Because this network has no attention gates, Grad-CAM is used as the "
            "attention substitute."
        ),
    )


def saliency(
    model: torch.nn.Module,
    patch: np.ndarray,
    device: torch.device,
    axis: int,
    index: int,
) -> XaiResult:
    """Gradient saliency: |d(fault response)/d(input)| for one patch, sliced."""
    model = model.to(device).eval()
    x = _to_patch_tensor(patch, device)
    x.requires_grad_(True)
    out = model(x)
    model.zero_grad(set_to_none=True)
    out.mean().backward()
    sal = x.grad.abs().squeeze().detach().cpu().numpy()
    sal = (sal - sal.min()) / (sal.max() - sal.min() + 1e-8)
    hm = _slice2d(sal, axis, index)
    return XaiResult(
        heatmap=hm.astype(np.float32),
        method="Gradient saliency",
        explanation=(
            "Saliency shows which input amplitudes, if nudged, would most change the fault "
            "prediction — a fine-grained view of the samples the model is sensitive to."
        ),
    )


def occlusion(
    model: torch.nn.Module,
    patch: np.ndarray,
    device: torch.device,
    axis: int,
    index: int,
    occ: int = 16,
    stride: int = 8,
) -> XaiResult:
    """Occlusion sensitivity on the selected 2D slice (blank a box, measure the drop)."""
    model = model.to(device).eval()
    with torch.no_grad():
        base = model(_to_patch_tensor(patch, device)).mean().item()

    sl = _slice2d(patch, axis, index)
    Hh, Ww = sl.shape
    heat = np.zeros((Hh, Ww), dtype=np.float32)
    cover = np.zeros((Hh, Ww), dtype=np.float32)
    with torch.no_grad():
        for a in range(0, Hh - occ + 1, stride):
            for b in range(0, Ww - occ + 1, stride):
                occluded = patch.copy()
                sl2 = [slice(None)] * 3
                sl2[axis] = index
                # zero a box in the viewed slice
                region = [slice(None)] * 3
                region[axis] = index
                if axis == 0:
                    occluded[index, a:a + occ, b:b + occ] = 0.0
                elif axis == 1:
                    occluded[a:a + occ, index, b:b + occ] = 0.0
                else:
                    occluded[a:a + occ, b:b + occ, index] = 0.0
                drop = base - model(_to_patch_tensor(occluded, device)).mean().item()
                heat[a:a + occ, b:b + occ] += max(drop, 0.0)
                cover[a:a + occ, b:b + occ] += 1.0
    heat = heat / np.maximum(cover, 1e-6)
    heat = (heat - heat.min()) / (heat.max() - heat.min() + 1e-8)
    return XaiResult(
        heatmap=heat.astype(np.float32),
        method="Occlusion sensitivity",
        explanation=(
            "Occlusion blanks small boxes one at a time and measures how much the fault "
            "response drops. Bright boxes are regions the model most depends on — remove "
            "them and it stops seeing the fault."
        ),
    )
