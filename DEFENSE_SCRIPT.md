# Defense Script — Slide-by-Slide Presentation Guide

**Graduation Project: 3D Seismic Fault Detection with Deep Learning**
**Deck:** `Seismic_Fault_Detection_Presentation.pptx` (16 slides)
**Target:** 10–15 minute defense. Budget ~45–60 s per content slide; the timing column is
the cumulative clock.

**How to use this:** each slide has **SAY** (the spoken script — say it almost verbatim),
**EMPHASIZE** (the one point that must land), and **FOLLOW-UPS** (likely questions + short
answers). Full answers live in `DEFENSE_QA.md`.

**Three sentences to memorize cold (your anchors):**
1. "We reproduce FaultSeg3D and **match the published accuracy — F1 0.877** — on a held-out
   synthetic test set."
2. "On two independent real surveys the model produces **coherent, plausible faults**
   (coherence 0.94 and 0.99) with **zero fine-tuning**."
3. "We're **honest about the one gap** — no quantitative real-data F1 — and we name the fix:
   the labeled Thebe dataset."

---

## Slide 1 — Title
*(~0:30)*

**SAY:** "Good [morning]. My project is 3D seismic fault detection with deep learning. The
goal: automatically find geological faults inside a 3D seismic volume — a task done manually
today over weeks — using a 3D U-Net trained entirely on synthetic data, and then test how
well it transfers to real field surveys."

**EMPHASIZE:** This is a *3D* segmentation problem solved by *synthetic-to-real* transfer.

**FOLLOW-UPS:**
- *"What's a fault, in one sentence?"* → A fracture where rock on one side has slipped
  relative to the other; in seismic it's a break that interrupts the layer reflections.
- *"Why does it matter?"* → Faults seal or leak reservoirs (oil, gas, CO₂ storage) and are
  earthquake hazards — mapping them is fundamental.

---

## Slide 2 — Pipeline Overview
*(~1:30)*

**SAY:** "Here's the whole pipeline end-to-end: load a seismic cube, preprocess it, split
synthetic data for training, train a 3D U-Net, evaluate it, run sliding-window inference on
full volumes, visualize the faults in 2D and 3D, and finally serve it all through a web app.
I'll walk each stage."

**EMPHASIZE:** It's a *complete* system — data to deployment — not just a model.

**FOLLOW-UPS:**
- *"Which stage was hardest?"* → Diagnosing real-data under-detection; the threshold study
  showed it was a threshold + domain-gap effect, not a broken model.

---

## Slide 3 — Data Loading
*(~2:30)*

**SAY:** "Three datasets. FaultSeg3D synthetic volumes — 200 of them, with perfect fault
labels — are our training source. Then two real surveys for generalization: F3 from the
North Sea, 651×951×462, and Penobscot from offshore Nova Scotia, 601×481×1501. Real surveys
are loaded with a geometry-robust SEG-Y/HDF5 reader that handles irregular survey shapes."

**EMPHASIZE:** Only synthetic data has fault labels — that single fact drives the whole
methodology.

**FOLLOW-UPS:**
- *"Why synthetic at all?"* → Real seismic has no dense fault labels; hand-labeling a 3D cube
  is infeasible. Synthetic gives perfect labels for free.
- *"Is F3 the same survey the paper used?"* → Yes — deliberately, so we can compare transfer
  behavior on familiar ground.

---

## Slide 4 — Preprocessing
*(~3:30)*

**SAY:** "Every volume — synthetic and real — goes through identical per-patch z-score
normalization. This matters because real and synthetic amplitudes are on completely
different scales; the domain gap, measured by kurtosis, runs from 1.1 for synthetic up to
35.9 for Penobscot. Matching the normalization is what lets a synthetic-trained model see
real data at all."

**EMPHASIZE:** *Identical* normalization train and test = the key enabler of zero-shot
transfer. Fixing a normalization mismatch was an early, important bug fix.

**FOLLOW-UPS:**
- *"What is kurtosis here?"* → A simple measure of how heavy-tailed/spiky the amplitudes are;
  real data is far spikier than synthetic.
- *"Why per-patch and not whole-volume?"* → It matches how the model was trained (on 128³
  patches) and keeps statistics local and consistent.

---

## Slide 5 — Data Splitting
*(~4:15)*

**SAY:** "The 200 synthetic volumes are split with a fixed seed — 42 — into 160 training, 20
validation, and 20 test. The 20 test volumes are never touched during training or model
selection, so they're our honest accuracy number."

**EMPHASIZE:** Held-out test + fixed seed = reproducible and not over-fit.

**FOLLOW-UPS:**
- *"Did you ever tune on the test set?"* → No — tuning was on validation; test is reported
  once. That's why test F1 ≥ validation F1 is meaningful.

---

## Slide 6 — 3D U-Net Architecture
*(~5:15)*

**SAY:** "The model is the FaultSeg3D 3D U-Net — an encoder-decoder with skip connections.
Encoder widths 16, 32, 64, 128, bottleneck 256, BatchNorm and ReLU throughout, and a sigmoid
head that outputs a per-voxel fault probability. About 6.5 million parameters — small enough
to train on one 16 GB GPU. It's 3D because faults are 3D surfaces; the skip connections give
us voxel-precise localization of thin surfaces."

**EMPHASIZE:** 3D (not 2D) + per-voxel segmentation (not classification/boxes) + small &
efficient.

**FOLLOW-UPS:**
- *"Why not a Transformer / YOLO / plain CNN?"* → Faults are thin surfaces needing a per-voxel
  label — that's segmentation (U-Net), not boxes (YOLO) or one-label-per-image (CNN).
  Transformers are memory-hungry on 128³ and unnecessary to match the benchmark.
- *"What do the filters learn?"* → Reflector terminations/offsets — discontinuities cutting
  across layering — which is why it transfers across amplitude scales.

---

## Slide 7 — Loss Function
*(~6:00)*

**SAY:** "Faults are a tiny fraction of voxels, so a naive loss just predicts 'no fault'
everywhere. We use BCEDice — half weighted binary cross-entropy with a positive-class weight
of 10, half one-minus-Dice. The pos-weight and the Dice term both directly fight the class
imbalance."

**EMPHASIZE:** The loss is specifically engineered for extreme class imbalance.

**FOLLOW-UPS:**
- *"Why Dice and BCE together?"* → BCE gives stable gradients; Dice directly optimizes
  overlap of the rare positive class. Together they balance stability and the right
  objective.

---

## Slide 8 — Training
*(~7:00)*

**SAY:** "Adam at 1e-4, ReduceLROnPlateau on validation F1, early stopping with patience 25,
about 80 seconds an epoch. We ran 300 epochs; it early-stopped at 232, and the best
validation checkpoint was epoch 207 — validation F1 0.858. That's the model we promoted. An
earlier 100-epoch run reached only 0.823 because it was still improving when it stopped — it
was under-trained, which is exactly why we trained longer."

**EMPHASIZE:** We promote the *best-validation* checkpoint (207), and the improvement over
the first run was real (longer training + normalization fix). No overfitting.

**FOLLOW-UPS:**
- *"How do you know there's no overfitting?"* → Validation tracks training and **test F1 ≥
  validation F1** — impossible if it memorized.
- *"Why epoch 207 specifically?"* → It's the peak validation epoch; it sits well before the
  early-stop at 232, so it's a true peak, not an edge effect.

---

## Slide 9 — Evaluation
*(~8:15)*

**SAY:** "On the held-out synthetic test set we get F1 0.8625 at threshold 0.5, and 0.8773
when we tune the threshold — which **matches the published FaultSeg3D number of about 0.87**.
Precision and recall are 0.79 and 0.95 at 0.5: the model is recall-heavy, catching almost all
faults, and tuning trades a little recall for precision. For the real surveys, which have no
labels, we can't compute F1 — so we use coherent_fraction, the share of detected voxels that
form large connected surfaces rather than isolated noise."

**EMPHASIZE:** We **match the published accuracy** on labeled data; on unlabeled real data we
use an honest, clearly-labeled proxy.

**FOLLOW-UPS:**
- *"Explain F1/IoU/precision/recall simply."* → Precision = of what we called fault, how much
  really is; recall = of all real faults, how many we found; F1 = their balance; IoU = strict
  overlap.
- *"Isn't coherent_fraction weak?"* → Yes, it's a plausibility proxy, not accuracy — and we
  say so. The real fix is labeled real data (Thebe).

---

## Slide 10 — Inference
*(~9:30)*

**SAY:** "Real volumes are far bigger than 128³, so we tile them into overlapping 128³
patches, normalize and run each one, then stitch with Gaussian-weighted blending so there are
no seams. With mixed precision, a full F3 cube runs in about 24 seconds, Penobscot in 33,
peaking at only 4.3 GB of GPU memory — and the output is always the same shape as the input."

**EMPHASIZE:** Whole-survey inference in seconds, seamless tiling, shape-preserving.

**FOLLOW-UPS:**
- *"Why Gaussian blending?"* → Naive tiling leaves visible seams at patch borders; Gaussian
  weighting blends overlaps smoothly.
- *"What's mixed precision?"* → Half-precision where safe — less memory and time, no accuracy
  loss.

---

## Slide 11 — Visualization
*(~10:30)*

**SAY:** "We visualize results as 2D overlays on inlines, crosslines and timeslices, and as
interactive 3D fault clouds. This is also where you see the real-data behavior: faults show
up as continuous, dipping surfaces aligned with the breaks in the layering — the morphology
of real faults, not random specks."

**EMPHASIZE:** The 3D views show *coherent geological surfaces*, the qualitative backbone of
the real-data claim.

**FOLLOW-UPS:**
- *"Could these be horizons, not faults?"* → No — horizons are horizontal/continuous; the net
  fires on near-vertical discontinuities cutting across layers.

---

## Slide 12 — Deliverables / Demo
*(~11:15)*

**SAY:** "Everything is wrapped in a Gradio web app. A user uploads any seismic volume —
.npy or SEG-Y, any size — and gets faults back: 2D overlays plus an interactive 3D view, with
threshold and slice sliders. Same preprocessing as the pipeline, so results match. It's
Hugging Face Spaces-ready."
*(If running live: switch to the app, upload the prepared volume, move the threshold slider.)*

**EMPHASIZE:** A real, deployable product that accepts arbitrary real volumes — not a
notebook.

**FOLLOW-UPS:**
- *"Can it really take arbitrary SEG-Y?"* → Yes, validated from a 96³ cube up to full F3; it
  auto-tiles.
- *(If demo fails)* → Fall back to `demo/sample_output_slices.png` and the saved 3D HTML.

---

## Slide 13 — Performance Summary
*(~12:15)*

**SAY:** "To summarize the numbers: synthetic test F1 0.877, matching the paper. F3 — North
Sea — coherent_fraction 0.937 at our operating threshold. Penobscot — Nova Scotia — 0.987,
even higher, on a completely independent survey. Two real surveys, same coherent signature,
zero fine-tuning. That's the generalization result."

**EMPHASIZE:** One slide, three numbers: **0.877 synthetic / 0.937 F3 / 0.987 Penobscot.**

**FOLLOW-UPS:**
- *"Why is Penobscot more coherent but the model less confident there?"* → Bigger domain gap
  (kurtosis 35.9) → lower confidence, but the detections it does make are cleaner.

---

## Slide 14 — Threshold Sensitivity
*(~13:15)*

**SAY:** "This addresses the obvious objection: on real data the faults can look
disconnected. We ran a systematic threshold sweep from 0.15 to 0.50. As the threshold drops,
the largest connected fault component grows about nine-fold, while coherence stays above
0.95 throughout. So the disconnection is a *threshold artifact* — high thresholds prune the
faint connecting voxels — not a model failure. We operate at 0.25 for real data, versus 0.5
for the in-distribution synthetic benchmark, because the model is under-confident
out-of-distribution."

**EMPHASIZE:** "Disconnected faults" is explained and quantified — it's a threshold artifact,
and 0.25 comes from a systematic sweep, not from cherry-picking.

**FOLLOW-UPS:**
- *"Isn't 0.25 cherry-picked?"* → No — it's from a full sweep; the conclusion holds across the
  whole range; and we report the unflattering 0.5 numbers too.
- *"Why is the model under-confident on real data?"* → The domain gap — real amplitudes are
  far heavier-tailed than training data, so it hedges with lower probabilities. It's a
  calibration issue, fixable by fine-tuning.

---

## Slide 15 — Conclusions
*(~14:15)*

**SAY:** "In conclusion: we reproduced FaultSeg3D and matched its published accuracy, showed
coherent generalization to two independent real surveys with no fine-tuning, explained the
real-data behavior with a threshold study, reported an honest negative result on AdaBN, and
delivered a working web app. The one real limitation is that real surveys are unlabeled, so
we have no quantitative real-data F1 — and the clear next step is the Thebe dataset, which
has dense real fault labels, to close exactly that gap."

**EMPHASIZE:** Strong, complete, honest. State the limitation *yourself* before they do — it
defuses the toughest question.

**FOLLOW-UPS:**
- *"What's your actual contribution beyond the paper?"* → A faithful reproducible baseline
  plus four extensions: the threshold study, the second-survey generalization study, the
  AdaBN negative result, and the deployable app.
- *"What would most improve it?"* → A quantitative real-data F1 via Thebe — full stop.

---

## Slide 16 — Thank You / Questions
*(~14:45)*

**SAY:** "Thank you — I'm happy to take questions."

**EMPHASIZE:** Calm, confident, concise. Use `DEFENSE_QA.md` answers; lead with the bold
one-liner, then elaborate only if pressed.

**Posture for Q&A:**
- If you don't know, say so and reason aloud — don't bluff.
- Never claim a real-data F1. Bound every real-data statement to "coherent, plausible,
  reproducible across two surveys."
- Treat the limitation questions as gifts — you've already prepared the best answers to them.

---

## Timing Cheat-Sheet

| Block | Slides | Target time |
|---|---|---|
| Intro & problem | 1–2 | ~1.5 min |
| Data & preprocessing | 3–5 | ~2.75 min |
| Model, loss, training | 6–8 | ~3 min |
| Evaluation & inference | 9–10 | ~2 min |
| Viz, demo, results | 11–13 | ~3 min |
| Threshold study & conclusions | 14–16 | ~2.5 min |
| **Total** | **16** | **~13–15 min** |

**If running long:** compress slides 4, 7, and 11 to one sentence each — the must-keep
slides are 6 (architecture), 9 (results), 13 (summary), and 14 (threshold study).
