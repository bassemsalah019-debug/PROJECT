"""LLM provider abstraction for the Seismic Copilot.

Providers: openai | anthropic | gemini (via plain httpx) + an **offline**
template provider that needs no key and never fails a demo. The active provider,
model, and API keys are stored in SQLite (env vars override in hosted deploys).

Grounding contract: the copilot answers ONLY from the retrieved project context
and cites sources. The system prompt injects the non-negotiable model truth.
"""

from __future__ import annotations

import os
import re

from .. import db
from ..settings import PROJECT

PROVIDERS = ["offline", "openai", "anthropic", "gemini"]
DEFAULT_MODELS = {"openai": "gpt-4o-mini", "anthropic": "claude-sonnet-4-6",
                  "gemini": "gemini-1.5-flash", "offline": "template"}
_ENV = {"openai": "OPENAI_API_KEY", "anthropic": "ANTHROPIC_API_KEY", "gemini": "GEMINI_API_KEY"}

MODEL_TRUTH = (
    "You are the Seismic Copilot for the SeismicDetect AI platform. Ground rules you must never violate:\n"
    f"- The model is a plain 3D U-Net (FaultSeg3D), epoch {PROJECT['epoch']}, ~{PROJECT['params_million']}M params. "
    "NO attention gates, NO dropout.\n"
    "- Trained on SYNTHETIC FaultSeg3D data only, applied ZERO-SHOT to real surveys (F3, Penobscot). "
    "It was NOT trained or fine-tuned on real/labeled field data.\n"
    "- 'Domain adaptation' here means input-normalization matching (global -> per-patch z-score), "
    "NOT adversarial training and NOT label fine-tuning.\n"
    f"- Documented metrics: validation F1 {PROJECT['metrics']['val_f1']}, synthetic test F1 "
    f"{PROJECT['metrics']['synthetic_test_f1']} (tuned {PROJECT['metrics']['tuned_f1']}), "
    f"F3 coherent fraction {PROJECT['metrics']['f3_coherent_fraction']}, "
    f"Penobscot {PROJECT['metrics']['penobscot_coherent_fraction']}.\n"
    "- Answer ONLY from the provided context. If the context does not contain the answer (e.g. Thebe, which "
    "has no local evaluation here), say so plainly. Never invent metrics. Cite sources as [n]. Be concise."
)


# --------------------------------------------------------------------------- #
# Config
# --------------------------------------------------------------------------- #
def get_config() -> dict:
    provider = db.get_setting("llm_provider", "offline")
    model = db.get_setting("llm_model") or DEFAULT_MODELS.get(provider, "template")
    return {"provider": provider, "model": model, "has_key": _key(provider) is not None,
            "providers": PROVIDERS, "default_models": DEFAULT_MODELS}


def set_config(provider: str, model: str | None = None, key: str | None = None) -> None:
    if provider not in PROVIDERS:
        raise ValueError(f"unknown provider {provider}")
    db.set_setting("llm_provider", provider)
    if model:
        db.set_setting("llm_model", model)
    if key:
        db.set_setting(f"llm_key_{provider}", key)


def _key(provider: str) -> str | None:
    return os.environ.get(_ENV.get(provider, "")) or db.get_setting(f"llm_key_{provider}")


# --------------------------------------------------------------------------- #
# Prompt assembly
# --------------------------------------------------------------------------- #
def _format_context(context: list[dict]) -> str:
    lines = []
    for i, c in enumerate(context, 1):
        lines.append(f"[{i}] ({c['source']} · {c.get('heading', '')})\n{c['text'][:1200]}")
    return "\n\n".join(lines) if lines else "(no relevant documents found)"


def _user_prompt(query: str, context: list[dict], stats: dict | None) -> str:
    parts = ["CONTEXT:\n" + _format_context(context)]
    if stats:
        import json
        parts.append("CURRENT PREDICTION STATS:\n" + json.dumps(stats, indent=1)[:1500])
    parts.append(f"QUESTION: {query}\n\nAnswer concisely using only the context above; cite sources like [1].")
    return "\n\n".join(parts)


# --------------------------------------------------------------------------- #
# Public entry
# --------------------------------------------------------------------------- #
def answer(query: str, context: list[dict], stats: dict | None = None) -> dict:
    cfg = get_config()
    provider, model = cfg["provider"], cfg["model"]
    user = _user_prompt(query, context, stats)
    citations = [{"n": i + 1, "source": c["source"], "heading": c.get("heading", "")} for i, c in enumerate(context)]
    if provider != "offline" and _key(provider):
        try:
            text = _call(provider, model, MODEL_TRUTH, user)
            return {"text": text, "provider": provider, "model": model, "citations": citations}
        except Exception as exc:  # noqa: BLE001
            text = _offline(query, context) + f"\n\n_(LLM provider error, used offline fallback: {str(exc)[:120]})_"
            return {"text": text, "provider": "offline", "model": "template", "citations": citations}
    return {"text": _offline(query, context, stats), "provider": "offline", "model": "template", "citations": citations}


def test_provider(provider: str, model: str, key: str) -> dict:
    if provider == "offline":
        return {"ok": True, "message": "Offline template provider is always available."}
    try:
        txt = _call(provider, model, "You are a test.", "Reply with the single word: OK", key=key)
        return {"ok": True, "message": f"{provider} responded: {txt.strip()[:60]}"}
    except Exception as exc:  # noqa: BLE001
        return {"ok": False, "message": str(exc)[:200]}


# --------------------------------------------------------------------------- #
# Providers
# --------------------------------------------------------------------------- #
def _call(provider: str, model: str, system: str, user: str, key: str | None = None) -> str:
    import httpx
    key = key or _key(provider)
    if not key:
        raise RuntimeError("no API key configured")
    if provider == "openai":
        r = httpx.post("https://api.openai.com/v1/chat/completions",
                       headers={"Authorization": f"Bearer {key}"},
                       json={"model": model, "messages": [{"role": "system", "content": system},
                                                           {"role": "user", "content": user}],
                             "temperature": 0.2}, timeout=60)
        r.raise_for_status()
        return r.json()["choices"][0]["message"]["content"]
    if provider == "anthropic":
        r = httpx.post("https://api.anthropic.com/v1/messages",
                       headers={"x-api-key": key, "anthropic-version": "2023-06-01"},
                       json={"model": model, "max_tokens": 1024, "system": system,
                             "messages": [{"role": "user", "content": user}]}, timeout=60)
        r.raise_for_status()
        return "".join(b.get("text", "") for b in r.json()["content"])
    if provider == "gemini":
        r = httpx.post(
            f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent?key={key}",
            json={"systemInstruction": {"parts": [{"text": system}]},
                  "contents": [{"role": "user", "parts": [{"text": user}]}]}, timeout=60)
        r.raise_for_status()
        return "".join(p.get("text", "") for p in r.json()["candidates"][0]["content"]["parts"])
    raise RuntimeError(f"unknown provider {provider}")


# --------------------------------------------------------------------------- #
# Offline template provider (deterministic, grounded, never fails)
# --------------------------------------------------------------------------- #
def _offline(query: str, context: list[dict], stats: dict | None = None) -> str:
    if not context:
        return ("I can only answer from the indexed project documents, and I couldn't find anything "
                "relevant to that question in the current corpus. If this concerns Thebe or another "
                "external dataset, add its documents to the knowledge/ folder and rebuild the index.")
    qterms = set(re.findall(r"[a-z0-9]+", query.lower()))
    scored = []
    for i, c in enumerate(context, 1):
        for sent in re.split(r"(?<=[.!?])\s+", c["text"]):
            s = sent.strip()
            if len(s) < 30:
                continue
            overlap = len(qterms & set(re.findall(r"[a-z0-9]+", s.lower())))
            if overlap:
                scored.append((overlap, i, s))
    scored.sort(key=lambda x: x[0], reverse=True)
    picks = scored[:5] or [(0, i + 1, context[i]["text"][:240]) for i in range(min(2, len(context)))]
    body = "\n".join(f"- {s} [{i}]" for _, i, s in picks)
    srcs = ", ".join(f"[{i}] {c['source']}" for i, c in enumerate(context[:5], 1))
    note = ""
    if stats and stats.get("ground_truth_f1") is not None:
        note = f"\n\nFor the current prediction: ground-truth F1 = {stats['ground_truth_f1']}, " \
               f"{stats.get('fault_voxel_count', 0):,} fault voxels, {stats.get('component_count', 0)} components."
    return f"Based on the project documents:\n{body}{note}\n\nSources: {srcs}"
