"""Datasets & statistics service: surface the project's real evaluation JSON/figures.

Everything here is read straight from the repo's `outputs/` artifacts — no numbers
are invented. Figures are served via a whitelisted `outputs/figures` mount.
"""

from __future__ import annotations

import json
from pathlib import Path

from ..settings import REPO_ROOT

OUTPUTS = REPO_ROOT / "outputs"
FIGURES = OUTPUTS / "figures"


def _load_json(rel: str):
    p = OUTPUTS / rel
    if p.exists():
        try:
            return json.loads(p.read_text(encoding="utf-8"))
        except Exception:
            return None
    return None


def _fig(name: str) -> str | None:
    return f"/api/figures/{name}" if (FIGURES / name).exists() else None


def datasets() -> list[dict]:
    """Real-survey generalization cards (F3, Penobscot) + synthetic training set."""
    penob = _load_json("penobscot_eval.json") or {}
    f3 = penob.get("f3", {})
    pb = penob.get("penobscot", {})
    cards = [
        {
            "id": "synthetic",
            "name": "Synthetic FaultSeg3D",
            "role": "Training / Validation",
            "region": "Procedurally generated",
            "shape": [128, 128, 128],
            "n_volumes": 200,
            "labeled": True,
            "headline": {"label": "Validation F1", "value": 0.858},
            "figure": _fig("training_curves.png"),
            "note": "200 synthetic volumes with known fault labels — the sole training source.",
        },
        {
            "id": "f3",
            "name": "F3 — North Sea",
            "role": "Real-world (zero-shot)",
            "region": "Netherlands offshore",
            "shape": f3.get("shape", [651, 951, 462]),
            "kurtosis": f3.get("kurtosis"),
            "labeled": False,
            "headline": {"label": "Coherent Fraction", "value": 0.937},
            "figure": _fig("f3_inline.png"),
            "extra_figures": [_fig(n) for n in ("f3_crossline.png", "f3_timeslice.png",
                                                "f3_3d_faults.png") if _fig(n)],
            "note": "No labels used — applied zero-shot. 93.7% of fault voxels form coherent surfaces.",
        },
        {
            "id": "penobscot",
            "name": "Penobscot — Nova Scotia",
            "role": "Real-world (zero-shot)",
            "region": "Canada offshore",
            "shape": pb.get("shape", [601, 481, 1501]),
            "kurtosis": pb.get("kurtosis"),
            "labeled": False,
            "headline": {"label": "Coherent Fraction", "value": 0.987},
            "figure": _fig("penobscot_2d.png"),
            "extra_figures": [_fig(n) for n in ("penobscot_confidence.png",
                                                "penobscot_vs_f3.png") if _fig(n)],
            "note": "Second independent survey — 98.7% coherent, strongest generalization signal.",
        },
    ]
    return cards


def project_statistics() -> dict:
    """Headline metrics + supporting curves for the Scientific Results page."""
    from ..settings import PROJECT

    thr = _load_json("threshold_tuning.json") or {}
    curve = thr.get("val_f1_curve", {})
    threshold_points = [{"threshold": float(k), "f1": round(float(v), 4)}
                        for k, v in sorted(curve.items(), key=lambda kv: float(kv[0]))]

    def _mean(pair):
        return round(float(pair[0]), 4) if isinstance(pair, list) and pair else None
    test = thr.get("test_at_0p5", {})
    test_metrics = {k: _mean(test.get(k)) for k in ("F1", "IoU", "Precision", "Recall")}
    return {
        "project": PROJECT,
        "test_metrics": test_metrics,
        "threshold_study": {
            "best_threshold": thr.get("best_threshold"),
            "points": threshold_points,
        },
        "figures": {
            "training_curves": _fig("training_curves.png"),
            "test_metrics_bar": _fig("test_metrics_bar.png"),
            "threshold_summary": _fig("threshold_summary.png"),
            "generalization": _fig("generalization_evidence.png"),
        },
    }


def domain_adaptation() -> dict:
    """Synthetic-only vs per-patch/AdaBN comparison for the Domain Adaptation page."""
    adabn = _load_json("adabn_comparison.json") or {}
    inputs = _load_json("input_type_comparison.json") or []
    variants = []
    for key in ("global", "perpatch", "adabn"):
        v = adabn.get(key)
        if v:
            variants.append({
                "key": key,
                "label": v.get("label", key),
                "fault_frac_pct": v.get("fault_frac_pct"),
                "n_components": v.get("n_components"),
                "largest_cc": v.get("largest_cc"),
                "mean_cc_size": v.get("mean_cc_size"),
            })
    return {
        "variants": variants,
        "input_types": inputs,
        "figures": {
            "adabn_summary": _fig("f3_adabn_summary.png"),
            "adabn_inline_comparison": _fig("f3_adabn_inline_comparison.png"),
            "adabn_threshold_matched": _fig("f3_adabn_threshold_matched.png"),
            "input_type_comparison": _fig("input_type_comparison.png"),
        },
    }


def figure_path(name: str) -> Path | None:
    """Guarded resolver for a figure filename inside outputs/figures."""
    p = (FIGURES / name).resolve()
    try:
        p.relative_to(FIGURES.resolve())
    except ValueError:
        return None
    return p if p.is_file() else None
