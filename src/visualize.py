"""
visualize.py — Visualization for seismic fault detection results.

Generates:
  - 2D slice figures: inline / crossline / timeslice
    with seismic (gray) + predicted fault overlay (red, alpha=0.5)
  - 3D visualization with PyVista
"""

import os
import sys
import numpy as np
import matplotlib.pyplot as plt
import matplotlib.colors as mcolors
from typing import Optional, Tuple

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


def plot_slice_with_fault_overlay(
    seismic: np.ndarray,
    fault_pred: np.ndarray,
    fault_gt: Optional[np.ndarray] = None,
    slice_idx: Optional[int] = None,
    axis: int = 0,
    title: str = "",
    save_path: Optional[str] = None,
    threshold: float = 0.5,
    alpha: float = 0.5,
) -> plt.Figure:
    """Plot a 2D slice with seismic (gray) and fault overlay (red).

    Args:
        seismic: shape (D, H, W), seismic amplitude volume.
        fault_pred: shape (D, H, W), predicted fault probability map.
        fault_gt: shape (D, H, W), optional ground truth fault mask.
        slice_idx: Index of slice to display. If None, uses middle slice.
        axis: Axis along which to slice (0=inline, 1=crossline, 2=timeslice).
        title: Plot title.
        save_path: Path to save figure. If None, not saved.
        threshold: Threshold for binarizing fault prediction.
        alpha: Transparency for fault overlay.

    Returns:
        matplotlib Figure object.
    """
    if slice_idx is None:
        slice_idx = seismic.shape[axis] // 2

    # Extract 2D slices
    if axis == 0:
        seis_slice = seismic[slice_idx, :, :]
        pred_slice = fault_pred[slice_idx, :, :]
        gt_slice = fault_gt[slice_idx, :, :] if fault_gt is not None else None
        xlabel, ylabel = "Crossline", "Time/Depth"
        slice_label = f"Inline {slice_idx}"
    elif axis == 1:
        seis_slice = seismic[:, slice_idx, :]
        pred_slice = fault_pred[:, slice_idx, :]
        gt_slice = fault_gt[:, slice_idx, :] if fault_gt is not None else None
        xlabel, ylabel = "Inline", "Time/Depth"
        slice_label = f"Crossline {slice_idx}"
    else:
        seis_slice = seismic[:, :, slice_idx]
        pred_slice = fault_pred[:, :, slice_idx]
        gt_slice = fault_gt[:, :, slice_idx] if fault_gt is not None else None
        xlabel, ylabel = "Inline", "Crossline"
        slice_label = f"Timeslice {slice_idx}"

    # Create figure
    if fault_gt is not None:
        fig, axes = plt.subplots(1, 3, figsize=(18, 6))
    else:
        fig, axes = plt.subplots(1, 2, figsize=(12, 6))

    # Plot seismic with predicted fault overlay
    ax = axes[0]
    ax.imshow(seis_slice.T, cmap="gray", aspect="auto", origin="lower")
    fault_binary = (pred_slice > threshold).astype(float)
    # Create red overlay
    red_overlay = np.zeros((*fault_binary.shape, 4))
    red_overlay[:, :, 0] = 1.0  # Red channel
    red_overlay[:, :, 3] = fault_binary * alpha  # Alpha channel
    # Swap only the spatial axes — channels must stay last for imshow
    ax.imshow(np.transpose(red_overlay, (1, 0, 2)), aspect="auto", origin="lower")
    ax.set_title(f"{title}\n{slice_label} — Prediction overlay", fontsize=10)
    ax.set_xlabel(xlabel)
    ax.set_ylabel(ylabel)

    # Plot seismic with ground truth overlay
    if fault_gt is not None:
        ax = axes[1]
        ax.imshow(seis_slice.T, cmap="gray", aspect="auto", origin="lower")
        gt_binary = (gt_slice > 0.5).astype(float)
        red_overlay_gt = np.zeros((*gt_binary.shape, 4))
        red_overlay_gt[:, :, 0] = 1.0
        red_overlay_gt[:, :, 3] = gt_binary * alpha
        ax.imshow(np.transpose(red_overlay_gt, (1, 0, 2)), aspect="auto", origin="lower")
        ax.set_title(f"{slice_label} — Ground truth overlay", fontsize=10)
        ax.set_xlabel(xlabel)
        ax.set_ylabel(ylabel)

        # Plot difference
        ax = axes[2]
        diff = np.abs(fault_binary - gt_binary)
        ax.imshow(seis_slice.T, cmap="gray", aspect="auto", origin="lower")
        diff_overlay = np.zeros((*diff.shape, 4))
        # Green = correct, Red = error
        diff_overlay[:, :, 0] = diff  # Red for errors
        diff_overlay[:, :, 1] = (1 - diff) * gt_binary  # Green for correct faults
        diff_overlay[:, :, 3] = (diff + gt_binary * 0.5).clip(0, 1) * alpha
        ax.imshow(np.transpose(diff_overlay, (1, 0, 2)), aspect="auto", origin="lower")
        ax.set_title(f"{slice_label} — Difference (red=error, green=correct)", fontsize=10)
        ax.set_xlabel(xlabel)
        ax.set_ylabel(ylabel)

    plt.tight_layout()

    if save_path:
        os.makedirs(os.path.dirname(save_path), exist_ok=True)
        fig.savefig(save_path, dpi=150, bbox_inches="tight")
        print(f"  Saved: {save_path}")

    return fig


def plot_three_views(
    seismic: np.ndarray,
    fault_pred: np.ndarray,
    fault_gt: Optional[np.ndarray] = None,
    sample_name: str = "sample",
    save_dir: str = "outputs/figures",
    threshold: float = 0.5,
) -> None:
    """Generate 3 figures: inline, crossline, and timeslice views.

    Args:
        seismic: shape (D, H, W), seismic amplitude volume.
        fault_pred: shape (D, H, W), predicted fault probability map.
        fault_gt: shape (D, H, W), optional ground truth fault mask.
        sample_name: Name for file prefix.
        save_dir: Directory to save figures.
        threshold: Threshold for binarizing predictions.
    """
    for axis, name in [(0, "inline"), (1, "crossline"), (2, "timeslice")]:
        mid_idx = seismic.shape[axis] // 2
        save_path = os.path.join(save_dir, f"{sample_name}_{name}_{mid_idx}.png")
        plot_slice_with_fault_overlay(
            seismic=seismic,
            fault_pred=fault_pred,
            fault_gt=fault_gt,
            slice_idx=mid_idx,
            axis=axis,
            title=f"{sample_name} — {name}",
            save_path=save_path,
            threshold=threshold,
        )
        plt.close()


def plot_3d_fault_volume(
    fault_pred: np.ndarray,
    threshold: float = 0.5,
    save_path: Optional[str] = None,
    title: str = "3D Fault Detection",
) -> None:
    """Create 3D visualization of fault volume using PyVista.

    Args:
        fault_pred: shape (D, H, W), predicted fault probability map.
        threshold: Threshold for binarizing predictions.
        save_path: Path to save screenshot. If None, shows interactive window.
        title: Window title.
    """
    try:
        import pyvista as pv
    except ImportError:
        print("PyVista not installed. Skipping 3D visualization.")
        print("Install with: pip install pyvista")
        return

    # Create binary fault volume
    fault_binary = (fault_pred > threshold).astype(np.float32)

    # Create PyVista grid (ImageData replaced UniformGrid in pyvista >= 0.40)
    grid = pv.ImageData(
        dimensions=fault_binary.shape,
        spacing=(1, 1, 1),
        origin=(0, 0, 0),
    )
    grid["fault"] = fault_binary.flatten(order="F")

    # Extract isosurface
    contours = grid.contour([0.5])

    # Plot
    plotter = pv.Plotter()
    plotter.add_mesh(
        contours,
        color="red",
        opacity=0.7,
        label="Fault surface",
    )
    plotter.add_title(title)
    plotter.add_axes()
    plotter.add_legend()

    if save_path:
        plotter.screenshot(save_path)
        print(f"  Saved 3D screenshot: {save_path}")
    else:
        plotter.show()


def create_results_figure(
    seismic: np.ndarray,
    fault_pred: np.ndarray,
    fault_gt: np.ndarray,
    sample_name: str = "sample",
    save_dir: str = "outputs/figures",
) -> None:
    """Create comprehensive results figure for a single test sample.

    Generates 3 figures (inline, crossline, timeslice) with:
      - Seismic (gray) + predicted fault overlay (red)
      - Seismic (gray) + ground truth overlay
      - Difference visualization

    Args:
        seismic: shape (D, H, W), seismic amplitude volume.
        fault_pred: shape (D, H, W), predicted fault probability map.
        fault_gt: shape (D, H, W), ground truth fault mask.
        sample_name: Name for file prefix.
        save_dir: Directory to save figures.
    """
    print(f"Creating figures for {sample_name}...")
    plot_three_views(
        seismic=seismic,
        fault_pred=fault_pred,
        fault_gt=fault_gt,
        sample_name=sample_name,
        save_dir=save_dir,
    )
    print(f"  All figures saved to {save_dir}/")


if __name__ == "__main__":
    print("=== Visualization Module Test ===")

    # Create synthetic test data
    np.random.seed(42)
    seismic = np.random.randn(128, 128, 128).astype(np.float32)
    fault_gt = (np.random.rand(128, 128, 128) > 0.95).astype(np.float32)
    fault_pred = fault_gt * 0.8 + np.random.rand(128, 128, 128).astype(np.float32) * 0.2

    # Test 2D slice plotting
    save_dir = "outputs/figures"
    os.makedirs(save_dir, exist_ok=True)

    fig = plot_slice_with_fault_overlay(
        seismic=seismic,
        fault_pred=fault_pred,
        fault_gt=fault_gt,
        slice_idx=64,
        axis=0,
        title="Test Inline",
        save_path=os.path.join(save_dir, "test_inline.png"),
    )
    plt.close()

    # Test three views
    plot_three_views(
        seismic=seismic,
        fault_pred=fault_pred,
        fault_gt=fault_gt,
        sample_name="test",
        save_dir=save_dir,
    )

    print("\n=== ALL TESTS PASSED ===")
