"""Generate presentation-ready media from the real uploaded F3 volume:
a clean 3-panel 2D overlay and an interactive 3D fault cloud."""
import os, sys
import numpy as np, torch
from scipy import ndimage
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
import plotly.graph_objects as go
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, ROOT)
from src.model import UNet3D
from src.preprocessing import load_seismic, predict_faults
FIG = os.path.join(ROOT, "outputs", "figures")
DEV = torch.device("cuda" if torch.cuda.is_available() else "cpu")
UP = r"C:\Users\student\Desktop\My Data Bassem\Fault_enhancement_filter.sgy"

up = load_seismic(UP)
ck = torch.load(os.path.join(ROOT,"outputs","checkpoints","best_model.pth"),map_location=DEV,weights_only=False)
m = UNet3D(1,1,[16,32,64,128],256).to(DEV); m.load_state_dict(ck["model_state_dict"]); m.eval()
prob, info = predict_faults(m, up.astype(np.float32), DEV, blend="gaussian", use_amp=True)
print("inference:", info["runtime_s"], "s", info["n_patches"], "patches")
D, H, W = prob.shape
thr = 0.25  # recommended real-data operating threshold (Section M threshold-sensitivity study)

# pick the MOST-FAULTED inline / crossline / timeslice (clearest fault interpretation)
M = 32; valid2d = up.std(axis=2) > 1e-4
deep = ndimage.distance_transform_edt(valid2d) > 24 if (~valid2d).any() else np.ones_like(valid2d, bool)
_mask = prob > thr; _mask[:, :, :M] = False; _mask[:, :, -M:] = False; _mask &= deep[:, :, None]
il = int(_mask.sum(axis=(1, 2)).argmax()); xl = int(_mask.sum(axis=(0, 2)).argmax()); tsm = int(_mask.sum(axis=(0, 1)).argmax())
print(f"most-faulted inline={il}, crossline={xl}, timeslice={tsm} (midpoints {D//2},{H//2},{W//2})")

# 3-panel 2D
panels = [(up[il], prob[il], f"Inline {il} (most-faulted)"), (up[:,xl], prob[:,xl], f"Crossline {xl} (most-faulted)"),
          (up[:,:,tsm], prob[:,:,tsm], f"Timeslice {tsm} (most-faulted)")]
fig, ax = plt.subplots(1, 3, figsize=(16, 5), facecolor="#0d1117")
for a,(s,p,t) in zip(ax, panels):
    s = s.T if not t.startswith("Time") else s; p = p.T if not t.startswith("Time") else p
    v = np.abs(s) > 1e-8; lo,hi = (np.percentile(s[v],2),np.percentile(s[v],98)) if v.any() else (-1,1)
    a.imshow(s, cmap="gray", aspect="auto", vmin=lo, vmax=hi, origin="lower")
    pp = ndimage.maximum_filter(p,2); ov=np.zeros((*pp.shape,4)); ov[...,0]=1; ov[...,3]=(pp>thr)*0.7
    a.imshow(ov, aspect="auto", origin="lower"); a.set_title(t, color="white", fontsize=11)
    a.set_facecolor("#161b22"); a.tick_params(colors="#9aa4b2", labelsize=7)
plt.suptitle(f"F3 fault-enhancement volume — model fault prediction (red), threshold {thr}", color="white", fontsize=13)
plt.tight_layout(); plt.savefig(os.path.join(FIG,"demo_real_2d.png"), dpi=150, facecolor="#0d1117", bbox_inches="tight")
print("saved demo_real_2d.png")

# 3D fault cloud (interior voxels > thr, subsampled)
M=32; valid2d = up.std(axis=2) > 1e-4
deep = ndimage.distance_transform_edt(valid2d) > 24
mask = prob>thr; mask[:,:,:M]=False; mask[:,:,-M:]=False; mask &= deep[:,:,None]
c = np.argwhere(mask)
if len(c) > 35000:
    c = c[np.random.default_rng(0).choice(len(c), 35000, replace=False)]
fig3 = go.Figure(go.Scatter3d(x=c[:,0], y=c[:,1], z=c[:,2], mode="markers",
    marker=dict(size=1.5, color=c[:,2], colorscale="Hot", opacity=0.6), name="Predicted faults"))
fig3.update_layout(title=f"F3 detected fault voxels in 3D ({len(c):,} shown, threshold {thr})",
    scene=dict(xaxis_title="Inline", yaxis_title="Crossline", zaxis_title="Time",
               zaxis=dict(autorange="reversed"), aspectmode="data"),
    template="plotly_dark", height=640, margin=dict(l=0,r=0,t=50,b=0))
fig3.write_html(os.path.join(FIG,"demo_real_3d.html"))
print("saved demo_real_3d.html")
