---
title: Seismic Fault Detection 3D
emoji: 🌋
colorFrom: indigo
colorTo: red
sdk: gradio
sdk_version: 4.44.0
app_file: app.py
pinned: false
license: mit
---

# 🌋 Seismic Fault Detection — 3D U-Net

Interactive demo of a 3D U-Net (FaultSeg3D reproduction) that segments geological
**faults** in 3D seismic volumes. Trained on synthetic data; **test F1 0.86** (0.88 at
the validation-tuned threshold — meets the published 0.87 benchmark).

Upload **any reasonable seismic volume** (`.npy`, `.segy`, `.sgy`) of **any size** — the
app reports its statistics and automatically makes it model-compatible: large volumes are
tiled with an overlapping sliding window and stitched back with Gaussian blending; small
volumes are zero-padded (or resized). The output fault-probability volume always has the
**same shape as the input**. Explore it as **2D slice overlays** (inline/crossline/
timeslice with adjustable slice + threshold) and an **interactive Plotly 3D** view.
Tested from 96³ up to the full F3 survey (651×951×462) on a 16 GB GPU.

## Run locally

```bash
cd demo
pip install -r requirements.txt
python app.py            # opens http://127.0.0.1:7860
```

The app loads the model from `demo/model_weights.pth` if present, otherwise from the
repo's `outputs/checkpoints/best_model.pth`. Examples are read from
`../data/synthetic/` (in-repo) or `demo/examples/` (standalone Space).

## Deploy to Hugging Face Spaces

```bash
python export_weights.py        # makes demo/model_weights.pth (~26 MB, weights only)
python prepare_space.py         # assembles a ready-to-push folder at demo/space/
# then:
#   create a new Space (SDK = Gradio) on huggingface.co
#   cd demo/space && git init && git remote add origin <your-space-url>
#   git lfs install && git lfs track "*.pth" "*.npy"
#   git add . && git commit -m "Seismic fault detection demo" && git push
```

`prepare_space.py` produces a self-contained folder (app, requirements, the minimal
`src/` modules, the weights, and a few example volumes) so the Space runs without the
full repo. CPU works for 128³ volumes (slower); a GPU Space is recommended.
