/* Domain Adaptation — real global/per-patch/AdaBN + input-type comparison. */
(function () {
  const { API, el, toast } = window.SP;

  function variantCard(v, best) {
    // Per-patch z-score is the chosen, training-matched method; AdaBN is an
    // ablation that over-predicts (one giant component), so it is not "best".
    const isBest = v.key === "perpatch";
    return `<div class="glass-panel rounded-xl p-panel-padding flex flex-col ${isBest ? "border-t-2 border-t-primary-fixed-dim/60" : ""}">
      <div class="text-label-caps font-label-caps text-on-surface-variant mb-2">${v.label}</div>
      <div class="text-headline-lg font-headline-lg font-mono-data ${isBest ? "text-primary-fixed-dim" : "text-on-surface"}">${(v.fault_frac_pct != null ? v.fault_frac_pct.toFixed(3) : "—")}%</div>
      <div class="text-mono-data font-mono-data text-on-surface-variant/60 mt-1">fault fraction</div>
      <div class="mt-4 space-y-1 text-mono-data font-mono-data text-on-surface-variant/70">
        <div class="flex justify-between border-b border-white/5 pb-1"><span>Components</span><span class="text-on-surface">${(v.n_components || 0).toLocaleString()}</span></div>
        <div class="flex justify-between border-b border-white/5 pb-1"><span>Largest CC</span><span class="text-on-surface">${(v.largest_cc || 0).toLocaleString()}</span></div>
        <div class="flex justify-between"><span>Mean CC</span><span class="text-on-surface">${(v.mean_cc_size || 0).toFixed(1)}</span></div>
      </div></div>`;
  }

  function inputBar(row) {
    const cf = row.coherent_fraction ?? 0;
    return `<div>
      <div class="flex justify-between text-mono-data font-mono-data mb-1">
        <span class="text-on-surface">${row.label}</span>
        <span class="text-primary-fixed-dim">${cf.toFixed(3)}</span></div>
      <div class="h-2 w-full bg-surface-container-high rounded-full overflow-hidden">
        <div class="h-full bg-primary-fixed-dim" style="width:${(cf * 100).toFixed(1)}%;box-shadow:0 0 10px #00dbe7"></div></div>
      <div class="text-mono-data font-mono-data text-on-surface-variant/40 text-[11px] mt-1">shape ${(row.shape || []).join("×")} · kurtosis ${row.kurtosis}</div>
    </div>`;
  }

  async function ready() {
    let d, p;
    try { [d, p] = await Promise.all([API.get("/api/statistics/domain-adaptation"), API.get("/api/statistics/project")]); }
    catch (e) { toast("Domain data unavailable", "error"); return; }

    el("#domain-variants").innerHTML = (d.variants || []).map((v) => variantCard(v)).join("") ||
      `<div class="text-on-surface-variant/60 text-mono-data">No AdaBN comparison data.</div>`;
    el("#domain-inputs").innerHTML = (d.input_types || []).map(inputBar).join("");

    // F1 vs threshold curve.
    const pts = p.threshold_study.points, svg = el("#domain-threshold");
    if (pts && pts.length) {
      const f1 = pts.map((x) => x.f1), lo = Math.min(...f1) - 0.02, hi = Math.max(...f1) + 0.01;
      const path = pts.map((x, i) => `${i ? "L" : "M"} ${(i / (pts.length - 1) * 100).toFixed(1)} ${(100 - (x.f1 - lo) / (hi - lo) * 95).toFixed(1)}`).join(" ");
      svg.innerHTML = `<path d="${path}" fill="none" stroke="#00dbe7" stroke-width="0.8" style="filter:drop-shadow(0 0 3px #00dbe7)"/>`;
      el("#domain-best").textContent = "best " + p.threshold_study.best_threshold;
    }

    // Evidence figures.
    const figs = Object.entries(d.figures).filter(([, u]) => u);
    el("#domain-figures").innerHTML = figs.map(([k, u]) =>
      `<figure class="glass-panel rounded-xl p-3">
        <img src="${u}" alt="${k}" style="width:100%;border-radius:8px"/>
        <figcaption class="text-mono-data font-mono-data text-on-surface-variant/50 mt-2">${k.replace(/_/g, " ")}</figcaption>
      </figure>`).join("");
  }
  document.readyState === "loading" ? document.addEventListener("DOMContentLoaded", ready) : ready();
})();
