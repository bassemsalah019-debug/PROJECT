"""Inference job tasks executed by the RQ worker.

The model is loaded ONCE per worker process (module-level cache) and reused for
every job. The actual fault detection is delegated to the project's existing,
proven pipeline — `src.preprocessing.predict_faults` — which is imported, not
reimplemented.

Artifact contract (written to <storage>/jobs/<job_id>/):
  seis.npy     float16  z-normalized seismic, shape == input  (2D slice underlay)
  prob.npy     float16  fault probability,    shape == input  (2D slice overlay)
  prob_3d.npy  uint8    decimated prob*255,   small cube      (3D point cloud)
  summary.json          metrics + metadata (also returned as the RQ job result)

The API enqueues this by its string path ("worker.tasks.run_inference_job") so
the lightweight web process never has to import torch.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import worker.bootstrap  # noqa: F401  — make `src` / `faultlens_api` importable

import numpy as np

from faultlens_api.core.config import get_settings
from faultlens_api.core.logging import get_logger

log = get_logger("faultlens.worker")

_MODEL: Any = None
_DEVICE: Any = None
_REFERENCE_THRESHOLD = 0.5  # reference for the stored fault_fraction stat


def _load_model() -> tuple[Any, Any]:
    """Load the trained 3D U-Net once and cache it (model, device)."""
    global _MODEL, _DEVICE
    if _MODEL is not None:
        return _MODEL, _DEVICE

    import torch
    from omegaconf import OmegaConf

    from src.model import UNet3D

    settings = get_settings()
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    cfg = OmegaConf.load(str(settings.model_config_path))

    model = UNet3D(
        in_channels=cfg.model.in_channels,
        out_channels=cfg.model.out_channels,
        encoder_channels=list(cfg.model.encoder_channels),
        bottleneck_channels=cfg.model.bottleneck_channels,
    ).to(device)

    ckpt = torch.load(str(settings.model_checkpoint), map_location=device, weights_only=False)
    state = ckpt["model_state_dict"] if "model_state_dict" in ckpt else ckpt
    model.load_state_dict(state)
    model.eval()

    log.info("model_loaded", device=str(device), checkpoint=str(settings.model_checkpoint))
    _MODEL, _DEVICE = model, device
    return _MODEL, _DEVICE


def _znorm(x: np.ndarray) -> np.ndarray:
    return (x - x.mean()) / (x.std() + 1e-8)


def _decimate_uint8(prob: np.ndarray, max_axis: int = 96) -> tuple[np.ndarray, int]:
    """Downsample to a small uint8 cube (prob*255) for the browser 3D viewer."""
    ds = max(1, int(np.ceil(max(prob.shape) / max_axis)))
    small = (np.clip(prob[::ds, ::ds, ::ds], 0.0, 1.0) * 255.0).astype(np.uint8)
    return small, ds


def run_inference_job(payload: dict[str, Any]) -> dict[str, Any]:
    """Execute one inference job; return a JSON-serialisable summary."""
    from src.preprocessing import load_seismic, predict_faults, volume_stats

    settings = get_settings()
    job_id = payload["job_id"]
    job_dir = Path(settings.storage_dir) / "jobs" / job_id
    job_dir.mkdir(parents=True, exist_ok=True)

    log.info("job_start", job_id=job_id, input=payload["input_path"])

    model, device = _load_model()
    seismic = load_seismic(payload["input_path"])
    sstats = volume_stats(seismic)

    prob, info = predict_faults(
        model,
        seismic,
        device,
        patch_size=128,
        overlap=int(payload.get("overlap", 32)),
        batch_size=4,
        blend="gaussian",
        use_amp=bool(payload.get("use_amp", True)),
        small_strategy=payload.get("small_strategy", "pad"),
    )

    # --- persist artifacts ---------------------------------------------------
    np.save(job_dir / "seis.npy", _znorm(seismic).astype(np.float16))
    np.save(job_dir / "prob.npy", prob.astype(np.float16))
    small, stride = _decimate_uint8(prob)
    np.save(job_dir / "prob_3d.npy", small)

    stats = {
        "fault_fraction": float((prob > _REFERENCE_THRESHOLD).mean()),
        "max_probability": float(prob.max()),
        "mean_probability": float(prob.mean()),
        "reference_threshold": _REFERENCE_THRESHOLD,
    }
    summary = {
        "job_id": job_id,
        "shape": list(prob.shape),
        "input_stats": sstats,
        "inference": info,
        "stats": stats,
        "volume3d": {
            "shape": list(small.shape),
            "stride": stride,
            "dtype": "uint8",
            "max_probability": stats["max_probability"],
        },
    }
    (job_dir / "summary.json").write_text(json.dumps(summary, indent=2))
    log.info("job_done", job_id=job_id, runtime_s=info.get("runtime_s"))
    return summary
