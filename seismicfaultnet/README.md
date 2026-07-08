# SeismicFaultNet — Subsurface Command 🌋

A presentation-grade **Streamlit dashboard** for 3D seismic fault detection: cube
exploration, preprocessing comparison, fault overlay, an **Uncertainty & XAI studio**,
interactive **3D fault surfaces**, and a **bilingual (EN/AR) LLM report** with PDF export.
Inference-only. Runs on a single 16 GB GPU (or CPU).

## Quickstart (Windows)
```bat
seismicfaultnet\run.bat
```
First run creates a venv and installs dependencies, then opens
**http://localhost:8501**. For your NVIDIA GPU (recommended for the live demo):
```
pip install torch==2.6.0 --index-url https://download.pytorch.org/whl/cu124
```

## Quickstart (Linux/Mac)
```bash
bash seismicfaultnet/run.sh
```

## What each page does
1. **Mission Overview** — model card (real numbers), pipeline, live GPU badge.
2. **Data Explorer** — load a volume; synced inline/crossline/timeslice + 3D preview.
3. **Preprocessing Lab** — original vs clipped vs normalized, with histograms + the *why*.
4. **Fault Detection** — ROI, run (progress + VRAM + OOM ladder), red overlay, auto-cache.
5. **Uncertainty & XAI** — TTA mean/std/entropy + Grad-CAM/saliency/occlusion, explained.
6. **3D Fault Viewer** — marching-cubes surfaces, colored by depth or confidence.
7. **AI Report (EN/AR)** — bilingual report from the stats JSON + branded Arabic PDF.
8. **Export & Settings** — download mask/prob/stats/PDF, cache manager, config viewer.

## Design system — "Subsurface Command v2"
- **Dual theme:** dark (primary, deep-subsurface) + a light "paper-log" theme — toggle in the
  sidebar (**Appearance**). One token source in [`app/theme.py`](app/theme.py) (`build_css(mode)`);
  Plotly viewers follow the active theme.
- **Type:** Space Grotesk (display) · Inter (body) · JetBrains Mono (data readouts) · Cairo (Arabic).
- **Signature:** the live **wiggle-trace header** (a real amplitude trace from your volume, with a
  slow scan shimmer and amber glow at faults).
- **Motion & a11y:** 160–240 ms transitions, focus-visible rings, WCAG-AA contrast in both themes,
  full `prefers-reduced-motion` off-switch.
- **Bilingual:** the AI report renders Arabic **RTL** with an Arabic-capable font + branded Arabic PDF.
- Design docs: [`docs/AUDIT_UIUX.md`](docs/AUDIT_UIUX.md) · [`docs/REDESIGN_PLAN.md`](docs/REDESIGN_PLAN.md)
  · [`docs/DECISIONS.md`](docs/DECISIONS.md) · [`docs/LOOP_LOG.md`](docs/LOOP_LOG.md) · [`docs/BEFORE_AFTER.md`](docs/BEFORE_AFTER.md).

## Honesty note (important for the defense)
This model is a **plain 3D U-Net — no dropout, no attention gates**. So:
- Uncertainty uses **Test-Time Augmentation** (not MC-Dropout).
- Explainability uses **Grad-CAM / occlusion / saliency** (not attention maps).
Both are standard, defensible methods and are labeled truthfully throughout.

## Verify
```
seismicfaultnet\.venv\Scripts\python.exe -m pytest seismicfaultnet\tests -q
seismicfaultnet\.venv\Scripts\python.exe -m seismicfaultnet.scripts.smoke_e2e
```

---

## دليل سريع (بالعربية)
**SeismicFaultNet** لوحة تحكم لكشف الصدوع الزلزالية ثلاثية الأبعاد: استكشاف المكعب،
مقارنة المعالجة المسبقة، كشف الصدوع، استوديو **عدم اليقين والتفسير (XAI)**، أسطح صدوع
ثلاثية الأبعاد تفاعلية، و**تقرير ثنائي اللغة (إنجليزي/عربي)** مع تصدير PDF.

**التشغيل (ويندوز):** شغّل `seismicfaultnet\run.bat` ثم افتح http://localhost:8501.

**ملاحظة أمانة علمية:** النموذج شبكة U-Net عادية بلا طبقات إسقاط أو بوابات انتباه، لذا
يُقدَّر عدم اليقين عبر **التعزيز وقت الاختبار (TTA)** ويُستخدم **Grad-CAM** للتفسير — وكلاهما
موضّح بصدق في كل الصفحات.
