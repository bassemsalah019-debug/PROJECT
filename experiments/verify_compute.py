"""
verify_compute.py — evidence-based generalization audit (compute stage).

Runs the PROMOTED epoch-207 model on F3 and Penobscot, then recomputes EVERYTHING from the
raw arrays (no reports): volume shapes (Part 1), connected-component statistics with
26-neighbour 3D connectivity at threshold 0.25 (Part 2), and largest-component spans
(Part 4). Saves:
  outputs/verification/volume_shapes.json
  outputs/verification/coherence_metrics.json
  outputs/verification/component_spans.json
  outputs/verification/{f3,penobscot}_pred_prob.npy   (float16 prediction volumes)
  outputs/verification/{f3,penobscot}_figdata.npz      (top-component coords for figures)
No retraining — forward-pass inference only.
"""
import os, sys, json, gc
import numpy as np, torch, h5py
from scipy import ndimage

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, ROOT)
from src.model import UNet3D
from src.preprocessing import load_seismic, predict_faults

DEV = torch.device("cuda" if torch.cuda.is_available() else "cpu")
VER = os.path.join(ROOT, "outputs", "verification"); os.makedirs(VER, exist_ok=True)
THR = 0.25                      # operating threshold for real data
M = 32                          # time-axis boundary trim (half patch overlap zone)
STRUCT = np.ones((3, 3, 3), bool)   # 26-neighbour 3D connectivity
MINCOMP = 50                    # 'coherent' = voxels in components >= this size
FOOTPRINT_ERODE = 24            # exclude survey-edge artifacts (irregular polygon)
MAX_FIG_PTS = 90000             # subsample cap for saved figure coords

ck = torch.load(os.path.join(ROOT, "outputs", "checkpoints", "best_model.pth"),
                map_location=DEV, weights_only=False)
print(f"CHECKPOINT: epoch={ck.get('epoch')} (0-idx) -> 'epoch 207' | val_F1={float(ck['val_F1']):.4f}")
model = UNet3D(1, 1, [16, 32, 64, 128], 256).to(DEV)
model.load_state_dict(ck["model_state_dict"]); model.eval()


def load_penobscot(h5_path):
    with h5py.File(h5_path, "r") as f:
        arr = np.asarray(f["features"][:]).astype(np.float32)
    arr = np.squeeze(arr)
    if arr.ndim == 3:
        ax_time = int(np.argmax(arr.shape[1:])) + 1
        if ax_time != 2:
            arr = np.swapaxes(arr, ax_time, 2)
    return np.ascontiguousarray(arr, dtype=np.float32)


def analyze(name, seis_path, seis, prob, save_pred):
    D, H, W = prob.shape
    # ---- analysis region: real survey footprint, eroded, with time-boundary trim ----
    valid2d = seis.std(axis=2) > 1e-4
    deep = (ndimage.distance_transform_edt(valid2d) > FOOTPRINT_ERODE) if (~valid2d).any() \
        else np.ones_like(valid2d, bool)
    region_voxels = int(deep.sum()) * (W - 2 * M)

    mask = prob > THR
    mask[:, :, :M] = False; mask[:, :, -M:] = False
    mask &= deep[:, :, None]
    total = int(mask.sum())

    # ---- 26-connectivity connected components ----
    lbl, ncc = ndimage.label(mask, structure=STRUCT)
    sizes = np.bincount(lbl.ravel()); sizes[0] = 0
    order = np.argsort(sizes)[::-1]
    top_ids = [int(i) for i in order if sizes[i] > 0][:10]
    top_sizes = [int(sizes[i]) for i in top_ids]
    largest_id, largest = top_ids[0], int(sizes[top_ids[0]])
    coherent = float(sizes[sizes >= MINCOMP].sum() / max(sizes.sum(), 1))

    # ---- spans of the largest component ----
    coords_l = np.argwhere(lbl == largest_id)
    il0, xl0, t0 = coords_l.min(0); il1, xl1, t1 = coords_l.max(0)
    spans = dict(
        largest_component_size=largest,
        inline_range=[int(il0), int(il1)], inline_span=int(il1 - il0 + 1),
        crossline_range=[int(xl0), int(xl1)], crossline_span=int(xl1 - xl0 + 1),
        depth_range=[int(t0), int(t1)], depth_span=int(t1 - t0 + 1),
        survey_inline=D, survey_crossline=H, survey_time=W,
        inline_coverage_pct=round(100 * (il1 - il0 + 1) / D, 1),
        crossline_coverage_pct=round(100 * (xl1 - xl0 + 1) / H, 1),
        depth_coverage_pct=round(100 * (t1 - t0 + 1) / W, 1),
    )

    # ---- collect top-component coords for figures (subsampled) ----
    rng = np.random.default_rng(0)
    pts, ranks = [], []
    for r, cid in enumerate(top_ids):
        c = coords_l if cid == largest_id else np.argwhere(lbl == cid)
        cap = max(2000, int(MAX_FIG_PTS / max(len(top_ids), 1)))
        if len(c) > cap:
            c = c[rng.choice(len(c), cap, replace=False)]
        pts.append(c.astype(np.int32)); ranks.append(np.full(len(c), r, np.int8))
    fig_coords = np.concatenate(pts); fig_ranks = np.concatenate(ranks)
    all_sizes = sizes[sizes > 0].astype(np.int64)

    # representative context slices through the largest component centroid
    cz = int(round(coords_l[:, 2].mean())); ci = int(round(coords_l[:, 0].mean()))
    np.savez_compressed(
        os.path.join(VER, f"{name.lower()}_figdata.npz"),
        coords=fig_coords, ranks=fig_ranks, top_sizes=np.array(top_sizes),
        all_sizes=all_sizes, shape=np.array([D, H, W]),
        timeslice=seis[:, :, cz].astype(np.float32), timeslice_idx=cz,
        inline_seis=seis[ci].astype(np.float32), inline_idx=ci,
        inline_prob=prob[ci].astype(np.float32),
    )

    if save_pred:
        np.save(os.path.join(VER, f"{name.lower()}_pred_prob.npy"), prob.astype(np.float16))

    shape_rec = dict(
        survey=name, seismic_path=os.path.relpath(seis_path, ROOT),
        input_volume_shape=[D, H, W], prediction_volume_shape=[D, H, W],
        n_voxels=int(np.prod([D, H, W])),
        prediction_memory_MB_float32=round(np.prod([D, H, W]) * 4 / 1e6, 1),
        seismic_memory_MB_float32=round(seis.size * 4 / 1e6, 1),
        saved_prediction=f"outputs/verification/{name.lower()}_pred_prob.npy (float16)",
    )
    coh_rec = dict(
        survey=name, threshold=THR, connectivity="26-neighbour (3x3x3)",
        analysis_region="survey footprint eroded >%d px + time trim %d (excludes padding/edge artifacts)" % (FOOTPRINT_ERODE, M),
        analyzed_region_voxels=region_voxels,
        total_fault_voxels=total,
        fault_fraction_pct=round(100 * total / max(region_voxels, 1), 4),
        n_components=int(ncc),
        largest_component=largest,
        top10_components=top_sizes,
        coherent_fraction=round(coherent, 4),
        coherent_definition=f"fraction of fault voxels in components >= {MINCOMP} voxels",
    )
    print(f"\n[{name}] shape {D}x{H}x{W} | fault voxels {total:,} ({coh_rec['fault_fraction_pct']}%) "
          f"| comps {ncc:,} | largest {largest:,} | coherent {coherent:.4f}")
    print(f"   largest spans: IL {spans['inline_range']} XL {spans['crossline_range']} T {spans['depth_range']}")
    del lbl, mask, sizes; gc.collect()
    return shape_rec, coh_rec, spans


SURVEYS = [
    ("F3", os.path.join(ROOT, "data", "f3", "f3.segy"), "segy"),
    ("Penobscot", os.path.join(ROOT, "data", "penobscot", "dataset.h5"), "h5"),
]
shapes, cohs, spans_all = [], [], {}
for name, path, kind in SURVEYS:
    print(f"\n=== {name}: loading + inference ===")
    seis = load_penobscot(path) if kind == "h5" else load_seismic(path).astype(np.float32)
    prob, info = predict_faults(model, seis, DEV, blend="gaussian", use_amp=True)
    print(f"   inference {info['runtime_s']}s, {info['n_patches']} patches, peak {info.get('peak_gpu_mb')} MB")
    s, c, sp = analyze(name, path, seis, prob, save_pred=True)
    shapes.append(s); cohs.append(c); spans_all[name] = sp
    del seis, prob; gc.collect(); torch.cuda.empty_cache() if DEV.type == "cuda" else None

json.dump(shapes, open(os.path.join(VER, "volume_shapes.json"), "w"), indent=2)
json.dump(cohs, open(os.path.join(VER, "coherence_metrics.json"), "w"), indent=2)
json.dump(spans_all, open(os.path.join(VER, "component_spans.json"), "w"), indent=2)
print("\nSaved volume_shapes.json, coherence_metrics.json, component_spans.json + figdata npz + predictions")
