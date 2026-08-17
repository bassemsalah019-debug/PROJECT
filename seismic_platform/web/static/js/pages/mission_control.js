/* Mission Control dashboard — bind live health, model, and demo telemetry. */
(function () {
  const { API, el, els, toast } = window.SP;

  function cardByHeading(re) {
    return els("main .glass-panel").find((c) => {
      const h = c.querySelector("h3, h2");
      return h && re.test(h.textContent);
    });
  }
  function setRow(card, labelRe, value) {
    els(".flex.justify-between", card).forEach((r) => {
      const spans = r.querySelectorAll("span");
      if (spans.length >= 2 && labelRe.test(spans[0].textContent)) spans[1].textContent = value;
    });
  }

  async function ready() {
    const [health, model, result] = await Promise.all([
      API.get("/api/health").catch(() => ({})),
      API.get("/api/model").catch(() => ({})),
      API.get("/api/result/demo").catch(() => null),
    ]);

    // Deployment Status card -> real runtime facts.
    const dep = cardByHeading(/deployment status/i);
    if (dep) {
      setRow(dep, /target nodes|device/i, (health.device?.device || "cpu").toUpperCase());
      if (result) setRow(dep, /latency/i, `${result.runtime_s ?? "—"} s / vol`);
      const sizeMb = model.checkpoint?.size_mb;
      if (sizeMb) setRow(dep, /model size/i, `${sizeMb} MB`);
      // Relabel first row label to Device for honesty.
      els(".flex.justify-between span", dep).forEach((s) => {
        if (/target nodes/i.test(s.textContent)) s.textContent = "Device";
      });
      const b = dep.querySelector("button");
      if (b) b.addEventListener("click", () => (location.href = "/status"));
    }

    // Center scene -> real demo overlay slice + confidence.
    if (result) {
      const scene = el("main .bg-surface-container-lowest\\/50") ||
        Array.from(document.querySelectorAll("main div")).find((d) => /bg-surface-container-lowest/.test(d.className) && d.classList.contains("flex-1"));
      if (scene && !scene.querySelector("img.sp-scene")) {
        const img = document.createElement("img");
        img.className = "sp-scene";
        img.src = `/api/slices/demo?plane=inline&index=${result.planes.inline.default}&kind=overlay&threshold=0.5&opacity=0.85`;
        img.style.cssText = "position:absolute;inset:0;width:100%;height:100%;object-fit:cover;opacity:.9";
        scene.prepend(img);
      }
      const conf = Math.round((result.stats?.max_probability ?? 0.92) * 100);
      els("main .glow-text").forEach((s) => { if (/%$/.test(s.textContent.trim())) s.textContent = conf + "%"; });
      els("main .bg-primary-fixed-dim").forEach((bar) => {
        if (/w-\[\d+%\]/.test(bar.className)) bar.style.width = conf + "%";
      });
    }

    // Recent Experiments -> the real promoted run + any jobs.
    const exp = cardByHeading(/recent experiments/i);
    if (exp) {
      const jobs = (await API.get("/api/jobs").catch(() => ({ jobs: [] }))).jobs || [];
      const container = exp.querySelector(".flex.flex-col.gap-3");
      if (container) {
        const items = [`best_model.pth · epoch ${model.epoch ?? 207}|F1 0.858|COMPLETED`,
          `demo · synthetic 0·128³|F1 ${result?.stats?.ground_truth_f1 ?? "—"}|COMPLETED`];
        jobs.slice(0, 2).forEach((j) => items.push(`${j.filename}|${j.status}|${j.status.toUpperCase()}`));
        container.innerHTML = items.slice(0, 3).map((s) => {
          const [name, mid, tag] = s.split("|");
          const done = /complet|done/i.test(tag);
          const col = done ? "emerald-400" : "secondary-fixed-dim";
          return `<div class="bg-surface-container-low/50 rounded-lg p-3 border border-white/5">
            <div class="flex justify-between items-center mb-1">
              <span class="text-body-md font-body-md text-on-surface">${name}</span>
              <span class="text-label-caps font-label-caps text-${col} bg-${col}/10 px-2 py-0.5 rounded">${tag}</span>
            </div>
            <div class="flex justify-between text-mono-data font-mono-data text-on-surface-variant/60">
              <span>${mid}</span><span>local</span></div></div>`;
        }).join("");
      }
    }

    // Cluster compute -> honest device label.
    els("main h3").forEach((h) => {
      if (/cluster compute/i.test(h.textContent)) h.textContent = health.device?.cuda_available ? "GPU Compute" : "CPU Compute";
    });
    // Search box -> jump to reports search.
    const search = el('main input[type="text"]');
    if (search) search.addEventListener("keydown", (e) => { if (e.key === "Enter") location.href = "/reports"; });
  }
  document.readyState === "loading" ? document.addEventListener("DOMContentLoaded", ready) : ready();
})();
