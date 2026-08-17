"""Reports service: discover & serve the project's existing markdown reports.

Reports are rendered client-side (marked.js). This module only lists them and
returns raw markdown, with a strict path guard (only *.md inside the repo).
"""

from __future__ import annotations

from pathlib import Path

from ..settings import REPO_ROOT

# Curated, ordered registry (the defense-critical documents first).
_REGISTRY: list[dict] = [
    {"id": "final-project-report", "file": "FINAL_PROJECT_REPORT.md",
     "title": "Final Project Report", "category": "Core", "icon": "description"},
    {"id": "executive-summary", "file": "EXECUTIVE_SUMMARY.md",
     "title": "Executive Summary", "category": "Core", "icon": "summarize"},
    {"id": "validation-report", "file": "VALIDATION_REPORT.md",
     "title": "Validation Report", "category": "Validation", "icon": "fact_check"},
    {"id": "generalization-evidence", "file": "GENERALIZATION_EVIDENCE.md",
     "title": "Generalization Evidence", "category": "Validation", "icon": "public"},
    {"id": "checkpoint-verification", "file": "CHECKPOINT_VERIFICATION.md",
     "title": "Checkpoint Verification", "category": "Validation", "icon": "verified"},
    {"id": "project-strength", "file": "PROJECT_STRENGTH_ASSESSMENT.md",
     "title": "Project Strength Assessment", "category": "Assessment", "icon": "insights"},
    {"id": "defense-qa", "file": "DEFENSE_QA.md",
     "title": "Defense Q&A", "category": "Defense", "icon": "quiz"},
    {"id": "deployment-plan", "file": "DEPLOYMENT_PLAN.md",
     "title": "Deployment Plan", "category": "Deployment", "icon": "rocket_launch"},
    {"id": "readme", "file": "README.md",
     "title": "Project README", "category": "Core", "icon": "menu_book"},
]


def _resolve(rel: str) -> Path | None:
    p = (REPO_ROOT / rel).resolve()
    try:
        p.relative_to(REPO_ROOT.resolve())
    except ValueError:
        return None
    if p.suffix.lower() != ".md" or not p.is_file():
        return None
    return p


def list_reports() -> list[dict]:
    out: list[dict] = []
    for entry in _REGISTRY:
        p = _resolve(entry["file"])
        if p is None:
            continue
        out.append({**entry, "size_kb": round(p.stat().st_size / 1024, 1),
                    "available": True})
    return out


def get_markdown(report_id: str) -> tuple[str, str] | None:
    """Return (title, markdown) for a registry id, else None."""
    entry = next((e for e in _REGISTRY if e["id"] == report_id), None)
    if entry is None:
        return None
    p = _resolve(entry["file"])
    if p is None:
        return None
    return entry["title"], p.read_text(encoding="utf-8", errors="replace")
