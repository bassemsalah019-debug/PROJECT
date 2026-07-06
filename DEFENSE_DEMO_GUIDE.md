# Graduation-Defense Demo Package

Presentation-ready media and a recording storyboard for demonstrating the seismic
fault-detection app on real data (the F3 fault-enhancement volume).

> **Honest scope note.** I can generate the *output media* the app produces (the real
> 2D overlays and interactive 3D from the actual model run), the step-by-step narration,
> and a shot-by-shot storyboard. I **cannot** record your screen or screenshot the live
> Gradio browser UI from here — those last two you capture in ~3 minutes with the tools
> below. Everything the app *outputs* is already rendered for you in `outputs/figures/`.

---

## 1. Ready-to-use media (real model outputs)

| File | What it shows | Use for |
|---|---|---|
| `outputs/figures/demo_real_2d.png` | F3 filtered volume — most-faulted inline/crossline/timeslice with predicted faults (red), **threshold 0.25** | "Fault prediction" + "2D overlays" slides |
| `outputs/figures/demo_real_3d.html` | Interactive 3D cloud of detected fault voxels (open in browser, rotate, export PNG) | "Interactive 3D" slide / live click-through |
| `outputs/figures/upload_analysis.png` | Input vs prediction vs probability histogram (the scientific panel) | "What the model sees / how confident" slide |
| `outputs/figures/sample_output_3d.html` | Synthetic test sample: predicted (red) vs ground-truth (green) faults in 3D | Proves correctness where labels exist |
| `outputs/figures/threshold_2d_grid.png` | **Same inline at 6 thresholds — the threshold-sensitivity study** | "Threshold / why 0.5 looks empty" slide |
| `outputs/figures/threshold_summary.png` | Detections + coherence vs threshold curves | Backup / appendix slide |
| `outputs/figures/threshold_3d.html` | Interactive 3D with one toggleable trace per threshold (0.25 default) | Live "watch the network grow as I lower the threshold" |

> **Display threshold = 0.25.** All field-data visuals use threshold **0.25** (not 0.5):
> on real data the model is under-confident, so 0.5 slices through genuine fault surfaces.
> See talking points (§5) and report Section M.

To get a **static 3D screenshot** for slides: open either `*_3d.html`, rotate to a good
angle, click the **camera icon** in the Plotly toolbar → "Download plot as PNG".

---

## 2. What happens internally at each step (narration)

1. **Upload** — user selects `Fault_enhancement_filter.sgy` (a 1.1 GB SEG-Y of the F3
   survey). *Internally:* `load_seismic` parses the SEG-Y; because F3's outline is an
   irregular polygon, the loader rebuilds a (651×951×463) cube from per-trace headers.
2. **Analyze** — the app reports shape, dtype, value range, mean/std. *Internally:*
   `volume_stats` — used both for display and to confirm it's a 3D amplitude-type volume.
3. **Automatic preprocessing** — the model only accepts 128³. *Internally:* `auto_prepare`
   sees every dimension ≥ 128, so the volume passes straight to the sliding window
   (smaller volumes would be zero-padded here instead).
4. **Patch extraction** — *Internally:* the volume is cut into **350 overlapping 128³
   tiles** (overlap 32); each tile is z-score normalized to match the training cubes.
5. **Inference** — *Internally:* tiles are predicted in batches on the GPU under mixed
   precision; the 3D U-Net outputs a fault probability per voxel.
6. **Stitching** — *Internally:* tiles are merged with **Gaussian blending** (centre
   voxels trusted more than edges) → one probability volume, cropped back to the exact
   input shape. Whole survey: **~23 s, ~4.3 GB GPU**.
7. **Visualization** — 2D inline/crossline/timeslice overlays (slice + threshold sliders)
   and an interactive Plotly 3D of the predicted fault surfaces.

---

## 3. 30–60 second video storyboard (shot list + narration)

| Time | On screen | Say (narration) |
|---|---|---|
| 0:00–0:06 | App title page / Gradio loaded | "This is my seismic fault-detection tool — a 3D U-Net that meets the published 0.87 benchmark." |
| 0:06–0:16 | Drag `Fault_enhancement_filter.sgy` onto the upload box | "I upload a real 1-gigabyte SEG-Y of the North Sea F3 survey — no manual preparation." |
| 0:16–0:24 | Stats panel appears (shape 651×951×463, etc.) | "The app reads it, reports its statistics, and automatically tiles it into 128-cube patches the model understands." |
| 0:24–0:34 | Click "Detect faults"; processing panel shows 350 patches / ~23 s | "It runs 350 patches on the GPU and stitches them back into one fault volume the same size as the input." |
| 0:34–0:46 | 2D overlays; set the threshold slider to **0.25**, scrub a slice slider | "Predicted faults in red. On real data I display at 0.25, not 0.5 — at 0.5 the model is under-confident and the faults look sparse; 0.25 reveals the connected fault network at a realistic ~1% fault fraction." |
| 0:46–0:60 | Rotate the interactive 3D view | "And here are the detected fault surfaces in interactive 3D — laterally coherent across tens of sections, which is how we know they're real geology, not noise." |

Keep it ≤ 60 s; rehearse once so the inference wait (~23 s) is covered by narration (or
cut to the result with a quick fade).

---

## 4. How to record (Windows, ~3 minutes)

- **Screen video:** press **Win + Alt + R** (built-in Game Bar recorder) to start/stop;
  the clip lands in `Videos/Captures`. For more control use **OBS Studio** (free).
- **Screenshots:** **Win + Shift + S** (Snipping Tool) → drag a region → it copies to the
  clipboard; paste into your slides. Capture: the upload box, the stats panel, the
  processing/runtime panel, the 2D overlays, and the rotated 3D view.
- **Run the app first:** `cd demo && py -3.10 -m pip install -r requirements.txt && py -3.10 app.py`,
  then open `http://127.0.0.1:7860`. (Use the bundled 128³ example for an instant demo, or
  upload the F3 SEG-Y to show the full-survey path — that one takes ~23 s on a GPU.)

---

## 5. Threshold talking points (the three points to land)

1. **Why 0.5 underestimates fault continuity.** "0.5 is the benchmark threshold for
   *synthetic* scoring. On *real* data the model is under-confident, so 0.5 cuts through
   low-probability fault surfaces and fragments them — the largest connected fault grows
   ~9× (8.8k → 80.7k voxels) just by lowering the threshold 0.5 → 0.15. The faults are in
   the probability volume; 0.5 just hides them."
2. **Why 0.25 is the recommended operating point.** "At 0.25 the detected fault fraction
   is ~1%, which is geologically realistic, and the result is still 97% coherent — dense
   enough to read as a real fault network, not over-painted."
3. **Coherent faults, not noise.** "At *every* threshold 95–98% of detected voxels lie in
   connected components spanning tens of consecutive inlines. Random noise would scatter
   as single-voxel specks — this clusters into laterally continuous surfaces."

If asked "isn't this just threshold cherry-picking?": no — coherence is high across the
whole sweep (0.15–0.50); 0.25 is chosen for *fault-fraction realism*, not to manufacture
coherence. Evidence: `outputs/threshold_sensitivity.json`, report Section M.

## 6. Suggested slide order for the live demo segment

1. Title + one-line problem.  2. Upload screenshot.  3. Stats/preprocessing panel
("model wants 128³ → app auto-tiles").  4. `demo_real_2d.png` (prediction).  5. **Threshold
slide — `threshold_2d_grid.png` (why 0.5 looks empty, 0.25 is the operating point).**
6. `demo_real_3d.html` rotated (or the exported PNG) at threshold 0.25.  7. The honesty
slide: sparse-but-coherent, real-data domain gap (cite `upload_quality_report.json`,
`threshold_sensitivity.json`).
