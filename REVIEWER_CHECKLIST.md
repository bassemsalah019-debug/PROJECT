# Reviewer Checklist — Project Artifact Inventory

**Graduation Project: 3D Seismic Fault Detection with Deep Learning**
**Purpose:** a complete map of every artifact in the project so a reviewer (or you, during
the defense) knows exactly **what each file is, why it exists, whether it is current or
historical, and whether to show it during the defense.**

**Legend**
- **Status:** ✅ Current (authoritative, use it) · 🗄️ Historical (kept for provenance, do
  not present as final) · ⚠️ Stale (superseded — do **not** use; may contain old numbers)
- **Show in defense?:** ⭐ Yes, primary · ☑️ Have ready as backup · ➖ No (internal/dev)

> Single source of truth for all numbers: the promoted model is **epoch 207**
> (val F1 0.858). Synthetic test F1 **0.8625 @0.5 / 0.8773 tuned**. Real-data operating
> threshold **0.25**. If any file disagrees with these, that file is stale.

---

## 1. Primary Defense Documents (root `.md`)

| Artifact | What it is | Why it exists | Status | Show? |
|---|---|---|---|---|
| `FINAL_PROJECT_REPORT.md` | Master technical report, Sections A–N (incl. K AdaBN, L threshold/promotion, M threshold-sensitivity & input rep, N cross-dataset Penobscot) | The complete written project of record | ✅ Current | ⭐ |
| `EXECUTIVE_SUMMARY.md` | 3–5 page overview for non-specialists, 16 sections | Lets a reviewer grasp the whole project in one read | ✅ Current | ⭐ |
| `DEFENSE_QA.md` | 110 expected committee questions + ideal answers (9 categories + hard questions) | Defense rehearsal / anticipated Q&A | ✅ Current | ☑️ |
| `PROJECT_STRENGTH_ASSESSMENT.md` | Honest external-examiner scoring (8 axes) + strengths/weaknesses/grade | Self-assessment; pre-empts examiner criticism | ✅ Current | ☑️ |
| `DEFENSE_SCRIPT.md` | Per-slide presentation script (16 slides, 10–15 min) + follow-ups | The spoken defense itself | ✅ Current | ☑️ |
| `REVIEWER_CHECKLIST.md` | This file | Artifact map for reviewer/defender | ✅ Current | ☑️ |
| `VALIDATION_REPORT.md` | Verification that the pipeline/results are correct and reproducible | Evidence of rigor | ✅ Current | ☑️ |
| `DEFENSE_DEMO_GUIDE.md` | Step-by-step guide to running the live demo | Ensures the live demo can't go wrong | ✅ Current | ⭐ (during demo) |
| `DEPLOYMENT_PLAN.md` | How the model is/served and productionized | Deployment narrative | ✅ Current | ☑️ |
| `DATASET_EVALUATION_PLAN.md` | Public-dataset survey + plan (F3/Penobscot/Thebe…) and future-work path | Justifies dataset choices & next steps | ✅ Current | ☑️ |

## 2. Presentation Decks (root)

| Artifact | What it is | Status | Show? |
|---|---|---|---|
| `Seismic_Fault_Detection_Presentation.pptx` | **THE current deck** — 16 slides, final numbers, threshold slide | ✅ Current | ⭐ |
| `Seismic_Fault_Detection_Presentation.html` | HTML mirror of the current deck (browser-presentable) | ✅ Current | ☑️ |
| `FaultSeg3D_Presentation.pptx` | **Old deck** — superseded | ⚠️ Stale | ➖ |

## 3. Stale / Superseded Docs — DO NOT PRESENT

These predate the final model/numbers and may contain old figures (e.g., 0.83 / 95 %). Keep
for history only; **do not show or quote.** The content that matters is consolidated into
`FINAL_PROJECT_REPORT.md`.

| Artifact | Why stale | Status |
|---|---|---|
| `PRESENTATION.md` | Superseded by the current deck | ⚠️ Stale |
| `SLIDE_DECK.md` | Superseded by the current deck | ⚠️ Stale |
| `FINAL_READINESS.md` | Early readiness notes, pre-final-numbers | ⚠️ Stale |
| `PROJECT_READINESS.md` | Early readiness notes | ⚠️ Stale |
| `TRAINING_COMMANDS.md` | Superseded by report + run-results memory | ⚠️ Stale |
| `TRAINING_GUIDE.md` | Superseded by report | ⚠️ Stale |
| `QUICK_START.md` | Superseded by `DEFENSE_DEMO_GUIDE.md` | ⚠️ Stale |
| `project_analysis.md` | Early analysis, pre-final | ⚠️ Stale |
| `README.md` | May carry old headline numbers — verify before any public push | ⚠️ Verify |

## 4. Model Weights

| Artifact | What it is | Status | Show? |
|---|---|---|---|
| `outputs/checkpoints/best_model.pth` | **Promoted model — epoch 207**, val F1 0.858, IoU 0.752. The model used everywhere | ✅ Current | ⭐ (it *is* the model) |
| `outputs/checkpoints/best_model_100ep.pth` | First-run checkpoint (epoch 99, val 0.8229) — under-trained backup | 🗄️ Historical | ➖ (mention only if asked about improvement) |
| `demo/model_weights.pth` | 25.9 MB export of epoch 207 for the web app / HF Space | ✅ Current | ☑️ |
| `outputs/checkpoints_long/` | Checkpoints from the 300-epoch run (provenance of epoch 207) | 🗄️ Historical | ➖ |

## 5. Source Code (`src/`)

| Artifact | What it is | Status | Show? |
|---|---|---|---|
| `src/model.py` | `UNet3D` — the 3D U-Net (6,473,025 params) | ✅ Current | ☑️ |
| `src/train.py` | Training loop (Adam, BCEDice, early stop, seed 42) | ✅ Current | ➖ |
| `src/losses.py` | BCEDice loss = 0.5·BCE(pos_weight=10)+0.5·(1−Dice) | ✅ Current | ☑️ |
| `src/dataset.py` | Synthetic data loading + 160/20/20 split | ✅ Current | ➖ |
| `src/preprocessing.py` | `load_seismic`, `volume_stats`, `predict_faults` (tile + Gaussian blend + AMP, shape-preserving) | ✅ Current | ☑️ |
| `src/inference.py` | `sliding_window_inference`, `load_segy_cube`, `infer_f3`, AdaBN hooks | ✅ Current | ➖ |
| `src/evaluate.py` | Metric computation (F1/IoU/Dice/P/R) | ✅ Current | ➖ |
| `src/visualize.py` | 2D/3D plotting helpers | ✅ Current | ➖ |

## 6. Experiment Scripts (`experiments/`)

| Artifact | What it produces | Status | Show? |
|---|---|---|---|
| `experiments/threshold_sensitivity.py` | Threshold sweep 0.15–0.50 → `threshold_sensitivity.json`, threshold figures (Report §M) | ✅ Current | ☑️ |
| `experiments/penobscot_eval.py` | Penobscot zero-shot eval + F3 head-to-head → `penobscot_eval.json`, penobscot figures (Report §N) | ✅ Current | ☑️ |
| `experiments/threshold_tune.py` | Synthetic-test threshold tuning → `threshold_tuning_long.json` (F1 0.877 @0.84) | ✅ Current | ➖ |
| `experiments/multi_volume_compare.py` | Input-representation comparison (raw vs fault-enhanced) → `input_type_comparison.json` (Report §M.5) | ✅ Current | ➖ |
| `experiments/analyze_upload.py` | Quality report for uploaded volumes → `upload_quality_report.json` | ✅ Current | ➖ |
| `experiments/defense_media.py` | Generates defense figures/media | ✅ Current | ➖ |
| `experiments/adabn_compare.py` | AdaBN experiment (the negative result, Report §K) → `adabn_comparison.json` | 🗄️ Historical (negative result) | ☑️ (if AdaBN asked) |
| `experiments/adabn_threshold_match.py` | AdaBN with matched threshold (still failed) | 🗄️ Historical | ➖ |
| `experiments/regenerate_synthetic.py` | Regenerates synthetic volumes if needed | ✅ Current (utility) | ➖ |

## 7. Result Files (`outputs/*.json`, `*.csv`)

| Artifact | What it holds | Status | Show? |
|---|---|---|---|
| `outputs/test_metrics_per_volume.csv` | Per-volume synthetic test metrics (basis of F1 0.8625) | ✅ Current | ☑️ |
| `outputs/threshold_tuning_long.json` | Synthetic threshold tuning, F1 0.8773 @0.84 | ✅ Current | ☑️ |
| `outputs/threshold_sensitivity.json` | Real-data threshold sweep (largest-component ~9× growth) | ✅ Current | ☑️ |
| `outputs/penobscot_eval.json` | Penobscot vs F3 numbers (coh 0.987 vs 0.937) | ✅ Current | ☑️ |
| `outputs/input_type_comparison.json` | Raw (0.874) vs fault-enhanced (0.952) coherence | ✅ Current | ➖ |
| `outputs/upload_quality_report.json` | Uploaded-volume diagnostics | ✅ Current | ➖ |
| `outputs/adabn_comparison.json` | AdaBN negative-result numbers (10.6 % over-detection) | 🗄️ Historical | ☑️ (if asked) |
| `outputs/threshold_tuning.json` | Earlier (100-epoch) tuning | ⚠️ Stale | ➖ |

## 8. Prediction Volumes (`outputs/*.npy`)

| Artifact | What it is | Status | Show? |
|---|---|---|---|
| `outputs/f3_prediction.npy` | F3 fault-probability volume (epoch 207, per-patch norm) | ✅ Current | ➖ |
| `outputs/upload_prediction.npy` | Prediction for the uploaded filtered-F3 cube | ✅ Current | ➖ |
| `outputs/f3_prediction_globalnorm.npy` | F3 with global (not per-patch) norm — ablation | 🗄️ Historical | ➖ |
| `outputs/f3_prediction_adabn.npy` | F3 with AdaBN — failed experiment | 🗄️ Historical | ➖ |

## 9. Key Figures (`outputs/figures/`)

**⭐ Present these:**
| Figure | Shows |
|---|---|
| `training_curves.png` | Train/val convergence (no overfitting; epoch 207 peak) |
| `test_metrics_bar.png` | Synthetic test F1/IoU/P/R |
| `threshold_2d_grid.png` | Threshold sensitivity 2D grid (the "disconnected = artifact" evidence) — **deck slide 14** |
| `threshold_summary.png` | Largest-component vs threshold curve (~9× growth) |
| `penobscot_vs_f3.png` | Side-by-side F3 vs Penobscot inlines (cross-dataset generalization) |
| `penobscot_confidence.png` | F3 vs Penobscot confidence distributions |
| `demo_real_2d.png` | Real-data (F3 filtered) overlay, threshold 0.25, most-faulted sections — live-demo narrative |

**☑️ Backup / interactive (open if asked):**
| Figure | Shows |
|---|---|
| `threshold_3d.html` | Interactive 3D fault cloud across thresholds |
| `penobscot_3d.html`, `f3_3d_faults.png`, `test_sample_3d_faults.html` | 3D fault surfaces |
| `penobscot_2d.png` | Penobscot 3-view overlay, threshold 0.20, most-faulted sections |
| `input_type_comparison.png` | Raw vs fault-enhanced input |
| `f3_inline.png` / `f3_crossline.png` / `f3_timeslice.png` | F3 overlays in three views |
| `eda_histograms.png`, `eda_before_after_inlines.png` | Domain-gap / preprocessing EDA |
| `test_{0,1,2}_{inline,crossline,timeslice}_64.png` | Synthetic test qualitative examples |

**🗄️ Historical (AdaBN negative result — show only if AdaBN is raised):**
`f3_adabn_summary.png`, `f3_adabn_inline_comparison.png`, `f3_adabn_threshold_matched.png`,
`f3_adabn_{inline,crossline,timeslice}.png`, `f3_adabn_fault_cloud_3d.html`,
`f3_norm_comparison.png`, `f3_3d_before.html` / `f3_3d_after.html`.

## 10. Demo / Deployment (`demo/`)

| Artifact | What it is | Status | Show? |
|---|---|---|---|
| `demo/app.py` | Gradio universal app (upload arbitrary .npy/SEG-Y, 2D + Plotly 3D, threshold/slice sliders) | ✅ Current | ⭐ (live demo) |
| `demo/model_weights.pth` | Epoch-207 weights bundled for the app (25.9 MB) | ✅ Current | ➖ |
| `demo/requirements.txt` | App dependencies | ✅ Current | ➖ |
| `demo/README.md` | App usage / Space instructions | ✅ Current | ☑️ |
| `demo/export_weights.py` | Exports checkpoint → app weights | ✅ Current | ➖ |
| `demo/prepare_space.py` | Builds the Hugging Face Space bundle | ✅ Current | ➖ |
| `demo/space/` | HF Spaces-ready deployment folder | ✅ Current | ☑️ |
| `demo/sample_output_slices.png`, `demo/sample_output_3d.html` | Example app outputs (fallback if live demo can't run) | ✅ Current | ☑️ |

---

## Defense-Day Quick List (what to actually open)

1. **Deck:** `Seismic_Fault_Detection_Presentation.pptx` ⭐
2. **Live demo:** `demo/app.py` (fallback: `demo/sample_output_slices.png` + `sample_output_3d.html`) ⭐
3. **Headline figures:** `training_curves.png`, `test_metrics_bar.png`, `threshold_2d_grid.png`, `penobscot_vs_f3.png` ⭐
4. **If pressed on numbers:** `FINAL_PROJECT_REPORT.md`, `test_metrics_per_volume.csv`, `penobscot_eval.json`, `threshold_sensitivity.json` ☑️
5. **If asked about AdaBN:** `adabn_comparison.json` + `f3_adabn_summary.png` ☑️
6. **Never open:** anything marked ⚠️ Stale in §2–§3.
