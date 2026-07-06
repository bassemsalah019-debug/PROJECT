# AUDIT.md — SeismicFaultNet Phase 0

## Environment (verified)
- **GPU:** NVIDIA RTX 2000 Ada, **16380 MiB (16 GB)**, driver 581.15 (`nvidia-smi`).
- **OS:** Windows 11 Enterprise · **Python** 3.11.15.
- **torch:** not installed system-wide → a dedicated venv (`seismicfaultnet/.venv`) is created.

## Asset inventory (verified sizes)
| Asset | Path | Size | Notes |
|---|---|---|---|
| PyTorch checkpoint (promoted) | `outputs/checkpoints/best_model.pth` | 74 MB | epoch 207, val F1 0.858; **used by the app** |
| PyTorch 100-ep backup | `outputs/checkpoints/best_model_100ep.pth` | 74 MB | historical |
| Keras FaultSeg (arch) | `model/model3.json` | — | plain U-Net (16→32→64→512), sigmoid |
| Keras snapshots | `model/fseg-60/65/70.hdf5` | 16.8 MB ea. | optional snapshot ensemble |
| Keras pretrained | `model/pretrained_model.hdf5` | 108 MB | original FaultSeg weights |
| Real survey | `data/f3/f3.segy` | 667 MB | 651×951×462, zero-shot target |
| Synthetic training | `data/synthetic/seis` | 200 `.npy` | 128³ cubes |

## Model card (draft — real numbers)
- **3D U-Net (FaultSeg3D, Wu et al. 2019)** — encoder [16,32,64,128], bottleneck 256,
  BatchNorm+ReLU, sigmoid head. Input/Output **(1,128,128,128)**. **~6.47 M** params.
- **No dropout, no attention gates** (see ROOT_CAUSE.md).
- **Synthetic test F1 0.877** (tuned threshold); trained on synthetic, zero-shot to F3/Penobscot.

## Repo map (relevant)
- `src/` — model, dataset, losses, train, evaluate, **inference** (reused), preprocessing, visualize.
- `configs/default.yaml` — architecture/hyperparameters (read by the app).
- `outputs/` — checkpoints, figures, prediction volumes, reports.
- `apps/` — the separate FaultLens full-stack app (left in place, not archived).
- `_archive/legacy_app/gradio_demo/` — the archived Gradio demo (recoverable).
- `seismicfaultnet/` — **the new app** (this rebuild).

## Salvageable components (reused, unchanged)
- **Weights** `best_model.pth`. **Architecture** `src.model.UNet3D`. **SEG-Y loader**
  `src.inference.load_segy_cube` (F3 polygon-robust). **Sliding-window/Gaussian-blend**
  concepts from `src.inference` (re-implemented with an OOM ladder + progress callbacks).

## Root-cause summary
See [ROOT_CAUSE.md](ROOT_CAUSE.md): architecture ≠ brief (no dropout/attention) → honest
substitutes; and heavy-3D OOM/UI-freeze → VRAM-safe patched engine + cache + non-blocking UI.
