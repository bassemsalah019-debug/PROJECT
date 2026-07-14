"""Prospect Intelligence — derive candidate structural traps from the fault network.

Honest derivation from real geometry (scipy): connected fault components become
nodes; spatial proximity implies possible migration pathways; each sizable,
high-confidence fault body is scored as a candidate fault-bounded trap with a
transparent score and a sealing proxy.

EVERYTHING here is an AI-assisted geological *interpretation*, never a confirmed
discovery — the API and UI label it as such.
"""

from __future__ import annotations

import numpy as np

from . import inference_service

DISCLAIMER = ("AI-assisted geological interpretation derived from fault-probability geometry. "
              "These are hypotheses, NOT confirmed discoveries. Validate with domain experts, "
              "well data, and quantitative seal analysis before any decision.")

_NAMES = ["Delta", "Gamma", "Echo", "Sigma", "Theta", "Omega", "Zeta", "Kappa", "Lambda", "Nova"]


def _dip(coords: np.ndarray) -> float:
    if len(coords) < 3:
        return 0.0
    c = coords - coords.mean(axis=0)
    _, evecs = np.linalg.eigh((c.T @ c) / len(c))
    normal = evecs[:, 0]
    return float(np.degrees(np.arccos(np.clip(abs(normal[2]), 0.0, 1.0))))


def compute(job_id: str, top_n: int = 8, min_voxels: int = 50) -> dict:
    from scipy import ndimage

    mask = np.load(inference_service.result_dir(job_id) / "mask.npy").astype(bool)
    prob = np.asarray(inference_service.load_prob(job_id), dtype=np.float32)
    D, H, W = mask.shape

    labels, n = ndimage.label(mask, structure=np.ones((3, 3, 3), dtype=np.int8))
    if n == 0:
        return {"prospects": [], "pathways": [], "summary": {"prospect_count": 0}, "disclaimer": DISCLAIMER}
    sizes = ndimage.sum(np.ones_like(mask), labels, index=np.arange(1, n + 1))
    keep = [i for i in range(n) if sizes[i] >= min_voxels]
    max_size = float(sizes[keep].max()) if keep else 1.0

    raw = []
    for ci in keep:
        coords = np.argwhere(labels == (ci + 1))
        size = int(len(coords))
        mean_conf = float(prob[labels == (ci + 1)].mean())
        cen = coords.mean(axis=0)
        bmin, bmax = coords.min(axis=0), coords.max(axis=0)
        dip = _dip(coords)
        size_norm = size / max_size
        score = 0.5 * mean_conf + 0.5 * size_norm
        sealing = round(mean_conf * float(np.clip(size / 400.0, 0.0, 1.0)), 3)
        raw.append({"ci": ci, "size": size, "mean_conf": mean_conf, "cen": cen,
                    "bmin": bmin, "bmax": bmax, "dip": dip, "score": score, "sealing": sealing})

    raw.sort(key=lambda r: r["score"], reverse=True)
    raw = raw[:top_n]

    prospects = []
    for rank, r in enumerate(raw):
        dip = r["dip"]
        ptype = "Fault Block" if dip >= 60 else ("Structural Trap" if dip >= 30 else "Stratigraphic Pinch")
        tier = "High" if r["score"] >= 0.66 else ("Moderate" if r["score"] >= 0.4 else "Speculative")
        name = f"{_NAMES[rank % len(_NAMES)]}-{(r['size'] % 9) + 1}"
        prospects.append({
            "id": name,
            "name": f"{ptype} {name}",
            "type": ptype,
            "confidence_tier": tier,
            "score": round(float(r["score"]), 3),
            "sealing_likelihood": r["sealing"],
            "mean_fault_confidence": round(r["mean_conf"], 3),
            "size_voxels": r["size"],
            "dip_deg": round(dip, 1),
            "depth_range_samples": [int(r["bmin"][2]), int(r["bmax"][2])],
            "map_xy": [round(float(r["cen"][0] / D), 3), round(float(r["cen"][1] / H), 3)],
            "centroid": [int(r["cen"][0]), int(r["cen"][1]), int(r["cen"][2])],
            "interpretation": f"Possible {ptype.lower()} bounded by a fault body of {r['size']:,} voxels "
                              f"at ~{r['mean_conf']:.0%} mean fault confidence.",
        })

    # Migration pathways: bounding-box proximity between prospect fault bodies.
    pathways = []
    for a in range(len(raw)):
        for b in range(a + 1, len(raw)):
            gap = np.maximum(0, np.maximum(raw[a]["bmin"] - raw[b]["bmax"], raw[b]["bmin"] - raw[a]["bmax"]))
            dist = float(np.linalg.norm(gap))
            if dist <= 12:
                pathways.append({"from": prospects[a]["id"], "to": prospects[b]["id"],
                                 "gap_voxels": round(dist, 1),
                                 "likelihood": "high" if dist <= 4 else "moderate"})

    return {
        "job_id": job_id,
        "prospects": prospects,
        "pathways": pathways,
        "summary": {
            "prospect_count": len(prospects),
            "high_confidence": sum(1 for p in prospects if p["confidence_tier"] == "High"),
            "pathway_count": len(pathways),
            "fault_bodies_considered": len(keep),
        },
        "disclaimer": DISCLAIMER,
    }
