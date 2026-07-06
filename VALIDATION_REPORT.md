# Technical Validation Report — Arbitrary-Size Inference Pipeline

**Application:** Seismic fault detection (3D U-Net, FaultSeg3D reproduction) + universal
preprocessing/inference pipeline (`src/preprocessing.py` → `src/inference.sliding_window_inference`).
**Claim under test:** the deployed app accepts seismic volumes of **arbitrary size** (not
only 128³) and returns a fault-probability volume of the **same shape** as the input.
**Environment:** Python 3.10 · PyTorch 2.6.0+cu124 · NVIDIA RTX 2000 Ada (16 GB) ·
model = promoted checkpoint (epoch 207, val F1 0.858) · blend = Gaussian · AMP = on.
**Date:** June 2026.

---

## 1. Method

Each volume is loaded (`load_seismic`, supporting `.npy` / `.segy` / `.sgy`), analyzed,
made model-compatible by `auto_prepare` (pass-through if ≥128³ per dim; zero-pad or resize
if smaller), tiled into overlapping 128³ patches, predicted in batches under mixed
precision, and stitched with Gaussian blending. Output is cropped/inverse-mapped back to
the original shape. Runtime, patch count, and peak GPU memory are recorded by
`predict_faults`; output shape is asserted equal to input shape.

## 2. Results — size sweep (synthetic-derived + SEG-Y)

| Case | Input shape | Output shape | Patches | Runtime | Peak GPU | Shape OK |
|---|---|---|---|---|---|---|
| Exact model size | (128, 128, 128) | (128, 128, 128) | 1 | 0.49 s | 1.17 GB | ✅ |
| Smaller — zero-pad | (96, 96, 96) | (96, 96, 96) | 1 | 0.09 s | 1.17 GB | ✅ |
| Smaller — resize | (96, 96, 96) | (96, 96, 96) | 1 | 0.09 s | 1.17 GB | ✅ |
| Larger (cubic) | (160, 160, 160) | (160, 160, 160) | 8 | 0.64 s | 4.33 GB | ✅ |
| Larger (non-cubic) | (200, 150, 130) | (200, 150, 130) | 8 | 0.61 s | 4.33 GB | ✅ |
| SEG-Y, F3 crop | (256, 256, 256) | (256, 256, 256) | 27 | 2.32 s | 4.33 GB | ✅ |
| **SEG-Y, full F3 (raw)** | **(651, 951, 462)** | **(651, 951, 462)** | **350** | **22.7 s** | **4.33 GB** | ✅ |
| **SEG-Y, full F3 (fault-enh. filter)** | **(651, 951, 463)** | **(651, 951, 463)** | **350** | **23.7 s** | **4.33 GB** | ✅ |

**Every case: output shape == input shape.** Peak GPU memory plateaus at ~4.3 GB
regardless of volume size (it is bounded by the patch batch, not the volume), so a 16 GB
card handles full-survey volumes with large headroom. Runtime scales with patch count
(~0.065 s/patch under AMP), not catastrophically with volume size.

## 3. Example results

**Synthetic test set (in-domain):** on the held-out 20-volume test split the promoted
model scores **F1 0.86** at threshold 0.5 (0.877 at the validation-tuned threshold);
single-volume example 0 scores F1 0.840. Predicted fault planes coincide with ground
truth (see `outputs/figures/sample_output_slices.png`, `sample_output_3d.html`).

**F3 field data (real, zero-shot):** full survey processed in ~23 s.
- Raw F3 amplitude: 187,251 interior voxels > 0.5 (0.08%), mean prob 0.0051,
  coherent fraction 0.874.
- F3 fault-enhancement-filtered (`Fault_enhancement_filter.sgy`): 595,871 interior
  voxels > 0.5 (0.25%), mean prob 0.0116, coherent fraction 0.952
  (the figures `outputs/figures/demo_real_2d.png` / `demo_real_3d.html` are rendered at the
  **0.25 operating threshold** on the most-faulted sections — see report Section M; the raw
  voxel counts in this paragraph are at the 0.5 threshold; `outputs/upload_quality_report.json`).

Detections are sparse (real faults are < 1 % of the volume and the synthetic-to-real
domain gap suppresses confidence) but **laterally coherent** — 87–95 % of detected voxels
lie in components ≥ 50 voxels spanning tens of consecutive inlines, i.e. geologically
plausible fault surfaces rather than noise.

## 4. Conclusion

The application **handles arbitrary-size seismic volumes**, not only 128³ cubes:
validated from 96³ up to the full Netherlands F3 survey (286 M voxels) via `.npy` and
`.segy`, with input shape equal to output shape in every case, bounded GPU memory
(~4.3 GB), and full-survey runtime ~23 s on a 16 GB GPU.

Reproduce with: `py -3.10 experiments/analyze_upload.py` (real SEG-Y) and the size-sweep
logic in the demo validation. Raw numbers: `outputs/upload_quality_report.json`.
