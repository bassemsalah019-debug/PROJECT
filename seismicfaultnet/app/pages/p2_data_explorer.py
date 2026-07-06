"""🧊 Data Explorer — load a volume; synced inline/crossline/timeslice viewers + 3D preview."""

from __future__ import annotations

import os

import numpy as np
import streamlit as st

from seismicfaultnet.app.components import cube_3d, metric_row, slice_view, strata, empty_state
from seismicfaultnet.app.state import list_examples, load_example_volume
from seismicfaultnet.core import volume_io


def _load_upload(upload) -> np.ndarray:
    import tempfile
    suffix = os.path.splitext(upload.name)[1]
    with tempfile.NamedTemporaryFile(delete=False, suffix=suffix) as tmp:
        tmp.write(upload.getbuffer())
        path = tmp.name
    return np.asarray(volume_io.load_volume(path, mmap=False), dtype=np.float32)


def render(cfg, state) -> None:
    st.markdown("### Load a seismic volume")
    examples = list_examples(cfg)
    c1, c2 = st.columns([2, 1])
    with c1:
        ex = st.selectbox("Example (synthetic test set)",
                          [os.path.basename(e) for e in examples] if examples else ["— none —"])
    with c2:
        up = st.file_uploader(".npy / .segy / .sgy", type=["npy", "segy", "sgy"])

    load = st.button("Load volume", type="primary")
    if load:
        try:
            if up is not None:
                vol = _load_upload(up)
                label = up.name
            elif examples:
                path = examples[[os.path.basename(e) for e in examples].index(ex)]
                vol = load_example_volume(path).copy()
                label = f"example {ex}"
                state["volume_path"] = path
            else:
                st.warning("No example volumes found and no upload provided.")
                return
            state["volume"] = vol
            state["volume_label"] = label
            # reset downstream results
            for k in ("prob", "uncertainty", "post", "stats", "report"):
                state[k] = None
            st.success(f"Loaded {label} · shape {vol.shape}")
        except Exception as e:  # noqa: BLE001
            st.error(f"Could not load volume: {e}")

    vol = state["volume"]
    if vol is None:
        empty_state("Pick an example or upload a volume, then press **Load volume**.")
        return

    D, H, W = vol.shape
    stats = volume_io.compute_stats(vol)
    strata()
    metric_row([
        ("Shape (IL·XL·T)", f"{D}·{H}·{W}", f"{stats.size_mb} MB"),
        ("Amplitude range", f"{stats.vmin:.2g} … {stats.vmax:.2g}", f"mean {stats.mean:.3g}"),
        ("Std / dtype", f"{stats.std:.3g}", stats.dtype),
        ("Voxels", f"{D*H*W:,}", "z-scored for display"),
    ])
    strata()

    st.markdown("#### Orthogonal viewers (synced)")
    c = st.columns(3)
    il = c[0].slider("Inline", 0, D - 1, D // 2)
    xl = c[1].slider("Crossline", 0, H - 1, H // 2)
    ts = c[2].slider("Timeslice", 0, W - 1, W // 2)
    p2, p98 = stats.p2, stats.p98
    v1 = c[0].container(); v2 = c[1].container(); v3 = c[2].container()
    v1.plotly_chart(slice_view(vol[il], f"Inline {il}", "Crossline", "Time", p2=p2, p98=p98),
                    use_container_width=True)
    v2.plotly_chart(slice_view(vol[:, xl], f"Crossline {xl}", "Inline", "Time", p2=p2, p98=p98),
                    use_container_width=True)
    v3.plotly_chart(slice_view(vol[:, :, ts], f"Timeslice {ts}", "Inline", "Crossline", p2=p2, p98=p98),
                    use_container_width=True)

    strata()
    st.markdown("#### 3D preview (downsampled)")
    ds = cfg.viewer.downsample_3d
    small = volume_io.znorm(vol[::ds, ::ds, ::ds])
    # show an amplitude iso-surface as a quick structural preview
    st.plotly_chart(cube_3d(np.abs(small) / (np.abs(small).max() + 1e-8), threshold=0.6, height=460),
                    use_container_width=True)
    st.caption(f"Decimation factor {ds}× for interactivity (set in config.yaml → viewer.downsample_3d).")
