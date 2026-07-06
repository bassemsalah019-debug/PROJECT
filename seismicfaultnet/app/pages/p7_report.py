"""📄 AI Report — English / العربية, with bilingual branded PDF export."""

from __future__ import annotations

import os

import streamlit as st

from seismicfaultnet.app.components import empty_state, strata
from seismicfaultnet.core import postprocess as pp
from seismicfaultnet.core.report_llm import generate_report


def _ensure_stats(cfg, state) -> dict | None:
    if state.get("stats"):
        return state["stats"]
    prob = state["prob"]
    if prob is None:
        return None
    thr = float(state.get("_active_threshold", cfg.postprocess.threshold))
    unc = state.get("uncertainty")
    post = pp.postprocess(prob, thr, min_voxels=cfg.postprocess.min_component_voxels,
                          morph_iters=cfg.postprocess.morphology_iterations,
                          uncertainty_std=(unc["std"] if unc else None),
                          volume_meta={"shape": list(prob.shape), "label": state.get("volume_label")},
                          run_meta=state.get("last_infer", {}))
    state["post"] = post
    state["stats"] = post.stats
    return post.stats


def render(cfg, state) -> None:
    if state["prob"] is None:
        empty_state("Run **Fault Detection** first — the report is generated from its statistics.")
        return
    stats = _ensure_stats(cfg, state)

    c1, c2 = st.columns([1, 1])
    provider = c1.selectbox("Provider", ["offline", "anthropic", "ollama"],
                            index=["offline", "anthropic", "ollama"].index(cfg.report.provider))
    key_ok = bool(os.environ.get("ANTHROPIC_API_KEY"))
    c2.markdown(f"<div class='sfn-sub' style='margin-top:28px'>Claude key: "
                f"<span class='{'sfn-badge-ok' if key_ok else 'sfn-badge-warn'}'>"
                f"{'set' if key_ok else 'not set'}</span> · offline template always available</div>",
                unsafe_allow_html=True)

    if st.button("Generate report", type="primary"):
        with st.spinner("Writing EN + AR…"):
            rep = generate_report(stats, provider=provider,
                                  anthropic_model=cfg.report.anthropic_model,
                                  ollama_model=cfg.report.ollama_model)
        state["report"] = {"en": rep.en, "ar": rep.ar, "provider": rep.provider}
        st.success(f"Generated via {rep.provider}.")

    rep = state.get("report")
    if not rep:
        st.info("Reports use ONLY the run's statistics JSON (never raw seismic). "
                "The offline template guarantees a report even with no internet.")
        with st.expander("Statistics JSON (report input)"):
            st.json(stats)
        return

    strata()
    t_en, t_ar = st.tabs(["🇬🇧 English", "🇸🇦 العربية"])
    with t_en:
        en = st.text_area("English report (editable)", rep["en"], height=460)
        state["report"]["en"] = en
    with t_ar:
        ar = st.text_area("النص العربي (قابل للتحرير)", rep["ar"], height=460)
        state["report"]["ar"] = ar
        st.markdown(f"<div class='sfn-rtl'>{ar.replace(chr(10), '<br>')}</div>", unsafe_allow_html=True)

    strata()
    if st.button("📄 Export bilingual PDF"):
        try:
            from seismicfaultnet.core.pdf import build_pdf
            out = cfg.cache_path / "SeismicFaultNet_report.pdf"
            build_pdf(out, rep["en"], rep["ar"], cfg.project.name, stats=stats)
            with open(out, "rb") as f:
                st.download_button("⬇ Download PDF", f.read(), file_name="SeismicFaultNet_report.pdf",
                                   mime="application/pdf")
            st.success(f"PDF built: {out}")
        except Exception as e:  # noqa: BLE001
            st.error(f"PDF export needs reportlab + arabic-reshaper + python-bidi. ({e})")
