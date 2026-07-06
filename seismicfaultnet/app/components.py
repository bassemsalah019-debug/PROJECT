"""Reusable Plotly viewers + UI pieces (design-system aware)."""

from __future__ import annotations

import numpy as np
import plotly.graph_objects as go
import streamlit as st

from seismicfaultnet.app import theme


def metric_row(items: list[tuple[str, str, str]]) -> None:
    cols = st.columns(len(items))
    for col, (k, v, s) in zip(cols, items):
        col.markdown(theme.card(k, v, s), unsafe_allow_html=True)


def strata() -> None:
    st.markdown(theme.strata(), unsafe_allow_html=True)


def empty_state(msg: str) -> None:
    st.markdown(
        f"<div class='sfn-card' style='text-align:center;padding:40px'>"
        f"<div class='k'>NO DATA</div><div class='s' style='margin-top:8px'>{msg}</div></div>",
        unsafe_allow_html=True,
    )


def error_card(msg: str) -> None:
    st.markdown(
        f"<div class='sfn-card' style='border-color:{theme.FAULT_RED}'>"
        f"<div class='k' style='color:{theme.FAULT_RED}'>SOMETHING WENT WRONG</div>"
        f"<div class='s' style='margin-top:6px'>{msg}</div></div>",
        unsafe_allow_html=True,
    )


def vram_meter(used_mb: int, total_mb: int) -> None:
    frac = (used_mb / total_mb) if total_mb else 0.0
    color = theme.MARINE if frac < 0.7 else (theme.AMBER if frac < 0.9 else theme.FAULT_RED)
    st.markdown(
        f"<div class='sfn-card'><div class='k'>VRAM</div>"
        f"<div style='background:{theme.PANEL_EDGE};border-radius:6px;height:10px;margin:8px 0'>"
        f"<div style='width:{frac*100:.0f}%;background:{color};height:10px;border-radius:6px'></div></div>"
        f"<div class='sfn-mono s'>{used_mb} / {total_mb} MB</div></div>",
        unsafe_allow_html=True,
    )


def _clip(a: np.ndarray, lo: float, hi: float) -> np.ndarray:
    if hi - lo < 1e-8:
        hi = lo + 1.0
    return np.clip((a - lo) / (hi - lo), 0, 1)


def slice_view(seis2d: np.ndarray, title: str, xlab: str, ylab: str,
               overlay2d: np.ndarray | None = None, overlay_thr: float = 0.5,
               overlay_alpha: float = 0.55, diverging: bool = False,
               p2: float | None = None, p98: float | None = None, height: int = 340) -> go.Figure:
    """2D seismic slice with proper colormap + optional fault overlay (red)."""
    s = seis2d.T  # show time/depth vertical for il/xl panels
    lo = p2 if p2 is not None else np.percentile(s, 2)
    hi = p98 if p98 is not None else np.percentile(s, 98)
    cmap = "RdBu_r" if diverging else "gray"
    fig = go.Figure(go.Heatmap(z=_clip(s, lo, hi), colorscale=cmap, showscale=False, zmin=0, zmax=1))
    if overlay2d is not None:
        ov = overlay2d.T
        mask = (ov > overlay_thr).astype(float) * overlay_alpha
        fig.add_trace(go.Heatmap(
            z=mask, showscale=False, opacity=1.0,
            colorscale=[[0, "rgba(0,0,0,0)"], [1, theme.FAULT_RED]], zmin=0, zmax=1,
        ))
    fig.update_layout(
        title=dict(text=title, font=dict(size=13, color=theme.TEXT_PRIMARY)),
        xaxis_title=xlab, yaxis_title=ylab, template="plotly_dark",
        paper_bgcolor=theme.BG_DEEP, plot_bgcolor=theme.PANEL,
        margin=dict(l=40, r=10, t=34, b=34), height=height,
        yaxis=dict(autorange="reversed"),
    )
    return fig


def heatmap_view(map2d: np.ndarray, title: str, cmap: str = "Inferno", height: int = 340) -> go.Figure:
    fig = go.Figure(go.Heatmap(z=map2d.T, colorscale=cmap, colorbar=dict(thickness=10)))
    fig.update_layout(title=dict(text=title, font=dict(size=13)), template="plotly_dark",
                      paper_bgcolor=theme.BG_DEEP, plot_bgcolor=theme.PANEL,
                      margin=dict(l=40, r=10, t=34, b=30), height=height,
                      yaxis=dict(autorange="reversed"))
    return fig


def cube_3d(prob: np.ndarray, threshold: float, gt: np.ndarray | None = None, height: int = 560) -> go.Figure:
    """Interactive 3D fault iso-surface via Plotly (decimated input expected)."""
    ds = max(1, int(np.ceil(max(prob.shape) / 72)))
    p = prob[::ds, ::ds, ::ds]
    ii, jj, kk = np.meshgrid(np.arange(p.shape[0]) * ds, np.arange(p.shape[1]) * ds,
                             np.arange(p.shape[2]) * ds, indexing="ij")
    fig = go.Figure(go.Isosurface(
        x=ii.ravel(), y=jj.ravel(), z=kk.ravel(), value=p.ravel(),
        isomin=float(threshold), isomax=1.0, surface_count=1, opacity=0.6, showscale=False,
        colorscale=[[0, theme.FAULT_RED], [1, theme.FAULT_RED]],
        caps=dict(x_show=False, y_show=False, z_show=False),
    ))
    fig.update_layout(
        template="plotly_dark", paper_bgcolor=theme.BG_DEEP, height=height,
        scene=dict(xaxis_title="Inline", yaxis_title="Crossline", zaxis_title="Time",
                   zaxis=dict(autorange="reversed"), aspectmode="data"),
        margin=dict(l=0, r=0, t=10, b=0),
    )
    return fig


def surface_3d(surface, color_by: str = "depth", height: int = 560) -> go.Figure:
    """Render a marching-cubes fault surface mesh, colored by depth or confidence."""
    v, f, val = surface.verts, surface.faces, surface.values
    fig = go.Figure(go.Mesh3d(
        x=v[:, 0], y=v[:, 1], z=v[:, 2],
        i=f[:, 0], j=f[:, 1], k=f[:, 2],
        intensity=val, colorscale="Turbo" if color_by == "depth" else "Viridis",
        opacity=0.9, showscale=True, colorbar=dict(title=color_by, thickness=10),
    ))
    fig.update_layout(template="plotly_dark", paper_bgcolor=theme.BG_DEEP, height=height,
                      scene=dict(xaxis_title="Inline", yaxis_title="Crossline", zaxis_title="Time",
                                 zaxis=dict(autorange="reversed"), aspectmode="data"),
                      margin=dict(l=0, r=0, t=10, b=0))
    return fig
