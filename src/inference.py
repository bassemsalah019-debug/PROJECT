"""
inference.py — Sliding window inference on full 3D seismic volumes.

Supports:
  - Synthetic NPY volumes (128x128x128)
  - Full SEG-Y volumes (e.g. Netherlands F3, 651x951x462) with overlapping patches

The sliding window extracts 128^3 patches with configurable overlap,
runs inference on each, and stitches results into a full probability volume.
"""

import os
import sys
import numpy as np
import torch
from torch.utils.data import DataLoader
from omegaconf import OmegaConf
from typing import Tuple, Optional

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.model import UNet3D


def load_segy_cube(segy_path: str) -> np.ndarray:
    """Load a SEG-Y volume as a 3D cube (inline, crossline, sample).

    Tries strict structured mode first. Falls back to building a zero-padded
    cube from trace headers when the survey polygon is irregular — the public
    F3 volume has 600,515 traces, not the 651x951 = 619,101 of a full
    rectangle, so strict mode cannot be relied on.

    Args:
        segy_path: Path to the SEG-Y file.

    Returns:
        shape (n_inlines, n_crosslines, n_samples), float32. Missing traces
        are zero-filled.
    """
    import segyio

    try:
        with segyio.open(segy_path, iline=189, xline=193) as f:
            return segyio.tools.cube(f).astype(np.float32)
    except (RuntimeError, ValueError) as e:
        print(f"  Strict geometry failed ({e}); rebuilding cube from trace headers...")

    with segyio.open(segy_path, ignore_geometry=True) as f:
        ilines = f.attributes(segyio.TraceField.INLINE_3D)[:]
        xlines = f.attributes(segyio.TraceField.CROSSLINE_3D)[:]
        il_axis = np.unique(ilines)
        xl_axis = np.unique(xlines)
        cube = np.zeros(
            (il_axis.size, xl_axis.size, f.samples.size), dtype=np.float32
        )
        traces = f.trace.raw[:]
        cube[np.searchsorted(il_axis, ilines), np.searchsorted(xl_axis, xlines)] = traces

    return cube


def sliding_window_inference(
    model: torch.nn.Module,
    volume: np.ndarray,
    patch_size: int = 128,
    overlap: int = 32,
    device: torch.device = torch.device("cpu"),
    batch_size: int = 4,
    normalize_patches: bool = True,
    blend: str = "average",
    use_amp: bool = False,
) -> np.ndarray:
    """Run sliding window inference on a full 3D volume.

    Extracts overlapping patches, runs model inference on each,
    and stitches results using (weighted) averaging in overlap regions.

    Args:
        model: Trained 3D U-Net model.
        volume: shape (D, H, W), float32 seismic volume. Every dimension must
            be >= patch_size (pad smaller volumes first — see
            preprocessing.auto_prepare).
        patch_size: Size of cubic patches (default: 128).
        overlap: Overlap between patches in voxels (default: 32).
        device: torch device for inference.
        batch_size: Batch size for inference (patches per forward pass).
        normalize_patches: z-score each patch independently before prediction.
            This matches the training distribution (every training cube was
            z-scored per 128^3 volume); global volume normalization feeds the
            network patch statistics it never saw. Default: True.
        blend: overlap-merge strategy. "average" (default, original behavior)
            weights every patch equally; "gaussian" weights each patch by a
            Gaussian centered on the patch, suppressing window-seam artifacts at
            patch boundaries.
        use_amp: run the forward pass under CUDA mixed precision (float16) to
            cut GPU memory and speed up large volumes. Inference-only; ignored
            on CPU. Default: False.

    Returns:
        shape (D, H, W), float32, probability map in [0, 1].
    """
    model.eval()

    D, H, W = volume.shape
    stride = patch_size - overlap
    ps = patch_size

    # Per-patch merge weights: a scalar 1.0 for plain averaging (identical to
    # the original behavior), or a Gaussian bump for seam-free blending where
    # patch-center voxels are trusted more than patch edges.
    if blend == "gaussian":
        ax = np.arange(ps, dtype=np.float32) - (ps - 1) / 2.0
        g = np.exp(-(ax ** 2) / (2.0 * (ps * 0.125) ** 2))
        weight = g[:, None, None] * g[None, :, None] * g[None, None, :]
        weight = np.maximum(weight / weight.max(), 1e-3).astype(np.float32)
    else:
        weight = np.float32(1.0)

    # Accumulators for weighted averaging over overlaps
    output = np.zeros((D, H, W), dtype=np.float32)
    count = np.zeros((D, H, W), dtype=np.float32)

    # Compute patch coordinates
    coords = []
    i = 0
    while i + ps <= D:
        j = 0
        while j + ps <= H:
            k = 0
            while k + ps <= W:
                coords.append((i, j, k))
                k += stride
            # Handle edge
            if k - stride + ps < W:
                coords.append((i, j, W - ps))
            j += stride
        if j - stride + ps < H:
            k = 0
            while k + ps <= W:
                coords.append((i, H - ps, k))
                k += stride
            if k - stride + ps < W:
                coords.append((i, H - ps, W - ps))
        i += stride
    if i - stride + ps < D:
        j = 0
        while j + ps <= H:
            k = 0
            while k + ps <= W:
                coords.append((D - ps, j, k))
                k += stride
            if k - stride + ps < W:
                coords.append((D - ps, j, W - ps))
            j += stride
        if j - stride + ps < H:
            k = 0
            while k + ps <= W:
                coords.append((D - ps, H - ps, k))
                k += stride
            if k - stride + ps < W:
                coords.append((D - ps, H - ps, W - ps))

    # Deduplicate
    coords = list(set(coords))
    coords.sort()
    print(f"  Total patches: {len(coords)}")

    # Process patches in batches
    with torch.no_grad():
        for batch_start in range(0, len(coords), batch_size):
            batch_coords = coords[batch_start : batch_start + batch_size]

            # Extract patches
            patches = []
            for (i, j, k) in batch_coords:
                patch = volume[i:i + ps, j:j + ps, k:k + ps]
                if normalize_patches:
                    patch = (patch - patch.mean()) / (patch.std() + 1e-8)
                patches.append(patch)

            # Stack and send to device
            batch_tensor = torch.from_numpy(np.stack(patches)).unsqueeze(1).to(device)
            # batch_tensor shape: (B, 1, ps, ps, ps)

            # Inference (optionally under CUDA mixed precision)
            if use_amp and device.type == "cuda":
                with torch.autocast(device_type="cuda", dtype=torch.float16):
                    batch_output = model(batch_tensor)
            else:
                batch_output = model(batch_tensor)
            batch_output = batch_output.float().squeeze(1).cpu().numpy()
            # batch_output shape: (B, ps, ps, ps)

            # Stitch into output volume (weighted average over overlaps)
            for idx, (i, j, k) in enumerate(batch_coords):
                output[i:i + ps, j:j + ps, k:k + ps] += batch_output[idx] * weight
                count[i:i + ps, j:j + ps, k:k + ps] += weight

    # Average overlapping regions
    output = output / np.maximum(count, 1.0)

    return output


def adabn_recalibrate(
    model: torch.nn.Module,
    volume: np.ndarray,
    patch_size: int = 128,
    overlap: int = 32,
    device: torch.device = torch.device("cpu"),
    batch_size: int = 4,
    normalize_patches: bool = True,
    zero_frac_max: float = 0.25,
    max_patches: Optional[int] = None,
    seed: int = 42,
) -> int:
    """Adapt BatchNorm running statistics to the target domain (AdaBN).

    AdaBN (Li et al. 2016, "Revisiting Batch Normalization For Practical Domain
    Adaptation") is label-free, weight-free domain adaptation: every learned
    parameter (conv filters, BN gamma/beta) is kept frozen; only the BatchNorm
    *running* mean/variance are recomputed from unlabeled target-domain data.
    The intuition is that the network's learned feature *directions* transfer,
    but the per-channel activation *statistics* shift between synthetic and real
    seismic — re-estimating them re-centers each layer for F3.

    This resets every BatchNorm layer to cumulative-average accumulation, then
    forwards target patches (same per-patch z-scoring used at inference) so the
    running statistics converge to the F3 activation distribution. Mostly-padded
    patches from the irregular survey polygon are skipped so the zero-fill does
    not contaminate the statistics. The model is returned in eval() mode with
    F3-adapted BN statistics. No gradients, no labels, no weight updates.

    Args:
        model: Trained model with BatchNorm layers.
        volume: shape (D, H, W) target seismic volume.
        patch_size: Cubic patch size (must match the model input, 128).
        overlap: Overlap between estimation patches (stride = patch - overlap).
        device: torch device.
        batch_size: Patches per forward pass.
        normalize_patches: z-score each patch (match the inference input). When
            False the volume is assumed already globally normalized.
        zero_frac_max: Skip patches whose raw zero-fraction exceeds this (polygon
            padding); 0.25 keeps real-data patches only.
        max_patches: Optional cap on the number of estimation patches (random
            subsample, seeded). None uses all real-data patches.
        seed: RNG seed for subsampling.

    Returns:
        Number of patches used to estimate the statistics.
    """
    bn_layers = [
        m for m in model.modules()
        if isinstance(m, torch.nn.modules.batchnorm._BatchNorm)
    ]
    for bn in bn_layers:
        bn.reset_running_stats()
        bn.momentum = None      # cumulative moving average over all batches seen
        bn.train()              # forward updates running_mean / running_var
    # Everything else stays in eval (this model has no dropout).

    D, H, W = volume.shape
    ps = patch_size
    stride = patch_size - overlap

    # Regular interior grid (no edge patches): cleaner statistics than the full
    # inference grid, which deliberately includes polygon-boundary patches.
    grid = [
        (i, j, k)
        for i in range(0, D - ps + 1, stride)
        for j in range(0, H - ps + 1, stride)
        for k in range(0, W - ps + 1, stride)
    ]
    real = [
        (i, j, k) for (i, j, k) in grid
        if (volume[i:i + ps, j:j + ps, k:k + ps] == 0).mean() <= zero_frac_max
    ]
    if max_patches is not None and len(real) > max_patches:
        rng = np.random.default_rng(seed)
        pick = sorted(rng.choice(len(real), size=max_patches, replace=False).tolist())
        real = [real[t] for t in pick]

    print(
        f"  AdaBN: {len(bn_layers)} BatchNorm layers; estimating on {len(real)} "
        f"real-data patches (of {len(grid)} grid positions, "
        f"zero_frac<= {zero_frac_max})"
    )

    n_used = 0
    with torch.no_grad():
        for s in range(0, len(real), batch_size):
            batch = real[s:s + batch_size]
            patches = []
            for (i, j, k) in batch:
                patch = volume[i:i + ps, j:j + ps, k:k + ps]
                if normalize_patches:
                    patch = (patch - patch.mean()) / (patch.std() + 1e-8)
                patches.append(patch)
            batch_tensor = torch.from_numpy(np.stack(patches)).unsqueeze(1).to(device)
            model(batch_tensor)  # forward-only; BN running stats update in place
            n_used += len(patches)

    model.eval()  # finalize: use the freshly estimated F3 statistics
    print(f"  AdaBN: recalibrated BatchNorm statistics over {n_used} patches")
    return n_used


def infer_synthetic(
    checkpoint_path: str = "outputs/checkpoints/best_model.pth",
    config_path: str = "configs/default.yaml",
    sample_index: int = 0,
) -> np.ndarray:
    """Run inference on a single synthetic test volume.

    Args:
        checkpoint_path: Path to model checkpoint.
        config_path: Path to config YAML.
        sample_index: Index of test sample to infer on.

    Returns:
        shape (128, 128, 128), float32 probability map.
    """
    cfg = OmegaConf.load(config_path)
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")

    # Load model
    checkpoint = torch.load(checkpoint_path, map_location=device, weights_only=False)
    model = UNet3D(
        in_channels=cfg.model.in_channels,
        out_channels=cfg.model.out_channels,
        encoder_channels=list(cfg.model.encoder_channels),
        bottleneck_channels=cfg.model.bottleneck_channels,
    ).to(device)
    model.load_state_dict(checkpoint["model_state_dict"])
    model.eval()

    # Load test sample
    seismic_dir = os.path.join(cfg.data.synthetic_dir, "seis")
    import glob

    seismic_paths = sorted(glob.glob(os.path.join(seismic_dir, "*.npy")))
    assert sample_index < len(seismic_paths), (
        f"sample_index {sample_index} out of range (max {len(seismic_paths)-1})"
    )

    volume = np.load(seismic_paths[sample_index]).astype(np.float32)
    volume = (volume - volume.mean()) / (volume.std() + 1e-8)

    print(f"Running inference on synthetic sample {sample_index}...")
    print(f"  Volume shape: {volume.shape}")

    # Direct inference (no sliding window needed for 128^3)
    with torch.no_grad():
        input_tensor = torch.from_numpy(volume).unsqueeze(0).unsqueeze(0).to(device)
        output = model(input_tensor)
        prob_map = output.squeeze().cpu().numpy()

    print(f"  Output shape: {prob_map.shape}")
    print(f"  Probability range: [{prob_map.min():.4f}, {prob_map.max():.4f}]")

    return prob_map


def infer_f3(
    segy_path: str = "data/f3/f3.segy",
    checkpoint_path: str = "outputs/checkpoints/best_model.pth",
    config_path: str = "configs/default.yaml",
    output_path: str = "outputs/f3_prediction.npy",
    adabn: bool = False,
) -> np.ndarray:
    """Run sliding window inference on full F3 SEG-Y volume.

    Args:
        segy_path: Path to F3 SEG-Y file.
        checkpoint_path: Path to model checkpoint.
        config_path: Path to config YAML.
        output_path: Path to save output probability volume.
        adabn: If True, adapt BatchNorm statistics to F3 with AdaBN before
            inference (label-free domain adaptation; weights stay frozen).

    Returns:
        shape (n_inlines, n_crosslines, n_samples), float32 probability map.
    """
    cfg = OmegaConf.load(config_path)
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")

    # Load model
    checkpoint = torch.load(checkpoint_path, map_location=device, weights_only=False)
    model = UNet3D(
        in_channels=cfg.model.in_channels,
        out_channels=cfg.model.out_channels,
        encoder_channels=list(cfg.model.encoder_channels),
        bottleneck_channels=cfg.model.bottleneck_channels,
    ).to(device)
    model.load_state_dict(checkpoint["model_state_dict"])
    model.eval()

    # Load F3 volume
    print(f"Loading F3 volume from {segy_path}...")
    volume = load_segy_cube(segy_path)

    # Per-patch z-scoring matches the training distribution (each training
    # cube was normalized individually); when disabled, fall back to the
    # legacy global volume z-score.
    patch_norm = bool(cfg.inference.get("patch_norm", True))
    if not patch_norm:
        volume = (volume - volume.mean()) / (volume.std() + 1e-8)
    print(f"  Volume shape: {volume.shape} (inlines × crosslines × time)")
    print(f"  Normalization: {'per-patch (training-matched)' if patch_norm else 'global volume'}")

    # AdaBN: adapt BatchNorm running statistics to F3 before inference.
    if adabn:
        print("Adapting BatchNorm statistics to F3 (AdaBN; weights frozen)...")
        adabn_recalibrate(
            model=model,
            volume=volume,
            patch_size=cfg.inference.patch_size,
            overlap=cfg.inference.overlap,
            device=device,
            batch_size=cfg.training.batch_size,
            normalize_patches=patch_norm,
        )

    # Sliding window inference
    print("Running sliding window inference...")
    prob_map = sliding_window_inference(
        model=model,
        volume=volume,
        patch_size=cfg.inference.patch_size,
        overlap=cfg.inference.overlap,
        device=device,
        batch_size=cfg.training.batch_size,
        normalize_patches=patch_norm,
    )

    print(f"  Output shape: {prob_map.shape}")
    print(f"  Probability range: [{prob_map.min():.4f}, {prob_map.max():.4f}]")

    # Save output
    os.makedirs(os.path.dirname(output_path), exist_ok=True)
    np.save(output_path, prob_map)
    print(f"  Saved to: {output_path}")

    return prob_map


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="Run inference on seismic volumes")
    parser.add_argument(
        "--mode",
        type=str,
        choices=["synthetic", "f3"],
        default="synthetic",
        help="Inference mode: synthetic or f3",
    )
    parser.add_argument(
        "--checkpoint",
        type=str,
        default="outputs/checkpoints/best_model.pth",
        help="Path to model checkpoint",
    )
    parser.add_argument(
        "--config",
        type=str,
        default="configs/default.yaml",
        help="Path to configuration YAML",
    )
    parser.add_argument(
        "--sample-index",
        type=int,
        default=0,
        help="Index of synthetic sample (for synthetic mode)",
    )
    parser.add_argument(
        "--segy-path",
        type=str,
        default="data/f3/f3.segy",
        help="Path to F3 SEG-Y file (for f3 mode)",
    )
    parser.add_argument(
        "--output",
        type=str,
        default="outputs/f3_prediction.npy",
        help="Path to save output (for f3 mode)",
    )
    parser.add_argument(
        "--adabn",
        action="store_true",
        help="Adapt BatchNorm statistics to F3 before inference (f3 mode)",
    )
    args = parser.parse_args()

    if args.mode == "synthetic":
        infer_synthetic(args.checkpoint, args.config, args.sample_index)
    else:
        # Avoid clobbering the per-patch baseline when --adabn uses the default path.
        output = args.output
        if args.adabn and output == "outputs/f3_prediction.npy":
            output = "outputs/f3_prediction_adabn.npy"
        infer_f3(args.segy_path, args.checkpoint, args.config, output, adabn=args.adabn)
