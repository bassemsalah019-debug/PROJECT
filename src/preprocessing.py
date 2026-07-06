"""
preprocessing.py — universal seismic loading, automatic preprocessing, and
shape-preserving fault inference.

This is a thin orchestration layer over `src.inference` (it does NOT duplicate the
patch extraction / stitching / SEG-Y loading already implemented there). It lets any
caller — notably the Gradio app — take an arbitrary-size `.npy` / `.segy` volume and
get back a fault-probability volume of the *same shape*, with the resizing/padding,
tiling, and stitching handled automatically.

Pipeline:  load_seismic -> volume_stats -> auto_prepare -> sliding_window_inference
           -> restore-to-original-shape  (all wrapped by predict_faults)
"""

import os
import time
import numpy as np
import torch
from typing import Any, Dict, Tuple

from src.inference import load_segy_cube, sliding_window_inference


# ---------------------------------------------------------------------------
# Step 2 — universal loader + stats
# ---------------------------------------------------------------------------
def load_seismic(path: str) -> np.ndarray:
    """Load a 3D seismic volume from .npy, .segy, or .sgy as float32 (D, H, W)."""
    p = path.lower()
    if p.endswith(".npy"):
        v = np.load(path)
    elif p.endswith((".segy", ".sgy")):
        v = load_segy_cube(path)          # geometry-robust loader (handles F3 polygon)
    else:
        raise ValueError(
            f"Unsupported file '{os.path.basename(path)}'. Use .npy, .segy, or .sgy."
        )
    v = np.asarray(v, dtype=np.float32)
    if v.ndim != 3:
        raise ValueError(f"Expected a 3D volume; got shape {v.shape}.")
    return v


def volume_stats(v: np.ndarray) -> Dict[str, Any]:
    """Shape / dtype / range / moments / size of a volume (for the UI panel)."""
    return dict(
        shape=tuple(int(x) for x in v.shape),
        dtype=str(v.dtype),
        min=float(v.min()), max=float(v.max()),
        mean=float(v.mean()), std=float(v.std()),
        voxels=int(v.size), size_mb=round(v.nbytes / 1e6, 1),
    )


# ---------------------------------------------------------------------------
# Step 3 — automatic preprocessing for sub-model-size volumes
# ---------------------------------------------------------------------------
def _count_patches(shape: Tuple[int, int, int], ps: int, overlap: int) -> int:
    """Number of patches sliding_window_inference will extract (incl. edge patches)."""
    stride = ps - overlap
    total = 1
    for L in shape:
        if L <= ps:
            n = 1
        else:
            pos = list(range(0, L - ps + 1, stride))
            if not pos or pos[-1] != L - ps:
                pos.append(L - ps)
            n = len(pos)
        total *= n
    return total


def auto_prepare(volume: np.ndarray, patch_size: int = 128,
                 small_strategy: str = "pad") -> Tuple[np.ndarray, Tuple[str, tuple], str]:
    """Ensure every dimension is >= patch_size.

    Larger-or-equal volumes pass through untouched (tiled by the sliding window).
    Smaller volumes are zero-padded (default) or interpolated up to patch_size.

    Returns (prepared_volume, restore_info, human_note).
    """
    shape = tuple(volume.shape)
    if all(s >= patch_size for s in shape):
        return volume, ("none", shape), "native size — tiled by the sliding window"

    if small_strategy == "resize":
        from scipy.ndimage import zoom
        factors = [patch_size / s if s < patch_size else 1.0 for s in shape]
        prepared = zoom(volume, factors, order=1).astype(np.float32)
        note = (f"smaller than {patch_size}³ — RESIZED {shape} → {prepared.shape} "
                "(interpolated; geometry is distorted — use with care)")
        return prepared, ("resize", shape), note

    # default: zero-pad up to patch_size, predict, then crop back
    pad = [(0, max(0, patch_size - s)) for s in shape]
    prepared = np.pad(volume, pad, mode="constant").astype(np.float32)
    note = (f"smaller than {patch_size}³ — zero-PADDED {shape} → {prepared.shape}; "
            "prediction is cropped back to the original size")
    return prepared, ("pad", shape), note


def _restore(prob: np.ndarray, restore_info: Tuple[str, tuple], patch_size: int) -> np.ndarray:
    mode, shape = restore_info
    if mode == "pad":
        return prob[:shape[0], :shape[1], :shape[2]]
    if mode == "resize":
        from scipy.ndimage import zoom
        factors = [shape[d] / prob.shape[d] for d in range(3)]
        return zoom(prob, factors, order=1).astype(np.float32)
    return prob


# ---------------------------------------------------------------------------
# Steps 4-5 — shape-preserving inference orchestrator
# ---------------------------------------------------------------------------
def predict_faults(
    model: torch.nn.Module,
    volume: np.ndarray,
    device: torch.device,
    patch_size: int = 128,
    overlap: int = 32,
    batch_size: int = 4,
    blend: str = "gaussian",
    use_amp: bool = True,
    small_strategy: str = "pad",
) -> Tuple[np.ndarray, Dict[str, Any]]:
    """Run fault inference on an arbitrary-size volume; return (prob, info).

    `prob` has the SAME shape as `volume`. `info` carries the case, patch count,
    runtime, and peak GPU memory for the UI / validation.
    """
    in_shape = tuple(volume.shape)
    prepared, restore_info, note = auto_prepare(volume, patch_size, small_strategy)

    if in_shape == (patch_size,) * 3:
        case = "exact model size (single patch)"
    elif all(s >= patch_size for s in in_shape):
        case = "larger than model (sliding window)"
    else:
        case = f"smaller than model ({restore_info[0]})"

    n_patches = _count_patches(tuple(prepared.shape), patch_size, overlap)
    amp = bool(use_amp and device.type == "cuda")

    if device.type == "cuda":
        torch.cuda.reset_peak_memory_stats()
    t0 = time.time()
    prob = sliding_window_inference(
        model, prepared, patch_size=patch_size, overlap=overlap, device=device,
        batch_size=batch_size, normalize_patches=True, blend=blend, use_amp=amp,
    )
    runtime = time.time() - t0
    prob = _restore(prob, restore_info, patch_size)

    peak_mb = (torch.cuda.max_memory_allocated() / 1e6) if device.type == "cuda" else None
    info = dict(
        input_shape=in_shape, output_shape=tuple(prob.shape), case=case, note=note,
        n_patches=int(n_patches), patch_size=patch_size, overlap=overlap, blend=blend,
        amp=amp, runtime_s=round(runtime, 2),
        peak_gpu_mb=round(peak_mb, 1) if peak_mb is not None else None, device=str(device),
    )
    assert prob.shape == in_shape, f"output {prob.shape} != input {in_shape}"
    return prob, info
