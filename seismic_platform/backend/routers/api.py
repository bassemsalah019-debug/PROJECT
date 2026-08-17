"""All JSON/binary API endpoints for the SeismicDetect AI platform (prefix /api)."""

from __future__ import annotations

import asyncio
import io
import json
import time
from pathlib import Path

import numpy as np
from fastapi import APIRouter, File, Form, HTTPException, Query, UploadFile
from fastapi.responses import JSONResponse, Response, StreamingResponse

from .. import db
from ..imaging import get_slice, overlay_png, render
from ..settings import (
    ALLOWED_EXT,
    COLOR_SEMANTICS,
    DEFAULT_THRESHOLD,
    DEMO_JOB_ID,
    MAX_UPLOAD_BYTES,
    PROJECT,
    UPLOAD_DIR,
)
from ..services import (
    datasets_service,
    faultstats_service,
    inference_service,
    model_service,
    prospect_service,
    reports_service,
)

_FAULTSTATS_CACHE: dict[str, dict] = {}
_PROSPECT_CACHE: dict[str, dict] = {}

router = APIRouter(prefix="/api")


# --------------------------------------------------------------------------- #
# Health / model / deployment
# --------------------------------------------------------------------------- #
@router.get("/health")
def health() -> dict:
    return {
        "status": "ok",
        "model_loaded": model_service.is_loaded(),
        "device": model_service.device_info(),
        "db": db.counts(),
        "demo_ready": inference_service.has_result(DEMO_JOB_ID),
        "time": time.time(),
    }


@router.get("/model")
def model() -> dict:
    return model_service.model_info()


@router.get("/deployment")
def deployment() -> dict:
    dev = model_service.device_info()
    return {
        "runtime": {
            "device": dev.get("device"),
            "cuda_available": dev.get("cuda_available"),
            "torch": dev.get("torch_version"),
            "gpu": dev.get("gpu_name"),
        },
        "targets": [
            {"name": "Docker", "icon": "deployed_code", "status": "ready",
             "detail": "Multi-stage image, CPU/GPU torch selectable."},
            {"name": "Hugging Face Spaces", "icon": "smart_toy", "status": "ready",
             "detail": "SDK: docker — FastAPI + Uvicorn on port 7860."},
            {"name": "Render", "icon": "cloud", "status": "ready",
             "detail": "Web service via Dockerfile; health probe /api/health."},
            {"name": "Azure", "icon": "cloud_queue", "status": "ready",
             "detail": "Container Apps / App Service (Linux container)."},
            {"name": "Linux / Windows", "icon": "terminal", "status": "ready",
             "detail": "uvicorn backend.main:app — native host env."},
        ],
        "endpoints": [r for r in _ENDPOINT_INDEX],
    }


# --------------------------------------------------------------------------- #
# Statistics / datasets / figures / reports
# --------------------------------------------------------------------------- #
@router.get("/statistics/project")
def statistics_project() -> dict:
    return datasets_service.project_statistics()


@router.get("/statistics/domain-adaptation")
def statistics_domain() -> dict:
    return datasets_service.domain_adaptation()


@router.get("/datasets")
def datasets() -> dict:
    return {"datasets": datasets_service.datasets()}


@router.get("/figures/{name}")
def figure(name: str) -> Response:
    p = datasets_service.figure_path(name)
    if p is None:
        raise HTTPException(404, "figure not found")
    media = "image/png" if p.suffix.lower() == ".png" else "image/jpeg"
    return Response(p.read_bytes(), media_type=media,
                    headers={"Cache-Control": "public, max-age=86400"})


@router.get("/reports")
def reports() -> dict:
    return {"reports": reports_service.list_reports()}


@router.get("/reports/{report_id}")
def report(report_id: str) -> dict:
    res = reports_service.get_markdown(report_id)
    if res is None:
        raise HTTPException(404, "report not found")
    title, md = res
    return {"id": report_id, "title": title, "markdown": md}


# --------------------------------------------------------------------------- #
# Upload
# --------------------------------------------------------------------------- #
@router.post("/upload")
async def upload(file: UploadFile = File(...)) -> dict:
    name = file.filename or "upload"
    ext = Path(name).suffix.lower()
    if ext not in ALLOWED_EXT:
        raise HTTPException(400, f"Unsupported type '{ext}'. Allowed: {sorted(ALLOWED_EXT)}")
    uid = db.new_id("up_")
    dest = UPLOAD_DIR / f"{uid}{ext}"
    size = 0
    with dest.open("wb") as out:
        while chunk := await file.read(1 << 20):
            size += len(chunk)
            if size > MAX_UPLOAD_BYTES:
                out.close()
                dest.unlink(missing_ok=True)
                raise HTTPException(413, f"File exceeds {MAX_UPLOAD_BYTES // (1024*1024)} MB limit")
            out.write(chunk)
    try:
        meta = await asyncio.to_thread(inference_service.probe_upload, dest)
    except Exception as exc:  # noqa: BLE001
        dest.unlink(missing_ok=True)
        raise HTTPException(422, f"Could not read volume: {exc}") from exc

    dev = model_service.device_info().get("device", "cpu")
    eta = inference_service.estimate_runtime_s(tuple(meta["shape"]), dev)
    db.add_upload(uid, name, str(dest), ext.lstrip("."), size, meta["shape"], meta["dtype"])
    db.log("info", "upload", f"{name} {meta['shape']}")
    return {
        "upload_id": uid, "filename": name, "format": ext.lstrip("."),
        "size_bytes": size, "size_mb": round(size / 1e6, 2),
        "metadata": meta, "estimated_runtime_s": eta,
    }


@router.get("/upload/{upload_id}/preview")
def upload_preview(upload_id: str, plane: str = "inline", index: int | None = None) -> Response:
    up = db.get_upload(upload_id)
    if not up:
        raise HTTPException(404, "upload not found")
    vol = inference_service.load_any(up["path"])
    axis = {"inline": 0, "crossline": 1, "timeslice": 2}.get(plane, 0)
    idx = index if index is not None else vol.shape[axis] // 2
    png = render("seismic", get_slice(np.asarray(vol), plane, idx))
    return Response(png, media_type="image/png")


# --------------------------------------------------------------------------- #
# Predict (async job) + status/SSE
# --------------------------------------------------------------------------- #
@router.post("/predict")
def predict(upload_id: str = Form(...), threshold: float = Form(DEFAULT_THRESHOLD),
            min_voxels: int = Form(50)) -> dict:
    up = db.get_upload(upload_id)
    if not up:
        raise HTTPException(404, "upload not found")
    threshold = float(min(max(threshold, 0.05), 0.95))
    job_id = inference_service.submit_job(upload_id, up["filename"], up["path"],
                                          threshold, min_voxels)
    return {"job_id": job_id, "status": "queued", "threshold": threshold}


@router.get("/jobs")
def jobs() -> dict:
    return {"jobs": db.list_jobs()}


@router.get("/jobs/{job_id}")
def job_status(job_id: str) -> dict:
    job = db.get_job(job_id)
    if not job:
        raise HTTPException(404, "job not found")
    return job


@router.get("/jobs/{job_id}/events")
async def job_events(job_id: str) -> StreamingResponse:
    async def stream():
        last = None
        for _ in range(6000):  # ~10 min ceiling
            job = db.get_job(job_id)
            if not job:
                yield f"data: {json.dumps({'status': 'error', 'message': 'not found'})}\n\n"
                return
            payload = {"status": job["status"], "progress": job.get("progress"),
                       "message": job.get("message")}
            if payload != last:
                yield f"data: {json.dumps(payload)}\n\n"
                last = payload
            if job["status"] in ("done", "error"):
                return
            await asyncio.sleep(0.5)
    return StreamingResponse(stream(), media_type="text/event-stream",
                             headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"})


# --------------------------------------------------------------------------- #
# Results: dims / statistics / slices / 3D
# --------------------------------------------------------------------------- #
def _require_result(job_id: str) -> dict:
    meta = inference_service.load_meta(job_id)
    if meta is None or not inference_service.has_result(job_id):
        raise HTTPException(404, "result not available")
    return meta


@router.get("/result/{job_id}")
def result(job_id: str) -> dict:
    meta = _require_result(job_id)
    d, h, w = meta["shape"]
    return {
        "job_id": job_id,
        "shape": meta["shape"],
        "planes": {
            "inline": {"max": d - 1, "default": d // 2},
            "crossline": {"max": h - 1, "default": h // 2},
            "timeslice": {"max": w - 1, "default": w // 2},
        },
        "threshold": meta.get("threshold", DEFAULT_THRESHOLD),
        "device": meta.get("device"),
        "runtime_s": meta.get("runtime_s"),
        "is_demo": meta.get("is_demo", False),
        "has_gt": inference_service.has_gt(job_id),
        "stats": meta.get("stats", {}),
    }


@router.get("/statistics/{job_id}")
def statistics(job_id: str) -> dict:
    meta = _require_result(job_id)
    return {"job_id": job_id, "shape": meta["shape"], "stats": meta.get("stats", {})}


@router.get("/faultstats/{job_id}")
def faultstats(job_id: str) -> dict:
    _require_result(job_id)
    if job_id not in _FAULTSTATS_CACHE:
        _FAULTSTATS_CACHE[job_id] = faultstats_service.compute(job_id)
    return _FAULTSTATS_CACHE[job_id]


@router.get("/prospect/{job_id}")
def prospect(job_id: str) -> dict:
    _require_result(job_id)
    if job_id not in _PROSPECT_CACHE:
        _PROSPECT_CACHE[job_id] = prospect_service.compute(job_id)
    return _PROSPECT_CACHE[job_id]


@router.get("/colors")
def colors() -> dict:
    return COLOR_SEMANTICS


@router.get("/slices/{job_id}")
def slices(job_id: str, plane: str = "inline", index: int = 0,
           kind: str = "prediction", threshold: float = DEFAULT_THRESHOLD,
           opacity: float = 0.75) -> Response:
    """kind in {seismic, prob, overlay, prediction, groundtruth, difference}."""
    meta = _require_result(job_id)
    p2, p98 = meta.get("p2"), meta.get("p98")
    seis2d = get_slice(np.asarray(inference_service.load_seis(job_id)), plane, index)
    prob2d = None
    if kind != "seismic":
        prob2d = get_slice(np.asarray(inference_service.load_prob(job_id)), plane, index)
    gt2d = None
    if kind in ("groundtruth", "difference") and inference_service.has_gt(job_id):
        gt2d = get_slice(np.asarray(inference_service.load_gt(job_id)), plane, index)
    png = render(kind, seis2d, prob2d, gt2d, threshold, opacity, p2, p98)
    return Response(png, media_type="image/png", headers={"Cache-Control": "no-cache"})


@router.get("/3d/{job_id}")
def viz3d_meta(job_id: str) -> dict:
    _require_result(job_id)
    vol = inference_service.load_prob3d(job_id)
    return {"job_id": job_id, "dims": list(vol.shape),
            "downsample": inference_service.load_meta(job_id).get("downsample", 3),
            "max": int(vol.max()), "n_voxels": int(vol.size)}


@router.get("/3d/{job_id}/volume")
def viz3d_volume(job_id: str) -> Response:
    _require_result(job_id)
    vol = inference_service.load_prob3d(job_id)
    return Response(vol.tobytes(order="C"), media_type="application/octet-stream",
                    headers={"X-Dims": ",".join(map(str, vol.shape)),
                             "Cache-Control": "no-cache"})


@router.get("/3d/{job_id}/gt")
def viz3d_gt(job_id: str) -> Response:
    _require_result(job_id)
    if not inference_service.has_gt(job_id):
        raise HTTPException(404, "no ground truth for this job")
    vol = inference_service.load_gt3d(job_id)
    return Response((vol.astype(np.uint8) * 255).tobytes(order="C"),
                    media_type="application/octet-stream",
                    headers={"X-Dims": ",".join(map(str, vol.shape)), "Cache-Control": "no-cache"})


# --------------------------------------------------------------------------- #
# Downloads
# --------------------------------------------------------------------------- #
def _stats_csv(stats: dict) -> str:
    rows = ["key,value"]
    def flat(prefix: str, obj):
        for k, v in obj.items():
            key = f"{prefix}{k}"
            if isinstance(v, dict):
                flat(f"{key}.", v)
            elif isinstance(v, list):
                rows.append(f"{key},\"{v}\"")
            else:
                rows.append(f"{key},{v}")
    flat("", stats)
    return "\n".join(rows)


@router.get("/download/{job_id}/{artifact}")
def download(job_id: str, artifact: str,
             plane: str = "inline", index: int = 0,
             threshold: float = DEFAULT_THRESHOLD, opacity: float = 0.75) -> Response:
    meta = _require_result(job_id)
    d = inference_service.result_dir(job_id)
    if artifact in ("prob.npy", "mask.npy", "prob3d.npy"):
        fp = d / artifact
        if not fp.exists():
            raise HTTPException(404, "artifact missing")
        return Response(fp.read_bytes(), media_type="application/octet-stream",
                        headers={"Content-Disposition": f'attachment; filename="{job_id}_{artifact}"'})
    if artifact == "stats.json":
        return Response(json.dumps(meta.get("stats", {}), indent=2),
                        media_type="application/json",
                        headers={"Content-Disposition": f'attachment; filename="{job_id}_stats.json"'})
    if artifact == "stats.csv":
        return Response(_stats_csv(meta.get("stats", {})), media_type="text/csv",
                        headers={"Content-Disposition": f'attachment; filename="{job_id}_stats.csv"'})
    if artifact == "overlay.png":
        seis = inference_service.load_seis(job_id)
        prob = inference_service.load_prob(job_id)
        png = overlay_png(get_slice(np.asarray(seis), plane, index),
                          get_slice(np.asarray(prob), plane, index),
                          threshold, opacity, meta.get("p2"), meta.get("p98"))
        return Response(png, media_type="image/png",
                        headers={"Content-Disposition": f'attachment; filename="{job_id}_{plane}_{index}.png"'})
    if artifact == "report.pdf":
        from ..report_pdf import build_summary_pdf
        pdf = build_summary_pdf(job_id, meta)
        return Response(pdf, media_type="application/pdf",
                        headers={"Content-Disposition": f'attachment; filename="{job_id}_report.pdf"'})
    if artifact in ("prospects.csv", "prospects.geojson"):
        pros = _PROSPECT_CACHE.get(job_id) or prospect_service.compute(job_id)
        _PROSPECT_CACHE[job_id] = pros
        if artifact == "prospects.csv":
            hdr = "id,type,confidence_tier,score,sealing_likelihood,mean_fault_confidence,size_voxels,dip_deg,depth_min,depth_max"
            lines = [hdr] + [
                f'{p["id"]},{p["type"]},{p["confidence_tier"]},{p["score"]},{p["sealing_likelihood"]},'
                f'{p["mean_fault_confidence"]},{p["size_voxels"]},{p["dip_deg"]},'
                f'{p["depth_range_samples"][0]},{p["depth_range_samples"][1]}'
                for p in pros["prospects"]]
            return Response("\n".join(lines) + f'\n# {pros["disclaimer"]}\n', media_type="text/csv",
                            headers={"Content-Disposition": f'attachment; filename="{job_id}_prospects.csv"'})
        # GeoJSON — map_xy are normalised [0,1] volume coords (NOT geographic);
        # documented in the "crs" note so no false georeferencing is implied.
        gj = {"type": "FeatureCollection",
              "crs_note": "coordinates are normalised inline/crossline fractions [0,1], not a geographic CRS",
              "disclaimer": pros["disclaimer"],
              "features": [{"type": "Feature",
                            "geometry": {"type": "Point", "coordinates": p["map_xy"]},
                            "properties": {k: p[k] for k in ("id", "type", "confidence_tier", "score",
                                                             "sealing_likelihood", "dip_deg", "size_voxels")}}
                           for p in pros["prospects"]]}
        return Response(json.dumps(gj, indent=2), media_type="application/geo+json",
                        headers={"Content-Disposition": f'attachment; filename="{job_id}_prospects.geojson"'})
    raise HTTPException(404, f"unknown artifact '{artifact}'")


# --------------------------------------------------------------------------- #
# Endpoint index (surfaced on the deployment page)
# --------------------------------------------------------------------------- #
_ENDPOINT_INDEX = [
    {"method": "GET", "path": "/api/health"},
    {"method": "GET", "path": "/api/model"},
    {"method": "POST", "path": "/api/upload"},
    {"method": "POST", "path": "/api/predict"},
    {"method": "GET", "path": "/api/jobs/{id}"},
    {"method": "GET", "path": "/api/slices/{id}"},
    {"method": "GET", "path": "/api/3d/{id}"},
    {"method": "GET", "path": "/api/statistics/{id}"},
    {"method": "GET", "path": "/api/datasets"},
    {"method": "GET", "path": "/api/reports"},
    {"method": "GET", "path": "/api/download/{id}/{artifact}"},
    {"method": "GET", "path": "/api/deployment"},
]
