# AUDIT_UIUX.md — SeismicFaultNet UI/UX audit (flagship transformation)

> Companion to `docs/AUDIT.md` (which audits the *model/engine*). This one audits the
> *interface*. Target app: the Streamlit dashboard under `seismicfaultnet/app/`.

## App purpose & users
A defense-grade dashboard that runs a 3D U-Net over seismic volumes and shows faults,
uncertainty, XAI, 3D surfaces, and a bilingual (EN/AR) report. Users: a graduation
committee + geoscience-literate reviewers, watched live on a projector.

## Tech stack (UI)
Streamlit (custom CSS injected via `st.markdown`) · Plotly (2D/3D viewers) · a hand-rolled
design system in `app/theme.py` (tokens + card/chip/strata/wiggle helpers) and reusable
Plotly builders in `app/components.py`. No React/Tailwind — **stay in Streamlit** (Rule 9).

## Screen map (8 pages, `app/pages/p1..p8`)
1. Mission Overview · 2. Data Explorer · 3. Preprocessing Lab · 4. Fault Detection ·
5. Uncertainty & XAI · 6. 3D Fault Viewer · 7. AI Report (EN/AR) · 8. Export & Settings.
Shell: `app/main.py` (sidebar radio nav + persistent wiggle-trace header + error boundary).

## Component inventory
- `theme.card/strata/chip`, `header_html/wiggle_svg` (signature), CSS tokens.
- `components.metric_row/vram_meter/empty_state/error_card/slice_view/heatmap_view/cube_3d/surface_3d`.
- Condition: ✅ functional and reasonably consistent, but **dark-only**, single-weight type
  scale, ad-hoc paddings in a few `st.markdown` blocks, Plotly bg colors hardcoded.

## Feature inventory (condition)
- Load volume, 3 synced viewers, 3D preview ✅ · Preprocessing steps + histograms ✅ ·
  Detection + progress + VRAM + OOM ladder ✅ · TTA uncertainty + XAI ✅ · marching-cubes 3D ✅ ·
  EN/AR report + Arabic PDF ✅ · exports + cache manager ✅. **Zero broken features** — this is a
  polish/elevation job, not a rescue.

## UX / visual problems (numbered)
1. **No light mode** — dark-only; the rubric + many projectors want a light option.
2. **Typography is flat** — one display weight, limited scale; not yet "distinctive".
3. **Ad-hoc spacing** in inline HTML (`height:10px`, `margin-top:28px`) — not on a strict scale.
4. **Plotly charts hardcode dark bg** — won't follow a theme; colorbars/titles low-contrast.
5. **States are uneven** — good empty states on some pages, none on Preprocessing/Overview; no
   skeletons; run buttons lack a clear disabled/loading affordance beyond Streamlit default.
6. **Buttons/cards lack motion** — no hover/transition; feels static.
7. **Sidebar nav is a bare radio** — no active-state polish, no visual grouping.
8. **Header wiggle** (the signature) is good but static — no subtle life; sits flat on every page.
9. **RTL** only inside the report text area — no app-level Arabic affordance.
10. **Accessibility** — Streamlit gives focus rings, but custom `st.markdown` cards aren't
    semantic; color-only status (chips) without text redundancy in a couple of spots.

## Technical debt blocking a great UI
- `theme.CSS` is a single static string (can't switch themes).
- Color constants duplicated between `theme.py` and `components.py` / `core/pdf.py`.
- Per-page inline HTML with magic px values.

## Verdict
Solid, functional foundation with a real identity ("Subsurface Command"). The transformation
is: **dual-theme token system, a richer type scale, strict spacing, theme-aware charts,
consistent states, and disciplined motion** — elevating it from "good student dashboard" to
"flagship instrument", with zero feature regressions.
