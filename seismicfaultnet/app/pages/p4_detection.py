"""🎯 Fault Detection — ROI, run inference (VRAM-safe), overlay, cache."""

from __future__ import annotations

import time

import numpy as np
import streamlit as st

from seismicfaultnet.app.components import metric_row, slice_view, strata, empty_state
from seismicfaultnet.app.state import get_model_and_device, gpu_info, save_run_cache
from seismicfaultnet.core import cache as cache_mod
from seismicfaultnet.core import volume_io
from seismicfaultnet.core.inference import run_inference


def render(cfg, state) -> None:
    vol = state["volume"]
    if vol is None:
        empty_state("Load a volume in **Data Explorer** first.")
        return
    D, H, W = vol.shape

    st.markdown("### Region of interest")
    full = st.checkbox("Use full loaded volume", value=True)
    if full:
        roi = vol
        region = (0, D, 0, H, 0, W)
    else:
        c = st.columns(3)
        il = c[0].slider("Inline range", 0, D, (0, min(D, 128)))
        xl = c[1].slider("Crossline range", 0, H, (0, min(H, 128)))
        tt = c[2].slider("Time range", 0, W, (0, min(W, 128)))
        roi = volume_io.extract_subvolume(vol, il, xl, tt)
        region = (il[0], il[1], xl[0], xl[1], tt[0], tt[1])
        st.caption(f"ROI shape {roi.shape}")

    params = dict(patch=cfg.inference.patch_size, overlap=cfg.inference.overlap,
                  blend=cfg.inference.blend, amp=cfg.inference.use_amp)
    key = cache_mod.make_key(state.get("volume_label", "vol"), region, params)

    cA, cB = st.columns([1, 1])
    run = cA.button("▶ Run fault detection", type="primary")
    cached = cache_mod.load(cfg.cache_path, key)
    load_cached = cB.button("⟳ Load cached run", disabled=cached is None)

    if load_cached and cached:
        arrays, meta = cached
        state["prob"] = arrays["prob"]
        st.success("Loaded cached result.")

    if run:
        model, device = get_model_and_device()
        prog = st.progress(0.0, text="Extracting patches…")
        t0 = time.time()

        def cb(done, total):
            prog.progress(min(done / max(total, 1), 1.0), text=f"Inference · patch {done}/{total}")

        res = run_inference(
            model, roi, device,
            patch_size=cfg.inference.patch_size, overlap=cfg.inference.overlap,
            batch_size=cfg.inference.batch_size, blend=cfg.inference.blend,
            use_amp=cfg.inference.use_amp, oom_ladder=cfg.inference.oom_ladder, progress_cb=cb,
        )
        prog.progress(1.0, text="Done")
        state["prob"] = res.prob
        state["last_infer"] = dict(runtime=res.runtime_s, patches=res.n_patches, device=res.device,
                                   vram=res.vram_peak_mb, rung=res.oom_rung, notes=res.notes)
        # cache
        save_run_cache(cfg, key, {"prob": res.prob.astype(np.float16)},
                       {"label": state.get("volume_label"), "region": region,
                        "shape": list(res.prob.shape), "runtime_s": res.runtime_s,
                        "device": res.device, "vram_peak_mb": res.vram_peak_mb, "rung": res.oom_rung})
        for note in res.notes:
            st.warning(note)
        st.success(f"Inference complete in {res.runtime_s}s on {res.device} "
                   f"(patch rung {res.oom_rung}).")

    prob = state["prob"]
    if prob is None:
        strata()
        st.info("Press **Run fault detection**. Results cache automatically for instant reload.")
        return

    strata()
    li = state.get("last_infer", {})
    gi = gpu_info()
    metric_row([
        ("Runtime", f"{li.get('runtime','—')} s", f"{li.get('patches','—')} patches"),
        ("Device / rung", f"{li.get('device','—')}", f"{li.get('rung','—')}"),
        ("VRAM peak", f"{li.get('vram','—')} MB", f"of {gi['total_mb'] or '—'} MB"),
        ("Max prob", f"{prob.max():.3f}", f"mean {prob.mean():.4f}"),
    ])
    strata()

    st.markdown("#### Fault overlay")
    c = st.columns([1, 1, 1])
    thr = c[0].slider("Probability threshold", 0.05, 0.95, float(cfg.postprocess.threshold), 0.05)
    alpha = c[1].slider("Overlay opacity", 0.1, 1.0, 0.55, 0.05)
    axis = c[2].selectbox("View", ["Inline", "Crossline", "Timeslice"])
    ax = {"Inline": 0, "Crossline": 1, "Timeslice": 2}[axis]
    idx = st.slider(f"{axis} index", 0, prob.shape[ax] - 1, prob.shape[ax] // 2)

    seis = volume_io.znorm(roi)
    take = lambda a: np.take(a, idx, axis=ax)  # noqa: E731
    xl_lab = ("Crossline", "Time") if ax == 0 else (("Inline", "Time") if ax == 1 else ("Inline", "Crossline"))
    st.plotly_chart(
        slice_view(take(seis), f"{axis} {idx} · faults ≥ {thr:.2f} (red)", xl_lab[0], xl_lab[1],
                   overlay2d=take(prob), overlay_thr=thr, overlay_alpha=alpha, height=460),
        use_container_width=True,
    )
    state["_active_threshold"] = thr
    st.caption("Threshold 0.25 is recommended for real (out-of-distribution) surveys; 0.5 for synthetic.")
