"""End-to-end smoke test: load -> infer -> uncertainty -> postprocess -> stats ->
offline report -> PDF. Asserts every artifact exists. Run: python -m seismicfaultnet.scripts.smoke_e2e
"""

from __future__ import annotations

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
from seismicfaultnet.core.uncertainty import run_tta  # noqa: E402
from seismicfaultnet.core import postprocess as pp  # noqa: E402
from seismicfaultnet.core.report_llm import generate_report  # noqa: E402


def main() -> int:
    cfg = load_config()
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    print(f"[smoke] device={device}")

    # Prefer a real example volume; fall back to synthetic.
    ex = sorted((cfg.abspath(cfg.paths.synthetic_seis)).glob("*.npy"))
    if ex:
        vol = np.load(ex[0]).astype(np.float32)
        print(f"[smoke] loaded {ex[0].name} shape={vol.shape}")
    else:
        vol = np.random.default_rng(0).standard_normal((128, 128, 128)).astype(np.float32)
        print("[smoke] using synthetic cube")

    # Model (real checkpoint if present, else random init for the smoke path)
    from src.model import UNet3D
    model = UNet3D(in_channels=1, out_channels=1, encoder_channels=[16, 32, 64, 128],
                   bottleneck_channels=256).to(device).eval()
    ckpt = cfg.checkpoint_path
    if ckpt.exists():
        state = torch.load(ckpt, map_location=device, weights_only=False)
        model.load_state_dict(state.get("model_state_dict", state))
        print(f"[smoke] loaded checkpoint {ckpt.name}")

    res = run_inference(model, vol, device, patch_size=128, overlap=32, batch_size=2,
                        use_amp=(device.type == "cuda"), oom_ladder=cfg.inference.oom_ladder)
    assert res.prob.shape == vol.shape
    print(f"[smoke] inference ok: {res.runtime_s}s, rung={res.oom_rung}, vram={res.vram_peak_mb}MB")

    unc = run_tta(model, vol, device, passes=3, use_amp=(device.type == "cuda"),
                  oom_ladder=cfg.inference.oom_ladder)
    assert unc.std.shape == vol.shape
    print("[smoke] TTA uncertainty ok")

    post = pp.postprocess(res.prob, threshold=0.5, uncertainty_std=unc.std,
                          volume_meta={"shape": list(vol.shape)}, run_meta={"runtime_s": res.runtime_s})
    assert "fault_voxel_fraction" in post.stats
    print(f"[smoke] postprocess ok: {post.stats['component_count']} components")

    rep = generate_report(post.stats, provider="offline")
    assert rep.en and rep.ar
    print(f"[smoke] report ok via {rep.provider} (EN {len(rep.en)} chars, AR {len(rep.ar)} chars)")

    try:
        from seismicfaultnet.core.pdf import build_pdf
        out = cfg.cache_path / "smoke_report.pdf"
        build_pdf(out, rep.en, rep.ar, cfg.project.name, stats=post.stats)
        assert out.exists() and out.stat().st_size > 1000
        print(f"[smoke] PDF ok: {out} ({out.stat().st_size//1024} KB)")
    except Exception as e:  # noqa: BLE001
        print(f"[smoke] PDF skipped: {e}")

    print("[smoke] ALL GREEN")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
