/* Dashboard (Mission Control) — live platform overview from existing APIs. */
(function () {
  const { API, el, toast } = window.SP;

  function tile(label, value, sub, accent) {
    return `<div class="glass-panel p-4 rounded-lg flex flex-col justify-between ${accent ? "glow-active border-t-2 border-t-primary-fixed/40" : ""}">
      <span class="font-label-caps text-label-caps text-on-surface-variant uppercase tracking-widest">${label}</span>
      <div class="font-display-xl text-[34px] ${accent ? "text-primary" : "text-on-surface"} mt-1">${value}</div>
      <div class="text-xs text-on-surface-variant mt-1">${sub}</div></div>`;
  }

  function action(icon, label, href) {
    return `<a href="${href}" class="glass-panel rounded-lg p-4 flex items-center gap-3 hover:border-primary-fixed/40 transition-colors group">
      <span class="material-symbols-outlined text-primary-fixed group-hover:scale-110 transition-transform">${icon}</span>
      <span class="text-sm font-medium text-on-surface">${label}</span></a>`;
  }

  async function ready() {
    const [proj, health, model, settings, jobs] = await Promise.all([
      API.get("/api/statistics/project").catch(() => null),
      API.get("/api/health").catch(() => ({})),
      API.get("/api/model").catch(() => ({})),
      API.get("/api/settings").catch(() => ({})),
      API.get("/api/jobs").catch(() => ({ jobs: [] })),
    ]);
    const M = proj ? proj.project.metrics : {};

    el("#dash-metrics").innerHTML =
      tile("Validation F1", (M.val_f1 ?? 0.858).toFixed(3), "epoch 207 checkpoint", true) +
      tile("Tuned F1", (M.tuned_f1 ?? 0.8773).toFixed(4), "at best threshold 0.86") +
      tile("F3 Coherent", (M.f3_coherent_fraction ?? 0.937).toFixed(3), "North Sea · zero-shot") +
      tile("Penobscot Coherent", (M.penobscot_coherent_fraction ?? 0.987).toFixed(3), "Nova Scotia · zero-shot");

    // system
    const dev = (health.device && health.device.device) || "cpu";
    el("#dash-system").innerHTML = [
      ["Device", dev.toUpperCase()],
      ["Model", model.parameters_million ? model.parameters_million + "M params" : "3D U-Net"],
      ["Demo", health.demo_ready ? "ready" : "warming…"],
      ["Knowledge", (settings.rag && settings.rag.chunks) ? settings.rag.chunks + " chunks" : "—"],
    ].map(([k, v]) => `<div class="bg-surface-container/50 border border-outline-variant/30 rounded p-2"><div class="text-on-surface-variant/60 uppercase text-[10px]">${k}</div><div class="text-on-surface">${v}</div></div>`).join("");

    // recent jobs (+ the demo as a synthetic first row)
    const rows = [];
    const gtf1 = null;
    rows.push(`<a href="/prospect" data-job="demo" class="flex justify-between items-center bg-surface-container/40 border border-outline-variant/20 rounded p-2.5 hover:border-primary-fixed/30">
      <span class="text-on-surface flex items-center gap-2"><span class="material-symbols-outlined text-primary-fixed text-[16px]">verified</span> demo · synthetic 128³</span>
      <span class="text-primary-fixed">DONE</span></a>`);
    (jobs.jobs || []).slice(0, 6).forEach((j) => {
      const col = j.status === "done" ? "text-primary-fixed" : j.status === "error" ? "text-secondary" : "text-tertiary-fixed-dim";
      const href = j.status === "done" ? "/prospect" : "/";
      rows.push(`<a href="${href}" data-job="${j.id}" class="flex justify-between items-center bg-surface-container/40 border border-outline-variant/20 rounded p-2.5 hover:border-primary-fixed/30">
        <span class="text-on-surface truncate max-w-[60%]">${j.filename || j.id}</span>
        <span class="${col} uppercase">${j.status}${j.device ? " · " + j.device : ""}</span></a>`);
    });
    el("#dash-jobs").innerHTML = rows.join("") ||
      `<div class="text-on-surface-variant p-4">No predictions yet — <a href="/" class="text-primary-fixed">run one</a>.</div>`;
    // Clicking a prediction makes it the active volume so Prospect/Analytics follow it.
    el("#dash-jobs").querySelectorAll("a[data-job]").forEach((a) =>
      a.addEventListener("click", () => window.SP.setJob(a.dataset.job)));

    // active-volume thumbnail (follows the shared active job; falls back to demo)
    const thumb = window.SP.getJob();
    const setThumb = () => { const t = el("#dash-thumb"); if (t) t.src = `/api/slices/${thumb}?plane=inline&index=64&kind=prediction&opacity=0.85`; };
    if (health.demo_ready || thumb !== "demo") setThumb();
    else window.SP.waitForDemo(60000).then((ok) => { if (ok) setThumb(); });

    // quick actions
    el("#dash-actions").innerHTML =
      action("play_arrow", "Run inference", "/") +
      action("insights", "Prospect intelligence", "/prospect") +
      action("summarize", "Generate report", "/reports") +
      action("database", "Explore data", "/data");
  }
  document.readyState === "loading" ? document.addEventListener("DOMContentLoaded", ready) : ready();
})();
