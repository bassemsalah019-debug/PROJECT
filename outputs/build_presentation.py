#!/usr/bin/env python3
"""
Seismic Fault Detection — Graduation Project Presentation Builder
Generates a professional, dark-themed PPTX with real project figures and data.
"""

import os
import sys
import numpy as np
from pathlib import Path
from pptx import Presentation
from pptx.util import Inches, Pt, Emu
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.enum.shapes import MSO_SHAPE

# ── Paths ──────────────────────────────────────────────────────────────────
PROJECT = Path(r"D:\ME\Projects 2026\Gradution Projects\updated\hermes\seismic_fault_detection")
FIGURES = PROJECT / "outputs" / "figures"
DIAGRAMS = PROJECT / "outputs" / "presentation_figures"
OUTPUT = PROJECT / "outputs" / "Seismic_Fault_Detection_Presentation.pptx"

# ── Color Palette (Dark Professional Theme) ────────────────────────────────
BG_DARK     = RGBColor(0x0F, 0x0F, 0x23)   # Deep navy
BG_CARD     = RGBColor(0x1A, 0x1A, 0x3E)   # Card background
ACCENT_BLUE = RGBColor(0x00, 0xD2, 0xFF)   # Cyan accent
ACCENT_TEAL = RGBColor(0x00, 0xFF, 0x88)   # Teal accent
ACCENT_GOLD = RGBColor(0xFF, 0xD7, 0x00)   # Gold accent
TEXT_WHITE  = RGBColor(0xFF, 0xFF, 0xFF)
TEXT_LIGHT  = RGBColor(0xCC, 0xCC, 0xDD)
TEXT_DIM    = RGBColor(0x88, 0x88, 0xAA)
RED_WARN    = RGBColor(0xFF, 0x44, 0x44)
GREEN_OK    = RGBColor(0x44, 0xFF, 0x88)
ORANGE      = RGBColor(0xFF, 0x88, 0x00)

SLIDE_W = Inches(13.333)
SLIDE_H = Inches(7.5)

# ── Helpers ────────────────────────────────────────────────────────────────
prs = Presentation()
prs.slide_width  = SLIDE_W
prs.slide_height = SLIDE_H

def _set_bg(slide, color=BG_DARK):
    bg = slide.background
    fill = bg.fill
    fill.solid()
    fill.fore_color.rgb = color

def _add_shape(slide, left, top, width, height, fill_color=None, line_color=None, line_width=None):
    shape = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, left, top, width, height)
    shape.fill.background()
    if fill_color:
        shape.fill.solid()
        shape.fill.fore_color.rgb = fill_color
    if line_color:
        shape.line.color.rgb = line_color
        shape.line.width = Pt(line_width or 1)
    else:
        shape.line.fill.background()
    return shape

def _add_text(slide, left, top, width, height, text, font_size=18, color=TEXT_WHITE,
              bold=False, alignment=PP_ALIGN.LEFT, font_name="Segoe UI"):
    txBox = slide.shapes.add_textbox(left, top, width, height)
    tf = txBox.text_frame
    tf.word_wrap = True
    p = tf.paragraphs[0]
    p.text = text
    p.font.size = Pt(font_size)
    p.font.color.rgb = color
    p.font.bold = bold
    p.font.name = font_name
    p.alignment = alignment
    return txBox

def _add_multiline(slide, left, top, width, height, lines, default_size=16, default_color=TEXT_LIGHT):
    """lines = [(text, size, color, bold), ...]"""
    txBox = slide.shapes.add_textbox(left, top, width, height)
    tf = txBox.text_frame
    tf.word_wrap = True
    for i, item in enumerate(lines):
        if isinstance(item, str):
            txt, sz, clr, bld = item, default_size, default_color, False
        else:
            txt = item[0]
            sz = item[1] if len(item) > 1 else default_size
            clr = item[2] if len(item) > 2 else default_color
            bld = item[3] if len(item) > 3 else False
        if i == 0:
            p = tf.paragraphs[0]
        else:
            p = tf.add_paragraph()
        p.text = txt
        p.font.size = Pt(sz)
        p.font.color.rgb = clr
        p.font.bold = bld
        p.font.name = "Segoe UI"
        p.space_after = Pt(4)
    return txBox

def _add_image(slide, img_path, left, top, width=None, height=None):
    if not Path(img_path).exists():
        _add_text(slide, left, top, width or Inches(4), height or Inches(3),
                  f"[Image not found: {Path(img_path).name}]", 12, TEXT_DIM)
        return
    kwargs = {}
    if width:  kwargs['width'] = width
    if height: kwargs['height'] = height
    slide.shapes.add_picture(str(img_path), left, top, **kwargs)

def _accent_line(slide, left, top, width, color=ACCENT_BLUE):
    shape = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, left, top, width, Pt(3))
    shape.fill.solid()
    shape.fill.fore_color.rgb = color
    shape.line.fill.background()

def _section_header(slide, number, title, subtitle=""):
    _set_bg(slide)
    # Accent bar at top
    _accent_line(slide, Inches(0), Inches(0), SLIDE_W, ACCENT_BLUE)
    # Number badge
    _add_text(slide, Inches(0.8), Inches(1.5), Inches(1.5), Inches(1.5),
              f"{number:02d}", 72, ACCENT_BLUE, bold=True)
    # Title
    _add_text(slide, Inches(2.5), Inches(1.8), Inches(9), Inches(1.2),
              title, 40, TEXT_WHITE, bold=True)
    # Subtitle
    if subtitle:
        _add_text(slide, Inches(2.5), Inches(3.2), Inches(9), Inches(1),
                  subtitle, 20, TEXT_DIM)
    # Bottom accent
    _accent_line(slide, Inches(2.5), Inches(3.0), Inches(3), ACCENT_TEAL)

def _add_table(slide, left, top, rows, cols, data, col_widths=None):
    """data = list of lists, first row is header"""
    table_shape = slide.shapes.add_table(rows, cols, left, top,
                                          sum(col_widths) if col_widths else Inches(8),
                                          Inches(0.4 * rows))
    table = table_shape.table
    if col_widths:
        for i, w in enumerate(col_widths):
            table.columns[i].width = w
    for r in range(rows):
        for c in range(cols):
            cell = table.cell(r, c)
            cell.text = str(data[r][c])
            for p in cell.text_frame.paragraphs:
                p.font.size = Pt(11)
                p.font.name = "Segoe UI"
                p.alignment = PP_ALIGN.CENTER
                if r == 0:
                    p.font.bold = True
                    p.font.color.rgb = ACCENT_BLUE
                else:
                    p.font.color.rgb = TEXT_LIGHT
            # Cell fill
            cell.fill.solid()
            cell.fill.fore_color.rgb = BG_CARD if r % 2 == 0 else RGBColor(0x14, 0x14, 0x30)
    return table_shape


# ═══════════════════════════════════════════════════════════════════════════
#  SLIDE 1: Title Slide
# ═══════════════════════════════════════════════════════════════════════════
slide = prs.slides.add_slide(prs.slide_layouts[6])  # blank
_set_bg(slide)
_accent_line(slide, Inches(0), Inches(0), SLIDE_W, ACCENT_BLUE)
_accent_line(slide, Inches(0), SLIDE_H - Pt(3), SLIDE_W, ACCENT_TEAL)

_add_text(slide, Inches(0.8), Inches(0.8), Inches(11), Inches(0.6),
          "GRADUATION PROJECT", 16, ACCENT_TEAL, bold=True)
_add_text(slide, Inches(0.8), Inches(1.5), Inches(11), Inches(2),
          "Seismic Fault Detection", 54, TEXT_WHITE, bold=True)
_add_text(slide, Inches(0.8), Inches(3.0), Inches(11), Inches(1.2),
          "Faithful Reproduction and Honest Evaluation of\nDeep-Learning Methods for Seismic Fault Interpretation",
          22, TEXT_LIGHT)

_accent_line(slide, Inches(0.8), Inches(4.4), Inches(4), ACCENT_GOLD)

_add_multiline(slide, Inches(0.8), Inches(4.8), Inches(6), Inches(2), [
    ("3D U-Net · FaultSeg3D · Synthetic-to-Real Transfer", 16, ACCENT_BLUE, True),
    ("", 8),
    ("F1 Score: 0.877 (Synthetic)  |  Coherent Fraction: 0.937 (F3) · 0.987 (Penobscot)", 14, TEXT_LIGHT),
    ("", 8),
    ("Hazem Shokr  ·  Egypt University of Informatics  ·  2026", 14, TEXT_DIM),
])

# Logo/badge area
badge = _add_shape(slide, Inches(9), Inches(1.2), Inches(3.5), Inches(4.5), BG_CARD, ACCENT_BLUE, 1)
_add_text(slide, Inches(9.2), Inches(1.5), Inches(3.1), Inches(0.5),
          "PROJECT HIGHLIGHTS", 14, ACCENT_BLUE, bold=True, alignment=PP_ALIGN.CENTER)
_add_multiline(slide, Inches(9.2), Inches(2.2), Inches(3.1), Inches(3), [
    ("🔬  3D Semantic Segmentation", 13, TEXT_LIGHT),
    ("🧊  6.47M Parameters", 13, TEXT_LIGHT),
    ("📊  Test F1 = 0.877", 13, GREEN_OK, True),
    ("🌍  Zero-shot to F3 & Penobscot", 13, TEXT_LIGHT),
    ("⚡  ~24s per full survey", 13, TEXT_LIGHT),
    ("🎯  Reproduce → Evaluate → Deploy", 13, ACCENT_GOLD, True),
], default_size=13)


# ═══════════════════════════════════════════════════════════════════════════
#  SLIDE 2: Table of Contents / Outline
# ═══════════════════════════════════════════════════════════════════════════
slide = prs.slides.add_slide(prs.slide_layouts[6])
_set_bg(slide)
_accent_line(slide, Inches(0), Inches(0), SLIDE_W, ACCENT_BLUE)
_add_text(slide, Inches(0.8), Inches(0.4), Inches(11), Inches(0.8),
          "PRESENTATION OUTLINE", 36, TEXT_WHITE, bold=True)
_accent_line(slide, Inches(0.8), Inches(1.2), Inches(3), ACCENT_TEAL)

parts = [
    ("PART I", "Petroleum & Geology Fundamentals", "Motivation · Petroleum System · Faults · Seismic Survey · Interpretation", ACCENT_BLUE),
    ("PART II", "Deep Learning Foundations", "CNNs · U-Net / 3D U-Net · Loss Functions · Transfer Learning · Domain Gap", ACCENT_TEAL),
    ("PART III", "Project Implementation", "Pipeline · Data · Architecture · Training · Inference · Evaluation", ACCENT_GOLD),
    ("PART IV", "Results & Discussion", "Synthetic Results · Real-World Transfer · AdaBN Failure · Threshold Analysis", GREEN_OK),
    ("PART V", "Conclusions & Future Work", "Key Findings · Contributions · Deployment · Future Directions", ORANGE),
]
for i, (part, title, desc, color) in enumerate(parts):
    y = Inches(1.8) + Inches(i * 1.05)
    _add_shape(slide, Inches(0.8), y, Inches(0.08), Inches(0.8), color)
    _add_text(slide, Inches(1.1), y, Inches(2), Inches(0.4), part, 14, color, bold=True)
    _add_text(slide, Inches(1.1), y + Inches(0.35), Inches(10), Inches(0.4), title, 20, TEXT_WHITE, bold=True)
    _add_text(slide, Inches(3.5), y + Inches(0.35), Inches(8), Inches(0.4), desc, 13, TEXT_DIM)


# ═══════════════════════════════════════════════════════════════════════════
#  SLIDE 3: Project Overview
# ═══════════════════════════════════════════════════════════════════════════
slide = prs.slides.add_slide(prs.slide_layouts[6])
_set_bg(slide)
_section_header(slide, 1, "Project Overview",
                "Why AI for Seismic Fault Detection?")

# Problem statement box
box = _add_shape(slide, Inches(0.8), Inches(4.5), Inches(5.5), Inches(2.5), BG_CARD, ACCENT_BLUE, 1)
_add_text(slide, Inches(1), Inches(4.7), Inches(5), Inches(0.4),
          "THE BUSINESS PROBLEM", 14, ACCENT_BLUE, bold=True)
_add_multiline(slide, Inches(1), Inches(5.2), Inches(5), Inches(1.8), [
    ("⏱  Manual interpretation: weeks per survey", 14, TEXT_LIGHT),
    ("👤  Subjective: different interpreters → different fault maps", 14, TEXT_LIGHT),
    ("💰  Expensive: requires rare, specialized expertise", 14, TEXT_LIGHT),
    ("🎯  Error-prone: may miss critical fault structures", 14, TEXT_LIGHT),
])

# Solution box
box2 = _add_shape(slide, Inches(6.8), Inches(4.5), Inches(5.7), Inches(2.5), BG_CARD, GREEN_OK, 1)
_add_text(slide, Inches(7), Inches(4.7), Inches(5.3), Inches(0.4),
          "THE AI SOLUTION", 14, GREEN_OK, bold=True)
_add_multiline(slide, Inches(7), Inches(5.2), Inches(5.3), Inches(1.8), [
    ("3D U-Net trained on synthetic data", 14, TEXT_LIGHT),
    ("Automatic fault probability map (voxel-wise)", 14, TEXT_LIGHT),
    ("Whole-volume inference in ~24 seconds", 14, TEXT_LIGHT),
    ("Zero-shot transfer to real surveys", 14, TEXT_LIGHT),
])


# ═══════════════════════════════════════════════════════════════════════════
#  SLIDE 4: Oil & Gas Value Chain
# ═══════════════════════════════════════════════════════════════════════════
slide = prs.slides.add_slide(prs.slide_layouts[6])
_set_bg(slide)
_section_header(slide, 2, "Oil & Gas Value Chain",
                "Where This Project Fits in Exploration")

# Three boxes for Upstream, Midstream, Downstream
for i, (title, items, color, highlight) in enumerate([
    ("UPSTREAM", "Exploration\nSeismic Surveys\nDrilling\nProduction", ACCENT_BLUE, True),
    ("MIDSTREAM", "Transportation\nPipelines\nTankers\nStorage", ACCENT_TEAL, False),
    ("DOWNSTREAM", "Refining\nMarketing\nPetrochemicals\nDistribution", TEXT_DIM, False),
]):
    x = Inches(0.8 + i * 4.2)
    bc = ACCENT_BLUE if highlight else BG_CARD
    box = _add_shape(slide, x, Inches(2.0), Inches(3.5), Inches(4.5),
                     BG_CARD, color, 2 if highlight else 1)
    _add_text(slide, x + Inches(0.2), Inches(2.2), Inches(3.1), Inches(0.5),
              title, 20, color, bold=True, alignment=PP_ALIGN.CENTER)
    _accent_line(slide, x + Inches(0.5), Inches(2.8), Inches(2.5), color)
    _add_multiline(slide, x + Inches(0.3), Inches(3.0), Inches(2.9), Inches(3), [
        (line, 16, TEXT_LIGHT if highlight else TEXT_DIM) for line in items.split('\n')
    ])
    if i < 2:
        _add_text(slide, x + Inches(3.5), Inches(3.8), Inches(0.7), Inches(0.5),
                  "→", 28, ACCENT_GOLD, bold=True, alignment=PP_ALIGN.CENTER)

# Highlight
_add_shape(slide, Inches(0.8), Inches(6.7), Inches(11.7), Inches(0.5), BG_CARD, ACCENT_GOLD, 1)
_add_text(slide, Inches(1), Inches(6.75), Inches(11), Inches(0.4),
          "★  This project operates in UPSTREAM → Exploration — identifying faults before drilling",
          14, ACCENT_GOLD, bold=True, alignment=PP_ALIGN.CENTER)


# ═══════════════════════════════════════════════════════════════════════════
#  SLIDE 5: Petroleum System
# ═══════════════════════════════════════════════════════════════════════════
slide = prs.slides.add_slide(prs.slide_layouts[6])
_set_bg(slide)
_section_header(slide, 3, "Petroleum System",
                "Four Essential Elements for Hydrocarbon Accumulation")

# Add the petroleum system diagram
_add_image(slide, DIAGRAMS / "petroleum_system.png",
           Inches(0.5), Inches(1.8), width=Inches(7), height=Inches(5))

# Legend/explanation on the right
box = _add_shape(slide, Inches(7.8), Inches(1.8), Inches(5), Inches(5.2), BG_CARD, ACCENT_BLUE, 1)
_add_multiline(slide, Inches(8), Inches(2.0), Inches(4.6), Inches(4.8), [
    ("Source Rock", 16, ACCENT_BLUE, True),
    ("Organic matter transformed into hydrocarbons", 12, TEXT_DIM),
    ("", 6),
    ("Migration", 16, ACCENT_TEAL, True),
    ("Buoyancy-driven movement through porous rock", 12, TEXT_DIM),
    ("", 6),
    ("Reservoir Rock", 16, GREEN_OK, True),
    ("Porous & permeable rock that stores oil/gas", 12, TEXT_DIM),
    ("", 6),
    ("Seal / Trap", 16, ACCENT_GOLD, True),
    ("Impermeable layer prevents further migration", 12, TEXT_DIM),
    ("", 6),
    ("★ Fault Trap", 16, RED_WARN, True),
    ("Fault itself creates the trap structure", 12, TEXT_DIM),
    ("→ This is why fault detection matters!", 13, ACCENT_GOLD, True),
])


# ═══════════════════════════════════════════════════════════════════════════
#  SLIDE 6: Structural Geology & Faults
# ═══════════════════════════════════════════════════════════════════════════
slide = prs.slides.add_slide(prs.slide_layouts[6])
_set_bg(slide)
_section_header(slide, 4, "Structural Geology & Faults",
                "What Are Faults and Why Are They Visible in Seismic Data?")

_add_image(slide, DIAGRAMS / "fault_geology.png",
           Inches(0.3), Inches(1.8), width=Inches(6.5), height=Inches(5))

box = _add_shape(slide, Inches(7.2), Inches(1.8), Inches(5.6), Inches(5.2), BG_CARD, ACCENT_BLUE, 1)
_add_text(slide, Inches(7.4), Inches(2.0), Inches(5.2), Inches(0.4),
          "FAULT CHARACTERISTICS IN SEISMIC DATA", 14, ACCENT_BLUE, bold=True)
_add_multiline(slide, Inches(7.4), Inches(2.6), Inches(5.2), Inches(4), [
    ("1. Reflector Discontinuity", 15, TEXT_WHITE, True),
    ("   Continuous layers appear suddenly \"cut\"", 12, TEXT_DIM),
    ("", 4),
    ("2. Vertical Offset (Throw)", 15, TEXT_WHITE, True),
    ("   Same layer at different depths on each side", 12, TEXT_DIM),
    ("", 4),
    ("3. Amplitude Discontinuity", 15, TEXT_WHITE, True),
    ("   Signal disruption along fault plane", 12, TEXT_DIM),
    ("", 4),
    ("4. Loss of Lateral Continuity", 15, TEXT_WHITE, True),
    ("   Measured by Coherence attribute", 12, TEXT_DIM),
    ("", 6),
    ("Challenge: < 1% of voxels are faults", 14, RED_WARN, True),
    ("→ Severe class imbalance in training", 13, TEXT_DIM),
])


# ═══════════════════════════════════════════════════════════════════════════
#  SLIDE 7: Seismic Survey & Acquisition
# ═══════════════════════════════════════════════════════════════════════════
slide = prs.slides.add_slide(prs.slide_layouts[6])
_set_bg(slide)
_section_header(slide, 5, "Seismic Survey & Acquisition",
                "How We \"See\" Underground Without Drilling")

_add_image(slide, DIAGRAMS / "seismic_acquisition.png",
           Inches(0.3), Inches(1.8), width=Inches(6.5), height=Inches(5))

# Physics explanation
box = _add_shape(slide, Inches(7.2), Inches(1.8), Inches(5.6), Inches(2.5), BG_CARD, ACCENT_TEAL, 1)
_add_text(slide, Inches(7.4), Inches(2.0), Inches(5.2), Inches(0.3),
          "KEY PHYSICS", 14, ACCENT_TEAL, bold=True)
_add_multiline(slide, Inches(7.4), Inches(2.4), Inches(5.2), Inches(1.8), [
    ("Acoustic Impedance:  Z = ρ × v", 16, ACCENT_BLUE, True),
    ("Reflection Coefficient:  R = (Z₂-Z₁)/(Z₂+Z₁)", 16, ACCENT_BLUE, True),
    ("", 4),
    ("Greater contrast → Stronger reflection", 13, TEXT_LIGHT),
    ("→ Brighter reflectors in seismic data", 13, TEXT_LIGHT),
])

# Processing note
box2 = _add_shape(slide, Inches(7.2), Inches(4.6), Inches(5.6), Inches(2.3), BG_CARD, ACCENT_GOLD, 1)
_add_text(slide, Inches(7.4), Inches(4.8), Inches(5.2), Inches(0.3),
          "SEISMIC PROCESSING", 14, ACCENT_GOLD, bold=True)
_add_multiline(slide, Inches(7.4), Inches(5.2), Inches(5.2), Inches(1.5), [
    ("Raw data → Migration → Interpretable volume", 14, TEXT_LIGHT),
    ("", 4),
    ("This project starts AFTER processing", 14, GREEN_OK, True),
    ("Input: migrated amplitude volume", 13, TEXT_DIM),
    ("Output: fault probability volume", 13, TEXT_DIM),
])


# ═══════════════════════════════════════════════════════════════════════════
#  SLIDE 8: The Seismic Cube
# ═══════════════════════════════════════════════════════════════════════════
slide = prs.slides.add_slide(prs.slide_layouts[6])
_set_bg(slide)
_section_header(slide, 6, "The 3D Seismic Volume",
                "From 2D Sections to 3D Data Cube")

_add_image(slide, DIAGRAMS / "seismic_cube.png",
           Inches(0.3), Inches(1.8), width=Inches(6), height=Inches(5))

# Terminology table
box = _add_shape(slide, Inches(6.8), Inches(1.8), Inches(6), Inches(5.2), BG_CARD, ACCENT_BLUE, 1)
_add_text(slide, Inches(7), Inches(2.0), Inches(5.6), Inches(0.4),
          "KEY TERMINOLOGY", 16, ACCENT_BLUE, bold=True)

terms = [
    ("Inline", "Vertical section along survey direction"),
    ("Crossline", "Vertical section perpendicular to inline"),
    ("Time Slice", "Horizontal slice at constant TWT"),
    ("Voxel", "3D pixel — smallest unit in the volume"),
    ("Amplitude", "Reflected wave intensity at each voxel"),
    ("Horizon", "3D surface tracking one reflector"),
]
for i, (term, desc) in enumerate(terms):
    y = Inches(2.6) + Inches(i * 0.65)
    _add_text(slide, Inches(7.2), y, Inches(2), Inches(0.3), term, 14, ACCENT_TEAL, bold=True)
    _add_text(slide, Inches(9.2), y, Inches(3.5), Inches(0.3), desc, 12, TEXT_LIGHT)

# Real data dimensions
_add_shape(slide, Inches(6.8), Inches(6.0), Inches(6), Inches(1.0), BG_CARD, ACCENT_GOLD, 1)
_add_text(slide, Inches(7), Inches(6.1), Inches(5.6), Inches(0.3),
          "REAL DATASET DIMENSIONS IN THIS PROJECT", 12, ACCENT_GOLD, bold=True)
_add_text(slide, Inches(7), Inches(6.5), Inches(5.6), Inches(0.3),
          "F3: 651×951×462  |  Penobscot: 601×481×1501  |  Synthetic: 128×128×128",
          12, TEXT_LIGHT)


# ═══════════════════════════════════════════════════════════════════════════
#  SLIDE 9: CNN Fundamentals
# ═══════════════════════════════════════════════════════════════════════════
slide = prs.slides.add_slide(prs.slide_layouts[6])
_set_bg(slide)
_section_header(slide, 7, "Convolutional Neural Networks",
                "The Foundation of Modern Computer Vision")

_add_image(slide, DIAGRAMS / "cnn_architecture.png",
           Inches(0.3), Inches(1.8), width=Inches(6.5), height=Inches(5))

box = _add_shape(slide, Inches(7.2), Inches(1.8), Inches(5.6), Inches(5.2), BG_CARD, ACCENT_BLUE, 1)
_add_text(slide, Inches(7.4), Inches(2.0), Inches(5.2), Inches(0.3),
          "HIERARCHICAL FEATURE LEARNING", 14, ACCENT_BLUE, bold=True)
_add_multiline(slide, Inches(7.4), Inches(2.5), Inches(5.2), Inches(4.5), [
    ("Layer 1-2: Low-level Features", 15, TEXT_WHITE, True),
    ("  → Edges, blobs, simple textures", 12, TEXT_DIM),
    ("", 4),
    ("Layer 3-4: Mid-level Features", 15, TEXT_WHITE, True),
    ("  → Complex textures, shapes, patterns", 12, TEXT_DIM),
    ("", 4),
    ("Layer 5+: High-level Features", 15, TEXT_WHITE, True),
    ("  → Object parts, semantic structures", 12, TEXT_DIM),
    ("", 6),
    ("Key Innovations Used:", 15, ACCENT_TEAL, True),
    ("  • Residual Connections (ResNet)", 13, TEXT_LIGHT),
    ("    → Solve vanishing gradient problem", 12, TEXT_DIM),
    ("  • Batch Normalization", 13, TEXT_LIGHT),
    ("    → Faster, more stable convergence", 12, TEXT_DIM),
])


# ═══════════════════════════════════════════════════════════════════════════
#  SLIDE 10: U-Net Architecture
# ═══════════════════════════════════════════════════════════════════════════
slide = prs.slides.add_slide(prs.slide_layouts[6])
_set_bg(slide)
_section_header(slide, 8, "3D U-Net Architecture",
                "Encoder-Decoder with Skip Connections for Volumetric Segmentation")

_add_image(slide, DIAGRAMS / "unet_architecture.png",
           Inches(0.2), Inches(1.8), width=Inches(8), height=Inches(5))

# Architecture details
box = _add_shape(slide, Inches(8.5), Inches(1.8), Inches(4.4), Inches(5.2), BG_CARD, ACCENT_TEAL, 1)
_add_text(slide, Inches(8.7), Inches(2.0), Inches(4), Inches(0.3),
          "ARCHITECTURE DETAILS", 14, ACCENT_TEAL, bold=True)
_add_multiline(slide, Inches(8.7), Inches(2.5), Inches(4), Inches(4.5), [
    ("Encoder Channels:", 14, ACCENT_BLUE, True),
    ("  16 → 32 → 64 → 128", 14, TEXT_LIGHT),
    ("Bottleneck: 256 channels", 14, ACCENT_GOLD, True),
    ("", 4),
    ("Spatial Dimensions:", 14, ACCENT_BLUE, True),
    ("  128³ → 64³ → 32³ → 16³ → 8³", 13, TEXT_LIGHT),
    ("", 4),
    ("Each Block:", 14, ACCENT_BLUE, True),
    ("  Conv3D → BN → ReLU (×2)", 13, TEXT_LIGHT),
    ("", 4),
    ("Downsampling: Strided Conv3D", 14, TEXT_LIGHT),
    ("Upsampling: Trilinear Interpolation", 14, TEXT_LIGHT),
    ("Final: 1×1×1 Conv → Sigmoid", 14, TEXT_LIGHT),
    ("", 4),
    ("Total Parameters: 6.47M", 14, GREEN_OK, True),
    ("Input/Output: 1×128×128×128", 14, TEXT_LIGHT),
])


# ═══════════════════════════════════════════════════════════════════════════
#  SLIDE 11: Loss Functions
# ═══════════════════════════════════════════════════════════════════════════
slide = prs.slides.add_slide(prs.slide_layouts[6])
_set_bg(slide)
_section_header(slide, 9, "Loss Functions & Metrics",
                "Handling Severe Class Imbalance (< 1% Fault Voxels)")

_add_image(slide, DIAGRAMS / "loss_function.png",
           Inches(0.3), Inches(1.8), width=Inches(6.5), height=Inches(5))

box = _add_shape(slide, Inches(7.2), Inches(1.8), Inches(5.6), Inches(5.2), BG_CARD, ACCENT_BLUE, 1)
_add_text(slide, Inches(7.4), Inches(2.0), Inches(5.2), Inches(0.3),
          "COMBINED LOSS FUNCTION", 14, ACCENT_BLUE, bold=True)
_add_multiline(slide, Inches(7.4), Inches(2.5), Inches(5.2), Inches(4.5), [
    ("Total = 0.5 × BCE(pos_weight=10)", 15, ACCENT_GOLD, True),
    ("       + 0.5 × (1 - Dice)", 15, ACCENT_GOLD, True),
    ("", 6),
    ("BCE Component:", 14, ACCENT_TEAL, True),
    ("  Per-voxel gradient signal", 13, TEXT_LIGHT),
    ("  pos_weight=10 compensates for rarity", 13, TEXT_LIGHT),
    ("", 4),
    ("Dice Component:", 14, ACCENT_TEAL, True),
    ("  Regional overlap optimization", 13, TEXT_LIGHT),
    ("  Naturally robust to class imbalance", 13, TEXT_LIGHT),
    ("", 6),
    ("Evaluation Metrics:", 14, GREEN_OK, True),
    ("  F1, IoU, Dice, Precision, Recall", 13, TEXT_LIGHT),
    ("  F1 is primary metric (harmonic mean)", 13, TEXT_LIGHT),
])


# ═══════════════════════════════════════════════════════════════════════════
#  SLIDE 12: Transfer Learning & Domain Gap
# ═══════════════════════════════════════════════════════════════════════════
slide = prs.slides.add_slide(prs.slide_layouts[6])
_set_bg(slide)
_section_header(slide, 10, "Transfer Learning & Domain Gap",
                "The Core Challenge: Synthetic Training → Real-World Deployment")

_add_image(slide, DIAGRAMS / "domain_gap.png",
           Inches(0.3), Inches(1.8), width=Inches(6.5), height=Inches(5))

box = _add_shape(slide, Inches(7.2), Inches(1.8), Inches(5.6), Inches(5.2), BG_CARD, RED_WARN, 1)
_add_text(slide, Inches(7.4), Inches(2.0), Inches(5.2), Inches(0.3),
          "DOMAIN GAP CHALLENGE", 14, RED_WARN, bold=True)
_add_multiline(slide, Inches(7.4), Inches(2.5), Inches(5.2), Inches(4.5), [
    ("Training: Synthetic Data", 15, ACCENT_TEAL, True),
    ("  Mathematically generated, clean labels", 13, TEXT_DIM),
    ("  200 volumes, 128³ each", 13, TEXT_DIM),
    ("", 4),
    ("Deployment: Real Surveys", 15, RED_WARN, True),
    ("  Complex geology, noise, no labels", 13, TEXT_DIM),
    ("  F3: 651×951×462, Penobscot: 601×481×1501", 13, TEXT_DIM),
    ("", 6),
    ("Kurtosis (Domain Gap Metric):", 14, ACCENT_GOLD, True),
    ("  F3 = 5.6  (moderate)", 13, TEXT_LIGHT),
    ("  Penobscot = 35.9  (extreme)", 13, RED_WARN, True),
    ("", 4),
    ("Model is systematically under-confident", 14, TEXT_LIGHT),
    ("on real data → threshold lowered to 0.25", 13, ACCENT_GOLD),
])


# ═══════════════════════════════════════════════════════════════════════════
#  SLIDE 13: Unified Framework
# ═══════════════════════════════════════════════════════════════════════════
slide = prs.slides.add_slide(prs.slide_layouts[6])
_set_bg(slide)
_section_header(slide, 11, "Unified Framework",
                "Reproduce → Evaluate → Deploy")

_add_image(slide, DIAGRAMS / "pipeline_overview.png",
           Inches(0.5), Inches(1.8), width=Inches(12), height=Inches(4))

_add_multiline(slide, Inches(0.8), Inches(6.0), Inches(11.5), Inches(1.2), [
    ("Core Philosophy: Faithful Reproduction + Honest Evaluation — including negative results", 16, ACCENT_GOLD, True),
    ("Applied to TWO independent case studies: Steel Surface Defects (2D) and Seismic Faults (3D)", 14, TEXT_LIGHT),
])


# ═══════════════════════════════════════════════════════════════════════════
#  SLIDE 14: Datasets
# ═══════════════════════════════════════════════════════════════════════════
slide = prs.slides.add_slide(prs.slide_layouts[6])
_set_bg(slide)
_section_header(slide, 12, "Datasets",
                "Synthetic Training Data + Two Independent Real Surveys")

# Three dataset cards
datasets = [
    ("FaultSeg3D (Synthetic)", ACCENT_BLUE,
     ["200 volumes, 128×128×128", "Split: 160 / 20 / 20",
      "Dense fault masks (ground truth)", "Mathematically generated",
      "Used for Training + Testing"]),
    ("F3 Block (North Sea)", ACCENT_TEAL,
     ["651 × 951 × 462 voxels", "Open-source research dataset",
      "No fault labels available", "Kurtosis = 5.6",
      "Used for Transfer Evaluation"]),
    ("Penobscot (Nova Scotia)", ACCENT_GOLD,
     ["601 × 481 × 1501 voxels", "Independent real survey",
      "No fault labels available", "Kurtosis = 35.9",
      "Used for Transfer Evaluation"]),
]
for i, (title, color, items) in enumerate(datasets):
    x = Inches(0.5 + i * 4.2)
    box = _add_shape(slide, x, Inches(2.0), Inches(3.8), Inches(4.8), BG_CARD, color, 2)
    _add_text(slide, x + Inches(0.2), Inches(2.2), Inches(3.4), Inches(0.5),
              title, 16, color, bold=True, alignment=PP_ALIGN.CENTER)
    _accent_line(slide, x + Inches(0.5), Inches(2.8), Inches(2.8), color)
    _add_multiline(slide, x + Inches(0.3), Inches(3.0), Inches(3.2), Inches(3.5), [
        (f"•  {item}", 13, TEXT_LIGHT) for item in items
    ])

# Add real data sample hint
_add_shape(slide, Inches(0.5), Inches(6.9), Inches(12.3), Inches(0.4), BG_CARD, GREEN_OK, 1)
_add_text(slide, Inches(0.7), Inches(6.95), Inches(12), Inches(0.3),
          "★ Real data samples from these datasets are shown in the following slides",
          13, GREEN_OK, bold=True, alignment=PP_ALIGN.CENTER)


# ═══════════════════════════════════════════════════════════════════════════
#  SLIDE 15: Real Data Samples — Synthetic
# ═══════════════════════════════════════════════════════════════════════════
slide = prs.slides.add_slide(prs.slide_layouts[6])
_set_bg(slide)
_accent_line(slide, Inches(0), Inches(0), SLIDE_W, ACCENT_BLUE)
_add_text(slide, Inches(0.8), Inches(0.3), Inches(11), Inches(0.6),
          "REAL DATA SAMPLES — Synthetic Test Volume", 28, TEXT_WHITE, bold=True)
_accent_line(slide, Inches(0.8), Inches(1.0), Inches(3), ACCENT_TEAL)

# Show the three views of a synthetic test sample
for i, (fname, label) in enumerate([
    ("test_0_inline_64.png", "Inline View"),
    ("test_0_crossline_64.png", "Crossline View"),
    ("test_0_timeslice_64.png", "Time Slice View"),
]):
    x = Inches(0.3 + i * 4.3)
    _add_image(slide, FIGURES / fname, x, Inches(1.3), width=Inches(4), height=Inches(3.5))
    _add_text(slide, x, Inches(4.9), Inches(4), Inches(0.4),
              label, 14, ACCENT_TEAL, bold=True, alignment=PP_ALIGN.CENTER)

# Description
_add_multiline(slide, Inches(0.8), Inches(5.5), Inches(11.5), Inches(1.8), [
    ("Three orthogonal views of a synthetic test volume (Test Sample #0)", 15, TEXT_WHITE, True),
    ("", 4),
    ("Left: Model prediction overlay (red)  |  Middle: Ground truth overlay (red)  |  Right: Difference map (green=correct, red=error)", 13, TEXT_LIGHT),
    ("", 4),
    ("The synthetic data has mathematically guaranteed labels — faults are designed into the volume generation process", 13, TEXT_DIM),
])


# ═══════════════════════════════════════════════════════════════════════════
#  SLIDE 16: Real Data Samples — F3
# ═══════════════════════════════════════════════════════════════════════════
slide = prs.slides.add_slide(prs.slide_layouts[6])
_set_bg(slide)
_accent_line(slide, Inches(0), Inches(0), SLIDE_W, ACCENT_BLUE)
_add_text(slide, Inches(0.8), Inches(0.3), Inches(11), Inches(0.6),
          "REAL DATA SAMPLES — F3 North Sea Survey", 28, TEXT_WHITE, bold=True)
_accent_line(slide, Inches(0.8), Inches(1.0), Inches(3), ACCENT_TEAL)

# Show F3 views
for i, (fname, label) in enumerate([
    ("f3_inline.png", "F3 Inline 325"),
    ("f3_crossline.png", "F3 Crossline"),
    ("f3_timeslice.png", "F3 Time Slice"),
]):
    x = Inches(0.3 + i * 4.3)
    _add_image(slide, FIGURES / fname, x, Inches(1.3), width=Inches(4), height=Inches(3.5))
    _add_text(slide, x, Inches(4.9), Inches(4), Inches(0.4),
              label, 14, ACCENT_GOLD, bold=True, alignment=PP_ALIGN.CENTER)

_add_multiline(slide, Inches(0.8), Inches(5.5), Inches(11.5), Inches(1.8), [
    ("F3 Block — North Sea, Netherlands  |  Dimensions: 651×951×462", 15, TEXT_WHITE, True),
    ("", 4),
    ("Well-known open-source research dataset used for seismic interpretation benchmarking", 13, TEXT_LIGHT),
    ("Note: This data has NO fault labels — evaluation uses coherent fraction (label-free metric)", 13, ACCENT_GOLD),
    ("Faults visible as disruptions in continuous reflectors (layer boundaries)", 13, TEXT_DIM),
])


# ═══════════════════════════════════════════════════════════════════════════
#  SLIDE 17: Real Data Samples — Penobscot
# ═══════════════════════════════════════════════════════════════════════════
slide = prs.slides.add_slide(prs.slide_layouts[6])
_set_bg(slide)
_accent_line(slide, Inches(0), Inches(0), SLIDE_W, ACCENT_BLUE)
_add_text(slide, Inches(0.8), Inches(0.3), Inches(11), Inches(0.6),
          "REAL DATA SAMPLES — Penobscot Survey", 28, TEXT_WHITE, bold=True)
_accent_line(slide, Inches(0.8), Inches(1.0), Inches(3), ACCENT_TEAL)

_add_image(slide, FIGURES / "penobscot_2d.png",
           Inches(0.3), Inches(1.3), width=Inches(8), height=Inches(4))
_add_image(slide, FIGURES / "penobscot_vs_f3.png",
           Inches(8.5), Inches(1.3), width=Inches(4.5), height=Inches(4))

_add_multiline(slide, Inches(0.8), Inches(5.5), Inches(11.5), Inches(1.8), [
    ("Penobscot — Offshore Nova Scotia, Canada  |  Dimensions: 601×481×1501", 15, TEXT_WHITE, True),
    ("", 4),
    ("Independent real survey with MUCH higher domain gap (kurtosis = 35.9 vs F3's 5.6)", 14, ACCENT_GOLD, True),
    ("Despite larger domain gap, achieved HIGHER coherent fraction (0.987 vs 0.937 on F3)", 13, GREEN_OK),
    ("This counter-intuitive result is discussed in the Domain Gap analysis section", 13, TEXT_DIM),
])


# ═══════════════════════════════════════════════════════════════════════════
#  SLIDE 18: EDA — Data Distributions
# ═══════════════════════════════════════════════════════════════════════════
slide = prs.slides.add_slide(prs.slide_layouts[6])
_set_bg(slide)
_accent_line(slide, Inches(0), Inches(0), SLIDE_W, ACCENT_BLUE)
_add_text(slide, Inches(0.8), Inches(0.3), Inches(11), Inches(0.6),
          "Exploratory Data Analysis — Amplitude Distributions", 28, TEXT_WHITE, bold=True)
_accent_line(slide, Inches(0.8), Inches(1.0), Inches(3), ACCENT_TEAL)

_add_image(slide, FIGURES / "eda_histograms.png",
           Inches(0.5), Inches(1.3), width=Inches(7.5), height=Inches(5.5))

box = _add_shape(slide, Inches(8.3), Inches(1.3), Inches(4.6), Inches(5.5), BG_CARD, ACCENT_BLUE, 1)
_add_multiline(slide, Inches(8.5), Inches(1.5), Inches(4.2), Inches(5), [
    ("Key Observations:", 16, ACCENT_BLUE, True),
    ("", 6),
    ("Synthetic Amplitudes:", 14, ACCENT_TEAL, True),
    ("  Normal distribution (μ=0, σ=1)", 13, TEXT_LIGHT),
    ("  Clean, mathematically designed", 13, TEXT_DIM),
    ("", 4),
    ("F3 Real Amplitudes:", 14, ACCENT_TEAL, True),
    ("  Near-normal after z-scoring", 13, TEXT_LIGHT),
    ("  Wider tails (more outliers)", 13, TEXT_DIM),
    ("", 4),
    ("Fault Masks/Probabilities:", 14, RED_WARN, True),
    ("  Extremely imbalanced", 13, TEXT_LIGHT),
    ("  ~99.7% non-fault voxels", 13, TEXT_LIGHT),
    ("  → Justifies pos_weight=10 in loss", 13, ACCENT_GOLD),
    ("", 4),
    ("Per-patch z-scoring normalizes", 13, GREEN_OK),
    ("domain differences effectively", 13, GREEN_OK),
])


# ═══════════════════════════════════════════════════════════════════════════
#  SLIDE 19: Preprocessing Pipeline
# ═══════════════════════════════════════════════════════════════════════════
slide = prs.slides.add_slide(prs.slide_layouts[6])
_set_bg(slide)
_accent_line(slide, Inches(0), Inches(0), SLIDE_W, ACCENT_BLUE)
_add_text(slide, Inches(0.8), Inches(0.3), Inches(11), Inches(0.6),
          "Preprocessing Pipeline", 28, TEXT_WHITE, bold=True)
_accent_line(slide, Inches(0.8), Inches(1.0), Inches(3), ACCENT_TEAL)

# Pipeline steps
steps = [
    ("1. Patch Extraction", "128×128×128 voxels", "Fixed size for GPU memory constraints", ACCENT_BLUE),
    ("2. Per-Patch Z-Scoring", "z = (x - μ) / σ", "Normalize each patch independently", ACCENT_TEAL),
    ("3. Data Augmentation", "Flips · 90° Rotations · Gaussian Noise", "Physics-invariant transformations", ACCENT_GOLD),
    ("4. Sliding Window", "Overlap = 32 voxels", "Coverage of full survey volume", GREEN_OK),
    ("5. Gaussian Blending", "Weighted patch merging", "Eliminate seam artifacts", ORANGE),
]
for i, (title, formula, desc, color) in enumerate(steps):
    y = Inches(1.5 + i * 1.1)
    _add_shape(slide, Inches(0.8), y, Inches(11.7), Inches(0.9), BG_CARD, color, 1)
    _add_text(slide, Inches(1.0), y + Inches(0.1), Inches(3.5), Inches(0.3),
              title, 16, color, bold=True)
    _add_text(slide, Inches(4.5), y + Inches(0.1), Inches(3.5), Inches(0.3),
              formula, 15, TEXT_WHITE, bold=True)
    _add_text(slide, Inches(1.0), y + Inches(0.5), Inches(10), Inches(0.3),
              desc, 13, TEXT_DIM)


# ═══════════════════════════════════════════════════════════════════════════
#  SLIDE 20: Sliding Window Inference
# ═══════════════════════════════════════════════════════════════════════════
slide = prs.slides.add_slide(prs.slide_layouts[6])
_set_bg(slide)
_accent_line(slide, Inches(0), Inches(0), SLIDE_W, ACCENT_BLUE)
_add_text(slide, Inches(0.8), Inches(0.3), Inches(11), Inches(0.6),
          "Whole-Volume Inference", 28, TEXT_WHITE, bold=True)
_accent_line(slide, Inches(0.8), Inches(1.0), Inches(3), ACCENT_TEAL)

_add_image(slide, DIAGRAMS / "sliding_window.png",
           Inches(0.3), Inches(1.3), width=Inches(7), height=Inches(5))

box = _add_shape(slide, Inches(7.8), Inches(1.3), Inches(5), Inches(5.2), BG_CARD, ACCENT_BLUE, 1)
_add_multiline(slide, Inches(8), Inches(1.5), Inches(4.6), Inches(5), [
    ("How It Works:", 16, ACCENT_BLUE, True),
    ("", 4),
    ("1. Extract 128³ patches", 14, TEXT_LIGHT),
    ("   with 32-voxel overlap", 12, TEXT_DIM),
    ("", 3),
    ("2. Per-patch z-score normalization", 14, TEXT_LIGHT),
    ("   (matches training statistics)", 12, TEXT_DIM),
    ("", 3),
    ("3. Run through 3D U-Net", 14, TEXT_LIGHT),
    ("   with AMP (float16) for speed", 12, TEXT_DIM),
    ("", 3),
    ("4. Gaussian-weighted blending", 14, TEXT_LIGHT),
    ("   eliminates seam artifacts", 12, TEXT_DIM),
    ("", 3),
    ("5. Output: same shape as input", 14, TEXT_LIGHT),
    ("   probability per voxel [0,1]", 12, TEXT_DIM),
    ("", 6),
    ("Performance:", 16, GREEN_OK, True),
    ("  F3: ~24 seconds", 14, TEXT_LIGHT),
    ("  Penobscot: ~33 seconds", 14, TEXT_LIGHT),
    ("  VRAM peak: ~4.3 GB", 14, TEXT_LIGHT),
])


# ═══════════════════════════════════════════════════════════════════════════
#  SLIDE 21: Training Configuration
# ═══════════════════════════════════════════════════════════════════════════
slide = prs.slides.add_slide(prs.slide_layouts[6])
_set_bg(slide)
_accent_line(slide, Inches(0), Inches(0), SLIDE_W, ACCENT_BLUE)
_add_text(slide, Inches(0.8), Inches(0.3), Inches(11), Inches(0.6),
          "Training Configuration", 28, TEXT_WHITE, bold=True)
_accent_line(slide, Inches(0.8), Inches(1.0), Inches(3), ACCENT_TEAL)

# Training config table
data = [
    ["Parameter", "Value", "Rationale"],
    ["Initialization", "From scratch (seed=42)", "No suitable pre-trained 3D weights"],
    ["Patch / Batch", "128³ / 4", "GPU memory (RTX 2000 Ada, 16GB)"],
    ["Optimizer", "Adam, lr=1e-4", "Adaptive per-parameter rates"],
    ["Weight Decay", "1e-5", "Regularization"],
    ["Loss Function", "0.5×BCE(pw=10) + 0.5×Dice", "Handles <1% fault voxels"],
    ["LR Scheduler", "ReduceLROnPlateau", "Reduce on validation F1 plateau"],
    ["Early Stopping", "Patience=25 epochs", "Best checkpoint: epoch 207/300"],
    ["Augmentation", "Flips + 90° Rot + Noise", "Physics-invariant transforms"],
    ["Precision", "Mixed (AMP/FP16)", "2× speed, no accuracy loss"],
]
_add_table(slide, Inches(0.8), Inches(1.5), len(data), 3, data,
           [Inches(2.5), Inches(3.5), Inches(5.5)])

# Training curves
_add_image(slide, FIGURES / "training_curves.png",
           Inches(0.8), Inches(5.0), width=Inches(5.5), height=Inches(2.3))
_add_multiline(slide, Inches(6.8), Inches(5.0), Inches(5.5), Inches(2.3), [
    ("Training Curves Analysis:", 14, ACCENT_BLUE, True),
    ("• Loss converged smoothly (no overfitting)", 12, TEXT_LIGHT),
    ("• F1 reached ~0.86, nearly meeting 0.87 target", 12, TEXT_LIGHT),
    ("• Best model saved at epoch 207 (not 300)", 12, TEXT_LIGHT),
    ("• Val loss ≈ Train loss → good generalization", 12, GREEN_OK),
])


# ═══════════════════════════════════════════════════════════════════════════
#  SLIDE 22: Synthetic Test Results
# ═══════════════════════════════════════════════════════════════════════════
slide = prs.slides.add_slide(prs.slide_layouts[6])
_set_bg(slide)
_accent_line(slide, Inches(0), Inches(0), SLIDE_W, GREEN_OK)
_add_text(slide, Inches(0.8), Inches(0.3), Inches(11), Inches(0.6),
          "Results — Synthetic Test Performance", 28, TEXT_WHITE, bold=True)
_accent_line(slide, Inches(0.8), Inches(1.0), Inches(3), ACCENT_TEAL)

# Test metrics bar chart
_add_image(slide, FIGURES / "test_metrics_bar.png",
           Inches(0.3), Inches(1.3), width=Inches(6), height=Inches(4))

# Results table
box = _add_shape(slide, Inches(6.8), Inches(1.3), Inches(6), Inches(4), BG_CARD, GREEN_OK, 1)
_add_text(slide, Inches(7), Inches(1.5), Inches(5.6), Inches(0.4),
          "20 HELD-OUT SYNTHETIC TEST VOLUMES", 14, GREEN_OK, bold=True)

data = [
    ["Threshold", "F1", "IoU", "Precision", "Recall"],
    ["0.50 (default)", "0.8625", "0.7597", "0.7927", "0.9465"],
    ["0.84 (tuned)", "0.8773", "0.7830", "0.8609", "0.8946"],
]
_add_table(slide, Inches(7), Inches(2.1), 3, 5, data,
           [Inches(1.5), Inches(1), Inches(1), Inches(1.1), Inches(1)])

_add_multiline(slide, Inches(7), Inches(3.5), Inches(5.6), Inches(1.8), [
    ("✓ F1 = 0.877 matches published FaultSeg3D benchmark (~0.87)", 13, GREEN_OK, True),
    ("", 4),
    ("✓ Faithful Reproduction confirmed", 13, GREEN_OK),
    ("  Before claiming any new results,", 12, TEXT_DIM),
    ("  we first proved our reproduction is accurate", 12, TEXT_DIM),
])

# Visual results
_add_image(slide, FIGURES / "test_0_inline_64.png",
           Inches(0.3), Inches(5.5), width=Inches(12.5), height=Inches(1.8))
_add_text(slide, Inches(0.5), Inches(5.5), Inches(5), Inches(0.3),
          "Visual: Prediction vs Ground Truth vs Error Map", 12, ACCENT_TEAL, bold=True)


# ═══════════════════════════════════════════════════════════════════════════
#  SLIDE 23: Threshold Sensitivity
# ═══════════════════════════════════════════════════════════════════════════
slide = prs.slides.add_slide(prs.slide_layouts[6])
_set_bg(slide)
_accent_line(slide, Inches(0), Inches(0), SLIDE_W, ACCENT_GOLD)
_add_text(slide, Inches(0.8), Inches(0.3), Inches(11), Inches(0.6),
          "Threshold Sensitivity Analysis", 28, TEXT_WHITE, bold=True)
_accent_line(slide, Inches(0.8), Inches(1.0), Inches(3), ACCENT_TEAL)

_add_image(slide, FIGURES / "threshold_summary.png",
           Inches(0.3), Inches(1.3), width=Inches(7), height=Inches(4))

box = _add_shape(slide, Inches(7.8), Inches(1.3), Inches(5), Inches(4), BG_CARD, ACCENT_GOLD, 1)
_add_multiline(slide, Inches(8), Inches(1.5), Inches(4.6), Inches(3.5), [
    ("Key Findings:", 16, ACCENT_GOLD, True),
    ("", 4),
    ("Validation F1 peaks at threshold ≈ 0.84", 14, TEXT_LIGHT),
    ("Peak is BROAD and SMOOTH (robust)", 14, GREEN_OK, True),
    ("", 4),
    ("Why this matters:", 14, ACCENT_BLUE, True),
    ("Narrow peak → brittle, fragile choice", 13, RED_WARN),
    ("Broad peak → robust, reliable choice", 13, GREEN_OK),
    ("", 4),
    ("Real data uses threshold = 0.25", 14, ACCENT_GOLD, True),
    ("because model is under-confident", 13, TEXT_LIGHT),
    ("on real surveys (domain gap effect)", 13, TEXT_DIM),
])

# Additional threshold grid
_add_image(slide, FIGURES / "threshold_2d_grid.png",
           Inches(0.3), Inches(5.5), width=Inches(12.5), height=Inches(1.8))
_add_text(slide, Inches(0.5), Inches(5.5), Inches(6), Inches(0.3),
          "Visual effect of different thresholds on fault detection", 12, ACCENT_TEAL, bold=True)


# ═══════════════════════════════════════════════════════════════════════════
#  SLIDE 24: Real-World Transfer Results (F3)
# ═══════════════════════════════════════════════════════════════════════════
slide = prs.slides.add_slide(prs.slide_layouts[6])
_set_bg(slide)
_accent_line(slide, Inches(0), Inches(0), SLIDE_W, GREEN_OK)
_add_text(slide, Inches(0.8), Inches(0.3), Inches(11), Inches(0.6),
          "Results — Zero-Shot Transfer to Real Surveys", 28, TEXT_WHITE, bold=True)
_accent_line(slide, Inches(0.8), Inches(1.0), Inches(3), ACCENT_TEAL)

# Generalization evidence figure
_add_image(slide, FIGURES / "generalization_evidence.png",
           Inches(0.3), Inches(1.3), width=Inches(7.5), height=Inches(4))

# Results table
box = _add_shape(slide, Inches(8.2), Inches(1.3), Inches(4.7), Inches(4), BG_CARD, GREEN_OK, 1)
_add_text(slide, Inches(8.4), Inches(1.5), Inches(4.3), Inches(0.4),
          "TRANSFER RESULTS", 14, GREEN_OK, bold=True)

data = [
    ["Metric", "F3", "Penobscot"],
    ["Threshold", "0.25", "0.25"],
    ["Fault %", "0.368%", "0.216%"],
    ["Coherent Frac.", "0.937", "0.987"],
    ["Largest Comp.", "41,690", "23,037"],
    ["Kurtosis", "5.6", "35.9"],
]
_add_table(slide, Inches(8.4), Inches(2.1), 6, 3, data,
           [Inches(1.5), Inches(1.4), Inches(1.4)])

# F3 3D visualization
_add_image(slide, FIGURES / "f3_3d_faults.png",
           Inches(0.3), Inches(5.5), width=Inches(5.5), height=Inches(1.8))
_add_multiline(slide, Inches(6.2), Inches(5.5), Inches(6.5), Inches(1.8), [
    ("3D fault surface extracted from F3 (marching cubes)", 13, ACCENT_TEAL, True),
    ("", 3),
    ("• Zero fine-tuning: same model, same preprocessing", 12, TEXT_LIGHT),
    ("• Two independent real surveys with coherent results", 12, TEXT_LIGHT),
    ("• Largest components are geologically plausible fault planes", 12, GREEN_OK),
])


# ═══════════════════════════════════════════════════════════════════════════
#  SLIDE 25: Input Type Comparison
# ═══════════════════════════════════════════════════════════════════════════
slide = prs.slides.add_slide(prs.slide_layouts[6])
_set_bg(slide)
_accent_line(slide, Inches(0), Inches(0), SLIDE_W, ACCENT_TEAL)
_add_text(slide, Inches(0.8), Inches(0.3), Inches(11), Inches(0.6),
          "Impact of Input Representation", 28, TEXT_WHITE, bold=True)
_accent_line(slide, Inches(0.8), Inches(1.0), Inches(3), ACCENT_TEAL)

_add_image(slide, FIGURES / "input_type_comparison.png",
           Inches(0.3), Inches(1.3), width=Inches(8), height=Inches(4))

box = _add_shape(slide, Inches(8.8), Inches(1.3), Inches(4.1), Inches(4), BG_CARD, ACCENT_TEAL, 1)
_add_multiline(slide, Inches(9), Inches(1.5), Inches(3.7), Inches(3.5), [
    ("Results on F3:", 16, ACCENT_TEAL, True),
    ("", 4),
    ("Raw Amplitude:", 14, TEXT_LIGHT),
    ("  Coherent Frac. = 0.874", 14, TEXT_LIGHT),
    ("", 3),
    ("Fault-Enhanced:", 14, GREEN_OK, True),
    ("  Coherent Frac. = 0.952", 14, GREEN_OK, True),
    ("", 4),
    ("↑  +7.8% improvement", 16, ACCENT_GOLD, True),
    ("from input preprocessing alone", 12, TEXT_DIM),
    ("(no retraining needed!)", 12, ACCENT_GOLD),
])

_add_multiline(slide, Inches(0.8), Inches(5.5), Inches(11.5), Inches(1.8), [
    ("Practical Insight: Classical seismic attributes (e.g., coherence) can enhance the input representation", 14, TEXT_WHITE, True),
    ("and significantly improve fault detection quality WITHOUT any model retraining", 14, TEXT_LIGHT),
    ("This bridges classical geophysics with modern deep learning approaches", 13, TEXT_DIM),
])


# ═══════════════════════════════════════════════════════════════════════════
#  SLIDE 26: Domain Gap Analysis
# ═══════════════════════════════════════════════════════════════════════════
slide = prs.slides.add_slide(prs.slide_layouts[6])
_set_bg(slide)
_accent_line(slide, Inches(0), Inches(0), SLIDE_W, RED_WARN)
_add_text(slide, Inches(0.8), Inches(0.3), Inches(11), Inches(0.6),
          "Domain Gap Analysis", 28, TEXT_WHITE, bold=True)
_accent_line(slide, Inches(0.8), Inches(1.0), Inches(3), ACCENT_TEAL)

# EDA comparison
_add_image(slide, FIGURES / "eda_before_after_inlines.png",
           Inches(0.3), Inches(1.3), width=Inches(7), height=Inches(3))

box = _add_shape(slide, Inches(7.8), Inches(1.3), Inches(5), Inches(3), BG_CARD, RED_WARN, 1)
_add_multiline(slide, Inches(8), Inches(1.5), Inches(4.6), Inches(2.5), [
    ("Why Performance Differs:", 16, RED_WARN, True),
    ("", 4),
    ("Synthetic Data:", 14, ACCENT_TEAL, True),
    ("  Clean, mathematically perfect", 12, TEXT_DIM),
    ("  No noise, no geological complexity", 12, TEXT_DIM),
    ("", 3),
    ("Real Data:", 14, RED_WARN, True),
    ("  Acquisition noise, processing artifacts", 12, TEXT_DIM),
    ("  Complex geology, ambiguous structures", 12, TEXT_DIM),
    ("", 3),
    ("Counter-intuitive: Higher kurtosis", 13, ACCENT_GOLD, True),
    ("(Penobscot=35.9) → Higher coherence", 13, ACCENT_GOLD),
    ("→ Different metric, not a contradiction", 12, TEXT_DIM),
])

# Penobscot vs F3 comparison
_add_image(slide, FIGURES / "penobscot_confidence.png",
           Inches(0.3), Inches(4.5), width=Inches(6), height=Inches(2.8))

_add_multiline(slide, Inches(6.8), Inches(4.5), Inches(6), Inches(2.8), [
    ("Critical Understanding:", 16, ACCENT_GOLD, True),
    ("", 4),
    ("coherent_fraction measures GEOMETRIC", 14, TEXT_LIGHT),
    ("REGULARITY, not absolute ACCURACY", 14, TEXT_LIGHT),
    ("", 4),
    ("A coherent prediction ≠ a correct prediction", 14, RED_WARN, True),
    ("", 3),
    ("→ This is why Thebe dataset (with real labels)", 13, ACCENT_TEAL),
    ("  is recommended as future work for quantitative F1", 13, ACCENT_TEAL),
])


# ═══════════════════════════════════════════════════════════════════════════
#  SLIDE 27: AdaBN Failure (Negative Result)
# ═══════════════════════════════════════════════════════════════════════════
slide = prs.slides.add_slide(prs.slide_layouts[6])
_set_bg(slide)
_accent_line(slide, Inches(0), Inches(0), SLIDE_W, RED_WARN)
_add_text(slide, Inches(0.8), Inches(0.3), Inches(11), Inches(0.6),
          "Honest Evaluation: AdaBN Failure", 28, TEXT_WHITE, bold=True)
_accent_line(slide, Inches(0.8), Inches(1.0), Inches(3), RED_WARN)

_add_image(slide, DIAGRAMS / "adabn_failure.png",
           Inches(0.3), Inches(1.3), width=Inches(6.5), height=Inches(4))

_add_image(slide, FIGURES / "f3_adabn_summary.png",
           Inches(7), Inches(1.3), width=Inches(5.8), height=Inches(3))

box = _add_shape(slide, Inches(0.3), Inches(5.5), Inches(12.5), Inches(1.8), BG_CARD, RED_WARN, 1)
_add_multiline(slide, Inches(0.5), Inches(5.7), Inches(12), Inches(1.5), [
    ("THE LESSON: Not all domain adaptation strategies are safe", 16, RED_WARN, True),
    ("", 3),
    ("AdaBN: 10.6% of voxels classified as fault (vs < 0.02% normally)  —  500× over-detection", 14, TEXT_LIGHT),
    ("The model became maximally confident in completely wrong predictions", 14, ACCENT_GOLD),
    ("", 3),
    ("This NEGATIVE RESULT is documented honestly — it saves future researchers from the same mistake", 13, GREEN_OK),
    ("Naive normalization adaptation is NOT a remedy for domain gap in this context", 13, TEXT_DIM),
])


# ═══════════════════════════════════════════════════════════════════════════
#  SLIDE 28: Platform / Deployment
# ═══════════════════════════════════════════════════════════════════════════
slide = prs.slides.add_slide(prs.slide_layouts[6])
_set_bg(slide)
_accent_line(slide, Inches(0), Inches(0), SLIDE_W, ACCENT_BLUE)
_add_text(slide, Inches(0.8), Inches(0.3), Inches(11), Inches(0.6),
          "Deployment — Interactive Web Platform", 28, TEXT_WHITE, bold=True)
_accent_line(slide, Inches(0.8), Inches(1.0), Inches(3), ACCENT_TEAL)

# Show platform screenshots
screenshots = [
    ("dashboard.png", "Dashboard"),
    ("inference.png", "Inference"),
    ("analytics.png", "Analytics"),
]
for i, (fname, label) in enumerate(screenshots):
    spath = PROJECT / "seismic_platform" / "docs" / "screens" / fname
    x = Inches(0.3 + i * 4.3)
    _add_image(slide, spath, x, Inches(1.3), width=Inches(4), height=Inches(3))
    _add_text(slide, x, Inches(4.4), Inches(4), Inches(0.3),
              label, 14, ACCENT_TEAL, bold=True, alignment=PP_ALIGN.CENTER)

# Architecture description
box = _add_shape(slide, Inches(0.3), Inches(5.0), Inches(12.5), Inches(2.2), BG_CARD, ACCENT_BLUE, 1)
_add_text(slide, Inches(0.5), Inches(5.2), Inches(5), Inches(0.3),
          "PLATFORM ARCHITECTURE", 14, ACCENT_BLUE, bold=True)
_add_multiline(slide, Inches(0.5), Inches(5.6), Inches(5.5), Inches(1.5), [
    ("Backend: FastAPI + Python", 13, TEXT_LIGHT),
    ("Frontend: Streamlit (8 pages)", 13, TEXT_LIGHT),
    ("Model: PyTorch 3D U-Net (inference-only)", 13, TEXT_LIGHT),
    ("XAI: Grad-CAM, Saliency, Occlusion", 13, TEXT_LIGHT),
    ("Reports: Bilingual (EN/AR) PDF generation", 13, TEXT_LIGHT),
])
_add_multiline(slide, Inches(6.5), Inches(5.6), Inches(6), Inches(1.5), [
    ("Key Features:", 14, ACCENT_GOLD, True),
    ("• VRAM-safe sliding window with OOM fallback ladder", 12, TEXT_LIGHT),
    ("• Test-Time Augmentation for uncertainty estimation", 12, TEXT_LIGHT),
    ("• 3D fault surface visualization (marching cubes)", 12, TEXT_LIGHT),
    ("• AI-generated geological reports", 12, TEXT_LIGHT),
])


# ═══════════════════════════════════════════════════════════════════════════
#  SLIDE 29: Cross-Case Discussion
# ═══════════════════════════════════════════════════════════════════════════
slide = prs.slides.add_slide(prs.slide_layouts[6])
_set_bg(slide)
_accent_line(slide, Inches(0), Inches(0), SLIDE_W, ACCENT_GOLD)
_add_text(slide, Inches(0.8), Inches(0.3), Inches(11), Inches(0.6),
          "Cross-Case Discussion", 28, TEXT_WHITE, bold=True)
_accent_line(slide, Inches(0.8), Inches(1.0), Inches(3), ACCENT_TEAL)

data = [
    ["Criterion", "Case A: Steel Surface", "Case B: Seismic Faults"],
    ["Task Type", "2D Object Detection", "3D Semantic Segmentation"],
    ["Model", "YOLOv8n", "3D U-Net (FaultSeg3D)"],
    ["Test Labels Available?", "Yes (180 images)", "Only synthetic (no real)"],
    ["Rigorous Tool", "5-seed + Welch's t-test", "Coherent fraction + sensitivity"],
    ["Key Finding", "Published improvements NOT", "Model MATCHES published F1"],
    ["", "statistically significant", "and transfers coherently"],
    ["Negative Result", "None (all positive/neutral)", "AdaBN failed catastrophically"],
    ["Interpretation", "Eigen-CAM", "Not applied (future work)"],
]
_add_table(slide, Inches(0.8), Inches(1.5), len(data), 3, data,
           [Inches(2.5), Inches(4.5), Inches(4.5)])

_add_multiline(slide, Inches(0.8), Inches(6.0), Inches(11.5), Inches(1.2), [
    ("Shared Lesson: Rigorous evaluation can FLIP conventional conclusions", 16, ACCENT_GOLD, True),
    ("Two independent domains, one methodology — same message: be honest about what works and what doesn't", 13, TEXT_LIGHT),
])


# ═══════════════════════════════════════════════════════════════════════════
#  SLIDE 30: Key Contributions
# ═══════════════════════════════════════════════════════════════════════════
slide = prs.slides.add_slide(prs.slide_layouts[6])
_set_bg(slide)
_accent_line(slide, Inches(0), Inches(0), SLIDE_W, GREEN_OK)
_add_text(slide, Inches(0.8), Inches(0.3), Inches(11), Inches(0.6),
          "Key Contributions", 28, TEXT_WHITE, bold=True)
_accent_line(slide, Inches(0.8), Inches(1.0), Inches(3), ACCENT_TEAL)

contribs = [
    ("RESEARCH", "Rigorous cross-domain demonstration that faithful reproduction + honest evaluation can overturn published claims", ACCENT_BLUE),
    ("ACADEMIC", "Reusable evaluation methodology: multi-seed statistical gate (steel) and label-free coherence metric (seismic)", ACCENT_TEAL),
    ("PRACTICAL", "Two working deployed systems with explainability (Eigen-CAM, Grad-CAM) and interactive interfaces", ACCENT_GOLD),
    ("INDUSTRIAL", "Credible pathway from slow, subjective manual inspection to fast, objective automated screening", GREEN_OK),
]
for i, (cat, desc, color) in enumerate(contribs):
    y = Inches(1.5 + i * 1.35)
    _add_shape(slide, Inches(0.8), y, Inches(11.7), Inches(1.1), BG_CARD, color, 2)
    _add_text(slide, Inches(1.0), y + Inches(0.15), Inches(2), Inches(0.4),
              cat, 18, color, bold=True)
    _add_text(slide, Inches(3.2), y + Inches(0.15), Inches(9), Inches(0.7),
              desc, 15, TEXT_LIGHT)


# ═══════════════════════════════════════════════════════════════════════════
#  SLIDE 31: Future Work
# ═══════════════════════════════════════════════════════════════════════════
slide = prs.slides.add_slide(prs.slide_layouts[6])
_set_bg(slide)
_accent_line(slide, Inches(0), Inches(0), SLIDE_W, ORANGE)
_add_text(slide, Inches(0.8), Inches(0.3), Inches(11), Inches(0.6),
          "Future Work", 28, TEXT_WHITE, bold=True)
_accent_line(slide, Inches(0.8), Inches(1.0), Inches(3), ACCENT_TEAL)

# Seismic future work
box1 = _add_shape(slide, Inches(0.5), Inches(1.5), Inches(5.8), Inches(5.5), BG_CARD, ACCENT_TEAL, 2)
_add_text(slide, Inches(0.7), Inches(1.7), Inches(5.4), Inches(0.4),
          "SEISMIC FAULT DETECTION", 16, ACCENT_TEAL, bold=True)
_add_multiline(slide, Inches(0.7), Inches(2.3), Inches(5.4), Inches(4.5), [
    ("1. Thebe Dataset", 15, ACCENT_GOLD, True),
    ("   Obtain real quantitative F1 with densely", 13, TEXT_LIGHT),
    ("   fault-labelled real seismic data", 13, TEXT_LIGHT),
    ("", 4),
    ("2. Smarter Domain Adaptation", 15, ACCENT_GOLD, True),
    ("   Vision foundation models (e.g., Seismic", 13, TEXT_LIGHT),
    ("   Fault SAM) for closing confidence gap", 13, TEXT_LIGHT),
    ("", 4),
    ("3. Production Deployment", 15, ACCENT_GOLD, True),
    ("   Batch inference, cloud-native scaling", 13, TEXT_LIGHT),
    ("   Interpreter-in-the-loop QC workflow", 13, TEXT_LIGHT),
    ("", 4),
    ("4. Explainability for 3D", 15, ACCENT_GOLD, True),
    ("   Apply Grad-CAM to the seismic model", 13, TEXT_LIGHT),
    ("   (currently only used for steel case)", 13, TEXT_DIM),
])

# Steel future work
box2 = _add_shape(slide, Inches(6.8), Inches(1.5), Inches(5.8), Inches(5.5), BG_CARD, ACCENT_BLUE, 2)
_add_text(slide, Inches(7), Inches(1.7), Inches(5.4), Inches(0.4),
          "STEEL SURFACE DEFECTS", 16, ACCENT_BLUE, bold=True)
_add_multiline(slide, Inches(7), Inches(2.3), Inches(5.4), Inches(4.5), [
    ("1. Close 1.8% mAP Gap", 15, ACCENT_GOLD, True),
    ("   Stronger augmentation, longer schedule", 13, TEXT_LIGHT),
    ("", 4),
    ("2. Multi-Mill Generalization", 15, ACCENT_GOLD, True),
    ("   Test on data from different steel mills", 13, TEXT_LIGHT),
    ("   and colour imagery", 13, TEXT_LIGHT),
    ("", 4),
    ("3. Pixel-Level Segmentation", 15, ACCENT_GOLD, True),
    ("   Move from bounding boxes to dense", 13, TEXT_LIGHT),
    ("   masks with severity grading", 13, TEXT_LIGHT),
    ("", 4),
    ("4. 5-Seed Protocol for All", 15, ACCENT_GOLD, True),
    ("   Every candidate should carry confidence", 13, TEXT_LIGHT),
    ("   intervals, not just the baseline", 13, TEXT_LIGHT),
])


# ═══════════════════════════════════════════════════════════════════════════
#  SLIDE 32: Thank You / Q&A
# ═══════════════════════════════════════════════════════════════════════════
slide = prs.slides.add_slide(prs.slide_layouts[6])
_set_bg(slide)
_accent_line(slide, Inches(0), Inches(0), SLIDE_W, ACCENT_BLUE)
_accent_line(slide, Inches(0), SLIDE_H - Pt(3), SLIDE_W, ACCENT_TEAL)

_add_text(slide, Inches(0.8), Inches(1.5), Inches(11.5), Inches(1),
          "Thank You", 60, TEXT_WHITE, bold=True, alignment=PP_ALIGN.CENTER)
_accent_line(slide, Inches(4), Inches(2.8), Inches(5), ACCENT_GOLD)
_add_text(slide, Inches(0.8), Inches(3.2), Inches(11.5), Inches(1),
          "Questions & Discussion", 30, TEXT_LIGHT, alignment=PP_ALIGN.CENTER)

_add_multiline(slide, Inches(2), Inches(4.5), Inches(9), Inches(2.5), [
    ("Seismic Fault Detection — Graduation Project 2026", 18, ACCENT_TEAL, True, ),
    ("", 8),
    ("Faithful Reproduction  ·  Honest Evaluation  ·  Deployed System", 16, TEXT_DIM),
    ("", 8),
    ("3D U-Net  |  F1 = 0.877  |  Coherent Fraction: 0.937 (F3) · 0.987 (Penobscot)", 14, TEXT_LIGHT),
    ("", 8),
    ("Hazem Shokr  ·  Egypt University of Informatics", 14, TEXT_DIM),
], default_size=16, default_color=TEXT_LIGHT)


# ═══════════════════════════════════════════════════════════════════════════
#  SAVE
# ═══════════════════════════════════════════════════════════════════════════
prs.save(str(OUTPUT))
print(f"✅ Presentation saved to: {OUTPUT}")
print(f"   Total slides: {len(prs.slides)}")
