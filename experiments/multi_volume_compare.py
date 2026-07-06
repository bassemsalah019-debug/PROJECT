"""Input-representation comparison: run the model through the IDENTICAL pipeline on
different seismic representations and compare geological coherence of the predictions.

Same-survey controlled pair (F3 raw amplitude vs F3 fault-enhancement filter) is the
scientifically clean comparison; Seismic.sgy adds a different-survey raw-amplitude point.
(issap20 AI/Pp/Fault are 2D, 101x1x751 — unusable for the 3D model — so excluded.)
"""
import os, sys, json, gc
import numpy as np, torch
from scipy import ndimage, stats as sstats
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, ROOT)
from src.model import UNet3D
from src.preprocessing import load_seismic, predict_faults

DEV = torch.device("cuda" if torch.cuda.is_available() else "cpu")
FIG = os.path.join(ROOT, "outputs", "figures"); M = 32; STRUCT = np.ones((3, 3, 3), bool)
ck = torch.load(os.path.join(ROOT, "outputs", "checkpoints", "best_model.pth"),
                map_location=DEV, weights_only=False)
model = UNet3D(1, 1, [16, 32, 64, 128], 256).to(DEV); model.load_state_dict(ck["model_state_dict"]); model.eval()

# (label, path, precomputed_prob_path or None)
VOLS = [
    ("F3 raw amplitude", os.path.join(ROOT, "data", "f3", "f3.segy"), None),
    ("F3 fault-enhanced (upload)", r"C:\Users\student\Desktop\My Data Bassem\Fault_enhancement_filter.sgy",
     os.path.join(ROOT, "outputs", "upload_prediction.npy")),
    ("Seismic.sgy (other survey, raw)", r"D:\Data Bssem\DATA\Seismic.sgy", None),
]


def quality(seis, prob, thr=0.5):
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
    return dict(voxels=n, fault_frac_pct=round(100 * n / max(interior, 1), 3),
                mean_prob=round(float(pf.mean()), 4), p999=round(float(np.percentile(pf, 99.9)), 4),
                n_components=int(ncc), largest=int(sizes.max()) if ncc else 0,
                coherent_fraction=round(coh, 3)), deep


results = []
panels = []
for label, path, prob_path in VOLS:
    if not os.path.exists(path):
        print("MISSING:", path); continue
    seis = load_seismic(path)
    s = seis.ravel()[:: max(1, seis.size // 300000)]
    kurt = float(sstats.kurtosis(s))
    if prob_path and os.path.exists(prob_path):
        prob = np.load(prob_path); rt, npatch = "(reused)", "(reused)"
    else:
        prob, info = predict_faults(model, seis.astype(np.float32), DEV, blend="gaussian", use_amp=True)
        rt, npatch = info["runtime_s"], info["n_patches"]
    q, deep = quality(seis, prob)
    rec = dict(label=label, shape=tuple(int(x) for x in seis.shape), kurtosis=round(kurt, 2),
               runtime_s=rt, n_patches=npatch, **q)
    results.append(rec)
    print(json.dumps(rec, indent=2))
    panels.append((label, seis, prob, deep))
    del seis, prob; gc.collect()

with open(os.path.join(ROOT, "outputs", "input_type_comparison.json"), "w") as fh:
    json.dump(results, fh, indent=2)

# figure: one mid-inline per volume with prediction overlay (threshold 0.5)
fig, axes = plt.subplots(1, len(panels), figsize=(6 * len(panels), 5.5), facecolor="#0d1117")
if len(panels) == 1:
    axes = [axes]
for ax, (label, seis, prob, deep) in zip(axes, panels):
    il = seis.shape[0] // 2
    s = seis[il].T; v = np.abs(s) > 1e-8
    lo, hi = (np.percentile(s[v], 2), np.percentile(s[v], 98)) if v.any() else (-1, 1)
    ax.set_facecolor("#161b22")
    ax.imshow(s, cmap="gray", aspect="auto", vmin=lo, vmax=hi, origin="lower")
    p = ndimage.maximum_filter(prob[il].T, 2)
    keep = np.tile(deep[il], (s.shape[0], 1)); keep[:M] = False; keep[-M:] = False
    ov = np.zeros((*p.shape, 4)); ov[..., 0] = 1.0; ov[..., 3] = ((p > 0.5) & keep) * 0.7
    ax.imshow(ov, aspect="auto", origin="lower")
    ax.set_title(label, color="white", fontsize=10)
    ax.tick_params(colors="#9aa4b2", labelsize=6)
plt.suptitle("Fault prediction by input representation (mid inline, threshold 0.5)",
             color="white", fontsize=13)
plt.tight_layout()
plt.savefig(os.path.join(FIG, "input_type_comparison.png"), dpi=140, facecolor="#0d1117", bbox_inches="tight")
print("saved input_type_comparison.png + input_type_comparison.json")
