"""
regen_penobscot_fig.py — COSMETIC figure-only regeneration of penobscot_2d.png.

Re-renders penobscot_2d.png using the MOST-FAULTED inline/crossline/timeslice (not the
volume midpoint) and the Penobscot display threshold 0.20 (Penobscot is more under-confident
than F3 — kurtosis 35.9, mean prob 0.0030 — so a slightly lower display threshold gives the
clearest fault interpretation). This does NOT change any reported metric: penobscot_eval.json
and the report's Section N head-to-head remain at the 0.25 operating point. Same promoted
epoch-207 model, same pipeline. Writes ONLY outputs/figures/penobscot_2d.png.
"""
import os, sys
import numpy as np, torch, h5py
from scipy import ndimage
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, ROOT)
from src.model import UNet3D
from src.preprocessing import volume_stats, predict_faults

DEV = torch.device("cuda" if torch.cuda.is_available() else "cpu")
FIG = os.path.join(ROOT, "outputs", "figures"); M = 32
THR = 0.20  # Penobscot display threshold (lower confidence distribution than F3)

ck = torch.load(os.path.join(ROOT, "outputs", "checkpoints", "best_model.pth"),
                map_location=DEV, weights_only=False)
print("loaded checkpoint epoch (0-indexed):", ck.get("epoch"), "val_F1:", round(float(ck.get("val_F1", 0)), 4))
model = UNet3D(1, 1, [16, 32, 64, 128], 256).to(DEV); model.load_state_dict(ck["model_state_dict"]); model.eval()


def load_penobscot(h5_path):
    with h5py.File(h5_path, "r") as f:
        arr = np.asarray(f["features"][:]).astype(np.float32)
    arr = np.squeeze(arr)
    if arr.ndim == 3:
        ax_time = int(np.argmax(arr.shape[1:])) + 1
        if ax_time != 2:
            arr = np.swapaxes(arr, ax_time, 2)
    return np.ascontiguousarray(arr, dtype=np.float32)


def overlay(ax, seis2d, prob2d, deep1d, thr, title, xlab, ylab):
    s = seis2d.T; p = ndimage.maximum_filter(prob2d.T, 2)
    v = np.abs(s) > 1e-8; lo, hi = (np.percentile(s[v], 2), np.percentile(s[v], 98)) if v.any() else (-1, 1)
    ax.imshow(s, cmap="gray", aspect="auto", vmin=lo, vmax=hi, origin="upper")
    keep = np.tile(deep1d, (s.shape[0], 1)); keep[:M] = False; keep[-M:] = False
    ov = np.zeros((*p.shape, 4)); ov[..., 0] = 0.85; ov[..., 3] = ((p > thr) & keep) * 0.8
    ax.imshow(ov, aspect="auto", origin="upper")
    ax.set_title(title, fontsize=11); ax.set_xlabel(xlab, fontsize=9); ax.set_ylabel(ylab, fontsize=9)
    ax.tick_params(labelsize=7)


print("Loading Penobscot...")
pen = load_penobscot(os.path.join(ROOT, "data", "penobscot", "dataset.h5"))
print("  cube (inline,xline,time):", pen.shape, "| stats:", volume_stats(pen))
pen_prob, info = predict_faults(model, pen, DEV, blend="gaussian", use_amp=True)
print("  inference:", info["runtime_s"], "s,", info["n_patches"], "patches")
D, H, W = pen_prob.shape

# deep/valid interior mask
valid2d = pen.std(axis=2) > 1e-4
deep = ndimage.distance_transform_edt(valid2d) > 24 if (~valid2d).any() else np.ones_like(valid2d, bool)
mask = pen_prob > THR; mask[:, :, :M] = False; mask[:, :, -M:] = False; mask &= deep[:, :, None]

# pick MOST-FAULTED inline / crossline / timeslice
il = int(mask.sum(axis=(1, 2)).argmax())          # inline with most fault voxels
xl = int(mask.sum(axis=(0, 2)).argmax())          # crossline with most fault voxels
ts = int(mask.sum(axis=(0, 1)).argmax())          # timeslice with most fault voxels
print(f"  most-faulted inline={il}, crossline={xl}, timeslice={ts} (midpoints were {D//2},{H//2},{W//2})")

fig, ax = plt.subplots(1, 3, figsize=(16, 5))
overlay(ax[0], pen[il], pen_prob[il], deep[il], THR, f"Inline {il} (most-faulted)", "Crossline", "Time (samples)")
overlay(ax[1], pen[:, xl], pen_prob[:, xl], deep[:, xl], THR, f"Crossline {xl} (most-faulted)", "Inline", "Time (samples)")
# timeslice (map view)
s = pen[:, :, ts]; p = ndimage.maximum_filter(pen_prob[:, :, ts], 2)
ax[2].imshow(s.T, cmap="gray", aspect="auto", vmin=np.percentile(s, 2), vmax=np.percentile(s, 98))
ov = np.zeros((*p.T.shape, 4)); ov[..., 0] = 0.85; ov[..., 3] = (p.T > THR) * 0.8
ax[2].imshow(ov, aspect="auto"); ax[2].set_title(f"Timeslice {ts} (most-faulted)", fontsize=11)
ax[2].set_xlabel("Inline", fontsize=9); ax[2].set_ylabel("Crossline", fontsize=9); ax[2].tick_params(labelsize=7)
plt.suptitle(f"Penobscot 3D — predicted faults (red), threshold {THR}, most-faulted sections", fontsize=14, fontweight="bold")
plt.tight_layout(); plt.savefig(os.path.join(FIG, "penobscot_2d.png"), dpi=200, bbox_inches="tight")
plt.close(); print("saved penobscot_2d.png (threshold %.2f, most-faulted inline %d)" % (THR, il))
