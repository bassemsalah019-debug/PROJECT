"""Import-path bootstrap for the worker.

The worker reuses the repo's `src/` ML core and the `faultlens_api` package.
This makes both importable regardless of the directory the worker is launched
from, so `rq worker` works from anywhere in the repo.
"""

from __future__ import annotations

import sys
from pathlib import Path

# worker/bootstrap.py -> parents[1] == apps/api ; parents[3] == repo root
_API_DIR = Path(__file__).resolve().parents[1]
_REPO_ROOT = Path(__file__).resolve().parents[3]

for _p in (str(_REPO_ROOT), str(_API_DIR)):
    if _p not in sys.path:
        sys.path.insert(0, _p)
