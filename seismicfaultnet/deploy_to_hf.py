"""Deploy SeismicFaultNet to a Hugging Face **Streamlit** Space (one command).

Assembles a self-contained bundle (app + core + the model architecture + checkpoint
+ config + a few example volumes in the layout the app expects), then creates/updates
the Space and uploads it. HF Spaces natively runs Streamlit, so the app works there
(CPU on the free tier — inference on a 128³ example is ~1 s).

Usage (PowerShell), from the repo root:
    $env:HF_TOKEN = "<your HF WRITE token>"
    seismicfaultnet\.venv\Scripts\python.exe seismicfaultnet\deploy_to_hf.py
    # optional custom target:
    ... seismicfaultnet\deploy_to_hf.py <user>/<space-name>

NB: this publishes the trained weights + source to a PUBLIC Space by default. Set the
Space to **private** in its settings first if the model/data must stay confidential.
Rotate any HF token you have shared in plain text.
"""

from __future__ import annotations

import os
import shutil
import sys
import tempfile
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]          # repo root
PKG = REPO / "seismicfaultnet"
N_EXAMPLES = 3

README = """---
title: SeismicFaultNet — Subsurface Command
emoji: 🌋
colorFrom: indigo
colorTo: red
sdk: docker
app_port: 8501
pinned: false
license: mit
---

# 🌋 SeismicFaultNet — Subsurface Command

3D seismic fault detection dashboard: cube exploration, preprocessing comparison, fault
overlay, **Test-Time-Augmentation uncertainty**, **Grad-CAM explainability**, interactive
3D fault surfaces, and a **bilingual (EN/AR) report** with PDF export.

The model is a plain 3D U-Net (FaultSeg3D, test **F1 0.877**). It has no dropout/attention,
so uncertainty uses TTA and XAI uses Grad-CAM — both labelled honestly. Runs on CPU here
(free tier); a 16 GB GPU is used for the live local demo.
"""

REQUIREMENTS = """--extra-index-url https://download.pytorch.org/whl/cpu
torch
numpy
scipy
scikit-image
segyio
omegaconf
pyyaml
pydantic
streamlit
plotly
matplotlib
jinja2
reportlab
arabic-reshaper
python-bidi
"""

DOCKERFILE = """FROM python:3.11-slim
ENV HOME=/app STREAMLIT_SERVER_HEADLESS=true PYTHONUNBUFFERED=1 PYTHONUTF8=1
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY . .
RUN mkdir -p /app/seismicfaultnet/cache && chmod -R 777 /app
EXPOSE 8501
CMD ["streamlit", "run", "seismicfaultnet/app/main.py", \\
     "--server.port=8501", "--server.address=0.0.0.0", \\
     "--server.enableCORS=false", "--server.enableXsrfProtection=false"]
"""


def build_bundle(dst: Path) -> None:
    # app package (exclude venv / cache / tests)
    shutil.copytree(PKG, dst / "seismicfaultnet",
                    ignore=shutil.ignore_patterns(".venv", "cache", "tests", "__pycache__", "*.pyc"))
    # model architecture + inference helpers
    shutil.copytree(REPO / "src", dst / "src",
                    ignore=shutil.ignore_patterns("__pycache__", "*.pyc"))
    # config + checkpoint
    (dst / "configs").mkdir(parents=True, exist_ok=True)
    shutil.copy(REPO / "configs" / "default.yaml", dst / "configs" / "default.yaml")
    (dst / "outputs" / "checkpoints").mkdir(parents=True, exist_ok=True)
    shutil.copy(REPO / "outputs" / "checkpoints" / "best_model.pth",
                dst / "outputs" / "checkpoints" / "best_model.pth")
    # a few example volumes
    seis_src = REPO / "data" / "synthetic" / "seis"
    seis_dst = dst / "data" / "synthetic" / "seis"
    seis_dst.mkdir(parents=True, exist_ok=True)
    for i in range(N_EXAMPLES):
        f = seis_src / f"{i}.npy"
        if f.exists():
            shutil.copy(f, seis_dst / f.name)
    # Space metadata
    (dst / "README.md").write_text(README, encoding="utf-8")
    (dst / "requirements.txt").write_text(REQUIREMENTS, encoding="utf-8")
    (dst / "Dockerfile").write_text(DOCKERFILE, encoding="utf-8")


def main() -> int:
    token = os.environ.get("HF_TOKEN")
    if not token:
        sys.exit("ERROR: set HF_TOKEN (a Hugging Face WRITE token) first.")
    from huggingface_hub import HfApi, create_repo, upload_folder

    user = HfApi().whoami(token=token)["name"]
    repo_id = sys.argv[1] if len(sys.argv) > 1 else f"{user}/seismicfaultnet"

    with tempfile.TemporaryDirectory() as tmp:
        bundle = Path(tmp) / "space"
        bundle.mkdir()
        print(f"[deploy] assembling bundle -> {bundle}")
        build_bundle(bundle)
        print(f"[deploy] creating Space {repo_id} (sdk=docker, runs Streamlit) ...")
        create_repo(repo_id, repo_type="space", space_sdk="docker", exist_ok=True, token=token)
        print("[deploy] uploading (checkpoint is ~74 MB, auto-LFS) ...")
        upload_folder(folder_path=str(bundle), repo_id=repo_id, repo_type="space",
                      token=token, commit_message="Deploy SeismicFaultNet Streamlit dashboard")
    print(f"[deploy] DONE -> https://huggingface.co/spaces/{repo_id}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
