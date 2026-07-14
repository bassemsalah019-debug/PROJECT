"""Fault geometry statistics from a prediction's mask/prob volumes.

All real, computed with scipy + skimage (already in the venv):
  connected components (26-conn), per-component volume / length / strike / dip
  via PCA, total fault surface area via marching cubes, continuity, and
  probability / confidence histograms.

Strike/dip are geometric *estimates* on a voxel grid (no survey spacing):
  axes are (inline, crossline, time). The fault-plane normal is the smallest-
  variance PCA axis; dip = angle of that normal from vertical; strike = azimuth
  of the largest in-plane axis. Lengths are in voxels unless spacing is known.
"""

from __future__ import annotations

import numpy as np

from . import inference_service


def _pca_geometry(coords: np.ndarray) -> dict:
    c = coords - coords.mean(axis=0)
    if len(c) < 3:
        return {"length_vox": float(len(c)), "strike_deg": 0.0, "dip_deg": 0.0}
    cov = (c.T @ c) / len(c)
    evals, evecs = np.linalg.eigh(cov)          # ascending
    major = evecs[:, -1]
    normal = evecs[:, 0]
    proj = c @ major
    length = float(proj.max() - proj.min())
    dip = float(np.degrees(np.arccos(np.clip(abs(normal[2]), 0.0, 1.0))))
    strike = float(np.degrees(np.arctan2(major[1], major[0])) % 180.0)
    return {"length_vox": round(length, 1), "strike_deg": round(strike, 1), "dip_deg": round(dip, 1)}


def compute(job_id: str, top_n: int = 12, min_voxels: int = 50) -> dict:
    from scipy import ndimage

    mask = np.load(inference_service.result_dir(job_id) / "mask.npy").astype(bool)
    prob = np.asarray(inference_service.load_prob(job_id), dtype=np.float32)

    structure = np.ones((3, 3, 3), dtype=np.int8)
    labels, n = ndimage.label(mask, structure=structure)
    total_vox = int(mask.size)
    fault_vox = int(mask.sum())

    sizes = ndimage.sum(np.ones_like(mask), labels, index=np.arange(1, n + 1)) if n else np.array([])
    keep = np.where(sizes >= min_voxels)[0] if n else np.array([], dtype=int)
    coherent = int(sizes[keep].sum()) if len(keep) else 0

    # Total fault surface area via marching cubes (one pass).
    total_area = 0.0
    try:
        from skimage import measure
        if fault_vox >= 8:
            verts, faces, _, _ = measure.marching_cubes(mask.astype(np.float32), level=0.5)
            total_area = float(measure.mesh_surface_area(verts, faces))
    except Exception:
        total_area = 0.0

    # Per-component geometry for the largest components.
    order = keep[np.argsort(sizes[keep])[::-1]][:top_n] if len(keep) else []
    components = []
    for rank, ci in enumerate(order, start=1):
        coords = np.argwhere(labels == (ci + 1))
        geom = _pca_geometry(coords)
        components.append({
            "id": f"F{rank}", "voxels": int(len(coords)),
            "volume_vox": int(len(coords)), **geom,
            "mean_confidence": round(float(prob[labels == (ci + 1)].mean()), 3),
        })

    # Histograms (probability over all voxels; confidence over fault voxels).
    p_counts, p_edges = np.histogram(prob.ravel(), bins=40, range=(0.0, 1.0))
    conf = prob[mask] if fault_vox else np.array([0.0], dtype=np.float32)
    c_counts, c_edges = np.histogram(conf, bins=40, range=(0.0, 1.0))

    strikes = [c["strike_deg"] for c in components] or [0.0]
    dips = [c["dip_deg"] for c in components] or [0.0]
    return {
        "job_id": job_id,
        "summary": {
            "component_count": int(n),
            "coherent_component_count": int(len(keep)),
            "fault_voxels": fault_vox,
            "fault_fraction_pct": round(100.0 * fault_vox / max(total_vox, 1), 4),
            "coherent_fraction": round(coherent / max(fault_vox, 1), 4),
            "largest_component_vox": int(sizes.max()) if n else 0,
            "total_surface_area_vox2": round(total_area, 1),
            "mean_strike_deg": round(float(np.mean(strikes)), 1),
            "mean_dip_deg": round(float(np.mean(dips)), 1),
        },
        "components": components,
        "histograms": {
            "probability": {"counts": p_counts.tolist(), "edges": [round(float(e), 3) for e in p_edges]},
            "confidence": {"counts": c_counts.tolist(), "edges": [round(float(e), 3) for e in c_edges]},
        },
        "units": {"length": "voxels", "area": "voxels^2", "angles": "degrees (voxel-grid estimate)"},
    }
