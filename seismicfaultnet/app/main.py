"""SeismicFaultNet — Subsurface Command dashboard (Streamlit entry point).

Run:  streamlit run seismicfaultnet/app/main.py
"""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import streamlit as st

_PKG = Path(__file__).resolve().parents[1]
for p in (str(_PKG.parent), str(_PKG.parent.parent)):
    if p not in sys.path:
        sys.path.insert(0, p)

from seismicfaultnet.app import theme
from seismicfaultnet.app.state import get_config, gpu_info, ss
from seismicfaultnet.app.pages import (
    p1_overview, p2_data_explorer, p3_preprocessing, p4_detection,
    p5_uncertainty_xai, p6_viewer_3d, p7_report, p8_settings,
)

st.set_page_config(page_title="SeismicFaultNet — Subsurface Command",
                   page_icon="🌋", layout="wide", initial_sidebar_state="expanded")

# Theme is chosen in the sidebar (below); read it first so the whole page follows.
mode = st.session_state.setdefault("ui_theme", "dark")
st.markdown(theme.build_css(mode), unsafe_allow_html=True)

cfg = get_config()
state = ss()

PAGES = {
    "🏠  Mission Overview": p1_overview,
    "🧊  Data Explorer": p2_data_explorer,
    "⚗️  Preprocessing Lab": p3_preprocessing,
    "🎯  Fault Detection": p4_detection,
    "🔍  Uncertainty & XAI": p5_uncertainty_xai,
    "🌐  3D Fault Viewer": p6_viewer_3d,
    "📄  AI Report (EN/AR)": p7_report,
    "⚙️  Export & Settings": p8_settings,
}

with st.sidebar:
    st.markdown(
        f"<div style='display:flex;align-items:center;gap:10px;margin-bottom:6px'>"
        f"<div style='width:34px;height:34px;border-radius:8px;background:rgba(245,166,35,0.15);"
        f"border:1px solid rgba(245,166,35,0.4);display:grid;place-items:center;"
        f"font-family:Space Grotesk;font-weight:700;color:{theme.AMBER}'>S</div>"
        f"<div><div class='sfn-title'>SeismicFaultNet</div>"
        f"<div class='sfn-sub'>Subsurface Command</div></div></div>",
        unsafe_allow_html=True,
    )
    st.markdown(theme.strata(), unsafe_allow_html=True)
    choice = st.radio("Navigate", list(PAGES.keys()), label_visibility="collapsed")
    st.markdown(theme.strata(), unsafe_allow_html=True)

    # Theme toggle (Dark primary / Light "paper log")
    st.markdown("<div class='sfn-sub'>Appearance</div>", unsafe_allow_html=True)
    st.radio("Theme", ["dark", "light"], key="ui_theme", horizontal=True,
             format_func=str.capitalize, label_visibility="collapsed")

    st.markdown(theme.strata(), unsafe_allow_html=True)
    gi = gpu_info()
    badge = "sfn-badge-ok" if gi["ok"] else "sfn-badge-warn"
    st.markdown(
        f"<div class='sfn-sub'>Hardware</div>"
        f"<div class='sfn-mono' style='font-size:12px'><span class='sfn-dot' "
        f"style='background:{'var(--success)' if gi['ok'] else 'var(--warning)'}'></span> {gi['name']}"
        + (f"<br>{gi['total_mb']} MB VRAM" if gi['ok'] else "") + "</div>",
        unsafe_allow_html=True,
    )

# --- persistent wiggle-trace header (real trace from the loaded volume) -------
trace = np.zeros(600)
if state["volume"] is not None:
    v = state["volume"]
    trace = v[v.shape[0] // 2, v.shape[1] // 2, :]
subtitle = state["volume_label"] or "no volume loaded — start in Data Explorer"
st.markdown(theme.header_html(choice.strip(), subtitle, trace), unsafe_allow_html=True)

# --- dispatch ----------------------------------------------------------------
try:
    PAGES[choice].render(cfg, state)
except Exception as exc:  # never show a raw traceback to the presenter
    from seismicfaultnet.app.components import error_card
    import logging
    logging.exception("page error")
    error_card(f"{type(exc).__name__}: {exc}")
    with st.expander("Technical detail (for developers)"):
        st.exception(exc)
