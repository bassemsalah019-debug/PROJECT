# FINAL_REPORT.md — SeismicFaultNet handover

## What was archived (and why)
The Gradio demo → `_archive/legacy_app/gradio_demo/` (recoverable `git mv`). It works and
is a valid fallback; archived only to make SeismicFaultNet the single defense dashboard.
The separate FaultLens `apps/` app was **left in place**. See `_archive/.../LEGACY_NOTES.md`.

## What was built
A Streamlit "Subsurface Command" dashboard over a clean, tested `core/` engine that
reuses the project's trained 3D U-Net unchanged.

- **core/** (pytest-covered): `config`, `model_loader`, `volume_io`, `inference`
  (VRAM-safe sliding window + **batch-size OOM ladder** + AMP), `uncertainty` (TTA),
  `xai` (Grad-CAM/occlusion/saliency), `postprocess` (morph + components + marching_cubes
  + stats JSON), `cache`, `report_llm` (EN/AR; offline/Claude/Ollama), `pdf` (Arabic).
- **app/**: 8 pages + custom design system + live wiggle-trace header.
- **tests/**, **scripts/** (`smoke_e2e`, `benchmark_inference`, `build_demo_cache`),
  **docs/**, **run.bat/run.sh**, `config.yaml`, `.env.example`.

## Key honest deviations from the brief (evidence-based)
1. **No MC-Dropout / attention** — the model has neither. Substituted with TTA + Grad-CAM,
   labeled truthfully. (See ROOT_CAUSE.md.)
2. **OOM ladder shrinks batch, not patch** — the U-Net requires a fixed 128³ input, so the
   brief's 96³/64³ rungs are impossible; batch 4→2→1→CPU is used instead (unit-tested).
3. **Trained on synthetic, zero-shot to F3** — model card shows the real F1 0.877.

## How to run
`seismicfaultnet\run.bat` → http://localhost:8501. For the live GPU demo, install the
CUDA torch build (see README). Verify: `pytest seismicfaultnet/tests` + `smoke_e2e`.

## Final tree (new)
```
seismicfaultnet/
├── app/ (main.py, theme.py, state.py, components.py, pages/p1..p8)
├── core/ (config, model_loader, volume_io, inference, uncertainty, xai, postprocess, cache, report_llm, pdf)
├── tests/ (conftest, test_core)  scripts/ (smoke_e2e, benchmark, build_demo_cache)
├── docs/ (AUDIT, ROOT_CAUSE, DESIGN_SPEC, PRESENTATION_GUIDE, FINAL_REPORT)
├── verification/ (master_checklist.md)  cache/  config.yaml  .env.example
├── requirements.txt  run.bat  run.sh  README.md  CLAUDE.md  PROGRESS.md
```

## Config reference
All tunables in `config.yaml` (pydantic-validated): paths, patch/overlap/batch, `oom_ladder`
(batch sizes), TTA passes/ops, XAI layer, postprocess threshold/min-size/decimation, report
provider, device. Change without touching code.

## Known limitations
- Uncertainty is TTA-based (aleatoric-leaning), not a trained Bayesian posterior.
- No quantitative real-data F1 (F3 has no dense fault labels).
- GPU VRAM-peak figures pending the CUDA torch install (CPU build used for verification).

## Future work
Fine-tune a dropout/attention variant for true MC-Dropout + attention maps; ONNX/TensorRT
speedup; larger-than-memory (out-of-core / zarr) inference; interpreter-in-the-loop QC.
