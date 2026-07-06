"""Threshold sensitivity analysis for the uploaded F3 fault-enhancement volume.
Runs inference once, then evaluates 6 thresholds (voxels, coherent fraction, largest
component, component count) with side-by-side 2D + interactive 3D + summary curves."""
import os, sys, json, gc
import numpy as np, torch
from scipy import ndimage
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
import plotly.graph_objects as go

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, ROOT)
from src.model import UNet3D
from src.preprocessing import load_seismic, predict_faults

UP = r"C:\Users\student\Desktop\My Data Bassem\Fault_enhancement_filter.sgy"
FIG = os.path.join(ROOT, "outputs", "figures")
DEV = torch.device("cuda" if torch.cuda.is_available() else "cpu")
THRS = [0.15, 0.20, 0.25, 0.30, 0.40, 0.50]
M = 32
STRUCT = np.ones((3, 3, 3), bool)
rng = np.random.default_rng(0)

up = load_seismic(UP)
ck = torch.load(os.path.join(ROOT, "outputs", "checkpoints", "best_model.pth"),
                map_location=DEV, weights_only=False)
model = UNet3D(1, 1, [16, 32, 64, 128], 256).to(DEV); model.load_state_dict(ck["model_state_dict"]); model.eval()
prob, info = predict_faults(model, up.astype(np.float32), DEV, blend="gaussian", use_amp=True)
np.save(os.path.join(ROOT, "outputs", "upload_prediction.npy"), prob)
print("inference:", info["runtime_s"], "s,", info["n_patches"], "patches; prob saved")

D, H, W = prob.shape
valid2d = up.std(axis=2) > 1e-4
deep = ndimage.distance_transform_edt(valid2d) > 24
interior = int(deep.sum()) * (W - 2 * M)

rows, coords = [], {}
for thr in THRS:
    mask = prob > thr
    mask[:, :, :M] = False; mask[:, :, -M:] = False
    mask &= deep[:, :, None]
    n = int(mask.sum())
    lbl, ncc = ndimage.label(mask, structure=STRUCT)
    sizes = np.bincount(lbl.ravel()); sizes[0] = 0
    largest = int(sizes.max()) if ncc else 0
    coh = float(sizes[sizes >= 50].sum() / max(sizes.sum(), 1)) if ncc else 0.0
    rows.append(dict(threshold=thr, voxels=n, fault_frac_pct=round(100 * n / interior, 3),
                     n_components=int(ncc), largest=largest, coherent_fraction=round(coh, 3)))
    c = np.argwhere(mask)
    if len(c) > 25000:
        c = c[rng.choice(len(c), 25000, replace=False)]
    coords[thr] = c
    print(rows[-1])
    del lbl, mask; gc.collect()

with open(os.path.join(ROOT, "outputs", "threshold_sensitivity.json"), "w") as fh:
    json.dump({"inference": info, "interior_voxels": interior, "thresholds": rows}, fh, indent=2)

# --- 2D side-by-side (same inline, 6 thresholds) ---
il = D // 2
s = up[il].T; lo, hi = np.percentile(s, 2), np.percentile(s, 98)
pbase = ndimage.maximum_filter(prob[il].T, 2)
keep = np.tile(deep[il], (s.shape[0], 1)); keep[:M] = False; keep[-M:] = False
fig, axes = plt.subplots(2, 3, figsize=(18, 9), facecolor="#0d1117")
for ax, thr, r in zip(axes.ravel(), THRS, rows):
    ax.set_facecolor("#161b22")
    ax.imshow(s, cmap="gray", aspect="auto", vmin=lo, vmax=hi, origin="lower")
    ov = np.zeros((*pbase.shape, 4)); ov[..., 0] = 1.0; ov[..., 3] = ((pbase > thr) & keep) * 0.75
    ax.imshow(ov, aspect="auto", origin="lower")
    ax.set_title(f"threshold {thr:.2f} — {r['voxels']:,} vox, coh {r['coherent_fraction']}",
                 color="white", fontsize=10)
    ax.tick_params(colors="#9aa4b2", labelsize=6)
plt.suptitle(f"Threshold sensitivity — F3 fault-enhancement volume (inline {il})",
             color="white", fontsize=14)
plt.tight_layout()
plt.savefig(os.path.join(FIG, "threshold_2d_grid.png"), dpi=140, facecolor="#0d1117", bbox_inches="tight")
print("saved threshold_2d_grid.png")

# --- interactive 3D (one trace per threshold; 0.25 shown, rest legend-toggle) ---
fig3 = go.Figure()
for thr, r in zip(THRS, rows):
    c = coords[thr]
    fig3.add_trace(go.Scatter3d(
        x=c[:, 0], y=c[:, 1], z=c[:, 2], mode="markers",
        marker=dict(size=1.4, opacity=0.5),
        name=f"thr {thr:.2f} ({r['voxels']:,})",
        visible=True if thr == 0.25 else "legendonly"))
fig3.update_layout(
    title="F3 detected fault voxels vs threshold (legend = toggle each threshold)",
    scene=dict(xaxis_title="Inline", yaxis_title="Crossline", zaxis_title="Time",
               zaxis=dict(autorange="reversed"), aspectmode="data"),
    template="plotly_dark", height=680, margin=dict(l=0, r=0, t=50, b=0))
fig3.write_html(os.path.join(FIG, "threshold_3d.html"))
print("saved threshold_3d.html")

# --- summary curves ---
thr_x = [r["threshold"] for r in rows]
fig, ax1 = plt.subplots(figsize=(9, 5))
ax1.plot(thr_x, [r["voxels"] for r in rows], "o-", color="#ef4444", label="detected voxels")
ax1.set_yscale("log"); ax1.set_xlabel("threshold"); ax1.set_ylabel("detected voxels (log)", color="#ef4444")
ax1.tick_params(axis="y", labelcolor="#ef4444"); ax1.grid(True, alpha=0.3)
ax2 = ax1.twinx()
ax2.plot(thr_x, [r["coherent_fraction"] for r in rows], "s--", color="#3b82f6", label="coherent fraction")
ax2.set_ylabel("coherent fraction (≥50-vox comps)", color="#3b82f6"); ax2.set_ylim(0, 1)
ax2.tick_params(axis="y", labelcolor="#3b82f6")
plt.title("Detections and coherence vs threshold — uploaded F3 volume")
plt.tight_layout(); plt.savefig(os.path.join(FIG, "threshold_summary.png"), dpi=150, bbox_inches="tight")
print("saved threshold_summary.png")
print("DONE")
