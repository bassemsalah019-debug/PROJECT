# Generalization Evaluation Plan — Real Seismic Datasets Beyond F3

Goal: strengthen the project by testing the synthetic-trained 3D U-Net on **additional
real surveys**, ideally one with **real fault labels** so a *quantitative* F1 can be
reported on real data (not just F3's qualitative result).

> **Key framing (honest).** Quantitative real-data evaluation needs voxel-level fault
> labels. Among public surveys, **only Thebe** ships dense expert fault labels. Parihaka's
> public labels are *facies* (6 classes), not faults; F3, Penobscot, Kerry, Teapot, Opunake,
> Poseidon have horizon/structural interpretations but **no dense fault labels** — so on
> those the evaluation is *qualitative* (coherence, plausibility, comparison to published
> fault figures). Plan accordingly: Thebe = the F1 evidence; the others = breadth of
> visual generalization.

---

## 1. Candidate datasets (10-point profile each)

| # | Dataset | Source / link | Format | Dimensions (approx) | Real? | Fault labels? | Direct use w/ model? | Preprocessing | Difficulty | Scientific value |
|---|---|---|---|---|---|---|---|---|---|---|
| 1 | **Thebe** (Carnarvon Basin, NW Australia) | An et al. 2021, *Data in Brief* [link](https://www.sciencedirect.com/science/article/pii/S2352340921005035); data on public repo (Zenodo, search "Thebe fault") | NumPy | 1803×1537×3174 (huge, ~35 GB f32) | Real | **Yes — dense binary voxel labels** | Yes, but only on **sub-volumes** (too big for 16 GB whole) | npy load → crop sub-blocks → per-patch z-norm (built in) | High | **Highest** — the only real F1 evidence |
| 2 | **Netherlands F3** (already used) | dGB OSR [terranubis.com](https://terranubis.com) / [SEG Wiki](https://wiki.seg.org/wiki/Open_data) | SEG-Y / OpendTect | 651×951×462 | Real | Partial (interpretations, not dense) | Yes (done) | none new | Low (done) | Baseline (qualitative) |
| 3 | **Parihaka 3D** (Taranaki, NZ) | [wiki.seg.org/wiki/Parihaka-3D](https://wiki.seg.org/wiki/Parihaka-3D) (NZP&M; ML facies labels by Chevron) | SEG-Y | ~1200×1500×~1000+ (large) | Real | **No fault labels** (facies only) | Yes, on sub-volumes | SEG-Y load → crop | Medium | High (clear faults, widely shown, qualitative) |
| 4 | **Penobscot 3D** (offshore Nova Scotia) | [wiki.seg.org/wiki/Penobscot_3D](https://wiki.seg.org/wiki/Penobscot_3D) (dGB OSR, CC BY-SA) | SEG-Y / OpendTect | ~600×480×~1500 samples (small) | Real | Horizons + some faults interpreted (not dense) | Yes, whole or sub-volume | SEG-Y load | **Low (easiest)** | Medium-high (quick win) |
| 5 | **Kerry-3D** (Taranaki, NZ) | [SEG Wiki Open data](https://wiki.seg.org/wiki/Open_data) (NZP&M) | SEG-Y | ~287×735×~1000 | Real | No | Yes | SEG-Y load; expect acquisition footprint noise | Low-Med | Medium (robustness to noise) |
| 6 | **Teapot Dome 3D** (Wyoming, USA) | [wiki.seg.org/wiki/Teapot_dome_3D_survey](https://wiki.seg.org/wiki/Teapot_dome_3D_survey) (RMOTC/USGS, non-proprietary) | SEG-Y | ~345×188×~1500 | Real | No dense labels (faulted dome) | Yes | SEG-Y load | Low | Medium (different basin, onshore) |
| 7 | **Opunake-3D** (Taranaki, NZ) | SEG Wiki / NZP&M | SEG-Y | medium | Real | No | Yes | SEG-Y load | Low-Med | Low-medium |
| 8 | **Poseidon 3D** (Browse Basin, AU) — *you already have a copy on disk* | SEG Wiki / public | SEG-Y | large | Real | No | Yes, on sub-volumes | SEG-Y load → crop | Medium | Medium (instant, on hand) |
| 9 | FaultSeg3D synthetic validation (20 vols) | Wu et al. repo (you have it) | .dat | 20×128³ | Synthetic | Yes (perfect) | Yes (done) | none | Low | In-domain check only (not "real") |

Sources: [SEG Open data](https://wiki.seg.org/wiki/Open_data) · [Thebe paper](https://www.sciencedirect.com/science/article/pii/S2352340921005035) · [Parihaka-3D](https://wiki.seg.org/wiki/Parihaka-3D) · [Penobscot 3D](https://wiki.seg.org/wiki/Penobscot_3D) · [Teapot Dome](https://wiki.seg.org/wiki/Teapot_dome_3D_survey).

---

## 2. Per-dataset relevance

- **Thebe** — *Why useful:* the only public real survey with **dense expert fault labels**, so it enables a real-data F1/IoU. *Generalization:* maximal — different basin, acquisition, and fault style than F3 and the FaultSeg3D synthetic. *Synthetic→real transfer:* this is the definitive test of it. *Faults like FaultSeg3D?* Partly — it has clear normal/listric faults, but denser and more varied than the clean planar synthetic; FaultSeg3D-class models historically score only ~0.3–0.5 F1 here, so set expectations honestly.
- **Parihaka** — *Why:* large, high-quality, famous ML benchmark with visibly clear faults; results are comparable to many published fault-prediction figures. *Generalization:* strong (different survey). *Transfer:* yes, qualitatively. *Faults like FaultSeg3D?* Yes — prominent normal faults; visually compelling. *Limit:* no fault labels → qualitative.
- **Penobscot** — *Why:* small marine survey, fast to download and run; has interpreted faults to eyeball against. *Generalization:* yes (new basin). *Transfer:* yes, qualitatively. *Faults like FaultSeg3D?* Moderate. *Strength:* easiest immediate test.
- **Kerry-3D** — *Why:* tests robustness to acquisition footprint noise. *Generalization:* yes. *Transfer:* yes. *Faults:* present. *Limit:* noisy, no labels.
- **Teapot Dome** — *Why:* onshore US, structurally faulted dome, very different from marine F3. *Generalization:* strong (acquisition/geology contrast). *Transfer:* yes. *Faults:* yes (dome-related). *Limit:* no dense labels, smaller.
- **Opunake / Poseidon** — additional real surveys for breadth; no labels; Poseidon is already on your disk for an instant qualitative run.

---

## 3. Ranking (best → worst for evaluating THIS model)

1. **Thebe** — only path to a real-data F1; definitive generalization evidence (high effort).
2. **Parihaka** — best *qualitative* generalization showcase; large, famous, clear faults.
3. **Penobscot** — easiest, fastest real test; quick credible breadth.
4. **Teapot Dome** — strong geological/acquisition contrast (onshore), easy.
5. **Kerry-3D** — robustness-to-noise angle.
6. **Poseidon** — already on hand; bonus breadth.
7. **Opunake** — least documented; lowest marginal value.
8. FaultSeg3D synthetic val — in-domain only (not "beyond F3").

---

## 4. TOP 3 recommendation

1. **Thebe** — for the one thing F3 can't give you: a **quantitative F1 on real, labeled data**. Even a modest score with honest analysis is far stronger evidence than any number of unlabeled demos.
2. **Parihaka** — the **qualitative generalization headline**: run it, show coherent faults that match published interpretations on a different survey.
3. **Penobscot** — the **immediate win**: small, fast, real, faulted — runnable today to show breadth while you set up Thebe.

This trio spans: quantitative (Thebe) + high-profile qualitative (Parihaka) + fast breadth (Penobscot).

---

## A. Evaluation plan

1. **Tier 1 — quantitative (Thebe):** download → extract several representative **256³ sub-volumes from the test split** (memory-safe) → run inference → align to the binary labels → compute F1/IoU/precision/recall + a validation-set threshold sweep → report mean ± std across sub-volumes.
2. **Tier 2 — qualitative (Parihaka, Penobscot):** run on sub-volumes → display at **threshold 0.25** → assess coherence (connected-component / lateral-coherence metrics, as in `experiments/threshold_sensitivity.py`) → compare to published fault figures and to a classical variance/semblance attribute.
3. **Tier 3 — breadth (Teapot/Kerry/Poseidon):** one qualitative inline/3D each for a "generalization gallery."
4. **Synthesis:** one multi-dataset comparison figure + a table (dataset, coherent fraction, F1 where available).

## B. Preprocessing pipeline (uses your existing code — no new normalization)

```python
from src.preprocessing import load_seismic, volume_stats, predict_faults
v = load_seismic(path)                 # .segy/.sgy/.npy  (geometry-robust)
print(volume_stats(v))                 # check scale/kurtosis (per-patch z-norm handles scale)
# LARGE volumes (Thebe/Parihaka/Poseidon): crop a sub-block to fit 16 GB
sub = v[i0:i0+256, j0:j0+256, k0:k0+256]
```
Notes: per-patch z-scoring + tiling + Gaussian stitching are built into `predict_faults`,
so **no manual resize/normalize** is needed. Whole-volume RAM ≈ 2× the float32 size
(output+count) — fine up to ~F3 size; Thebe/Parihaka **must** be processed in sub-blocks.
For OpendTect-format surveys (F3/Penobscot/Parihaka on dGB), export to SEG-Y first (or use
the SEG-Y already provided). For labeled data, ensure `label.shape == seismic.shape` and
the **same axis order** (time = last axis, matching training).

## C. How to run inference with the current model

```python
import torch
from src.model import UNet3D
from src.preprocessing import load_seismic, predict_faults
dev = torch.device("cuda" if torch.cuda.is_available() else "cpu")
ck = torch.load("outputs/checkpoints/best_model.pth", map_location=dev, weights_only=False)
m = UNet3D(1,1,[16,32,64,128],256).to(dev); m.load_state_dict(ck["model_state_dict"]); m.eval()
prob, info = predict_faults(m, sub.astype("float32"), dev, blend="gaussian", use_amp=True)
# prob: same shape as sub; display at threshold 0.25 for real data
```
Or simply **upload the SEG-Y into the Gradio demo** (`demo/app.py`) — it auto-tiles and
returns 2D + 3D. (Clone `experiments/analyze_upload.py` per dataset for the full report.)

## D. Metrics

- **If labels exist (Thebe):** voxel-wise **F1, IoU, Precision, Recall**; a **validation
  threshold sweep** (real-data optimum ≈ 0.2–0.3, not 0.5); **tolerance-band F1** (credit
  predictions within 1–2 voxels — fault labels are 1-voxel thin); per-slice F1
  distribution; report mean ± std over sub-volumes. Compare to published FaultSeg3D-on-Thebe
  numbers.
- **If no labels (all others):** **coherent fraction** (% of detections in ≥50-voxel
  components), **lateral coherence** (inline span of largest components), spatial clustering
  in deformed zones, **agreement with a classical variance/semblance attribute**, and visual
  match to published fault interpretations.

## E. Defense visualizations

- Per dataset: inline / crossline / timeslice overlays at **threshold 0.25**; an interactive
  Plotly **3D fault cloud**; (Thebe) **prediction-vs-label overlay + difference panel**.
- A **multi-dataset "generalization gallery"** (F3 + Parihaka + Penobscot + Thebe side by side).
- (Thebe) a **PR curve / threshold-sweep plot** and an F1 bar vs F3.
- Reuse `experiments/threshold_sensitivity.py` and `multi_volume_compare.py` (drop new paths in).

---

## Final answers

1. **Would performing well significantly strengthen the project?** **Yes — substantially**,
   especially a *quantitative* F1 on **Thebe**: it would convert the claim "generalizes to
   real data" from a qualitative F3 demo into measured, labeled, cross-basin evidence —
   exactly what elevates a reproduction to a validated study. Honest caveat: synthetic-trained
   FaultSeg3D-class models usually score **modestly** on Thebe (~0.3–0.5 F1) due to the domain
   gap, so frame the win as *rigorous, multi-dataset evaluation with honest analysis*, not a
   guaranteed high number. A fair score, well-analyzed, still strengthens the project.
2. **Strongest evidence of generalization beyond F3:** **Thebe** — the only real survey with
   dense fault labels, so the only one that yields an undeniable quantitative generalization
   metric on a different basin/acquisition/fault style.
3. **Easiest to obtain and test immediately:** **Penobscot** (small marine SEG-Y on the dGB
   Open Seismic Repository / SEG Wiki) — or, with zero download, the **Poseidon / Seismic.sgy
   volumes already on your disk**, which run through `predict_faults` right now for an instant
   qualitative breadth result.
