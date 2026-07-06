import os, sys, json, time
import numpy as np
import torch
from scipy import ndimage, stats as sstats
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from src.model import UNet3D
from src.preprocessing import load_seismic, volume_stats, predict_faults

UPLOAD = r"C:\Users\student\Desktop\My Data Bassem\Fault_enhancement_filter.sgy"
FIG = os.path.join(ROOT, "outputs", "figures")
os.makedirs(FIG, exist_ok=True)
DEV = torch.device("cuda" if torch.cuda.is_available() else "cpu")


def dist(v, n=400000):
    s = v.ravel()[:: max(1, v.size // n)]
    return dict(min=float(s.min()), max=float(s.max()), mean=float(s.mean()),
                std=float(s.std()), skew=float(sstats.skew(s)),
                kurtosis=float(sstats.kurtosis(s)),
                zero_frac=float((s == 0).mean()),
                p01=float(np.percentile(s, 1)), p50=float(np.percentile(s, 50)),
                p99=float(np.percentile(s, 99)))


print("Loading upload:", UPLOAD)
t0 = time.time()
up = load_seismic(UPLOAD)
print("loaded in %.1fs" % (time.time() - t0))
st = volume_stats(up)
print("UPLOAD stats:", st)
print("UPLOAD distribution:", dist(up))

ex = load_seismic(os.path.join(ROOT, "data", "synthetic", "seis", "0.npy"))
print("\nSYNTHETIC training cube distribution:", dist(ex))

# --- run our model ---
ckpt = torch.load(os.path.join(ROOT, "outputs", "checkpoints", "best_model.pth"),
                  map_location=DEV, weights_only=False)
model = UNet3D(1, 1, [16, 32, 64, 128], 256).to(DEV)
model.load_state_dict(ckpt["model_state_dict"]); model.eval()

prob, info = predict_faults(model, up.astype(np.float32), DEV, blend="gaussian", use_amp=True)
print("\nINFERENCE info:", info)

# --- quality report (confident interior: exclude 32-voxel window margins) ---
M = 32
D, H, W = prob.shape
valid2d = up.std(axis=2) > 1e-4
deep = ndimage.distance_transform_edt(valid2d) > 24 if (~valid2d).any() else np.ones_like(valid2d, bool)
mask = prob > 0.5
mask[:, :, :M] = False; mask[:, :, -M:] = False
mask &= deep[:, :, None]
n_above = int(mask.sum())
interior_vox = int(deep.sum()) * (W - 2 * M)
pflat = prob[:, :, M:-M][deep[:, :, None].repeat(W - 2 * M, axis=2)]
struct = np.ones((3, 3, 3), bool)
lbl, ncc = ndimage.label(mask, structure=struct)
if ncc:
    sizes = np.bincount(lbl.ravel()); sizes[0] = 0
    order = np.argsort(sizes)[::-1]
    top = [int(c) for c in order[:3] if sizes[c] > 0]
    spans = [int(np.ptp(np.where(np.any(lbl == c, axis=(1, 2)))[0]) + 1) for c in top]
    coherent_frac = float(sizes[sizes >= 50].sum() / max(sizes.sum(), 1))
    largest = int(sizes.max())
else:
    top, spans, coherent_frac, largest = [], [], 0.0, 0

report = dict(
    file=os.path.basename(UPLOAD), input_shape=info["input_shape"],
    output_shape=info["output_shape"], n_patches=info["n_patches"],
    runtime_s=info["runtime_s"], peak_gpu_mb=info["peak_gpu_mb"],
    interior_voxels=interior_vox, voxels_above_0p5=n_above,
    fault_fraction_pct=round(100 * n_above / max(interior_vox, 1), 4),
    mean_interior_prob=round(float(pflat.mean()), 4),
    p99_interior=round(float(np.percentile(pflat, 99)), 4),
    p999_interior=round(float(np.percentile(pflat, 99.9)), 4),
    max_prob=round(float(prob.max()), 4),
    n_components=int(ncc), largest_component=largest,
    top3_inline_spans=spans, coherent_fraction=round(coherent_frac, 3),
)
print("\nQUALITY REPORT:", json.dumps(report, indent=2))
with open(os.path.join(ROOT, "outputs", "upload_quality_report.json"), "w") as fh:
    json.dump({"upload_dist": dist(up), "synthetic_dist": dist(ex),
               "inference": info, "quality": report}, fh, indent=2)

# --- figure: input inline + prediction overlay + prob histogram ---
il = D // 2
fig, axes = plt.subplots(1, 3, figsize=(16, 5), facecolor="#0d1117")
s = up[il].T; lo, hi = np.percentile(s, 2), np.percentile(s, 98)
axes[0].imshow(s, cmap="gray", aspect="auto", vmin=lo, vmax=hi, origin="lower")
axes[0].set_title(f"Input (Fault_enhancement_filter) inline {il}", color="white", fontsize=10)
axes[1].imshow(s, cmap="gray", aspect="auto", vmin=lo, vmax=hi, origin="lower")
p = ndimage.maximum_filter(prob[il].T, 2); ov = np.zeros((*p.shape, 4)); ov[..., 0] = 1; ov[..., 3] = (p > 0.5) * 0.7
axes[1].imshow(ov, aspect="auto", origin="lower")
axes[1].set_title("Model prediction (red, thr 0.5)", color="white", fontsize=10)
axes[2].hist(prob.ravel()[::50], bins=80, color="#ef4444"); axes[2].set_yscale("log")
axes[2].set_title("Fault-probability histogram (log)", color="white", fontsize=10)
for a in axes[:2]:
    a.set_facecolor("#161b22"); a.tick_params(colors="#9aa4b2", labelsize=7)
axes[2].set_facecolor("#161b22"); axes[2].tick_params(colors="#9aa4b2", labelsize=7)
plt.suptitle("Uploaded volume — input, model prediction, probability distribution", color="white")
plt.tight_layout()
plt.savefig(os.path.join(FIG, "upload_analysis.png"), dpi=150, facecolor="#0d1117", bbox_inches="tight")
print("\nSaved: outputs/figures/upload_analysis.png + outputs/upload_quality_report.json")
print("DONE")
