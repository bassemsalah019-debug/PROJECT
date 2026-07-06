"""
adabn_threshold_match.py — Fair-comparison follow-up.

AdaBN shifts the whole probability distribution upward, so judging it at a fixed
0.5 threshold is unfair. This script re-thresholds the AdaBN volume so it yields
the SAME number of interior detections as the per-patch baseline, then asks the
real question: at matched sparsity, is AdaBN's voxel *ranking* more spatially
coherent (better faults) or just diffuse noise?
"""
import os, sys, gc
import numpy as np
from scipy import ndimage
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from src.inference import load_segy_cube

M, EDGE = 32, 24
STRUCT = np.ones((3, 3, 3), bool)
FIG = os.path.join(ROOT, "outputs", "figures")

f3 = load_segy_cube(os.path.join(ROOT, "data", "f3", "f3.segy"))
D, H, W = f3.shape
deep = ndimage.distance_transform_edt(f3.std(axis=2) > 1e-4) > EDGE
interior2d = deep[:, :, None]

def interior_mask(pred, thr):
    m = pred > thr
    m[:, :, :M] = False
    m[:, :, -M:] = False
    m &= interior2d
    return m

def continuity(mask):
    lbl, ncc = ndimage.label(mask, structure=STRUCT)
    if ncc == 0:
        return 0, 0, 0.0, 0
    sizes = np.bincount(lbl.ravel()); sizes[0] = 0
    largest = int(sizes.max())
    cid = int(sizes.argmax())
    inl = np.where(np.any(lbl == cid, axis=(1, 2)))[0]
    span = int(inl.max() - inl.min() + 1)
    # fraction of detections in components of >=50 voxels (coherent vs speckle)
    big = sizes >= 50
    coherent_frac = float(sizes[big].sum() / sizes.sum())
    return ncc, largest, coherent_frac, span

pp = np.load(os.path.join(ROOT, "outputs", "f3_prediction.npy"))
pp_mask = interior_mask(pp, 0.5)
N = int(pp_mask.sum())
pp_cont = continuity(pp_mask)
print(f"Per-patch @0.5 : {N:,} interior detections | comps {pp_cont[0]:,} "
      f"| largest {pp_cont[1]:,} | coherent_frac {pp_cont[2]:.3f} | top span {pp_cont[3]}")
del pp; gc.collect()

ad = np.load(os.path.join(ROOT, "outputs", "f3_prediction_adabn.npy"))
# Find AdaBN threshold giving ~N interior detections (match sparsity)
iv = ad[:, :, M:-M][interior2d.repeat(W - 2 * M, axis=2)]
T = float(np.quantile(iv, 1.0 - N / iv.size))
ad_mask = interior_mask(ad, T)
ad_cont = continuity(ad_mask)
print(f"AdaBN   @{T:.3f}: {int(ad_mask.sum()):,} interior detections | comps {ad_cont[0]:,} "
      f"| largest {ad_cont[1]:,} | coherent_frac {ad_cont[2]:.3f} | top span {ad_cont[3]}")

# Qualitative: main-fault inlines (report: coherent fault spans ~inlines 32-135)
inlines = [64, 110, 130]
valid2d = f3.std(axis=2) > 1e-4
fig, axes = plt.subplots(len(inlines), 3, figsize=(15, 4.2 * len(inlines)),
                         facecolor="#0d1117", squeeze=False)
FLOOR = 0.25
def overlay(ax, seis_disp, prob2d, keep, lo, hi, thr_floor, thr_top):
    ax.set_facecolor("#161b22")
    ax.imshow(seis_disp, cmap="gray", aspect="auto", vmin=lo, vmax=hi)
    a = np.clip((prob2d - thr_floor) / (thr_top - thr_floor), 0, 1) * 0.9 * keep
    ov = np.zeros((*a.shape, 4)); ov[..., 0] = 1.0; ov[..., 3] = a
    ax.imshow(ov, aspect="auto")
    ax.tick_params(colors="#a0a0a0", labelsize=7)

ppv = np.load(os.path.join(ROOT, "outputs", "f3_prediction.npy"), mmap_mode="r")
for r, il in enumerate(inlines):
    seis = f3[il].T
    valid = np.tile(valid2d[il], (seis.shape[0], 1))
    keep = np.tile(deep[il], (seis.shape[0], 1)); keep[:M] = False; keep[-M:] = False
    lo, hi = np.percentile(seis[valid], 2), np.percentile(seis[valid], 98)
    sd = np.where(valid, seis, np.nan)
    axes[r][0].set_facecolor("#161b22")
    axes[r][0].imshow(sd, cmap="gray", aspect="auto", vmin=lo, vmax=hi)
    axes[r][0].set_title(f"RAW — inline {il}", color="white", fontsize=10)
    overlay(axes[r][1], sd, ndimage.maximum_filter(np.asarray(ppv[il]).T, 3), keep, lo, hi,
            FLOOR, 0.9)
    axes[r][1].set_title(f"Per-patch @0.5 — inline {il}", color="white", fontsize=10)
    overlay(axes[r][2], sd, ndimage.maximum_filter(np.asarray(ad[il]).T, 3), keep, lo, hi,
            T, 1.0)
    axes[r][2].set_title(f"AdaBN @{T:.2f} (matched count) — inline {il}",
                         color="white", fontsize=10)
plt.suptitle("AdaBN at matched detection count vs per-patch — is the ranking better?",
             color="white", fontsize=13)
plt.tight_layout()
p = os.path.join(FIG, "f3_adabn_threshold_matched.png")
plt.savefig(p, dpi=150, bbox_inches="tight", facecolor=fig.get_facecolor())
plt.close()
print("Saved:", p)
