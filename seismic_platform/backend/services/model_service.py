"""Model service: load the promoted 3D U-Net exactly once (inference-only).

Reuses `seismicfaultnet.core.model_loader` + the repo's `src.model.UNet3D`. The
checkpoint (outputs/checkpoints/best_model.pth, epoch 207) is never modified.
"""

from __future__ import annotations

import threading
from typing import Any

# seismicfaultnet.core imports add REPO_ROOT to sys.path and expose the model.
from seismicfaultnet.core.config import load_config
from seismicfaultnet.core.model_loader import (
    checkpoint_meta,
    count_parameters,
    load_model,
    resolve_device,
)

_LOCK = threading.Lock()
_STATE: dict[str, Any] = {"model": None, "device": None, "cfg": None, "loaded": False}
# Serialise inference — single model instance, torch CPU is not re-entrant-safe.
INFER_LOCK = threading.Lock()


def get_config():
    if _STATE["cfg"] is None:
        _STATE["cfg"] = load_config()
    return _STATE["cfg"]


def _ensure_checkpoint(cfg) -> None:
    """If the checkpoint is absent, fetch it from a private HF model repo.

    Used by the public HF Space deployment: weights live in a private repo and
    are downloaded at startup with WEIGHTS_TOKEN (Space secret). No-op locally.
    """
    import os

    p = cfg.checkpoint_path
    if p.exists():
        return
    repo = os.environ.get("WEIGHTS_REPO")
    if not repo:
        return
    from huggingface_hub import hf_hub_download

    p.parent.mkdir(parents=True, exist_ok=True)
    hf_hub_download(repo_id=repo, filename=p.name,
                    token=os.environ.get("WEIGHTS_TOKEN"), local_dir=str(p.parent))


def ensure_loaded() -> None:
    """Idempotently load the model into memory (called at startup)."""
    if _STATE["loaded"]:
        return
    with _LOCK:
        if _STATE["loaded"]:
            return
        cfg = get_config()
        _ensure_checkpoint(cfg)
        model, device = load_model(cfg)
        _STATE["model"] = model
        _STATE["device"] = device
        _STATE["loaded"] = True


def get_model():
    ensure_loaded()
    return _STATE["model"], _STATE["device"]


def is_loaded() -> bool:
    return bool(_STATE["loaded"])


def model_info() -> dict:
    """Architecture + checkpoint metadata for the /model page (all real)."""
    from ..settings import PROJECT

    cfg = get_config()
    meta = checkpoint_meta(cfg)
    info: dict[str, Any] = {
        "architecture": "3D U-Net (FaultSeg3D reproduction)",
        # Canonical, documented epoch (checkpoint stores the 0-indexed value 206).
        "epoch": PROJECT["epoch"],
        "attention": False,
        "dropout": False,
        "in_channels": cfg.model.in_channels,
        "out_channels": cfg.model.out_channels,
        "encoder_channels": list(cfg.model.encoder_channels),
        "bottleneck_channels": cfg.model.bottleneck_channels,
        "patch_size": cfg.model.patch_size,
        "checkpoint": meta,
        "device": str(_STATE["device"] or resolve_device(cfg)),
        "loaded": _STATE["loaded"],
    }
    if _STATE["loaded"] and _STATE["model"] is not None:
        info["parameters"] = count_parameters(_STATE["model"])
        info["parameters_million"] = round(count_parameters(_STATE["model"]) / 1e6, 2)
    return info


def device_info() -> dict:
    import torch

    cfg = get_config()
    dev = _STATE["device"] or resolve_device(cfg)
    out = {
        "device": str(dev),
        "cuda_available": bool(torch.cuda.is_available()),
        "torch_version": torch.__version__,
    }
    if torch.cuda.is_available():
        try:
            out["gpu_name"] = torch.cuda.get_device_name(0)
            props = torch.cuda.get_device_properties(0)
            out["gpu_total_mem_gb"] = round(props.total_memory / 1e9, 1)
        except Exception:
            pass
    return out
