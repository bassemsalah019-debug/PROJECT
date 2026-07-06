# Defense-Day Checklist — One Page

**Project:** 3D Seismic Fault Detection with Deep Learning · **Model:** epoch 207 ·
**Memorize:** test F1 **0.8625 / 0.8773 tuned** (meets 0.87) · val F1 **0.858** · **6.47 M**
params · split **160/20/20** · F3 **651×951×462** · real-data threshold **0.25** · F3/Penobscot
coherence **0.937 / 0.987**.

---

## 1. Files to Open (pre-load before entering the room — offline)

- [ ] **Deck:** `Seismic_Fault_Detection_Presentation.pptx` (16 slides) — *this* deck, not
      `FaultSeg3D_Presentation.pptx`.
- [ ] **Demo app:** `demo/app.py` running locally (GPU warmed up, model loaded once).
- [ ] **Demo fallback:** `demo/sample_output_slices.png` + `demo/sample_output_3d.html` open
      in tabs.
- [ ] **Headline figures:** `outputs/figures/` → `training_curves.png`,
      `test_metrics_bar.png`, `threshold_2d_grid.png`, `penobscot_vs_f3.png`.
- [ ] **Backstops (minimized):** `FINAL_PROJECT_REPORT.md`, `DEFENSE_QA.md`,
      `outputs/penobscot_eval.json`, `outputs/threshold_sensitivity.json`.
- [ ] Laptop charged + charger; HDMI/adapter tested; screen mirroring confirmed.

## 2. Presentation Order (≈ 13–15 min — follow `DEFENSE_SCRIPT.md`)

1. Title (1) → 2. Pipeline (2) → 3–5. Data / Preprocessing / Splitting →
6. **3D U-Net** → 7. Loss → 8. **Training (epoch 207)** → 9. **Evaluation (F1 0.877)** →
10. Inference → 11. Visualization → 12. **Demo/Deliverables** →
13. **Performance Summary (0.877 / 0.937 / 0.987)** → 14. **Threshold Sensitivity** →
15. Conclusions → 16. Thank You.

> Must-keep if short on time: **6, 9, 13, 14.** Compress 4, 7, 11 to one sentence each.

## 3. Demo Order (do it live on slide 12 — or play the fallback)

1. Launch app → show the upload box. 2. Upload the **pre-staged** small/real volume (don't
   pick a fresh huge file live). 3. Show the **2D overlay**. 4. Open the **interactive 3D**
   fault cloud. 5. **Move the threshold slider** 0.5 → 0.25 and narrate: "lower threshold
   recovers the connecting voxels — coherent surfaces, not noise." 6. Note runtime (F3 ~24 s
   / Penobscot ~33 s) and that **output shape = input shape**.

> If the live demo misbehaves: **switch to the fallback images immediately**, say
> "here's a pre-run example," and move on. Never debug live.

## 4. Backup Materials (have ready, open only if asked)

- **AdaBN negative result:** `outputs/adabn_comparison.json` + `f3_adabn_summary.png`.
- **Per-volume proof:** `outputs/test_metrics_per_volume.csv` (F1 spread 0.726–0.871).
- **Tuning evidence:** `outputs/threshold_tuning_long.json` (0.877 @0.84).
- **Hard-question answers:** `DEFENSE_QA.md` (Hard Committee Questions section).
- **Honest self-assessment:** `PROJECT_STRENGTH_ASSESSMENT.md` (if asked about weaknesses).

## 5. Common Mistakes to Avoid

- ❌ **Don't claim a real-data F1.** F3/Penobscot are unlabeled → say "coherent, plausible,
  reproducible across two surveys," and name **Thebe** as the fix.
- ❌ **Don't quote old numbers** (0.83 / "95% of benchmark" / epoch 99). Current: **0.877
  meets 0.87**, **epoch 207**.
- ❌ **Don't open superseded files** — `FaultSeg3D_Presentation.pptx`, `PRESENTATION.md`,
  `SLIDE_DECK.md`, `*_READINESS.md`, `TRAINING_*.md`, `QUICK_START.md`,
  `project_analysis.md`.
- ❌ **Don't call 0.25 cherry-picked** when challenged — it's from a *systematic sweep*; the
  conclusion holds across the whole range; you also report the 0.5 numbers.
- ❌ **Don't debug the demo live** — use the fallback images.
- ❌ **Don't over-claim novelty** — "faithful reproduction + threshold study + 2nd-survey
  generalization + honest AdaBN negative result + deployed app." Own the scope.
- ❌ **Don't hide the limitation** — state it first (no quantitative real-data F1), then the
  fix. Pre-empting it defuses the toughest question.
- ✅ **Do** lead each answer with one confident sentence, then elaborate only if pressed.
- ✅ **Do** keep water nearby, breathe, and pause before answering hard questions.

---
*Consistency verified 2026-06-18 — see `FINAL_CONSISTENCY_AUDIT.md`. All defense-day
materials match the promoted epoch-207 model.*
