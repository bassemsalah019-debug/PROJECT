/* Prospect Intelligence — bind AI-assisted trap candidates from fault geometry. */
(function () {
  const { API, el, els, toast } = window.SP;
  const TIER = { High: "#00e676", Moderate: "#fdb878", Speculative: "#859585" };

  function card(p) {
    const col = TIER[p.confidence_tier] || "#859585";
    return `<div class="glass-panel rounded-lg p-4 cursor-pointer hover:bg-surface-container-high/50 group" style="border-left:4px solid ${col}">
      <div class="flex justify-between items-start mb-2">
        <div>
          <h4 class="font-semibold text-on-surface group-hover:text-primary-fixed transition-colors">${p.name}</h4>
          <p class="text-xs text-on-surface-variant mt-1 flex items-center gap-1"><span class="material-symbols-outlined text-[14px]">psychology</span>${p.interpretation}</p>
        </div>
        <span class="text-[10px] font-label-caps px-2 py-0.5 rounded-full" style="color:${col};background:${col}22;border:1px solid ${col}55">${p.confidence_tier}</span>
      </div>
      <div class="grid grid-cols-3 gap-2 mt-3 font-code-sm text-code-sm">
        <div><div class="text-on-surface-variant/50 text-[10px]">SCORE</div><div class="text-on-surface">${p.score}</div></div>
        <div><div class="text-on-surface-variant/50 text-[10px]">SEAL</div><div class="text-on-surface">${p.sealing_likelihood}</div></div>
        <div><div class="text-on-surface-variant/50 text-[10px]">DIP</div><div class="text-on-surface">${p.dip_deg}°</div></div>
      </div>
      <div class="mt-2 text-[10px] text-on-surface-variant/40 font-code-sm">${p.size_voxels.toLocaleString()} vox · depth ${p.depth_range_samples[0]}–${p.depth_range_samples[1]}</div>
    </div>`;
  }

  async function ready() {
    let data;
    try { data = await API.get("/api/prospect/demo"); } catch (e) { toast("Prospect analysis unavailable", "error"); return; }

    // model chip -> real
    els(".font-code-sm").forEach((s) => { if (/Model:/i.test(s.textContent)) s.textContent = "Model: 3D U-Net · epoch 207"; });

    // "Found: N"
    els(".font-code-sm").forEach((s) => { if (/Found:/i.test(s.textContent)) s.textContent = `Found: ${data.summary.prospect_count}`; });

    // prospect cards -> only the sidebar's scroll container (keep the bento grid)
    const header = els("h3").find((h) => /identified prospects/i.test(h.textContent));
    const sidebar = header && (header.closest('[class*="col-span-4"]') || header.parentElement.parentElement);
    const list = sidebar && sidebar.querySelector(".overflow-y-auto");
    if (list) list.innerHTML = data.prospects.map(card).join("") || `<div class="text-on-surface-variant text-sm p-4">No fault-bounded candidates at the current threshold.</div>`;

    // map: real fault timeslice + markers (inside the col-span-8 hero panel)
    const mapPanel = els('[class*="col-span-8"]')[0];
    const mapImg = mapPanel && (mapPanel.querySelector(".bg-cover") || mapPanel.querySelector("[data-alt]"));
    const mapHost = mapImg ? (mapImg.parentElement) : mapPanel;
    if (mapImg) { mapImg.style.backgroundImage = "url('/api/slices/demo?plane=timeslice&index=64&kind=prediction&opacity=0.9')"; mapImg.classList.remove("mix-blend-screen"); mapImg.style.opacity = "0.85"; }
    if (mapHost) {
      els(".absolute.flex.flex-col.items-center", mapHost).forEach((m) => m.remove());
      data.prospects.slice(0, 8).forEach((p) => {
        const col = TIER[p.confidence_tier] || "#859585";
        const m = document.createElement("div");
        m.className = "absolute flex flex-col items-center pointer-events-none";
        m.style.cssText = `top:${(p.map_xy[1] * 100).toFixed(1)}%;left:${(p.map_xy[0] * 100).toFixed(1)}%;transform:translate(-50%,-50%);z-index:15`;
        m.innerHTML = `<div class="w-5 h-5 border-2 rounded-full flex items-center justify-center animate-pulse" style="border-color:${col};box-shadow:0 0 12px ${col}88"><div class="w-1.5 h-1.5 rounded-full" style="background:${col}"></div></div><span class="font-code-sm text-[10px] mt-1 bg-surface/80 px-1 rounded" style="color:${col}">${p.id}</span>`;
        mapHost.appendChild(m);
      });
    }

    // disclaimer banner (AI-assisted, not confirmed)
    const main = el("main");
    if (main && !el("#prospect-disclaimer")) {
      const d = document.createElement("div");
      d.id = "prospect-disclaimer";
      d.className = "flex items-start gap-2 text-xs text-tertiary-fixed-dim bg-tertiary-container/10 border border-tertiary-fixed-dim/30 rounded-lg p-3 mt-2";
      d.innerHTML = `<span class="material-symbols-outlined text-[16px]">gavel</span><span>${data.disclaimer}</span>`;
      const header = main.querySelector(".flex.flex-col.md\\:flex-row") || main.firstElementChild;
      header ? header.after(d) : main.prepend(d);
    }

    // rerun
    els("button").forEach((b) => { if (/rerun/i.test(b.textContent)) b.addEventListener("click", async () => { toast("Re-running prospect analysis…", "info"); await ready(); toast("Prospects updated", "success"); }); });
  }
  document.readyState === "loading" ? document.addEventListener("DOMContentLoaded", ready) : ready();
})();
