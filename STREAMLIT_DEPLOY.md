# Deploying SeismicFaultNet to Streamlit Community Cloud

This repo is a snapshot of the full project. The Streamlit app is the
**`seismicfaultnet/`** package; it reuses the repo's `src/` model code and
`configs/default.yaml`, so the whole tree must stay together.

## One-time deploy

1. Go to <https://share.streamlit.io> and sign in with the GitHub account that
   owns this repo (`hs29306060202959-ship-it`).
2. **New app → Deploy a public/private app from GitHub.** For a private repo,
   authorize the *Streamlit* GitHub App to read it when prompted.
3. Fill in:
   - **Repository:** `hs29306060202959-ship-it/seismicfaultnet`
   - **Branch:** `main`
   - **Main file path:** `seismicfaultnet/app/main.py`
4. **Deploy.** The build installs `seismicfaultnet/app/requirements.txt` (the
   dependency file next to the entrypoint), which pulls in the app's full
   dependency set from `seismicfaultnet/requirements.txt`. The repo-root
   `requirements.txt` is the ML training/core environment and is not used here.

## What works on the hosted (free) tier vs. locally

Streamlit Community Cloud gives a **CPU-only** container with ~1 GB RAM and no
GPU. The FaultSeg3D U-Net runs a fixed 128³ forward pass, so **live inference on
a full volume is not practical there** — it will be slow or run out of memory.

- **Hosted demo:** the bundled demo cache in `seismicfaultnet/cache/` lets the
  results pages render precomputed output with no model load, which is enough for
  a shareable walkthrough.
- **Full functionality (live inference, XAI, 3D):** run locally on the GPU box
  (`seismicfaultnet/run.bat`), where the promoted checkpoint
  `outputs/checkpoints/best_model.pth` is available. That checkpoint is **not**
  committed (75 MB, gitignored); add it out-of-band or via Git LFS if you want the
  hosted app to load the real model.

## Model truth (keep consistent everywhere)

Plain 3D U-Net (FaultSeg3D) — no dropout, no attention gates. Trained on synthetic
FaultSeg3D, applied zero-shot to real surveys. Uncertainty = Test-Time Augmentation;
explainability = Grad-CAM / occlusion / saliency. Headline: synthetic test F1 ≈ 0.877.
