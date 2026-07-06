"""
threshold_tune.py — Pick the decision threshold on the VALIDATION split, then
report TEST metrics at that threshold vs the default 0.5. Tuning on validation
and reporting on test (never tuning on test) keeps the comparison honest.
Non-destructive: reads best_model.pth, writes nothing except a small JSON.
"""
import os, sys, json
import numpy as np
import torch
from omegaconf import OmegaConf

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from src.model import UNet3D
from src.dataset import SeismicDataset

import argparse
_ap = argparse.ArgumentParser()
_ap.add_argument("--checkpoint", default="outputs/checkpoints/best_model.pth")
_ap.add_argument("--out", default="outputs/threshold_tuning.json")
_args = _ap.parse_args()

cfg = OmegaConf.load(os.path.join(ROOT, "configs", "default.yaml"))
device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
ckpt = torch.load(os.path.join(ROOT, _args.checkpoint),
                  map_location=device, weights_only=False)
model = UNet3D(in_channels=cfg.model.in_channels, out_channels=cfg.model.out_channels,
               encoder_channels=list(cfg.model.encoder_channels),
               bottleneck_channels=cfg.model.bottleneck_channels).to(device)
model.load_state_dict(ckpt["model_state_dict"]); model.eval()
print(f"Checkpoint epoch {ckpt['epoch']+1}, val_F1 {ckpt['val_F1']:.4f}")

# Reproduce the exact split (seed 42)
total = cfg.data.train_split + cfg.data.val_split + cfg.data.test_split
idx = list(range(total)); np.random.seed(42); np.random.shuffle(idx)
val_idx = idx[cfg.data.train_split:cfg.data.train_split + cfg.data.val_split]
test_idx = idx[cfg.data.train_split + cfg.data.val_split:]

ds = SeismicDataset(os.path.join(ROOT, cfg.data.synthetic_dir, "seis"),
                    os.path.join(ROOT, cfg.data.synthetic_dir, "fault"), augment=False)

def collect(indices):
    P, T = [], []
    with torch.no_grad():
        for i in indices:
            s, f = ds[i]
            out = model(s.unsqueeze(0).to(device)).squeeze().cpu().numpy()
            P.append(out); T.append(f.squeeze().numpy() > 0.5)
    return P, T

def metrics_at(P, T, t):
    f1, iou, pre, rec = [], [], [], []
    for p, g in zip(P, T):
        pb = p > t
        tp = float(np.logical_and(pb, g).sum())
        fp = float(np.logical_and(pb, ~g).sum())
        fn = float(np.logical_and(~pb, g).sum())
        f1.append(2 * tp / (2 * tp + fp + fn + 1e-8))
        iou.append(tp / (tp + fp + fn + 1e-8))
        pre.append(tp / (tp + fp + 1e-8))
        rec.append(tp / (tp + fn + 1e-8))
    f = lambda a: (float(np.mean(a)), float(np.std(a)))
    return dict(F1=f(f1), IoU=f(iou), Precision=f(pre), Recall=f(rec))

print("Running validation forward passes...")
VP, VT = collect(val_idx)
print("Running test forward passes...")
TP, TT = collect(test_idx)

# Coarse then fine sweep on VALIDATION
grid = [round(x, 2) for x in np.arange(0.05, 0.96, 0.05)]
val_f1 = {t: metrics_at(VP, VT, t)["F1"][0] for t in grid}
best = max(val_f1, key=val_f1.get)
for t in [round(x, 2) for x in np.arange(max(0.02, best - 0.05), best + 0.051, 0.01)]:
    val_f1[t] = metrics_at(VP, VT, t)["F1"][0]
best_t = max(val_f1, key=val_f1.get)

print("\nValidation F1 vs threshold (coarse):")
for t in grid:
    mark = "  <- 0.5 default" if t == 0.5 else ("  <- BEST" if t == best_t else "")
    print(f"  t={t:.2f}: val F1 = {val_f1[t]:.4f}{mark}")
print(f"\nBest validation threshold: {best_t:.2f} "
      f"(val F1 {val_f1[best_t]:.4f} vs {val_f1.get(0.5, float('nan')):.4f} at 0.5)")

m05 = metrics_at(TP, TT, 0.5)
mbt = metrics_at(TP, TT, best_t)
print("\n" + "=" * 64)
print(f"TEST metrics: default 0.5 vs tuned {best_t:.2f} (mean +/- std, n=20)")
print("=" * 64)
print(f"{'Metric':>10} | {'@0.50':>16} | {'@'+format(best_t,'.2f'):>16}")
print("-" * 52)
for k in ["F1", "IoU", "Precision", "Recall"]:
    print(f"{k:>10} | {m05[k][0]:.4f} +/- {m05[k][1]:.4f} | "
          f"{mbt[k][0]:.4f} +/- {mbt[k][1]:.4f}")
print("=" * 64)
print(f"Test F1 change: {m05['F1'][0]:.4f} -> {mbt['F1'][0]:.4f} "
      f"({mbt['F1'][0] - m05['F1'][0]:+.4f})")

out = dict(checkpoint_epoch=int(ckpt["epoch"]) + 1, best_threshold=best_t,
           val_f1_curve={str(k): v for k, v in sorted(val_f1.items())},
           test_at_0p5=m05, test_at_tuned=mbt)
with open(os.path.join(ROOT, _args.out), "w") as fh:
    json.dump(out, fh, indent=2)
print(f"Saved: {_args.out}")
