# Final Consistency Audit — Documentation & Presentation Materials

**Project:** 3D Seismic Fault Detection with Deep Learning
**Audit date:** 2026-06-18 · **Scope:** documentation & presentation only (no weights,
code logic, experiments, or results modified)
**Reference (final promoted state):** model = **epoch 207** (`best_model.pth`), val F1
**0.858**; synthetic test F1 **0.8625 @0.5 / 0.8773 tuned** (meets published 0.87); real-data
operating threshold **0.25**; F3 coherent_fraction **0.937**, Penobscot **0.987**; ~6.47 M
params.

---

## 1. What This Audit Checked

A repo-wide search for pre-promotion values across all documentation:
- F1 metrics `0.82`, `0.8229`, `0.8279`, `0.83`, `0.8536`, `0.849`, `0.854`
- `epoch 99`, `99/100`, `100 epochs`, `100-epoch`, `patience=20`
- `95%` / `95 percent` / `ninety-five` ("of benchmark")
- `threshold 0.5` recommended as the **field/real-data** operating point
- Any other pre-promotion / pre-300-epoch metric presented as a *current* claim

(`node_modules/` matches — e.g. pako README "±0.82%" — are third-party and irrelevant;
excluded.)

## 2. Files Checked

| File | Type | Result |
|---|---|---|
| `README.md` | Public-facing | ✏️ **Corrected** (training spec) + ➕ Results section added |
| `Seismic_Fault_Detection_Presentation.html` | Public-facing deck (mirror) | ✅ **Clean** — F1 0.86/0.877, epoch 207, meets 0.87 (lines 946–968, 1235, 1254) |
| `Seismic_Fault_Detection_Presentation.pptx` | Public-facing deck | ✅ Consistent — generated from the same source as the verified HTML |
| `FINAL_PROJECT_REPORT.md` | Master report | ✏️ **Corrected** (3 targeted fixes; see §4) — header/§10/§L already final |
| `EXECUTIVE_SUMMARY.md` | Defense doc | ✅ Clean (only historical mention: "epoch 99 backup", correctly labeled) |
| `DEFENSE_QA.md` | Defense doc | ✏️ **Corrected** (D9 augmentation answer) — other 0.8229 mentions are correct historical context |
| `DEFENSE_SCRIPT.md` | Defense doc | ✅ Clean (the "0.823" is correctly the *earlier-run* contrast) |
| `REVIEWER_CHECKLIST.md` | Defense doc | ✅ Clean (0.8229 / 0.83 only in stale-file flags & historical-backup rows) |
| `PROJECT_STRENGTH_ASSESSMENT.md` | Defense doc | ✅ Clean |
| `VALIDATION_REPORT.md` | Current | ✅ Clean — "87–95% of detected voxels" = *coherence*, not the benchmark % |
| `DEFENSE_DEMO_GUIDE.md` | Current | ✅ Clean |
| `DEPLOYMENT_PLAN.md` | Current | ✅ Clean |
| `DATASET_EVALUATION_PLAN.md` | Current | ✅ Clean |
| `PRESENTATION.md` | Superseded draft | 🏷️ **Stale banner added** (left historical) |
| `SLIDE_DECK.md` | Superseded draft | 🏷️ **Stale banner added** (left historical) |
| `FINAL_READINESS.md` | Superseded draft | 🗄️ Left historical (internal; flagged in REVIEWER_CHECKLIST) |
| `PROJECT_READINESS.md` | Superseded draft | 🗄️ Left historical |
| `TRAINING_GUIDE.md` / `TRAINING_COMMANDS.md` | Superseded draft | 🗄️ Left historical |
| `QUICK_START.md` | Superseded draft | 🗄️ Left historical |
| `project_analysis.md` | Superseded draft | 🗄️ Left historical |
| `FaultSeg3D_Presentation.pptx` | Superseded deck | 🗄️ Left historical (do not present) |
| `demo/README.md` | Public-facing | ✅ Clean (no stale metrics) |

## 3. Outdated Values Found

| # | File:line (pre-edit) | Outdated value | Class |
|---|---|---|---|
| 1 | `README.md:59` | "Epochs: 100 … patience=20" | Stale model/training spec |
| 2 | `FINAL_PROJECT_REPORT.md:105` | "**Final** trained model (epoch 99, val F1 = 0.8229)" | Stale **current** claim (factually wrong: `best_model.pth` is epoch 207) |
| 3 | `FINAL_PROJECT_REPORT.md:745-746` | "Memorize five numbers: **0.8279** (test F1), **0.8229** (val F1)" | Stale **actionable** defense instruction |
| 4 | `FINAL_PROJECT_REPORT.md` §F–G (≈ lines 755–1060) | Old 5/10/15-min scripts, slide content, speaker notes, elevator pitch: "F1 0.83 / 95% of benchmark / 100 epochs / 2 hours" + references `FaultSeg3D_Presentation.pptx` | Superseded presentation appendix |
| 5 | `DEFENSE_QA.md` D9 | "augmentation … wasn't needed" (implied none used) | Internal inconsistency (code uses flips/rot90/noise) |
| 6 | `PRESENTATION.md`, `SLIDE_DECK.md` | Old-model figures throughout | Superseded drafts |

## 4. Corrections Applied

1. **`README.md`** — training spec updated to "up to 300 epochs, early-stop patience 25,
   promoted checkpoint epoch 207 (run early-stopped 232); 100-epoch run preserved as
   `best_model_100ep.pth`"; seed 42 noted. **Added a "Results (Final — Promoted Model)"
   section**: synthetic test table (F1 0.8625 / 0.8773), the 0.877-meets-0.87 statement,
   val F1 0.858, and a zero-shot transfer table (F3 0.937, Penobscot 0.987) with the 0.25
   operating-threshold rationale.
2. **`FINAL_PROJECT_REPORT.md:105`** — repository-map row corrected: `best_model.pth` →
   **promoted epoch 207, val F1 0.858**; added a separate row for `best_model_100ep.pth`
   (epoch 99) as the historical backup.
3. **`FINAL_PROJECT_REPORT.md` "five numbers"** — updated to the promoted figures
   (0.8625 / 0.8773 test, 0.858 val) + real-data threshold 0.25, so defense rehearsal
   memorizes the correct numbers.
4. **`FINAL_PROJECT_REPORT.md` Section F** — inserted a ⚠️ **SUPERSEDED** banner before the
   embedded presentation package (Sections F–G), pointing to the current 16-slide deck +
   `DEFENSE_SCRIPT.md` / `EXECUTIVE_SUMMARY.md` / `DEFENSE_QA.md`, and stating that any
   "0.83 / 95% / 100-epoch" figures within reflect the original model and are superseded by
   the epoch-207 results.
5. **`DEFENSE_QA.md` D9** — corrected to state augmentation **is** used (random flips, 90°
   rotation, Gaussian noise), matching `src/dataset.py` and the README.
6. **`PRESENTATION.md`, `SLIDE_DECK.md`** — ⚠️ **SUPERSEDED — DO NOT USE FOR THE DEFENSE**
   banner added at the top of each, with a pointer to the current deck/script and the final
   numbers.

## 5. Files Intentionally Left Historical (not edited)

- **`FINAL_PROJECT_REPORT.md` Sections B, C, J, K** and **§10's retained original-run
  block.** The report header's "Update note" and the §10 "Headline (promoted model)" note
  already frame these as analyses of the *original 100-epoch checkpoint*. The 0.8279 /
  0.8229 / "95% of benchmark" inside them are **historically accurate for that checkpoint**
  and are clearly labeled as such — editing them would corrupt the documented
  before/after improvement story. Left as-is by design.
- **`best_model_100ep.pth`** narrative everywhere — correctly described as the preserved
  under-trained backup (epoch 99). Not a stale claim; it's provenance.
- **Superseded drafts** `FINAL_READINESS.md`, `PROJECT_READINESS.md`, `TRAINING_GUIDE.md`,
  `TRAINING_COMMANDS.md`, `QUICK_START.md`, `project_analysis.md`,
  `FaultSeg3D_Presentation.pptx` — retained for provenance, already routed away from in
  `REVIEWER_CHECKLIST.md`. Not edited (superseded by current docs; editing adds risk, not
  value). PRESENTATION.md / SLIDE_DECK.md additionally got an explicit stale banner because
  their names make them the most likely to be opened by mistake.

## 6. Specific Claims Verified

- **"threshold 0.5 recommended as the field operating point"** — **NOT found anywhere.**
  0.5 appears only as the *synthetic-benchmark* threshold (correct), and the report
  explicitly states 0.5 is *too strict for field use* (§B.2). The real-data operating
  threshold is uniformly **0.25** across all current docs. ✅
- **Benchmark statement** — all current materials say the **tuned F1 0.877 meets/exceeds
  the published 0.87**; the old "95% of (i.e., short of) the benchmark" framing survives
  only inside the historical/original-model sections. ✅
- **"finds 95% of fault voxels"** (HTML deck line 963; VALIDATION_REPORT) — this is
  **recall** (0.9465 ≈ 95%), a correct statement, not the stale benchmark-proximity claim. ✅
- **Model version** — `best_model.pth` is consistently the promoted **epoch 207** in all
  current docs after this audit. ✅

## 7. Confirmation

> ✅ **All public-facing materials are consistent with the final promoted model (epoch 207).**
>
> The current presentation deck (`Seismic_Fault_Detection_Presentation.pptx` / `.html`),
> `README.md`, `EXECUTIVE_SUMMARY.md`, `DEFENSE_QA.md`, `DEFENSE_SCRIPT.md`,
> `REVIEWER_CHECKLIST.md`, `PROJECT_STRENGTH_ASSESSMENT.md`, and the current claims in
> `FINAL_PROJECT_REPORT.md` all report: test F1 **0.8625 / 0.8773 (tuned)**, val F1
> **0.858**, promoted **epoch 207**, real-data operating threshold **0.25**, and F3 / Penobscot
> coherence **0.937 / 0.987**.
>
> Pre-promotion numbers (0.8279 / 0.8229 / "95% of benchmark" / epoch 99 / 100 epochs) now
> appear **only** inside clearly-labeled historical sections or superseded drafts that carry
> stale banners and are routed away from in `REVIEWER_CHECKLIST.md`. No public-facing or
> defense-day artifact presents a pre-promotion number as a current result.
>
> No model weights, code logic, experiments, or results were modified — documentation-only.
