const pptxgen = require("pptxgenjs");

const pres = new pptxgen();
pres.layout = "LAYOUT_16x9";
pres.author = "Graduation Project";
pres.title = "Automated Seismic Fault Detection Using 3D Deep Learning";

// ── Color palette (dark theme) ──
const C = {
  bg:      "0A0E17",
  surface: "111827",
  card:    "1A2236",
  border:  "2A3654",
  white:   "F1F5F9",
  muted:   "94A3B8",
  dim:     "64748B",
  blue:    "3B82F6",
  blueL:   "60A5FA",
  cyan:    "06B6D4",
  green:   "22C55E",
  purple:  "8B5CF6",
  orange:  "F97316",
  pink:    "EC4899",
  teal:    "14B8A6",
  warning: "F59E0B",
  danger:  "EF4444",
};

const FONT = "Calibri";
const MONO = "Consolas";

// ── Helpers ──
function addBg(slide) {
  slide.background = { color: C.bg };
}

function badge(slide, text, color, x, y) {
  slide.addShape(pres.shapes.RECTANGLE, {
    x, y, w: text.length * 0.12 + 0.3, h: 0.3,
    fill: { color, transparency: 85 },
    line: { color, width: 1, transparency: 60 },
    rectRadius: 0.05,
  });
  slide.addText(text.toUpperCase(), {
    x, y, w: text.length * 0.12 + 0.3, h: 0.3,
    fontSize: 9, fontFace: FONT, bold: true, color,
    align: "center", valign: "middle", charSpacing: 1.5,
  });
}

function slideTitle(slide, title, subtitle, badgeText, badgeColor) {
  if (badgeText) badge(slide, badgeText, badgeColor || C.blue, 0.5, 0.35);
  slide.addText(title, {
    x: 0.5, y: badgeText ? 0.7 : 0.35, w: 9, h: 0.6,
    fontSize: 32, fontFace: FONT, bold: true, color: C.white, margin: 0,
  });
  if (subtitle) {
    slide.addText(subtitle, {
      x: 0.5, y: badgeText ? 1.25 : 0.9, w: 8.5, h: 0.5,
      fontSize: 14, fontFace: FONT, color: C.muted, margin: 0,
    });
  }
}

function card(slide, x, y, w, h, opts = {}) {
  slide.addShape(pres.shapes.RECTANGLE, {
    x, y, w, h,
    fill: { color: opts.fill || C.card },
    line: { color: opts.border || C.border, width: 1 },
  });
}

function cardLabel(slide, text, x, y, w) {
  slide.addText(text.toUpperCase(), {
    x: x + 0.15, y, w: w - 0.3, h: 0.22,
    fontSize: 8, fontFace: FONT, bold: true, color: C.dim, charSpacing: 1.2, margin: 0,
  });
}

function mono(slide, text, x, y, w, h, opts = {}) {
  slide.addText(text, {
    x, y, w, h, fontSize: opts.size || 11, fontFace: MONO,
    color: opts.color || C.white, align: opts.align || "left",
    valign: opts.valign || "middle", margin: 0, bold: opts.bold,
  });
}

function footerSlide(slide, num, total) {
  slide.addText("← →  Arrow keys to navigate", {
    x: 0.5, y: 5.2, w: 3, h: 0.25, fontSize: 9, fontFace: FONT, color: C.dim, margin: 0,
  });
  slide.addText(`${num} / ${total}`, {
    x: 8.5, y: 5.2, w: 1, h: 0.25, fontSize: 9, fontFace: MONO, color: C.dim,
    align: "right", margin: 0,
  });
}

const TOTAL = 16;

// ═══════════════════════════════════════════════
// SLIDE 1: TITLE
// ═══════════════════════════════════════════════
{
  const s = pres.addSlide();
  addBg(s);

  // Subtle gradient overlay shapes
  s.addShape(pres.shapes.OVAL, { x: -2, y: -2, w: 6, h: 6, fill: { color: C.blue, transparency: 95 } });
  s.addShape(pres.shapes.OVAL, { x: 7, y: 2, w: 5, h: 5, fill: { color: C.cyan, transparency: 95 } });

  s.addText("Automated Seismic\nFault Detection", {
    x: 0.5, y: 1.0, w: 9, h: 1.8,
    fontSize: 48, fontFace: FONT, bold: true, color: C.white,
    align: "center", valign: "middle", margin: 0, lineSpacingMultiple: 1.0,
  });
  s.addText("Using 3D Deep Learning — Complete Pipeline Walkthrough", {
    x: 1.5, y: 2.8, w: 7, h: 0.5,
    fontSize: 18, fontFace: FONT, color: C.muted, align: "center", margin: 0,
  });

  // Badges
  const badges = [["3D U-Net", C.blue], ["Transfer Learning", C.cyan], ["PyTorch", C.green]];
  badges.forEach(([t, c], i) => {
    const bx = 2.8 + i * 1.7;
    s.addShape(pres.shapes.RECTANGLE, {
      x: bx, y: 3.5, w: 1.5, h: 0.32,
      fill: { color: c, transparency: 85 }, line: { color: c, width: 1, transparency: 50 },
    });
    s.addText(t, {
      x: bx, y: 3.5, w: 1.5, h: 0.32,
      fontSize: 10, fontFace: FONT, bold: true, color: c, align: "center", valign: "middle", margin: 0,
    });
  });

  // Meta info
  s.addText([
    { text: "🎓  Graduation Project", options: { fontSize: 12, color: C.dim } },
    { text: "        🛢️  Petroleum Engineering × AI", options: { fontSize: 12, color: C.dim } },
    { text: "        📅  June 2026", options: { fontSize: 12, color: C.dim } },
  ], { x: 1.5, y: 4.2, w: 7, h: 0.4, fontFace: FONT, align: "center", margin: 0 });

  footerSlide(s, 1, TOTAL);
}

// ═══════════════════════════════════════════════
// SLIDE 2: PIPELINE OVERVIEW
// ═══════════════════════════════════════════════
{
  const s = pres.addSlide();
  addBg(s);
  slideTitle(s, "Complete Pipeline", "10 phases from raw seismic data to fault detection on real field volumes", "Overview", C.blue);

  const phases = [
    ["Phase 1–2", "📥", "Data Loading &\nPreprocessing"],
    ["Phase 3–4", "🏗️", "Splitting &\n3D U-Net"],
    ["Phase 5–6", "⚙️", "Loss &\nTraining"],
    ["Phase 7–8", "🔬", "Evaluation &\nInference"],
    ["Phase 9–10", "📊", "Visualization &\nResults"],
  ];
  phases.forEach(([label, icon, desc], i) => {
    const cx = 0.5 + i * 1.85;
    card(s, cx, 1.9, 1.7, 1.5);
    cardLabel(s, label, cx, 1.97, 1.7);
    s.addText(icon, { x: cx, y: 2.2, w: 1.7, h: 0.45, fontSize: 22, align: "center", margin: 0 });
    s.addText(desc, {
      x: cx + 0.1, y: 2.65, w: 1.5, h: 0.6,
      fontSize: 11, fontFace: FONT, bold: true, color: C.white, align: "center", valign: "top", margin: 0,
    });
  });

  // Flow diagram
  card(s, 0.5, 3.7, 9, 0.7);
  const steps = ["Raw Data", "Preprocess", "DataLoader", "3D U-Net", "Loss + Backprop", "Evaluate", "F3 Inference", "Visualize"];
  const hl = new Set(["3D U-Net", "F3 Inference"]);
  steps.forEach((step, i) => {
    const sx = 0.65 + i * 1.1;
    if (hl.has(step)) {
      s.addShape(pres.shapes.RECTANGLE, {
        x: sx, y: 3.82, w: 0.95, h: 0.35,
        fill: { color: C.blue, transparency: 70 }, line: { color: C.blue, width: 1 },
      });
    } else {
      s.addShape(pres.shapes.RECTANGLE, {
        x: sx, y: 3.82, w: 0.95, h: 0.35,
        fill: { color: C.card }, line: { color: C.border, width: 1 },
      });
    }
    s.addText(step, {
      x: sx, y: 3.82, w: 0.95, h: 0.35,
      fontSize: 7, fontFace: FONT, bold: true, color: hl.has(step) ? C.blueL : C.muted,
      align: "center", valign: "middle", margin: 0,
    });
    if (i < steps.length - 1) {
      s.addText("→", {
        x: sx + 0.95, y: 3.82, w: 0.15, h: 0.35,
        fontSize: 10, color: C.dim, align: "center", valign: "middle", margin: 0,
      });
    }
  });

  footerSlide(s, 2, TOTAL);
}

// ═══════════════════════════════════════════════
// SLIDE 3: PHASE 1 — DATA LOADING
// ═══════════════════════════════════════════════
{
  const s = pres.addSlide();
  addBg(s);
  slideTitle(s, "Data Loading", "Two datasets: synthetic training data and real field data for transfer learning", "Phase 1", C.purple);

  // Left card — Synthetic
  card(s, 0.5, 1.85, 4.3, 3.2, { border: "7C3AED" });
  s.addShape(pres.shapes.RECTANGLE, { x: 0.5, y: 1.85, w: 0.06, h: 3.2, fill: { color: C.purple } });
  s.addText("●  Synthetic Data — FaultSeg3D", {
    x: 0.75, y: 1.92, w: 3.8, h: 0.3, fontSize: 12, fontFace: FONT, bold: true, color: C.purple, margin: 0,
  });
  const synRows = [
    ["data/synthetic/seis/", "200 NPY files"],
    ["data/synthetic/fault/", "200 NPY files"],
    ["Dimensions", "128 × 128 × 128"],
    ["Format", "NumPy float32"],
    ["Seismic content", "Amplitude values"],
    ["Fault content", "Binary mask {0, 1}"],
    ["Source", "Wu et al., 2019"],
  ];
  synRows.forEach(([k, v], i) => {
    const ry = 2.32 + i * 0.34;
    s.addText(k, { x: 0.75, y: ry, w: 2.0, h: 0.28, fontSize: 10, fontFace: MONO, color: C.muted, margin: 0 });
    s.addText(v, { x: 2.8, y: ry, w: 2.0, h: 0.28, fontSize: 10, fontFace: FONT, color: C.white, margin: 0 });
    if (i < synRows.length - 1) {
      s.addShape(pres.shapes.LINE, { x: 0.75, y: ry + 0.3, w: 3.8, h: 0, line: { color: C.border, width: 0.5 } });
    }
  });

  // Right card — Real
  card(s, 5.2, 1.85, 4.3, 3.2, { border: "22C55E" });
  s.addShape(pres.shapes.RECTANGLE, { x: 5.2, y: 1.85, w: 0.06, h: 3.2, fill: { color: C.green } });
  s.addText("●  Real Field Data — Netherlands F3", {
    x: 5.45, y: 1.92, w: 3.8, h: 0.3, fontSize: 12, fontFace: FONT, bold: true, color: C.green, margin: 0,
  });
  const realRows = [
    ["data/f3/f3.segy", "699 MB SEG-Y"],
    ["Dimensions", "651 × 951 × 462"],
    ["Format", "SEG-Y (segyio)"],
    ["Content", "Seismic amplitudes"],
    ["Fault labels", "None — inference only"],
    ["Source", "dGB Open Seismic"],
    ["Purpose", "Transfer learning test"],
  ];
  realRows.forEach(([k, v], i) => {
    const ry = 2.32 + i * 0.34;
    s.addText(k, { x: 5.45, y: ry, w: 2.0, h: 0.28, fontSize: 10, fontFace: MONO, color: C.muted, margin: 0 });
    s.addText(v, { x: 7.5, y: ry, w: 2.0, h: 0.28, fontSize: 10, fontFace: FONT, color: C.white, margin: 0 });
    if (i < realRows.length - 1) {
      s.addShape(pres.shapes.LINE, { x: 5.45, y: ry + 0.3, w: 3.8, h: 0, line: { color: C.border, width: 0.5 } });
    }
  });

  footerSlide(s, 3, TOTAL);
}

// ═══════════════════════════════════════════════
// SLIDE 4: PHASE 2 — PREPROCESSING
// ═══════════════════════════════════════════════
{
  const s = pres.addSlide();
  addBg(s);
  slideTitle(s, "Data Preprocessing", "5-step pipeline transforms raw volumes into model-ready tensors", "Phase 2", C.cyan);

  const steps = [
    ["2.1", "Load NPY Files", "np.load() → (128, 128, 128) float32 for seismic amplitude and fault mask"],
    ["2.2", "Z-Score Normalization", "seismic = (seismic − mean) / (std + 1e−8) → mean ≈ 0, std ≈ 1"],
    ["2.3", "Binarize Fault Mask", "fault = (fault > 0.5).float() → strict binary {0.0, 1.0}"],
    ["2.4", "Data Augmentation", "RandomFlip3D (p=0.5) · RandomRotate90 (p=0.5) · GaussianNoise (p=0.3)"],
    ["2.5", "Add Channel Dim", "(128, 128, 128) → unsqueeze(0) → (1, 128, 128, 128)"],
  ];
  steps.forEach(([num, title, desc], i) => {
    const sy = 1.85 + i * 0.72;
    // Dot + connector
    const dotColor = i === 4 ? C.green : C.cyan;
    s.addShape(pres.shapes.OVAL, { x: 0.7, y: sy + 0.12, w: 0.16, h: 0.16, fill: { color: dotColor } });
    if (i < 4) {
      s.addShape(pres.shapes.LINE, { x: 0.78, y: sy + 0.32, w: 0, h: 0.52, line: { color: C.border, width: 1.5 } });
    }
    // Content
    s.addText(`${num} — ${title}`, {
      x: 1.1, y: sy, w: 3, h: 0.25, fontSize: 12, fontFace: FONT, bold: true, color: C.white, margin: 0,
    });
    s.addText(desc, {
      x: 1.1, y: sy + 0.26, w: 8, h: 0.3, fontSize: 10, fontFace: FONT, color: C.muted, margin: 0,
    });
  });

  footerSlide(s, 4, TOTAL);
}

// ═══════════════════════════════════════════════
// SLIDE 5: PHASE 3 — SPLITTING
// ═══════════════════════════════════════════════
{
  const s = pres.addSlide();
  addBg(s);
  slideTitle(s, "Data Splitting & Batching", "Deterministic split with seed=42 ensures reproducible experiments", "Phase 3", C.teal);

  // Split table
  card(s, 0.5, 1.85, 4.3, 2.6);
  cardLabel(s, "Train / Val / Test Split", 0.5, 1.92, 4.3);
  s.addTable([
    [
      { text: "Set", options: { fill: { color: C.surface }, color: C.dim, bold: true, fontSize: 9, fontFace: FONT } },
      { text: "Samples", options: { fill: { color: C.surface }, color: C.dim, bold: true, fontSize: 9, fontFace: FONT } },
      { text: "Indices", options: { fill: { color: C.surface }, color: C.dim, bold: true, fontSize: 9, fontFace: FONT } },
      { text: "Ratio", options: { fill: { color: C.surface }, color: C.dim, bold: true, fontSize: 9, fontFace: FONT } },
    ],
    [
      { text: "Train", options: { color: C.blueL, bold: true, fontSize: 10, fontFace: FONT } },
      { text: "160", options: { fontSize: 10, fontFace: MONO, color: C.white } },
      { text: "[0:160]", options: { fontSize: 10, fontFace: MONO, color: C.muted } },
      { text: "80%", options: { fontSize: 10, fontFace: FONT, color: C.muted } },
    ],
    [
      { text: "Validation", options: { color: C.warning, bold: true, fontSize: 10, fontFace: FONT } },
      { text: "20", options: { fontSize: 10, fontFace: MONO, color: C.white } },
      { text: "[160:180]", options: { fontSize: 10, fontFace: MONO, color: C.muted } },
      { text: "10%", options: { fontSize: 10, fontFace: FONT, color: C.muted } },
    ],
    [
      { text: "Test", options: { color: C.green, bold: true, fontSize: 10, fontFace: FONT } },
      { text: "20", options: { fontSize: 10, fontFace: MONO, color: C.white } },
      { text: "[180:200]", options: { fontSize: 10, fontFace: MONO, color: C.muted } },
      { text: "10%", options: { fontSize: 10, fontFace: FONT, color: C.muted } },
    ],
  ], { x: 0.65, y: 2.2, w: 4.0, colW: [0.9, 0.8, 1.1, 0.7], border: { pt: 0.5, color: C.border } });

  // Visual bar
  s.addShape(pres.shapes.RECTANGLE, { x: 0.65, y: 3.7, w: 3.2, h: 0.3, fill: { color: C.blue } });
  s.addShape(pres.shapes.RECTANGLE, { x: 3.9, y: 3.7, w: 0.4, h: 0.3, fill: { color: C.warning } });
  s.addShape(pres.shapes.RECTANGLE, { x: 4.35, y: 3.7, w: 0.4, h: 0.3, fill: { color: C.green } });
  s.addText("Train (160)", { x: 0.65, y: 3.7, w: 3.2, h: 0.3, fontSize: 9, fontFace: FONT, bold: true, color: C.white, align: "center", valign: "middle", margin: 0 });
  s.addText("Val", { x: 3.9, y: 3.7, w: 0.4, h: 0.3, fontSize: 8, fontFace: FONT, bold: true, color: C.white, align: "center", valign: "middle", margin: 0 });
  s.addText("Test", { x: 4.35, y: 3.7, w: 0.4, h: 0.3, fontSize: 8, fontFace: FONT, bold: true, color: C.white, align: "center", valign: "middle", margin: 0 });

  // Right side — DataLoader config
  card(s, 5.2, 1.85, 2.0, 1.3);
  cardLabel(s, "Train Loader", 5.2, 1.92, 2.0);
  s.addText("Batch: 4\nShuffle: True\nAugment: ✓", {
    x: 5.35, y: 2.2, w: 1.7, h: 0.85, fontSize: 10, fontFace: FONT, color: C.muted, margin: 0, lineSpacingMultiple: 1.4,
  });

  card(s, 7.5, 1.85, 2.0, 1.3);
  cardLabel(s, "Val / Test Loader", 7.5, 1.92, 2.0);
  s.addText("Batch: 4\nShuffle: False\nAugment: ✗", {
    x: 7.65, y: 2.2, w: 1.7, h: 0.85, fontSize: 10, fontFace: FONT, color: C.muted, margin: 0, lineSpacingMultiple: 1.4,
  });

  // Tensor shape
  card(s, 5.2, 3.4, 4.3, 1.05);
  cardLabel(s, "Tensor Shape per Batch", 5.2, 3.47, 4.3);
  s.addText("(4, 1, 128, 128, 128)", {
    x: 5.2, y: 3.75, w: 4.3, h: 0.35,
    fontSize: 18, fontFace: MONO, bold: true, color: C.cyan, align: "center", margin: 0,
  });
  s.addText("4 samples × 1 channel × 128³ voxels", {
    x: 5.2, y: 4.1, w: 4.3, h: 0.25,
    fontSize: 9, fontFace: FONT, color: C.dim, align: "center", margin: 0,
  });

  footerSlide(s, 5, TOTAL);
}

// ═══════════════════════════════════════════════
// SLIDE 6: PHASE 4 — 3D U-NET
// ═══════════════════════════════════════════════
{
  const s = pres.addSlide();
  addBg(s);
  slideTitle(s, "3D U-Net Architecture", "Encoder–Bottleneck–Decoder with skip connections for volumetric segmentation", "Phase 4", C.blue);

  // Encoder section label
  s.addText("▼  ENCODER", {
    x: 0.5, y: 1.75, w: 9, h: 0.25, fontSize: 9, fontFace: FONT, bold: true, color: C.blueL, charSpacing: 2, align: "center", margin: 0,
  });

  // Architecture blocks — encoder + bottleneck + decoder
  const blocks = [
    { ch: "16ch", sz: "128³", h: 1.3, color: C.blue, side: "enc" },
    { ch: "32ch", sz: "64³", h: 1.05, color: C.blue, side: "enc" },
    { ch: "64ch", sz: "32³", h: 0.8, color: C.blue, side: "enc" },
    { ch: "128ch", sz: "16³", h: 0.6, color: C.blue, side: "enc" },
    { ch: "256ch", sz: "8³", h: 0.45, color: C.orange, side: "bn" },
    { ch: "128ch", sz: "16³", h: 0.6, color: C.purple, side: "dec" },
    { ch: "64ch", sz: "32³", h: 0.8, color: C.purple, side: "dec" },
    { ch: "32ch", sz: "64³", h: 1.05, color: C.purple, side: "dec" },
    { ch: "16ch", sz: "128³", h: 1.3, color: C.purple, side: "dec" },
  ];

  const bw = 0.85;
  const gap = 0.1;
  const totalW = blocks.length * bw + (blocks.length - 1) * gap;
  const startX = (10 - totalW) / 2;
  const baseY = 3.5; // bottom alignment

  blocks.forEach((b, i) => {
    const bx = startX + i * (bw + gap);
    const by = baseY - b.h;
    const fillColor = b.side === "bn" ? C.orange : (b.side === "enc" ? C.blue : C.purple);

    s.addShape(pres.shapes.RECTANGLE, {
      x: bx, y: by, w: bw, h: b.h,
      fill: { color: fillColor, transparency: 80 },
      line: { color: fillColor, width: 1, transparency: b.side === "bn" ? 30 : 50 },
    });
    s.addText(b.ch, {
      x: bx, y: by + 0.05, w: bw, h: 0.25,
      fontSize: 11, fontFace: MONO, bold: true, color: fillColor === C.orange ? C.orange : (b.side === "enc" ? C.blueL : C.purple),
      align: "center", valign: "middle", margin: 0,
    });
    s.addText(b.sz, {
      x: bx, y: by + 0.28, w: bw, h: 0.2,
      fontSize: 9, fontFace: MONO, color: C.dim, align: "center", valign: "middle", margin: 0,
    });

    // Arrow
    if (i < blocks.length - 1) {
      s.addText("→", {
        x: bx + bw, y: baseY - 0.35, w: gap, h: 0.3,
        fontSize: 10, color: C.dim, align: "center", valign: "middle", margin: 0,
      });
    }
  });

  // Decoder label
  s.addText("▲  DECODER", {
    x: 0.5, y: 3.85, w: 9, h: 0.25, fontSize: 9, fontFace: FONT, bold: true, color: C.purple, charSpacing: 2, align: "center", margin: 0,
  });

  // Detail cards
  const details = [
    ["Encoder Block", "Conv3d → BN → ReLU\nConv3d → BN → ReLU\nDownsample: stride-2 conv", C.blue],
    ["Bottleneck", "Conv3d(128→256) → BN → ReLU\nConv3d(256→256) → BN → ReLU\nSpatial: 8 × 8 × 8", C.orange],
    ["Decoder Block", "Upsample(×2, trilinear)\nConcatenate skip connection\nConvBlock (same structure)", C.purple],
  ];
  details.forEach(([label, desc, color], i) => {
    const dx = 0.5 + i * 3.1;
    card(s, dx, 4.2, 2.9, 1.0);
    s.addShape(pres.shapes.RECTANGLE, { x: dx, y: 4.2, w: 0.05, h: 1.0, fill: { color } });
    s.addText(label, { x: dx + 0.15, y: 4.22, w: 2.6, h: 0.2, fontSize: 9, fontFace: FONT, bold: true, color, margin: 0 });
    s.addText(desc, { x: dx + 0.15, y: 4.42, w: 2.6, h: 0.7, fontSize: 9, fontFace: FONT, color: C.muted, margin: 0, lineSpacingMultiple: 1.3 });
  });

  footerSlide(s, 6, TOTAL);
}

// ═══════════════════════════════════════════════
// SLIDE 7: PHASE 5 — LOSS FUNCTION
// ═══════════════════════════════════════════════
{
  const s = pres.addSlide();
  addBg(s);
  slideTitle(s, "Loss Function", "Combined BCE + Dice loss handles the critical class imbalance problem", "Phase 5", C.orange);

  // Problem card
  card(s, 0.5, 1.85, 4.3, 1.6, { border: "EF4444" });
  s.addShape(pres.shapes.RECTANGLE, { x: 0.5, y: 1.85, w: 0.06, h: 1.6, fill: { color: C.danger } });
  s.addText("⚠  The Problem", { x: 0.75, y: 1.92, w: 3.8, h: 0.25, fontSize: 10, fontFace: FONT, bold: true, color: C.danger, margin: 0 });
  s.addText("Severe Class Imbalance", { x: 0.75, y: 2.2, w: 3.8, h: 0.3, fontSize: 16, fontFace: FONT, bold: true, color: C.white, margin: 0 });
  s.addText("Faults occupy <1% of total voxels. Standard loss would ignore faults entirely — predicting \"no fault\" everywhere yields 99% accuracy.", {
    x: 0.75, y: 2.55, w: 3.8, h: 0.7, fontSize: 10, fontFace: FONT, color: C.muted, margin: 0, lineSpacingMultiple: 1.4,
  });

  // Solution card
  card(s, 0.5, 3.65, 4.3, 1.3, { border: "22C55E" });
  s.addShape(pres.shapes.RECTANGLE, { x: 0.5, y: 3.65, w: 0.06, h: 1.3, fill: { color: C.green } });
  s.addText("✓  The Solution", { x: 0.75, y: 3.72, w: 3.8, h: 0.25, fontSize: 10, fontFace: FONT, bold: true, color: C.green, margin: 0 });
  s.addText("L = 0.5 × L_BCE + 0.5 × L_Dice", {
    x: 0.75, y: 4.05, w: 3.8, h: 0.35,
    fontSize: 16, fontFace: MONO, bold: true, color: C.white, align: "center", margin: 0,
  });

  // Right — two component cards
  card(s, 5.2, 1.85, 4.3, 1.5);
  cardLabel(s, "Component 1 — Weighted BCE Loss", 5.2, 1.92, 4.3);
  s.addText("L_BCE = −[10·y·log(ŷ) + (1−y)·log(1−ŷ)]", {
    x: 5.35, y: 2.25, w: 4.0, h: 0.3, fontSize: 11, fontFace: MONO, color: C.cyan, margin: 0,
  });
  s.addText("pos_weight = 10.0\nFalse negatives penalized 10× more than false positives.\nForces the model to find faults even when rare.", {
    x: 5.35, y: 2.6, w: 4.0, h: 0.65, fontSize: 10, fontFace: FONT, color: C.muted, margin: 0, lineSpacingMultiple: 1.4,
  });

  card(s, 5.2, 3.55, 4.3, 1.4);
  cardLabel(s, "Component 2 — Dice Loss", 5.2, 3.62, 4.3);
  s.addText("L_Dice = 1 − 2·|pred∩target| / (|pred| + |target|)", {
    x: 5.35, y: 3.9, w: 4.0, h: 0.3, fontSize: 11, fontFace: MONO, color: C.cyan, margin: 0,
  });
  s.addText("Directly optimizes overlap between prediction and ground truth.\nNaturally handles class imbalance — small objects contribute equally.", {
    x: 5.35, y: 4.25, w: 4.0, h: 0.6, fontSize: 10, fontFace: FONT, color: C.muted, margin: 0, lineSpacingMultiple: 1.4,
  });

  footerSlide(s, 7, TOTAL);
}

// ═══════════════════════════════════════════════
// SLIDE 8: PHASE 6 — TRAINING LOOP
// ═══════════════════════════════════════════════
{
  const s = pres.addSlide();
  addBg(s);
  slideTitle(s, "Training Loop", "Adam optimizer with learning rate scheduling and early stopping", "Phase 6", C.green);

  // Config table
  card(s, 0.5, 1.85, 4.3, 3.2);
  cardLabel(s, "Configuration", 0.5, 1.92, 4.3);
  const configRows = [
    ["Optimizer", "Adam (lr=1e-4, wd=1e-5)"],
    ["Scheduler", "ReduceLROnPlateau"],
    ["Patience", "10 epochs"],
    ["LR Factor", "0.5"],
    ["Batch Size", "4"],
    ["Max Epochs", "100"],
    ["Early Stop", "20 epochs patience"],
    ["Checkpoint", "Validation F1"],
  ];
  configRows.forEach(([k, v], i) => {
    const ry = 2.22 + i * 0.34;
    s.addText(k, { x: 0.65, y: ry, w: 1.4, h: 0.28, fontSize: 10, fontFace: FONT, color: C.muted, margin: 0 });
    s.addText(v, { x: 2.1, y: ry, w: 2.5, h: 0.28, fontSize: 10, fontFace: MONO, color: C.white, margin: 0 });
    if (i < configRows.length - 1) {
      s.addShape(pres.shapes.LINE, { x: 0.65, y: ry + 0.3, w: 3.9, h: 0, line: { color: C.border, width: 0.5 } });
    }
  });

  // Pseudocode
  card(s, 5.2, 1.85, 4.3, 3.2);
  cardLabel(s, "Training Loop Flow", 5.2, 1.92, 4.3);
  const codeLines = [
    ["FOR epoch in range(100):", C.dim],
    ["  ├─ TRAIN   model.train()", C.green],
    ["  │   output = model(seismic)", C.muted],
    ["  │   loss = criterion(output, fault)", C.muted],
    ["  │   loss.backward() → step()", C.muted],
    ["  ├─ VAL     model.eval()", C.warning],
    ["  │   compute F1, IoU, Dice", C.muted],
    ["  ├─ SCHED   scheduler.step(val_F1)", C.cyan],
    ["  ├─ SAVE    if val_F1 improved", C.purple],
    ["  └─ STOP    if no improvement × 20", C.danger],
  ];
  codeLines.forEach(([text, color], i) => {
    s.addText(text, {
      x: 5.35, y: 2.22 + i * 0.27, w: 4.0, h: 0.25,
      fontSize: 9.5, fontFace: MONO, color, margin: 0,
    });
  });

  footerSlide(s, 8, TOTAL);
}

// ═══════════════════════════════════════════════
// SLIDE 9: PHASE 7 — EVALUATION
// ═══════════════════════════════════════════════
{
  const s = pres.addSlide();
  addBg(s);
  slideTitle(s, "Evaluation Metrics", "Comprehensive metrics on 20 test volumes — threshold at 0.5", "Phase 7", C.pink);

  // Metrics table
  card(s, 0.5, 1.85, 5.0, 3.0);
  cardLabel(s, "Metrics Definition", 0.5, 1.92, 5.0);
  s.addTable([
    [
      { text: "Metric", options: { fill: { color: C.surface }, color: C.dim, bold: true, fontSize: 9, fontFace: FONT } },
      { text: "Formula", options: { fill: { color: C.surface }, color: C.dim, bold: true, fontSize: 9, fontFace: FONT } },
      { text: "Interpretation", options: { fill: { color: C.surface }, color: C.dim, bold: true, fontSize: 9, fontFace: FONT } },
    ],
    [
      { text: "Precision", options: { bold: true, fontSize: 10, fontFace: FONT, color: C.white } },
      { text: "TP/(TP+FP)", options: { fontSize: 10, fontFace: MONO, color: C.cyan } },
      { text: "Of predicted faults, how many are real?", options: { fontSize: 9, fontFace: FONT, color: C.muted } },
    ],
    [
      { text: "Recall", options: { bold: true, fontSize: 10, fontFace: FONT, color: C.white } },
      { text: "TP/(TP+FN)", options: { fontSize: 10, fontFace: MONO, color: C.cyan } },
      { text: "Of real faults, how many were found?", options: { fontSize: 9, fontFace: FONT, color: C.muted } },
    ],
    [
      { text: "F1-Score", options: { bold: true, fontSize: 10, fontFace: FONT, color: C.blueL } },
      { text: "2TP/(2TP+FP+FN)", options: { fontSize: 10, fontFace: MONO, color: C.cyan } },
      { text: "Harmonic mean — primary metric", options: { fontSize: 9, fontFace: FONT, color: C.muted } },
    ],
    [
      { text: "IoU", options: { bold: true, fontSize: 10, fontFace: FONT, color: C.white } },
      { text: "TP/(TP+FP+FN)", options: { fontSize: 10, fontFace: MONO, color: C.cyan } },
      { text: "Intersection over Union", options: { fontSize: 9, fontFace: FONT, color: C.muted } },
    ],
    [
      { text: "Dice", options: { bold: true, fontSize: 10, fontFace: FONT, color: C.white } },
      { text: "= F1 (binary)", options: { fontSize: 10, fontFace: MONO, color: C.cyan } },
      { text: "Overlap coefficient", options: { fontSize: 9, fontFace: FONT, color: C.muted } },
    ],
  ], { x: 0.65, y: 2.2, w: 4.7, colW: [0.9, 1.5, 2.3], border: { pt: 0.5, color: C.border } });

  // Results cards (held-out 20-volume test set, threshold 0.5; tuned values noted)
  const metrics = [
    ["F1-Score", "0.86", "± 0.03 · 0.88 tuned", C.green, "✓ Meets 0.87 (tuned)"],
    ["IoU", "0.76", "± 0.05 · 0.78 tuned", C.blue, ""],
    ["Precision", "0.79", "± 0.04 · 0.86 tuned", C.cyan, ""],
    ["Recall", "0.95", "± 0.03 · finds 95%", C.purple, ""],
  ];
  metrics.forEach(([name, val, std, color, badge], i) => {
    const row = Math.floor(i / 2);
    const col = i % 2;
    const mx = 5.9 + col * 2.0;
    const my = 1.85 + row * 1.55;
    card(s, mx, my, 1.85, 1.35);
    cardLabel(s, name, mx, my + 0.07, 1.85);
    s.addText(val, {
      x: mx, y: my + 0.35, w: 1.85, h: 0.5,
      fontSize: 28, fontFace: MONO, bold: true, color, align: "center", valign: "middle", margin: 0,
    });
    s.addText(std, {
      x: mx, y: my + 0.85, w: 1.85, h: 0.2,
      fontSize: 9, fontFace: FONT, color: C.dim, align: "center", margin: 0,
    });
    // Benchmark badge — only where it is actually true (F1 at tuned threshold)
    if (badge) {
      s.addShape(pres.shapes.RECTANGLE, {
        x: mx + 0.18, y: my + 1.05, w: 1.49, h: 0.22,
        fill: { color: C.green, transparency: 85 },
      });
      s.addText(badge, {
        x: mx + 0.18, y: my + 1.05, w: 1.49, h: 0.22,
        fontSize: 7.5, fontFace: FONT, bold: true, color: C.green, align: "center", valign: "middle", margin: 0,
      });
    }
  });

  footerSlide(s, 9, TOTAL);
}

// ═══════════════════════════════════════════════
// SLIDE 10: PHASE 8 — INFERENCE
// ═══════════════════════════════════════════════
{
  const s = pres.addSlide();
  addBg(s);
  slideTitle(s, "Transfer Learning Inference", "Sliding window approach processes the full F3 volume (651 × 951 × 462)", "Phase 8", C.teal);

  // Left — sliding window config
  card(s, 0.5, 1.85, 4.3, 1.5);
  cardLabel(s, "Sliding Window Strategy", 0.5, 1.92, 4.3);
  const swRows = [
    ["Patch size", "128 × 128 × 128"],
    ["Overlap", "32 voxels"],
    ["Stride", "96 voxels"],
    ["Total patches", "~500–1000"],
    ["Stitching", "Average overlaps"],
  ];
  swRows.forEach(([k, v], i) => {
    const ry = 2.22 + i * 0.22;
    s.addText(k, { x: 0.65, y: ry, w: 1.5, h: 0.2, fontSize: 10, fontFace: FONT, color: C.muted, margin: 0 });
    s.addText(v, { x: 2.2, y: ry, w: 2.4, h: 0.2, fontSize: 10, fontFace: MONO, color: C.white, margin: 0 });
  });

  // Patch grid visualization
  card(s, 0.5, 3.55, 4.3, 1.4);
  cardLabel(s, "Patch Grid Concept", 0.5, 3.62, 4.3);
  for (let r = 0; r < 2; r++) {
    for (let c = 0; c < 6; c++) {
      const gx = 0.7 + c * 0.65;
      const gy = 3.9 + r * 0.5;
      s.addShape(pres.shapes.RECTANGLE, {
        x: gx, y: gy, w: 0.55, h: 0.38,
        fill: { color: C.blue, transparency: r === 0 && c % 2 === 0 ? 50 : 60 },
        line: { color: C.blue, width: 0.5, transparency: 50 },
      });
      s.addText(String(r * 6 + c + 1), {
        x: gx, y: gy, w: 0.55, h: 0.38,
        fontSize: 8, fontFace: MONO, color: C.blueL, align: "center", valign: "middle", margin: 0,
      });
    }
  }

  // Right — pipeline steps
  const pipeSteps = [
    ["Load F3 SEG-Y", "segyio.open() → (651, 951, 462) → z-score normalize"],
    ["Extract Patches", "Sliding window with stride=96, overlap=32 across all 3 dims"],
    ["Batch Predict", "Model inference on batches → probability maps [0, 1]"],
    ["Stitch & Average", "Reconstruct full volume, average overlapping predictions"],
    ["Save Output", "f3_prediction.npy — full volume fault probability map"],
  ];
  pipeSteps.forEach(([title, desc], i) => {
    const py = 1.85 + i * 0.6;
    const dotColor = i === 4 ? C.green : C.teal;
    s.addShape(pres.shapes.OVAL, { x: 5.3, y: py + 0.1, w: 0.14, h: 0.14, fill: { color: dotColor } });
    if (i < 4) {
      s.addShape(pres.shapes.LINE, { x: 5.37, y: py + 0.28, w: 0, h: 0.42, line: { color: C.border, width: 1.5 } });
    }
    s.addText(title, { x: 5.6, y: py, w: 3.5, h: 0.22, fontSize: 12, fontFace: FONT, bold: true, color: C.white, margin: 0 });
    s.addText(desc, { x: 5.6, y: py + 0.24, w: 3.8, h: 0.28, fontSize: 9, fontFace: FONT, color: C.muted, margin: 0 });
  });

  // Transfer learning callout
  card(s, 5.2, 4.75, 4.3, 0.55, { border: "F59E0B" });
  s.addText("⚡  Transfer Learning Moment:\nSynthetic-trained model → Real field predictions", {
    x: 5.35, y: 4.78, w: 4.0, h: 0.48,
    fontSize: 10, fontFace: FONT, bold: true, color: C.warning, align: "center", valign: "middle", margin: 0,
  });

  footerSlide(s, 10, TOTAL);
}

// ═══════════════════════════════════════════════
// SLIDE 11: PHASE 9 — VISUALIZATION
// ═══════════════════════════════════════════════
{
  const s = pres.addSlide();
  addBg(s);
  slideTitle(s, "Visualization", "Multi-view analysis: 2D slices, 3D surfaces, and training diagnostics", "Phase 9", C.purple);

  // 2D Slices card
  card(s, 0.5, 1.85, 2.9, 3.0);
  cardLabel(s, "2D Slice Views", 0.5, 1.92, 2.9);
  s.addText("Seismic (gray) + Fault overlay (red, α=0.5)\n\n3 views per volume:\n• Inline slice\n• Crossline slice\n• Timeslice\n\nComparison: Prediction vs\nGround Truth vs Difference", {
    x: 0.65, y: 2.2, w: 2.6, h: 2.4, fontSize: 10, fontFace: FONT, color: C.muted, margin: 0, lineSpacingMultiple: 1.3,
  });

  // 3D card
  card(s, 3.6, 1.85, 2.8, 3.0);
  cardLabel(s, "3D Isosurface (PyVista)", 3.6, 1.92, 2.8);
  // Simplified 3D box visualization
  s.addShape(pres.shapes.RECTANGLE, { x: 4.1, y: 2.4, w: 1.6, h: 1.6, fill: { color: C.bg }, line: { color: C.border, width: 1 } });
  // Fault lines
  s.addShape(pres.shapes.LINE, { x: 4.4, y: 2.5, w: 0, h: 1.4, line: { color: C.danger, width: 1.5 }, rotate: -15 });
  s.addShape(pres.shapes.LINE, { x: 4.9, y: 2.6, w: 0, h: 1.2, line: { color: C.danger, width: 1.5 }, rotate: 10 });
  s.addShape(pres.shapes.LINE, { x: 5.3, y: 2.5, w: 0, h: 1.4, line: { color: C.danger, width: 1.5 }, rotate: -8 });
  s.addText("Red = fault planes\nThreshold = 0.5", {
    x: 3.75, y: 4.1, w: 2.5, h: 0.5, fontSize: 10, fontFace: FONT, color: C.dim, align: "center", margin: 0,
  });

  // Training curves card
  card(s, 6.6, 1.85, 2.9, 3.0);
  cardLabel(s, "Training Curves", 6.6, 1.92, 2.9);
  // Loss curve (downward)
  s.addText("Training Loss ↓", { x: 6.75, y: 2.2, w: 2.6, h: 0.2, fontSize: 9, fontFace: FONT, color: C.dim, margin: 0 });
  s.addShape(pres.shapes.LINE, { x: 6.8, y: 2.7, w: 2.0, h: 0, line: { color: C.border, width: 0.5 } });
  s.addShape(pres.shapes.LINE, { x: 6.8, y: 2.5, w: 0.4, h: 0, line: { color: C.danger, width: 2 }, rotate: 30 });
  s.addShape(pres.shapes.LINE, { x: 7.2, y: 2.65, w: 0.8, h: 0, line: { color: C.danger, width: 2 }, rotate: 10 });
  s.addShape(pres.shapes.LINE, { x: 8.0, y: 2.72, w: 0.8, h: 0, line: { color: C.danger, width: 2 }, rotate: 3 });

  // F1 curve (upward)
  s.addText("Validation F1 ↑", { x: 6.75, y: 3.1, w: 2.6, h: 0.2, fontSize: 9, fontFace: FONT, color: C.dim, margin: 0 });
  s.addShape(pres.shapes.LINE, { x: 6.8, y: 3.55, w: 2.0, h: 0, line: { color: C.border, width: 0.5 } });
  s.addShape(pres.shapes.LINE, { x: 6.8, y: 3.6, w: 0.4, h: 0, line: { color: C.green, width: 2 }, rotate: -30 });
  s.addShape(pres.shapes.LINE, { x: 7.2, y: 3.45, w: 0.8, h: 0, line: { color: C.green, width: 2 }, rotate: -10 });
  s.addShape(pres.shapes.LINE, { x: 8.0, y: 3.35, w: 0.8, h: 0, line: { color: C.green, width: 2 }, rotate: -3 });

  s.addText("Monitored via TensorBoard", {
    x: 6.75, y: 3.9, w: 2.6, h: 0.2, fontSize: 9, fontFace: FONT, color: C.dim, margin: 0,
  });

  footerSlide(s, 11, TOTAL);
}

// ═══════════════════════════════════════════════
// SLIDE 12: PHASE 10 — DELIVERABLES
// ═══════════════════════════════════════════════
{
  const s = pres.addSlide();
  addBg(s);
  slideTitle(s, "Final Deliverables", "Complete output package: trained model, figures, metrics, and analysis notebook", "Phase 10", C.orange);

  // File tree
  card(s, 0.5, 1.85, 4.3, 3.2);
  cardLabel(s, "Output Files", 0.5, 1.92, 4.3);
  const tree = [
    "outputs/",
    "  ├── checkpoints/",
    "  │   └── best_model.pth    ~5–10 MB",
    "  ├── figures/",
    "  │   ├── training_curves.png",
    "  │   ├── test_metrics_bar.png",
    "  │   ├── f3_inline.png",
    "  │   ├── f3_crossline.png",
    "  │   └── f3_3d_faults.png",
    "  ├── f3_prediction.npy",
    "  ├── evaluation_results.txt",
    "  └── test_metrics_per_volume.csv",
    "logs/tensorboard/",
    "  └── events.out.tfevents.*",
    "notebooks/",
    "  └── results.ipynb",
  ];
  tree.forEach((line, i) => {
    const color = line.includes("outputs/") || line.includes("logs/") || line.includes("notebooks/") ? C.blueL : C.muted;
    s.addText(line, {
      x: 0.65, y: 2.2 + i * 0.2, w: 4.0, h: 0.2,
      fontSize: 9, fontFace: MONO, color, margin: 0,
    });
  });

  // Commands
  card(s, 5.2, 1.85, 4.3, 1.6);
  cardLabel(s, "Commands to Run", 5.2, 1.92, 4.3);
  const cmds = [
    ["# One command:", C.dim],
    ["$ python -m src.train", C.cyan],
    ["", C.dim],
    ["# Step by step:", C.dim],
    ["$ python -m src.evaluate", C.muted],
    ["$ python -m src.inference --mode f3", C.muted],
    ["$ python -m src.visualize", C.muted],
  ];
  cmds.forEach(([text, color], i) => {
    s.addText(text, {
      x: 5.35, y: 2.2 + i * 0.2, w: 4.0, h: 0.2,
      fontSize: 10, fontFace: MONO, color, margin: 0,
    });
  });

  // Project structure
  card(s, 5.2, 3.65, 4.3, 1.35);
  cardLabel(s, "Project Structure", 5.2, 3.72, 4.3);
  const proj = [
    ["src/", "7 Python modules"],
    ["configs/", "YAML configuration"],
    ["data/", "Synthetic + F3 data"],
    ["notebooks/", "Results analysis"],
    ["outputs/", "Checkpoints + figures"],
  ];
  proj.forEach(([dir, desc], i) => {
    s.addText(dir, { x: 5.35, y: 4.0 + i * 0.2, w: 1.2, h: 0.2, fontSize: 10, fontFace: MONO, color: C.blueL, margin: 0 });
    s.addText(desc, { x: 6.6, y: 4.0 + i * 0.2, w: 2.5, h: 0.2, fontSize: 10, fontFace: FONT, color: C.dim, margin: 0 });
  });

  footerSlide(s, 12, TOTAL);
}

// ═══════════════════════════════════════════════
// SLIDE 13: PERFORMANCE SUMMARY
// ═══════════════════════════════════════════════
{
  const s = pres.addSlide();
  addBg(s);
  slideTitle(s, "Performance Summary", "Published 0.87 benchmark met on the held-out synthetic test set; partial transfer demonstrated on real F3 data", "Results", C.green);

  // Bar chart
  card(s, 0.5, 1.85, 5.5, 3.2);
  cardLabel(s, "Test Set Metrics (20 volumes)", 0.5, 1.92, 5.5);
  s.addChart(pres.charts.BAR, [{
    name: "Score",
    labels: ["F1", "IoU", "Dice", "Precision", "Recall"],
    values: [0.86, 0.76, 0.86, 0.79, 0.95],
  }], {
    x: 0.7, y: 2.2, w: 5.1, h: 2.6,
    barDir: "col",
    chartColors: [C.green],
    showValue: true,
    dataLabelPosition: "outEnd",
    dataLabelColor: C.white,
    dataLabelFontSize: 11,
    catAxisLabelColor: C.muted,
    valAxisLabelColor: C.muted,
    catAxisLabelFontSize: 10,
    valGridLine: { color: C.border, size: 0.5 },
    catGridLine: { style: "none" },
    showLegend: false,
    valAxisMinVal: 0,
    valAxisMaxVal: 1.0,
  });

  // Achievements
  card(s, 6.3, 1.85, 3.2, 3.2);
  cardLabel(s, "Key Achievements", 6.3, 1.92, 3.2);
  const achievements = [
    "Complete 3D U-Net (6.4M params)",
    "Transfer learning: synthetic → real",
    "F1 0.877 (tuned) — meets published 0.87 benchmark",
    "Industry-aligned workflow",
    "Fully reproducible",
    "Documented codebase",
  ];
  achievements.forEach((text, i) => {
    const ay = 2.22 + i * 0.42;
    s.addText("✓", { x: 6.4, y: ay, w: 0.3, h: 0.3, fontSize: 12, color: C.green, fontFace: FONT, margin: 0 });
    s.addText(text, { x: 6.75, y: ay, w: 2.6, h: 0.3, fontSize: 10, fontFace: FONT, color: C.muted, margin: 0, valign: "middle" });
  });

  footerSlide(s, 13, TOTAL);
}

// ═══════════════════════════════════════════════
// SLIDE 14: THRESHOLD SENSITIVITY
// ═══════════════════════════════════════════════
{
  const s = pres.addSlide();
  addBg(s);
  slideTitle(s, "Threshold Sensitivity & Operating Point",
    "Why 0.25 is the recommended display threshold for real seismic data", "Results", C.green);

  // left — threshold sweep table (F3 deep interior)
  card(s, 0.5, 1.7, 4.3, 2.0);
  cardLabel(s, "Threshold sweep — F3 (deep interior)", 0.5, 1.78, 4.3);
  mono(s, [
    "thr    fault%   largest    coh",
    "0.50   0.25%     8,838    0.95",
    "0.30   0.76%    35,946    0.97",
    "0.25   1.00%    46,665    0.97  <=",
    "0.20   1.34%    60,885    0.98",
    "0.15   1.86%    80,672    0.98",
  ].join("\n"), 0.7, 2.02, 4.0, 1.55, { size: 11, valign: "top" });

  // left — explanation bullets (the three required points)
  const tb = [
    ["0.5 underestimates continuity", "it slices through low-probability fault surfaces — largest fault grows 8.8k -> 80.7k voxels as 0.5 -> 0.15", C.danger],
    ["0.25 = operating point", "~1% fault fraction (geologically realistic), still 0.97 coherent", C.green],
    ["Coherent, not noise", "95-98% of voxels lie in connected components spanning tens of inlines, at every threshold", C.cyan],
  ];
  let by = 3.9;
  tb.forEach(([h, t, col]) => {
    s.addText(h, { x: 0.5, y: by, w: 4.3, h: 0.25, fontSize: 12, bold: true, color: col, fontFace: FONT, margin: 0 });
    s.addText(t, { x: 0.5, y: by + 0.24, w: 4.3, h: 0.45, fontSize: 9.5, color: C.muted, fontFace: FONT, margin: 0 });
    by += 0.78;
  });

  // right — the 6-threshold inline figure + caption
  try {
    s.addImage({ path: require("path").join(__dirname, "outputs", "figures", "threshold_2d_grid.png"),
      x: 5.0, y: 1.75, w: 4.5, h: 2.25 });
  } catch (e) { /* figure optional */ }
  s.addText("Same inline at six thresholds: the fault network fills in and connects as the threshold drops — it does not turn into noise (coherence stays 0.95-0.98).",
    { x: 5.0, y: 4.05, w: 4.5, h: 0.9, fontSize: 10, color: C.muted, fontFace: FONT, margin: 0 });

  footerSlide(s, 14, TOTAL);
}

// ═══════════════════════════════════════════════
// SLIDE 15: CONCLUSIONS
// ═══════════════════════════════════════════════
{
  const s = pres.addSlide();
  addBg(s);
  slideTitle(s, "Conclusions & Future Work", "Demonstrating AI's potential in petroleum engineering", "Conclusions", C.blue);

  // What this proves
  card(s, 0.5, 1.85, 4.3, 1.2, { border: C.blue });
  s.addShape(pres.shapes.RECTANGLE, { x: 0.5, y: 1.85, w: 0.06, h: 1.2, fill: { color: C.blue } });
  s.addText("Deep learning can effectively automate seismic fault detection using transfer learning from synthetic to real data — eliminating the need for expensive manual fault labels.", {
    x: 0.75, y: 1.95, w: 3.8, h: 0.9, fontSize: 11, fontFace: FONT, color: C.muted, margin: 0, lineSpacingMultiple: 1.4,
  });

  // 4 advantages
  const advs = [["⚡", "Fast", "Minutes vs weeks"], ["🎯", "Consistent", "Same result every time"], ["📈", "Scalable", "Multiple volumes"], ["🔬", "Objective", "No human bias"]];
  advs.forEach(([icon, title, desc], i) => {
    const col = i % 2;
    const row = Math.floor(i / 2);
    const ax = 0.5 + col * 2.2;
    const ay = 3.25 + row * 0.9;
    card(s, ax, ay, 2.05, 0.75);
    s.addText(icon, { x: ax + 0.1, y: ay + 0.1, w: 0.4, h: 0.4, fontSize: 18, margin: 0 });
    s.addText(title, { x: ax + 0.5, y: ay + 0.1, w: 1.4, h: 0.25, fontSize: 12, fontFace: FONT, bold: true, color: C.white, margin: 0 });
    s.addText(desc, { x: ax + 0.5, y: ay + 0.38, w: 1.4, h: 0.25, fontSize: 9, fontFace: FONT, color: C.dim, margin: 0 });
  });

  // Short-term
  card(s, 5.2, 1.85, 4.3, 1.5);
  s.addText("SHORT-TERM", { x: 5.35, y: 1.92, w: 4.0, h: 0.2, fontSize: 9, fontFace: FONT, bold: true, color: C.warning, charSpacing: 1.5, margin: 0 });
  s.addText([
    { text: "→  Attention mechanisms for better boundaries", options: { breakLine: true } },
    { text: "→  Multi-scale fusion for different fault sizes", options: { breakLine: true } },
    { text: "→  Mixed precision training for speed", options: {} },
  ], { x: 5.35, y: 2.2, w: 4.0, h: 0.95, fontSize: 11, fontFace: FONT, color: C.muted, margin: 0, lineSpacingMultiple: 1.5 });

  // Long-term
  card(s, 5.2, 3.55, 4.3, 1.65);
  s.addText("LONG-TERM", { x: 5.35, y: 3.62, w: 4.0, h: 0.2, fontSize: 9, fontFace: FONT, bold: true, color: C.purple, charSpacing: 1.5, margin: 0 });
  s.addText([
    { text: "→  Semi-supervised learning", options: { breakLine: true } },
    { text: "→  Foundation model fine-tuning", options: { breakLine: true } },
    { text: "→  Fault attribute estimation (dip, azimuth)", options: { breakLine: true } },
    { text: "→  Real-time field deployment", options: {} },
  ], { x: 5.35, y: 3.9, w: 4.0, h: 1.1, fontSize: 11, fontFace: FONT, color: C.muted, margin: 0, lineSpacingMultiple: 1.5 });

  footerSlide(s, 15, TOTAL);
}

// ═══════════════════════════════════════════════
// SLIDE 16: THANK YOU
// ═══════════════════════════════════════════════
{
  const s = pres.addSlide();
  addBg(s);
  s.addShape(pres.shapes.OVAL, { x: -1, y: -1, w: 5, h: 5, fill: { color: C.blue, transparency: 95 } });
  s.addShape(pres.shapes.OVAL, { x: 7, y: 3, w: 5, h: 5, fill: { color: C.cyan, transparency: 95 } });

  s.addText("Thank You", {
    x: 0.5, y: 1.5, w: 9, h: 1.2,
    fontSize: 54, fontFace: FONT, bold: true, color: C.blueL, align: "center", valign: "middle", margin: 0,
  });
  s.addText("Questions?", {
    x: 0.5, y: 2.8, w: 9, h: 0.6,
    fontSize: 22, fontFace: FONT, color: C.muted, align: "center", margin: 0,
  });

  // Contact info
  s.addText([
    { text: "📧  [Your Email]", options: { fontSize: 13, color: C.dim } },
    { text: "          💻  [GitHub Repository]", options: { fontSize: 13, color: C.dim } },
    { text: "          📖  README.md + TRAINING_GUIDE.md", options: { fontSize: 13, color: C.dim } },
  ], { x: 1.5, y: 3.8, w: 7, h: 0.4, fontFace: FONT, align: "center", margin: 0 });

  footerSlide(s, 16, TOTAL);
}

// ═══════════════════════════════════════════════
// WRITE FILE
// ═══════════════════════════════════════════════
const outPath = require("path").join(__dirname, "Seismic_Fault_Detection_Presentation.pptx");
pres.writeFile({ fileName: outPath }).then(() => {
  console.log("PPTX saved to:", outPath);
}).catch(err => {
  console.error("Error:", err);
  process.exit(1);
});
