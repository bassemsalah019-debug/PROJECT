# Checkpoint Verification — Definitive Result-to-File Mapping

**Purpose:** resolve any confusion about "F1 ≈ 0.82". Every fact below was read directly from
the checkpoint files and source on **2026-06-19** (`py -3.10`, torch 2.6.0+cu124).

> **Bottom line first.** The official final defense result is the **epoch-207** model
> (`outputs/checkpoints/best_model.pth`): **validation F1 0.858**, **test F1 0.8625 @0.5**,
> **0.8773 @ the validation-tuned threshold 0.84** (meets the published 0.87). **Any "0.82"
> is the old, superseded epoch-99 model** and must not be quoted as the final result.

---

## Verified checkpoint metadata (read from the files)

| Field | `best_model.pth` | `best_model_100ep.pth` |
|---|---|---|
| Stored `epoch` (0-indexed) | **206** → **"epoch 207"** | 98 → "epoch 99" |
| `val_F1` (in checkpoint) | **0.8580** | 0.8229 |
| `val_IoU` (in checkpoint) | 0.7523 | 0.7004 |
| `config.training.epochs` | 300 | 100 |
| `config.training.early_stopping_patience` | 25 | 20 |
| Weight fingerprint (md5, sorted state_dict) | **`fc02c72b4638`** | `3d3c1b956a05` |

> Note on indexing: PyTorch stored the epoch **0-indexed (206)**; the project refers to it
> **1-indexed as "epoch 207"** throughout. Same checkpoint — not a discrepancy.

`demo/model_weights.pth` fingerprint = **`fc02c72b4638`** → **byte-for-byte identical** to
`best_model.pth` (it is the epoch-207 export).

---

## Your 7 questions, answered

**1. Which file contains the old 0.82 result?**
- The checkpoint **`outputs/checkpoints/best_model_100ep.pth`** itself (val_F1 **0.8229**;
  its test F1 was **0.8279 @0.5**).
- Inside `FINAL_PROJECT_REPORT.md`, the **historical** sections (B, C, §10's retained block,
  J–K) quote 0.8279 / 0.8229 — now explicitly fenced as the *original* model (see the header
  "Update note").
- **If your local/personal summary still shows ≈ 0.82, it predates the promotion** and should
  be updated to 0.8625 / 0.8773. No current/public-facing repo file headlines 0.82.

**2. Which file contains the final epoch-207 result (0.8625)?**
`FINAL_PROJECT_REPORT.md` (header + §10 headline + §L table, the "0.8625 / 0.8773" row),
`README.md` (Results table), `EXECUTIVE_SUMMARY.md`, the deck
`Seismic_Fault_Detection_Presentation.html/.pptx`, `GENERALIZATION_EVIDENCE.md`, and
`outputs/test_metrics_per_volume.csv` (per-volume source).

**3. Which file contains the tuned-threshold result (0.8773)?**
Same set as above; the numeric source is **`outputs/threshold_tuning_long.json`** (F1 0.8773
at threshold 0.84). Quoted in the report §L, README, EXECUTIVE_SUMMARY, deck, and the
generalization figure.

**4. Which model checkpoint generated each result?**

| Result | Threshold | Checkpoint |
|---|---|---|
| val F1 **0.858** | — | `best_model.pth` (epoch 207) |
| test F1 **0.8625** | 0.50 | `best_model.pth` (epoch 207) |
| test F1 **0.8773** | 0.84 (tuned) | `best_model.pth` (epoch 207) |
| val F1 0.8229 (old) | — | `best_model_100ep.pth` (epoch 99) |
| test F1 0.8279 (old) | 0.50 | `best_model_100ep.pth` (epoch 99) |
| test F1 0.8536 (old, tuned) | tuned | `best_model_100ep.pth` (epoch 99) |

**5. Which checkpoint is currently loaded by the demo?**
**`demo/model_weights.pth`** (fingerprint `fc02c72b4638` = identical to `best_model.pth`,
epoch 207). `demo/app.py` loads `model_weights.pth` first, falling back to
`outputs/checkpoints/best_model.pth` — both are the epoch-207 model. ✅

**6. Which checkpoint is currently referenced by the report?**
**`best_model.pth` (epoch 207)** — header, §10 headline, §L, and the repository-map row.
(Historical Sections J–K describe ablations run earlier, *when* `best_model.pth` was the
epoch-99 checkpoint that is now archived as `best_model_100ep.pth`; those are clearly fenced
as historical and their qualitative conclusions are threshold/normalization findings, not the
final F1.) ✅

**7. Which checkpoint is currently referenced by the presentation?**
**Epoch-207 model** — the deck states *"F1 = 0.877 at the validation-tuned threshold (0.84),
≥ published FaultSeg3D 0.87 · 207-epoch model, early-stopped at 232"*
(`Seismic_Fault_Detection_Presentation.html`, slides 8 & 13). ✅

---

## Master mapping table (checkpoint → val F1 → test F1 → threshold → locations)

| Checkpoint | Epoch | Val F1 | Test F1 | Threshold | Fingerprint | Status | Referenced by |
|---|---|---|---|---|---|---|---|
| **`outputs/checkpoints/best_model.pth`** | **207** | **0.858** | **0.8625** / **0.8773** | 0.50 / 0.84 | `fc02c72b4638` | ✅ **OFFICIAL FINAL** | report, README, deck, demo, executive summary, evidence pkg |
| `demo/model_weights.pth` | 207 (export) | 0.858 | 0.8625 / 0.8773 | 0.50 / 0.84 | `fc02c72b4638` | ✅ Current (demo) | `demo/app.py` |
| `outputs/checkpoints/best_model_100ep.pth` | 99 | 0.8229 | 0.8279 / 0.8536 | 0.50 / tuned | `3d3c1b956a05` | 🗄️ Historical backup | report historical §B/§C/§10/§J–K only |

---

## ✅ The official final defense result

> **Model:** `outputs/checkpoints/best_model.pth` — **epoch 207**, validation **F1 0.858**.
> **Synthetic held-out test:** **F1 0.8625 at threshold 0.5**, **F1 0.8773 at the
> validation-tuned threshold 0.84** — **meets the published FaultSeg3D benchmark (≈ 0.87)**.
>
> **"F1 ≈ 0.82" is obsolete** (epoch-99 `best_model_100ep.pth`) and should be replaced wherever
> it still appears in any personal/local notes.

*Verification method: `experiments/_verify_ckpts.py` (loads each checkpoint, prints
`epoch`/`val_F1`/`config`, and an md5 of the sorted `state_dict`). Cross-checked against
`outputs/test_metrics_per_volume.csv` and `outputs/threshold_tuning_long.json`.*
