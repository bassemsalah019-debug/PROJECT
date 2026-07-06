"""Core-engine unit tests: inference, blending, OOM ladder, TTA, XAI, postprocess."""

from __future__ import annotations

import numpy as np
import torch

from seismicfaultnet.core.inference import _gaussian_weight, run_inference
from seismicfaultnet.core.postprocess import postprocess, fault_surface, binarize
from seismicfaultnet.core.uncertainty import run_tta
from seismicfaultnet.core import xai


def test_gaussian_weight_peaks_center():
    w = _gaussian_weight(128)
    assert w.shape == (128, 128, 128)
    assert w[64, 64, 64] == w.max()          # center is the heaviest
    assert w.min() > 0                         # never zero (avoids div-by-zero seams)


def test_inference_shape_and_range(model, cube, device):
    res = run_inference(model, cube, device, patch_size=128, overlap=32,
                        batch_size=1, use_amp=False, oom_ladder=[1])
    assert res.prob.shape == cube.shape
    assert 0.0 <= res.prob.min() <= res.prob.max() <= 1.0
    assert res.oom_rung == "batch 1 (cpu)"
    assert res.patch_size == 128


def test_inference_smaller_than_patch_is_padded(model, device):
    small = np.random.default_rng(0).standard_normal((64, 96, 80)).astype(np.float32)
    res = run_inference(model, small, device, patch_size=128, overlap=32,
                        batch_size=1, use_amp=False, oom_ladder=[1])
    assert res.prob.shape == small.shape       # cropped back to input


def test_oom_ladder_falls_back(model, cube, device, monkeypatch):
    """Simulate OOM at batch 4 → engine reduces the batch to 2 and succeeds (fixed 128³)."""
    import seismicfaultnet.core.inference as inf
    real = inf._sliding_once
    state = {"failed": False}

    def flaky(*args, **kwargs):
        bs = args[5]  # (model, volume, ps, overlap, device, batch_size, ...)
        if bs == 4 and not state["failed"]:
            state["failed"] = True
            raise RuntimeError("CUDA out of memory (simulated)")
        return real(*args, **kwargs)

    monkeypatch.setattr(inf, "_sliding_once", flaky)
    res = run_inference(model, cube, device, patch_size=128, overlap=32,
                        batch_size=4, use_amp=False, oom_ladder=[4, 2, 1])
    assert res.patch_size == 128
    assert "batch 2" in res.oom_rung
    assert any("OOM" in n for n in res.notes)


def test_tta_uncertainty_shapes(model, cube, device):
    res = run_tta(model, cube, device, patch_size=128, overlap=32, batch_size=1,
                  use_amp=False, oom_ladder=[1], passes=3)
    for arr in (res.mean, res.std, res.entropy):
        assert arr.shape == cube.shape
    assert res.std.min() >= 0.0
    assert res.entropy.min() >= 0.0
    assert res.n_passes == 3


def test_xai_gradcam_and_saliency(model, cube, device):
    g = xai.gradcam(model, cube, device, axis=0, index=64, layer_name="decoder1")
    s = xai.saliency(model, cube, device, axis=0, index=64)
    assert g.heatmap.ndim == 2 and 0.0 <= g.heatmap.min() <= g.heatmap.max() <= 1.0
    assert s.heatmap.ndim == 2
    assert "Grad-CAM" in g.method and g.explanation


def test_postprocess_and_marching_cubes(model, cube, device):
    res = run_inference(model, cube, device, patch_size=128, overlap=32,
                        batch_size=1, use_amp=False, oom_ladder=[1])
    post = postprocess(res.prob, threshold=0.5, min_voxels=10)
    assert set(np.unique(binarize(res.prob, 0.5))) <= {0, 1}
    assert "fault_voxel_fraction" in post.stats
    assert "component_count" in post.stats
    # marching cubes runs on a guaranteed-non-empty mask
    mask = (np.abs(cube) > 3).astype(np.uint8)
    surf = fault_surface(mask, level=0.5, decimate=1.0)
    if surf is not None:
        assert surf.verts.shape[1] == 3 and surf.faces.shape[1] == 3
