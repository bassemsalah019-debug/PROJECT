# Legacy App — Archive Notes

**Archived:** 2026-07-06, during the SeismicFaultNet rebuild. **Nothing was deleted** —
this is a recoverable `git mv`.

## What is here
- `gradio_demo/` — the previous **Gradio** app (`app.py`) plus its Hugging Face Space
  bundle (`space/`), weight exporter, and the `deploy_to_hf.py` helper.

## Why it was archived (not because it crashes)
The Gradio demo actually *works* and remains a valid defense fallback. It was archived
per the rebuild plan to make SeismicFaultNet the single presentation dashboard. The
issue the rebuild targets is **app-layer robustness for heavy 3D inference and a
presentation-grade UX**, not a failure of this specific demo. See
[../../seismicfaultnet/docs/ROOT_CAUSE.md](../../seismicfaultnet/docs/ROOT_CAUSE.md).

## Salvaged into the new app
- **Trained weights** (`outputs/checkpoints/best_model.pth`) — reused unchanged.
- **Proven inference logic** (`src/inference.py`, `src/preprocessing.py`) — the
  geometry-robust SEG-Y loader and sliding-window/Gaussian-blend stitching are reused
  and extended (added an OOM fallback ladder + progress callbacks).
- **Design cues** (fault-red overlay, dark subsurface palette).

## How to restore
```bash
git mv _archive/legacy_app/gradio_demo demo
```
The separate FaultLens full-stack app under `apps/` was left in place (not archived).
