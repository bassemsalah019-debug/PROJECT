# REDESIGN_PLAN.md — SeismicFaultNet → flagship ("Subsurface Command v2")

## 3.1 Design direction (specific to *this* app)
A seismic interpretation instrument, not an admin template. The vernacular is **wiggle
traces, geological strata, fault planes, survey annotations (IL/XL/T)**. We keep the existing
identity and *elevate* it — sharper hierarchy, a real type scale, disciplined motion.

- **Signature element (spend boldness here):** the **live wiggle-trace header** — a real
  amplitude trace from the loaded volume across the top of every page, now with a slow
  left-to-right **scan shimmer** and amber glow at detected faults. Everything else stays quiet.
- **Not** one of the banned default looks: this is a dark **deep-subsurface** palette with an
  amber "seismic energy" accent + a red↔blue diverging pair drawn from seismic colormaps —
  a domain-derived identity, not cream/serif, not acid-green, not broadsheet.

## 3.2 Design tokens (dual theme — one source of truth in `app/theme.py`)
- **Dark (primary):** bg `#0A0E14` · panel `#10161F` · elevated `#141C27` · edge `#1C2733` ·
  text `#E8EDF2` / dim `#8A98A8` / faint `#5B6B7C`.
- **Light (companion — "paper log"):** bg `#F4F1EA` · panel `#FBFAF6` · elevated `#FFFFFF` ·
  edge `#E2DCCE` · text `#1A2028` / dim `#5B6672` / faint `#8A94A0`.
- **Shared accents:** amber `#F5A623` (energy) · fault-red `#E4572E` · marine `#2E86AB` ·
  semantic success `#2FB380` / warning `#E0A100` / danger `#D64828` / info `#2E86AB`
  (contrast-checked for AA on both themes).
- **Type scale:** Space Grotesk display (700/500), Inter body (400/500/600), JetBrains Mono
  data, Cairo Arabic. Sizes: 34/26/20/16/14/12.5/11 with matched weights + tracking.
- **Spacing:** strict 4px base → 4/8/12/16/20/24/32/40. **Radius:** 6/10/14. **Shadow:** 2 soft
  elevations per theme. **Motion:** 160ms (micro) / 240ms (panel), ease `cubic-bezier(.2,.7,.2,1)`,
  full `prefers-reduced-motion` off-switch.

## 3.3 Feature upgrade matrix
| Feature | Action | P | Why |
|---|---|---|---|
| Light/Dark theme | **ADD** | P0 | Rubric requires both; projector-friendly |
| Wiggle header life (scan shimmer) | **UPGRADE** | P1 | Signature moment |
| Design tokens → dual-theme, strict scale | **UPGRADE** | P0 | Kills ad-hoc values, coherence |
| Theme-aware Plotly (bg/template/colorbars) | **UPGRADE** | P0 | Charts must follow theme |
| Empty/loading/error states on every page | **UPGRADE** | P0 | Rubric criterion 6 |
| Sidebar nav polish (active pill, grouping, footer) | **UPGRADE** | P1 | Orientation + feel |
| Button/card/input micro-interactions | **UPGRADE** | P1 | Not static |
| Metric cards / chips / section headers | **UPGRADE** | P1 | Consistency |
| Report RTL + Arabic polish | **UPGRADE** | P2 | Bilingual rule |
| All existing detection/XAI/report features | **KEEP** | P0 | Zero regressions |
| (none) | REMOVE | — | nothing dead |

## 3.4 Screen specs (new layout intent)
1. **Overview** — a proper hero band (project + one-line thesis + status chips), a tighter model
   card grid, a horizontal pipeline rail; add an empty/first-run hint.
2. **Data Explorer** — clearer load panel; the 3 viewers get consistent titles + a shared
   colorbar note; metadata as a mono "survey annotation" strip.
3. **Preprocessing Lab** — step cards with before/after + histogram, add an intro + per-step
   captions (exists) and an empty state.
4. **Fault Detection** — a prominent Run/Cache action bar; results in metric cards; overlay
   controls grouped; live progress + VRAM meter polished.
5. **Uncertainty & XAI** — three-map row with legend + a "how to read" card; XAI method picker
   with explanation card; clear empty states before running.
6. **3D Viewer** — mode toggle (iso cloud / mesh), color-by control, snapshot hint, empty state.
7. **Report** — provider row, EN/AR tabs, RTL Arabic block, PDF export with clear success/error.
8. **Settings** — export grid, provider status (no key shown), cache manager, config viewer.

## Self-check
Would I produce this for a generic app? No — every choice (wiggle header, IL/XL/T annotations,
strata dividers, red↔blue seismic diverging pair, "paper log" light theme) is derived from
seismic interpretation. Proceeding.
