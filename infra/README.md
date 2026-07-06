# FaultLens Infrastructure

Local development stack. **Postgres, Redis, API, and Web run in Docker.** The
**GPU inference worker runs natively** on the host so it has direct, driver-safe
access to your RTX GPU (no WSL2/Docker GPU passthrough fragility).

```
┌─────────────┐   /api/* (rewrite)   ┌──────────────┐  enqueue   ┌─────────┐
│  web :3000  │ ───────────────────▶ │  api :8000   │ ─────────▶ │  redis  │
│  (Docker)   │                      │  (Docker)    │            │ (Docker)│
└─────────────┘                      └──────┬───────┘            └────┬────┘
                                            │ async                   │ consume
                                     ┌──────▼───────┐          ┌──────▼────────┐
                                     │ postgres     │          │ GPU worker    │
                                     │ (Docker)     │          │ (NATIVE host) │
                                     └──────────────┘          │ imports src/  │
                                                               └───────────────┘
```

## 1. Start the containerised services
```bash
cd infra
docker compose up --build
```
- Web → http://localhost:3000
- API docs → http://localhost:8000/docs
- API health → http://localhost:8000/health

The repo root is bind-mounted into the API container at `/workspace`, so the API
and the native worker share the same job-storage directory and model checkpoint.

## 2. Start the GPU worker natively (separate terminal)
Use the repo's existing Python env (the one with torch + CUDA + the dependencies
from the root `requirements.txt`). Then install the API package's deps so the
worker can import `faultlens_api` and `rq`:

```bash
pip install ./apps/api          # rq, redis, pydantic-settings, ...
python -m worker.worker         # run from apps/api/ (or repo root)
```
The worker connects to `redis://localhost:6379` (published by compose), loads
`outputs/checkpoints/best_model.pth` once, and processes inference jobs serially
(concurrency = 1, matching the single local GPU).

## Notes
- For the fastest frontend DX you can instead run `apps/web` with `npm run dev`
  natively and only bring up `postgres`, `redis`, `api` in Docker.
- A production compose (no bind mounts, `next build`, CUDA worker image) is added
  at the deployment milestone.
