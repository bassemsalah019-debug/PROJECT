"""
app.py — Gradio seismic-interpretation demo (Hugging Face Spaces ready).

Upload ANY reasonable seismic volume (.npy / .segy / .sgy) of any size, or pick a
bundled example. The app reads it, reports its statistics, automatically makes it
model-compatible (tiles large volumes with a sliding window; pads/resizes small ones),
runs the trained 3D U-Net, stitches the patch predictions with Gaussian blending, and
shows the fault-probability volume as 2D slice overlays and an interactive Plotly 3D.

Run locally:   python app.py
Deploy:        push this folder to a Hugging Face Space (SDK = Gradio). See README.
"""

import os
import sys
import glob
import numpy as np
import torch
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import plotly.graph_objects as go
import gradio as gr

# --- make the project's src/ importable when run inside the repo ---------------
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
for p in (HERE, ROOT):
    if p not in sys.path:
        sys.path.insert(0, p)

from src.model import UNet3D
from src.preprocessing import load_seismic, volume_stats, predict_faults

DEVICE = torch.device("cuda" if torch.cuda.is_available() else "cpu")
PATCH = 128

# --- model / data locations (works both in-repo and as a standalone Space) -----
WEIGHTS_LOCAL = os.path.join(HERE, "model_weights.pth")
CKPT_FULL = os.path.join(ROOT, "outputs", "checkpoints", "best_model.pth")
EX_SEIS = os.path.join(ROOT, "data", "synthetic", "seis")
EX_FAULT = os.path.join(ROOT, "data", "synthetic", "fault")
if not os.path.isdir(EX_SEIS):
    EX_SEIS = os.path.join(HERE, "examples", "seis")
    EX_FAULT = os.path.join(HERE, "examples", "fault")

_MODEL = None


def get_model():
    global _MODEL
    if _MODEL is None:
        m = UNet3D(in_channels=1, out_channels=1,
                   encoder_channels=[16, 32, 64, 128], bottleneck_channels=256).to(DEVICE)
        if os.path.exists(WEIGHTS_LOCAL):
            state = torch.load(WEIGHTS_LOCAL, map_location=DEVICE, weights_only=True)
        elif os.path.exists(CKPT_FULL):
            state = torch.load(CKPT_FULL, map_location=DEVICE, weights_only=False)["model_state_dict"]
        else:
            raise gr.Error("No model weights found (model_weights.pth or "
                           "outputs/checkpoints/best_model.pth).")
        m.load_state_dict(state)
        m.eval()
        _MODEL = m
    return _MODEL


def znorm(x):
    return (x - x.mean()) / (x.std() + 1e-8)


def list_examples():
    if not os.path.isdir(EX_SEIS):
        return []
    files = sorted(glob.glob(os.path.join(EX_SEIS, "*.npy")),
                   key=lambda p: int(os.path.splitext(os.path.basename(p))[0])
                   if os.path.splitext(os.path.basename(p))[0].isdigit() else 0)
    return [os.path.basename(f) for f in files][:20]


def _load_source(example_name, uploaded):
    """Return (seismic float32 volume, ground-truth mask or None, label)."""
    if uploaded:
        path = uploaded if isinstance(uploaded, str) else uploaded.name
        return load_seismic(path), None, os.path.basename(path)
    if not example_name:
        raise gr.Error("Pick an example volume or upload a .npy / .segy file.")
    v = load_seismic(os.path.join(EX_SEIS, example_name))
    gtp = os.path.join(EX_FAULT, example_name)
    gt = (np.load(gtp) > 0.5).astype(np.float32) if os.path.exists(gtp) else None
    return v, gt, f"example {example_name}"


# ---------------------------------------------------------------------------
# Rendering
# ---------------------------------------------------------------------------
def render_2d(state, il, xl, ts, thr):
    if not state:
        return None
    seis, prob = state["seis"], state["prob"]
    D, H, W = seis.shape
    il, xl, ts = int(min(il, D - 1)), int(min(xl, H - 1)), int(min(ts, W - 1))
    panels = [(seis[il], prob[il], f"Inline {il}", "Crossline", "Time"),
              (seis[:, xl], prob[:, xl], f"Crossline {xl}", "Inline", "Time"),
              (seis[:, :, ts], prob[:, :, ts], f"Timeslice {ts}", "Inline", "Crossline")]
    fig, axes = plt.subplots(1, 3, figsize=(15, 5), facecolor="#0d1117")
    for ax, (s, p, title, xlab, ylab) in zip(axes, panels):
        s = s.T if title.startswith(("Inline", "Crossline")) else s
        p = p.T if title.startswith(("Inline", "Crossline")) else p
        valid = np.abs(s) > 1e-8
        if valid.any():
            lo, hi = np.percentile(s[valid], 2), np.percentile(s[valid], 98)
        else:
            lo, hi = -1, 1
        ax.set_facecolor("#161b22")
        ax.imshow(s, cmap="gray", aspect="auto", vmin=lo, vmax=hi, origin="lower")
        ov = np.zeros((*p.shape, 4)); ov[..., 0] = 1.0; ov[..., 3] = (p > thr) * 0.55
        ax.imshow(ov, aspect="auto", origin="lower")
        ax.set_title(title, color="white", fontsize=11)
        ax.set_xlabel(xlab, color="#9aa4b2", fontsize=8)
        ax.set_ylabel(ylab, color="#9aa4b2", fontsize=8)
        ax.tick_params(colors="#9aa4b2", labelsize=7)
    plt.suptitle(f"Predicted faults (red) · threshold = {thr:.2f}", color="white", fontsize=13)
    plt.tight_layout()
    return fig


def render_3d(state, thr):
    if not state:
        return None
    prob, gt = state["prob"], state.get("gt")
    ds = max(1, int(np.ceil(max(prob.shape) / 72)))   # adaptive: longest dim ~72
    p = prob[::ds, ::ds, ::ds]
    n = p.shape
    ii, jj, kk = np.meshgrid(np.arange(n[0]) * ds, np.arange(n[1]) * ds,
                             np.arange(n[2]) * ds, indexing="ij")
    traces = []
    if gt is not None:
        g = gt[::ds, ::ds, ::ds]
        traces.append(go.Isosurface(
            x=ii.ravel(), y=jj.ravel(), z=kk.ravel(), value=g.ravel(),
            isomin=0.5, isomax=1.0, surface_count=1, showscale=False, opacity=0.30,
            colorscale=[[0, "limegreen"], [1, "limegreen"]],
            caps=dict(x_show=False, y_show=False, z_show=False),
            name="Ground truth", showlegend=True))
    traces.append(go.Isosurface(
        x=ii.ravel(), y=jj.ravel(), z=kk.ravel(), value=p.ravel(),
        isomin=float(thr), isomax=1.0, surface_count=1, showscale=False, opacity=0.6,
        colorscale=[[0, "crimson"], [1, "crimson"]],
        caps=dict(x_show=False, y_show=False, z_show=False),
        name="Predicted faults", showlegend=True))
    fig = go.Figure(traces)
    fig.update_layout(
        title=f"Interactive 3D fault surfaces (threshold {thr:.2f}) · drag=rotate, scroll=zoom, "
              "camera icon=export PNG",
        scene=dict(xaxis_title="Inline", yaxis_title="Crossline", zaxis_title="Time/Depth",
                   zaxis=dict(autorange="reversed"), aspectmode="data"),
        legend=dict(itemsizing="constant"), height=560,
        margin=dict(l=0, r=0, t=50, b=0), template="plotly_dark")
    return fig


def _metrics_md(prob, gt, thr):
    pb = prob > thr
    if gt is None:
        return (f"**Prediction** — fault voxels > {thr:.2f}: **{100 * pb.mean():.2f}%** · "
                f"max prob {prob.max():.3f} · mean {prob.mean():.4f}")
    g = gt > 0.5
    tp = float(np.logical_and(pb, g).sum()); fp = float(np.logical_and(pb, ~g).sum())
    fn = float(np.logical_and(~pb, g).sum())
    f1 = 2 * tp / (2 * tp + fp + fn + 1e-8); iou = tp / (tp + fp + fn + 1e-8)
    pre = tp / (tp + fp + 1e-8); rec = tp / (tp + fn + 1e-8)
    return (f"**Metrics vs ground truth @ {thr:.2f}** — F1 **{f1:.3f}** · IoU {iou:.3f} · "
            f"Precision {pre:.3f} · Recall {rec:.3f}")


def _stats_md(seis_stats, info):
    s = seis_stats
    same = "✅" if info["input_shape"] == info["output_shape"] else "❌"
    gpu = f"{info['peak_gpu_mb']} MB" if info["peak_gpu_mb"] is not None else "n/a (CPU)"
    return (
        f"**Input volume** — shape `{s['shape']}` · dtype `{s['dtype']}` · "
        f"{s['size_mb']} MB ({s['voxels']:,} voxels)  \n"
        f"range [{s['min']:.3g}, {s['max']:.3g}] · mean {s['mean']:.4g} · std {s['std']:.4g}  \n"
        f"**Processing** — {info['case']}  \n"
        f"↳ {info['note']}  \n"
        f"**{info['n_patches']} patches** ({info['patch_size']}³, overlap {info['overlap']}, "
        f"{info['blend']} blending{', AMP' if info['amp'] else ''}) on `{info['device']}`  \n"
        f"runtime **{info['runtime_s']} s** · peak GPU **{gpu}**  \n"
        f"output shape `{info['output_shape']}` {same} (input == output)"
    )


# ---------------------------------------------------------------------------
# Main action
# ---------------------------------------------------------------------------
def run_detect(example_name, uploaded, small_strategy, overlap, use_amp, thr):
    seis, gt, label = _load_source(example_name, uploaded)
    sstats = volume_stats(seis)
    model = get_model()
    prob, info = predict_faults(
        model, seis, DEVICE, patch_size=PATCH, overlap=int(overlap), batch_size=4,
        blend="gaussian", use_amp=bool(use_amp), small_strategy=small_strategy)
    state = {"seis": znorm(seis).astype(np.float32), "prob": prob, "gt": gt}
    D, H, W = prob.shape
    stats = _stats_md(sstats, info) + "  \n" + _metrics_md(prob, gt, thr)
    return (
        state, stats,
        gr.update(maximum=D - 1, value=D // 2),
        gr.update(maximum=H - 1, value=H // 2),
        gr.update(maximum=W - 1, value=W // 2),
        render_2d(state, D // 2, H // 2, W // 2, thr),
        render_3d(state, thr),
    )


def on_slice(state, il, xl, ts, thr):
    return render_2d(state, il, xl, ts, thr)


def on_threshold(state, il, xl, ts, thr):
    md = _metrics_md(state["prob"], state.get("gt"), thr) if state else ""
    return render_2d(state, il, xl, ts, thr), render_3d(state, thr), md


# ---------------------------------------------------------------------------
# UI
# ---------------------------------------------------------------------------
EXAMPLES = list_examples()
INTRO = (
    "### 🌋 Seismic Fault Detection — universal 3D interpreter\n"
    "A 3D U-Net (FaultSeg3D reproduction, test F1 **0.86** / 0.88 tuned) that segments "
    "**geological faults**. Upload **any** seismic volume (`.npy`, `.segy`, `.sgy`) of any "
    "size — the app auto-tiles large volumes and pads small ones, so you never resize by hand."
)
HOWTO = (
    "The model itself only ever sees a fixed **128×128×128** cube. Real surveys are far "
    "bigger, so the app **automatically slices your volume into overlapping 128³ tiles**, "
    "runs each through the network, and **stitches the predictions back together** with "
    "smooth (Gaussian) blending at the seams — giving one fault-probability volume of the "
    "*exact same shape you uploaded*.\n\n"
    "- **Bigger than 128³?** → tiled with a sliding window (overlap is adjustable).\n"
    "- **Exactly 128³?** → a single pass.\n"
    "- **Smaller than 128³?** → zero-padded (default, lossless) or resized (interpolated).\n\n"
    "On a 16 GB GPU this handles volumes up to full-survey size (e.g. F3, 651×951×462). "
    "Mixed-precision (AMP) speeds up large jobs and saves memory."
)

with gr.Blocks(title="Seismic Fault Detection", theme=gr.themes.Soft()) as demo:
    gr.Markdown(INTRO)
    state = gr.State()
    with gr.Row():
        with gr.Column(scale=1):
            example = gr.Dropdown(EXAMPLES, value=(EXAMPLES[0] if EXAMPLES else None),
                                  label="Example volume (synthetic test set)")
            upload = gr.File(label="…or upload .npy / .segy / .sgy (any size)",
                             file_count="single", file_types=[".npy", ".sgy", ".segy"],
                             type="filepath")
            with gr.Row():
                small_strategy = gr.Radio(["pad", "resize"], value="pad",
                                          label="If smaller than 128³")
                overlap = gr.Slider(0, 64, value=32, step=8, label="Tile overlap")
            use_amp = gr.Checkbox(value=True, label="Mixed precision (AMP) on GPU")
            btn = gr.Button("Detect faults", variant="primary")
            stats_md = gr.Markdown()
            with gr.Accordion("ℹ️ How large datasets are processed", open=False):
                gr.Markdown(HOWTO)
        with gr.Column(scale=2):
            thr = gr.Slider(0.05, 0.95, value=0.5, step=0.05, label="Fault threshold")
            with gr.Row():
                il = gr.Slider(0, 127, value=64, step=1, label="Inline")
                xl = gr.Slider(0, 127, value=64, step=1, label="Crossline")
                ts = gr.Slider(0, 127, value=64, step=1, label="Timeslice")
            out2d = gr.Plot(label="2D slice overlays (prediction in red)")
            out3d = gr.Plot(label="Interactive 3D fault surfaces")

    btn.click(run_detect, [example, upload, small_strategy, overlap, use_amp, thr],
              [state, stats_md, il, xl, ts, out2d, out3d])
    for sl in (il, xl, ts):
        sl.change(on_slice, [state, il, xl, ts, thr], out2d)
    thr.change(on_threshold, [state, il, xl, ts, thr], [out2d, out3d, stats_md])
    if EXAMPLES:
        demo.load(run_detect, [example, upload, small_strategy, overlap, use_amp, thr],
                  [state, stats_md, il, xl, ts, out2d, out3d])

if __name__ == "__main__":
    demo.launch()
