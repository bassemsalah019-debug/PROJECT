"""Reusable Plotly viewers + UI pieces — theme-aware (follow the active light/dark mode)."""

from __future__ import annotations

import numpy as np
import plotly.graph_objects as go
import streamlit as st

from seismicfaultnet.app import theme


def _c() -> dict:
    return theme.colors()


def _tpl() -> str:
    return theme.plotly_template()


def _apply(fig: go.Figure, title: str, height: int, xlab: str = "", ylab: str = "",
           reversed_y: bool = False) -> go.Figure:
    c = _c()
    fig.update_layout(
        title=dict(text=title, font=dict(size=13, color=c["text"], family="Space Grotesk")),
        xaxis_title=xlab, yaxis_title=ylab, template=_tpl(),
        paper_bgcolor=c["bg"], plot_bgcolor=c["panel"], font=dict(color=c["dim"]),
        margin=dict(l=40, r=10, t=34, b=34), height=height,
    )
    if reversed_y:
        fig.update_yaxes(autorange="reversed")
    return fig


# --- UI blocks ---------------------------------------------------------------
def metric_row(items: list[tuple[str, str, str]]) -> None:
    cols = st.columns(len(items))
    for col, (k, v, s) in zip(cols, items):
        col.markdown(theme.card(k, v, s), unsafe_allow_html=True)


def strata() -> None:
    st.markdown(theme.strata(), unsafe_allow_html=True)


def section(title: str, sub: str = "") -> None:
    st.markdown(theme.section_header(title, sub), unsafe_allow_html=True)


def empty_state(msg: str, hint: str = "") -> None:
    extra = f"<div class='s' style='margin-top:6px'>{hint}</div>" if hint else ""
    st.markdown(
        f"<div class='sfn-empty'><div class='k'>NO DATA YET</div>"
        f"<div class='s' style='margin-top:8px'>{msg}</div>{extra}</div>",
        unsafe_allow_html=True,
    )


def error_card(msg: str) -> None:
    st.markdown(
        f"<div class='sfn-card' style='border-color:var(--danger)'>"
        f"<div class='k' style='color:var(--danger)'>SOMETHING WENT WRONG</div>"
        f"<div class='s' style='margin-top:6px'>{msg}</div></div>",
        unsafe_allow_html=True,
    )


def vram_meter(used_mb: int, total_mb: int) -> None:
    frac = (used_mb / total_mb) if total_mb else 0.0
    color = "var(--marine)" if frac < 0.7 else ("var(--amber)" if frac < 0.9 else "var(--fault)")
    st.markdown(
        f"<div class='sfn-card'><div class='k'>VRAM</div>"
        f"<div style='background:var(--edge);border-radius:6px;height:10px;margin:8px 0'>"
        f"<div style='width:{frac*100:.0f}%;background:{color};height:10px;border-radius:6px;"
        f"transition:width var(--dur-2) var(--ease)'></div></div>"
        f"<div class='sfn-mono s'>{used_mb} / {total_mb} MB</div></div>",
        unsafe_allow_html=True,
    )


# --- viewers -----------------------------------------------------------------
def _clip(a: np.ndarray, lo: float, hi: float) -> np.ndarray:
    if hi - lo < 1e-8:
        hi = lo + 1.0
    return np.clip((a - lo) / (hi - lo), 0, 1)


def slice_view(seis2d: np.ndarray, title: str, xlab: str, ylab: str,
               overlay2d: np.ndarray | None = None, overlay_thr: float = 0.5,
               overlay_alpha: float = 0.55, diverging: bool = False,
               p2: float | None = None, p98: float | None = None, height: int = 340) -> go.Figure:
    """2D seismic slice with a proper colormap + optional fault overlay (fault-red)."""
    s = seis2d.T  # time/depth vertical for il/xl panels
    lo = p2 if p2 is not None else np.percentile(s, 2)
    hi = p98 if p98 is not None else np.percentile(s, 98)
    cmap = "RdBu_r" if diverging else "gray"
    fig = go.Figure(go.Heatmap(z=_clip(s, lo, hi), colorscale=cmap, showscale=False, zmin=0, zmax=1))
    if overlay2d is not None:
        mask = (overlay2d.T > overlay_thr).astype(float) * overlay_alpha
        fig.add_trace(go.Heatmap(
            z=mask, showscale=False,
            colorscale=[[0, "rgba(0,0,0,0)"], [1, theme.FAULT_RED]], zmin=0, zmax=1,
        ))
    return _apply(fig, title, height, xlab, ylab, reversed_y=True)


def heatmap_view(map2d: np.ndarray, title: str, cmap: str = "Inferno", height: int = 340) -> go.Figure:
    fig = go.Figure(go.Heatmap(z=map2d.T, colorscale=cmap, colorbar=dict(thickness=10)))
    return _apply(fig, title, height, reversed_y=True)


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
    c = _c()
    fig.update_layout(
        template=_tpl(), paper_bgcolor=c["bg"], height=height,
        scene=dict(xaxis_title="Inline", yaxis_title="Crossline", zaxis_title="Time",
                   zaxis=dict(autorange="reversed"), aspectmode="data"),
        margin=dict(l=0, r=0, t=10, b=0),
    )
    return fig


def surface_3d(surface, color_by: str = "depth", height: int = 560) -> go.Figure:
    """Render a marching-cubes fault surface mesh, colored by depth or confidence."""
    v, f, val = surface.verts, surface.faces, surface.values
    fig = go.Figure(go.Mesh3d(
        x=v[:, 0], y=v[:, 1], z=v[:, 2], i=f[:, 0], j=f[:, 1], k=f[:, 2],
        intensity=val, colorscale="Turbo" if color_by == "depth" else "Viridis",
        opacity=0.9, showscale=True, colorbar=dict(title=color_by, thickness=10),
    ))
    c = _c()
    fig.update_layout(template=_tpl(), paper_bgcolor=c["bg"], height=height,
                      scene=dict(xaxis_title="Inline", yaxis_title="Crossline", zaxis_title="Time",
                                 zaxis=dict(autorange="reversed"), aspectmode="data"),
                      margin=dict(l=0, r=0, t=10, b=0))
    return fig
