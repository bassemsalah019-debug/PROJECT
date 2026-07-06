"""Shared app state + cached resources (the only Streamlit-aware core bridge)."""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

import numpy as np
import streamlit as st

# Make `seismicfaultnet` importable when run as `streamlit run app/main.py`.
_PKG = Path(__file__).resolve().parents[1]
_REPO = _PKG.parent
for p in (str(_REPO), str(_PKG.parent)):
    if p not in sys.path:
        sys.path.insert(0, p)

from seismicfaultnet.core import cache as cache_mod
from seismicfaultnet.core.config import Config, load_config
from seismicfaultnet.core import volume_io


@st.cache_resource
def get_config() -> Config:
    return load_config()


@st.cache_resource
def get_model_and_device():
    """Load the model once (cached across reruns)."""
    from seismicfaultnet.core.model_loader import load_model
    cfg = get_config()
    return load_model(cfg)


def gpu_info() -> dict:
    """Live GPU name + VRAM via nvidia-smi (graceful if absent)."""
    try:
        out = subprocess.check_output(
            ["nvidia-smi", "--query-gpu=name,memory.total,memory.used", "--format=csv,noheader,nounits"],
            text=True, timeout=4,
        ).strip().splitlines()[0]
        name, total, used = [s.strip() for s in out.split(",")]
        return {"name": name, "total_mb": int(total), "used_mb": int(used), "ok": True}
    except Exception:
        return {"name": "CPU (no GPU detected)", "total_mb": 0, "used_mb": 0, "ok": False}


@st.cache_data(show_spinner=False)
def load_example_volume(path: str) -> np.ndarray:
    """Load a bundled/example volume (cached by path)."""
    return np.asarray(volume_io.load_volume(path, mmap=True), dtype=np.float32)


def list_examples(cfg: Config) -> list[str]:
    seis = cfg.abspath(cfg.paths.synthetic_seis)
    if not seis.exists():
        return []
    return [str(p) for p in sorted(seis.glob("*.npy"))[:20]]


def ss() -> dict:
    """Session-state accessor with defaults."""
    d = st.session_state
    d.setdefault("volume", None)      # np.ndarray current ROI
    d.setdefault("volume_label", None)
    d.setdefault("volume_path", None)
    d.setdefault("prob", None)        # last fault probability volume
    d.setdefault("uncertainty", None)  # dict mean/std/entropy
    d.setdefault("post", None)        # PostResult
    d.setdefault("stats", None)       # stats JSON
    d.setdefault("report", None)
    return d


def cache_dir(cfg: Config) -> Path:
    return cfg.cache_path


def save_run_cache(cfg: Config, key: str, arrays: dict, meta: dict) -> None:
    cache_mod.save(cache_dir(cfg), key, arrays, meta)


def load_run_cache(cfg: Config, key: str):
    return cache_mod.load(cache_dir(cfg), key)
