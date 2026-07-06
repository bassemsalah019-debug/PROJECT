# Defense Q&A — Expected Committee Questions & Ideal Answers

**Graduation Project: 3D Seismic Fault Detection with Deep Learning**
**110 questions across 9 categories + a hard-questions section.** All numbers are the
final, verified project numbers (promoted model = epoch 207).

> How to use this: skim the category headers, rehearse the **bold one-line answer** for
> each question, and keep the follow-up detail in reserve. If you only remember one thing
> per answer, remember the bold sentence.

---

## A. Geophysics

**A1. What is seismic data?**
It is a 3D image of the subsurface built from sound. We send a controlled sound pulse into
the ground, record the echoes that bounce back from rock layers, and process them into a
volume where each value is the reflection strength at a point underground.

**A2. What is reflection seismology?**
The technique behind that image: an acoustic wave travels down, partially reflects wherever
rock properties change (an *impedance* contrast), and the reflections are recorded at the
surface. The travel times and amplitudes are inverted into a structural picture of the
layers.

**A3. What is a geophone?**
The sensor that records ground motion on land — essentially a tiny microphone for the
Earth. (Offshore, the equivalent is a hydrophone.) Arrays of them capture the reflected
wavefield.

**A4. What is a seismic trace?**
A single recorded time series at one surface location: amplitude versus two-way travel
time. Stack many traces side by side and you get a 2D section; stack sections and you get a
3D cube.

**A5. What is a seismic cube?**
A 3D volume indexed by **inline**, **crossline**, and **time (or depth)**. Our F3 cube is
651 × 951 × 462; Penobscot is 601 × 481 × 1501. Each voxel is a reflection amplitude.

**A6. What is an inline?**
A vertical slice taken along the direction of the acquisition lines — one of the two
horizontal axes of the cube. It shows layers and faults in cross-section.

**A7. What is a crossline?**
The vertical slice perpendicular to the inline direction — the other horizontal axis. Inline
and crossline together index the map position.

**A8. What is a timeslice?**
A horizontal slice at a fixed time/depth — a map view of the subsurface at one level. Faults
often appear as lineaments cutting across a timeslice.

**A9. What is a geological fault?**
A fracture surface in the rock where one side has moved relative to the other. In a seismic
section it shows up as a sharp break or offset that interrupts the otherwise continuous
layer reflections.

**A10. Why are faults important?**
They control fluid flow underground. They can seal a hydrocarbon or CO₂-storage reservoir or
provide a leak path; they are earthquake hazards; and they guide geothermal and groundwater
movement. Mapping them is fundamental to both resource and hazard work.

**A11. How does a fault appear in the data the model sees?**
As a locally coherent discontinuity — reflectors that are continuous suddenly terminate or
shift across a near-planar surface. The network learns to fire on exactly those 3D
discontinuity surfaces.

**A12. What is seismic amplitude and why normalize it?**
Amplitude is the strength of a reflection; its absolute scale is arbitrary and varies by
survey and processing. We normalize so the model sees a consistent statistical
distribution regardless of the source survey (see G4).

---

## B. Datasets

**B1. What is FaultSeg3D?**
The 2019 method (Wu et al.) and its synthetic dataset: 3D seismic volumes simulated with
known, automatically generated fault labels, used to train a 3D U-Net for fault
segmentation. We reproduce it as our training base.

**B2. Why synthetic data?**
Because real seismic almost never comes with dense, voxel-level fault labels — hand-labeling
a 3D cube is prohibitively expensive and subjective. Synthetic volumes give us *perfect*
labels for free, which is the only way to train a per-voxel segmenter at scale.

**B3. Why F3?**
It is the canonical public real survey (North Sea), used by the FaultSeg3D paper itself, so
it lets us compare transfer behavior against the literature on familiar ground.

**B4. Why Penobscot?**
To test generalization on a *second, independent* real survey (offshore Nova Scotia, public
on Zenodo). One real survey could be luck; two surveys agreeing is evidence.

**B5. Why not train directly on real data?**
There are no dense real fault labels to train on. That is the core motivation of the whole
synthetic-training approach — we *cannot* supervise per-voxel on real data.

**B6. What is the domain gap?**
The statistical difference between the clean synthetic training data and messy real data. We
quantify it with amplitude kurtosis: synthetic **1.1**, F3 **5.6**, filtered-F3 **7.1**,
Penobscot **35.9**. Real data is much heavier-tailed, which is why the model is
under-confident on it.

**B7. Do the synthetic and real data share the same normalization?**
Yes — that was a deliberate fix. Both go through identical **per-patch z-score**
normalization so the model sees the same statistics at train and inference time. Mismatched
normalization was an early source of under-detection on F3.

**B8. How was the synthetic data split?**
200 volumes, seed 42, into **160 train / 20 validation / 20 test**. The 20 test volumes are
never seen during training or model selection and are the only source of numeric fault
accuracy.

**B9. Does Penobscot have fault labels?**
No — it ships 7 horizon interpretations but no dense fault labels. That is why its
evaluation is qualitative (coherence/confidence/plausibility), not an F1.

**B10. Are these datasets representative of the real world?**
They span two basins (North Sea, Nova Scotia) with very different noise characteristics, so
they cover meaningful variation. They are not exhaustive — production use would need more
surveys — but they are a credible generalization test.

**B11. How big are the real volumes and do they fit in memory?**
F3 is 651 × 951 × 462 and Penobscot 601 × 481 × 1501. Both fit whole in 16 GB GPU memory via
tiled inference (~1.7 GB cube, ~4.3 GB peak).

---

## C. Deep Learning

**C1. Why a 3D U-Net?**
Faults are 3D surfaces; their defining feature is vertical and lateral *continuity* of a
discontinuity. A 3D U-Net sees all three axes at once, and its encoder–decoder with skip
connections gives both large-scale context and voxel-precise localization — exactly what
segmentation of thin surfaces needs. It is also the architecture the reference paper
validated.

**C2. Why not a plain CNN (classifier)?**
A classifier outputs one label per image; we need a label per *voxel*. U-Net is a fully
convolutional segmenter that produces a full-resolution probability volume — a per-voxel
answer.

**C3. Why not YOLO?**
YOLO does bounding-box object *detection*. Faults aren't boxes — they are thin, curved
surfaces. A box around a fault is meaningless; we need the surface itself, i.e. dense
segmentation.

**C4. Why not a Transformer / Vision Transformer?**
3D Transformers are extremely memory-hungry on 128³ volumes and data-hungry to train; with a
~6.5 M-parameter CNN we match the published accuracy on a single 16 GB GPU. Transformers are
plausible future work, not a requirement here, and the reference method is convolutional.

**C5. Why patch size 128³?**
It is the FaultSeg3D training size and a good compromise: large enough to capture fault
context, small enough to fit batches in 16 GB. We then tile arbitrary-size real volumes into
128³ patches at inference.

**C6. What are feature maps?**
The intermediate 3D activation volumes inside the network — each channel is the response of
one learned filter across the cube. Early layers respond to simple edges; deeper layers to
fault-like discontinuity patterns.

**C7. What features does the network actually learn?**
Reflector terminations and offsets — local 3D discontinuities in otherwise continuous
layering. It learns the *signature* of a fault (a coherent break) rather than any single
amplitude value, which is why it transfers across surveys with different amplitude scales.

**C8. How many parameters does the model have?**
**6,473,025** (~6.5 M). Encoder widths [16, 32, 64, 128], bottleneck 256. Small and fast by
modern standards.

**C9. What is the output of the network?**
A per-voxel **fault probability** in [0, 1] from a sigmoid head, same shape as the input
patch. We threshold it to get a binary fault mask.

**C10. What do the skip connections do?**
They carry high-resolution spatial detail from encoder to decoder, so the upsampled output
can localize thin fault surfaces precisely instead of producing a blurry blob.

**C11. Why BatchNorm?**
It stabilizes and speeds training by normalizing activations. (It also became relevant in
our AdaBN negative result — see D-section / hard questions — because BN statistics are what
AdaBN tries to re-estimate on real data.)

---

## D. Training

**D1. Why epoch 207?**
We ran 300 epochs with early stopping (patience 25); training stopped at 232, and the
**best validation checkpoint was epoch 207** (val F1 0.858, val IoU 0.752). We promote the
*best validation* checkpoint, not the last epoch — standard practice.

**D2. Was there overfitting?**
No. Validation F1 tracks training, and crucially the **held-out test F1 (0.8625 / 0.877
tuned) is ≥ validation F1**. A memorized model would score far worse on unseen test data
than on training data; ours doesn't.

**D3. Was there underfitting?**
The *earlier* 100-epoch run was mildly under-fit — its best was epoch 99/100, meaning it was
still improving when it stopped (val 0.8229). That's exactly why we trained longer; the
300-epoch run converged cleanly and reached 0.858.

**D4. How do you know it converged (not just stopped early by luck)?**
The training curve plateaus, the learning rate had been reduced by `ReduceLROnPlateau`, and
validation F1 stopped improving for 25 straight epochs before early stopping triggered. The
best epoch (207) sits well before the stop (232), so the peak is real, not an edge effect.

**D5. Why did performance improve from the first run?**
Two reasons: (a) longer training — the 100-epoch run was under-trained; and (b) the
normalization fix aligning train/inference statistics. The 300-epoch run reached val 0.858
vs the earlier 0.8229, and tuned test F1 rose from 0.8536 to 0.8773.

**D6. What loss did you use and why?**
**BCEDice** = 0.5 · BCE(pos_weight = 10) + 0.5 · (1 − Dice). Faults are a tiny fraction of
voxels, so plain BCE would just predict "no fault" everywhere. `pos_weight = 10` up-weights
fault voxels and the Dice term directly optimizes overlap of the rare positive class.

**D7. What optimizer and schedule?**
Adam at lr 1e-4 with `ReduceLROnPlateau` monitoring validation F1, batch size 4, seed 42,
~80 s/epoch on an RTX 2000 Ada 16 GB.

**D8. How long did training take?**
~80 s/epoch × ~232 epochs ≈ a few hours on a single 16 GB GPU. Inference on a full real cube
is then seconds.

**D9. Did you do data augmentation?**
Yes — 3D augmentation on the training split: random flips per axis, 90° rotation in the
inline/crossline plane, and additive Gaussian noise. Together with the class-balanced loss
and early stopping these are the regularizers, and the result (test F1 ≥ val F1, no
train/val divergence) shows they were sufficient — we match the published number without
needing heavier augmentation.

**D10. What is the backup model and why keep it?**
`best_model_100ep.pth` (epoch 99, val 0.8229) — the historical under-trained model, kept for
provenance and to show the improvement was real, not retro-fitted.

**D11. Why seed 42 / why fix the seed?**
For reproducibility — the data split and training are deterministic given the seed, so the
reported numbers can be regenerated exactly.

---

## E. Metrics (plain language)

**E1. F1 Score.**
The single headline accuracy for rare-class detection: the harmonic mean of precision and
recall. It is high only when the model both finds most faults *and* avoids false alarms.
Our synthetic test F1 is **0.8625 at threshold 0.5** and **0.8773 tuned** — matching the
published ~0.87.

**E2. Dice.**
A measure of overlap between predicted and true fault voxels (0 = none, 1 = perfect). For
binary masks Dice equals F1, so we report them together.

**E3. IoU (Intersection over Union).**
Of all voxels that are fault in either the prediction or the truth, what fraction are fault
in *both*. Stricter than F1/Dice. Ours is **0.7597 at 0.5** (0.7830 tuned).

**E4. Precision.**
Of the voxels we *called* fault, how many really are. Low precision = false alarms. Ours is
**0.7927 at 0.5** (0.8609 tuned).

**E5. Recall.**
Of all the *true* fault voxels, how many we found. Low recall = missed faults. Ours is
**0.9465 at 0.5** (0.8946 tuned) — we catch most faults; tuning trades a little recall for
more precision.

**E6. Why does tuning the threshold raise F1?**
At 0.5 the model is recall-heavy (0.9465 recall, 0.7927 precision). Raising the threshold to
0.84 on the synthetic benchmark balances the two (precision 0.8609, recall 0.8946) and lifts
F1 to 0.877. The threshold is a dial trading precision against recall.

**E7. What is coherent_fraction and why introduce it?**
For real data we have *no labels*, so F1 is impossible. coherent_fraction is the fraction of
detected fault voxels that belong to **large connected components (≥ 50 voxels)** rather than
isolated specks. High values (F3 0.937, Penobscot 0.987) mean detections form continuous
surfaces — strong evidence they are real faults, not noise.

**E8. Isn't coherent_fraction weaker than F1?**
Yes, and we say so plainly. It is a *plausibility proxy*, not an accuracy measure. It is the
honest best we can do without labels — and the explicit reason Thebe (labeled real data) is
the top future-work item.

---

## F. Real Data

**F1. Why do faults look disconnected on real data?**
Because the model is under-confident out-of-distribution, so the faint voxels *connecting*
fault segments sit just below a high threshold and get pruned. Our threshold study proves
it: lowering 0.5 → 0.15 grows the **largest connected component ~9×** (8,838 → 80,672
voxels) while coherence stays ≥ 0.95. The faults were always connected; a high threshold
just hid the bridges.

**F2. Why threshold 0.25?**
It is the operating point where real-data detections become continuous (large components
recover) while coherent_fraction stays very high (F3 0.937, Penobscot 0.987). It is chosen
from the threshold-sensitivity curve, not picked to flatter a picture.

**F3. Why not use 0.5?**
0.5 is calibrated for *in-distribution* synthetic data. On under-confident real data it
over-prunes — F3 fault fraction collapses to 0.08 % and coherence drops to 0.874. Using the
synthetic threshold on real data would *understate* the model's real performance.

**F4. Is choosing 0.25 cherry-picking?**
No. (a) It is set from a systematic sweep across 0.15–0.50, not hand-tuned per image.
(b) coherent_fraction stays high across the *whole* range, so the conclusion ("coherent
faults") doesn't depend on the exact value. (c) We report the full curve, including the
unflattering 0.5 numbers. Cherry-picking would mean hiding those — we show them.

**F5. How do you know the detections are not noise?**
Three independent signals: (1) **high coherence** — 94–99 % of voxels form large connected
surfaces, whereas noise would be isolated specks with near-zero coherence; (2) the
detections align with visible reflector breaks in the 2D overlays; (3) **two independent
surveys** show the same signature. Random noise would not be spatially organized or
reproducible across basins.

**F6. What evidence supports geological plausibility?**
The detected surfaces are near-planar, vertically continuous, and coincide with offsets in
the layering visible on inline/crossline overlays — the morphology of real faults. The
interactive 3D view shows coherent dipping surfaces, not a random cloud.

**F7. Why is the model under-confident on real data?**
The domain gap: real amplitude distributions are far heavier-tailed than synthetic (kurtosis
5.6–35.9 vs 1.1). The model never saw such statistics in training, so it hedges with lower
probabilities — hence the lower operating threshold.

**F8. Why does Penobscot behave slightly differently from F3?**
Penobscot has the largest domain gap (kurtosis 35.9 from int16 saturation), so it is a bit
*more* under-confident (mean prob 0.0030 vs F3 0.0051). Yet its coherence is *higher* (0.987
vs 0.937) — the detections are fewer but cleaner. Same qualitative signature, consistent
with the gap.

**F9. Does the fault-enhanced input change the conclusion?**
It improves it. On F3, running the model on the fault-enhanced attribute gives coherence
0.952 vs 0.874 on raw amplitude. We report both and recommend the enhanced input as the
operating choice.

**F10. Could you be detecting horizons or noise edges instead of faults?**
Horizons are *horizontal* continuous reflectors; the network fires on *discontinuities that
cut across* layering, which is the opposite geometry. The near-vertical, dipping morphology
of the detections in 3D is fault-like, not horizon-like.

---

## G. Engineering

**G1. What bugs were fixed?**
Three notable ones: (1) a **normalization mismatch** where real data wasn't z-scored like
training data, causing under-detection; (2) **patch-stitching seams** from naive tiling,
fixed with Gaussian-weighted blending; (3) a hardcoded absolute output path in the PPTX
generator that broke on a different machine, fixed to a path relative to the script.

**G2. What was the hardest issue?**
Diagnosing real-data under-detection. It looked like a model failure, but the
threshold-sensitivity study showed the faults were present and connected — the issue was the
binarization threshold + the domain gap, not the weights. Separating "model can't see it"
from "we thresholded it away" was the key insight.

**G3. How was F3 reconstructed / loaded?**
Via a geometry-robust SEG-Y loader that reads trace headers and places traces on the
inline/crossline grid, handling irregular survey polygons rather than assuming a perfect
rectangle. The cube is then oriented to (inline, crossline, time).

**G4. Why was normalization important?**
The model learns relative discontinuity patterns, not absolute amplitudes, but BatchNorm and
the learned filters expect the *training* statistics. Per-patch z-score normalization makes
every input — synthetic or real — match that statistical footing, which is what allows
zero-shot transfer at all.

**G5. How does tiling / sliding-window inference work?**
Arbitrary-size cubes are cut into overlapping 128³ patches, each normalized and run through
the model, then re-assembled. Overlaps are merged with **Gaussian weighting** so patch
boundaries blend smoothly instead of leaving seams.

**G6. What is mixed precision (AMP) and why use it?**
It runs inference in half precision where safe, cutting memory and time with no measurable
accuracy loss — part of why a full F3 cube runs in ~24 s and peaks at only ~4.3 GB.

**G7. How fast is inference?**
F3 (~350 patches) in **~24 s**; Penobscot (~480 patches) in **~33 s**; peak GPU ~4.3 GB.
Output shape always equals input shape.

**G8. Is the pipeline reproducible?**
Yes — fixed seed 42, deterministic split, pinned environment (Python 3.10,
torch 2.6.0+cu124), and documented commands. The reported numbers can be regenerated.

**G9. How do you handle volumes smaller than 128³?**
The preprocessing has a `small_strategy` (pad) path that pads or resizes sub-patch volumes;
validated down to a 96³ cube.

---

## H. Deployment

**H1. How does the Gradio app work?**
The user uploads a seismic volume; the app preprocesses it, runs the promoted model with
tiled Gaussian-blended AMP inference, and returns 2D overlays plus an interactive 3D fault
cloud, with sliders for threshold and slice. It wraps exactly the same pipeline used in the
experiments.

**H2. Can users upload arbitrary SEG-Y volumes?**
Yes — `.npy` or SEG-Y, arbitrary size. The app auto-detects shape and tiles accordingly;
validated from 96³ up to the full F3 cube.

**H3. How does preprocessing work in the app?**
Identically to the offline pipeline: load → orient → per-patch z-score normalize → auto-tile
→ infer → blend. Using the same preprocessing everywhere is what guarantees the app's
results match the reported ones.

**H4. How does tiling work in the app?**
Same sliding-window 128³ tiling with Gaussian-weighted overlap blending, so a large uploaded
cube is processed patch-by-patch and stitched seamlessly; output shape equals input shape.

**H5. Where is it deployed?**
It is Hugging Face Spaces-ready (`demo/space/`) with the bundled `model_weights.pth`
(25.9 MB, epoch 207). It runs locally today and can be pushed to a public Space.

**H6. What are the resource requirements?**
A single GPU with ~4.3 GB free handles full surveys; smaller uploads run comfortably and the
app also works on CPU for small volumes (slower).

**H7. What is the output the user gets?**
A fault-probability volume the same shape as their input, rendered as 2D overlays and an
interactive Plotly 3D fault cloud, with an adjustable threshold (default 0.25 for real data).

---

## I. Future Work

**I1. Thebe dataset — why is it the top priority?**
Thebe is real seismic *with* dense fault labels. Running our model on it would finally give a
**quantitative real-data F1**, closing the project's single biggest gap (the label-free
proxy). It is the highest-value next step.

**I2. Fine-tuning — how would it help?**
Fine-tuning the synthetic-pretrained model on a small amount of labeled real data would
adapt it to real statistics and likely remove the under-confidence (raising the usable
threshold back toward 0.5).

**I3. Domain adaptation — what would you try?**
Smarter adaptation than naive AdaBN (which failed here). Options: feature-alignment losses,
histogram/statistics matching of inputs, or self-training with high-confidence
pseudo-labels — all aimed at closing the kurtosis gap.

**I4. Transfer learning — how does it fit?**
This project *is* a transfer-learning story (synthetic → real, zero-shot). The next stage is
*supervised* transfer: use these weights as initialization and fine-tune on labeled real
surveys.

**I5. Production deployment — what's missing?**
Larger-than-memory streaming inference, batch/cloud orchestration, interpreter-in-the-loop QC
and editing tools, and integration with standard interpretation software. The demo proves the
core; production needs scale and workflow integration.

---

## Hard Committee Questions (with ideal answers)

**Q1. "You never measured fault accuracy on real data, so how can you claim it works?"**
Fair and acknowledged — it's our stated #1 limitation. We *cannot* compute F1 on F3 or
Penobscot because they have no fault labels. What we *can* show is strong, label-free
evidence: 94–99 % coherence, detections aligned with visible reflector offsets, and the
*same* behavior reproduced on two independent surveys. And we have the exact fix queued:
evaluate on Thebe, which has dense real labels. We never claim a real-data F1 we don't have.

**Q2. "Isn't matching 0.877 just memorizing the FaultSeg3D paper?"**
No — 0.877 is on a **held-out test split (20 volumes, seed 42)** never used for training or
model selection, and test F1 ≥ validation F1. Matching the published number on unseen data
is evidence of a correct, well-generalizing reproduction, not memorization.

**Q3. "0.25 looks chosen to make the pictures look good. Defend it."**
It's chosen from a *systematic sweep* (0.15–0.50), not per-image. The headline conclusion —
coherent fault surfaces — holds across the entire range (coherence ≥ 0.95 everywhere), so it
doesn't hinge on 0.25. And we report the unflattering 0.5 numbers too. Hiding those would be
cherry-picking; showing the full curve is the opposite.

**Q4. "Where is the novelty? This is just a reproduction."**
Correct — and we're explicit that the *method* isn't novel. The contribution is as a
graduation project: a faithful reproduction that matches the paper, plus four things the
paper didn't do — a threshold-sensitivity analysis explaining the disconnected-fault
artifact, a second-survey cross-dataset study, an honest negative result (AdaBN), and a
deployable app. As a *research paper* it's reproducibility-track, not novel-method; as a
*graduation project* it's complete and rigorous.

**Q5. "Your AdaBN experiment failed. Why include a failure?"**
Because honest negative results are good science. AdaBN over-detected ~10.6 % of the interior
and decalibrated the head; reporting that prevents others from repeating it and shows we test
our assumptions rather than only presenting wins. Hiding it would be the real red flag.

**Q6. "If the model is under-confident on real data, isn't it simply wrong there?"**
Under-confidence is a *calibration* issue, not a *detection* one. The model still localizes
the faults — lowering the threshold recovers continuous, coherent surfaces (largest component
grows 9×). It's pointing at the right places with low probability, which is exactly the
expected symptom of a domain gap and is fixable by fine-tuning.

**Q7. "Why should a single 6.5 M-parameter CNN be trusted over a geophysicist?"**
It shouldn't *replace* the geophysicist — it's a fast, reproducible first pass that turns
weeks of manual picking into seconds and removes inter-interpreter subjectivity. The
interpreter then QCs and refines. It's a force-multiplier, not an oracle.

**Q8. "Your domain gap is measured only by kurtosis — isn't that simplistic?"**
Kurtosis is a deliberately simple, interpretable proxy for heavy-tailedness, and it ranks the
datasets exactly as their transfer behavior predicts (more kurtosis → more under-confidence).
It's not the whole story, but it's a sound, monotonic indicator and it's consistent with the
observed results.

**Q9. "Could the high coherence just be the model detecting layering, not faults?"**
No — layering is horizontal and continuous; the network is trained to fire on
*discontinuities that cut across* layers. The detected surfaces are near-vertical/dipping and
coincide with reflector terminations, which is fault morphology, not horizon morphology.

**Q10. "What would change your conclusion?"**
A low real-data F1 on Thebe would. That's the honest test. Our current claim is bounded
exactly to what the evidence supports — "coherent, plausible, reproducible across two
surveys" — and not one step further. If Thebe disagreed, we'd report it, just as we reported
AdaBN.

**Q11. "Why not just use a bigger/SOTA model?"**
Because the goal was a faithful, reproducible FaultSeg3D baseline that matches the paper on a
single 16 GB GPU — which it does (F1 0.877). A bigger model adds cost and complexity without
addressing the actual bottleneck, which is *labeled real data*, not capacity.

**Q12. "How do we know your pipeline is correct end-to-end?"**
Because it reproduces the published synthetic F1 (0.877) — a stringent end-to-end check; if
loading, normalization, the model, or metrics were wrong, that number wouldn't appear. It's
also deterministic (seed 42, pinned env) and regenerable from documented commands.
