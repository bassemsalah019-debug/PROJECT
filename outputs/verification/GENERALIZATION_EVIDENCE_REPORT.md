# Generalization Evidence Report — Measured From Outputs

*Every number below was recomputed from the epoch-207 prediction arrays by
`experiments/verify_compute.py` (26-neighbour 3D connectivity, threshold 0.25) and read from
`outputs/verification/*.json`. Nothing here is taken from a previously written report.*

Model: `outputs/checkpoints/best_model.pth` (epoch 207, val F1 0.8580). Real surveys are
**inference only** (no labels, no fine-tuning). Analysis region: survey footprint eroded >24 px + time trim 32 (excludes padding/edge artifacts).

## 1. Exact shapes
| Survey | Seismic source | Input shape | Prediction shape | Voxels | Pred. memory (float32) |
|---|---|---|---|---|---|
| F3 | `data\f3\f3.segy` | [651, 951, 462] | [651, 951, 462] | 286,024,662 | 1144.1 MB |
| Penobscot | `data\penobscot\dataset.h5` | [601, 481, 1501] | [601, 481, 1501] | 433,910,581 | 1735.6 MB |

## 2. Coherent-fraction comparison
| Survey | Fault voxels | Fault fraction | #components | **Coherent fraction** |
|---|---|---|---|---|
| F3 | 861,470 | 0.3682% | 16,278 | **0.9365** |
| Penobscot | 865,643 | 0.2164% | 1,682 | **0.9872** |

Coherent fraction = fraction of detected fault voxels living in components ≥ 50 voxels.

## 3. Largest connected-component comparison
| Survey | Largest component | Top-10 component sizes |
|---|---|---|
| F3 | **41,690** vox | [41690, 31502, 29598, 27963, 22875, 21396, 20640, 20362, 19673, 19430] |
| Penobscot | **23,037** vox | [23037, 21420, 19945, 16610, 15788, 15349, 14286, 12883, 12729, 12436] |

## 4. Largest-component spans (continuity)
- **F3:** size 41,690 voxels — Inline 520 → 609 (90 lines, 13.8% of survey); Crossline 806 → 863 (58 lines, 6.1%); Depth 327 → 423 (97 samples, 21.0%)
- **Penobscot:** size 23,037 voxels — Inline 513 → 562 (50 lines, 8.3% of survey); Crossline 341 → 442 (102 lines, 21.2%); Depth 39 → 90 (52 samples, 3.5%)

## 5. Do detections form continuous fault surfaces?
**Yes.** In both surveys the overwhelming majority of detected fault voxels belong to large,
spatially-connected 3D components, not isolated specks: coherent fraction **0.9365** (F3)
and **0.9872** (Penobscot). The single largest component is a continuous surface of
**41,690** voxels (F3) / **23,037** voxels (Penobscot) that extends across
90 inlines × 58 crosslines × 97 time samples (F3) and
50 × 102 × 52 (Penobscot) — i.e. planar/dipping
surfaces with extent in all three axes, the geometry of real faults. See
`F3_components_3d.html`, `Penobscot_components_3d.html`, and the `*_continuity.png` figures.

## 6. Are the detections likely to be noise?
**No.** Random/noise predictions would fragment into many tiny, isolated voxels → a coherent
fraction near 0 and a largest component of only a few voxels. We measure the opposite: a
coherent fraction of 0.9365–0.9872 and largest components of tens of thousands of
connected voxels. The component-size distribution (`component_size_histogram.png`) is heavy-tailed
toward large structures, which is incompatible with spatially-uncorrelated noise.

## 7. Why coherent fraction near 1.0 indicates geological structure (not random predictions)
Connectivity is a spatial-correlation test. If the model fired at random voxels (probability *p*
independently per voxel), the thresholded set would be a sparse random field: with fault
fractions of only ~0.3682–0.2164%, the chance of ≥50 such random voxels being
26-connected into one component is vanishingly small, so almost every voxel would be its own
tiny component and the coherent fraction would sit near **0**. Measuring a coherent fraction of
**0.9872** (Penobscot) / **0.9365** (F3) means the high-probability voxels are
*spatially organised* into extended surfaces — exactly what faults are, and exactly what random
predictions are not. The same model, the same pipeline, two independent basins, both yielding
near-unity coherence, is strong evidence of genuine generalization rather than survey-specific
flukes or noise.

---
*Sources: `volume_shapes.json`, `coherence_metrics.json`, `component_spans.json` (this folder).
Reproduce: `py -3.10 experiments/verify_compute.py` then `py -3.10 experiments/verify_figures.py`.*
