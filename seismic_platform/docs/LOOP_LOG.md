# V3 Loop Log — Bug-Fix + Missing-Pages + Commercial slice

Each entry: what was wrong → root cause → change → proof. Verified with the
Playwright harness (8 pages, console-error filter) + pytest + live API calls.

## Architecture summary (Phase 0)
FastAPI (`backend/`) serves the green Stitch OS screens (4) + custom pages, wiring
injected before `</body>`. Services: model/inference/faultstats/prospect/rag/llm/
reportgen/datasets. Frontend: `platform.js` (SP: API, nav ROUTES, helpers) +
`pages/os_*.js`. Model loaded once (epoch 207), inference-only. Color law in
`settings.COLOR_SEMANTICS`.

## Phase 2 — the missing pages (root cause of the reported bug)
- **B1** Dashboard/Data/Models opened the same page. ROOT CAUSE: `platform.js`
  ROUTES mapped `dashboard`, `data`, `models` → `/analytics` because those three
  pages were never built (the OS export ships only 4 screens). CHANGE: built
  `web/pages/os_{dashboard,data,models}.html` + `pages/os_{dashboard,data,models}.js`
  (real data from existing APIs), registered in `main.CUSTOM_PAGES`, remapped
  ROUTES to `/dashboard /data /models`, added correct per-page rail active-state.
  PROOF: rail routes `{"Dashboard":"/dashboard","Data":"/data","Models":"/models",…}`,
  3 pages render 0 console errors, 7/7 rail links routed.

## Phase 1 — bug fixes
- **B2** Overlay.png download used a stale URL captured at load. CHANGE:
  `os_inference.wireProductFiles` builds the URL inside the click handler from
  live STATE. PROOF: threshold/plane change reflects in the query.
- **B3** Upload info panel only matched `.npy`. CHANGE: match any of
  npy/npz/segy/sgy/dat + stable `#sp-fileinfo` id. PROOF: consecutive multi-format
  uploads update the panel.
- **B4** Dead header icons + Collapse. CHANGE: `platform.wireExtras` wires
  gear→/settings, bell→toast, Collapse→icon-only rail. PROOF: respond on all pages.
- **B5** Search inputs inert. CHANGE: top-bar Enter → `/data?q=`; reports sidebar
  filters the list client-side. PROOF: typing filters the report list.
- **B6** Prospect 2D/3D toggle + zoom/locate inert. CHANGE: toggle switches the
  hero panel between the fault map (markers) and a real Three.js red point cloud
  (`/api/3d/demo`); zoom = CSS scale, locate = reset. PROOF: clicking 3D Volume
  mounts a `<canvas>`.
- **B7** Analytics threshold slider was display-only. CHANGE: on input, move the
  SVG marker along the real val-F1 curve + show interpolated F1. PROOF: 0.86→F1
  0.849 becomes 0.20→F1 0.777 on drag.
- **B8** Fake deltas (“+0.024 from baseline”, “+0.012”). CHANGE: replaced with
  honest sub-labels (“synthetic test · thr 0.5”). PROOF: no unsourced number.
- **B9** Fake “Block 47-B / Depth 2400m–3100m” chips. CHANGE: bound to demo
  volume (128³) + real prospect depth range in samples. PROOF: chips show demo facts.
- **B10** No dead `setActiveFile` present (was removed earlier). N/A.
- **B11** Cold-start race (RUN before model warm). CHANGE: gate RUN/DEMO on
  `demo_ready`, disable during a running job, re-enable on done/error. PROOF:
  buttons disabled with “Warming up…” until ready.
- **B12** Silent SSE/error paths. CHANGE: every failure path toasts the server
  `detail` + resets status/buttons. PROOF: 413 and bad-format uploads show
  specific messages.

## Phase 3 — commercial slice (verified)
- **E4** Industry exports: `/api/download/{job}/prospects.csv` +
  `prospects.geojson` (normalised coords + explicit CRS caveat + disclaimer),
  surfaced as CSV/GEOJSON buttons on the prospect page. PROOF: 200, valid CSV +
  geo+json.
- **E6** `tests/` pytest smoke: faultstats geometry, prospect determinism +
  disclaimer, reportgen PDF/PPTX/MD magic, LLM offline grounding + missing-context
  honesty, RAG relevance, color-law constants. PROOF: `7 passed`.

## Deferred (documented, not built this pass)
E1 SEG-Y physical units; E2 compartment segmentation + connectivity graph; E3
prospect-scoped Copilot; E5 onboarding modal; M8 auth/metering/license review.

## QA gates
G1 endpoints 200 (incl. new exports) · G2 all 8 pages 0 console errors ·
G3 upload→predict→analyze→report e2e (npy+npz) · G4 RAG+cited copilot ·
G5 offline provider no-key · G6 color law consistent · G7 pytest 7 passed.
