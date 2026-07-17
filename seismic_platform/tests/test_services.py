"""Service-level smoke tests (no running server needed).

Exercises the compute services against the on-disk demo result and checks the
report/LLM/RAG layers. Requires the demo to have been generated once
(`data/results/demo/` — created on first app boot). Skips gracefully otherwise.
"""
from __future__ import annotations

import pytest

from backend.services import inference_service, llm_service

DEMO = "demo"
_has_demo = inference_service.has_result(DEMO)
needs_demo = pytest.mark.skipif(not _has_demo, reason="demo result not generated yet")


@needs_demo
def test_faultstats_geometry():
    from backend.services import faultstats_service
    fs = faultstats_service.compute(DEMO)
    s = fs["summary"]
    assert s["component_count"] >= 1
    assert 0 <= s["fault_fraction_pct"] <= 100
    assert 0 <= s["mean_dip_deg"] <= 90
    assert len(fs["histograms"]["probability"]["counts"]) == 40
    # per-component geometry present
    assert all("strike_deg" in c and "dip_deg" in c for c in fs["components"])


@needs_demo
def test_prospect_is_deterministic_and_disclaimed():
    from backend.services import prospect_service
    a = prospect_service.compute(DEMO)
    b = prospect_service.compute(DEMO)
    assert [p["id"] for p in a["prospects"]] == [p["id"] for p in b["prospects"]]
    assert "not" in a["disclaimer"].lower() and "confirmed discover" in a["disclaimer"].lower()
    for p in a["prospects"]:
        assert p["confidence_tier"] in ("High", "Moderate", "Speculative")
        assert 0 <= p["score"] <= 1.001


@needs_demo
def test_reportgen_formats():
    from backend.services import reportgen_service
    _, pdf = reportgen_service.generate("technical", "pdf", DEMO)
    assert pdf[:4] == b"%PDF"
    _, pptx = reportgen_service.generate("executive", "pptx", DEMO)
    assert pptx[:2] == b"PK"
    _, md = reportgen_service.generate("technical", "md", DEMO)
    assert "SeismicDetect" in md and "#" in md


def test_llm_offline_is_grounded():
    ctx = [{"source": "VALIDATION_REPORT.md", "heading": "Results",
            "text": "The tuned F1 on the synthetic test set is 0.8773 at threshold 0.86."}]
    res = llm_service.answer("What is the tuned F1?", ctx)
    assert res["provider"] == "offline"          # no key configured in CI
    assert res["text"].strip()
    assert res["citations"]                        # sources attached


def test_llm_offline_admits_missing_context():
    res = llm_service.answer("What is the F1 on Thebe?", [])
    assert "knowledge/" in res["text"] or "couldn't find" in res["text"].lower()


def test_rag_search_finds_relevant_source():
    from backend.services import rag_service
    if not rag_service.status()["built"]:
        rag_service.build()
    hits = rag_service.search("coherent fraction F3 generalization", 5)
    assert hits, "expected BM25 hits"
    assert any(h["source"].endswith(".md") for h in hits)


def test_color_semantics_present():
    from backend.settings import COLOR_SEMANTICS
    assert COLOR_SEMANTICS["gt"] == "#00e676"
    assert COLOR_SEMANTICS["pred"] == "#ff5449"
    assert COLOR_SEMANTICS["overlap"] == "#ffd600"
