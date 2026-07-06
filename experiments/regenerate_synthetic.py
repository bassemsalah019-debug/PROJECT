"""
regenerate_synthetic.py — Rebuild the synthetic-test figures/metrics for whatever
checkpoint is currently at outputs/checkpoints/best_model.pth, and the training
curves from the extended-run TensorBoard logs. Run after promoting a new model.
"""
import os, sys
import numpy as np
import torch
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd
from omegaconf import OmegaConf

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from src.model import UNet3D
from src.dataset import SeismicDataset
from src.evaluate import evaluate_model
from torch.utils.data import Subset, DataLoader

cfg = OmegaConf.load(os.path.join(ROOT, "configs", "default.yaml"))
device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
ckpt = torch.load(os.path.join(ROOT, "outputs", "checkpoints", "best_model.pth"),
                  map_location=device, weights_only=False)
print(f"Checkpoint epoch {ckpt['epoch']+1}, val_F1 {ckpt['val_F1']:.4f}")
model = UNet3D(in_channels=cfg.model.in_channels, out_channels=cfg.model.out_channels,
               encoder_channels=list(cfg.model.encoder_channels),
               bottleneck_channels=cfg.model.bottleneck_channels).to(device)
model.load_state_dict(ckpt["model_state_dict"]); model.eval()

# Test split (seed 42)
total = cfg.data.train_split + cfg.data.val_split + cfg.data.test_split
idx = list(range(total)); np.random.seed(42); np.random.shuffle(idx)
test_idx = idx[cfg.data.train_split + cfg.data.val_split:]
ds = SeismicDataset(os.path.join(ROOT, cfg.data.synthetic_dir, "seis"),
                    os.path.join(ROOT, cfg.data.synthetic_dir, "fault"), augment=False)
loader = DataLoader(Subset(ds, test_idx), batch_size=cfg.training.batch_size,
                    shuffle=False, num_workers=cfg.data.num_workers)
mean_m, std_m, per_vol = evaluate_model(model, loader, device, threshold=cfg.inference.threshold)
print("TEST @0.5:", {k: round(mean_m[k], 4) for k in ["F1", "IoU", "Precision", "Recall"]})

# Per-volume CSV
df = pd.DataFrame(per_vol); df.index = [f"Sample {i}" for i in range(len(df))]
df.to_csv(os.path.join(ROOT, "outputs", "test_metrics_per_volume.csv"))
print("Saved: outputs/test_metrics_per_volume.csv")

# Metrics bar chart
names = ["F1", "IoU", "Dice", "Precision", "Recall"]
means = [mean_m[k] for k in names]; stds = [std_m[k] for k in names]
fig, ax = plt.subplots(figsize=(10, 6))
bars = ax.bar(names, means, yerr=stds, capsize=5,
              color=["#2ecc71", "#3498db", "#e74c3c", "#f39c12", "#9b59b6"],
              alpha=0.85, edgecolor="black")
for b, m, s in zip(bars, means, stds):
    ax.text(b.get_x() + b.get_width() / 2, b.get_height() + s + 0.01, f"{m:.3f}",
            ha="center", va="bottom", fontweight="bold")
ax.axhline(0.87, color="red", ls="--", alpha=0.7, label="Target F1 = 0.87")
ax.set_ylim(0, 1.05); ax.set_ylabel("Score")
ax.set_title(f"Test Set Metrics — 3D U-Net (epoch {ckpt['epoch']+1})")
ax.legend(); ax.grid(True, axis="y", alpha=0.3)
plt.tight_layout()
plt.savefig(os.path.join(ROOT, "outputs", "figures", "test_metrics_bar.png"), dpi=150,
            bbox_inches="tight"); plt.close()
print("Saved: outputs/figures/test_metrics_bar.png")

# Training curves from the extended-run TensorBoard logs
try:
    from tensorboard.backend.event_processing.event_accumulator import EventAccumulator
    ea = EventAccumulator(os.path.join(ROOT, "logs", "tensorboard_long")); ea.Reload()
    def scal(tag):
        ev = ea.Scalars(tag); return [e.step for e in ev], [e.value for e in ev]
    fig, axes = plt.subplots(2, 2, figsize=(14, 10))
    for ax, tag, title, col in [(axes[0, 0], "train_loss", "Training Loss", "b"),
                                (axes[0, 1], "val_loss", "Validation Loss", "r"),
                                (axes[1, 0], "val_F1", "Validation F1", "g"),
                                (axes[1, 1], "val_IoU", "Validation IoU", "m")]:
        s, v = scal(tag); ax.plot(s, v, col + "-", lw=1.5)
        if tag == "val_F1":
            ax.axhline(0.87, color="k", ls="--", alpha=0.5, label="Target 0.87"); ax.legend()
        ax.set_xlabel("Epoch"); ax.set_title(title); ax.grid(True, alpha=0.3)
    plt.suptitle("Training Progress — 300-epoch run (early-stopped @232)", fontweight="bold")
    plt.tight_layout()
    plt.savefig(os.path.join(ROOT, "outputs", "figures", "training_curves.png"), dpi=150,
                bbox_inches="tight"); plt.close()
    print("Saved: outputs/figures/training_curves.png (from tensorboard_long)")
except Exception as e:
    print(f"training_curves skipped: {e}")

print("DONE")
