# SEISMIC INTELLIGENCE OS — Implementation Pipeline (v2)

> Hand-off plan authored 2026-07-14 (planning session). Implementation target:
> evolve the **verified** `seismic_platform/` app so the new
> `stitch_seismic_intelligence_os/` export becomes the primary UI, and add the
> Copilot/RAG/Prospect/Analytics/Report-generation feature set.
> **Nothing in `src/`, `seismicfaultnet/core/`, or `outputs/checkpoints/` changes.**

---

## 0. Ground rules (carry-over, non-negotiable)

- Model = plain **3D U-Net (FaultSeg3D)**, epoch 207, `outputs/checkpoints/best_model.pth`.
  Load once, `eval()`, `torch.no_grad()`. No attention, no dropout — never claim otherwise.
- Trained synthetic-only → **zero-shot** on F3/Penobscot. "Domain adaptation" = input
  normalization matching, not fine-tuning.
- Every number shown in the UI must trace to a real artifact (`outputs/*.json`,
  checkpoint meta, live inference results). No invented metrics.
- The Stitch export is FINAL UI. Serve `code.html` untouched; inject only a wiring
  `<script>` before `</body>` (same proven mechanism as v1). Known Stitch authoring
  bugs get patched in `main._sanitize()`, never in the source files.
- **Folder-name trap:** never create a top-level `platform/` (shadows Python stdlib).

## 1. Architecture — evolve `seismic_platform/` in place

```
seismic_platform/
  backend/
    main.py            + routes for the 4 OS screens (os shell = primary UI)
    settings.py        + COLOR_SEMANTICS, knowledge paths, providers registry
    db.py              + settings table (provider, keys), chat_history, prospects
    imaging.py         ~ REWORK palettes → GT green / pred red / overlap yellow /
                         probability blue-gradient (see §5)
    routers/
      api.py           (existing, kept)
      copilot.py       NEW  /api/copilot/*  (chat, SSE stream)
      rag.py           NEW  /api/rag/*      (index, search, status)
      prospect.py      NEW  /api/prospect/* (analysis per job)
      faultstats.py    NEW  /api/faultstats/{job}  (geometry metrics)
      analytics.py     NEW  /api/analytics/*  (dashboards data)
      reportgen.py     NEW  /api/generate/{fmt}  (md/html/pdf/pptx)
      settings.py      NEW  /api/settings   (provider select, key store)
    services/
      llm_service.py       NEW  provider adapters: openai | anthropic | gemini | offline
      rag_service.py       NEW  corpus scan → chunk → index → retrieve (see §3)
      prospect_service.py  NEW  fault-network geometry → prospect objects (see §6)
      faultstats_service.py NEW connected components, strike/dip, lengths (see §4)
      reportgen_service.py NEW  md/html/pdf(reportlab)/pptx(python-pptx)
  web/static/js/pages/  NEW page scripts: os_inference.js, os_prospect.js,
                        os_analytics.js, os_reports.js, os_settings.js (custom page)
  data/                 + rag_index/  chat.db rows  prospects cache
```

Routes: `/` → OS Live Inference (primary), `/prospect`, `/analytics`, `/reports`,
`/settings` (custom on-brand page — the export has a Settings nav item but no screen).
V1 cyan screens: dropped from nav (git history keeps them) unless owner says keep.

## 2. LLM integration (`llm_service.py`)

- Providers: **OpenAI** (`/v1/chat/completions`), **Anthropic** (`/v1/messages`),
  **Gemini** (`generateContent`) — all via plain `httpx/urllib`, no heavy SDKs —
  plus **Offline template** provider (deterministic, zero-key) so demos never fail.
- Selected provider + model name + API key configured in Settings UI → stored in
  SQLite `settings` table in `seismic_platform/data/` (gitignored). Keys never leave
  the server; frontend only ever sees `configured: true/false`.
- One system prompt, assembled per request: model-truth block (§0) + retrieved RAG
  chunks + current job stats JSON (when the chat is opened from a prediction).
- Streaming to the Copilot panel via SSE (same pattern as job events).
- Copilot persona tasks (explain prediction / domain gap / audience-specific
  explanations / compare datasets / summarize report) = prompt templates exposed as
  quick-action chips; slide/report generation calls §7 with LLM-drafted content.

## 3. RAG (`rag_service.py`)

- **Corpus:** repo root `*.md` reports, `seismicfaultnet/docs/*.md`, `outputs/*.json`,
  `outputs/verification/*.json`, `outputs/*.csv` (rendered to text tables),
  `model/model3.json` (architecture), plus a `knowledge/` drop-folder for anything
  the owner adds later (e.g., Thebe documents). PDFs in repo: extract text via
  `pypdf` if any exist at index time.
- **Chunking:** markdown-aware (split on headings, ~800-token windows, 100 overlap),
  each chunk tagged {source file, heading path}.
- **Retrieval (decision D1):** default = **hybrid local**: TF-IDF cosine
  (scikit-learn, already installed) + BM25-style keyword boost → top-k 8. When a
  provider key exists, optionally upgrade to provider embeddings
  (OpenAI `text-embedding-3-small` / Gemini `text-embedding-004`) cached to
  `data/rag_index/`. Corpus is ~40 docs — local retrieval is adequate and offline.
- **Grounding contract:** the copilot answers ONLY from retrieved chunks; every
  answer carries source citations (file + heading). If retrieval returns nothing
  relevant (e.g., Thebe — see D2), the copilot must say the corpus lacks it.
- `/api/rag/reindex` endpoint + reindex button in Settings; index built at startup
  if missing (background thread, non-blocking, same as demo warmup).

## 4. Fault statistics (`faultstats_service.py`) — all real geometry

From `mask.npy`/`prob.npy` per job (scipy + skimage, already installed):
- Connected components (26-conn), per-component: voxel count (**volume**),
  marching-cubes surface (**area**), PCA extents (**length** = major axis).
- **Orientation / strike / dip:** per-component PCA → normal vector → strike =
  atan2 in horizontal plane, dip = angle from vertical. Report as estimates with
  the axis convention documented.
- **Continuity:** largest-component fraction + coherent fraction (reuse the
  documented definition: components ≥ 50 voxels).
- Histograms: probability (all voxels) + confidence (fault voxels), 50 bins,
  computed server-side, drawn client-side.
- Exposed at `/api/faultstats/{job}`; rendered in Analytics "Geological Feature
  Extraction" panel and included in generated reports.

## 5. Color semantics — single source of truth

`settings.COLOR_SEMANTICS = { gt:"#00e676", pred:"#ff5449", overlap:"#ffd600",
prob_low:"#0b2545", prob_high:"#2196f3" }` (exact hexes tunable to design system).
- `imaging.py` rework: overlay kinds → `gt`, `pred`, `confusion` (GT∩pred yellow,
  GT-only green, pred-only red), `prob` (blue gradient). Confusion mode ONLY when
  ground truth exists (synthetic demo/test vols); real surveys get pred+prob only —
  never synthesize fake GT.
- Same constants exported at `/api/settings/colors` → JS charts, Three.js viewer
  (GT cloud green, pred cloud red, overlap yellow), report/PPTX templates, legends.
- v1 cyan overlay palette is retired everywhere.

## 6. Prospect Intelligence (`prospect_service.py`) — honest derivation

Inputs: prob/mask volume + fault components (§4). Pipeline:
1. Fault network graph: components = nodes; adjacency when surfaces come within
   N voxels → **connectivity / hypothesized migration pathways** (graph paths).
2. **Compartments:** watershed/flood-fill of non-fault space bounded by fault
   surfaces → reservoir compartment candidates, volumes in voxels (+ physical
   units only if the upload provides spacing metadata; otherwise voxel units).
3. **Trap candidates:** compartments bounded above/laterally by high-confidence
   faults (mean prob of bounding surfaces ≥ threshold) → ranked by a transparent
   score = f(bounding confidence, closure, compartment size). Score formula shown
   in the UI tooltip.
4. **Fault sealing likelihood:** proxy = bounding-fault mean confidence ×
   continuity; labeled clearly as a proxy, not SGR/physics.
Every card carries a fixed badge: **“AI-assisted interpretation — not a confirmed
discovery. Validate with domain experts and well data.”** Names (Delta-7 style)
generated deterministically per component. "Rerun Analysis" = recompute at current
threshold. Results cached per (job, threshold) in SQLite.

## 7. Report generation (`reportgen_service.py`)

- Formats: **Markdown** (native) → **HTML** (styled template, on-brand) →
  **PDF** (reportlab, extend existing `report_pdf.py`) → **PPTX** (`python-pptx`,
  new dep) with title/metrics/figures/prospects slides.
- Two documents: **Executive Summary** (1–2 pages, manager language) and
  **Technical Report** (full stats/figures/method). Content = real stats + real
  figures; narrative paragraphs drafted by the LLM when configured, otherwise
  offline template text. Figures embedded from `outputs/figures/` + job overlays.
- Endpoint `/api/generate/{doc}/{fmt}?job=...`; Reports page gains "Generate" tab
  alongside the existing viewer of the defense report set.

## 8. Analytics dashboards (`analytics.py`)

Real sources only: `threshold_tuning.json` (sensitivity curve — the screen's
"Threshold Sensitivity" panel), training curves figure, `penobscot_eval.json`,
`adabn_comparison.json`, `input_type_comparison.json`, per-volume CSV, live job
history from SQLite. Dataset tabs: Training/Validation, F3, Penobscot, Domain
Adaptation. (Thebe tab per decision D2.)

## 9. Deployment & QA gates

- Update Dockerfile (adds `python-pptx`, `pypdf`, `httpx`; still CPU torch);
  HF Spaces frontmatter unchanged (port 7860); Render/Azure notes in README.
  Secrets via env vars `OPENAI_API_KEY`/`ANTHROPIC_API_KEY`/`GEMINI_API_KEY`
  override DB-stored keys in hosted deployments.
- QA gates (each phase, same tooling as v1 — Playwright chromium already cached):
  G1 backend compiles + boots + 18 v1 endpoints still 200 (no regression);
  G2 all OS pages 0 JS console errors, nav routed;
  G3 e2e: upload→predict→stats→prospects→report generation (all 4 formats);
  G4 RAG: reindex, query returns cited chunks; copilot offline provider answers;
  G5 provider adapters: mocked-key unit tests + graceful "no key" UX;
  G6 color semantics identical across 2D/3D/charts/PDF/PPTX (visual screenshot pass).

## 10. Phase order (each ends verified)

- **M0** Serve 4 OS screens + settings page, shell nav wired, shader bg working.
- **M1** Re-point inference page to existing APIs (upload/predict/SSE/downloads)
  + color-semantics rework of imaging/3D.
- **M2** faultstats service + Analytics page live.
- **M3** RAG index + Settings (provider/key) + llm_service with offline provider.
- **M4** Copilot panel streaming, quick actions, citations.
- **M5** Prospect Intelligence service + page.
- **M6** Report generation (md/html/pdf/pptx) + Reports page generate tab.
- **M7** Deployment artifacts + full QA sweep + README/memory updates.

## LOCKED decisions (owner-approved 2026-07-14)

- **D1 RAG retrieval → Hybrid.** TF-IDF/BM25 local retrieval is the default
  (offline, zero heavy deps); provider embeddings (OpenAI `text-embedding-3-small`
  / Gemini `text-embedding-004`) auto-upgrade when a key is configured, cached in
  `data/rag_index/`. Copilot must remain functional with no key (offline provider).
- **D2 Thebe → Honest placeholder + `knowledge/` drop-folder.** UI shows Thebe as
  "referenced — no local evaluation"; copilot states the corpus lacks Thebe
  evidence. Any files the owner adds to `knowledge/` are indexed on reindex and
  become first-class copilot sources. **Never fabricate Thebe metrics.**
- **D3 V1 screens → Replaced.** The OS screens + custom Settings page become the
  only UI. V1 cyan pages are removed from routing/nav (git history preserves them).
  All v1 backend APIs stay — regression gate G1 keeps them at 200.
- **D4 Commercial scope → Features now, auth later.** This build ships the full
  feature platform. **M8 (follow-up milestone, not this build):** JWT auth + RBAC
  ported from FaultLens `apps/api`, usage metering per API key/user, and a data
  licensing review (F3 CC-BY-4.0, Penobscot OGL, FaultSeg3D synthetic) before any
  commercial distribution that bundles survey data.

## Hand-off note for the implementation session

Read this file + memory `seismic-platform.md` first. The v1 app is verified and
running (`seismic_platform/run.bat`); build on it, do not rebuild it. Work the
phases M0→M7 in order, running the QA gates at each phase. The four Stitch OS
screens live in `stitch_seismic_intelligence_os/` (serve untouched, inject wiring
script only; `shader/code.html` + `three.js/code.html` are reusable snippets, not
pages). New Python deps to add to the venv + requirements + Dockerfile:
`python-pptx`, `pypdf`, `httpx` (keep torch install separate as before).
