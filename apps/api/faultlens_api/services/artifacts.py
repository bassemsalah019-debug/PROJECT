"""Artifact serving: slice PNGs + the decimated 3D cube.

Reads the worker's per-job artifacts (memory-mapped, so a 1 GB volume is never
fully loaded just to return one slice) and renders compact responses:

  - slice PNGs: grayscale seismic underlay + grayscale probability overlay, so
    the browser can recompute the fault threshold client-side instantly.
  - 3D cube: the small uint8 probability cube as raw bytes for the R3F viewer.
"""

from __future__ import annotations

import io
import json
import uuid
from pathlib import Path

import numpy as np
from PIL import Image

from faultlens_api.core.config import get_settings


class ArtifactError(Exception):
    """Raised when an artifact is missing (e.g. job not finished)."""


def _job_dir(inspection_id: uuid.UUID) -> Path:
    return Path(get_settings().storage_dir) / "jobs" / str(inspection_id)


def _require(path: Path) -> Path:
    if not path.exists():
        raise ArtifactError(f"Artifact not ready: {path.name}")
    return path


def read_summary(inspection_id: uuid.UUID) -> dict:
    path = _require(_job_dir(inspection_id) / "summary.json")
    return json.loads(path.read_text())


def _extract_slice(vol: np.ndarray, axis: int, index: int) -> np.ndarray:
    """Return the 2D slice with the time/depth axis vertical (rows)."""
    n = vol.shape[axis]
    index = max(0, min(int(index), n - 1))
    if axis == 0:  # inline -> (crossline, time) ; show time vertical
        s = vol[index, :, :].T
    elif axis == 1:  # crossline -> (inline, time) ; show time vertical
        s = vol[:, index, :].T
    else:  # timeslice -> (inline, crossline)
        s = vol[:, :, index]
    return np.asarray(s, dtype=np.float32)


def _to_png(arr_uint8: np.ndarray) -> bytes:
    buf = io.BytesIO()
    Image.fromarray(arr_uint8, mode="L").save(buf, format="PNG")
    return buf.getvalue()


def slice_png(inspection_id: uuid.UUID, *, axis: int, index: int, kind: str) -> bytes:
    """Render one slice as a grayscale PNG. kind = 'seismic' | 'prob'."""
    if axis not in (0, 1, 2):
        raise ArtifactError("axis must be 0 (inline), 1 (crossline), or 2 (timeslice)")

    fname = "seis.npy" if kind == "seismic" else "prob.npy"
    if kind not in ("seismic", "prob"):
        raise ArtifactError("kind must be 'seismic' or 'prob'")

    vol = np.load(_require(_job_dir(inspection_id) / fname), mmap_mode="r")
    s = _extract_slice(vol, axis, index)

    if kind == "prob":
        u8 = (np.clip(s, 0.0, 1.0) * 255.0).astype(np.uint8)
    else:
        valid = np.abs(s) > 1e-8
        if valid.any():
            lo, hi = np.percentile(s[valid], 2), np.percentile(s[valid], 98)
        else:
            lo, hi = -1.0, 1.0
        if hi - lo < 1e-8:
            hi = lo + 1.0
        u8 = (np.clip((s - lo) / (hi - lo), 0.0, 1.0) * 255.0).astype(np.uint8)

    return _to_png(u8)


def volume3d(inspection_id: uuid.UUID) -> tuple[bytes, dict]:
    """Return (raw uint8 cube bytes, metadata) for the 3D viewer."""
    summary = read_summary(inspection_id)
    cube = np.load(_require(_job_dir(inspection_id) / "prob_3d.npy"))
    cube = np.ascontiguousarray(cube, dtype=np.uint8)
    meta = summary.get("volume3d", {"shape": list(cube.shape), "stride": 1})
    return cube.tobytes(), meta


def slice_dims(inspection_id: uuid.UUID) -> dict:
    """Return the full-resolution volume shape for slider bounds."""
    summary = read_summary(inspection_id)
    shape = summary.get("shape", [0, 0, 0])
    return {"shape": shape}
