"""Post-processing: mask -> clean -> components -> surfaces -> statistics JSON.

The stats JSON is the ONLY thing sent to the LLM report engine (never raw seismic).
"""

from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np


@dataclass
class FaultSurface:
    verts: np.ndarray   # (V,3)
    faces: np.ndarray   # (F,3)
    values: np.ndarray  # (V,) e.g. depth or confidence for coloring


@dataclass
class PostResult:
    mask: np.ndarray
    labels: np.ndarray
    stats: dict = field(default_factory=dict)


def binarize(prob: np.ndarray, threshold: float) -> np.ndarray:
    return (prob >= threshold).astype(np.uint8)


def clean_mask(mask: np.ndarray, iterations: int = 1) -> np.ndarray:
    """Morphological closing then opening to remove specks / fill pinholes."""
    try:
        from scipy import ndimage
    except ImportError:
        return mask
    m = mask.astype(bool)
    if iterations > 0:
        m = ndimage.binary_closing(m, iterations=iterations)
        m = ndimage.binary_opening(m, iterations=iterations)
    return m.astype(np.uint8)


def connected_components(mask: np.ndarray, min_voxels: int = 50) -> tuple[np.ndarray, int]:
    """Label 3D components and drop those smaller than `min_voxels`."""
    try:
        from scipy import ndimage
    except ImportError:
        return mask.astype(np.int32), int(mask.sum() > 0)
    labels, n = ndimage.label(mask)
    if n == 0:
        return labels, 0
    sizes = ndimage.sum(np.ones_like(mask), labels, index=np.arange(1, n + 1))
    keep = {i + 1 for i, s in enumerate(sizes) if s >= min_voxels}
    cleaned = np.where(np.isin(labels, list(keep)), labels, 0)
    # relabel compactly
    uniq = [u for u in np.unique(cleaned) if u != 0]
    remap = {u: i + 1 for i, u in enumerate(uniq)}
    out = np.zeros_like(cleaned)
    for u, v in remap.items():
        out[cleaned == u] = v
    return out.astype(np.int32), len(uniq)


def fault_surface(mask: np.ndarray, level: float = 0.5, decimate: float = 0.5,
                  color_by: str = "depth", prob: np.ndarray | None = None) -> FaultSurface | None:
    """Marching-cubes iso-surface of the fault mask (decimated for interactivity)."""
    try:
        from skimage import measure
    except ImportError:
        return None
    if mask.sum() < 8:
        return None
    verts, faces, _normals, _vals = measure.marching_cubes(mask.astype(np.float32), level=level)
    # optional decimation
    if 0 < decimate < 1 and len(faces) > 5000:
        try:
            step = max(1, int(1 / decimate))
            faces = faces[::step]
        except Exception:
            pass
    if color_by == "confidence" and prob is not None:
        vi = np.clip(verts.astype(int), 0, np.array(prob.shape) - 1)
        values = prob[vi[:, 0], vi[:, 1], vi[:, 2]]
    else:  # depth = time axis (3rd)
        values = verts[:, 2]
    return FaultSurface(verts=verts, faces=faces, values=values.astype(np.float32))


def compute_stats(
    prob: np.ndarray,
    mask: np.ndarray,
    labels: np.ndarray,
    n_components: int,
    threshold: float,
    uncertainty_std: np.ndarray | None = None,
    volume_meta: dict | None = None,
    run_meta: dict | None = None,
) -> dict:
    """Assemble the structured statistics JSON (feeds the bilingual report)."""
    total = int(np.prod(mask.shape))
    fault_vox = int(mask.sum())
    comp_sizes: list[int] = []
    if n_components > 0:
        try:
            from scipy import ndimage
            sizes = ndimage.sum(np.ones_like(mask), labels, index=np.arange(1, n_components + 1))
            comp_sizes = sorted((int(s) for s in sizes), reverse=True)
        except ImportError:
            comp_sizes = []

    # depth distribution: fraction of fault voxels per time-axis third
    W = mask.shape[2]
    thirds = [mask[:, :, : W // 3].sum(), mask[:, :, W // 3: 2 * W // 3].sum(), mask[:, :, 2 * W // 3:].sum()]
    depth_dist = {
        "shallow_frac": round(float(thirds[0]) / max(fault_vox, 1), 4),
        "mid_frac": round(float(thirds[1]) / max(fault_vox, 1), 4),
        "deep_frac": round(float(thirds[2]) / max(fault_vox, 1), 4),
    }
    fault_probs = prob[mask.astype(bool)] if fault_vox else np.array([0.0])
    stats = {
        "threshold": round(float(threshold), 3),
        "volume": volume_meta or {},
        "run": run_meta or {},
        "fault_voxel_count": fault_vox,
        "fault_voxel_fraction": round(fault_vox / max(total, 1), 6),
        "component_count": int(n_components),
        "largest_component_voxels": comp_sizes[0] if comp_sizes else 0,
        "component_sizes_top10": comp_sizes[:10],
        "mean_fault_confidence": round(float(fault_probs.mean()), 4),
        "max_probability": round(float(prob.max()), 4),
        "mean_probability": round(float(prob.mean()), 6),
        "depth_distribution": depth_dist,
    }
    if uncertainty_std is not None and fault_vox:
        stats["mean_uncertainty_std"] = round(float(uncertainty_std[mask.astype(bool)].mean()), 4)
        stats["max_uncertainty_std"] = round(float(uncertainty_std.max()), 4)
    return stats


def postprocess(prob: np.ndarray, threshold: float, min_voxels: int = 50,
                morph_iters: int = 1, uncertainty_std: np.ndarray | None = None,
                volume_meta: dict | None = None, run_meta: dict | None = None) -> PostResult:
    mask = clean_mask(binarize(prob, threshold), morph_iters)
    labels, n = connected_components(mask, min_voxels)
    stats = compute_stats(prob, mask, labels, n, threshold, uncertainty_std, volume_meta, run_meta)
    return PostResult(mask=mask, labels=labels, stats=stats)
