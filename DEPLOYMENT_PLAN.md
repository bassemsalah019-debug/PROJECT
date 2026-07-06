# Deployment & Presentation Plan — Seismic Fault Detection

**Goal:** present this project to companies (geoscience software, oil & gas service
companies, ML teams, prospective employers) in the most convincing, professional format.

**What the project is, in one line:** an independently-implemented PyTorch reproduction
of FaultSeg3D (3D U-Net) that **meets the published 0.87 benchmark** on held-out data
(test F1 0.86 at threshold 0.5, **0.877 at the validation-tuned threshold**) and is
applied zero-shot to the real Netherlands F3 survey, with an honest, quantified
domain-gap analysis.

---

## 1. What "best format for companies" actually means

Companies do not read 1,500-line reports. They make a judgment in ~3 minutes. The format
that wins is a **layered package**, each layer deeper than the last, so a reviewer can
stop at any point already impressed:

| Layer | Artifact | Time to consume | Purpose |
|---|---|---|---|
| 1. Hook | **Live web demo** (upload → fault prediction in the browser) | 60 sec | "It works, on real data, right now." |
| 2. Skim | **1-page case study** (PDF/Notion): problem → method → result → limits | 2 min | The story + the headline numbers |
| 3. Visual | **The slide deck** (already built, now showing real numbers) | 5–10 min | Structured walkthrough for a meeting |
| 4. Proof | **GitHub repo** (clean README, reproducible, `requirements.txt`) | 10 min | Engineering credibility |
| 5. Depth | **The full technical report** + notebook | on request | For a technical deep-dive / committee |

**Priority order to build:** Layer 4 (repo) and Layer 2 (1-pager) cost almost nothing and
should exist first. Layer 1 (live demo) is the single highest-impact item and is the focus
of the technical plan below.

---

## 2. The live demo — system architecture

A reviewer uploads (or selects) a seismic volume and gets back fault predictions with
interactive slice/3D views. Because inference is minutes-long, the design is **async with
a job queue** — never block the HTTP request.

```
 Browser (frontend)
   │  upload SEG-Y / .npy  + params (threshold, overlap)
   ▼
 FastAPI  ──┬─ POST /predict  → validate file → enqueue job → return job_id
            ├─ GET  /status/{id} → queued | running | done | error
            └─ GET  /result/{id} → slice PNGs, 3D HTML, prob volume, metrics
   │ enqueue (Redis)
   ▼
 Worker (GPU)  ── loads best_model.pth once ── src.inference.sliding_window_inference
   │  writes prob volume + figures to object storage
   ▼
 Storage (local disk / S3)  ──  served back to the browser
```

**Why this shape:** the project already has the hard parts — `load_segy_cube` (handles
F3's irregular polygon), `sliding_window_inference` (per-patch normalization), and the
visualization code. The web app is a thin async wrapper around them; no model code changes.

---

## 3. Recommended tech stack (decisive picks)

| Layer | Pick | Why (vs alternatives) |
|---|---|---|
| **Frontend (MVP)** | **Gradio** | Upload + image/HTML output in ~100 lines; built for ML demos. Streamlit is the alternative if you want more layout control (a "research console"). |
| **Frontend (production)** | **Next.js / React** | Full control, auth, polished async UX — only worth it at Phase 3. |
| **Backend** | **FastAPI** | Async (essential for long jobs), typed validation, auto OpenAPI docs, native background tasks. Flask is synchronous and awkward here; Django is overkill. |
| **Job queue** | **Redis + RQ** (or Celery) | Decouples the 10–15 min inference from the request; lets the GPU process one job at a time safely. |
| **Model serving** | Load `best_model.pth` once at worker start (eval, `weights_only=False`); reuse `sliding_window_inference`. | No re-architecture — the inference code is already production-shaped. |
| **Slice views** | server-side **matplotlib** (reuse `src/visualize.py`) | Already produces inline/crossline/timeslice overlays. |
| **3D / interactive** | **Plotly** (HTML) | Already used in the project (`f3_3d_*.html`); renders in any browser with no plugin. |
| **Volume viewer (later)** | niivue / itk-vtk-viewer | Smooth in-browser scrubbing of the full cube at Phase 3. |
| **Storage** | local disk (MVP) → **S3/MinIO** (hosted) | UUID-keyed uploads + results, presigned download, TTL cleanup. |
| **Packaging** | **Docker** (CUDA base) | One image for API, one for the GPU worker, one Redis — reproducible anywhere. |

---

## 4. Phased roadmap

### Phase 1 — Demo (≈ 1 weekend, 1–3 days)
- **Features:** Gradio app; upload a small SEG-Y/`.npy` *or* pick the bundled F3; run inference; show inline/crossline/timeslice overlays + one interactive 3D HTML; threshold + overlap sliders.
- **Deliverable:** a shareable local/Colab link + a 60-second screen recording (so a demo never depends on live GPU).
- **Challenges:** SEG-Y validation; keeping the demo volume small enough to infer fast; GPU memory.
- **Effort:** Low. This is the highest ROI — build it first.

### Phase 2 — Hosted research platform (≈ 1–2 weeks)
- **Features:** FastAPI + Redis/RQ queue; job submit + poll; persistent result storage; Streamlit or Next.js UI; per-patch-normalization toggle, threshold tuning, artifact masking; downloadable `.npy`/figures; basic auth; deployed to a cloud GPU box with a public URL.
- **Deliverable:** a permanent link you can put on your CV/LinkedIn and send to companies.
- **Challenges:** long-job orchestration; chunked/resumable large uploads; concurrency limits on one GPU; result lifecycle/cleanup.
- **Effort:** Medium.

### Phase 3 — Production-ready (≈ 1–3 months)
- **Features:** multi-user auth + quotas; autoscaling GPU workers; monitoring/logging/alerting; model versioning + A/B; uncertainty/confidence display; audit trail; arbitrary survey geometries; SLA.
- **Challenges:** GPU autoscaling cost; data security/compliance for proprietary surveys; calibration + human-in-the-loop UX; liability framing ("assistive, not authoritative").
- **Effort:** High. Only pursue if a company actually wants to pilot it.

---

## 5. Hosting, hardware & cost

| Option | When | Hardware | Indicative cost |
|---|---|---|---|
| **Local workstation** | MVP / live demo at a meeting | The existing RTX 2000 Ada (16 GB) is sufficient | $0 |
| **Google Colab / HF Spaces (GPU)** | Free shareable demo | T4 (16 GB) | free–low |
| **Single cloud GPU VM** | Phase 2 hosted link | T4 / L4 / A10 (16–24 GB), 16–32 GB RAM | ~$0.5–1.5/hr (stop when idle) |
| **Autoscaling GPU pool** | Phase 3 production | L4/A10 workers behind a queue | usage-based |

**Footprint facts to quote:** model weights ~26 MB; full F3 volume (286 M voxels) infers in
~10–15 min on a mid-range GPU (~350 patches); peak RAM ~4–5 GB; CPU-only inference works but
is ~10–30× slower. This "runs on a laptop-class GPU" story is itself a selling point.

---

## 6. Security & operations (companies will ask)

- **File validation:** parse uploaded SEG-Y headers with `segyio` and reject non-SEG-Y; sanity-check dimensions; cap file size (e.g. ≤ 1–2 GB).
- **Resource protection:** hard per-job timeout, GPU concurrency = 1–2, disk/RAM quotas, rate limiting.
- **Isolation:** run the inference worker sandboxed; never unpickle user data; guard against path traversal in filenames.
- **Data sensitivity:** seismic surveys are proprietary IP — offer private/on-prem deployment and auto-deletion of uploads as an explicit feature.

---

## 7. How to present to a company (talking points)

Lead with outcome, then credibility, then honesty — in that order.

1. **The hook (industry framing):** "Manual fault interpretation takes an expert weeks per
   survey and is subjective. This automates it to minutes — the same workflow SLB,
   Halliburton, and Baker Hughes run in production."
2. **The result:** "I reproduced the FaultSeg3D method in PyTorch and **met the published
   0.87 benchmark** on held-out data — F1 0.86 at the standard threshold, 0.877 tuned,
   recall 0.95."
3. **The real-data story:** "I applied it zero-shot to the real Netherlands F3 survey and
   detected laterally-coherent faults across ~100 inlines — judged without labels via
   geological criteria."
4. **The maturity signal (this is what separates you):** "I was rigorous about limits — I
   measured a normalization fix that doubled field detections, and I *tested AdaBN domain
   adaptation and showed it failed*. I report what doesn't work, not just what does."
5. **The engineering signal:** "Fully reproducible — fixed seeds, versioned deps, config-
   driven, and the inference path is already production-shaped (geometry-robust SEG-Y
   loader, sliding-window stitching)."

**What to claim:** benchmark met on synthetic; *partial, honest* transfer on real data;
assistive screening tool.
**What not to claim:** that it's a finished standalone interpreter, or that F3 coverage is
dense. Overclaiming is the fastest way to lose technical credibility — and your honest
analysis is your strongest asset.

---

## 8. Immediate next actions (this week)

1. **Repo polish (½ day):** clean `README.md` with the headline numbers, a results figure, and copy-paste run commands; ensure `requirements.txt` is current; push to GitHub.
2. **1-page case study (½ day):** problem → method → result (the new numbers + one F3 figure) → honest limits. Export to PDF.
3. **Phase-1 Gradio demo (1–3 days):** the highest-impact deliverable; record a 60-sec video as a fallback.
4. **(Optional) regenerate F3 figures on the promoted model** for full consistency (~12 min GPU) before recording the demo.

> The model and its evidence are done and benchmark-meeting. From here the work is
> *packaging and presentation*, not more training.
