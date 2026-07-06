"""Branded bilingual PDF export (ReportLab).

Arabic is shaped with `arabic-reshaper` + `python-bidi` and rendered with an
Arabic-capable TrueType font (a Windows system font is registered at runtime, so
no font file needs to ship). English + Arabic sections, branded cover.
"""

from __future__ import annotations

from pathlib import Path

# Subsurface Command tokens
BG_DEEP = "#0A0E14"
AMBER = "#F5A623"
MARINE = "#2E86AB"
TEXT = "#1A2530"

_ARABIC_FONT_CANDIDATES = [
    r"C:\Windows\Fonts\tahoma.ttf",
    r"C:\Windows\Fonts\arial.ttf",
    r"C:\Windows\Fonts\segoeui.ttf",
    r"C:\Windows\Fonts\trado.ttf",   # Traditional Arabic
]


def _register_arabic_font() -> str:
    from reportlab.pdfbase import pdfmetrics
    from reportlab.pdfbase.ttfonts import TTFont
    for path in _ARABIC_FONT_CANDIDATES:
        if Path(path).exists():
            try:
                pdfmetrics.registerFont(TTFont("ArabicFont", path))
                return "ArabicFont"
            except Exception:
                continue
    return "Helvetica"  # last resort (Arabic may not shape, but PDF still builds)


def _shape_arabic(text: str) -> str:
    try:
        import arabic_reshaper
        from bidi.algorithm import get_display
        return get_display(arabic_reshaper.reshape(text))
    except Exception:
        return text


def build_pdf(out_path: str | Path, en_md: str, ar_md: str, project: str,
              figures: list[str] | None = None, stats: dict | None = None) -> Path:
    """Render a branded EN+AR PDF. Returns the output path."""
    from reportlab.lib.enums import TA_RIGHT
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
    from reportlab.lib.units import cm
    from reportlab.lib import colors
    from reportlab.platypus import (Image, PageBreak, Paragraph, SimpleDocTemplate, Spacer)

    out_path = Path(out_path)
    ar_font = _register_arabic_font()
    styles = getSampleStyleSheet()

    h_cover = ParagraphStyle("cover", parent=styles["Title"], fontSize=28,
                             textColor=colors.HexColor(AMBER))
    h_en = ParagraphStyle("h_en", parent=styles["Heading2"], textColor=colors.HexColor(MARINE))
    body_en = ParagraphStyle("body_en", parent=styles["BodyText"], fontSize=10, leading=15)
    h_ar = ParagraphStyle("h_ar", parent=styles["Heading2"], fontName=ar_font,
                          alignment=TA_RIGHT, textColor=colors.HexColor(MARINE))
    body_ar = ParagraphStyle("body_ar", parent=styles["BodyText"], fontName=ar_font,
                            fontSize=11, leading=18, alignment=TA_RIGHT)

    story: list = []
    story.append(Spacer(1, 4 * cm))
    story.append(Paragraph(project, h_cover))
    story.append(Paragraph("3D Seismic Fault Detection — Interpretation Report", h_en))
    if stats:
        story.append(Spacer(1, 0.5 * cm))
        story.append(Paragraph(
            f"Threshold {stats.get('threshold','—')} · "
            f"Fault fraction {100*stats.get('fault_voxel_fraction',0):.2f}% · "
            f"{stats.get('component_count','—')} fault bodies", body_en))
    for fig in (figures or [])[:2]:
        if Path(fig).exists():
            story.append(Spacer(1, 0.6 * cm))
            story.append(Image(fig, width=15 * cm, height=8 * cm, kind="proportional"))
    story.append(PageBreak())

    # English section
    for line in en_md.splitlines():
        if line.startswith("# "):
            story.append(Paragraph(line[2:], styles["Title"]))
        elif line.startswith("## "):
            story.append(Paragraph(line[3:], h_en))
        elif line.strip():
            story.append(Paragraph(line.replace("- ", "• "), body_en))
        else:
            story.append(Spacer(1, 0.2 * cm))
    story.append(PageBreak())

    # Arabic section (RTL, shaped)
    for line in ar_md.splitlines():
        if line.startswith("# "):
            story.append(Paragraph(_shape_arabic(line[2:]), h_ar))
        elif line.startswith("## "):
            story.append(Paragraph(_shape_arabic(line[3:]), h_ar))
        elif line.strip():
            story.append(Paragraph(_shape_arabic(line.replace("- ", "• ")), body_ar))
        else:
            story.append(Spacer(1, 0.2 * cm))

    doc = SimpleDocTemplate(str(out_path), pagesize=A4,
                            leftMargin=2 * cm, rightMargin=2 * cm,
                            topMargin=2 * cm, bottomMargin=2 * cm)
    doc.build(story)
    return out_path
