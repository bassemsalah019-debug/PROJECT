"""
dataset.py — PyTorch Dataset and DataLoader for seismic fault detection.

Supports:
  - FaultSeg3D synthetic pairs (seismic + fault mask) as NPY files,
    or as the raw .dat files shipped with the original dataset
  - 3D augmentation (flip, rotate90, Gaussian noise)

F3 SEG-Y loading lives in src/inference.py (load_segy_cube).
"""

import os
import glob
import numpy as np
import torch
from torch.utils.data import Dataset, DataLoader
from typing import Tuple, Optional, Dict, Any


def load_volume(path: str) -> np.ndarray:
    """Load a single 128^3 float32 volume from .npy or raw .dat.

    The .dat format is the original FaultSeg3D distribution: headerless
    float32, C-order, shape (128, 128, 128) — same axis convention as the
    converted .npy training files.
    """
    if path.endswith(".dat"):
        return np.fromfile(path, dtype=np.single).reshape(128, 128, 128)
    return np.load(path).astype(np.float32)


class SeismicDataset(Dataset):
    """Dataset for 3D seismic volumes with fault masks.

    Loads pairs of seismic amplitude volumes and binary fault masks
    from NPY files. Each sample is a (128, 128, 128) cube.

    Args:
        seismic_dir (str): Path to directory containing seismic .npy files.
        fault_dir (str): Path to directory containing fault mask .npy files.
        augment (bool): Whether to apply data augmentation.
        aug_config (dict): Augmentation configuration from default.yaml.
    """

    def __init__(
        self,
        seismic_dir: str,
        fault_dir: str,
        augment: bool = False,
        aug_config: Optional[Dict[str, Any]] = None,
    ) -> None:
        super().__init__()

        self.seismic_paths = sorted(
            glob.glob(os.path.join(seismic_dir, "*.npy"))
            + glob.glob(os.path.join(seismic_dir, "*.dat"))
        )
        self.fault_paths = sorted(
            glob.glob(os.path.join(fault_dir, "*.npy"))
            + glob.glob(os.path.join(fault_dir, "*.dat"))
        )
        self.augment = augment
        self.aug_config = aug_config or {}

        assert len(self.seismic_paths) == len(self.fault_paths), (
            f"Mismatch: {len(self.seismic_paths)} seismic files vs "
            f"{len(self.fault_paths)} fault files"
        )
        assert len(self.seismic_paths) > 0, (
            f"No .npy/.dat files found in {seismic_dir} and {fault_dir}"
        )

    def __len__(self) -> int:
        """Return number of samples in dataset."""
        return len(self.seismic_paths)

    def __getitem__(self, idx: int) -> Tuple[torch.Tensor, torch.Tensor]:
        """Load and return a single (seismic, fault_mask) pair.

        Args:
            idx (int): Index of the sample.

        Returns:
            Tuple[torch.Tensor, torch.Tensor]:
                seismic: shape (1, 128, 128, 128), float32, z-score normalized.
                fault:   shape (1, 128, 128, 128), float32, binary {0, 1}.
        """
        seismic = load_volume(self.seismic_paths[idx])
        fault = load_volume(self.fault_paths[idx])

        # Validate shapes
        assert seismic.shape == (128, 128, 128), (
            f"Expected seismic shape (128,128,128), got {seismic.shape} "
            f"from {self.seismic_paths[idx]}"
        )
        assert fault.shape == (128, 128, 128), (
            f"Expected fault shape (128,128,128), got {fault.shape} "
            f"from {self.fault_paths[idx]}"
        )

        # Z-score normalization per volume
        seismic = (seismic - seismic.mean()) / (seismic.std() + 1e-8)

        # Ensure fault mask is binary
        fault = (fault > 0.5).astype(np.float32)

        # Apply augmentation
        if self.augment:
            seismic, fault = self._augment(seismic, fault)

        # Add channel dimension: (128,128,128) -> (1,128,128,128)
        seismic = torch.from_numpy(seismic).unsqueeze(0)
        fault = torch.from_numpy(fault).unsqueeze(0)

        return seismic, fault

    def _augment(
        self, seismic: np.ndarray, fault: np.ndarray
    ) -> Tuple[np.ndarray, np.ndarray]:
        """Apply 3D augmentations to seismic and fault volumes.

        Augmentations applied (if enabled in config):
          - RandomFlip3D: random flip along each axis (p=0.5 per axis)
          - RandomRotate90: random 90-degree rotation in xy plane
          - GaussianNoise: additive Gaussian noise to seismic only

        Args:
            seismic: shape (128, 128, 128), float32.
            fault: shape (128, 128, 128), float32, binary.

        Returns:
            Tuple[np.ndarray, np.ndarray]: Augmented (seismic, fault).
        """
        # RandomFlip3D — flip along each axis independently
        flip_cfg = self.aug_config.get("random_flip", {})
        if flip_cfg.get("enabled", False):
            p = flip_cfg.get("probability", 0.5)
            for axis in range(3):
                if np.random.random() < p:
                    seismic = np.flip(seismic, axis=axis).copy()
                    fault = np.flip(fault, axis=axis).copy()

        # RandomRotate90 — rotation in xy plane (axes 0,1)
        rot_cfg = self.aug_config.get("random_rotate90", {})
        if rot_cfg.get("enabled", False):
            p = rot_cfg.get("probability", 0.5)
            if np.random.random() < p:
                k = np.random.choice([1, 2, 3])  # 90, 180, 270 degrees
                seismic = np.rot90(seismic, k=k, axes=(0, 1)).copy()
                fault = np.rot90(fault, k=k, axes=(0, 1)).copy()

        # GaussianNoise — add noise to seismic only (not fault mask)
        noise_cfg = self.aug_config.get("gaussian_noise", {})
        if noise_cfg.get("enabled", False):
            p = noise_cfg.get("probability", 0.3)
            if np.random.random() < p:
                mean = noise_cfg.get("mean", 0.0)
                std = noise_cfg.get("std", 0.01)
                noise = np.random.normal(mean, std, seismic.shape).astype(np.float32)
                seismic = seismic + noise

        return seismic, fault


def create_dataloaders(
    seismic_dir: str,
    fault_dir: str,
    train_indices: list,
    val_indices: list,
    test_indices: list,
    batch_size: int = 4,
    num_workers: int = 4,
    aug_config: Optional[Dict[str, Any]] = None,
) -> Tuple[DataLoader, DataLoader, DataLoader]:
    """Create train, validation, and test DataLoaders.

    Args:
        seismic_dir (str): Path to seismic NPY directory.
        fault_dir (str): Path to fault mask NPY directory.
        train_indices (list): Indices for training samples.
        val_indices (list): Indices for validation samples.
        test_indices (list): Indices for test samples.
        batch_size (int): Batch size for DataLoaders.
        num_workers (int): Number of data loading workers.
        aug_config (dict): Augmentation configuration.

    Returns:
        Tuple[DataLoader, DataLoader, DataLoader]: (train_loader, val_loader, test_loader)
    """
    from torch.utils.data import Subset

    # Full dataset without augmentation (for val/test)
    full_dataset = SeismicDataset(seismic_dir, fault_dir, augment=False)

    # Training dataset with augmentation
    train_dataset = SeismicDataset(
        seismic_dir, fault_dir, augment=True, aug_config=aug_config
    )

    # Create subsets
    train_subset = Subset(train_dataset, train_indices)
    val_subset = Subset(full_dataset, val_indices)
    test_subset = Subset(full_dataset, test_indices)

    train_loader = DataLoader(
        train_subset,
        batch_size=batch_size,
        shuffle=True,
        num_workers=num_workers,
        pin_memory=True,
        drop_last=True,
    )
    val_loader = DataLoader(
        val_subset,
        batch_size=batch_size,
        shuffle=False,
        num_workers=num_workers,
        pin_memory=True,
    )
    test_loader = DataLoader(
        test_subset,
        batch_size=batch_size,
        shuffle=False,
        num_workers=num_workers,
        pin_memory=True,
    )

    return train_loader, val_loader, test_loader


# ---------------------------------------------------------------------------
# Test: run `python -m src.dataset` to verify shapes
# ---------------------------------------------------------------------------
if __name__ == "__main__":
    import tempfile
    print("=== Dataset Module Test ===")
    print("Creating dummy data to verify shapes...")

    # Create dummy data in a temp directory (don't pollute real data)
    tmpdir = tempfile.mkdtemp()
    dummy_seis_dir = os.path.join(tmpdir, "seis")
    dummy_fault_dir = os.path.join(tmpdir, "fault")
    os.makedirs(dummy_seis_dir, exist_ok=True)
    os.makedirs(dummy_fault_dir, exist_ok=True)

    for i in range(4):
        seis = np.random.randn(128, 128, 128).astype(np.float32)
        fault = (np.random.rand(128, 128, 128) > 0.95).astype(np.float32)
        np.save(os.path.join(dummy_seis_dir, f"sample_{i:03d}.npy"), seis)
        np.save(os.path.join(dummy_fault_dir, f"sample_{i:03d}.npy"), fault)

    # Test dataset
    ds = SeismicDataset(dummy_seis_dir, dummy_fault_dir, augment=False)
    assert len(ds) == 4, f"Expected 4 samples, got {len(ds)}"

    seis, fault = ds[0]
    print(f"Seismic shape: {seis.shape}")  # Expected: (1, 128, 128, 128)
    print(f"Fault shape:   {fault.shape}")  # Expected: (1, 128, 128, 128)
    print(f"Seismic dtype: {seis.dtype}")   # Expected: float32
    print(f"Fault dtype:   {fault.dtype}")   # Expected: float32
    print(f"Fault unique:  {fault.unique().tolist()}")  # Expected: [0.0, 1.0]

    assert seis.shape == (1, 128, 128, 128), f"Wrong seismic shape: {seis.shape}"
    assert fault.shape == (1, 128, 128, 128), f"Wrong fault shape: {fault.shape}"

    # Test DataLoader
    loader = DataLoader(ds, batch_size=2, shuffle=False)
    batch_seis, batch_fault = next(iter(loader))
    print(f"\nBatch seismic shape: {batch_seis.shape}")  # Expected: (2, 1, 128, 128, 128)
    print(f"Batch fault shape:   {batch_fault.shape}")    # Expected: (2, 1, 128, 128, 128)

    assert batch_seis.shape == (2, 1, 128, 128, 128), f"Wrong batch shape: {batch_seis.shape}"
    assert batch_fault.shape == (2, 1, 128, 128, 128), f"Wrong batch shape: {batch_fault.shape}"

    # Test augmentation
    aug_config = {
        "random_flip": {"enabled": True, "probability": 0.5},
        "random_rotate90": {"enabled": True, "probability": 0.5},
        "gaussian_noise": {"enabled": True, "mean": 0.0, "std": 0.01, "probability": 0.3},
    }
    aug_ds = SeismicDataset(
        dummy_seis_dir, dummy_fault_dir, augment=True, aug_config=aug_config
    )
    seis_aug, fault_aug = aug_ds[0]
    print(f"\nAugmented seismic shape: {seis_aug.shape}")
    print(f"Augmented fault shape:   {fault_aug.shape}")
    assert seis_aug.shape == (1, 128, 128, 128)

    print("\n=== ALL TESTS PASSED ===")
