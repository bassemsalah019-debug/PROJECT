# CLAUDE.md — SeismicFaultNet (persistent project memory)

> Re-read this + `PROGRESS.md` first if a session restarts.

## Mission
Rebuild a presentation-grade Streamlit dashboard ("Subsurface Command") for 3D seismic
fault detection: cube exploration, preprocessing comparison, fault overlay, an
**Uncertainty & XAI studio**, interactive 3D fault surfaces, and a **bilingual (EN/AR)
LLM report**. Inference-only. Must run on the user's local RTX 2000 Ada for a live defense.

## Hardware / env (verified Phase 0)
- GPU: **NVIDIA RTX 2000 Ada, 16 GB VRAM**, driver 581.15. OS: Windows 11. Python 3.11.15.
- **torch is not installed system-wide** — a dedicated venv is created for the app.

## CRITICAL architecture truth (verified — do not contradict)
The trained model is a **plain 3D U-Net (FaultSeg3D)** — **NO dropout, NO attention gates**
(evidence: `model/model3.json` layers; `src/inference.py:260` "this model has no dropout").
Therefore literal **MC Dropout** and **attention-map XAI are impossible**. Approved honest
substitutes (labeled truthfully everywhere):
- **Uncertainty → Test-Time Augmentation** (flip/rot/noise → mean/std/entropy), optional
  Keras snapshot ensemble (fseg-60/65/70).
- **XAI → Grad-CAM + occlusion + gradient saliency** ("where the model looked").

Model was trained on **synthetic FaultSeg3D** (200 vols) and applied **zero-shot to F3** —
NOT "trained on F3". Real headline metric: **synthetic test F1 0.877**.

## Stack
Streamlit (custom CSS, not default theme) · Plotly + scikit-image marching_cubes ·
core/ = pure compute (torch), UI-agnostic & testable · disk cache in `cache/` ·
config in `config.yaml` (pydantic-validated). Reuses `src/` (model + inference) unchanged.

## Chosen defaults
patch 128³, overlap 32, gaussian blend, AMP on CUDA, OOM ladder 128→96→64→CPU,
TTA 8 passes, report provider = offline template (never fails live).

## Decisions log
- Archived the Gradio demo → `_archive/legacy_app/gradio_demo` (recoverable). Kept FaultLens `apps/`.
- Uncertainty/XAI = honest substitutes (user-approved).

## Phase status
- P0 audit ✅ · P1 skeleton ✅ · P2 design · P3 core · P4 app · P5 report · P6 integrate · P7 handover
