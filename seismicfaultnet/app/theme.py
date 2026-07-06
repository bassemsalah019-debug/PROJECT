"""SUBSURFACE COMMAND design system — custom CSS + signature wiggle header.

Injected once per session so the app never looks like default Streamlit.
"""

from __future__ import annotations

import numpy as np

# --- tokens (mirrored in CSS below) ------------------------------------------
BG_DEEP = "#0A0E14"
PANEL = "#10161F"
PANEL_EDGE = "#1C2733"
AMBER = "#F5A623"
FAULT_RED = "#E4572E"
MARINE = "#2E86AB"
TEXT_PRIMARY = "#E8EDF2"
TEXT_DIM = "#8A98A8"

CSS = f"""
<style>
@import url('https://fonts.googleapis.com/css2?family=Space+Grotesk:wght@500;700&family=Inter:wght@400;500;600&family=JetBrains+Mono:wght@400;500&family=Cairo:wght@400;600&display=swap');

:root {{
  --bg-deep: {BG_DEEP}; --panel: {PANEL}; --panel-edge: {PANEL_EDGE};
  --amber: {AMBER}; --fault-red: {FAULT_RED}; --marine: {MARINE};
  --text-primary: {TEXT_PRIMARY}; --text-dim: {TEXT_DIM};
}}

.stApp {{ background: var(--bg-deep); color: var(--text-primary); }}
section[data-testid="stSidebar"] {{ background: {PANEL}; border-right: 1px solid var(--panel-edge); }}
section[data-testid="stSidebar"] * {{ color: var(--text-primary); }}

h1, h2, h3, .sfn-display {{ font-family: 'Space Grotesk', sans-serif !important; letter-spacing: -0.01em; }}
body, p, div, label, .stMarkdown {{ font-family: 'Inter', sans-serif; }}
.sfn-mono, code {{ font-family: 'JetBrains Mono', monospace !important; }}

/* strata divider */
.sfn-strata {{ height:1px; background:linear-gradient(90deg,transparent,var(--panel-edge) 20%,var(--panel-edge) 80%,transparent); margin:18px 0; }}

/* metric card (survey annotation style) */
.sfn-card {{ background:var(--panel); border:1px solid var(--panel-edge); border-radius:10px; padding:16px 18px; }}
.sfn-card .k {{ font-family:'JetBrains Mono',monospace; font-size:11px; color:var(--text-dim); text-transform:uppercase; letter-spacing:0.08em; }}
.sfn-card .v {{ font-family:'Space Grotesk',sans-serif; font-size:28px; font-weight:700; color:var(--text-primary); }}
.sfn-card .s {{ font-size:12px; color:var(--text-dim); }}
.sfn-accent {{ color:var(--amber); }}

/* survey chip (IL/XL/T) */
.sfn-chip {{ display:inline-block; font-family:'JetBrains Mono',monospace; font-size:12px; color:var(--amber);
  background:rgba(245,166,35,0.08); border:1px solid rgba(245,166,35,0.25); border-radius:6px; padding:2px 8px; margin-right:6px; }}

/* buttons */
.stButton>button {{ background:var(--amber); color:#0A0E14; border:none; border-radius:8px; font-weight:600; }}
.stButton>button:hover {{ background:#ffb733; color:#0A0E14; }}

/* wiggle header wrap */
.sfn-header {{ background:linear-gradient(180deg,{PANEL},{BG_DEEP}); border-bottom:1px solid var(--panel-edge);
  border-radius:12px; padding:10px 16px; margin-bottom:8px; }}
.sfn-title {{ font-family:'Space Grotesk'; font-weight:700; font-size:18px; }}
.sfn-sub {{ color:var(--text-dim); font-size:12px; }}

/* RTL Arabic */
.sfn-rtl {{ direction:rtl; text-align:right; font-family:'Cairo','Noto Naskh Arabic',sans-serif; font-size:16px; line-height:1.9; }}

.sfn-badge-ok {{ color:#34D399; }} .sfn-badge-warn {{ color:var(--amber); }}
</style>
"""


def wiggle_svg(trace: np.ndarray, width: int = 900, height: int = 60,
               fault_mask: np.ndarray | None = None) -> str:
    """Render a real amplitude trace as a thin SVG wiggle strip with amber fault glow."""
    t = np.asarray(trace, dtype=np.float32)
    if t.size < 2:
        t = np.zeros(width)
    t = (t - t.mean()) / (t.std() + 1e-8)
    n = len(t)
    xs = np.linspace(0, width, n)
    ys = height / 2 - np.clip(t, -3, 3) * (height / 2 - 4) / 3
    pts = " ".join(f"{x:.1f},{y:.1f}" for x, y in zip(xs, ys))
    glow = ""
    if fault_mask is not None and fault_mask.size == n:
        for i in np.where(fault_mask > 0)[0][:400]:
            glow += f'<circle cx="{xs[i]:.1f}" cy="{ys[i]:.1f}" r="2.2" fill="{AMBER}" opacity="0.5"/>'
    return f"""
<svg width="100%" viewBox="0 0 {width} {height}" preserveAspectRatio="none" style="display:block">
  <polyline points="{pts}" fill="none" stroke="{MARINE}" stroke-width="1.2" opacity="0.9"/>
  {glow}
</svg>
"""


def header_html(title: str, subtitle: str, trace: np.ndarray | None,
                fault_mask: np.ndarray | None = None) -> str:
    wig = wiggle_svg(trace if trace is not None else np.zeros(600), fault_mask=fault_mask)
    return f"""
<div class="sfn-header">
  <div style="display:flex;justify-content:space-between;align-items:center">
    <div><span class="sfn-title">{title}</span> &nbsp;<span class="sfn-sub">{subtitle}</span></div>
    <span class="sfn-sub">SeismicFaultNet · Subsurface Command</span>
  </div>
  {wig}
</div>
"""


def card(k: str, v: str, s: str = "") -> str:
    return f'<div class="sfn-card"><div class="k">{k}</div><div class="v">{v}</div><div class="s">{s}</div></div>'


def strata() -> str:
    return '<div class="sfn-strata"></div>'
