# ROOT_CAUSE.md — why the old app fell short & why the rebuild prevents it

## The prompt's premise vs. the repository's reality (the biggest finding)
The rebuild brief described the model as a **"3D Attention U-Net with Monte Carlo
Dropout trained on F3."** Verified against the actual artifacts, **none of that is true**:

| Claim | Evidence | Reality |
|---|---|---|
| Attention U-Net | `model/model3.json` layer list; `grep -i attention` over all `.py` | Plain U-Net, **no attention/Multiply gates** |
| Monte Carlo Dropout | `src/inference.py:260` comment "*this model has no dropout*"; no `Dropout` in `model3.json` | **No dropout layers** — MC-Dropout is impossible |
| Trained on F3 | `EXECUTIVE_SUMMARY.md`, training scripts | Trained on **synthetic FaultSeg3D**, applied **zero-shot to F3** |

**Impact:** literal MC-Dropout uncertainty and attention-map XAI cannot be built on
these weights. Rather than fake them, the rebuild uses honest, published substitutes
that genuinely work on a plain U-Net and are defensible in a viva:
- **Uncertainty → Test-Time Augmentation** (mean / std / entropy).
- **XAI → Grad-CAM + occlusion + saliency.**
Every screen and the report label these truthfully.

## Why heavy 3D inference breaks naive apps (the engineering root cause)
A full F3 cube is **667 MB on disk / ~286 M voxels**. Apps that (a) load the whole
float32 cube into RAM/VRAM, (b) run one giant forward pass, or (c) block the UI thread
during a minutes-long inference will **OOM or freeze** — the classic failure for
seismic UIs.

## How the new architecture prevents it
1. **Never load the whole cube for stats** — moments/percentiles on a bounded sample
   (`core/volume_io.py`); memory-mapped `.npy`.
2. **Sliding-window 128³ patches** with Gaussian blending — VRAM scales with *batch*,
   not volume size (`core/inference.py`).
3. **OOM fallback ladder** — because the U-Net requires a **fixed 128³ input**, the
   patch size cannot shrink; the ladder instead reduces the **batch size (4→2→1)** then
   falls back to **CPU**. (This corrected the brief's "96³→64³" suggestion, which the
   architecture forbids — proven by a unit test.)
4. **AMP (float16)** on CUDA + `empty_cache()` between batches.
5. **Disk cache** of results — the live demo never recomputes.
6. **UI never blocks or shows a raw traceback** — progress bars + a friendly error card;
   exceptions are logged, not shown to the examiner.

## Evidence
- `pytest seismicfaultnet/tests` → **7 passed** (incl. the OOM-ladder fallback test).
- `smoke_e2e` on the **real checkpoint** → inference + TTA + postprocess + EN/AR report
  + Arabic PDF, **ALL GREEN**.
