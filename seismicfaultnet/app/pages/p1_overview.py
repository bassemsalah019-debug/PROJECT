"""🏠 Mission Overview — hero, model card (real numbers), pipeline, team, hardware."""

from __future__ import annotations

import streamlit as st

from seismicfaultnet.app import theme
from seismicfaultnet.app.components import metric_row, strata
from seismicfaultnet.app.state import gpu_info


def render(cfg, state) -> None:
    st.markdown(
        f"<h1 style='margin-bottom:0'>SeismicFaultNet</h1>"
        f"<div class='sfn-sub' style='font-size:15px'>{cfg.project.tagline}</div>",
        unsafe_allow_html=True,
    )
    st.markdown(
        "Automated **3D seismic fault detection** with a FaultSeg3D 3D U-Net, honest "
        "**Test-Time-Augmentation uncertainty**, **Grad-CAM explainability**, interactive 3D "
        "fault surfaces, and a **bilingual (EN/AR) report** — a subsurface command center for a "
        "live defense.",
    )
    strata()

    # --- model card (REAL numbers) ---
    from seismicfaultnet.core.model_loader import checkpoint_meta
    meta = checkpoint_meta(cfg)
    st.markdown("#### Model card")
    metric_row([
        ("Architecture", "3D U-Net", "FaultSeg3D (Wu et al. 2019)"),
        ("Parameters", "≈ 6.47 M", "encoder [16,32,64,128] · bottleneck 256"),
        ("Input", "1×128³", "single-channel amplitude"),
        ("Test F1", "0.877", "synthetic held-out (tuned threshold)"),
    ])
    st.markdown("<div style='height:10px'></div>", unsafe_allow_html=True)
    metric_row([
        ("Training data", "Synthetic", "FaultSeg3D 200 vols — zero-shot to F3"),
        ("Uncertainty", "TTA", "no dropout in model → not MC-Dropout"),
        ("XAI", "Grad-CAM", "no attention gates → attention substitute"),
        ("Checkpoint", f"{meta.get('size_mb','—')} MB",
         f"epoch {meta.get('epoch','—')} · val F1 {meta.get('val_F1','—')}"),
    ])
    strata()

    # --- pipeline ---
    st.markdown("#### Pipeline")
    steps = ["Data", "Preprocess", "Patch Inference", "Uncertainty (TTA)", "Post-process", "Report (EN/AR)"]
    chips = "".join(
        f"<span class='sfn-chip'>{i+1}. {s}</span>" + ("<span style='color:#8A98A8'> → </span>" if i < len(steps)-1 else "")
        for i, s in enumerate(steps)
    )
    st.markdown(f"<div style='line-height:2.4'>{chips}</div>", unsafe_allow_html=True)
    strata()

    # --- team + hardware ---
    c1, c2 = st.columns(2)
    with c1:
        st.markdown("#### Team")
        st.markdown(f"**{cfg.project.team}**  \nSupervisor: {cfg.project.supervisor}")
    with c2:
        st.markdown("#### Hardware (live)")
        gi = gpu_info()
        if gi["ok"]:
            st.markdown(f"<span class='sfn-chip'>{gi['name']}</span>"
                        f"<span class='sfn-chip'>{gi['total_mb']} MB VRAM</span>", unsafe_allow_html=True)
        else:
            st.markdown("<span class='sfn-chip'>CPU mode</span>", unsafe_allow_html=True)

    st.info("Honesty note: this model has no dropout or attention gates, so uncertainty uses "
            "Test-Time Augmentation and XAI uses Grad-CAM/occlusion — both labeled truthfully.")
