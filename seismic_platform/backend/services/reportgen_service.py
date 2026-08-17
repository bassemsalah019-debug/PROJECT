"""Automated report generation: Executive Summary / Technical Report in
Markdown, HTML, PDF (reportlab) and PPTX (python-pptx).

Content is assembled from REAL data (project metrics, the job's prediction stats,
fault geometry, prospects, figures). Narrative prose is drafted by the configured
LLM when available, otherwise a deterministic on-brand template is used.
"""

from __future__ import annotations

import io
from pathlib import Path

from ..settings import COLOR_SEMANTICS, PROJECT
from . import datasets_service, faultstats_service, inference_service, llm_service, prospect_service

GREEN = "#00e676"


def _section(title, paragraphs=None, metrics=None, table=None, figure=None, note=None):
    return {"title": title, "paragraphs": paragraphs or [], "metrics": metrics or [],
            "table": table, "figure": figure, "note": note}


def _narrative(instruction: str, facts: str, fallback: str) -> str:
    cfg = llm_service.get_config()
    if cfg["provider"] != "offline" and cfg["has_key"]:
        try:
            res = llm_service.answer(instruction, [{"source": "facts", "heading": "", "text": facts}])
            if res.get("text"):
                return res["text"]
        except Exception:
            pass
    return fallback


def _gather(job_id: str | None) -> dict:
    proj = datasets_service.project_statistics()
    m = PROJECT["metrics"]
    data = {"project": proj, "metrics": m, "job": None, "faultstats": None, "prospects": None}
    if job_id and inference_service.has_result(job_id):
        meta = inference_service.load_meta(job_id) or {}
        data["job"] = {"shape": meta.get("shape"), "stats": meta.get("stats", {}),
                       "device": meta.get("device"), "runtime_s": meta.get("runtime_s")}
        try:
            data["faultstats"] = faultstats_service.compute(job_id)
        except Exception:
            pass
        try:
            data["prospects"] = prospect_service.compute(job_id)
        except Exception:
            pass
    return data


def build_sections(doc: str, job_id: str | None) -> tuple[str, list[dict]]:
    d = _gather(job_id)
    m = d["metrics"]
    fig = d["project"]["figures"]
    metrics_tbl = {
        "headers": ["Metric", "Value"],
        "rows": [["Validation F1", m["val_f1"]], ["Synthetic Test F1", m["synthetic_test_f1"]],
                 ["Tuned F1", m["tuned_f1"]], ["F3 coherent fraction", m["f3_coherent_fraction"]],
                 ["Penobscot coherent fraction", m["penobscot_coherent_fraction"]],
                 ["Best epoch", PROJECT["epoch"]], ["Parameters", f"{PROJECT['params_million']}M"]],
    }
    job_note = ""
    if d["job"]:
        s = d["job"]["stats"]
        job_note = (f"Current prediction on a {('×'.join(map(str, d['job']['shape'])))} volume: "
                    f"{s.get('fault_voxel_count', 0):,} fault voxels across {s.get('component_count', 0)} "
                    f"coherent components"
                    + (f", ground-truth F1 {s['ground_truth_f1']}" if s.get("ground_truth_f1") is not None else "")
                    + f" ({d['job']['runtime_s']}s on {d['job']['device']}).")

    if doc == "executive":
        title = "SeismicDetect AI — Executive Summary"
        overview = _narrative(
            "Write a 3-sentence executive overview for non-technical managers of this seismic fault-detection system.",
            f"3D U-Net, synthetic-only training, zero-shot to real surveys. Val F1 {m['val_f1']}, tuned {m['tuned_f1']}. "
            f"F3 coherent {m['f3_coherent_fraction']}, Penobscot {m['penobscot_coherent_fraction']}.",
            (f"SeismicDetect AI automatically maps subsurface faults in 3D seismic volumes using a deep "
             f"3D U-Net. Trained purely on synthetic data, it generalizes zero-shot to real surveys, reaching "
             f"a tuned F1 of {m['tuned_f1']} and producing structurally coherent fault networks on the F3 "
             f"({m['f3_coherent_fraction']:.0%}) and Penobscot ({m['penobscot_coherent_fraction']:.0%}) fields. "
             f"It reduces manual interpretation effort while keeping a geologist in the loop."))
        sections = [
            _section("Overview", [overview]),
            _section("Headline Results", [job_note] if job_note else [], metrics=None, table=metrics_tbl,
                     figure=fig.get("test_metrics_bar")),
            _section("Bottom Line", [
                "The model meets its published target and demonstrates real-world generalization without any "
                "labeled field data. Prospect and fault-statistics modules turn the probability volume into "
                "decision-ready structural insight — always presented as AI-assisted interpretation for expert review."]),
        ]
        return title, sections

    # technical
    title = "SeismicDetect AI — Technical Report"
    sections = [
        _section("1. Methodology", [
            f"Architecture: plain 3D U-Net (FaultSeg3D reproduction), {PROJECT['params_million']}M parameters, "
            f"no attention gates and no dropout. Trained on {PROJECT['training']['dataset']} and applied "
            f"{PROJECT['training']['regime'].lower()}. Inference uses {PROJECT['training']['patch']} with a "
            "VRAM-safe sliding window."]),
        _section("2. Quantitative Results", [job_note] if job_note else [], table=metrics_tbl,
                 figure=fig.get("training_curves")),
    ]
    if d["faultstats"]:
        fsum = d["faultstats"]["summary"]
        sections.append(_section("3. Fault Geometry", [
            f"Connected-component analysis (26-neighbour) found {fsum['component_count']} components "
            f"({fsum['coherent_component_count']} coherent), fault fraction {fsum['fault_fraction_pct']}%. "
            f"Mean strike/dip {fsum['mean_strike_deg']}°/{fsum['mean_dip_deg']}°, total surface area "
            f"{fsum['total_surface_area_vox2']:,} vox²."],
            table={"headers": ["ID", "Voxels", "Length", "Strike", "Dip", "Conf"],
                   "rows": [[c["id"], f"{c['voxels']:,}", c["length_vox"], f"{c['strike_deg']}°",
                             f"{c['dip_deg']}°", c["mean_confidence"]] for c in d["faultstats"]["components"][:8]]}))
    if d["prospects"] and d["prospects"]["prospects"]:
        sections.append(_section("4. Prospect Intelligence", [d["prospects"]["disclaimer"]],
            table={"headers": ["Prospect", "Type", "Tier", "Score", "Seal", "Dip"],
                   "rows": [[p["id"], p["type"], p["confidence_tier"], p["score"], p["sealing_likelihood"],
                             f"{p['dip_deg']}°"] for p in d["prospects"]["prospects"]]}))
    sections.append(_section("5. Generalization", [
        f"Applied zero-shot to two independent real surveys. Structural coherence — the fraction of fault "
        f"voxels forming components ≥50 voxels — reached {m['f3_coherent_fraction']} on F3 and "
        f"{m['penobscot_coherent_fraction']} on Penobscot, evidencing genuine transfer.",
        "Note: real surveys are unlabeled, so quality is measured by coherence rather than a labeled F1. "
        "Thebe is referenced in the design but has no local evaluation in this build."],
        figure=fig.get("generalization")))
    return title, sections


# --------------------------------------------------------------------------- #
# Renderers
# --------------------------------------------------------------------------- #
def to_markdown(title: str, sections: list[dict]) -> str:
    out = [f"# {title}", ""]
    for s in sections:
        out.append(f"## {s['title']}")
        for p in s["paragraphs"]:
            out.append(p + "\n")
        if s["table"]:
            out.append("| " + " | ".join(map(str, s["table"]["headers"])) + " |")
            out.append("| " + " | ".join(["---"] * len(s["table"]["headers"])) + " |")
            for row in s["table"]["rows"]:
                out.append("| " + " | ".join(map(str, row)) + " |")
            out.append("")
        if s["note"]:
            out.append(f"> {s['note']}\n")
    out.append(f"\n_Generated by SeismicDetect AI · epoch {PROJECT['epoch']} · inference-only._")
    return "\n".join(out)


def to_html(title: str, sections: list[dict]) -> str:
    body = [f"<h1>{title}</h1>"]
    for s in sections:
        body.append(f"<h2>{s['title']}</h2>")
        for p in s["paragraphs"]:
            body.append(f"<p>{p}</p>")
        if s["figure"] and Path(str(_fig_path(s['figure']) or '')).exists():
            body.append(f'<img src="{s["figure"]}" style="max-width:100%;border-radius:8px;margin:12px 0"/>')
        if s["table"]:
            body.append("<table><thead><tr>" + "".join(f"<th>{h}</th>" for h in s["table"]["headers"]) + "</tr></thead><tbody>")
            for row in s["table"]["rows"]:
                body.append("<tr>" + "".join(f"<td>{c}</td>" for c in row) + "</tr>")
            body.append("</tbody></table>")
    style = ("body{background:#0d150e;color:#dbe5d9;font-family:Inter,system-ui,sans-serif;max-width:860px;margin:40px auto;padding:0 24px}"
             f"h1{{color:{GREEN}}}h2{{color:#75ff9e;border-bottom:1px solid #ffffff20;padding-bottom:6px;margin-top:28px}}"
             "table{border-collapse:collapse;width:100%;margin:12px 0}th,td{border:1px solid #ffffff20;padding:6px 10px;text-align:left;font-size:13px}"
             f"th{{background:{GREEN}15;color:#dbe5d9}}p{{line-height:1.7;color:#bacbb9}}")
    return f"<!doctype html><html><head><meta charset='utf-8'><title>{title}</title><style>{style}</style></head><body>{''.join(body)}</body></html>"


def _fig_path(url: str):
    if not url:
        return None
    return datasets_service.figure_path(url.rsplit("/", 1)[-1])


def to_pdf(title: str, sections: list[dict]) -> bytes:
    from reportlab.lib import colors
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
    from reportlab.lib.units import mm
    from reportlab.platypus import Image, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

    buf = io.BytesIO()
    doc = SimpleDocTemplate(buf, pagesize=A4, topMargin=20 * mm, bottomMargin=18 * mm)
    ss = getSampleStyleSheet()
    h1 = ParagraphStyle("h1", parent=ss["Title"], textColor=colors.HexColor("#00994b"), fontSize=20)
    h2 = ParagraphStyle("h2", parent=ss["Heading2"], textColor=colors.HexColor("#00994b"))
    body = ParagraphStyle("body", parent=ss["BodyText"], fontSize=10, leading=15)
    flow = [Paragraph(title, h1), Spacer(1, 6 * mm)]
    for s in sections:
        flow.append(Paragraph(s["title"], h2))
        for p in s["paragraphs"]:
            flow.append(Paragraph(p, body)); flow.append(Spacer(1, 2 * mm))
        fp = _fig_path(s.get("figure"))
        if fp and fp.exists():
            try:
                flow.append(Image(str(fp), width=150 * mm, height=90 * mm, kind="proportional")); flow.append(Spacer(1, 3 * mm))
            except Exception:
                pass
        if s["table"]:
            data = [s["table"]["headers"]] + [[str(c) for c in r] for r in s["table"]["rows"]]
            t = Table(data, hAlign="LEFT")
            t.setStyle(TableStyle([
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#d8f5e4")),
                ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#9bbfa8")),
                ("FONTSIZE", (0, 0), (-1, -1), 8), ("BOTTOMPADDING", (0, 0), (-1, -1), 4)]))
            flow.append(t); flow.append(Spacer(1, 4 * mm))
    flow.append(Spacer(1, 6 * mm))
    flow.append(Paragraph(f"<i>Generated by SeismicDetect AI · epoch {PROJECT['epoch']} · inference-only.</i>", body))
    doc.build(flow)
    return buf.getvalue()


def to_pptx(title: str, sections: list[dict]) -> bytes:
    from pptx import Presentation
    from pptx.dml.color import RGBColor
    from pptx.util import Inches, Pt

    prs = Presentation()
    prs.slide_width, prs.slide_height = Inches(13.333), Inches(7.5)
    dark, green = RGBColor(0x0D, 0x15, 0x0E), RGBColor(0x00, 0xE6, 0x76)

    def _bg(slide):
        slide.background.fill.solid(); slide.background.fill.fore_color.rgb = dark

    title_slide = prs.slides.add_slide(prs.slide_layouts[6]); _bg(title_slide)
    tb = title_slide.shapes.add_textbox(Inches(0.8), Inches(3), Inches(11.7), Inches(1.5)).text_frame
    tb.text = title; tb.paragraphs[0].font.size = Pt(40); tb.paragraphs[0].font.bold = True; tb.paragraphs[0].font.color.rgb = green
    sub = title_slide.shapes.add_textbox(Inches(0.8), Inches(4.3), Inches(11.7), Inches(1)).text_frame
    sub.text = f"3D U-Net · epoch {PROJECT['epoch']} · inference-only"; sub.paragraphs[0].font.size = Pt(16); sub.paragraphs[0].font.color.rgb = RGBColor(0xBA, 0xCB, 0xB9)

    for s in sections:
        slide = prs.slides.add_slide(prs.slide_layouts[6]); _bg(slide)
        h = slide.shapes.add_textbox(Inches(0.6), Inches(0.4), Inches(12), Inches(0.9)).text_frame
        h.text = s["title"]; h.paragraphs[0].font.size = Pt(28); h.paragraphs[0].font.bold = True; h.paragraphs[0].font.color.rgb = green
        body = slide.shapes.add_textbox(Inches(0.6), Inches(1.4), Inches(7.2), Inches(5.5)).text_frame; body.word_wrap = True
        first = True
        for p in s["paragraphs"]:
            para = body.paragraphs[0] if first else body.add_paragraph(); first = False
            para.text = p; para.font.size = Pt(13); para.font.color.rgb = RGBColor(0xDB, 0xE5, 0xD9); para.space_after = Pt(8)
        if s["table"]:
            rows = s["table"]["rows"][:8]
            para = body.add_paragraph(); para.text = ""
            for r in [s["table"]["headers"]] + rows:
                pr = body.add_paragraph(); pr.text = "  ".join(str(c) for c in r); pr.font.size = Pt(11)
                pr.font.color.rgb = green if r is s["table"]["headers"] else RGBColor(0xBA, 0xCB, 0xB9)
        fp = _fig_path(s.get("figure"))
        if fp and fp.exists():
            try:
                slide.shapes.add_picture(str(fp), Inches(8.0), Inches(1.5), width=Inches(4.8))
            except Exception:
                pass
    out = io.BytesIO(); prs.save(out); return out.getvalue()


RENDERERS = {"md": ("text/markdown", to_markdown), "html": ("text/html", to_html),
             "pdf": ("application/pdf", to_pdf), "pptx": ("application/vnd.openxmlformats-officedocument.presentationml.presentation", to_pptx)}


def generate(doc: str, fmt: str, job_id: str | None):
    title, sections = build_sections(doc if doc in ("executive", "technical") else "executive", job_id)
    media, fn = RENDERERS[fmt]
    return media, fn(title, sections)
