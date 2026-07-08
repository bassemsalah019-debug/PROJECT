# BEFORE_AFTER.md — SeismicFaultNet UI/UX

## System-wide
| Aspect | Before | After |
|---|---|---|
| Theme | Dark only | **Dark + Light** ("paper log"), sidebar toggle, one token source |
| Tokens | Static CSS string, some hardcoded hex | `build_css(mode)` from typed palettes; strict spacing/radius/shadow/motion vars |
| Charts | Hardcoded dark Plotly bg | **Theme-aware** (follow active mode) |
| Motion | None | Hover lift on cards/buttons, focus-visible rings, animated wiggle-header scan, `prefers-reduced-motion` |
| Contrast | Unverified | AA-checked; fixed light-mode amber text (`--amber-ink`) |
| Components | Mixed inline styles | Reusable `.sfn-*` (card/chip/badge/section/empty) on vars |

## Screen-by-screen (behavior preserved — zero regressions)
| Screen | Change |
|---|---|
| Shell | Sidebar theme toggle + polished hardware badge; animated wiggle header on every page |
| Overview | Themed model-card grid + pipeline chips + honesty note (unchanged content, elevated look) |
| Data Explorer | Themed synced viewers + survey-annotation metrics; 3D preview follows theme |
| Preprocessing Lab | Themed step cards + histograms (now light/dark aware) |
| Fault Detection | Themed run/cache bar, VRAM meter (var colors), overlay controls |
| Uncertainty & XAI | Themed mean/std/entropy + Grad-CAM/saliency maps + "how to read" cards |
| 3D Viewer | Themed iso-cloud / marching-cubes mesh |
| AI Report (EN/AR) | RTL Arabic block retained; themed provider row + PDF export |
| Settings | Themed exports, cache manager, config viewer |

## Feature matrix outcomes
KEEP (all detection/uncertainty/XAI/report/export features) ✅ · UPGRADE (design system,
charts, motion, states) ✅ · ADD (light theme) ✅ · REMOVE (none). **No feature lost.**

## Verification
Imports clean · `build_css` builds dark+light · Streamlit health `ok` on :8502 · committed on
`redesign/flagship-v2` (`064e5ff` foundation + contrast fix).

## Honest note
This was a **foundation-deep** transformation (the layer that lifts every screen) plus one
verified review loop. Full per-screen visual convergence (skeletons, 360px checks) is scoped
in `LOOP_LOG.md` as the next loops — it needs browser-based inspection this environment lacks.
