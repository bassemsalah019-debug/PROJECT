"""
penobscot_eval.py — run the trained model on the Penobscot 3D survey (Zenodo
"Penobscot Interpretation Dataset", dataset.h5) and compare to F3.

Penobscot has no dense fault labels (only 7 horizons), so the evaluation is
qualitative: fault continuity, coherence, confidence distribution, plausibility.
Produces publication-quality figures (light theme) + an F3 head-to-head + JSON.
"""
import os, sys, json, gc
import numpy as np, torch, h5py
from scipy import ndimage, stats as sstats
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, ROOT)
from src.model import UNet3D
from src.preprocessing import load_seismic, volume_stats, predict_faults

DEV = torch.device("cuda" if torch.cuda.is_available() else "cpu")
FIG = os.path.join(ROOT, "outputs", "figures"); M = 32; STRUCT = np.ones((3, 3, 3), bool)
THR = 0.25  # real-data display/operating threshold (Section M)

ck = torch.load(os.path.join(ROOT, "outputs", "checkpoints", "best_model.pth"),
                map_location=DEV, weights_only=False)
model = UNet3D(1, 1, [16, 32, 64, 128], 256).to(DEV); model.load_state_dict(ck["model_state_dict"]); model.eval()


def load_penobscot(h5_path):
    with h5py.File(h5_path, "r") as f:
        feat = f["features"]
        print("  features raw shape:", feat.shape, feat.dtype)
        arr = np.asarray(feat[:]).astype(np.float32)
    arr = np.squeeze(arr)                         # drop channel -> 3D
    # arrange to (inline, crossline, time) with the 1501 (time) axis last
    if arr.ndim == 3:
        ax_time = int(np.argmax(arr.shape[1:])) + 1  # largest of the two non-inline axes
        if ax_time != 2:
            arr = np.swapaxes(arr, ax_time, 2)
    return np.ascontiguousarray(arr, dtype=np.float32)


def quality(seis, prob, thr):
    D, H, W = prob.shape
    valid2d = seis.std(axis=2) > 1e-4
    deep = ndimage.distance_transform_edt(valid2d) > 24 if (~valid2d).any() else np.ones_like(valid2d, bool)
    mask = prob > thr; mask[:, :, :M] = False; mask[:, :, -M:] = False; mask &= deep[:, :, None]
    n = int(mask.sum()); interior = int(deep.sum()) * (W - 2 * M)
    pf = prob[:, :, M:-M][deep[:, :, None].repeat(W - 2 * M, axis=2)]
    lbl, ncc = ndimage.label(mask, structure=STRUCT)
    sizes = np.bincount(lbl.ravel()); sizes[0] = 0
    coh = float(sizes[sizes >= 50].sum() / max(sizes.sum(), 1)) if ncc else 0.0
    del lbl; gc.collect()
    return dict(threshold=thr, voxels=n, fault_frac_pct=round(100 * n / max(interior, 1), 3),
                mean_prob=round(float(pf.mean()), 4), p999=round(float(np.percentile(pf, 99.9)), 4),
                n_components=int(ncc), largest=int(sizes.max()) if ncc else 0,
                coherent_fraction=round(coh, 3)), deep


def kurt(v):
    s = v.ravel()[:: max(1, v.size // 300000)]
    return round(float(sstats.kurtosis(s)), 2)


# ---- load + infer Penobscot ----
print("Loading Penobscot...")
pen = load_penobscot(os.path.join(ROOT, "data", "penobscot", "dataset.h5"))
print("  cube (inline,xline,time):", pen.shape, "| stats:", volume_stats(pen), "| kurt", kurt(pen))
pen_prob, pen_info = predict_faults(model, pen, DEV, blend="gaussian", use_amp=True)
print("  inference:", pen_info["runtime_s"], "s,", pen_info["n_patches"], "patches")

# ---- F3 for head-to-head (same model + pipeline) ----
print("Loading F3...")
f3 = load_seismic(os.path.join(ROOT, "data", "f3", "f3.segy"))
f3_prob, f3_info = predict_faults(model, f3.astype(np.float32), DEV, blend="gaussian", use_amp=True)

report = {"penobscot": {"shape": pen_info["input_shape"], "kurtosis": kurt(pen),
                        "runtime_s": pen_info["runtime_s"], "n_patches": pen_info["n_patches"]},
          "f3": {"shape": f3_info["input_shape"], "kurtosis": kurt(f3)}}
for name, seis, prob in [("penobscot", pen, pen_prob), ("f3", f3, f3_prob)]:
    for t in (0.25, 0.50):
        q, deep = quality(seis, prob, t)
        report[name][f"thr_{t}"] = q
        if name == "penobscot" and t == THR:
            pen_deep = deep
print(json.dumps(report, indent=2))
with open(os.path.join(ROOT, "outputs", "penobscot_eval.json"), "w") as fh:
    json.dump(report, fh, indent=2)

# ---- publication figures (light theme, seismic time-down convention) ----
def overlay(ax, seis2d, prob2d, deep1d, thr, title, xlab, ylab):
    s = seis2d.T; p = ndimage.maximum_filter(prob2d.T, 2)            # (time, x)
    v = np.abs(s) > 1e-8; lo, hi = (np.percentile(s[v], 2), np.percentile(s[v], 98)) if v.any() else (-1, 1)
    ax.imshow(s, cmap="gray", aspect="auto", vmin=lo, vmax=hi, origin="upper")
    keep = np.tile(deep1d, (s.shape[0], 1)); keep[:M] = False; keep[-M:] = False
    ov = np.zeros((*p.shape, 4)); ov[..., 0] = 0.85; ov[..., 3] = ((p > thr) & keep) * 0.8
    ax.imshow(ov, aspect="auto", origin="upper")
    ax.set_title(title, fontsize=11); ax.set_xlabel(xlab, fontsize=9); ax.set_ylabel(ylab, fontsize=9)
    ax.tick_params(labelsize=7)

# 1) Penobscot 3-view
D, H, W = pen.shape
fig, ax = plt.subplots(1, 3, figsize=(16, 5))
overlay(ax[0], pen[D // 2], pen_prob[D // 2], pen_deep[D // 2], THR, f"Inline {D//2}", "Crossline", "Time (samples)")
overlay(ax[1], pen[:, H // 2], pen_prob[:, H // 2], pen_deep[:, H // 2], THR, f"Crossline {H//2}", "Inline", "Time (samples)")
# timeslice (map view) — plain overlay
ts = W // 2; s = pen[:, :, ts]; p = ndimage.maximum_filter(pen_prob[:, :, ts], 2)
ax[2].imshow(s.T, cmap="gray", aspect="auto", vmin=np.percentile(s, 2), vmax=np.percentile(s, 98))
ov = np.zeros((*p.T.shape, 4)); ov[..., 0] = 0.85; ov[..., 3] = (p.T > THR) * 0.8
ax[2].imshow(ov, aspect="auto"); ax[2].set_title(f"Timeslice {ts}", fontsize=11)
ax[2].set_xlabel("Inline", fontsize=9); ax[2].set_ylabel("Crossline", fontsize=9); ax[2].tick_params(labelsize=7)
plt.suptitle(f"Penobscot 3D — predicted faults (red), threshold {THR}", fontsize=14, fontweight="bold")
plt.tight_layout(); plt.savefig(os.path.join(FIG, "penobscot_2d.png"), dpi=200, bbox_inches="tight")
plt.close(); print("saved penobscot_2d.png")

# 2) F3 vs Penobscot inline comparison
f3_deep = (ndimage.distance_transform_edt(f3.std(axis=2) > 1e-4) > 24)
fig, ax = plt.subplots(1, 2, figsize=(14, 5.5))
overlay(ax[0], f3[f3.shape[0] // 2], f3_prob[f3.shape[0] // 2], f3_deep[f3.shape[0] // 2], THR,
        "F3 (North Sea) — inline", "Crossline", "Time (samples)")
overlay(ax[1], pen[D // 2], pen_prob[D // 2], pen_deep[D // 2], THR,
        "Penobscot (Nova Scotia) — inline", "Crossline", "Time (samples)")
plt.suptitle(f"Generalization beyond F3 — same model, two surveys (threshold {THR})", fontsize=13, fontweight="bold")
plt.tight_layout(); plt.savefig(os.path.join(FIG, "penobscot_vs_f3.png"), dpi=200, bbox_inches="tight")
plt.close(); print("saved penobscot_vs_f3.png")

# 3) confidence distribution comparison
fig, ax = plt.subplots(figsize=(9, 5))
ax.hist(f3_prob.ravel()[::40], bins=80, histtype="step", color="#1f77b4", lw=2, label="F3", density=True)
ax.hist(pen_prob.ravel()[::40], bins=80, histtype="step", color="#d62728", lw=2, label="Penobscot", density=True)
ax.axvline(THR, color="k", ls="--", lw=1, label=f"threshold {THR}")
ax.set_yscale("log"); ax.set_xlabel("Fault probability"); ax.set_ylabel("density (log)")
ax.set_title("Confidence distribution — F3 vs Penobscot"); ax.legend(); ax.grid(alpha=0.3)
plt.tight_layout(); plt.savefig(os.path.join(FIG, "penobscot_confidence.png"), dpi=200, bbox_inches="tight")
plt.close(); print("saved penobscot_confidence.png")

# 4) interactive 3D fault cloud
try:
    import plotly.graph_objects as go
    mask = pen_prob > THR; mask[:, :, :M] = False; mask[:, :, -M:] = False; mask &= pen_deep[:, :, None]
    c = np.argwhere(mask)
    if len(c) > 35000:
        c = c[np.random.default_rng(0).choice(len(c), 35000, replace=False)]
    fig3 = go.Figure(go.Scatter3d(x=c[:, 0], y=c[:, 1], z=c[:, 2], mode="markers",
        marker=dict(size=1.5, color=c[:, 2], colorscale="Hot", opacity=0.6)))
    fig3.update_layout(title=f"Penobscot 3D detected faults ({len(c):,} voxels, threshold {THR})",
        scene=dict(xaxis_title="Inline", yaxis_title="Crossline", zaxis_title="Time",
                   zaxis=dict(autorange="reversed"), aspectmode="data"),
        template="plotly_white", height=640, margin=dict(l=0, r=0, t=50, b=0))
    fig3.write_html(os.path.join(FIG, "penobscot_3d.html")); print("saved penobscot_3d.html")
except Exception as e:
    print("3d skipped:", e)
print("DONE")
