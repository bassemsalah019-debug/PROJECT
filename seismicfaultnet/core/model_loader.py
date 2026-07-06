"""Load the trained 3D U-Net (reusing the repo's `src.model.UNet3D`), cached.

The model, checkpoint, and architecture are the project's existing, promoted
assets — loaded unchanged (inference-only). Also exposes named submodules so
`xai.py` can attach Grad-CAM hooks.
"""

from __future__ import annotations

import sys
from functools import lru_cache
from pathlib import Path

import torch

from seismicfaultnet.core.config import REPO_ROOT, Config

# Make the repo's `src/` importable (architecture + proven helpers).
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from src.model import UNet3D  # noqa: E402


def resolve_device(cfg: Config) -> torch.device:
    want = cfg.runtime.device.lower()
    if want == "cpu":
        return torch.device("cpu")
    if want == "cuda":
        return torch.device("cuda")
    return torch.device("cuda" if torch.cuda.is_available() else "cpu")


@lru_cache(maxsize=2)
def _load_cached(checkpoint: str, device_str: str, sig: tuple) -> UNet3D:
    device = torch.device(device_str)
    in_c, out_c, enc, bott = sig
    model = UNet3D(
        in_channels=in_c,
        out_channels=out_c,
        encoder_channels=list(enc),
        bottleneck_channels=bott,
    ).to(device)
    ckpt = torch.load(checkpoint, map_location=device, weights_only=False)
    state = ckpt["model_state_dict"] if isinstance(ckpt, dict) and "model_state_dict" in ckpt else ckpt
    model.load_state_dict(state)
    model.eval()
    return model


def load_model(cfg: Config, device: torch.device | None = None) -> tuple[UNet3D, torch.device]:
    """Return (model in eval mode, device). Cached across calls."""
    device = device or resolve_device(cfg)
    sig = (
        cfg.model.in_channels,
        cfg.model.out_channels,
        tuple(cfg.model.encoder_channels),
        cfg.model.bottleneck_channels,
    )
    model = _load_cached(str(cfg.checkpoint_path), str(device), sig)
    return model, device


def count_parameters(model: torch.nn.Module) -> int:
    return sum(p.numel() for p in model.parameters())


def get_named_module(model: torch.nn.Module, name: str) -> torch.nn.Module:
    """Resolve a submodule by dotted name (e.g. 'decoder1', 'decoder1.conv')."""
    mod: torch.nn.Module = model
    for part in name.split("."):
        mod = getattr(mod, part)
    return mod


def checkpoint_meta(cfg: Config) -> dict:
    """Read light metadata from the checkpoint without building the model."""
    path = cfg.checkpoint_path
    if not path.exists():
        return {"present": False, "path": str(path)}
    ckpt = torch.load(path, map_location="cpu", weights_only=False)
    meta = {"present": True, "path": str(path), "size_mb": round(path.stat().st_size / 1e6, 1)}
    if isinstance(ckpt, dict):
        for k in ("epoch", "val_F1", "val_IoU"):
            if k in ckpt:
                meta[k] = ckpt[k]
    return meta
