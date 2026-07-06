"""Pytest fixtures — a synthetic cube + the real architecture (random init).

Runs in seconds on CPU without the real F3 volume or checkpoint.
"""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pytest
import torch

_REPO = Path(__file__).resolve().parents[2]
for p in (str(_REPO), str(_REPO / "seismicfaultnet")):
    if p not in sys.path:
        sys.path.insert(0, p)

from src.model import UNet3D  # noqa: E402


@pytest.fixture(scope="session")
def device() -> torch.device:
    return torch.device("cpu")


@pytest.fixture(scope="session")
def model(device) -> UNet3D:
    torch.manual_seed(0)
    m = UNet3D(in_channels=1, out_channels=1, encoder_channels=[16, 32, 64, 128],
               bottleneck_channels=256).to(device)
    m.eval()
    return m


@pytest.fixture
def cube() -> np.ndarray:
    """A 128^3 synthetic cube with a slanted high-amplitude 'fault' plane."""
    rng = np.random.default_rng(1)
    v = rng.standard_normal((128, 128, 128)).astype(np.float32)
    ii, jj, kk = np.meshgrid(np.arange(128), np.arange(128), np.arange(128), indexing="ij")
    plane = np.abs(ii - jj) < 2
    v[plane] += 4.0
    return v
