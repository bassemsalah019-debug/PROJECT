"""
adabn_compare.py — Compare three F3 inference conditions and report honest
quantitative + qualitative differences.

Conditions
  1. global     : legacy global-volume z-score        -> outputs/f3_prediction_globalnorm.npy
  2. perpatch   : per-patch z-score (training-matched) -> outputs/f3_prediction.npy
  3. adabn      : AdaBN BN-stat adaptation + per-patch  -> outputs/f3_prediction_adabn.npy

All statistics are computed on the *deep interior* of the survey only: the
irregular F3 polygon and the sliding-window edges produce boundary artifacts,
so detections within 24 traces of the no-data zone (and within 32 time samples
of the volume's top/bottom) are excluded — identical masking to results.ipynb.

Outputs
  outputs/adabn_comparison.json                  (all numbers)
  outputs/figures/f3_adabn_inline_comparison.png (raw | global | perpatch | adabn)
  outputs/figures/f3_adabn_summary.png           (bar charts)
  outputs/figures/f3_adabn_fault_cloud_3d.html   (interactive 3D fault voxels)
  outputs/figures/f3_adabn_{inline,crossline,timeslice}.png (regenerated views)
"""

import os
import sys
import gc
import json
import numpy as np
from scipy import ndimage

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

from src.inference import load_segy_cube
from src.visualize import plot_slice_with_fault_overlay

FIG_DIR = os.path.join(ROOT, "outputs", "figures")
os.makedirs(FIG_DIR, exist_ok=True)

THRESH = 0.5
M = 32            # sliding-window overlap: exclude this many time samples at top/bottom
EDGE_TRACES = 24  # exclude detections within this many traces of the no-data polygon
STRUCT = np.ones((3, 3, 3), dtype=bool)  # 26-connectivity for 3D components

CONDITIONS = [
    ("global",   "Global norm (legacy)",        "outputs/f3_prediction_globalnorm.npy"),
    ("perpatch", "Per-patch norm",              "outputs/f3_prediction.npy"),
    ("adabn",    "AdaBN + per-patch norm",      "outputs/f3_prediction_adabn.npy"),
]


def interior_mask_2d(f3_seis):
    """(D,H) bool: survey positions deeper than EDGE_TRACES inside the polygon."""
    valid = f3_seis.std(axis=2) > 1e-4
    return ndimage.distance_transform_edt(valid) > EDGE_TRACES


def condition_stats(pred, deep2d):
    """Quantitative metrics on the deep interior for one prediction volume."""
    D, H, W = pred.shape
    # 3D interior fault mask (prob>THRESH, deep interior, away from time edges)
    mask = pred > THRESH
    mask[:, :, :M] = False
    mask[:, :, -M:] = False
    mask &= deep2d[:, :, None]

    n_above = int(mask.sum())

    # Confidence on the interior (all interior voxels, not just detections)
    interior_vals = pred[:, :, M:-M][deep2d[:, :, None].repeat(W - 2 * M, axis=2)]
    mean_prob = float(interior_vals.mean())
    p99 = float(np.percentile(interior_vals, 99))
    p999 = float(np.percentile(interior_vals, 99.9))
    pmax = float(interior_vals.max())
    interior_voxels = int(interior_vals.size)
    fault_frac_pct = 100.0 * n_above / max(interior_voxels, 1)

    # Connected-component / continuity analysis on the interior detections
    lbl, ncc = ndimage.label(mask, structure=STRUCT)
    if ncc > 0:
        sizes = np.bincount(lbl.ravel())
        sizes[0] = 0  # background
        order = np.argsort(sizes)[::-1]
        top_ids = [int(c) for c in order[:3] if sizes[c] > 0]
        largest = int(sizes.max())
        # inline span (lateral coherence) of each of the top components
        spans = []
        comp_sizes = []
        for cid in top_ids:
            inl = np.where(np.any(lbl == cid, axis=(1, 2)))[0]
            spans.append(int(inl.max() - inl.min() + 1))
            comp_sizes.append(int(sizes[cid]))
        mean_cc = float(sizes[sizes > 0].mean())
    else:
        largest, spans, comp_sizes, mean_cc = 0, [], [], 0.0

    # 3D fault-voxel coordinates for the interactive plot (subsample if large)
    coords = np.argwhere(mask)
    if coords.shape[0] > 30000:
        sel = np.random.default_rng(0).choice(coords.shape[0], 30000, replace=False)
        coords = coords[sel]

    # per-inline interior detection counts (for picking comparison slices)
    per_inline = mask.sum(axis=(1, 2)).astype(int)

    stats = dict(
        interior_voxels=interior_voxels,
        n_above_thresh=n_above,
        fault_frac_pct=fault_frac_pct,
        mean_prob=mean_prob,
        p99=p99, p999=p999, pmax=pmax,
        n_components=int(ncc),
        largest_cc=largest,
        top3_component_sizes=comp_sizes,
        top3_inline_spans=spans,
        mean_cc_size=mean_cc,
    )
    del lbl, mask
    gc.collect()
    return stats, coords, per_inline


def main():
    print("Loading F3 seismic (for masks + overlays)...")
    f3_seis = load_segy_cube(os.path.join(ROOT, "data", "f3", "f3.segy"))
    D, H, W = f3_seis.shape
    print(f"  F3 shape: {f3_seis.shape}")
    deep2d = interior_mask_2d(f3_seis)
    print(f"  Deep-interior positions: {int(deep2d.sum()):,} of {D*H:,} "
          f"({100*deep2d.mean():.1f}%)")

    results = {}
    coords_by_cond = {}
    per_inline_by_cond = {}

    for key, label, rel in CONDITIONS:
        path = os.path.join(ROOT, rel)
        if not os.path.exists(path):
            print(f"  [skip] {label}: missing {rel}")
            continue
        print(f"Analyzing {label} ({rel})...")
        pred = np.load(path)
        assert pred.shape == f3_seis.shape, f"{rel} shape {pred.shape} != {f3_seis.shape}"
        stats, coords, per_inline = condition_stats(pred, deep2d)
        results[key] = dict(label=label, path=rel, **stats)
        coords_by_cond[key] = coords
        per_inline_by_cond[key] = per_inline
        print(f"    interior>0.5: {stats['n_above_thresh']:>8,} "
              f"| mean p: {stats['mean_prob']:.4f} | p99.9: {stats['p999']:.3f} "
              f"| comps: {stats['n_components']:>4} | largest: {stats['largest_cc']:>6,} "
              f"| top spans (inlines): {stats['top3_inline_spans']}")
        del pred
        gc.collect()

    # --- save numbers ---
    out_json = os.path.join(ROOT, "outputs", "adabn_comparison.json")
    with open(out_json, "w") as fh:
        json.dump(results, fh, indent=2)
    print(f"Saved: {out_json}")

    # --- print comparison table ---
    keys = [k for k, _, _ in CONDITIONS if k in results]
    print("\n" + "=" * 92)
    print("F3 NORMALIZATION / DOMAIN-ADAPTATION COMPARISON (deep interior only)")
    print("=" * 92)
    rows = [
        ("Interior voxels > 0.5", "n_above_thresh", "{:,}"),
        ("Fault fraction (%)", "fault_frac_pct", "{:.4f}"),
        ("Mean interior prob", "mean_prob", "{:.4f}"),
        ("Interior p99.9", "p999", "{:.3f}"),
        ("Interior max prob", "pmax", "{:.3f}"),
        ("# connected comps", "n_components", "{:,}"),
        ("Largest comp (voxels)", "largest_cc", "{:,}"),
        ("Mean comp size", "mean_cc_size", "{:.1f}"),
    ]
    hdr = f"{'Metric':<26}" + "".join(f"{results[k]['label'][:22]:>24}" for k in keys)
    print(hdr)
    print("-" * len(hdr))
    for name, field, fmt in rows:
        line = f"{name:<26}"
        for k in keys:
            line += f"{fmt.format(results[k][field]):>24}"
        print(line)
    print("Top-3 component inline spans:")
    for k in keys:
        print(f"  {results[k]['label']:<26}: {results[k]['top3_inline_spans']} "
              f"(sizes {results[k]['top3_component_sizes']})")
    print("=" * 92)

    # --- pick comparison inlines: spread across the most-detected interior inlines ---
    combined = sum(per_inline_by_cond[k] for k in keys)
    combined[:M] = 0
    combined[-M:] = 0
    top = sorted(np.argsort(combined)[::-1][:24].tolist())
    sel_inlines = [top[0], top[len(top) // 2], top[-1]] if len(top) >= 3 else top
    print(f"Comparison inlines: {sel_inlines}")

    # --- 4-column inline comparison figure (raw | global | perpatch | adabn) ---
    FLOOR = 0.25
    valid2d = f3_seis.std(axis=2) > 1e-4
    fig, axes = plt.subplots(len(sel_inlines), 1 + len(keys),
                             figsize=(5 * (1 + len(keys)), 4.2 * len(sel_inlines)),
                             facecolor="#0d1117", squeeze=False)
    # preload the needed inline slices from each prediction via mmap
    pred_mm = {k: np.load(os.path.join(ROOT, dict((c[0], c[2]) for c in CONDITIONS)[k]),
                          mmap_mode="r") for k in keys}
    for r, il in enumerate(sel_inlines):
        seis = f3_seis[il].T
        valid = np.tile(valid2d[il], (seis.shape[0], 1))
        keep = np.tile(deep2d[il], (seis.shape[0], 1))
        keep[:M] = False
        keep[-M:] = False
        lo, hi = np.percentile(seis[valid], 2), np.percentile(seis[valid], 98)
        seis_disp = np.where(valid, seis, np.nan)

        ax = axes[r][0]
        ax.set_facecolor("#161b22")
        ax.imshow(seis_disp, cmap="gray", aspect="auto", vmin=lo, vmax=hi)
        ax.set_title(f"RAW seismic — inline {il}", color="white", fontsize=10)
        ax.set_ylabel("Time sample", color="#a0a0a0", fontsize=8)
        ax.tick_params(colors="#a0a0a0", labelsize=7)

        for c, k in enumerate(keys, start=1):
            prob = ndimage.maximum_filter(np.asarray(pred_mm[k][il]).T, size=3)
            alpha = np.clip((prob - FLOOR) / (0.9 - FLOOR), 0, 1) * 0.9 * keep
            ax = axes[r][c]
            ax.set_facecolor("#161b22")
            ax.imshow(seis_disp, cmap="gray", aspect="auto", vmin=lo, vmax=hi)
            overlay = np.zeros((*alpha.shape, 4))
            overlay[..., 0] = 1.0
            overlay[..., 3] = alpha
            ax.imshow(overlay, aspect="auto")
            ax.set_title(f"{results[k]['label']} — inline {il}",
                         color="white", fontsize=10)
            ax.tick_params(colors="#a0a0a0", labelsize=7)
            ax.set_xlabel("Crossline", color="#a0a0a0", fontsize=8)

    plt.suptitle("F3 fault detection — normalization vs AdaBN (red opacity = confidence)",
                 color="white", fontsize=13)
    plt.tight_layout()
    p = os.path.join(FIG_DIR, "f3_adabn_inline_comparison.png")
    plt.savefig(p, dpi=150, bbox_inches="tight", facecolor=fig.get_facecolor())
    plt.close()
    print(f"Saved: {p}")

    # --- summary bar charts ---
    fig, axes = plt.subplots(1, 3, figsize=(16, 4.5))
    labels = [results[k]["label"] for k in keys]
    colors = ["#9ca3af", "#3b82f6", "#ef4444"][:len(keys)]
    axes[0].bar(labels, [results[k]["n_above_thresh"] for k in keys], color=colors)
    axes[0].set_title("Interior detections (voxels > 0.5)")
    axes[1].bar(labels, [results[k]["p999"] for k in keys], color=colors)
    axes[1].set_title("Interior 99.9th-percentile probability")
    axes[2].bar(labels, [results[k]["largest_cc"] for k in keys], color=colors)
    axes[2].set_title("Largest connected fault component (voxels)")
    for ax in axes:
        ax.tick_params(axis="x", rotation=20, labelsize=8)
        ax.grid(True, axis="y", alpha=0.3)
    plt.tight_layout()
    p = os.path.join(FIG_DIR, "f3_adabn_summary.png")
    plt.savefig(p, dpi=150, bbox_inches="tight")
    plt.close()
    print(f"Saved: {p}")

    # --- interactive 3D fault cloud (continuity in 3D) ---
    try:
        import plotly.graph_objects as go
        fig3d = go.Figure()
        cmap = {"global": "#9ca3af", "perpatch": "#3b82f6", "adabn": "#ef4444"}
        for k in keys:
            c = coords_by_cond[k]
            fig3d.add_trace(go.Scatter3d(
                x=c[:, 0], y=c[:, 1], z=c[:, 2], mode="markers",
                marker=dict(size=1.4, color=cmap.get(k, "#888"), opacity=0.5),
                name=f"{results[k]['label']} ({results[k]['n_above_thresh']:,})",
            ))
        fig3d.update_layout(
            title="F3 interior fault voxels (prob>0.5) — global vs per-patch vs AdaBN",
            scene=dict(xaxis_title="Inline", yaxis_title="Crossline",
                       zaxis_title="Time sample", zaxis=dict(autorange="reversed"),
                       aspectmode="data"),
            height=720, margin=dict(l=0, r=0, t=60, b=0),
        )
        p = os.path.join(FIG_DIR, "f3_adabn_fault_cloud_3d.html")
        fig3d.write_html(p)
        print(f"Saved: {p}")
    except Exception as e:
        print(f"3D cloud skipped: {e}")

    # --- regenerate the standard three F3 views for the AdaBN prediction ---
    if "adabn" in results:
        adabn_pred = np.load(os.path.join(ROOT, "outputs", "f3_prediction_adabn.npy"))
        seis_disp_full = (f3_seis - f3_seis.mean()) / (f3_seis.std() + 1e-8)
        for axis, name, idx in [(0, "inline", D // 2), (1, "crossline", H // 2),
                                (2, "timeslice", W // 2)]:
            plot_slice_with_fault_overlay(
                seismic=seis_disp_full, fault_pred=adabn_pred,
                slice_idx=idx, axis=axis,
                title=f"F3 AdaBN — {name}",
                save_path=os.path.join(FIG_DIR, f"f3_adabn_{name}.png"),
            )
            plt.close()
        del adabn_pred
        gc.collect()

    print("\nDONE — comparison complete.")


if __name__ == "__main__":
    main()
