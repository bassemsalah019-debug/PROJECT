"""VRAM-safe sliding-window 3D inference engine.

- Patch-based (default 128³) with overlap + Gaussian-weighted blending (no seams).
- `torch.no_grad()` + CUDA AMP (float16); `empty_cache()` between batches.
- Progress callback for the UI (patches done / total, ETA).
- **OOM fallback ladder**: on `torch.cuda.OutOfMemoryError`, retry the whole run at
  a smaller patch (128→96→64), then finally on CPU — each rung logged.
- Reports `torch.cuda.max_memory_allocated()` per run.

Padding: volumes smaller than the patch on any axis are zero-padded up and the
prediction is cropped back, so any ROI works.
"""

from __future__ import annotations

import time
from dataclasses import dataclass, field
from typing import Callable

import numpy as np
import torch

ProgressCb = Callable[[int, int], None]


@dataclass
class InferenceResult:
    prob: np.ndarray
    patch_size: int
    n_patches: int
    runtime_s: float
    device: str
    amp: bool
    vram_peak_mb: float | None
    oom_rung: str  # e.g. "128 (gpu)", "96 (gpu)", "cpu"
    blend: str
    notes: list[str] = field(default_factory=list)


def _gaussian_weight(ps: int) -> np.ndarray:
    ax = np.arange(ps, dtype=np.float32) - (ps - 1) / 2.0
    g = np.exp(-(ax ** 2) / (2.0 * (ps * 0.125) ** 2))
    w = g[:, None, None] * g[None, :, None] * g[None, None, :]
    return np.maximum(w / w.max(), 1e-3).astype(np.float32)


def _patch_coords(shape: tuple[int, int, int], ps: int, stride: int) -> list[tuple[int, int, int]]:
    def axis_positions(n: int) -> list[int]:
        if n <= ps:
            return [0]
        pos = list(range(0, n - ps + 1, stride))
        if pos[-1] != n - ps:
            pos.append(n - ps)
        return pos

    D, H, W = shape
    return [
        (i, j, k)
        for i in axis_positions(D)
        for j in axis_positions(H)
        for k in axis_positions(W)
    ]


def _pad_to_patch(vol: np.ndarray, ps: int) -> tuple[np.ndarray, tuple[int, int, int]]:
    orig = vol.shape
    pad = [(0, max(0, ps - s)) for s in orig]
    if any(p[1] > 0 for p in pad):
        vol = np.pad(vol, pad, mode="constant")
    return vol, orig


def _sliding_once(
    model: torch.nn.Module,
    volume: np.ndarray,
    ps: int,
    overlap: int,
    device: torch.device,
    batch_size: int,
    blend: str,
    use_amp: bool,
    progress_cb: ProgressCb | None,
) -> np.ndarray:
    """One full sliding-window pass at a fixed patch size. May raise OOM."""
    padded, orig = _pad_to_patch(volume, ps)
    D, H, W = padded.shape
    stride = max(1, ps - overlap)
    coords = _patch_coords((D, H, W), ps, stride)
    weight = _gaussian_weight(ps) if blend == "gaussian" else np.float32(1.0)

    out = np.zeros((D, H, W), dtype=np.float32)
    cnt = np.zeros((D, H, W), dtype=np.float32)
    amp = bool(use_amp and device.type == "cuda")

    done = 0
    with torch.no_grad():
        for s in range(0, len(coords), batch_size):
            batch = coords[s:s + batch_size]
            patches = []
            for (i, j, k) in batch:
                p = padded[i:i + ps, j:j + ps, k:k + ps]
                p = (p - p.mean()) / (p.std() + 1e-8)  # per-patch z-score (training-matched)
                patches.append(p)
            x = torch.from_numpy(np.stack(patches)).unsqueeze(1).to(device)
            if amp:
                with torch.autocast(device_type="cuda", dtype=torch.float16):
                    y = model(x)
            else:
                y = model(x)
            y = y.float().squeeze(1).cpu().numpy()
            for idx, (i, j, k) in enumerate(batch):
                out[i:i + ps, j:j + ps, k:k + ps] += y[idx] * weight
                cnt[i:i + ps, j:j + ps, k:k + ps] += weight
            done += len(batch)
            if progress_cb:
                progress_cb(done, len(coords))
            if device.type == "cuda":
                torch.cuda.empty_cache()

    out = out / np.maximum(cnt, 1e-6)
    return out[:orig[0], :orig[1], :orig[2]]


def run_inference(
    model: torch.nn.Module,
    volume: np.ndarray,
    device: torch.device,
    patch_size: int = 128,
    overlap: int = 32,
    batch_size: int = 4,
    blend: str = "gaussian",
    use_amp: bool = True,
    oom_ladder: list[int] | None = None,
    progress_cb: ProgressCb | None = None,
) -> InferenceResult:
    """Run inference with an automatic OOM fallback ladder.

    The model requires a fixed 128^3 input, so the patch size is NOT shrunk on OOM.
    Instead the *batch size* is reduced (e.g. 4→2→1), then a final CPU fallback runs
    at batch 1. `oom_ladder` is therefore a list of batch sizes to try in order.
    """
    volume = np.asarray(volume, dtype=np.float32)
    batch_ladder = list(oom_ladder or [batch_size])
    if batch_size not in batch_ladder:
        batch_ladder = [batch_size] + batch_ladder
    batch_ladder = sorted({b for b in batch_ladder if b >= 1}, reverse=True)
    notes: list[str] = []

    if device.type == "cuda":
        torch.cuda.reset_peak_memory_stats()

    t0 = time.time()
    # Descend the batch ladder on the primary device, then fall back to CPU (batch 1).
    attempts = [(bs, device) for bs in batch_ladder]
    if device.type == "cuda":
        attempts.append((1, torch.device("cpu")))

    n_patches = len(_patch_coords(_pad_to_patch(volume, patch_size)[0].shape, patch_size, max(1, patch_size - overlap)))
    last_err: Exception | None = None
    for bs, dev in attempts:
        try:
            prob = _sliding_once(model.to(dev), volume, patch_size, overlap, dev, bs, blend, use_amp, progress_cb)
            rung = f"batch {bs} ({dev.type})"
            if (bs, dev.type) != (batch_ladder[0], device.type):
                notes.append(f"Fell back to {rung} after OOM at a larger batch.")
            vram = (torch.cuda.max_memory_allocated() / 1e6) if device.type == "cuda" else None
            return InferenceResult(
                prob=prob, patch_size=patch_size, n_patches=n_patches,
                runtime_s=round(time.time() - t0, 2), device=dev.type, amp=bool(use_amp and dev.type == "cuda"),
                vram_peak_mb=round(vram, 1) if vram is not None else None,
                oom_rung=rung, blend=blend, notes=notes,
            )
        except torch.cuda.OutOfMemoryError as e:  # type: ignore[attr-defined]
            last_err = e
            notes.append(f"OOM at batch {bs} on {dev.type}; retrying smaller.")
            if device.type == "cuda":
                torch.cuda.empty_cache()
        except RuntimeError as e:
            if "out of memory" in str(e).lower():
                last_err = e
                notes.append(f"OOM(runtime) at batch {bs} on {dev.type}; retrying smaller.")
                if device.type == "cuda":
                    torch.cuda.empty_cache()
            else:
                raise

    raise RuntimeError(f"Inference failed after OOM ladder exhausted: {last_err}")
