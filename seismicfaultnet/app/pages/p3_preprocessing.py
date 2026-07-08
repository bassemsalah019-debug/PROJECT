"""⚗️ Preprocessing Lab — original vs preprocessed cube, step by step, with the WHY."""

from __future__ import annotations

import numpy as np
import plotly.graph_objects as go
import streamlit as st

from seismicfaultnet.app import theme
from seismicfaultnet.app.components import slice_view, strata, empty_state
from seismicfaultnet.core import volume_io


def _hist(a: np.ndarray, name: str, color: str) -> go.Bar:
    s = a.reshape(-1)
    if s.size > 200000:
        s = np.random.default_rng(0).choice(s, 200000, replace=False)
    counts, edges = np.histogram(s, bins=60)
    return go.Bar(x=0.5 * (edges[:-1] + edges[1:]), y=counts, name=name, marker_color=color, opacity=0.7)


def render(cfg, state) -> None:
    vol = state["volume"]
    if vol is None:
        empty_state("Load a volume in **Data Explorer** first.")
        return

    st.markdown("### Preprocessing pipeline — why each step helps fault detection")
    D, H, W = vol.shape
    il = st.slider("Inline (linked)", 0, D - 1, D // 2)

    # Steps found/used in this project's pipeline: percentile clip -> z-score normalize.
    p2, p98 = np.percentile(vol, [2, 98])
    clipped = np.clip(vol, p2, p98)
    normalized = volume_io.znorm(clipped)

    steps = [
        ("Original amplitude", vol, "Raw seismic — a few extreme spikes dominate the dynamic range."),
        ("Percentile clip (2–98%)", clipped,
         "Clipping tames outliers so faint fault discontinuities aren't washed out by bright reflectors."),
        ("Z-score normalize", normalized,
         "Zero-mean/unit-std matches the distribution the model trained on — essential for transfer."),
    ]

    for name, arr, why in steps:
        st.markdown(f"**{name}**")
        c1, c2 = st.columns([2, 1])
        stt = volume_io.compute_stats(arr)
        c1.plotly_chart(slice_view(arr[il], f"{name} · Inline {il}", "Crossline", "Time",
                                   p2=stt.p2, p98=stt.p98, height=300), use_container_width=True)
        fig = go.Figure(_hist(arr, name, theme.MARINE))
        pc = theme.colors()
        fig.update_layout(template=theme.plotly_template(), paper_bgcolor=pc["bg"], plot_bgcolor=pc["panel"],
                          font=dict(color=pc["dim"]),
                          height=300, margin=dict(l=30, r=10, t=30, b=30), title="Amplitude histogram")
        c2.plotly_chart(fig, use_container_width=True)
        st.caption(f"💡 {why}")
        strata()

    st.success("The model always receives the **z-scored** cube (per-patch at inference). "
               "You can compare any step against the original above.")
