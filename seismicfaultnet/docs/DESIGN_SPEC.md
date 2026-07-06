# DESIGN_SPEC.md — SUBSURFACE COMMAND

## Stack (decided)
Streamlit (custom CSS, not default theme) · Plotly (2D/3D) + scikit-image marching_cubes ·
`core/` pure-compute (torch), UI-agnostic + pytest-tested · disk cache (`.npz`) ·
pydantic-validated `config.yaml`. Reuses `src/` (model + SEG-Y loader) unchanged.

## Design tokens
- **Palette:** bg `#0A0E14`, panel `#10161F`, edge `#1C2733`, amber `#F5A623` (energy,
  sparingly), fault-red `#E4572E`, marine-blue `#2E86AB`, text `#E8EDF2` / dim `#8A98A8`.
- **Type:** Space Grotesk (display), Inter (body), JetBrains Mono (readouts), Cairo (Arabic RTL).
- **Signature:** live **wiggle-trace header** — a real amplitude trace from the loaded
  volume rendered as a thin SVG strip on every page (amber glow at detected faults).
- **Motifs:** thin "strata" dividers; survey-annotation metric cards (`IL·XL·T`, mono).
- **Quality floor:** 8px grid, loading states + ETA, empty states, **no raw tracebacks**
  (friendly error card + log to file).

## Page map
1. Mission Overview · 2. Data Explorer · 3. Preprocessing Lab · 4. Fault Detection ·
5. Uncertainty & XAI · 6. 3D Fault Viewer · 7. AI Report (EN/AR) · 8. Export & Settings.

## Data flow
```
volume (.npy/.segy)
  → core.volume_io (mmap load, stats, ROI)
  → core.inference (sliding 128³ + Gaussian blend + OOM batch-ladder + AMP)  →  prob
  → core.uncertainty (TTA: mean/std/entropy)     →  cache (.npz)
  → core.xai (Grad-CAM/occlusion/saliency, 1 patch)
  → core.postprocess (threshold→morph→components→marching_cubes→stats JSON)
  → core.report_llm (EN/AR; offline|Claude|Ollama) → core.pdf (Arabic PDF)
  → app/ renders (Plotly), never blocks
```

## VRAM strategy
Fixed 128³ input (model constraint) → mitigate OOM by **batch 4→2→1 → CPU**; AMP float16;
`empty_cache()` between batches; peak reported via `torch.cuda.max_memory_allocated()`.

## Wireframe (representative — Fault Detection)
```
┌ wiggle header ───────────────────────────────────────────────┐
│ [ROI: ☑ full volume]                       [▶ Run] [⟳ Cache] │
│ Runtime · Device/rung · VRAM peak · Max prob   (metric cards) │
│ ── strata ──                                                  │
│ threshold |==●====|  opacity |===●=|  view [Inline ▾]         │
│ ┌────────────── seismic + red fault overlay ──────────────┐  │
│ └──────────────────────────────────────────────────────────┘ │
└──────────────────────────────────────────────────────────────┘
```
