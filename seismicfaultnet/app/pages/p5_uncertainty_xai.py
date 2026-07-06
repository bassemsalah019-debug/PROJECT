"""🔍 Uncertainty & XAI Studio — TTA mean/std/entropy + Grad-CAM/saliency/occlusion."""

from __future__ import annotations

import numpy as np
import streamlit as st

from seismicfaultnet.app.components import heatmap_view, slice_view, strata, empty_state
from seismicfaultnet.app.state import get_model_and_device
from seismicfaultnet.core import volume_io
from seismicfaultnet.core.uncertainty import run_tta


def _center_patch(vol: np.ndarray, ps: int = 128) -> tuple[np.ndarray, tuple]:
    sl = []
    for s in vol.shape:
        start = max(0, (s - ps) // 2)
        sl.append(slice(start, start + min(ps, s)))
    patch = vol[sl[0], sl[1], sl[2]]
    pad = [(0, max(0, ps - patch.shape[i])) for i in range(3)]
    if any(p[1] for p in pad):
        patch = np.pad(patch, pad, mode="constant")
    return patch.astype(np.float32), tuple(sl)


def render(cfg, state) -> None:
    vol = state["volume"]
    if vol is None:
        empty_state("Load a volume in **Data Explorer** first.")
        return

    tab_u, tab_x = st.tabs(["Uncertainty (TTA)", "Explainability (XAI)"])

    # ---------------- Uncertainty ----------------
    with tab_u:
        st.markdown("Uncertainty via **Test-Time Augmentation** — the model has no dropout, so this "
                    "is the honest substitute for MC-Dropout.")
        passes = st.slider("TTA passes", 2, 16, cfg.uncertainty.tta_passes)
        if st.button("Estimate uncertainty", type="primary"):
            model, device = get_model_and_device()
            prog = st.progress(0.0, text="TTA…")
            res = run_tta(model, vol, device, patch_size=cfg.inference.patch_size,
                          overlap=cfg.inference.overlap, batch_size=cfg.inference.batch_size,
                          use_amp=cfg.inference.use_amp, oom_ladder=cfg.inference.oom_ladder,
                          passes=passes, ops=cfg.uncertainty.tta_ops,
                          noise_sigma=cfg.uncertainty.noise_sigma,
                          progress_cb=lambda d, t: prog.progress(d / t, text=f"TTA pass {d}/{t}"))
            state["uncertainty"] = {"mean": res.mean, "std": res.std, "entropy": res.entropy}
            state["prob"] = res.mean
            prog.progress(1.0, text="Done")
            st.success(f"TTA over {res.n_passes} passes complete.")

        unc = state["uncertainty"]
        if unc is None:
            st.info("Run TTA to see mean / std / entropy maps.")
        else:
            ax = 0
            idx = st.slider("Inline", 0, unc["mean"].shape[0] - 1, unc["mean"].shape[0] // 2)
            thr = st.slider("Confidence filter — hide faults with std >", 0.0, 0.5, 0.5, 0.02)
            m = unc["mean"][idx]
            s = unc["std"][idx]
            e = unc["entropy"][idx]
            m_filt = np.where(s <= thr, m, 0.0)
            c = st.columns(3)
            c[0].plotly_chart(heatmap_view(m_filt, "Mean fault prob (filtered)", "Hot"), use_container_width=True)
            c[1].plotly_chart(heatmap_view(s, "Std (dispersion)", "Cividis"), use_container_width=True)
            c[2].plotly_chart(heatmap_view(e, "Predictive entropy", "Magma"), use_container_width=True)
            st.markdown(
                "<div class='sfn-card'><div class='k'>How to read this</div>"
                "<div class='s' style='margin-top:6px'>Left: fault probability, keeping only confident voxels. "
                "Middle/right: where the model disagrees with itself under augmentation — bright = uncertain, "
                "review before trusting.</div></div>", unsafe_allow_html=True)

    # ---------------- XAI ----------------
    with tab_x:
        st.markdown("**Where the model looked** — Grad-CAM (attention substitute), gradient saliency, "
                    "and optional occlusion, on a centered 128³ patch.")
        patch, _ = _center_patch(vol, cfg.model.patch_size)
        method = st.selectbox("Method", ["Grad-CAM", "Gradient saliency"]
                              + (["Occlusion"] if cfg.xai.occlusion_enabled else []))
        idx = st.slider("Inline (within patch)", 0, patch.shape[0] - 1, patch.shape[0] // 2)
        if st.button("Compute XAI", type="primary"):
            from seismicfaultnet.core import xai
            model, device = get_model_and_device()
            with st.spinner("Computing…"):
                if method == "Grad-CAM":
                    r = xai.gradcam(model, patch, device, axis=0, index=idx, layer_name=cfg.xai.gradcam_layer)
                elif method == "Gradient saliency":
                    r = xai.saliency(model, patch, device, axis=0, index=idx)
                else:
                    r = xai.occlusion(model, patch, device, axis=0, index=idx,
                                      occ=cfg.xai.occlusion_patch, stride=cfg.xai.occlusion_stride)
            state["_xai"] = {"map": r.heatmap, "method": r.method, "expl": r.explanation, "idx": idx}

        xr = state.get("_xai")
        if xr:
            c1, c2 = st.columns(2)
            seis = volume_io.znorm(patch)[xr["idx"]]
            c1.plotly_chart(slice_view(seis, f"Seismic · Inline {xr['idx']}", "Crossline", "Time"),
                            use_container_width=True)
            c2.plotly_chart(heatmap_view(xr["map"], f"{xr['method']} — where the model looked", "Inferno"),
                            use_container_width=True)
            st.markdown(f"<div class='sfn-card'><div class='k'>{xr['method']}</div>"
                        f"<div class='s' style='margin-top:6px'>{xr['expl']}</div></div>",
                        unsafe_allow_html=True)
