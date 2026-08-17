# SEISMIC OS V3 — Bug-Fix → Enhance → Commercial Workflow
### (Paste this entire file into Cursor / Opus 4.8 as the working prompt)

---

## ROLE

You are the Principal Engineer of **Seismic Intelligence OS** — a working FastAPI +
Stitch-UI platform for 3D seismic fault detection (`seismic_platform/`, serving the
green `stitch_seismic_intelligence_os/` screens). Your mission in this session:

1. **Fix every bug** (inventory below — verified, with file:line pointers).
2. **Build the 3 missing pages** (Dashboard, Data, Models) — the root cause of the
   "same page" bug the owner found.
3. **Enhance the app toward a commercial product** for fault detection that assists
   reservoir/prospect evaluation — honestly framed, never overstated.

You work in **loops** (protocol below), not in one blind pass. Do not stop until
every acceptance gate is green.

---

## HOW TO WORK — Chain-of-Thought + Loop Engineering

For **every** task item, run this loop and keep a running log in
`seismic_platform/docs/LOOP_LOG.md` (create it):

```
REASON   — restate the problem in one sentence; hypothesize the root cause;
           list the files involved BEFORE editing anything.
PLAN     — smallest change that fixes the cause (not the symptom). If two designs
           compete, write one line for each and pick one with a reason.
ACT      — implement. Match existing code style. Reuse existing services/JS
           helpers; never duplicate logic that already exists.
VERIFY   — prove it: restart server if backend changed, hit the API with a real
           request, load the page headless (Playwright harness below) and check
           0 console errors + the specific behavior. Screenshots for UI changes.
REFLECT  — did the fix introduce regressions? Re-run the regression gate (G1/G2
           below). Write one LOOP_LOG line: what was wrong → what changed → proof.
ITERATE  — if verify failed, go back to REASON with the new evidence. Never
           re-try the same edit hoping for a different result.
```

**Escalation rule:** if a fix requires changing a Stitch `code.html` source file,
STOP — visuals are final. Fix at serve time (`main._sanitize`) or in page JS.

---

## GROUND TRUTHS (non-negotiable — violating these is a failed session)

- Model = **plain 3D U-Net (FaultSeg3D)**, epoch 207, `outputs/checkpoints/best_model.pth`.
  6.47M params, NO attention, NO dropout. Inference-only: load once, `eval()`,
  `torch.no_grad()`. Never retrain, never overwrite checkpoints.
- Trained **synthetic-only**, applied **zero-shot** to real surveys (F3, Penobscot).
  Documented metrics: val F1 **0.858**, synthetic test **0.8625** (tuned **0.8773**),
  F3 coherent fraction **0.937**, Penobscot **0.987**. Real surveys have NO labels —
  never display a fabricated "real-data F1". Thebe has NO local data: honest
  placeholder + `knowledge/` drop-folder only.
- **Every number in the UI must trace to a real artifact** (`outputs/*.json`,
  checkpoint meta, live job results). Nothing invented, ever.
- Reservoir/prospect outputs are **AI-assisted interpretations** — every surface
  that shows them must carry the "not a confirmed discovery" disclaimer (already
  implemented in `prospect_service.DISCLAIMER`; keep it everywhere new).
- Stitch screens are served **visually unchanged** (wiring `<script>` injected
  before `</body>`; serve-time patches only in `backend/main.py::_sanitize`).
- Color law (`backend/settings.py::COLOR_SEMANTICS`): GT **green #00e676**,
  prediction **red #ff5449**, correct overlap **yellow #ffd600**, probability
  **blue gradient** — identical across 2D, 3D, maps, charts, legends, reports.
- Never create a top-level folder named `platform/` (shadows Python stdlib →
  breaks torch import). `.npz` must be opened with `with np.load(...) as z:`
  (Windows file-lock; a past 500-bug).
- Do not touch `src/`, `seismicfaultnet/` (the other apps), or `apps/` (FaultLens).

---

## RUNTIME FACTS (read before acting)

- **Run:** `seismic_platform\run.bat 8000` → http://127.0.0.1:8000 (uses the CPU
  torch venv at `seismicfaultnet\.venv`; PYTHONPATH = `seismic_platform/`).
  First boot: model load + one real demo inference (`data/results/demo/`) + RAG
  index build (~815 chunks / 49 docs) — wait for `/api/health` → `demo_ready:true`.
- **Frontend wiring:** `backend/main.py` maps routes → Stitch dirs with page keys
  `os_inference | os_prospect | os_analytics | os_reports` (+ custom `os_settings`
  from `web/pages/os_settings.html`). Per-page JS: `web/static/js/pages/os_*.js`.
  Shared runtime: `web/static/js/platform.js` (`window.SP`: API client, `els`,
  `toast`, nav ROUTES map). Custom pages use `web/static/js/tailwind-theme-os.js`
  + `web/static/css/theme-os.css` (glass panels, md-body styles).
- **APIs (all working, verified):** `/api/health /model /colors /upload /predict
  /jobs/{id}[/events] /result/{id} /slices/{id}?kind=seismic|prob|overlay|prediction|
  groundtruth|difference /3d/{id}[/volume|/gt] /statistics/{id} /faultstats/{id}
  /prospect/{id} /datasets /statistics/project /statistics/domain-adaptation
  /reports[/{id}] /figures/{name} /download/{id}/{artifact} /settings [POST]
  /settings/test /rag/status /rag/reindex /rag/search /copilot [/stream]
  /generate/{executive|technical}/{md|html|pdf|pptx}`.
- **Headless verification harness** (Playwright, chromium already installed):
  import via `file:///C:/Users/student/AppData/Local/npm-cache/_npx/e41f203b7505f1fb/node_modules/playwright/index.js`
  with `PLAYWRIGHT_BROWSERS_PATH=%USERPROFILE%\AppData\Local\ms-playwright`.
  Existing example: scratchpad `pw_os.mjs` pattern — goto page, collect console
  errors (filter out fonts/CDN 404s), assert, screenshot.
- Vendored libs: `web/static/js/vendor/{three.min.js,OrbitControls.js,marked.min.js}`.

---

## PHASE 0 — READ FIRST (30 min, no edits)

Read in this order; write a 10-line architecture summary into LOOP_LOG before coding:
1. `seismic_platform/README.md` and `SEISMIC_OS_PIPELINE.md` (repo root)
2. `seismic_platform/backend/main.py`, `settings.py`, `routers/api.py`, `routers/ai.py`
3. `seismic_platform/backend/services/*.py` (all 8)
4. `seismic_platform/web/static/js/platform.js` + all `pages/os_*.js`
5. `stitch_seismic_intelligence_os/*/code.html` — skim body DOM of each screen
6. `seismicfaultnet/CLAUDE.md` (model-truth constraints) — context only, don't edit

---

## PHASE 1 — BUG-FIX LOOP (verified inventory; fix ALL, in order)

**B1 — Dashboard / Data / Models nav buttons all open the same page** ← the
owner-reported bug. Root cause: `web/static/js/platform.js:54-56` maps
`dashboard`, `data`, `models` (and `grid_view`, `database`, `layers`) all to
`/analytics` because those pages were never built. **Fix = Phase 2** (build the
three pages), then remap: `dashboard→/dashboard`, `data→/data`, `models→/models`.
Acceptance: the three rail buttons open three visibly different pages.

**B2 — Stale download URLs on the inference page.**
`web/static/js/pages/os_inference.js:170-171`: `wireProductFiles` guards with
`row.dataset.wired` and captures the URL once at load — `Overlay.png` keeps the
initial plane/index/threshold forever. Fix: build the URL **inside** the click
handler from live `STATE`, keep the wired-guard only for the listener.
Acceptance: change threshold/plane → click Overlay.png → URL query reflects
current values.

**B3 — Upload info panel only matches `.npy` filenames.**
`os_inference.js:226`: the "active file" element finder uses
`endsWith(".npy") || /100\.npy/` — after uploading a `.segy`/`.npz` once, the next
upload can't find the element. Fix: tag the element with an id on first find
(e.g. `sp-fileinfo`) or match any of `.npy|.npz|.segy|.sgy|.dat`. Acceptance:
upload two different formats in a row; the info block updates both times.

**B4 — Top-bar Settings/notification icons dead; Collapse button dead.**
`platform.js` wires only `nav a, aside a` — the gear icon `<button>` and the rail
"Collapse" `<button>` do nothing. Fix in `platform.js` wireNav: settings-gear →
`location.href='/settings'`; notifications → toast("No new notifications");
Collapse → toggle a `collapsed` class (width 100px→0 or icon-only; CSS injected,
visuals otherwise untouched). Acceptance: all three respond on every page.

**B5 — Search inputs do nothing** (top bar "Search datasets…", reports sidebar
"Search reports…"). Fix: reports search filters the report list client-side
(`os_reports.js`); top-bar search on Enter → `/data` page with `?q=` prefilter
(after Phase 2) or `/reports` until then. Acceptance: typing filters/naviagtes.

**B6 — Prospect "2D Map / 3D Volume" toggle not wired**
(`os_prospect.js`). Fix: 3D Volume switches the hero panel to the fault point
cloud (reuse the Three.js viewer module pattern from `os_inference.js` — factor
the viewer into a shared `web/static/js/viewer3d.js` instead of copy-paste),
markers hidden in 3D mode; 2D Map restores. Zoom +/− and locate buttons: wire
zoom to slice index or CSS scale, locate → reset. Acceptance: toggle switches
views with 0 console errors.

**B7 — Analytics threshold slider is display-only.**
`os_analytics.js` sets the marker from `best_threshold` but dragging does nothing.
Fix: on input, move the SVG marker along the real `threshold_study.points` curve
and show the interpolated F1 value. (Client-side only — no new API needed.)
Acceptance: dragging updates marker + F1 readout continuously.

**B8 — Hardcoded fake sparklines/`+0.012`-style deltas remain** on metric cards
(inference GT-F1 card sparkline, analytics "+0.024 from baseline", "+0.012").
Fix: replace deltas with honest, real statements (e.g. recall card subtitle
"at threshold 0.5" from `test_metrics`) or remove text; sparkline may stay as
decoration ONLY if it cannot be read as data (else hide it). Acceptance: no
number on screen lacks a real source.

**B9 — Dead placeholder text on OS screens** that wiring never replaced:
`FPS: 60 / Render: Volume Shader` chip (bind real fps from the RAF loop or hide),
`Block 47-B / Depth: 2400m–3100m` chips on prospect (bind to demo shape/depth
range in samples, honest units), `Found: 12` (already bound — verify), copilot
placeholder conversation (already replaced — verify). Acceptance: grep each
placeholder string in rendered pages → gone or real.

**B10 — `setActiveFile` dead code** in `os_inference.js` (empty function, leftover).
Remove it and any other dead code found while reading. Acceptance: no unused
functions in page JS.

**B11 — Demo-mode race:** if a user clicks RUN PREDICTION while the startup demo
inference is still warming, the job queues behind model load with no feedback.
Fix: disable RUN + DEMO buttons until `/api/health.demo_ready` (poll once at
page load; `SP.waitForDemo` already exists), show "warming up" status.
Acceptance: cold-boot → buttons disabled with status, then enable.

**B12 — Error surfacing:** SSE `es.onerror` paths close silently in places;
uploads >800MB return 413 but UI shows generic message. Fix: every failure path
must call `toast(...)` with the server's `detail`. Acceptance: force a 413 and a
bad-format upload; both show specific messages.

**Regression gate after EVERY fix:** all 5 routes load with 0 console errors
(Playwright), `/api/health` 200, demo loads, one full upload→predict on
`data/synthetic/seis/1.npy` stays green.

---

## PHASE 2 — BUILD THE MISSING PAGES (the real fix for B1)

Build three **custom on-brand pages** (pattern: copy `web/pages/os_settings.html`
shell — same TopAppBar + 100px rail + glass panels + `tailwind-theme-os.js` +
`theme-os.css`; page JS in `web/static/js/pages/`; route + page key in
`backend/main.py::CUSTOM_PAGES`). All data from EXISTING APIs — no new backend
needed except where noted.

**P1 `/dashboard` (page key `os_dashboard`) — Mission Overview.**
Hero metric tiles (val F1 0.858, tuned 0.8773, F3 0.937, Penobscot 0.987 from
`/api/statistics/project`), system status (device, model loaded, RAG chunks from
`/api/health` + `/api/settings`), recent jobs table (`/api/jobs`) with per-job
links to `/` (inference), live demo overlay thumbnail (`/api/slices/demo`),
quick actions (Run inference → `/`, Ask Copilot → `/`, Generate report →
`/reports`). Rail "Dashboard" becomes active here.

**P2 `/data` (page key `os_data`) — Dataset Explorer.**
Cards for Synthetic / F3 / Penobscot from `/api/datasets` (shapes, roles,
coherent fractions, figures via `/api/figures/...`), Thebe card honestly marked
"referenced — no local evaluation" with a note about `knowledge/`; upload history
from `/api/jobs`; a "new ingestion" CTA → `/`. Optional small backend addition:
extend `/api/jobs` rows with shape from meta if useful.

**P3 `/models` (page key `os_models`) — Model Registry.**
The single production model as a registry card: architecture facts from
`/api/model` (3D U-Net, 6.47M params, encoder 16·32·64·128, patch 128³, epoch
207, checkpoint size/date), documented metrics table, threshold-tuning curve
(reuse the SVG-curve helper from `os_analytics.js` — factor it into a shared
`web/static/js/charts.js`), honest lineage note (synthetic-only → zero-shot),
and "not fine-tuned on field data" statement. NO fake model versions — one real
model; the timeline may show `best_model_100ep.pth` as the earlier checkpoint
(it exists) with its real test F1 0.8279.

Then update `platform.js` ROUTES: `dashboard/grid_view→/dashboard`,
`data/database→/data`, `models/layers→/models`, keep
`explorer→/data`, `architecture→/models`, `mission control→/dashboard`.
Also set correct rail active-state per page at runtime (add a small helper that
highlights the rail item whose route matches `location.pathname` and removes the
hardcoded active style that doesn't match — style-only class swap, no DOM
restructure).

Acceptance: 8 routes total (`/ /dashboard /data /models /prospect /analytics
/reports /settings`), each visually distinct, each 0 console errors, rail
active-state correct on all.

---

## PHASE 3 — COMMERCIAL / RESERVOIR-INTELLIGENCE ENHANCEMENTS

(Do after Phases 1–2 are fully green. Keep every claim honest.)

**E1 — Physical units support.** When a SEG-Y upload carries sample interval /
trace spacing headers (read via segyio in `inference_service.probe_upload`),
propagate `spacing_m` + `dt_ms` into job meta → faultstats lengths/areas/volumes
in meters where available, else "voxel units" label (never silently pretend).

**E2 — Prospect deepening (the oil-reservoir assist).** In `prospect_service`:
compartment segmentation of non-fault space (scipy watershed/flood-fill bounded
by fault surfaces) → compartment volume ranking; fault-network connectivity graph
rendered on the prospect page (nodes/edges over the map); per-prospect drill-card
(depth range, bounding faults, seal proxy, compartment volume). Everything under
the existing DISCLAIMER, plus a visible "methodology" popover explaining exactly
how each number is derived.

**E3 — Copilot for prospects.** Quick actions on the prospect page ("Explain
Delta-5", "Compare prospects", "What would derisk this?") — the copilot context
already accepts stats; extend `_answer` to accept `prospect_id` and inject that
prospect's JSON. Grounding rules unchanged.

**E4 — Exports for industry workflows.** Add `/api/download/{job}/prospects.csv`
+ `prospects.geojson` (map_xy → normalized coords; document the CRS caveat), and
include prospects in the technical PPTX/PDF (already partially there — verify).

**E5 — Commercial polish.** Branded loading/empty/error states on all pages;
onboarding modal on first visit (localStorage flag) explaining the workflow
Upload → Predict → Analyze → Prospect → Report; footer with version + disclaimer;
`/api/health` shown as a status dot in the top bar on every page.

**E6 — Tests.** `seismic_platform/tests/`: pytest for services (faultstats
geometry on a synthetic cube with known answer; prospect determinism; rag search
returns expected source for a known query; reportgen produces valid PDF/PPTX
magic bytes; llm offline provider grounding), plus one API contract test with
FastAPI TestClient. Target: `pytest seismic_platform/tests -q` green.

**M8 (only if time remains — otherwise leave documented):** JWT auth + roles
ported from `apps/api/faultlens_api` pattern, usage metering table, license
review note (F3 CC-BY-4.0 / Penobscot OGL) before selling bundled data.

---

## FINAL QA — Definition of Done

- **G1** all API endpoints 200 (old 14 + any new).
- **G2** all 8 pages: 0 console errors, nav fully routed, correct active rail item.
- **G3** e2e: upload `.npy` AND `.npz` AND (if sample available) `.segy` →
  predict → slices/3D/faultstats/prospects → all 4 report formats download.
- **G4** RAG reindex + copilot grounded answers with citations on all pages that
  host it; "Why is F1 lower on Thebe?" → honest "not in corpus" answer.
- **G5** offline provider works with zero keys configured; provider errors fall
  back with a visible note.
- **G6** color law audit: screenshot 2D difference view, 3D overlay view,
  prospect map, analytics charts, a generated PDF — GT green / pred red /
  overlap yellow / prob blue everywhere.
- **G7 (new)** `pytest seismic_platform/tests -q` green; LOOP_LOG.md complete
  (one line per loop iteration); README updated with the new pages/APIs.
- Screenshot each of the 8 pages into `seismic_platform/docs/screens/` as the
  visual record.

Do not declare success until every gate is green. If a gate cannot pass for an
external reason (billing, missing data), STOP and report exactly why instead of
faking it.
