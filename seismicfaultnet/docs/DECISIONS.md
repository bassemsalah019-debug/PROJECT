# DECISIONS.md — flagship UI/UX transformation

- **Target app = the Streamlit dashboard** (`seismicfaultnet/app/`). It's the current focus,
  it has the Arabic content the bilingual rule targets, and it's what was just deployed.
- **Stay in Streamlit** (Rule 9) — no migration to React/Next. The FaultLens Next.js app under
  `apps/` is a separate product and is out of scope for this pass.
- **Dark is primary, light is a first-class companion.** Light theme is a warm "paper log /
  core sample" palette (not clinical white) so it still reads as a geoscience instrument.
- **Theme switching is CSS-token based**, regenerated per rerun from a session-state toggle
  (Streamlit has no runtime class hook on `<body>`), and Plotly charts read the active mode to
  pick template + backgrounds. One source of truth for tokens in `app/theme.py`.
- **Plotly seismic panels keep a dark canvas even in light mode?** No — they follow the theme
  (light canvas in light mode) for coherence, but the **seismic amplitude** colormap stays
  gray and the **fault overlay** stays fault-red in both, because those are domain conventions.
- **RTL scope:** full RTL for the Arabic report block + Arabic-capable font; a global UI-mirror
  toggle for all chrome is *not* done this pass (Streamlit's layout primitives don't mirror
  cleanly and it risks regressions) — documented as future work rather than half-built.
- **Loops are code-review + runtime based, not browser-screenshot based** (no browser
  automation here). Scores in `LOOP_LOG.md` are an honest internal critic, not inflated; the
  convergence claim is scoped to what code review + a live health check can verify.
- **No feature removed.** Every existing capability is preserved and re-verified.
- **Branch:** `redesign/flagship-v2`; conventional commits per slice.
