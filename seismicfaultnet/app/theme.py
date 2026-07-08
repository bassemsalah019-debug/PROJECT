"""SUBSURFACE COMMAND v2 — dual-theme design system + signature wiggle header.

One source of truth for tokens. `build_css(mode)` emits a full stylesheet (dark or
light) as CSS variables, so every `.sfn-*` component and Streamlit surface follows the
active theme. Plotly (which can't read CSS vars) uses `colors()` for concrete values.
"""

from __future__ import annotations

import numpy as np

# --- theme-independent accents (domain colors) -------------------------------
AMBER = "#F5A623"      # seismic energy — primary accent, used sparingly
FAULT_RED = "#E4572E"  # fault overlay signature
MARINE = "#2E86AB"     # calm structural blue (wiggle trace)
SUCCESS = "#2FB380"
WARNING = "#E0A100"
DANGER = "#D64828"
INFO = "#2E86AB"

# --- per-theme palettes ------------------------------------------------------
PALETTES: dict[str, dict[str, str]] = {
    "dark": {
        "bg": "#0A0E14", "panel": "#10161F", "elevated": "#141C27",
        "edge": "#1C2733", "edge_strong": "#2B3644",
        "text": "#E8EDF2", "dim": "#8A98A8", "faint": "#5B6B7C",
        "amber_ink": "#F5A623",   # amber reads fine on dark
        "grid": "#ffffff0a", "overlay": "#0A0E14e6",
        "shadow": "0 10px 30px -18px #00000090, 0 1px 0 0 #ffffff0a inset",
    },
    "light": {
        "bg": "#F4F1EA", "panel": "#FBFAF6", "elevated": "#FFFFFF",
        "edge": "#E4DDCF", "edge_strong": "#CDC4B2",
        "text": "#1A2028", "dim": "#5B6672", "faint": "#98A0AC",
        "amber_ink": "#8A5A00",   # darkened amber for AA text on light
        "grid": "#0a0e1408", "overlay": "#F4F1EAe6",
        "shadow": "0 12px 30px -20px #4a422e40, 0 1px 0 0 #ffffff inset",
    },
}

# backward-compatible dark constants (used as fallbacks / by a few call sites)
BG_DEEP = PALETTES["dark"]["bg"]
PANEL = PALETTES["dark"]["panel"]
PANEL_EDGE = PALETTES["dark"]["edge"]
TEXT_PRIMARY = PALETTES["dark"]["text"]
TEXT_DIM = PALETTES["dark"]["dim"]


def get_mode() -> str:
    try:
        import streamlit as st
        return st.session_state.get("ui_theme", "dark")
    except Exception:
        return "dark"


def set_mode(mode: str) -> None:
    import streamlit as st
    st.session_state["ui_theme"] = mode


def colors(mode: str | None = None) -> dict[str, str]:
    """Active palette merged with shared accents (concrete hex, for Plotly)."""
    p = dict(PALETTES[mode or get_mode()])
    p.update(amber=AMBER, fault=FAULT_RED, marine=MARINE)
    return p


def plotly_template(mode: str | None = None) -> str:
    return "plotly_dark" if (mode or get_mode()) == "dark" else "plotly_white"


# ---------------------------------------------------------------------------
# Stylesheet
# ---------------------------------------------------------------------------
def build_css(mode: str = "dark") -> str:
    c = PALETTES[mode]
    return f"""
<style>
@import url('https://fonts.googleapis.com/css2?family=Space+Grotesk:wght@500;600;700&family=Inter:wght@400;500;600&family=JetBrains+Mono:wght@400;500&family=Cairo:wght@400;600;700&display=swap');

:root {{
  --bg:{c['bg']}; --panel:{c['panel']}; --elevated:{c['elevated']};
  --edge:{c['edge']}; --edge-strong:{c['edge_strong']};
  --text:{c['text']}; --dim:{c['dim']}; --faint:{c['faint']};
  --amber:{AMBER}; --amber-ink:{c['amber_ink']}; --fault:{FAULT_RED}; --marine:{MARINE};
  --success:{SUCCESS}; --warning:{WARNING}; --danger:{DANGER};
  --shadow:{c['shadow']};
  --r-sm:6px; --r-md:10px; --r-lg:14px;
  --s1:4px; --s2:8px; --s3:12px; --s4:16px; --s5:20px; --s6:24px; --s8:32px;
  --dur-1:160ms; --dur-2:240ms; --ease:cubic-bezier(.2,.7,.2,1);
}}

/* --- base --- */
.stApp {{ background:var(--bg); color:var(--text); }}
.block-container {{ padding-top:2.2rem; max-width:1180px; }}
section[data-testid="stSidebar"] {{ background:var(--panel); border-right:1px solid var(--edge); }}
section[data-testid="stSidebar"] * {{ color:var(--text); }}

h1,h2,h3,.sfn-display {{ font-family:'Space Grotesk',sans-serif !important; letter-spacing:-0.02em; color:var(--text); }}
h1 {{ font-size:34px; font-weight:700; }} h2 {{ font-size:26px; font-weight:700; }}
h3 {{ font-size:20px; font-weight:600; }}
body, p, div, label, .stMarkdown {{ font-family:'Inter',sans-serif; }}
.sfn-mono, code {{ font-family:'JetBrains Mono',monospace !important; }}
::selection {{ background:var(--amber); color:#0A0E14; }}

/* --- strata divider --- */
.sfn-strata {{ height:1px; background:linear-gradient(90deg,transparent,var(--edge) 15%,var(--edge) 85%,transparent); margin:var(--s5) 0; }}

/* --- cards (survey annotation) --- */
.sfn-card {{ background:var(--panel); border:1px solid var(--edge); border-radius:var(--r-md);
  padding:var(--s4) var(--s5); box-shadow:var(--shadow); transition:transform var(--dur-1) var(--ease), border-color var(--dur-1) var(--ease); }}
.sfn-card:hover {{ transform:translateY(-2px); border-color:var(--edge-strong); }}
.sfn-card .k {{ font-family:'JetBrains Mono',monospace; font-size:11px; color:var(--dim); text-transform:uppercase; letter-spacing:0.1em; }}
.sfn-card .v {{ font-family:'Space Grotesk',sans-serif; font-size:28px; font-weight:700; color:var(--text); line-height:1.15; margin-top:2px; }}
.sfn-card .s {{ font-size:12.5px; color:var(--dim); margin-top:2px; }}
.sfn-accent {{ color:var(--amber-ink); }}

/* --- section header --- */
.sfn-section {{ display:flex; align-items:baseline; gap:var(--s3); margin:var(--s2) 0 var(--s3); }}
.sfn-section .t {{ font-family:'Space Grotesk'; font-weight:600; font-size:18px; }}
.sfn-section .d {{ font-size:12.5px; color:var(--dim); }}

/* --- chips + badges --- */
.sfn-chip {{ display:inline-block; font-family:'JetBrains Mono',monospace; font-size:12px; color:var(--amber-ink);
  background:color-mix(in srgb, var(--amber) 12%, transparent); border:1px solid color-mix(in srgb, var(--amber) 34%, transparent);
  border-radius:var(--r-sm); padding:2px 9px; margin:0 6px 4px 0; }}
.sfn-badge {{ display:inline-flex; align-items:center; gap:6px; font-size:12px; font-weight:600; padding:2px 10px; border-radius:999px; }}
.sfn-badge-ok {{ color:var(--success); background:color-mix(in srgb,var(--success) 12%,transparent); }}
.sfn-badge-warn {{ color:var(--warning); background:color-mix(in srgb,var(--warning) 14%,transparent); }}
.sfn-badge-danger {{ color:var(--danger); background:color-mix(in srgb,var(--danger) 12%,transparent); }}
.sfn-dot {{ width:7px; height:7px; border-radius:50%; display:inline-block; }}

/* --- buttons --- */
.stButton>button {{ background:var(--amber); color:#0A0E14; border:none; border-radius:var(--r-sm);
  font-weight:600; transition:filter var(--dur-1) var(--ease), transform var(--dur-1) var(--ease); }}
.stButton>button:hover {{ filter:brightness(1.08); transform:translateY(-1px); }}
.stButton>button:active {{ transform:translateY(0); }}
.stButton>button:focus-visible {{ outline:2px solid var(--marine); outline-offset:2px; }}
.stDownloadButton>button {{ background:var(--elevated); color:var(--text); border:1px solid var(--edge-strong); border-radius:var(--r-sm); font-weight:600; }}
.stDownloadButton>button:hover {{ border-color:var(--amber); }}

/* --- inputs / controls --- */
.stSlider [data-baseweb="slider"] div[role="slider"] {{ background:var(--amber); }}
input, textarea, .stTextInput input, .stSelectbox div[data-baseweb="select"] {{ border-radius:var(--r-sm) !important; }}
.stTabs [data-baseweb="tab-list"] {{ gap:4px; border-bottom:1px solid var(--edge); }}
.stTabs [data-baseweb="tab"] {{ font-family:'Inter'; font-weight:600; }}

/* --- sidebar nav (radio → pills) --- */
section[data-testid="stSidebar"] div[role="radiogroup"] label {{ padding:8px 12px; border-radius:var(--r-sm);
  transition:background var(--dur-1) var(--ease); margin:1px 0; }}
section[data-testid="stSidebar"] div[role="radiogroup"] label:hover {{ background:var(--elevated); }}

/* --- signature wiggle header --- */
.sfn-header {{ position:relative; overflow:hidden; background:linear-gradient(180deg,var(--panel),var(--bg));
  border:1px solid var(--edge); border-radius:var(--r-lg); padding:10px 16px 4px; margin-bottom:10px; }}
.sfn-header::after {{ content:""; position:absolute; inset:0; pointer-events:none;
  background:linear-gradient(90deg,transparent, color-mix(in srgb,var(--amber) 12%,transparent), transparent);
  width:38%; transform:translateX(-140%); animation:sfnscan 6s linear infinite; }}
@keyframes sfnscan {{ to {{ transform:translateX(360%); }} }}
.sfn-title {{ font-family:'Space Grotesk'; font-weight:700; font-size:18px; }}
.sfn-sub {{ color:var(--dim); font-size:12.5px; }}

/* --- Arabic RTL --- */
.sfn-rtl {{ direction:rtl; text-align:right; font-family:'Cairo','Noto Naskh Arabic',sans-serif; font-size:16px; line-height:1.95; }}

/* --- empty / hint blocks --- */
.sfn-empty {{ background:var(--panel); border:1px dashed var(--edge-strong); border-radius:var(--r-md);
  padding:40px 24px; text-align:center; }}

@media (prefers-reduced-motion: reduce) {{
  *, *::before, *::after {{ animation-duration:.001ms !important; animation-iteration-count:1 !important; transition-duration:.001ms !important; }}
}}
</style>
"""


# backward-compat: some callers reference theme.CSS as a static (dark) string
CSS = build_css("dark")


# ---------------------------------------------------------------------------
# HTML component helpers (all var-based → theme-agnostic)
# ---------------------------------------------------------------------------
def card(k: str, v: str, s: str = "") -> str:
    return f'<div class="sfn-card"><div class="k">{k}</div><div class="v">{v}</div><div class="s">{s}</div></div>'


def strata() -> str:
    return '<div class="sfn-strata"></div>'


def section_header(title: str, sub: str = "") -> str:
    return f'<div class="sfn-section"><span class="t">{title}</span><span class="d">{sub}</span></div>'


def chip(text: str) -> str:
    return f'<span class="sfn-chip">{text}</span>'


def badge(text: str, kind: str = "ok") -> str:
    return f'<span class="sfn-badge sfn-badge-{kind}">{text}</span>'


def wiggle_svg(trace: np.ndarray, width: int = 900, height: int = 58,
               fault_mask: np.ndarray | None = None) -> str:
    """A real amplitude trace as a thin SVG wiggle strip, amber glow at faults."""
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
            glow += f'<circle cx="{xs[i]:.1f}" cy="{ys[i]:.1f}" r="2.2" fill="{AMBER}" opacity="0.55"/>'
    return (
        f'<svg width="100%" viewBox="0 0 {width} {height}" preserveAspectRatio="none" style="display:block">'
        f'<polyline points="{pts}" fill="none" stroke="{MARINE}" stroke-width="1.2" opacity="0.9"/>{glow}</svg>'
    )


def header_html(title: str, subtitle: str, trace: np.ndarray | None,
                fault_mask: np.ndarray | None = None) -> str:
    wig = wiggle_svg(trace if trace is not None else np.zeros(600), fault_mask=fault_mask)
    return (
        '<div class="sfn-header">'
        '<div style="display:flex;justify-content:space-between;align-items:center;position:relative;z-index:1">'
        f'<div><span class="sfn-title">{title}</span> &nbsp;<span class="sfn-sub">{subtitle}</span></div>'
        '<span class="sfn-sub">SeismicFaultNet · Subsurface Command</span></div>'
        f'{wig}</div>'
    )
