# FaultLens — Platform

> The production web platform layered on top of this repository's seismic
> fault-detection ML core. The ML pipeline (`src/`), the trained model
> (`outputs/checkpoints/`), the documentation, and the Gradio demo (`demo/`) are
> **unchanged** — FaultLens wraps them, it does not replace them.

FaultLens turns the FaultSeg3D 3D U-Net into an enterprise-grade product: upload a
seismic volume, run fault detection asynchronously on a GPU, and explore the
result as an interactive **3D** fault model with reports and history.

## Architecture

```
apps/
  web/    Next.js 15 (App Router, TS) + Tailwind v4 + R3F 3D viewer   [Docker]
  api/    FastAPI (router → service → repository → DTO)               [Docker]
    worker/   RQ GPU worker — imports src.preprocessing VERBATIM      [NATIVE host]
infra/    docker-compose (postgres, redis, api, web) + Dockerfiles
src/      ML CORE — unchanged (model, inference, preprocessing, ...)
```

- **Async by design:** the API validates an upload, enqueues a job to **Redis/RQ**,
  and returns immediately. The native **GPU worker** runs sliding-window inference
  (reusing `src.preprocessing.predict_faults`) and writes artifacts to shared
  storage. The browser follows progress over **SSE**.
- **Why the worker is native:** the host already has a proven PyTorch/CUDA env;
  this avoids GPU-in-Docker-on-Windows fragility while keeping everything else
  reproducible in containers. It stays cloud-portable (swap to a CUDA worker image).
- **Big-volume rule:** a full F3 probability volume is ~1.1 GB. The DB stores only
  metadata/metrics/paths; volumes live on disk (memmap), slices are served on
  demand, and a small decimated cube is sent to the browser for the 3D viewer.

## Quickstart

```bash
# 1. containerised services (web, api, postgres, redis)
cd infra && docker compose up --build

# 2. GPU worker — natively, in the repo's torch/CUDA env (separate terminal)
pip install ./apps/api
python -m worker.worker
```
Then open http://localhost:3000 (app) and http://localhost:8000/docs (API).

See [`infra/README.md`](infra/README.md), [`apps/api`](apps/api), and
[`apps/web/README.md`](apps/web/README.md) for details.

## Milestones
- **M0** ✅ Foundation: monorepo, Docker stack, design system, health API, worker bridge.
- **M1** ✅ Inference API + queue + worker (upload → job → result, slices, 3D cube, SSE, OpenAPI).
- **M2** ✅ Postgres + SQLAlchemy (jobs, inspections, users, audit; soft deletes; dev create_all + seed admin).
- **M3** ✅ Web app: auth, shell, dashboard, upload → live status → **3D viewer (R3F)** + 2D scrubber, history, admin.
- **M4** ✅ RBAC auth (JWT + refresh; Interpreter / Reviewer / Admin; Reviewer approval workflow; audit trail).
- **M5** *(next)* Tests (unit/API/inference-contract), ESLint flat config, CI, observability, on-brand PDF/CSV reports.
- **M6** *(optional)* ONNX/FP16 packaging — opt-in, preserving documented numbers.

Verified: backend `compileall` clean; frontend `tsc --noEmit` clean; `next build` green (10 routes).

## Status
This is **assistive** interpretation tooling, not an authoritative decision system.
Synthetic test F1 **0.877** (meets the FaultSeg3D benchmark); real surveys are
evaluated label-free by coherence (F3 0.937, Penobscot 0.987). See
[`EXECUTIVE_SUMMARY.md`](EXECUTIVE_SUMMARY.md).
