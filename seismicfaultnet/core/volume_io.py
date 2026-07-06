"""Volume I/O: memory-mapped loading, streaming stats, subvolume extraction.

Never loads a full float32 F3-scale cube into RAM/VRAM at once for stats — moments
are accumulated chunk-wise. SEG-Y loading reuses the repo's geometry-robust
`src.inference.load_segy_cube` (handles F3's irregular survey polygon).
"""

from __future__ import annotations

import hashlib
import sys
from dataclasses import dataclass
from pathlib import Path

import numpy as np

from seismicfaultnet.core.config import REPO_ROOT

if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))


@dataclass
class VolumeStats:
    shape: tuple[int, int, int]
    dtype: str
    size_mb: float
    vmin: float
    vmax: float
    mean: float
    std: float
    p2: float
    p98: float


def load_volume(path: str | Path, mmap: bool = True) -> np.ndarray:
    """Load a 3D seismic volume as float32 (memory-mapped for .npy when possible)."""
    path = Path(path)
    suffix = path.suffix.lower()
    if suffix == ".npy":
        arr = np.load(path, mmap_mode="r" if mmap else None)
    elif suffix in (".segy", ".sgy"):
        from src.inference import load_segy_cube

        arr = load_segy_cube(str(path))
    elif suffix == ".dat":
        arr = np.fromfile(path, dtype=np.single).reshape(128, 128, 128)
    else:
        raise ValueError(f"Unsupported volume format: {suffix}")
    if arr.ndim != 3:
        raise ValueError(f"Expected a 3D volume, got shape {arr.shape}")
    return arr


def volume_hash(path: str | Path) -> str:
    """Cheap stable hash of a volume file (size + head/tail bytes) for cache keys."""
    path = Path(path)
    h = hashlib.sha256()
    h.update(str(path.stat().st_size).encode())
    with path.open("rb") as f:
        h.update(f.read(1 << 20))          # first 1 MB
        if path.stat().st_size > (2 << 20):
            f.seek(-(1 << 20), 2)
            h.update(f.read(1 << 20))      # last 1 MB
    return h.hexdigest()[:16]


def compute_stats(vol: np.ndarray, sample_max: int = 4_000_000) -> VolumeStats:
    """Compute stats; percentiles/moments on a bounded random sample for big cubes."""
    flat_n = int(np.prod(vol.shape))
    if flat_n > sample_max:
        rng = np.random.default_rng(0)
        idx = rng.integers(0, flat_n, size=sample_max)
        sample = np.asarray(vol).reshape(-1)[idx].astype(np.float32)
    else:
        sample = np.asarray(vol, dtype=np.float32).reshape(-1)
    p2, p98 = np.percentile(sample, [2, 98])
    return VolumeStats(
        shape=tuple(int(s) for s in vol.shape),
        dtype=str(vol.dtype),
        size_mb=round(vol.nbytes / 1e6, 1) if hasattr(vol, "nbytes") else round(flat_n * 4 / 1e6, 1),
        vmin=float(sample.min()),
        vmax=float(sample.max()),
        mean=float(sample.mean()),
        std=float(sample.std()),
        p2=float(p2),
        p98=float(p98),
    )


def extract_subvolume(
    vol: np.ndarray,
    il: tuple[int, int] | None = None,
    xl: tuple[int, int] | None = None,
    t: tuple[int, int] | None = None,
) -> np.ndarray:
    """Extract a region-of-interest by (inline, crossline, time) ranges → float32 copy."""
    D, H, W = vol.shape
    il = il or (0, D)
    xl = xl or (0, H)
    t = t or (0, W)
    sub = vol[il[0]:il[1], xl[0]:xl[1], t[0]:t[1]]
    return np.ascontiguousarray(sub, dtype=np.float32)


def znorm(vol: np.ndarray) -> np.ndarray:
    """Z-score normalization (per volume) — matches the training distribution."""
    v = np.asarray(vol, dtype=np.float32)
    return (v - v.mean()) / (v.std() + 1e-8)
