"""Runtime settings & paths for the SeismicDetect AI platform backend.

This backend is *additive* — it reuses the repo's proven inference core
(`seismicfaultnet.core`) and the promoted checkpoint unchanged. Nothing here
retrains or overwrites any model asset.
"""

from __future__ import annotations

import sys
from pathlib import Path

# seismic_platform/backend/settings.py -> parents[2] == repo root
BACKEND_DIR = Path(__file__).resolve().parent
APP_DIR = BACKEND_DIR.parent                 # seismic_platform/
REPO_ROOT = APP_DIR.parent                   # repo root

# Make the repo importable so we can reuse `src` and `seismicfaultnet.core`.
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

# ---- Filesystem layout ------------------------------------------------------
WEB_DIR = APP_DIR / "web"
STATIC_DIR = WEB_DIR / "static"
# v2 "Intelligence OS" export is now the primary UI (v1 export retired from nav).
STITCH_DIR = REPO_ROOT / "stitch_seismic_intelligence_os"
STITCH_DIR_V1 = REPO_ROOT / "stitch_seismic_neural_intelligence_platform"
KNOWLEDGE_DIR = REPO_ROOT / "knowledge"      # drop-folder for extra RAG docs (e.g. Thebe)

DATA_DIR = APP_DIR / "data"
UPLOAD_DIR = DATA_DIR / "uploads"
RESULTS_DIR = DATA_DIR / "results"
DB_PATH = DATA_DIR / "platform.db"

for _d in (DATA_DIR, UPLOAD_DIR, RESULTS_DIR):
    _d.mkdir(parents=True, exist_ok=True)

# ---- Upload validation ------------------------------------------------------
ALLOWED_EXT = {".npy", ".npz", ".segy", ".sgy", ".dat"}
MAX_UPLOAD_BYTES = 800 * 1024 * 1024          # 800 MB hard cap

# ---- Inference / viewer defaults (mirror seismicfaultnet config) ------------
DEFAULT_THRESHOLD = 0.5
VIEWER_DOWNSAMPLE = 3                          # 3D decimation factor for the browser
DEMO_JOB_ID = "demo"

# ---- Color semantics — single source of truth (2D / 3D / charts / reports) --
# Ground truth green, prediction red, correct overlap yellow, probability blue.
COLOR_SEMANTICS = {
    "gt": "#00e676",         # ground truth (design-system primary green)
    "pred": "#ff5449",       # prediction (red)
    "overlap": "#ffd600",    # true positive / correct overlap (yellow)
    "fn": "#00e676",         # false negative == GT-only (green)
    "fp": "#ff5449",         # false positive == pred-only (red)
    "prob_low": "#0b1f3a",   # probability gradient low (deep blue)
    "prob_high": "#42a5f5",  # probability gradient high (bright blue)
}

# ---- Project metadata (the SINGLE source of truth for headline numbers) -----
# These are the verified, documented project results (epoch-207 checkpoint).
PROJECT = {
    "name": "SeismicDetect AI",
    "subtitle": "Synthetic-to-Real Seismic Fault Detection",
    "model": "3D U-Net (FaultSeg3D)",
    "epoch": 207,
    "params_million": 6.47,
    "metrics": {
        "val_f1": 0.858,
        "synthetic_test_f1": 0.8625,
        "tuned_f1": 0.8773,
        "target_f1": 0.87,
        "f3_coherent_fraction": 0.937,
        "penobscot_coherent_fraction": 0.987,
    },
    "training": {
        "dataset": "Synthetic FaultSeg3D (200 volumes)",
        "regime": "Trained synthetic-only, applied zero-shot to real surveys",
        "patch": "128³, overlap 32, Gaussian blend",
    },
}
