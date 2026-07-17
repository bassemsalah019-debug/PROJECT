# Seismic Intelligence OS

A production FastAPI application that turns the **Google Stitch** export
(`stitch_seismic_intelligence_os/`, the green "Aether Seismic OS" design) into a
fully functional **commercial-grade** platform for synthetic-to-real seismic
fault detection — with an AI Copilot, RAG, prospect intelligence, analytics, and
automated report generation.

It is **additive and inference-only**: it reuses the repo's proven ML core
(`src/` + `seismicfaultnet/core/`) and the promoted checkpoint
(`outputs/checkpoints/best_model.pth`, **epoch 207**) unchanged. Nothing is
retrained and no checkpoint is ever written. (The earlier cyan v1 export is
retired from routing but preserved in git history.)

## What it does

| Page | Route | Real content |
|------|-------|--------------|
| **Live Inference** | `/` | Upload (SEG-Y/NPY/NPZ) → predict → **Three.js fault cloud** (pred red, GT green, confusion) + 2D slices + result tabs + downloads + **Seismic Copilot** |
| **Dashboard** | `/dashboard` | Mission overview — headline metrics, live system status, recent predictions, demo overlay, quick actions |
| **Data** | `/data` | Dataset explorer — Synthetic / F3 / Penobscot cards (+ honest Thebe placeholder), upload history |
| **Models** | `/models` | Model registry — architecture, documented metrics, threshold curve, checkpoint lineage (one real model) |
| **Prospect Intelligence** | `/prospect` | AI-assisted trap candidates from the fault network — ranked, 2D/3D mapped, sealing/dip, pathways, CSV/GeoJSON export (always badged *not a confirmed discovery*) |
| **Seismic Analytics** | `/analytics` | Real metrics, training curves, domain-adaptation bars, **interactive** threshold sensitivity, live fault geometry |
| **Reports** | `/reports` | Renders the project's markdown reports (searchable) **and generates** Executive / Technical documents in Markdown / HTML / PDF / PPTX |
| **Settings** | `/settings` | Copilot provider (OpenAI / Claude / Gemini / Offline) + key, RAG index status/rebuild, color legend, system info |

The 4 OS screens are served **visually unchanged** — only a wiring `<script>` is
injected before `</body>`; the placeholder Three.js is swapped for the real data
viewer, and pages missing a body background get one at serve time. The Settings
page is an on-brand custom page built from the same design system.

### Color semantics (one source of truth, `settings.COLOR_SEMANTICS`)
Ground truth = **green**, prediction = **red**, correct overlap (TP) = **yellow**,
probability = **blue gradient** — consistent across 2D slices, the 3D viewer,
charts, the prospect map, legends, and generated reports.

## AI features

- **Seismic Copilot** — chat grounded in the project corpus (SSE streaming, quick
  actions, source citations). Providers: OpenAI / Anthropic / Gemini via HTTP, plus
  an **Offline** template provider that needs no key and never fails a demo.
- **RAG** — pure-Python BM25 over ~40 project documents (reports, metrics JSON/CSV,
  architecture) + a `knowledge/` drop-folder (add Thebe docs there, then reindex).
  The copilot answers **only** from retrieved chunks and cites them.
- **Fault statistics** — connected components, per-component volume / length /
  strike / dip (PCA), total surface area, continuity, probability & confidence
  histograms (`/api/faultstats/{job}`).
- **Prospect intelligence** — fault graph → ranked fault-bounded trap candidates
  with a transparent score + sealing proxy + migration pathways (`/api/prospect/{job}`).
- **Report generation** — Executive & Technical reports in md/html/pdf/pptx from
  real stats + figures + prospects; LLM narrative when a provider is configured,
  deterministic template otherwise (`/api/generate/{doc}/{fmt}`).

## Architecture

```
seismic_platform/
  backend/
    main.py            FastAPI app: serves pages (script injection) + mounts /api
    settings.py        paths, upload limits, PROJECT metrics (single source of truth)
    db.py              SQLite: uploads / jobs / results / logs
    imaging.py         seismic|prob|overlay slice -> PNG (numpy + PIL)
    report_pdf.py      prediction-summary PDF (reportlab)
    routers/api.py     all /api endpoints
    services/
      model_service.py       loads the model ONCE (reuses seismicfaultnet.core)
      inference_service.py    upload parse, async jobs, artifacts, demo warmup
      reports_service.py      markdown discovery/serving
      datasets_service.py     real outputs/*.json + figures
  web/
    pages/             reports.html, domain.html (custom, on-brand)
    static/js/         platform.js (nav + API client) + pages/*.js + vendored three/marked
    static/css/        theme.css
  data/                SQLite db + uploads + results (created at runtime)
```

Inference reuses `seismicfaultnet.core`: VRAM-safe sliding-window `run_inference`
(128³ patches, Gaussian blend, GPU→CPU OOM ladder) and `postprocess` (threshold →
morphology → 3D connected components → statistics). Big volumes never travel whole
to the browser — slices are rendered server-side and the 3D viewer receives a
decimated `uint8` probability cube.

### API

Core: `GET /api/health` · `GET /api/model` · `GET /api/colors` · `POST /api/upload` ·
`POST /api/predict` · `GET /api/jobs/{id}[/events]` (SSE) · `GET /api/result/{id}` ·
`GET /api/slices/{id}?kind=seismic|prob|overlay|prediction|groundtruth|difference` ·
`GET /api/3d/{id}[/volume|/gt]` · `GET /api/statistics/{id}` · `GET /api/faultstats/{id}` ·
`GET /api/prospect/{id}` · `GET /api/datasets` · `GET /api/statistics/project` ·
`GET /api/reports[/{id}]` · `GET /api/download/{id}/{artifact}`

AI: `GET/POST /api/settings` · `POST /api/settings/test` · `GET /api/rag/status` ·
`POST /api/rag/reindex` · `GET /api/rag/search` · `POST /api/copilot` ·
`GET /api/copilot/stream` (SSE) · `GET /api/generate/{executive|technical}/{md|html|pdf|pptx}`

Uploads accept **SEG-Y / NPY / NPZ** (`.segy/.sgy/.npy/.npz/.dat`), auto-detected,
validated, size-capped (800 MB). Downloads: `prob.npy`, `mask.npy`, `overlay.png`,
`stats.json`, `stats.csv`, `report.pdf`.

## Run locally

The repo's CPU torch venv already has everything except FastAPI, which is installed:

```bash
# Windows
seismic_platform\run.bat 8000
# Linux / macOS
./seismic_platform/run.sh 8000
```

Then open http://127.0.0.1:8000/. The first boot runs one real inference to build
an instant demo result (cached to `data/results/demo/`); every page then renders
immediately, and `/inference` runs genuine predictions on uploaded volumes.

## Deploy

**Docker** (build from the repo root so the ML core is in context):

```bash
docker build -f seismic_platform/Dockerfile -t seismicdetect-ai .
docker run -p 7860:7860 seismicdetect-ai      # -> http://localhost:7860
```

The image is CPU-only and self-contained (with no `data/` mounted the demo uses a
generated cube). For a GPU host, install a CUDA torch wheel and run with `--gpus all`.

**Hugging Face Spaces** (Docker SDK) — add this frontmatter to the Space `README.md`:

```yaml
---
title: SeismicDetect AI
sdk: docker
app_port: 7860
---
```

**Render / Azure / any Linux or Windows host**: run the Docker image or
`uvicorn backend.main:app` in a Python env with the ML core on `PYTHONPATH`.
Health probe: `GET /api/health`.

## Verified (QA gates)

- **G1** — 14/14 core endpoints return 200; model loads **once** on CPU; demo cached.
- **G2** — all 5 OS pages render with **zero JS console errors** (Playwright), nav routed.
- **G3** — fresh upload (npy/npz) → async predict → faultstats → prospects →
  Executive/Technical reports in md/html/pdf/pptx, all green.
- **G4** — RAG indexes ~815 chunks from ~49 docs; copilot answers are grounded and cited.
- **G5** — Offline provider works with **no API key**; provider errors fall back gracefully.
- **G6** — Color semantics identical across 2D / 3D / prospect map / charts / legend.
- Graceful failures: bad extension → 400, corrupt/unsupported volume → 422, missing → 404.

## Model truth (do not contradict)

The trained model is a **plain 3D U-Net (FaultSeg3D)** — no attention gates, no
dropout — trained on synthetic FaultSeg3D and applied **zero-shot** to real
surveys. "Domain adaptation" here means input-normalization matching (global →
per-patch z-score), **not** adversarial training or label fine-tuning. Headline
numbers shown in the UI are the documented, verified values.
