"""Inference service: upload parsing, async prediction jobs, artifact I/O.

Reuses the proven compute core verbatim:
  - seismicfaultnet.core.inference.run_inference  (VRAM-safe sliding window)
  - seismicfaultnet.core.postprocess.postprocess  (mask/components/stats)
  - seismicfaultnet.core.volume_io                (load/stats/subvolume)

Big volumes are never held whole in the API response: seismic & probability
cubes are written to disk as .npy (float16) and served as slices / a decimated
3D cube on demand.
"""

from __future__ import annotations

import json
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np

from seismicfaultnet.core.inference import run_inference
from seismicfaultnet.core.postprocess import postprocess
from seismicfaultnet.core.volume_io import compute_stats, load_volume

from .. import db
from ..settings import (
    DEFAULT_THRESHOLD,
    DEMO_JOB_ID,
    RESULTS_DIR,
    VIEWER_DOWNSAMPLE,
)
from . import model_service

_POOL = ThreadPoolExecutor(max_workers=1, thread_name_prefix="infer")


# --------------------------------------------------------------------------- #
# Volume loading (handles .npy/.npz/.segy/.sgy/.dat)
# --------------------------------------------------------------------------- #
def _pick_3d_from_npz(path: Path) -> np.ndarray:
    # Use a context manager: an open NpzFile keeps the file handle locked, which
    # on Windows blocks the caller from deleting a rejected upload. Materialise
    # the chosen array (a copy) before the handle closes.
    with np.load(path) as z:
        keys = list(z.files)
        # Prefer conventional keys, else the largest 3D array.
        for key in ("seis", "seismic", "data", "volume", "cube", "arr_0"):
            if key in keys and z[key].ndim == 3:
                return np.ascontiguousarray(z[key], dtype=np.float32)
        threed = [k for k in keys if z[k].ndim == 3]
        if not threed:
            raise ValueError("NPZ contains no 3D array")
        threed.sort(key=lambda k: z[k].size, reverse=True)
        return np.ascontiguousarray(z[threed[0]], dtype=np.float32)


def load_any(path: str | Path) -> np.ndarray:
    path = Path(path)
    if path.suffix.lower() == ".npz":
        return _pick_3d_from_npz(path)
    return np.asarray(load_volume(path, mmap=True))


def probe_upload(path: str | Path) -> dict:
    """Read metadata + a stats summary without running the model."""
    vol = load_any(path)
    st = compute_stats(vol)
    return {
        "shape": list(st.shape),
        "dtype": st.dtype,
        "size_mb": st.size_mb,
        "vmin": round(st.vmin, 4),
        "vmax": round(st.vmax, 4),
        "mean": round(st.mean, 4),
        "std": round(st.std, 4),
        "p2": round(st.p2, 4),
        "p98": round(st.p98, 4),
    }


def estimate_runtime_s(shape: tuple[int, int, int], device: str) -> float:
    """Rough patch-count-based ETA (128³ patches, overlap 32)."""
    ps, stride = 128, 96
    def n(dim: int) -> int:
        return max(1, -(-max(dim - ps, 0) // stride) + 1)
    patches = n(shape[0]) * n(shape[1]) * n(shape[2])
    per_patch = 0.05 if "cuda" in device else 1.6      # measured-ish on CPU
    return round(patches * per_patch + 1.0, 1)


# --------------------------------------------------------------------------- #
# Artifacts
# --------------------------------------------------------------------------- #
def result_dir(job_id: str) -> Path:
    d = RESULTS_DIR / job_id
    d.mkdir(parents=True, exist_ok=True)
    return d


def _save_artifacts(d: Path, seis: np.ndarray, prob: np.ndarray, mask: np.ndarray,
                    meta: dict, gt: np.ndarray | None = None) -> None:
    np.save(d / "seis.npy", seis.astype(np.float16))
    np.save(d / "prob.npy", prob.astype(np.float16))
    np.save(d / "mask.npy", mask.astype(np.uint8))
    # Decimated uint8 probability cube for the browser 3D viewer.
    f = max(1, VIEWER_DOWNSAMPLE)
    prob3d = (np.clip(prob[::f, ::f, ::f], 0, 1) * 255).astype(np.uint8)
    np.save(d / "prob3d.npy", prob3d)
    if gt is not None:
        np.save(d / "gt.npy", (np.asarray(gt) >= 0.5).astype(np.uint8))
        gt3d = (np.asarray(gt)[::f, ::f, ::f] >= 0.5).astype(np.uint8)
        np.save(d / "gt3d.npy", gt3d)
        meta["has_gt"] = True
    (d / "meta.json").write_text(json.dumps(meta, indent=2), encoding="utf-8")


def load_gt(job_id: str) -> np.ndarray:
    return np.load(result_dir(job_id) / "gt.npy", mmap_mode="r")


def load_gt3d(job_id: str) -> np.ndarray:
    return np.load(result_dir(job_id) / "gt3d.npy")


def has_gt(job_id: str) -> bool:
    return (result_dir(job_id) / "gt.npy").exists()


def load_seis(job_id: str) -> np.ndarray:
    return np.load(result_dir(job_id) / "seis.npy", mmap_mode="r")


def load_prob(job_id: str) -> np.ndarray:
    return np.load(result_dir(job_id) / "prob.npy", mmap_mode="r")


def load_prob3d(job_id: str) -> np.ndarray:
    return np.load(result_dir(job_id) / "prob3d.npy")


def load_meta(job_id: str) -> dict | None:
    p = result_dir(job_id) / "meta.json"
    if p.exists():
        return json.loads(p.read_text(encoding="utf-8"))
    return None


def has_result(job_id: str) -> bool:
    return (result_dir(job_id) / "prob.npy").exists()


# --------------------------------------------------------------------------- #
# Jobs
# --------------------------------------------------------------------------- #
def submit_job(upload_id: str, filename: str, src_path: str, threshold: float,
               min_voxels: int = 50) -> str:
    job_id = db.new_id("job_")
    d = result_dir(job_id)
    params = {"threshold": threshold, "min_voxels": min_voxels}
    db.create_job(job_id, upload_id, filename, params, str(d))
    _POOL.submit(_run_job, job_id, src_path, threshold, min_voxels)
    return job_id


def _run_job(job_id: str, src_path: str, threshold: float, min_voxels: int) -> None:
    try:
        db.update_job(job_id, status="running", progress=2.0, message="Loading volume")
        vol = np.ascontiguousarray(load_any(src_path), dtype=np.float32)
        model, device = model_service.get_model()
        st = compute_stats(vol)

        def cb(done: int, total: int) -> None:
            pct = 5.0 + 90.0 * (done / max(total, 1))
            db.update_job(job_id, progress=round(pct, 1),
                          message=f"Inference {done}/{total} patches")

        db.update_job(job_id, progress=5.0, message="Running inference", device=str(device.type))
        cfg = model_service.get_config()
        with model_service.INFER_LOCK:
            res = run_inference(
                model, vol, device,
                patch_size=cfg.inference.patch_size,
                overlap=cfg.inference.overlap,
                batch_size=cfg.inference.batch_size,
                blend=cfg.inference.blend,
                use_amp=cfg.inference.use_amp,
                oom_ladder=cfg.inference.oom_ladder,
                progress_cb=cb,
            )
        db.update_job(job_id, progress=96.0, message="Post-processing")
        post = postprocess(
            res.prob, threshold, min_voxels=min_voxels,
            volume_meta={"shape": list(st.shape), "dtype": st.dtype, "size_mb": st.size_mb},
            run_meta={"device": res.device, "runtime_s": res.runtime_s,
                      "patch_size": res.patch_size, "n_patches": res.n_patches},
        )
        meta = {
            "job_id": job_id,
            "shape": list(vol.shape),
            "threshold": threshold,
            "p2": float(st.p2), "p98": float(st.p98),
            "device": res.device, "runtime_s": res.runtime_s,
            "vram_peak_mb": res.vram_peak_mb, "oom_rung": res.oom_rung,
            "stats": post.stats,
            "created_at": time.time(),
        }
        _save_artifacts(result_dir(job_id), vol, res.prob, post.mask, meta)
        db.save_result(job_id, post.stats, list(vol.shape))
        db.update_job(job_id, status="done", progress=100.0, message="Complete",
                      runtime_s=res.runtime_s, device=res.device)
        db.log("info", "job_done", f"{job_id} {res.runtime_s}s {res.device}")
    except Exception as exc:  # noqa: BLE001 — surface any failure to the UI
        import traceback
        db.update_job(job_id, status="error", message=str(exc)[:400])
        db.log("error", "job_error", f"{job_id}: {traceback.format_exc()[:1500]}")


# --------------------------------------------------------------------------- #
# Demo (real precomputed result — instant page render)
# --------------------------------------------------------------------------- #
def _synthetic_demo_cube(n: int = 128) -> tuple[np.ndarray, np.ndarray]:
    """Fallback synthetic seismic cube + fault GT if no repo sample is present."""
    rng = np.random.default_rng(7)
    z = np.linspace(0, 6 * np.pi, n)
    layers = np.sin(z)[None, None, :] * np.ones((n, n, n), dtype=np.float32)
    layers += 0.15 * rng.standard_normal((n, n, n)).astype(np.float32)
    fault = np.zeros((n, n, n), dtype=np.float32)
    for f in (n // 3, 2 * n // 3):
        fault[f - 1:f + 1, :, :] = 1.0
        layers[f:, :, :] = np.roll(layers[f:, :, :], 6, axis=2)
    return layers, fault


def ensure_demo() -> str:
    """Create (once) a real demo result from a synthetic FaultSeg3D sample."""
    if has_result(DEMO_JOB_ID):
        return DEMO_JOB_ID
    from ..settings import REPO_ROOT

    seis_p = REPO_ROOT / "data" / "synthetic" / "seis" / "0.npy"
    fault_p = REPO_ROOT / "data" / "synthetic" / "fault" / "0.npy"
    if seis_p.exists():
        seis = np.ascontiguousarray(np.load(seis_p), dtype=np.float32)
        gt = np.load(fault_p).astype(np.float32) if fault_p.exists() else None
    else:
        seis, gt = _synthetic_demo_cube()

    model, device = model_service.get_model()
    cfg = model_service.get_config()
    with model_service.INFER_LOCK:
        res = run_inference(model, seis, device,
                            patch_size=cfg.inference.patch_size,
                            overlap=cfg.inference.overlap,
                            batch_size=cfg.inference.batch_size,
                            blend=cfg.inference.blend, use_amp=cfg.inference.use_amp)
    st = compute_stats(seis)
    post = postprocess(res.prob, DEFAULT_THRESHOLD, min_voxels=50,
                       volume_meta={"shape": list(st.shape), "dtype": st.dtype, "size_mb": st.size_mb},
                       run_meta={"device": res.device, "runtime_s": res.runtime_s})
    stats = dict(post.stats)
    if gt is not None:
        stats["ground_truth_f1"] = _dice_f1(post.mask, gt >= 0.5)
    meta = {
        "job_id": DEMO_JOB_ID, "shape": list(seis.shape), "threshold": DEFAULT_THRESHOLD,
        "p2": float(st.p2), "p98": float(st.p98), "device": res.device,
        "runtime_s": res.runtime_s, "stats": stats, "is_demo": True,
        "source": seis_p.name if seis_p.exists() else "generated",
        "created_at": time.time(),
    }
    _save_artifacts(result_dir(DEMO_JOB_ID), seis, res.prob, post.mask, meta, gt=gt)
    db.save_result(DEMO_JOB_ID, stats, list(seis.shape))
    db.log("info", "demo_ready", f"{res.runtime_s}s on {res.device}")
    return DEMO_JOB_ID


def _dice_f1(pred: np.ndarray, gt: np.ndarray) -> float:
    pred = pred.astype(bool)
    gt = gt.astype(bool)
    inter = float(np.logical_and(pred, gt).sum())
    denom = float(pred.sum() + gt.sum())
    return round(2 * inter / denom, 4) if denom > 0 else 0.0
