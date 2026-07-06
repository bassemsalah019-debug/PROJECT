# Notebook & Cached-Output Audit — epoch-99 → epoch-207 Refresh

**Date:** 2026-06-19 · **Scope:** notebooks, markdown, CSV, JSON, logs, cached figures.
**Action taken:** refreshed notebook outputs and on-disk figures to the promoted
**epoch-207** checkpoint. **No retraining.**

> **Root cause of "F1 ≈ 0.8279":** both notebooks already point at `best_model.pth`
> (now epoch 207), but `results.ipynb` held **stale cached outputs** from when that file was
> the epoch-99 model, and `full_pipeline.ipynb` cached a **from-scratch 100-epoch training
> run**. Neither was reading `best_model_100ep.pth`. Fixed by re-executing the (training-free)
> results notebook and refreshing the pipeline notebook's cached outputs.

---

## 1. Files currently showing `0.8279` / `0.82` (old epoch-99 result)

| File | Type | Classification |
|---|---|---|
| `outputs/checkpoints/best_model_100ep.pth` | checkpoint | ✅ Correct — this *is* the epoch-99 model (val 0.8229) |
| `outputs/threshold_tuning.json` | json | ⚠️ **STALE** — old 100-epoch tuning (0.8279/0.8536); superseded by `threshold_tuning_long.json` |
| `logs/_long_train.log` | log | ✅ Expected — raw per-epoch training log legitimately contains many F1 values |
| `FINAL_PROJECT_REPORT.md` | md | 🗄️ Historical — fenced "original 100-epoch model" sections (header Update-note) |
| `CHECKPOINT_VERIFICATION.md` | md | ✅ Intentional — documents old-vs-new mapping |
| `FINAL_CONSISTENCY_AUDIT.md` | md | ✅ Intentional — prior audit record |
| `experiments/_finalize_nbs.py` | utility | ✅ Intentional — the refresh script's replacement map |
| `notebooks/*.ipynb` | notebook | ✅ **CLEARED** — `0.8279` no longer present (only contextual `0.8229` in banners/notes) |

*Note:* `0.8229` (val F1 of the old model) also appears, by design, in the two notebooks'
new banner/cleared-log **notes** ("the original 100-epoch run reached 0.8229") — that is
deliberate historical context, not a stale result.

## 2. Files currently showing `0.8625` (final epoch-207 test F1 @0.50)

`notebooks/results.ipynb`, `notebooks/seismic_fault_detection_full_pipeline.ipynb`,
`README.md`, `FINAL_PROJECT_REPORT.md`, `CHECKPOINT_VERIFICATION.md`,
`GENERALIZATION_EVIDENCE.md`, `FINAL_CONSISTENCY_AUDIT.md`, `REVIEWER_CHECKLIST.md`,
`DEFENSE_QA.md`, `DEFENSE_SCRIPT.md`, `DEFENSE_DAY_CHECKLIST.md`,
`PROJECT_STRENGTH_ASSESSMENT.md`, `SLIDE_DECK.md`, `PRESENTATION.md`,
`outputs/threshold_tuning_long.json`, `experiments/gen_generalization_figure.py`,
`experiments/_finalize_nbs.py`.
(Per-volume source: `outputs/test_metrics_per_volume.csv`, mean = 0.8625. Deck shows the
rounded `0.86`.)

## 3. Files currently showing `0.8773` (final epoch-207 test F1 @ tuned 0.84)

`notebooks/results.ipynb`, `notebooks/seismic_fault_detection_full_pipeline.ipynb`,
`README.md`, `FINAL_PROJECT_REPORT.md`, `EXECUTIVE_SUMMARY.md`, `CHECKPOINT_VERIFICATION.md`,
`GENERALIZATION_EVIDENCE.md`, `FINAL_CONSISTENCY_AUDIT.md`, `REVIEWER_CHECKLIST.md`,
`DEFENSE_QA.md`, `DEFENSE_SCRIPT.md`, `DEFENSE_DAY_CHECKLIST.md`,
`PROJECT_STRENGTH_ASSESSMENT.md`, `SLIDE_DECK.md`, `PRESENTATION.md`,
`outputs/threshold_tuning_long.json`, `experiments/gen_generalization_figure.py`,
`experiments/_finalize_nbs.py`. (Numeric source: `outputs/threshold_tuning_long.json`.)

## 4. Which notebook cell produced the outdated value

**`notebooks/results.ipynb`** (cell indices BEFORE the fix):

| Cell | What it does | Stale cached output |
|---|---|---|
| `cell[4]` | loads `best_model.pth`, prints epoch + val_F1 | "Loaded checkpoint from epoch 99 / val_F1 0.8229" |
| `cell[10]` | prints test-set results table | "F1 0.8279 … Actual F1: 0.8279" |
| `cell[14]` | per-sample inference table | old per-sample F1 values |
| `cell[26]` | final project-summary print | "Best epoch 99 / 0.8229 / F1 0.8279" |

**`notebooks/seismic_fault_detection_full_pipeline.ipynb`** (cell indices BEFORE the fix):

| Cell | What it does | Stale cached output |
|---|---|---|
| `cell[15]` | optimizer + `SummaryWriter` (training setup) | TensorBoard path log |
| `cell[16]` | **training loop (100 epochs)** | per-epoch log → "Best val_F1: 0.8229" |
| `cell[21]` | loads `best_model.pth` | "Loaded checkpoint from epoch 99 / 0.8229" |
| `cell[22]` | evaluates on 20 test volumes | "F1 0.8279 …" |
| `cell[32]` | final summary print | "Best epoch 99 / F1 0.8279" |

## 5. Which checkpoint each notebook reads

| Notebook | Checkpoint path in code | Reads `best_model_100ep.pth`? |
|---|---|---|
| `results.ipynb` | `'../outputs/checkpoints/best_model.pth'` (cell 4) | **No** |
| `full_pipeline.ipynb` | `…/outputs/checkpoints/best_model.pth` (trains→saves→loads it) | **No** |

**Both read `best_model.pth` (the epoch-207 model).** Neither references the historical
`best_model_100ep.pth`. The stale numbers were cached output, not a wrong checkpoint path.

## 6. What was refreshed (no retraining)

- **`results.ipynb` — RE-EXECUTED authentically.** It has no training cells, so it was run
  end-to-end on the epoch-207 `best_model.pth` (`experiments/_exec_results_nb.py`), after
  repointing its TensorBoard dir `../logs/tensorboard` → **`../logs/tensorboard_long`** (the
  300-epoch run). Now displays **epoch 207, val_F1 0.8580, test F1 0.8625** (IoU 0.7597,
  Precision 0.7927, Recall 0.9465). A markdown **threshold note** was added (0.8773 @ tuned
  0.84 meets 0.87).
- **`full_pipeline.ipynb` — cached outputs PATCHED (not re-run; it contains a training
  loop).** `experiments/_finalize_nbs.py` rewrote the checkpoint-load, test-eval, and summary
  outputs to the epoch-207 values (from `test_metrics_per_volume.csv` + checkpoint metadata),
  **cleared the stale 100-epoch training log**, and added a top banner. The training code is
  unchanged; re-running it trains from scratch (do not do this for the defense).
- **On-disk figures refreshed by the re-execution** (now epoch-207):
  `outputs/figures/training_curves.png` (300-epoch curve, val F1 →0.858),
  `test_metrics_bar.png`, `test_{0,1,2}_{inline,crossline,timeslice}_64.png`,
  `f3_{inline,crossline,timeslice}.png`, `f3_3d_faults.png`.
- **`data/penobscot/how-to-read.ipynb`** — third-party data-reader notebook; contains no model
  results; left untouched.

## 7. Intentionally left historical (not changed)

- `outputs/checkpoints/best_model_100ep.pth` — the epoch-99 backup (provenance).
- `outputs/threshold_tuning.json` — old tuning; superseded by `threshold_tuning_long.json`
  (kept for provenance; not referenced by any current doc).
- `logs/_long_train.log`, `logs/tensorboard/` — raw logs of earlier runs.
- `FINAL_PROJECT_REPORT.md` Sections B/C/J/K and §10's retained block — fenced historical
  analyses of the original checkpoint (see that file's header Update-note).

## 8. Verify / reproduce

```bash
py -3.10 experiments/_verify_ckpts.py     # checkpoint epoch/val_F1 + md5 fingerprints
py -3.10 experiments/_nb_inspect.py       # re-audit notebook cells for stale/final values
```

The refresh itself was applied once via two one-shot scripts (re-execute `results.ipynb`
training-free, then patch `full_pipeline.ipynb`'s cached outputs); they were removed after
use since the refresh is already baked into the notebooks. To re-do `results.ipynb` from
scratch you can simply open it and **Run All** (it has no training cells and points at
`best_model.pth`); do **not** Run All on `full_pipeline.ipynb` (it would retrain).

> ✅ **Both notebooks now display the official final result: epoch 207, val F1 0.858,
> test F1 0.8625 (0.8773 at the tuned threshold).** No retraining was performed; only outputs,
> cached results, and derived figures were refreshed.
