/* Seismic Analytics dashboard — bind real metrics, curves, and fault geometry. */
(function () {
  const { API, el, els, toast } = window.SP;

  function setMetric(labelRe, value, sub) {
    const card = els(".glass-panel").find((c) => {
      const l = c.querySelector(".font-label-caps");
      return l && labelRe.test(l.textContent);
    });
    if (!card) return;
    const v = card.querySelector(".font-display-xl, .text-display-xl");
    if (v) v.textContent = value;
    if (sub) { const s = card.querySelector(".text-xs"); if (s) s.textContent = sub; }
    const bar = card.querySelector('[class*="w-["]');
    if (bar && typeof value === "string") { const num = parseFloat(value); if (!isNaN(num)) bar.style.width = Math.round(num * 100) + "%"; }
  }

  function svgCurve(svg, pts, stroke) {
    if (!svg || !pts.length) return;
    const vb = (svg.getAttribute("viewbox") || svg.getAttribute("viewBox") || "0 0 200 100").split(/\s+/).map(Number);
    const W = vb[2], H = vb[3];
    const f1 = pts.map((p) => p.f1), lo = Math.min(...f1) - 0.02, hi = Math.max(...f1) + 0.01;
    const d = pts.map((p, i) => `${i ? "L" : "M"} ${(i / (pts.length - 1) * W).toFixed(1)} ${(H - (p.f1 - lo) / (hi - lo) * (H * 0.9)).toFixed(1)}`).join(" ");
    svg.innerHTML = `<path d="${d}" fill="none" stroke="${stroke}" stroke-width="2" style="filter:drop-shadow(0 0 3px ${stroke})"/>`;
  }

  async function ready() {
    const job = window.SP.getJob();
    await window.SP.jobSelector(el("main") || el("body"));
    const [proj, demo, doms] = await Promise.all([
      API.get("/api/statistics/project").catch(() => null),
      API.get(`/api/result/${job}`).catch(() => null),
      API.get("/api/statistics/domain-adaptation").catch(() => null),
    ]);

    // --- Metric cards ---
    const tm = (proj && proj.test_metrics) || {};
    const gtf1 = demo && demo.stats && demo.stats.ground_truth_f1;
    setMetric(/ground-truth f1/i, gtf1 != null ? gtf1.toFixed(3) : (tm.F1 != null ? tm.F1.toFixed(3) : "—"), gtf1 != null ? "active volume vs GT" : "synthetic test · thr 0.5");
    setMetric(/precision/i, tm.Precision != null ? tm.Precision.toFixed(3) : "—", "synthetic test · thr 0.5");
    setMetric(/recall/i, tm.Recall != null ? tm.Recall.toFixed(3) : "—", "synthetic test · thr 0.5");
    setMetric(/iou/i, tm.IoU != null ? tm.IoU.toFixed(3) : "—", "synthetic test mean");

    // --- Model performance: real training curves figure ---
    if (proj && proj.figures && proj.figures.training_curves) {
      const panel = els("h3").find((h) => /model performance/i.test(h.textContent))?.closest(".glass-panel");
      const box = panel && panel.querySelector(".h-64");
      if (box) box.innerHTML = `<img src="${proj.figures.training_curves}" style="width:100%;height:100%;object-fit:contain;border-radius:8px"/>`;
    }

    // --- Domain adaptation bars -> real ---
    const domPanel = els("h3").find((h) => /domain adaptation/i.test(h.textContent))?.closest(".glass-panel");
    if (domPanel) {
      const rows = els(".space-y-4 > div, .space-y-4 > *", domPanel).filter((d) => d.querySelector(".w-full"));
      const real = [
        ["Synthetic Test F1", proj?.project.metrics.synthetic_test_f1 ?? 0.8625, "#75ff9e"],
        ["F3 Coherent Fraction", 0.937, "#fdb878"],
        ["Penobscot Coherent Fraction", 0.987, "#fdb878"],
      ];
      rows.slice(0, 3).forEach((row, i) => {
        if (!real[i]) return;
        const [lab, val, col] = real[i];
        const spans = row.querySelectorAll("span");
        if (spans[0]) spans[0].textContent = lab;
        if (spans[1]) spans[1].textContent = val.toFixed(3);
        const bar = row.querySelector('[class*="w-["]') || row.querySelector(".h-full, .h-2 > div");
        if (bar) { bar.style.width = Math.round(val * 100) + "%"; bar.style.backgroundColor = col; }
      });
      const warn = domPanel.querySelector(".text-error\\/90, [class*='error'] p") ||
        Array.from(domPanel.querySelectorAll("p")).find((p) => /domain shift/i.test(p.textContent));
      if (warn) warn.innerHTML = `<span class="material-symbols-outlined text-[16px]">info</span> Trained synthetic-only, applied zero-shot to real surveys. Real-data quality is measured by structural coherence (F3 93.7%, Penobscot 98.7%), not a labeled F1.`;
    }

    // --- Threshold sensitivity: real val F1 curve + interactive slider (B7) ---
    if (proj && proj.threshold_study) {
      const tPanel = els("h3").find((h) => /threshold sensitivity/i.test(h.textContent))?.closest(".glass-panel");
      const svg = tPanel && tPanel.querySelector("svg");
      const pts = proj.threshold_study.points;
      svgCurve(svg, pts, "#00e676");
      const bt = proj.threshold_study.best_threshold;
      const valSpan = tPanel && tPanel.querySelector(".text-primary");
      const rng = tPanel && tPanel.querySelector('input[type="range"]');
      const f1At = (thr) => {
        // nearest-point F1 for a given threshold in [0.05, 0.95]
        let best = pts[0];
        for (const p of pts) if (Math.abs(p.threshold - thr) < Math.abs(best.threshold - thr)) best = p;
        return best;
      };
      const marker = () => {
        // add/update a draggable marker dot + label on the curve
        if (!svg) return;
        const thr = rng ? +rng.value / 100 : (bt || 0.5);
        const p = f1At(thr);
        const f1 = pts.map((x) => x.f1), lo = Math.min(...f1) - 0.02, hi = Math.max(...f1) + 0.01;
        const x = (thr - pts[0].threshold) / (pts[pts.length - 1].threshold - pts[0].threshold) * 100;
        const y = 100 - (p.f1 - lo) / (hi - lo) * 95;
        let m = svg.querySelector(".sp-marker");
        if (!m) { svg.insertAdjacentHTML("beforeend", `<circle class="sp-marker" r="2" fill="#75ff9e"/><line class="sp-mline" stroke="#00e676" stroke-width="0.4" stroke-dasharray="1 1"/>`); m = svg.querySelector(".sp-marker"); }
        m.setAttribute("cx", x.toFixed(1)); m.setAttribute("cy", y.toFixed(1));
        const ln = svg.querySelector(".sp-mline"); ln.setAttribute("x1", x.toFixed(1)); ln.setAttribute("x2", x.toFixed(1)); ln.setAttribute("y1", y.toFixed(1)); ln.setAttribute("y2", 100);
        if (valSpan) valSpan.textContent = `${thr.toFixed(2)} → F1 ${p.f1.toFixed(3)}`;
      };
      if (rng && bt != null) rng.value = Math.round(bt * 100);
      if (rng) rng.addEventListener("input", marker);
      marker();
    }

    // --- Geological Feature Extraction: real fault geometry from demo ---
    try {
      const fs = await API.get(`/api/faultstats/${job}`);
      const s = fs.summary;
      setFeature(/fault density/i, `${s.fault_fraction_pct.toFixed(2)}`, "% of volume");
      setFeature(/strike ?\/ ?dip/i, `${Math.round(s.mean_strike_deg)}° / ${Math.round(s.mean_dip_deg)}°`, null);
      setFeature(/reservoir quality/i, s.coherent_fraction >= 0.9 ? "High Coherence" : s.coherent_fraction >= 0.7 ? "Moderate" : "Low", null);
    } catch { /* faultstats optional */ }

    // Export report -> reports page
    els("button").forEach((b) => { if (/export report/i.test(b.textContent)) b.addEventListener("click", () => (location.href = "/reports")); });
  }

  function setFeature(labelRe, value, unit) {
    const card = els(".bg-surface-container\\/50, [class*='surface-container']").find((c) => {
      const t = c.querySelector(".uppercase, .text-xs");
      return t && labelRe.test(t.textContent);
    }) || els("div").find((c) => { const t = c.querySelector(".uppercase"); return t && labelRe.test(t.textContent) && c.querySelector(".text-lg"); });
    if (!card) return;
    const v = card.querySelector(".text-lg");
    if (v) v.innerHTML = unit ? `${value}<span class="text-xs text-on-surface-variant ml-1">${unit}</span>` : value;
  }
  document.readyState === "loading" ? document.addEventListener("DOMContentLoaded", ready) : ready();
})();
