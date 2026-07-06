"""
losses.py — Loss functions for seismic fault detection.

Implements:
  - BCEDiceLoss: Combined BCE (with pos_weight) + Dice loss
  - WeightedBCELoss: BCE with positive class weighting

The combined loss handles severe class imbalance where faults < 1% of voxels.
"""

import torch
import torch.nn as nn
from typing import Optional


class WeightedBCELoss(nn.Module):
    """Binary Cross-Entropy loss with positive class weighting.

    Uses pos_weight to handle class imbalance. A pos_weight of 10
    means false negatives are penalized 10x more than false positives.

    Args:
        pos_weight (float): Weight for positive class (faults). Default: 10.0.
    """

    def __init__(self, pos_weight: float = 10.0) -> None:
        super().__init__()
        self.pos_weight = pos_weight

    def forward(self, pred: torch.Tensor, target: torch.Tensor) -> torch.Tensor:
        """Compute weighted BCE loss.

        Args:
            pred: shape (B, 1, D, H, W), sigmoid probabilities in [0, 1].
            target: shape (B, 1, D, H, W), binary ground truth {0, 1}.

        Returns:
            Scalar loss tensor.
        """
        assert pred.shape == target.shape, (
            f"Shape mismatch: pred {pred.shape} vs target {target.shape}"
        )

        # Clamp predictions to avoid log(0)
        pred = torch.clamp(pred, min=1e-7, max=1 - 1e-7)

        # Compute weighted BCE manually
        # pos_weight increases the loss for positive (fault) targets
        weight = torch.where(target == 1, self.pos_weight, 1.0)
        bce = -weight * (target * torch.log(pred) + (1 - target) * torch.log(1 - pred))
        return bce.mean()


class DiceLoss(nn.Module):
    """Dice loss for binary segmentation.

    Dice = 2 * |pred ∩ target| / (|pred| + |target|)
    Loss = 1 - Dice

    Args:
        smooth (float): Smoothing factor to avoid division by zero. Default: 1e-5.
    """

    def __init__(self, smooth: float = 1e-5) -> None:
        super().__init__()
        self.smooth = smooth

    def forward(self, pred: torch.Tensor, target: torch.Tensor) -> torch.Tensor:
        """Compute Dice loss.

        Args:
            pred: shape (B, 1, D, H, W), sigmoid probabilities in [0, 1].
            target: shape (B, 1, D, H, W), binary ground truth {0, 1}.

        Returns:
            Scalar loss tensor.
        """
        assert pred.shape == target.shape, (
            f"Shape mismatch: pred {pred.shape} vs target {target.shape}"
        )

        # Flatten spatial dimensions
        pred_flat = pred.view(pred.size(0), -1)
        target_flat = target.view(target.size(0), -1)

        # Compute intersection and union
        intersection = (pred_flat * target_flat).sum(dim=1)
        union = pred_flat.sum(dim=1) + target_flat.sum(dim=1)

        # Dice coefficient per sample
        dice = (2.0 * intersection + self.smooth) / (union + self.smooth)

        # Loss = 1 - mean dice
        return 1.0 - dice.mean()


class BCEDiceLoss(nn.Module):
    """Combined BCE + Dice loss for seismic fault detection.

    Loss = bce_weight * BCE(pos_weight) + dice_weight * (1 - Dice)

    Default: 0.5 * BCE(pos_weight=10) + 0.5 * (1 - Dice)

    This handles the severe class imbalance in fault detection where
    fault voxels are < 1% of total voxels.

    Args:
        pos_weight (float): Positive class weight for BCE. Default: 10.0.
        bce_weight (float): Weight for BCE component. Default: 0.5.
        dice_weight (float): Weight for Dice component. Default: 0.5.
    """

    def __init__(
        self,
        pos_weight: float = 10.0,
        bce_weight: float = 0.5,
        dice_weight: float = 0.5,
    ) -> None:
        super().__init__()
        self.bce_weight = bce_weight
        self.dice_weight = dice_weight
        self.bce = WeightedBCELoss(pos_weight=pos_weight)
        self.dice = DiceLoss()

    def forward(self, pred: torch.Tensor, target: torch.Tensor) -> torch.Tensor:
        """Compute combined BCEDice loss.

        Args:
            pred: shape (B, 1, D, H, W), sigmoid probabilities in [0, 1].
            target: shape (B, 1, D, H, W), binary ground truth {0, 1}.

        Returns:
            Scalar loss tensor.
        """
        bce_loss = self.bce(pred, target)
        dice_loss = self.dice(pred, target)
        total_loss = self.bce_weight * bce_loss + self.dice_weight * dice_loss
        return total_loss


# ---------------------------------------------------------------------------
# Test: run `python -m src.losses` to verify loss computation
# ---------------------------------------------------------------------------
if __name__ == "__main__":
    print("=== Loss Module Test ===")

    # Test cases
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")

    # Case 1: Perfect prediction
    pred_perfect = torch.ones(2, 1, 128, 128, 128, device=device)
    target_all_ones = torch.ones(2, 1, 128, 128, 128, device=device)
    target_all_zeros = torch.zeros(2, 1, 128, 128, 128, device=device)

    bce_dice = BCEDiceLoss(pos_weight=10.0, bce_weight=0.5, dice_weight=0.5)

    # Perfect prediction on all-ones target
    loss_perfect = bce_dice(pred_perfect, target_all_ones)
    print(f"Perfect prediction (target=1): loss = {loss_perfect.item():.6f}")
    assert loss_perfect.item() < 0.1, f"Perfect prediction loss should be near 0, got {loss_perfect.item()}"

    # Case 2: Worst prediction (predicting 0 when target is 1)
    pred_zeros = torch.zeros(2, 1, 128, 128, 128, device=device)
    loss_worst = bce_dice(pred_zeros, target_all_ones)
    print(f"Worst prediction (target=1, pred=0): loss = {loss_worst.item():.4f}")
    assert loss_worst.item() > 1.0, f"Worst prediction loss should be high, got {loss_worst.item()}"

    # Case 3: All-zeros target with zero prediction (should be low loss)
    loss_zero = bce_dice(pred_zeros, target_all_zeros)
    print(f"Zero prediction (target=0): loss = {loss_zero.item():.6f}")
    assert loss_zero.item() < 0.1, f"Zero-target zero-pred loss should be near 0, got {loss_zero.item()}"

    # Case 4: Random prediction
    pred_random = torch.rand(2, 1, 128, 128, 128, device=device)
    loss_random = bce_dice(pred_random, target_all_ones)
    print(f"Random prediction (target=1): loss = {loss_random.item():.4f}")

    # Test individual losses
    bce_only = WeightedBCELoss(pos_weight=10.0)
    dice_only = DiceLoss()

    bce_val = bce_only(pred_perfect, target_all_ones)
    dice_val = dice_only(pred_perfect, target_all_ones)
    print(f"\nIndividual losses (perfect pred, target=1):")
    print(f"  BCE:   {bce_val.item():.6f}")
    print(f"  Dice:  {dice_val.item():.6f}")

    print("\n=== ALL TESTS PASSED ===")
