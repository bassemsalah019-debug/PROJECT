---
title: FaultLens — 3D Seismic Fault Detection
emoji: 🌋
colorFrom: indigo
colorTo: red
sdk: gradio
sdk_version: 4.44.0
app_file: app.py
pinned: false
license: mit
---

# 🌋 FaultLens — 3D Seismic Fault Detection

Interactive demo of a 3D U-Net (FaultSeg3D reproduction) that segments geological
**faults** in 3D seismic volumes. Trained on synthetic data; **test F1 0.86** (0.88 at
the validation-tuned threshold — meets the published 0.87 benchmark).

Pick an example volume (or upload a 128³ `.npy` / a `.segy` file), adjust the fault
threshold, and explore the predicted fault surfaces as **2D slice overlays** and an
**interactive Plotly 3D** view.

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
