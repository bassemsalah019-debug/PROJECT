# Cross-Dataset Generalization — Evidence Package

**Claim under proof:**
> *"The model trained only on synthetic FaultSeg3D data and generalized to real F3 and
> Penobscot surveys without any fine-tuning."*

**Verdict: SUPPORTED by code, config, and checkpoint metadata.** Evidence below — not
explanation. Promoted model: `outputs/checkpoints/best_model.pth`, **epoch 207** (stored
0-indexed as `epoch=206`), **val F1 0.858**, sdhash `fc02c72b4638`.

Single defense-slide figure: **`outputs/figures/generalization_evidence.png`**.

---

## 1. Exact Training Dataset Used

**Synthetic FaultSeg3D only** — 200 procedurally-generated 128³ seismic/fault volume pairs,
split seed 42 into **160 train / 20 validation / 20 test**.

*Evidence — checkpoint's embedded config (`best_model.pth["config"]["data"]`):*
```json
{ "synthetic_dir": "data/synthetic", "f3_dir": "data/f3", "patch_size": 128,
  "train_split": 160, "val_split": 20, "test_split": 20 }
```

*Evidence — the training dataset class loads only the synthetic directory* (`src/dataset.py`):
- Docstring: *"FaultSeg3D synthetic pairs (seismic + fault mask) as NPY files"*; line 9:
  *"F3 SEG-Y loading lives in src/inference.py"* — F3 is **not** part of the training dataset.
- `create_dataloaders(seismic_dir, fault_dir, …)` is called only with the **synthetic**
  `seis`/`fault` directories. There is no F3 or Penobscot loader anywhere in the training
  path.

## 2. Proof That No F3 or Penobscot Labels Were Used in Training

- **No such labels exist to use.** F3 ships **no fault labels**; Penobscot ships **7 horizon
  interpretations and no dense fault labels** (Zenodo 3924682). Neither can supply a fault
  mask for supervision.
- The training `SeismicDataset` reads fault masks **only** from the synthetic `fault_dir`
  (`*.npy` / `*.dat` in `data/synthetic/fault`); `src/dataset.py` has no code path that
  reads F3 or Penobscot.
- F3 enters the codebase **only** through `src/inference.py::load_segy_cube` (a reader, not
  a label source); Penobscot **only** through `experiments/penobscot_eval.py` (inference).

## 3. Proof That No Fine-Tuning Was Performed on F3

F3 is touched **only** by inference functions, all of which are gradient-free, weight-frozen
forward passes:

- `src/inference.py::infer_f3` / `sliding_window_inference` run under **`model.eval()`** and
  **`with torch.no_grad():`** (`inference.py:102`, `:169`, `:290`, `:353`).
- **No optimizer, no loss, no `backward()`, no `.step()` exist in the inference path.** A
  repository search finds `backward()` / `optimizer` / `.step()` / `loss` **only** in
  `src/train.py`, `src/losses.py`, `src/model.py` — never in `src/inference.py` or
  `src/preprocessing.py`.
- Even the *rejected* AdaBN experiment is explicit (`inference.py:232`):
  *"No gradients, no labels, no weight updates."* (And AdaBN was **not** used in the promoted
  model — it failed; Report Section K.)

## 4. Proof That No Fine-Tuning Was Performed on Penobscot

- Penobscot is processed by `experiments/penobscot_eval.py` and
  `experiments/regen_penobscot_fig.py`, both of which: load `best_model.pth`, call
  **`model.eval()`**, and run **`predict_faults(...)`**.
- `src/preprocessing.py::predict_faults` → `sliding_window_inference`, which executes under
  **`model.eval()` + `torch.no_grad()`** (forward only). No optimizer is ever constructed in
  these scripts; no `backward()` is ever called.
- The same frozen weights (sdhash `fc02c72b4638`) are used for synthetic, F3, and Penobscot.

## 5. Exact Command & Configuration for the Final Epoch-207 Model

**Command:**
```bash
python -m src.train --config configs/default.yaml
# (environment: py -3.10, torch 2.6.0+cu124, NVIDIA RTX 2000 Ada 16 GB)
```

**Configuration (verbatim from `best_model.pth["config"]`):**
```json
"model":     { "in_channels": 1, "out_channels": 1,
               "encoder_channels": [16, 32, 64, 128], "bottleneck_channels": 256 },
"training":  { "batch_size": 4, "epochs": 300, "learning_rate": 0.0001,
               "weight_decay": 1e-05, "pos_weight": 10.0,
               "bce_weight": 0.5, "dice_weight": 0.5,
               "early_stopping_patience": 25,
               "lr_scheduler": { "mode": "max", "patience": 10, "factor": 0.5 },
               "checkpoint_metric": "val_F1" },
"augmentation": { "random_flip": {"enabled": true, "probability": 0.5},
                  "random_rotate90": {"enabled": true, "probability": 0.5},
                  "gaussian_noise": {"enabled": true, "std": 0.01, "probability": 0.3} },
"inference": { "threshold": 0.5, "patch_size": 128, "overlap": 32, "patch_norm": true }
```
**Selection:** 300-epoch run, early-stopped at 232; **best validation checkpoint = epoch 207**
(stored `epoch=206`, `val_F1=0.8580`, `val_IoU=0.7523`), saved as `best_model.pth`.

## 6. Pipeline Diagram (train once · infer-only twice)

Rendered version: `outputs/figures/generalization_evidence.png` (top panel).

```
  ┌──────────────────────┐     ┌───────────────┐     ┌────────────────┐
  │  Synthetic FaultSeg3D │     │   TRAINING    │     │  FINAL MODEL   │
  │  200 vols (160/20/20) │ ──▶ │ Adam·BCEDice  │ ──▶ │ best_model.pth │
  │  DENSE fault labels   │     │ seed 42·300ep │     │ val F1 0.858   │
  └──────────────────────┘     │ best epoch 207│     │ 6.47 M params  │
                               └───────────────┘     └───────┬────────┘
                                                             │ (frozen weights)
                              ┌──────────────────────────────┴───────────────┐
                              ▼                                               ▼
                ┌──────────────────────────┐                  ┌──────────────────────────┐
                │  F3  (North Sea)          │                  │  Penobscot (Nova Scotia)  │
                │  INFERENCE ONLY           │                  │  INFERENCE ONLY           │
                │  no labels · no fine-tune │                  │  no labels · no fine-tune │
                │  coherent fraction 0.937  │                  │  coherent fraction 0.987  │
                └──────────────────────────┘                  └──────────────────────────┘
```

## 7. Comparison Table (Synthetic · F3 · Penobscot)

| | Synthetic test (20 held-out) | F3 survey (North Sea) | Penobscot survey (Nova Scotia) |
|---|---|---|---|
| **Dense fault labels** | YES | **NO** | **NO** |
| **Used in training?** | train / val / test | **NEVER** (inference only) | **NEVER** (inference only) |
| **Fine-tuned on it?** | n/a | **NO** | **NO** |
| **F1** (needs labels) | **0.8625** (0.8773 tuned) | — (no labels) | — (no labels) |
| **Threshold used** | 0.50 / 0.84 (tuned) | 0.25 | 0.25 |
| **Mean fault prob.** | — | 0.0051 | 0.0030 |
| **Coherent fraction** | — | **0.937** | **0.987** |
| **Largest component** | — | 41,690 vox | 23,037 vox |
| **Volume size** | 128³ | 651×951×462 | 601×481×1501 |
| **Raw kurtosis (domain gap)** | 1.1 | 5.6 | 35.9 |

*F3 / Penobscot metrics at the 0.25 operating point (`outputs/penobscot_eval.json`).
Synthetic test F1 0.8773 (tuned) meets the published FaultSeg3D ≈ 0.87.*

## 8. Single Defense-Slide Figure

**`outputs/figures/generalization_evidence.png`** — train-once / infer-twice pipeline diagram
+ head-to-head evidence table in one slide. Regenerate with
`py -3.10 experiments/gen_generalization_figure.py`.

---

### Evidence index (where to look)

| Artifact | Proves |
|---|---|
| `best_model.pth["config"]` | training dataset = synthetic; exact hyperparameters; epoch 207 |
| `src/dataset.py` | training loads synthetic fault masks only |
| `src/inference.py` (`eval()`, `no_grad()`) | F3 = forward-only inference |
| `src/preprocessing.py::predict_faults` | Penobscot = forward-only inference |
| repo search: `backward()`/`optimizer` ∈ {`train.py`,`losses.py`,`model.py`} only | no fine-tuning outside training |
| `outputs/penobscot_eval.json` | F3 vs Penobscot head-to-head numbers |
| `outputs/figures/generalization_evidence.png` | the one-slide proof |
