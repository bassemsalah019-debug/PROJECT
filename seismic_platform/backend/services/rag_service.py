"""Retrieval-Augmented Generation index (pure-Python BM25, no heavy deps).

Corpus = the project's own documents: root *.md reports, seismicfaultnet/docs,
outputs/*.json & verification metrics, CSVs, the model architecture JSON, and a
`knowledge/` drop-folder (for anything the owner adds later, e.g. Thebe).

The copilot answers ONLY from retrieved chunks; each chunk carries its source
file + heading for citation. Optional provider embeddings can be layered later;
BM25 is adequate and fully offline for a ~40-document corpus.
"""

from __future__ import annotations

import json
import math
import re
import threading
import time
from pathlib import Path

from ..settings import KNOWLEDGE_DIR, REPO_ROOT

_LOCK = threading.Lock()
_STATE: dict = {"chunks": [], "built_at": None, "sources": [], "building": False, "avgdl": 0.0, "df": {}, "N": 0}

_TOKEN_RE = re.compile(r"[a-z0-9]+")
_HEADING_RE = re.compile(r"^#{1,6}\s+(.*)")


def _tok(text: str) -> list[str]:
    return _TOKEN_RE.findall(text.lower())


def _iter_sources() -> list[tuple[Path, str]]:
    out: list[tuple[Path, str]] = []
    for p in sorted(REPO_ROOT.glob("*.md")):
        out.append((p, p.name))
    docs = REPO_ROOT / "seismicfaultnet" / "docs"
    if docs.is_dir():
        out += [(p, f"docs/{p.name}") for p in sorted(docs.glob("*.md"))]
    outputs = REPO_ROOT / "outputs"
    if outputs.is_dir():
        out += [(p, f"outputs/{p.name}") for p in sorted(outputs.glob("*.json"))]
        vr = outputs / "verification"
        if vr.is_dir():
            out += [(p, f"outputs/verification/{p.name}") for p in sorted(vr.glob("*.json"))]
        out += [(p, f"outputs/{p.name}") for p in sorted(outputs.glob("*.csv"))]
    m3 = REPO_ROOT / "model" / "model3.json"
    if m3.exists():
        out.append((m3, "model/model3.json"))
    if KNOWLEDGE_DIR.is_dir():
        for p in sorted(KNOWLEDGE_DIR.rglob("*")):
            if p.suffix.lower() in (".md", ".txt", ".json", ".csv"):
                out.append((p, f"knowledge/{p.name}"))
            elif p.suffix.lower() == ".pdf":
                out.append((p, f"knowledge/{p.name}"))
    return out


def _read_text(path: Path) -> str:
    suf = path.suffix.lower()
    try:
        if suf == ".pdf":
            from pypdf import PdfReader
            return "\n".join((pg.extract_text() or "") for pg in PdfReader(str(path)).pages)
        if suf == ".json":
            return json.dumps(json.loads(path.read_text(encoding="utf-8")), indent=1)
        return path.read_text(encoding="utf-8", errors="replace")
    except Exception:
        return ""


def _chunk(text: str, source: str, max_chars: int = 1600, overlap: int = 200) -> list[dict]:
    lines = text.split("\n")
    sections: list[tuple[str, str]] = []
    head, cur = source, []
    for ln in lines:
        m = _HEADING_RE.match(ln)
        if m:
            if cur:
                sections.append((head, "\n".join(cur)))
            head, cur = m.group(1).strip(), [ln]
        else:
            cur.append(ln)
    if cur:
        sections.append((head, "\n".join(cur)))
    chunks = []
    for h, body in sections:
        body = body.strip()
        if not body:
            continue
        if len(body) <= max_chars:
            chunks.append({"source": source, "heading": h, "text": body})
        else:
            i = 0
            while i < len(body):
                chunks.append({"source": source, "heading": h, "text": body[i:i + max_chars]})
                i += max_chars - overlap
    return chunks


def build() -> dict:
    """(Re)build the index. Safe to call in a background thread."""
    with _LOCK:
        if _STATE["building"]:
            return status()
        _STATE["building"] = True
    try:
        chunks: list[dict] = []
        sources: list[str] = []
        for path, name in _iter_sources():
            txt = _read_text(path)
            if not txt.strip():
                continue
            sources.append(name)
            for ch in _chunk(txt, name):
                ch["tokens"] = _tok(ch["heading"] + " " + ch["text"])
                ch["len"] = len(ch["tokens"])
                tf: dict[str, int] = {}
                for t in ch["tokens"]:
                    tf[t] = tf.get(t, 0) + 1
                ch["tf"] = tf
                chunks.append(ch)
        df: dict[str, int] = {}
        for ch in chunks:
            for t in set(ch["tokens"]):
                df[t] = df.get(t, 0) + 1
        avgdl = (sum(c["len"] for c in chunks) / len(chunks)) if chunks else 0.0
        with _LOCK:
            _STATE.update({"chunks": chunks, "df": df, "N": len(chunks), "avgdl": avgdl,
                           "sources": sources, "built_at": time.time(), "building": False})
    except Exception:
        with _LOCK:
            _STATE["building"] = False
        raise
    return status()


def search(query: str, k: int = 8) -> list[dict]:
    q = _tok(query)
    if not q or not _STATE["chunks"]:
        return []
    N, avgdl, df = _STATE["N"], _STATE["avgdl"] or 1.0, _STATE["df"]
    k1, b = 1.5, 0.75
    idf = {t: math.log(1 + (N - df.get(t, 0) + 0.5) / (df.get(t, 0) + 0.5)) for t in set(q)}
    scored = []
    for ch in _STATE["chunks"]:
        s = 0.0
        for t in q:
            tf = ch["tf"].get(t, 0)
            if not tf:
                continue
            s += idf[t] * (tf * (k1 + 1)) / (tf + k1 * (1 - b + b * ch["len"] / avgdl))
        if s > 0:
            scored.append((s, ch))
    scored.sort(key=lambda x: x[0], reverse=True)
    return [{"source": c["source"], "heading": c["heading"], "text": c["text"], "score": round(s, 3)}
            for s, c in scored[:k]]


def status() -> dict:
    return {
        "built": _STATE["built_at"] is not None,
        "building": _STATE["building"],
        "chunks": _STATE["N"],
        "documents": len(_STATE["sources"]),
        "sources": _STATE["sources"],
        "built_at": _STATE["built_at"],
    }


def ensure_built_async() -> None:
    if _STATE["built_at"] is None and not _STATE["building"]:
        threading.Thread(target=lambda: build(), name="rag-build", daemon=True).start()
