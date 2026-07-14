"""AI endpoints: Copilot settings, RAG knowledge index, and the Copilot chat."""

from __future__ import annotations

import asyncio
import json

from fastapi import APIRouter, Form, HTTPException, Query
from fastapi.responses import Response, StreamingResponse

from ..settings import COLOR_SEMANTICS
from ..services import (
    inference_service,
    llm_service,
    model_service,
    rag_service,
    reportgen_service,
)

router = APIRouter(prefix="/api")


# --------------------------------------------------------------------------- #
# Settings
# --------------------------------------------------------------------------- #
@router.get("/settings")
def get_settings() -> dict:
    return {
        "llm": llm_service.get_config(),
        "rag": rag_service.status(),
        "colors": COLOR_SEMANTICS,
        "system": {**model_service.device_info(), **{
            "model": model_service.model_info().get("architecture"),
            "epoch": model_service.model_info().get("epoch"),
            "params_million": model_service.model_info().get("parameters_million"),
        }},
    }


@router.post("/settings")
def post_settings(provider: str = Form(...), model: str = Form(""), key: str = Form("")) -> dict:
    try:
        llm_service.set_config(provider, model or None, key or None)
    except ValueError as exc:
        raise HTTPException(400, str(exc)) from exc
    return {"ok": True, "llm": llm_service.get_config()}


@router.post("/settings/test")
def test_settings(provider: str = Form(...), model: str = Form(""), key: str = Form("")) -> dict:
    cfg = llm_service.get_config()
    return llm_service.test_provider(provider, model or cfg["model"], key or (llm_service._key(provider) or ""))


# --------------------------------------------------------------------------- #
# RAG
# --------------------------------------------------------------------------- #
@router.get("/rag/status")
def rag_status() -> dict:
    return rag_service.status()


@router.post("/rag/reindex")
async def rag_reindex() -> dict:
    return await asyncio.to_thread(rag_service.build)


@router.get("/rag/search")
def rag_search(q: str = Query(...), k: int = 6) -> dict:
    return {"query": q, "results": rag_service.search(q, k)}


# --------------------------------------------------------------------------- #
# Copilot chat
# --------------------------------------------------------------------------- #
def _answer(query: str, job_id: str | None) -> dict:
    context = rag_service.search(query, 8)
    stats = None
    if job_id:
        meta = inference_service.load_meta(job_id)
        if meta:
            stats = meta.get("stats")
    return llm_service.answer(query, context, stats)


@router.get("/generate/{doc}/{fmt}")
def generate(doc: str, fmt: str, job_id: str = Query("")) -> Response:
    """doc in {executive, technical}; fmt in {md, html, pdf, pptx}."""
    if fmt not in reportgen_service.RENDERERS:
        raise HTTPException(404, f"unknown format {fmt}")
    media, content = reportgen_service.generate(doc, fmt, job_id or None)
    if isinstance(content, str):
        content = content.encode("utf-8")
    ext = {"md": "md", "html": "html", "pdf": "pdf", "pptx": "pptx"}[fmt]
    disp = "inline" if fmt in ("md", "html") else "attachment"
    return Response(content, media_type=media,
                    headers={"Content-Disposition": f'{disp}; filename="SeismicDetect_{doc}.{ext}"'})


@router.post("/copilot")
def copilot(query: str = Form(...), job_id: str = Form("")) -> dict:
    if not query.strip():
        raise HTTPException(400, "empty query")
    return _answer(query, job_id or None)


@router.get("/copilot/stream")
async def copilot_stream(query: str = Query(...), job_id: str = Query("")) -> StreamingResponse:
    async def gen():
        try:
            res = await asyncio.to_thread(_answer, query, job_id or None)
        except Exception as exc:  # noqa: BLE001
            yield f"data: {json.dumps({'error': str(exc)[:200]})}\n\n"
            return
        # meta first (provider + citations), then the text word-by-word (typing effect)
        yield f"data: {json.dumps({'meta': {'provider': res['provider'], 'model': res['model'], 'citations': res['citations']}})}\n\n"
        words = res["text"].split(" ")
        for i, w in enumerate(words):
            yield f"data: {json.dumps({'delta': w + (' ' if i < len(words) - 1 else '')})}\n\n"
            await asyncio.sleep(0.012)
        yield f"data: {json.dumps({'done': True})}\n\n"
    return StreamingResponse(gen(), media_type="text/event-stream",
                             headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"})
