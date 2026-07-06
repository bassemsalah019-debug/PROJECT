# PROGRESS.md — running log

- **P0 Audit** — verified RTX 2000 Ada 16 GB, Win11, py3.11, no torch env. Confirmed the
  trained model is a **plain U-Net (no dropout/attention)** via `model3.json` +
  `src/inference.py:260`. Wrote AUDIT.md / ROOT_CAUSE.md.
- **P1 Demolition** — `git` snapshot committed; archived Gradio demo →
  `_archive/legacy_app/gradio_demo`; created `seismicfaultnet/` skeleton + config.yaml + CLAUDE.md.
- **P2 Design** — DESIGN_SPEC.md ("Subsurface Command" tokens, page map, data flow, VRAM strategy).
- **P3 Core** — built volume_io / inference (VRAM-safe + **batch OOM ladder**, AMP) /
  uncertainty (TTA) / xai (Grad-CAM+occlusion+saliency) / postprocess (marching_cubes+stats) /
  cache / report_llm / pdf. Tests: **7 passed**. Found→fixed: the U-Net requires fixed 128³
  input, so the OOM ladder was redesigned to shrink **batch size** (not patch) — proven by a test.
- **P4 App** — 8 Streamlit pages + custom CSS + live wiggle header. All 11 modules import OK.
- **P5 Report** — bilingual EN/AR (offline template + Claude/Ollama providers) + Arabic PDF.
- **P6 Verify** — clean venv install; `smoke_e2e` on the **real checkpoint** ALL GREEN
  (inference 0.78s, TTA, 3 components, EN 1623 / AR 1243 chars, PDF 48 KB); `streamlit`
  health `ok`, serving at http://localhost:8501.
- **P7 Handover** — README (EN/AR), PRESENTATION_GUIDE, FINAL_REPORT, master_checklist; git tag.
