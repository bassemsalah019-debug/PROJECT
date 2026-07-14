/* Scientific Results — bind the real, documented project metrics + curves. */
(function () {
  const { API, el, els, toast } = window.SP;

  function setCard(card, label, value) {
    const l = card.querySelector(".text-label-caps, .font-label-caps");
    const v = card.querySelector(".text-headline-lg, .text-display-lg, .font-mono-data:not(.text-label-caps)");
    if (l) l.textContent = label;
    if (v) v.textContent = value;
  }

  async function ready() {
    let data;
    try { data = await API.get("/api/statistics/project"); } catch (e) { toast("Stats unavailable", "error"); return; }
    const M = data.project.metrics;

    // --- Key metric cards (first grid-cols-4 row) --------------------------
    const rows = els("main div").filter((d) => /grid-cols-4/.test(d.className));
    const cards = rows.length ? Array.from(rows[0].querySelectorAll(".glass-panel")) : [];
    const real = [
      ["Validation F1", M.val_f1.toFixed(3)],
      ["Synthetic Test F1", M.synthetic_test_f1.toFixed(4)],
      ["Tuned F1", M.tuned_f1.toFixed(4)],
      ["Best Epoch", String(data.project.epoch)],
    ];
    cards.slice(0, 4).forEach((c, i) => real[i] && setCard(c, real[i][0], real[i][1]));

    // --- Threshold study heatmap (25-cell grid) ----------------------------
    const pts = data.threshold_study.points;
    const grid = els("main .grid-cols-5").find((g) => g.children.length >= 20);
    if (grid && pts.length) {
      const f1s = pts.map((p) => p.f1);
      const lo = Math.min(...f1s), hi = Math.max(...f1s);
      Array.from(grid.children).forEach((cell, i) => {
        const p = pts[Math.min(pts.length - 1, Math.round((i / (grid.children.length - 1)) * (pts.length - 1)))];
        const t = (p.f1 - lo) / (hi - lo + 1e-9);
        cell.className = "rounded-sm";
        cell.style.backgroundColor = `rgba(0,219,231,${(0.12 + 0.85 * t).toFixed(3)})`;
        cell.title = `thr ${p.threshold} → F1 ${p.f1}`;
      });
    }

    // --- Main chart: real F1-vs-threshold curve ----------------------------
    const chartSvg = el("main svg[viewbox], main svg[viewBox]");
    if (chartSvg && pts.length) {
      const f1s = pts.map((p) => p.f1);
      const lo = Math.min(...f1s) - 0.02, hi = Math.max(...f1s) + 0.01;
      const d = pts.map((p, i) => {
        const x = (i / (pts.length - 1)) * 100;
        const y = 100 - ((p.f1 - lo) / (hi - lo)) * 95;
        return `${i ? "L" : "M"} ${x.toFixed(1)} ${y.toFixed(1)}`;
      }).join(" ");
      chartSvg.innerHTML =
        `<path d="${d}" fill="none" stroke="#00dbe7" stroke-width="0.8" class="chart-glow"/>` +
        (data.threshold_study.best_threshold != null
          ? `<circle cx="${((data.threshold_study.best_threshold - pts[0].threshold) /
              (pts[pts.length - 1].threshold - pts[0].threshold) * 100).toFixed(1)}" cy="4" r="1.4" fill="#00dbe7"/>` : "");
      const title = Array.from(document.querySelectorAll("main h2")).find((h) => /precision-recall/i.test(h.textContent));
      if (title) title.textContent = `F1 vs Threshold (best ${data.threshold_study.best_threshold})`;
    }

    // --- Bottom domain section: real figure + working buttons --------------
    els("main button").forEach((b) => {
      const t = b.textContent.trim().toLowerCase();
      if (t.includes("export report")) b.addEventListener("click", () => (location.href = "/reports"));
      if (t.includes("view raw")) b.addEventListener("click", () => (location.href = "/domain"));
    });
    // Drop the real generalization figure into the domain-adaptation panel.
    if (data.figures.generalization) {
      const sec = Array.from(document.querySelectorAll("main h2")).find((h) => /domain adaptation/i.test(h.textContent));
      const panel = sec && sec.closest(".glass-panel");
      if (panel && !panel.querySelector("img.sp-fig")) {
        const img = document.createElement("img");
        img.src = data.figures.generalization;
        img.className = "sp-fig";
        img.style.cssText = "position:absolute;right:0;top:0;height:100%;object-fit:cover;opacity:.35;mix-blend-mode:screen;pointer-events:none";
        panel.appendChild(img);
      }
    }
  }
  document.readyState === "loading" ? document.addEventListener("DOMContentLoaded", ready) : ready();
})();
