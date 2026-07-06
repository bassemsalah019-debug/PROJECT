"""Bilingual (EN/AR) report engine — strategy pattern over three providers.

Input is ONLY the structured stats JSON (never raw seismic). The offline template
provider is deterministic and dependency-light, so the live demo can never fail —
even with no internet and no Ollama. Claude / Ollama providers add fluency when
available. The LLM prompt forbids inventing numbers.
"""

from __future__ import annotations

import os
from dataclasses import dataclass

SECTIONS_EN = ["Executive Summary", "Data Description", "Method", "Findings",
               "Uncertainty Interpretation", "Recommendations"]
SECTIONS_AR = ["الملخص التنفيذي", "وصف البيانات", "المنهجية", "النتائج",
               "تفسير عدم اليقين", "التوصيات"]


@dataclass
class Report:
    en: str
    ar: str
    provider: str


# ---------------------------------------------------------------------------
# Offline deterministic template (Provider C) — the always-available fallback
# ---------------------------------------------------------------------------
def _fmt_pct(x: float) -> str:
    return f"{100 * x:.2f}%"


def _offline_en(stats: dict) -> str:
    v = stats.get("volume", {})
    shape = v.get("shape", "—")
    frac = stats.get("fault_voxel_fraction", 0.0)
    comps = stats.get("component_count", 0)
    largest = stats.get("largest_component_voxels", 0)
    conf = stats.get("mean_fault_confidence", 0.0)
    thr = stats.get("threshold", 0.5)
    dd = stats.get("depth_distribution", {})
    unc = stats.get("mean_uncertainty_std")
    unc_line = (f"Mean prediction dispersion (TTA std) over detected faults is {unc:.3f}."
                if unc is not None else "Uncertainty was not computed for this run.")
    return f"""# SeismicFaultNet — Fault Interpretation Report

## Executive Summary
An automated 3D fault detection was run on a seismic volume of shape {shape}. At an
operating threshold of {thr}, the model flagged {_fmt_pct(frac)} of voxels as faults,
organized into {comps} connected fault bodies (largest {largest:,} voxels). Mean model
confidence over detected faults was {conf:.3f}.

## Data Description
The input is a 3D seismic amplitude volume ({shape}). No fault labels are required at
inference time; the model was trained on synthetic FaultSeg3D data and applied here.

## Method
A 3D U-Net (FaultSeg3D architecture) produces a per-voxel fault probability via
sliding-window inference with Gaussian-blended overlap. Uncertainty is estimated by
Test-Time Augmentation (flips/rotations/noise), summarized as per-voxel mean, standard
deviation, and predictive entropy. This model has no dropout, so MC-Dropout is not used.

## Findings
- Fault voxel fraction: {_fmt_pct(frac)} ({stats.get('fault_voxel_count', 0):,} voxels).
- Connected fault bodies: {comps}; largest {largest:,} voxels.
- Depth distribution — shallow {_fmt_pct(dd.get('shallow_frac', 0))}, mid
  {_fmt_pct(dd.get('mid_frac', 0))}, deep {_fmt_pct(dd.get('deep_frac', 0))}.
- Mean fault confidence {conf:.3f}; max probability {stats.get('max_probability', 0):.3f}.

## Uncertainty Interpretation
{unc_line} Regions of high dispersion/entropy are where the model is least certain and
warrant interpreter review before use in any structural decision.

## Recommendations
Use these detections as an assistive screening layer, not an authoritative
interpretation. Prioritize QC on high-uncertainty regions, and validate large coherent
fault bodies against well and horizon data where available.
"""


def _offline_ar(stats: dict) -> str:
    v = stats.get("volume", {})
    shape = v.get("shape", "—")
    frac = stats.get("fault_voxel_fraction", 0.0)
    comps = stats.get("component_count", 0)
    largest = stats.get("largest_component_voxels", 0)
    conf = stats.get("mean_fault_confidence", 0.0)
    thr = stats.get("threshold", 0.5)
    return f"""# تقرير تفسير الصدوع — SeismicFaultNet

## الملخص التنفيذي
تم تشغيل كشف صدوع ثلاثي الأبعاد آلي على مكعب زلزالي بأبعاد {shape}. عند عتبة تشغيل قدرها
{thr}، صنّف النموذج {_fmt_pct(frac)} من الفوكسلات كصدوع، موزعة على {comps} جسمًا صدعيًا
متصلًا (الأكبر {largest:,} فوكسل). بلغ متوسط ثقة النموذج في الصدوع المكتشفة {conf:.3f}.

## وصف البيانات
المدخل مكعب زلزالي ثلاثي الأبعاد ({shape}). لا حاجة لعلامات صدوع أثناء الاستدلال؛ دُرِّب
النموذج على بيانات FaultSeg3D الاصطناعية وطُبِّق هنا.

## المنهجية
يُنتج نموذج U-Net ثلاثي الأبعاد احتمال صدع لكل فوكسل عبر استدلال بنافذة منزلقة مع دمج
غاوسي. يُقدَّر عدم اليقين عبر التعزيز وقت الاختبار (انعكاسات/تدويرات/ضوضاء) ويُلخَّص
كمتوسط وانحراف معياري وإنتروبيا لكل فوكسل. لا يحتوي النموذج على طبقات إسقاط لذا لا
يُستخدم MC-Dropout.

## النتائج
- نسبة فوكسلات الصدوع: {_fmt_pct(frac)} ({stats.get('fault_voxel_count', 0):,} فوكسل).
- عدد الأجسام الصدعية المتصلة: {comps}؛ الأكبر {largest:,} فوكسل.
- متوسط ثقة الصدع {conf:.3f}؛ أقصى احتمال {stats.get('max_probability', 0):.3f}.

## تفسير عدم اليقين
المناطق ذات التشتت/الإنتروبيا العالية هي الأقل يقينًا وتستحق مراجعة المفسّر قبل استخدامها
في أي قرار بنيوي.

## التوصيات
استخدم هذه النتائج كطبقة فرز مساعِدة لا كتفسير نهائي. أعطِ الأولوية لمراجعة الجودة في
مناطق عدم اليقين العالي، وتحقّق من الأجسام الصدعية الكبيرة مقابل بيانات الآبار والأفق
عند توفرها.
"""


# ---------------------------------------------------------------------------
# Provider dispatch
# ---------------------------------------------------------------------------
def _llm_prompt(stats: dict, lang: str) -> str:
    import json
    sects = SECTIONS_AR if lang == "ar" else SECTIONS_EN
    lang_name = "Modern Standard Arabic" if lang == "ar" else "English"
    return (
        f"You are a geoscience report writer. Using ONLY the JSON statistics below, write a "
        f"fault-interpretation report in {lang_name} with these sections: {', '.join(sects)}. "
        f"Do NOT invent any numbers not present in the JSON. Be clear enough for a non-specialist. "
        f"State that uncertainty is from Test-Time Augmentation (not MC-Dropout) and that the tool "
        f"is assistive.\n\nJSON:\n{json.dumps(stats, ensure_ascii=False, indent=2)}"
    )


def _anthropic(stats: dict, model: str) -> Report:
    from anthropic import Anthropic
    client = Anthropic(api_key=os.environ["ANTHROPIC_API_KEY"])

    def gen(lang: str) -> str:
        msg = client.messages.create(
            model=model, max_tokens=2000,
            messages=[{"role": "user", "content": _llm_prompt(stats, lang)}],
        )
        return "".join(b.text for b in msg.content if getattr(b, "type", "") == "text")

    return Report(en=gen("en"), ar=gen("ar"), provider=f"anthropic:{model}")


def _ollama(stats: dict, model: str) -> Report:
    import json
    import urllib.request
    host = os.environ.get("OLLAMA_HOST", "http://localhost:11434")

    def gen(lang: str) -> str:
        body = json.dumps({"model": model, "prompt": _llm_prompt(stats, lang), "stream": False}).encode()
        req = urllib.request.Request(f"{host}/api/generate", data=body,
                                     headers={"Content-Type": "application/json"})
        with urllib.request.urlopen(req, timeout=120) as r:
            return json.loads(r.read())["response"]

    return Report(en=gen("en"), ar=gen("ar"), provider=f"ollama:{model}")


def generate_report(stats: dict, provider: str = "offline",
                    anthropic_model: str = "claude-sonnet-4-6",
                    ollama_model: str = "qwen2.5:7b-instruct") -> Report:
    """Generate a bilingual report; falls back to the offline template on any error."""
    try:
        if provider == "anthropic" and os.environ.get("ANTHROPIC_API_KEY"):
            return _anthropic(stats, anthropic_model)
        if provider == "ollama":
            return _ollama(stats, ollama_model)
    except Exception:
        pass  # any failure → deterministic offline template (demo never fails)
    return Report(en=_offline_en(stats), ar=_offline_ar(stats), provider="offline-template")
