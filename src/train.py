"""
train.py — Full training loop for seismic fault detection.

Features:
  - Loads config from configs/default.yaml via OmegaConf
  - BCEDice loss with pos_weight for class imbalance
  - Adam optimizer with ReduceLROnPlateau scheduler
  - Early stopping on validation F1
  - TensorBoard logging (train_loss, val_loss, val_F1, val_IoU)
  - Console output: epoch | train_loss | val_F1 | val_IoU | lr
  - Checkpoint saving by best val_F1
"""

import os
import sys
import time
import numpy as np
import torch
import torch.nn as nn
from torch.utils.tensorboard import SummaryWriter
from omegaconf import OmegaConf
from tqdm import tqdm

# Add project root to path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.dataset import SeismicDataset, create_dataloaders
from src.model import UNet3D
from src.losses import BCEDiceLoss


def compute_metrics(pred: torch.Tensor, target: torch.Tensor, threshold: float = 0.5):
    """Compute F1, IoU, Dice, Precision, Recall from predictions and targets.

    Args:
        pred: shape (B, 1, D, H, W), sigmoid probabilities.
        target: shape (B, 1, D, H, W), binary ground truth.
        threshold: Threshold for binarizing predictions.

    Returns:
        dict with keys: F1, IoU, Dice, Precision, Recall
    """
    pred_bin = (pred > threshold).float()

    # Flatten per sample
    pred_flat = pred_bin.view(pred_bin.size(0), -1)
    target_flat = target.view(target.size(0), -1)

    tp = (pred_flat * target_flat).sum(dim=1)
    fp = (pred_flat * (1 - target_flat)).sum(dim=1)
    fn = ((1 - pred_flat) * target_flat).sum(dim=1)

    precision = tp / (tp + fp + 1e-8)
    recall = tp / (tp + fn + 1e-8)
    f1 = 2 * tp / (2 * tp + fp + fn + 1e-8)
    iou = tp / (tp + fp + fn + 1e-8)
    dice = f1  # Dice = F1 for binary case

    return {
        "F1": f1.mean().item(),
        "IoU": iou.mean().item(),
        "Dice": dice.mean().item(),
        "Precision": precision.mean().item(),
        "Recall": recall.mean().item(),
    }


def validate(model, val_loader, criterion, device):
    """Run validation and compute metrics.

    Args:
        model: The 3D U-Net model.
        val_loader: Validation DataLoader.
        criterion: Loss function.
        device: torch device.

    Returns:
        dict with val_loss, val_F1, val_IoU, val_Dice, val_Precision, val_Recall
    """
    model.eval()
    total_loss = 0.0
    all_metrics = {"F1": [], "IoU": [], "Dice": [], "Precision": [], "Recall": []}

    with torch.no_grad():
        for seismic, fault in val_loader:
            seismic = seismic.to(device)
            fault = fault.to(device)

            output = model(seismic)
            loss = criterion(output, fault)

            total_loss += loss.item()

            metrics = compute_metrics(output, fault)
            for key in all_metrics:
                all_metrics[key].append(metrics[key])

    avg_loss = total_loss / len(val_loader)
    avg_metrics = {f"val_{key}": np.mean(vals) for key, vals in all_metrics.items()}

    return {"val_loss": avg_loss, **avg_metrics}


def train(config_path: str = "configs/default.yaml"):
    """Main training function.

    Args:
        config_path: Path to YAML configuration file.
    """
    # Load configuration
    cfg = OmegaConf.load(config_path)

    # Setup device
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    print(f"Device: {device}")
    if device.type == "cuda":
        print(f"GPU: {torch.cuda.get_device_name(0)}")
        print(f"GPU Memory: {torch.cuda.get_device_properties(0).total_memory / 1e9:.1f} GB")

    # Create output directories
    os.makedirs(cfg.output.checkpoint_dir, exist_ok=True)
    os.makedirs(cfg.logging.tensorboard_dir, exist_ok=True)

    # Setup TensorBoard
    writer = SummaryWriter(cfg.logging.tensorboard_dir)

    # Seed everything for reproducibility (42 matches the split seed used
    # by evaluate.py and the notebooks — do not change one without the others)
    torch.manual_seed(42)
    torch.cuda.manual_seed_all(42)

    # Create data splits (from 200 total samples)
    total_samples = cfg.data.train_split + cfg.data.val_split + cfg.data.test_split
    indices = list(range(total_samples))
    np.random.seed(42)
    np.random.shuffle(indices)

    train_indices = indices[: cfg.data.train_split]
    val_indices = indices[cfg.data.train_split : cfg.data.train_split + cfg.data.val_split]
    test_indices = indices[cfg.data.train_split + cfg.data.val_split :]

    print(f"Data splits: train={len(train_indices)}, val={len(val_indices)}, test={len(test_indices)}")

    # Create dataloaders
    seismic_dir = os.path.join(cfg.data.synthetic_dir, "seis")
    fault_dir = os.path.join(cfg.data.synthetic_dir, "fault")

    train_loader, val_loader, test_loader = create_dataloaders(
        seismic_dir=seismic_dir,
        fault_dir=fault_dir,
        train_indices=train_indices,
        val_indices=val_indices,
        test_indices=test_indices,
        batch_size=cfg.training.batch_size,
        num_workers=cfg.data.num_workers,
        aug_config=dict(cfg.augmentation),
    )

    print(f"Train batches: {len(train_loader)}, Val batches: {len(val_loader)}")

    # Create model
    model = UNet3D(
        in_channels=cfg.model.in_channels,
        out_channels=cfg.model.out_channels,
        encoder_channels=list(cfg.model.encoder_channels),
        bottleneck_channels=cfg.model.bottleneck_channels,
    ).to(device)

    total_params = sum(p.numel() for p in model.parameters())
    print(f"Model parameters: {total_params:,}")

    # Loss function
    criterion = BCEDiceLoss(
        pos_weight=cfg.training.pos_weight,
        bce_weight=cfg.training.bce_weight,
        dice_weight=cfg.training.dice_weight,
    )

    # Optimizer
    optimizer = torch.optim.Adam(
        model.parameters(),
        lr=cfg.training.learning_rate,
        weight_decay=cfg.training.weight_decay,
    )

    # LR Scheduler — tracks validation F1 (mode='max')
    scheduler = torch.optim.lr_scheduler.ReduceLROnPlateau(
        optimizer,
        mode=cfg.training.lr_scheduler.mode,
        patience=cfg.training.lr_scheduler.patience,
        factor=cfg.training.lr_scheduler.factor,
    )

    # Training loop (best starts at -1 so the first epoch always checkpoints)
    best_val_f1 = -1.0
    patience_counter = 0
    start_epoch = 0

    print(f"\n{'='*70}")
    print(f"{'Epoch':>6} | {'Train Loss':>12} | {'Val Loss':>10} | {'Val F1':>8} | {'Val IoU':>8} | {'LR':>10}")
    print(f"{'='*70}")

    for epoch in range(start_epoch, cfg.training.epochs):
        epoch_start = time.time()

        # Training phase
        model.train()
        train_loss = 0.0
        pbar = tqdm(train_loader, desc=f"Epoch {epoch+1}/{cfg.training.epochs}", leave=False)

        for batch_idx, (seismic, fault) in enumerate(pbar):
            seismic = seismic.to(device)
            fault = fault.to(device)

            # Forward pass
            optimizer.zero_grad()
            output = model(seismic)
            loss = criterion(output, fault)

            # Backward pass
            loss.backward()
            optimizer.step()

            train_loss += loss.item()
            pbar.set_postfix({"loss": f"{loss.item():.4f}"})

        avg_train_loss = train_loss / len(train_loader)

        # Validation phase
        val_results = validate(model, val_loader, criterion, device)

        # Update scheduler
        scheduler.step(val_results["val_F1"])

        # Get current learning rate
        current_lr = optimizer.param_groups[0]["lr"]

        # Log to TensorBoard
        writer.add_scalar("train_loss", avg_train_loss, epoch)
        writer.add_scalar("val_loss", val_results["val_loss"], epoch)
        writer.add_scalar("val_F1", val_results["val_F1"], epoch)
        writer.add_scalar("val_IoU", val_results["val_IoU"], epoch)
        writer.add_scalar("learning_rate", current_lr, epoch)

        # Console output
        epoch_time = time.time() - epoch_start
        print(
            f"{epoch+1:>6} | {avg_train_loss:>12.4f} | {val_results['val_loss']:>10.4f} | "
            f"{val_results['val_F1']:>8.4f} | {val_results['val_IoU']:>8.4f} | "
            f"{current_lr:>10.6f} | {epoch_time:.1f}s"
        )

        # Checkpoint: save best model by val_F1
        if val_results["val_F1"] > best_val_f1:
            best_val_f1 = val_results["val_F1"]
            patience_counter = 0

            checkpoint_path = os.path.join(cfg.output.checkpoint_dir, "best_model.pth")
            torch.save(
                {
                    "epoch": epoch,
                    "model_state_dict": model.state_dict(),
                    "optimizer_state_dict": optimizer.state_dict(),
                    "val_F1": best_val_f1,
                    "val_IoU": val_results["val_IoU"],
                    "config": OmegaConf.to_container(cfg),
                },
                checkpoint_path,
            )
            print(f"  -> Saved best model (val_F1={best_val_f1:.4f})")
        else:
            patience_counter += 1

        # Early stopping
        if patience_counter >= cfg.training.early_stopping_patience:
            print(f"\nEarly stopping at epoch {epoch+1} (patience={cfg.training.early_stopping_patience})")
            break

    # Final summary
    print(f"\n{'='*70}")
    print(f"Training complete!")
    print(f"Best val_F1: {best_val_f1:.4f}")
    print(f"Checkpoint saved to: {cfg.output.checkpoint_dir}/best_model.pth")

    # Close TensorBoard writer
    writer.close()

    return model


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="Train 3D U-Net for fault detection")
    parser.add_argument(
        "--config",
        type=str,
        default="configs/default.yaml",
        help="Path to configuration YAML file",
    )
    args = parser.parse_args()

    train(config_path=args.config)
