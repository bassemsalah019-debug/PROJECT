"""🌐 3D Fault Viewer — marching-cubes surfaces colored by depth / confidence."""

from __future__ import annotations

import numpy as np
import streamlit as st

from seismicfaultnet.app.components import cube_3d, surface_3d, strata, empty_state
from seismicfaultnet.core import postprocess as pp


def render(cfg, state) -> None:
    prob = state["prob"]
    if prob is None:
        empty_state("Run **Fault Detection** (or **Uncertainty**) first to produce a fault volume.")
        return

    c = st.columns([1, 1, 1])
    thr = c[0].slider("Threshold", 0.05, 0.95, float(state.get("_active_threshold", cfg.postprocess.threshold)), 0.05)
    color_by = c[1].selectbox("Color surfaces by", ["depth", "confidence"])
    min_v = c[2].number_input("Min component voxels", 0, 5000, cfg.postprocess.min_component_voxels, 10)

    render_mode = st.radio("Render", ["Iso-surface cloud (fast)", "Marching-cubes mesh (surfaces)"],
                           horizontal=True)

    if render_mode.startswith("Iso"):
        st.plotly_chart(cube_3d(prob, thr, height=600), use_container_width=True)
    else:
        with st.spinner("Extracting fault surfaces (marching cubes)…"):
            post = pp.postprocess(prob, thr, min_voxels=int(min_v),
                                  morph_iters=cfg.postprocess.morphology_iterations)
            surf = pp.fault_surface(post.mask, level=cfg.postprocess.marching_cubes_level,
                                    decimate=cfg.postprocess.mesh_decimate, color_by=color_by, prob=prob)
            state["post"] = post
        if surf is None:
            st.warning("No fault surface at this threshold — lower it or reduce the min component size.")
        else:
            st.plotly_chart(surface_3d(surf, color_by=color_by, height=600), use_container_width=True)
            st.caption(f"{post.stats['component_count']} fault bodies · "
                       f"largest {post.stats['largest_component_voxels']:,} voxels · "
                       f"{len(surf.faces):,} mesh faces (decimated).")

    st.info("Tip: use the camera icon in the Plotly toolbar to export a PNG snapshot for slides. "
            "Drag to rotate, scroll to zoom.")
