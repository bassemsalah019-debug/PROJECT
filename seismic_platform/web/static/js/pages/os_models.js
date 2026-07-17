/* Models (Model Registry) — real architecture, metrics, threshold curve. */
(function () {
  const { API, el } = window.SP;

  function svgCurve(svg, pts, best) {
    if (!svg || !pts || !pts.length) return;
    const f1 = pts.map((p) => p.f1), lo = Math.min(...f1) - 0.02, hi = Math.max(...f1) + 0.01;
    const d = pts.map((p, i) => `${i ? "L" : "M"} ${(i / (pts.length - 1) * 100).toFixed(1)} ${(100 - (p.f1 - lo) / (hi - lo) * 95).toFixed(1)}`).join(" ");
    let extra = "";
    if (best != null) {
      const bx = (best - pts[0].threshold) / (pts[pts.length - 1].threshold - pts[0].threshold) * 100;
      extra = `<circle cx="${bx.toFixed(1)}" cy="4" r="1.6" fill="#00e676"/>`;
    }
    svg.innerHTML = `<path d="${d}" fill="none" stroke="#00e676" stroke-width="0.9" style="filter:drop-shadow(0 0 3px #00e676)"/>${extra}`;
  }

  async function ready() {
    const [m, proj] = await Promise.all([
      API.get("/api/model").catch(() => ({})),
      API.get("/api/statistics/project").catch(() => null),
    ]);
    const ck = m.checkpoint || {};

    el("#model-arch").innerHTML = [
      ["Parameters", (m.parameters_million || 6.47) + "M"],
      ["Encoder", (m.encoder_channels || [16, 32, 64, 128]).join("·")],
      ["Bottleneck", m.bottleneck_channels || 256],
      ["Patch", (m.patch_size || 128) + "³"],
      ["Epoch", m.epoch || 207],
      ["Attention / Dropout", "none / none"],
      ["Device", (m.device || "cpu").toUpperCase()],
      ["Checkpoint", ck.size_mb ? ck.size_mb + " MB" : "—"],
      ["Val F1 (ckpt)", ck.val_F1 != null ? Number(ck.val_F1).toFixed(4) : "0.858"],
    ].map(([k, v]) => `<div class="bg-surface-container/50 border border-outline-variant/30 rounded p-2"><div class="text-on-surface-variant/60 uppercase text-[10px]">${k}</div><div class="text-on-surface">${v}</div></div>`).join("");

    const M = proj ? proj.project.metrics : {};
    const tm = proj ? proj.test_metrics : {};
    const rows = [
      ["Validation F1", M.val_f1 ?? 0.858],
      ["Synthetic test F1", M.synthetic_test_f1 ?? 0.8625],
      ["Tuned F1", M.tuned_f1 ?? 0.8773],
      ["Test Precision", tm.Precision ?? "—"],
      ["Test Recall", tm.Recall ?? "—"],
      ["Test IoU", tm.IoU ?? "—"],
      ["F3 coherent fraction", M.f3_coherent_fraction ?? 0.937],
      ["Penobscot coherent fraction", M.penobscot_coherent_fraction ?? 0.987],
    ];
    el("#model-metrics").innerHTML = `<table class="w-full text-sm text-left font-code-sm">
      <tbody>${rows.map((r) => `<tr class="border-b border-outline-variant/10"><td class="py-1.5 text-on-surface-variant">${r[0]}</td><td class="py-1.5 text-primary-fixed text-right">${r[1]}</td></tr>`).join("")}</tbody></table>`;

    el("#model-lineage").textContent =
      "Trained on synthetic FaultSeg3D data only (200 volumes) and applied zero-shot to real surveys (F3, Penobscot). NOT fine-tuned on labeled field data; real-survey quality is measured by structural coherence, not a labeled F1.";

    if (proj && proj.threshold_study) {
      svgCurve(el("#model-threshold"), proj.threshold_study.points, proj.threshold_study.best_threshold);
      if (proj.threshold_study.best_threshold != null) el("#model-best").textContent = "best " + proj.threshold_study.best_threshold;
    }

    el("#model-checkpoints").innerHTML = [
      { name: "best_model.pth", tag: "PROMOTED", note: "epoch 207 · test F1 0.8625 (tuned 0.8773)", on: true },
      { name: "best_model_100ep.pth", tag: "PRIOR", note: "100-epoch · test F1 0.8279 · val 0.8229", on: false },
    ].map((c) => `<div class="flex justify-between items-center bg-surface-container/40 border ${c.on ? "border-primary-fixed/30" : "border-outline-variant/20"} rounded p-2.5">
      <div><div class="text-on-surface">${c.name}</div><div class="text-on-surface-variant/60 text-[11px]">${c.note}</div></div>
      <span class="${c.on ? "text-primary-fixed" : "text-on-surface-variant/50"} text-[10px] font-label-caps">${c.tag}</span></div>`).join("");
  }
  document.readyState === "loading" ? document.addEventListener("DOMContentLoaded", ready) : ready();
})();
