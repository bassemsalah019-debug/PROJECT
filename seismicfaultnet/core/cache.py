"""Disk cache for inference/uncertainty results, keyed by (volume, region, params).

The demo must never recompute what is already cached. Arrays are stored compressed
(`.npz`); a small JSON sidecar records the key + stats for listing in the UI.
"""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np


def make_key(volume_hash: str, region: tuple, params: dict) -> str:
    parts = [volume_hash, "-".join(map(str, region))]
    for k in sorted(params):
        parts.append(f"{k}={params[k]}")
    import hashlib
    return hashlib.sha256("|".join(parts).encode()).hexdigest()[:20]


def cache_paths(cache_dir: Path, key: str) -> tuple[Path, Path]:
    return cache_dir / f"{key}.npz", cache_dir / f"{key}.json"


def save(cache_dir: Path, key: str, arrays: dict[str, np.ndarray], meta: dict) -> None:
    cache_dir.mkdir(parents=True, exist_ok=True)
    npz, js = cache_paths(cache_dir, key)
    np.savez_compressed(npz, **arrays)
    js.write_text(json.dumps(meta, indent=2), encoding="utf-8")


def load(cache_dir: Path, key: str) -> tuple[dict[str, np.ndarray], dict] | None:
    npz, js = cache_paths(cache_dir, key)
    if not npz.exists():
        return None
    data = dict(np.load(npz))
    meta = json.loads(js.read_text(encoding="utf-8")) if js.exists() else {}
    return data, meta


def list_cached(cache_dir: Path) -> list[dict]:
    out = []
    for js in sorted(cache_dir.glob("*.json")):
        try:
            m = json.loads(js.read_text(encoding="utf-8"))
            m["_key"] = js.stem
            out.append(m)
        except Exception:
            continue
    return out


def clear(cache_dir: Path) -> int:
    n = 0
    for f in list(cache_dir.glob("*.npz")) + list(cache_dir.glob("*.json")):
        f.unlink(missing_ok=True)
        n += 1
    return n
