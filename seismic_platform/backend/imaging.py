"""Render 2D seismic / probability / prediction / difference slices to PNG.

Color semantics (single source of truth = settings.COLOR_SEMANTICS):
  ground truth = green, prediction = red, correct overlap (TP) = yellow,
  probability = blue gradient. Confusion ("difference") requires ground truth.
"""

from __future__ import annotations

import io

import numpy as np
from PIL import Image

from .settings import COLOR_SEMANTICS


def _hex(h: str) -> np.ndarray:
    h = h.lstrip("#")
    return np.array([int(h[i:i + 2], 16) / 255.0 for i in (0, 2, 4)], dtype=np.float32)


GT = _hex(COLOR_SEMANTICS["gt"])
PRED = _hex(COLOR_SEMANTICS["pred"])
OVERLAP = _hex(COLOR_SEMANTICS["overlap"])
PROB_LO = _hex(COLOR_SEMANTICS["prob_low"])
PROB_HI = _hex(COLOR_SEMANTICS["prob_high"])


def _norm(a: np.ndarray, p2: float | None = None, p98: float | None = None) -> np.ndarray:
    a = np.asarray(a, dtype=np.float32)
    if p2 is None or p98 is None:
        p2, p98 = np.percentile(a, [2, 98])
    if p98 <= p2:
        p98 = p2 + 1e-6
    return np.clip((a - p2) / (p98 - p2), 0.0, 1.0)


def get_slice(vol: np.ndarray, plane: str, index: int) -> np.ndarray:
    """Return an oriented 2D slice. plane in {inline, crossline, timeslice}."""
    D, H, W = vol.shape
    if plane == "inline":
        return np.asarray(vol[int(np.clip(index, 0, D - 1)), :, :]).T
    if plane == "crossline":
        return np.asarray(vol[:, int(np.clip(index, 0, H - 1)), :]).T
    if plane == "timeslice":
        return np.asarray(vol[:, :, int(np.clip(index, 0, W - 1))])
    raise ValueError(f"Unknown plane {plane!r}")


def _to_png(rgb: np.ndarray) -> bytes:
    img = Image.fromarray((np.clip(rgb, 0, 1) * 255).astype(np.uint8), mode="RGB")
    h, w = rgb.shape[:2]
    scale = max(1, int(512 / max(h, w)))
    if scale > 1:
        img = img.resize((w * scale, h * scale), Image.NEAREST)
    buf = io.BytesIO()
    img.save(buf, format="PNG", optimize=True)
    return buf.getvalue()


def _base(seis2d: np.ndarray, p2, p98) -> np.ndarray:
    g = _norm(seis2d, p2, p98)
    return np.stack([g, g, g], axis=-1)


def _blend(base: np.ndarray, color: np.ndarray, mask_alpha: np.ndarray) -> np.ndarray:
    a = mask_alpha[..., None]
    return base * (1.0 - a) + color * a


def render(kind: str, seis2d: np.ndarray, prob2d: np.ndarray | None = None,
           gt2d: np.ndarray | None = None, threshold: float = 0.5,
           opacity: float = 0.75, p2=None, p98=None) -> bytes:
    """Render one slice to PNG bytes according to `kind`."""
    base = _base(seis2d, p2, p98)
    if kind == "seismic" or prob2d is None:
        return _to_png(base)
    prob = np.clip(np.asarray(prob2d, dtype=np.float32), 0.0, 1.0)

    if kind in ("prob", "overlay"):
        # Probability heatmap: blue gradient, alpha scaled by probability.
        color = PROB_LO[None, None, :] * (1 - prob[..., None]) + PROB_HI[None, None, :] * prob[..., None]
        alpha = prob * float(opacity)
        return _to_png(base * (1 - alpha[..., None]) + color * alpha[..., None])

    if kind == "prediction":
        alpha = (prob >= threshold).astype(np.float32) * float(opacity)
        return _to_png(_blend(base, PRED, alpha))

    if kind == "groundtruth":
        if gt2d is None:
            return _to_png(base)
        alpha = (np.asarray(gt2d) >= 0.5).astype(np.float32) * float(opacity)
        return _to_png(_blend(base, GT, alpha))

    if kind == "difference":
        pred = prob >= threshold
        if gt2d is None:
            return _to_png(_blend(base, PRED, pred.astype(np.float32) * float(opacity)))
        gt = np.asarray(gt2d) >= 0.5
        out = base.copy()
        out = _blend(out, GT, (gt & ~pred).astype(np.float32) * float(opacity))       # FN green
        out = _blend(out, PRED, (pred & ~gt).astype(np.float32) * float(opacity))      # FP red
        out = _blend(out, OVERLAP, (pred & gt).astype(np.float32) * float(opacity))    # TP yellow
        return _to_png(out)

    return _to_png(base)


# ---- Back-compat thin wrappers (used by download endpoint) -----------------
def seismic_png(seis2d, p2=None, p98=None) -> bytes:
    return render("seismic", seis2d, p2=p2, p98=p98)


def prob_png(prob2d) -> bytes:
    z = np.zeros_like(prob2d)
    return render("overlay", z, prob2d, opacity=1.0)


def overlay_png(seis2d, prob2d, threshold=0.5, opacity=0.75, p2=None, p98=None) -> bytes:
    return render("prediction", seis2d, prob2d, threshold=threshold, opacity=opacity, p2=p2, p98=p98)
