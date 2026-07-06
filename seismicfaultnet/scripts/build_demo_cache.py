"""Pre-compute inference for the example volumes so the live demo is instant.

Run: python -m seismicfaultnet.scripts.build_demo_cache [--n 3]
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
from seismicfaultnet.core import cache as cache_mod, volume_io  # noqa: E402
from seismicfaultnet.core.inference import run_inference  # noqa: E402


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--n", type=int, default=3)
    args = ap.parse_args()

    cfg = load_config()
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    from src.model import UNet3D
    model = UNet3D(1, 1, [16, 32, 64, 128], 256).to(device).eval()
    if cfg.checkpoint_path.exists():
        st = torch.load(cfg.checkpoint_path, map_location=device, weights_only=False)
        model.load_state_dict(st.get("model_state_dict", st))

    examples = sorted(cfg.abspath(cfg.paths.synthetic_seis).glob("*.npy"))[: args.n]
    for path in examples:
        vol = np.load(path).astype(np.float32)
        region = (0, vol.shape[0], 0, vol.shape[1], 0, vol.shape[2])
        params = dict(patch=cfg.inference.patch_size, overlap=cfg.inference.overlap,
                      blend=cfg.inference.blend, amp=cfg.inference.use_amp)
        key = cache_mod.make_key(f"example {path.name}", region, params)
        res = run_inference(model, vol, device, patch_size=cfg.inference.patch_size,
                            overlap=cfg.inference.overlap, batch_size=cfg.inference.batch_size,
                            use_amp=(device.type == "cuda"), oom_ladder=cfg.inference.oom_ladder)
        cache_mod.save(cfg.cache_path, key, {"prob": res.prob.astype(np.float16)},
                       {"label": f"example {path.name}", "region": region,
                        "shape": list(res.prob.shape), "runtime_s": res.runtime_s,
                        "device": res.device, "rung": res.oom_rung})
        print(f"cached {path.name}: {res.runtime_s}s ({res.device}) key={key}")
    print("demo cache built.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
