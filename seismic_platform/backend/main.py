"""SeismicDetect AI — FastAPI application.

Serves the approved Stitch frontend (8 screens, visuals unchanged — only a
wiring <script> is injected) plus two on-brand pages (Reports, Domain
Adaptation) built from the same design system, and mounts the JSON/binary API.

Run:  uvicorn backend.main:app  (cwd = seismic_platform/)
"""

from __future__ import annotations

import re
import threading

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles

from . import db
from .routers.ai import router as ai_router
from .routers.api import router as api_router
from .services import inference_service, model_service, rag_service
from .settings import STATIC_DIR, STITCH_DIR, WEB_DIR

app = FastAPI(title="SeismicDetect AI", version="1.0.0",
              description="Synthetic-to-Real Seismic Fault Detection platform")

app.add_middleware(
    CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"],
)
app.include_router(api_router)
app.include_router(ai_router)
app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")

# route -> (stitch subdirectory, page key). Page key selects per-page JS.
# Primary UI = the Seismic Intelligence OS export (4 screens). v1 retired.
STITCH_PAGES: dict[str, tuple[str, str]] = {
    "/": ("live_inference_aether_seismic", "os_inference"),
    "/prospect": ("prospect_intelligence_ai", "os_prospect"),
    "/analytics": ("seismic_analytics_dashboard", "os_analytics"),
    "/reports": ("geological_report_viewer", "os_reports"),
}
CUSTOM_PAGES = {
    "/settings": "os_settings",
    "/dashboard": "os_dashboard",
    "/data": "os_data",
    "/models": "os_models",
}

_CACHE: dict[str, str] = {}


def _inject(html: str, page_key: str) -> str:
    """Inject the wiring scripts just before </body> (visuals untouched)."""
    tags = (
        f'\n<script>window.SEISMIC_PAGE = "{page_key}";</script>\n'
        '<script src="/static/js/platform.js" defer></script>\n'
        f'<script src="/static/js/pages/{page_key}.js" defer></script>\n'
    )
    lower = html.lower()
    idx = lower.rfind("</body>")
    if idx == -1:
        return html + tags
    return html[:idx] + tags + html[idx:]


def _sanitize(html: str, page_key: str) -> str:
    """Adjust the served Stitch markup (source files kept pristine).

    On the OS inference screen, remove the placeholder Three.js (r125 CDN + the
    fake rotating cube IIFE) so the real data-driven viewer (os_inference.js,
    vendored Three) mounts into the same container without a double context.
    """
    if page_key == "os_inference":
        html = html.replace(
            '<script src="https://ajax.googleapis.com/ajax/libs/threejs/r125/three.min.js"></script>', "")
        html = re.sub(
            r"<script>\s*\(function\(\)\s*\{\s*const container = document\.getElementById\('threejs-container-ANIMATION_4'\);.*?</script>",
            "", html, flags=re.S)
    # prospect / analytics / report-viewer exports omit a body background class,
    # so their translucent header/sidebar backdrop-blur washes out. Restore it.
    if page_key in ("os_prospect", "os_analytics", "os_reports"):
        html = html.replace("</head>", "<style>body{background-color:#0d150e !important;}</style></head>")
    return html


def _render_stitch(subdir: str, page_key: str) -> str:
    if page_key in _CACHE:
        return _CACHE[page_key]
    src = STITCH_DIR / subdir / "code.html"
    if not src.exists():
        raise HTTPException(500, f"Stitch page missing: {subdir}")
    html = _sanitize(src.read_text(encoding="utf-8", errors="replace"), page_key)
    html = _inject(html, page_key)
    _CACHE[page_key] = html
    return html


def _render_custom(page_key: str) -> str:
    if page_key in _CACHE:
        return _CACHE[page_key]
    src = WEB_DIR / "pages" / f"{page_key}.html"
    if not src.exists():
        raise HTTPException(500, f"Custom page missing: {page_key}")
    html = _inject(src.read_text(encoding="utf-8", errors="replace"), page_key)
    _CACHE[page_key] = html
    return html


def _make_page_route(subdir: str, page_key: str, custom: bool):
    async def _route() -> HTMLResponse:
        html = _render_custom(page_key) if custom else _render_stitch(subdir, page_key)
        return HTMLResponse(html)
    return _route


for _path, (_subdir, _key) in STITCH_PAGES.items():
    app.add_api_route(_path, _make_page_route(_subdir, _key, False),
                      methods=["GET"], include_in_schema=False)
for _path, _key in CUSTOM_PAGES.items():
    app.add_api_route(_path, _make_page_route("", _key, True),
                      methods=["GET"], include_in_schema=False)


@app.on_event("startup")
def _startup() -> None:
    db.init_db()
    db.log("info", "startup", "platform booting")

    def warm() -> None:
        try:
            model_service.ensure_loaded()
            db.log("info", "model_loaded", str(model_service.device_info().get("device")))
            inference_service.ensure_demo()
        except Exception as exc:  # noqa: BLE001
            db.log("error", "warmup_failed", str(exc)[:500])
        try:
            rag_service.build()
            db.log("info", "rag_built", str(rag_service.status().get("chunks")))
        except Exception as exc:  # noqa: BLE001
            db.log("error", "rag_failed", str(exc)[:500])

    threading.Thread(target=warm, name="warmup", daemon=True).start()
