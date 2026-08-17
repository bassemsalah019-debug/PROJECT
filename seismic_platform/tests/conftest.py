"""Pytest config: make `backend` importable (cwd-independent)."""
import sys
from pathlib import Path

APP = Path(__file__).resolve().parents[1]      # seismic_platform/
REPO = APP.parent                              # repo root (for `src`, `seismicfaultnet`)
for p in (str(APP), str(REPO)):
    if p not in sys.path:
        sys.path.insert(0, p)
