"""Benchmark: wall time, patches/s, VRAM peak on a synthetic cube and (optionally) an
F3 subvolume. Run: python -m seismicfaultnet.scripts.benchmark_inference [--f3 IL0 IL1 XL0 XL1 T0 T1]
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import numpy as np

_REPO = Path(__file__).resolve().parents[2]
for p in (str(_REPO), str(_REPO / "seismicfaultnet")):
    if p not in sys.path:
        sys.path.insert(0, p)

import torch  # noqa: E402
from seismicfaultnet.core.config import load_config  # noqa: E402
from seismicfaultnet.core.inference import run_inference  # noqa: E402
from seismicfaultnet.core import volume_io  # noqa: E402


def _bench(model, vol, device, cfg, label):
    res = run_inference(model, vol, device, patch_size=cfg.inference.patch_size,
                        overlap=cfg.inference.overlap, batch_size=cfg.inference.batch_size,
                        use_amp=(device.type == "cuda"), oom_ladder=cfg.inference.oom_ladder)
    pps = res.n_patches / max(res.runtime_s, 1e-6)
    print(f"[{label}] shape={vol.shape} time={res.runtime_s}s patches={res.n_patches} "
          f"({pps:.1f}/s) rung={res.oom_rung} VRAM_peak={res.vram_peak_mb}MB device={res.device}")


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--f3", nargs=6, type=int, metavar=("IL0", "IL1", "XL0", "XL1", "T0", "T1"))
    args = ap.parse_args()

    cfg = load_config()
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    from src.model import UNet3D
    model = UNet3D(1, 1, [16, 32, 64, 128], 256).to(device).eval()
    if cfg.checkpoint_path.exists():
        st = torch.load(cfg.checkpoint_path, map_location=device, weights_only=False)
        model.load_state_dict(st.get("model_state_dict", st))

    synth = np.random.default_rng(0).standard_normal((128, 128, 128)).astype(np.float32)
    _bench(model, synth, device, cfg, "synthetic-128")

    if args.f3 and cfg.f3_path.exists():
        cube = volume_io.load_volume(cfg.f3_path)
        il0, il1, xl0, xl1, t0, t1 = args.f3
        sub = volume_io.extract_subvolume(cube, (il0, il1), (xl0, xl1), (t0, t1))
        _bench(model, sub, device, cfg, "F3-subvolume")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
