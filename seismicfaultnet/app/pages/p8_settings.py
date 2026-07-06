"""⚙️ Export & Settings — downloads, provider status, cache manager, config viewer."""

from __future__ import annotations

import io
import json
import os

import numpy as np
import streamlit as st

from seismicfaultnet.app.components import strata
from seismicfaultnet.core import cache as cache_mod


def render(cfg, state) -> None:
    st.markdown("### Export")
    prob = state["prob"]
    if prob is None:
        st.info("Run a detection to enable exports.")
    else:
        c = st.columns(3)
        buf = io.BytesIO()
        np.save(buf, prob.astype(np.float16))
        c[0].download_button("⬇ Fault probability (.npy)", buf.getvalue(),
                             file_name="fault_prob.npy")
        if state.get("stats"):
            c[1].download_button("⬇ Statistics (.json)",
                                 json.dumps(state["stats"], indent=2, ensure_ascii=False),
                                 file_name="fault_stats.json")
        if state.get("post") is not None:
            mbuf = io.BytesIO()
            np.save(mbuf, state["post"].mask.astype(np.uint8))
            c[2].download_button("⬇ Fault mask (.npy)", mbuf.getvalue(), file_name="fault_mask.npy")

    strata()
    st.markdown("### LLM provider")
    st.markdown(f"Configured provider: **{cfg.report.provider}** · "
                f"Claude key: {'set ✅' if os.environ.get('ANTHROPIC_API_KEY') else 'not set'} "
                f"(the key is never displayed). Change the provider in `config.yaml` or on the Report page.")

    strata()
    st.markdown("### Cache manager")
    cached = cache_mod.list_cached(cfg.cache_path)
    st.markdown(f"**{len(cached)}** cached run(s) in `{cfg.cache_path}`")
    for m in cached[:12]:
        st.markdown(f"<span class='sfn-chip'>{m.get('_key','?')[:10]}</span> "
                    f"<span class='sfn-mono' style='font-size:12px'>{m.get('label','?')} · "
                    f"{m.get('shape','?')} · {m.get('runtime_s','?')}s · {m.get('device','?')}</span>",
                    unsafe_allow_html=True)
    if cached and st.button("🗑 Clear cache"):
        n = cache_mod.clear(cfg.cache_path)
        st.success(f"Cleared {n} files.")

    strata()
    st.markdown("### Configuration (read-only)")
    with st.expander("config.yaml"):
        st.json(json.loads(cfg.model_dump_json()))
