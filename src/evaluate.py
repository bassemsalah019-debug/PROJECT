"""
evaluate.py — Evaluation metrics for seismic fault detection.

Computes per-volume and aggregate metrics:
  - F1-score
  - IoU (Intersection over Union)
  - Dice coefficient
  - Precision
  - Recall

Threshold: 0.5 on sigmoid output.
Reported as: mean ± std across test volumes.
"""

import os
import sys
import numpy as np
import torch
from torch.utils.data import DataLoader
from omegaconf import OmegaConf
from typing import Dict, List, Optional, Tuple

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.dataset import SeismicDataset
from src.model import UNet3D


def compute_volume_metrics(
    pred: torch.Tensor, target: torch.Tensor, threshold: float = 0.5
) -> Dict[str, float]:
    """Compute all metrics for a single volume.

    Args:
        pred: shape (1, 1, D, H, W), sigmoid probabilities.
        target: shape (1, 1, D, H, W), binary ground truth.
        threshold: Binarization threshold.

    Returns:
        dict with keys: F1, IoU, Dice, Precision, Recall
    """
    pred_bin = (pred > threshold).float()

    pred_flat = pred_bin.view(-1)
    target_flat = target.view(-1)

    tp = (pred_flat * target_flat).sum().item()
    fp = (pred_flat * (1 - target_flat)).sum().item()
    fn = ((1 - pred_flat) * target_flat).sum().item()
    tn = ((1 - pred_flat) * (1 - target_flat)).sum().item()

    precision = tp / (tp + fp + 1e-8)
    recall = tp / (tp + fn + 1e-8)
    f1 = 2 * tp / (2 * tp + fp + fn + 1e-8)
    iou = tp / (tp + fp + fn + 1e-8)
    dice = f1  # Dice = F1 for binary

    return {
        "F1": f1,
        "IoU": iou,
        "Dice": dice,
        "Precision": precision,
        "Recall": recall,
    }


def evaluate_model(
    model: torch.nn.Module,
    test_loader: DataLoader,
    device: torch.device,
    threshold: float = 0.5,
) -> Tuple[Dict[str, float], Dict[str, float], List[Dict[str, float]]]:
    """Evaluate model on test set.

    Computes per-volume metrics and returns mean ± std.

    Args:
        model: Trained 3D U-Net model.
        test_loader: Test DataLoader.
        device: torch device.
        threshold: Binarization threshold (default: 0.5).

    Returns:
        Tuple[Dict, Dict, List[Dict]]:
            mean_metrics: Mean of each metric across test volumes.
            std_metrics: Std of each metric across test volumes.
            per_volume_metrics: List of metric dicts per volume.
    """
    model.eval()
    per_volume_metrics = []

    with torch.no_grad():
        for batch_idx, (seismic, fault) in enumerate(test_loader):
            seismic = seismic.to(device)
            fault = fault.to(device)

            output = model(seismic)

            # Compute metrics per sample in batch
            for i in range(seismic.size(0)):
                pred_i = output[i : i + 1]
                target_i = fault[i : i + 1]
                metrics = compute_volume_metrics(pred_i, target_i, threshold)
                per_volume_metrics.append(metrics)

    # Aggregate: mean and std
    metric_keys = ["F1", "IoU", "Dice", "Precision", "Recall"]
    mean_metrics = {}
    std_metrics = {}

    for key in metric_keys:
        values = [m[key] for m in per_volume_metrics]
        mean_metrics[key] = np.mean(values)
        std_metrics[key] = np.std(values)

    return mean_metrics, std_metrics, per_volume_metrics


def print_evaluation_table(
    mean_metrics: Dict[str, float],
    std_metrics: Dict[str, float],
    per_volume_metrics: List[Dict[str, float]],
) -> None:
    """Print formatted evaluation results.

    Args:
        mean_metrics: Mean of each metric.
        std_metrics: Std of each metric.
        per_volume_metrics: Per-volume metric dicts.
    """
    print("\n" + "=" * 70)
    print("EVALUATION RESULTS")
    print("=" * 70)

    # Summary table (mean ± std)
    print(f"\n{'Metric':>12} | {'Mean':>8} | {'Std':>8}")
    print("-" * 35)
    for key in ["F1", "IoU", "Dice", "Precision", "Recall"]:
        print(f"{key:>12} | {mean_metrics[key]:>8.4f} | {std_metrics[key]:>8.4f}")

    # Per-volume breakdown
    print(f"\n{'='*70}")
    print(f"{'Volume':>8} | {'F1':>8} | {'IoU':>8} | {'Dice':>8} | {'Prec':>8} | {'Rec':>8}")
    print("-" * 70)
    for i, m in enumerate(per_volume_metrics):
        print(
            f"{i:>8} | {m['F1']:>8.4f} | {m['IoU']:>8.4f} | {m['Dice']:>8.4f} | "
            f"{m['Precision']:>8.4f} | {m['Recall']:>8.4f}"
        )

    # Target check
    print(f"\n{'='*70}")
    target_f1 = 0.87
    if mean_metrics["F1"] >= target_f1:
        print(f"TARGET MET: F1 = {mean_metrics['F1']:.4f} >= {target_f1}")
    else:
        print(f"TARGET NOT MET: F1 = {mean_metrics['F1']:.4f} < {target_f1}")
    print("=" * 70)


def evaluate_from_checkpoint(
    checkpoint_path: str = "outputs/checkpoints/best_model.pth",
    config_path: str = "configs/default.yaml",
    seismic_dir: Optional[str] = None,
    fault_dir: Optional[str] = None,
) -> Tuple[Dict[str, float], Dict[str, float]]:
    """Load model from checkpoint and evaluate.

    By default evaluates on the held-out test split of the training data.
    If seismic_dir and fault_dir are given, evaluates on ALL volumes in
    those directories instead (e.g. the official FaultSeg3D validation set
    in data/synthetic/validation/).

    Args:
        checkpoint_path: Path to saved model checkpoint.
        config_path: Path to configuration YAML.
        seismic_dir: Optional directory of seismic volumes (.npy or .dat).
        fault_dir: Optional directory of fault masks (.npy or .dat).

    Returns:
        Tuple[Dict, Dict]: (mean_metrics, std_metrics)
    """
    cfg = OmegaConf.load(config_path)
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")

    # Load checkpoint (weights_only=False: trusted local file, torch>=2.6
    # would otherwise reject the embedded config dict)
    checkpoint = torch.load(checkpoint_path, map_location=device, weights_only=False)
    print(f"Loaded checkpoint from epoch {checkpoint['epoch']+1}")
    print(f"Checkpoint val_F1: {checkpoint['val_F1']:.4f}")

    # Recreate model
    model = UNet3D(
        in_channels=cfg.model.in_channels,
        out_channels=cfg.model.out_channels,
        encoder_channels=list(cfg.model.encoder_channels),
        bottleneck_channels=cfg.model.bottleneck_channels,
    ).to(device)
    model.load_state_dict(checkpoint["model_state_dict"])

    # Create evaluation dataset
    if seismic_dir is not None and fault_dir is not None:
        # Evaluate on every volume in the given directories
        test_subset = SeismicDataset(seismic_dir, fault_dir, augment=False)
        print(f"Evaluating on all {len(test_subset)} volumes in {seismic_dir}")
    else:
        # Default: held-out test split (same seed as training)
        total_samples = cfg.data.train_split + cfg.data.val_split + cfg.data.test_split
        indices = list(range(total_samples))
        np.random.seed(42)
        np.random.shuffle(indices)
        test_indices = indices[cfg.data.train_split + cfg.data.val_split :]

        split_seismic_dir = os.path.join(cfg.data.synthetic_dir, "seis")
        split_fault_dir = os.path.join(cfg.data.synthetic_dir, "fault")

        test_dataset = SeismicDataset(split_seismic_dir, split_fault_dir, augment=False)
        from torch.utils.data import Subset

        test_subset = Subset(test_dataset, test_indices)
    test_loader = DataLoader(
        test_subset,
        batch_size=cfg.training.batch_size,
        shuffle=False,
        num_workers=cfg.data.num_workers,
        pin_memory=True,
    )

    # Evaluate
    mean_metrics, std_metrics, per_volume = evaluate_model(
        model, test_loader, device, threshold=cfg.inference.threshold
    )

    print_evaluation_table(mean_metrics, std_metrics, per_volume)

    return mean_metrics, std_metrics


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="Evaluate trained model")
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
        "--seismic-dir",
        type=str,
        default=None,
        help="Evaluate all volumes in this directory instead of the test split "
        "(e.g. data/synthetic/validation/seis)",
    )
    parser.add_argument(
        "--fault-dir",
        type=str,
        default=None,
        help="Fault mask directory matching --seismic-dir "
        "(e.g. data/synthetic/validation/fault)",
    )
    args = parser.parse_args()

    if (args.seismic_dir is None) != (args.fault_dir is None):
        parser.error("--seismic-dir and --fault-dir must be given together")

    evaluate_from_checkpoint(
        args.checkpoint, args.config, args.seismic_dir, args.fault_dir
    )
