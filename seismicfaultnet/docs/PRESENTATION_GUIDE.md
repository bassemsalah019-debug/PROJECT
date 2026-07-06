# PRESENTATION_GUIDE.md — 5-minute defense script

**Before you start:** `seismicfaultnet\run.bat`. Pre-warm the cache (optional):
`python -m seismicfaultnet.scripts.build_demo_cache`. Keep this file open as a fallback.

| Time | Page | Do | Say | Fallback |
|---|---|---|---|---|
| 0:00 | Overview | Point to the live GPU badge + model card | "3D U-Net, 6.47 M params, **test F1 0.877** — meets the FaultSeg3D benchmark. Note the honesty banner." | — |
| 0:45 | Data Explorer | Load example `0.npy`; drag inline/crossline/time; spin the 3D preview | "Fully synced orthogonal viewers on a real cube; the header wiggle is a real trace from this volume." | use example if upload is slow |
| 1:30 | Preprocessing Lab | Slide inline; show clip→normalize + histograms | "Each step explained by *why* it helps fault detection." | — |
| 2:00 | Fault Detection | Press **Run**; watch progress + VRAM meter; drag threshold | "VRAM-safe sliding window with an **OOM batch-ladder** — it can't crash the GPU. Results cache instantly." | **Load cached run** |
| 3:00 | Uncertainty & XAI | Run TTA; show mean/std/entropy; then Grad-CAM | "No dropout in the model, so uncertainty is **TTA**; XAI is **Grad-CAM** — where the model looked. Both labeled honestly." | pre-cached |
| 3:50 | 3D Fault Viewer | Marching-cubes surfaces, color by confidence | "Extracted fault planes as 3D meshes — export a PNG for slides." | iso-surface mode (faster) |
| 4:20 | AI Report | Generate; open العربية tab; **Export PDF** | "Bilingual report from the stats JSON only — never raw data — with a branded **Arabic PDF**." | offline template (always works) |
| 4:50 | — | Close | "Assistive screening, not authoritative — with quantified uncertainty and honest methods." | — |

**Golden rules:** if anything hiccups, switch to a **cached run**; never show a traceback
(the app catches errors into a friendly card). The offline report provider needs no internet.
