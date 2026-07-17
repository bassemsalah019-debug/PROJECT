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
    const job = window.SP.getJob();
    await window.SP.jobSelector(el("main"));
    let data;
    try { data = await API.get(`/api/prospect/${job}`); } catch (e) { toast("Prospect analysis unavailable", "error"); return; }

    // model chip -> real
    els(".font-code-sm").forEach((s) => { if (/Model:/i.test(s.textContent)) s.textContent = "Model: 3D U-Net · epoch 207"; });

    // "Found: N"
    els(".font-code-sm").forEach((s) => { if (/Found:/i.test(s.textContent)) s.textContent = `Found: ${data.summary.prospect_count}`; });

    // B9: replace fake "Block 47-B / Depth 2400m-3100m" chips with honest demo facts.
    const dmin = Math.min(...data.prospects.map((p) => p.depth_range_samples[0]), 0);
    const dmax = Math.max(...data.prospects.map((p) => p.depth_range_samples[1]), 0);
    els(".text-xs.font-medium, .bg-surface\\/80").forEach((s) => {
      if (/Block 47-B/i.test(s.textContent)) s.innerHTML = s.innerHTML.replace(/Block 47-B/i, "Synthetic vol · 128³");
      if (/Depth:/i.test(s.textContent)) s.innerHTML = s.innerHTML.replace(/Depth:[^<]*/i, `Depth: ${dmin}–${dmax} samples`);
    });

    // prospect cards -> only the sidebar's scroll container (keep the bento grid)
    const header = els("h3").find((h) => /identified prospects/i.test(h.textContent));
    const sidebar = header && (header.closest('[class*="col-span-4"]') || header.parentElement.parentElement);
    const list = sidebar && sidebar.querySelector(".overflow-y-auto");
    if (list) list.innerHTML = data.prospects.map(card).join("") || `<div class="text-on-surface-variant text-sm p-4">No fault-bounded candidates at the current threshold.</div>`;

    // map: real fault timeslice + markers (inside the col-span-8 hero panel)
    const mapPanel = els('[class*="col-span-8"]')[0];
    const mapImg = mapPanel && (mapPanel.querySelector(".bg-cover") || mapPanel.querySelector("[data-alt]"));
    const mapHost = mapImg ? (mapImg.parentElement) : mapPanel;
    if (mapImg) { mapImg.style.backgroundImage = `url('/api/slices/${job}?plane=timeslice&index=64&kind=prediction&opacity=0.9')`; mapImg.classList.remove("mix-blend-screen"); mapImg.style.opacity = "0.85"; }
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

    // E4: export controls next to Rerun (industry handoff formats)
    const rerun = els("button").find((b) => /rerun/i.test(b.textContent));
    if (rerun && !el("#prospect-export")) {
      const wrap = document.createElement("div"); wrap.id = "prospect-export"; wrap.className = "flex gap-1";
      wrap.innerHTML = ["csv", "geojson"].map((f) =>
        `<a href="/api/download/${job}/prospects.${f}" target="_blank" class="text-[11px] font-code-sm px-2 py-2 rounded bg-surface-container-high border border-outline-variant/30 text-on-surface hover:text-primary-fixed hover:border-primary-fixed/40 transition-colors">${f.toUpperCase()}</a>`).join("");
      rerun.parentElement.insertBefore(wrap, rerun);
    }

    wireViewControls(mapHost);
  }

  // B6: 2D Map / 3D Volume toggle + zoom/locate controls.
  let zoom = 1, viewer3d = null;
  function wireViewControls(mapHost) {
    if (!mapHost || mapHost.dataset.vcWired) return;
    mapHost.dataset.vcWired = "1";
    const btns = els("button").filter((b) => /2D Map|3D Volume/i.test(b.textContent.trim()));
    const img = mapHost.querySelector(".bg-cover") || mapHost.querySelector("[data-alt]");
    const mount = document.createElement("div");
    mount.style.cssText = "position:absolute;inset:0;z-index:10;display:none";
    mapHost.appendChild(mount);
    const setActive = (b) => btns.forEach((x) => x.className = x === b
      ? "px-3 py-1.5 text-xs font-medium bg-primary-container/20 text-primary border-r border-outline/30"
      : "px-3 py-1.5 text-xs font-medium text-on-surface-variant hover:text-on-surface transition-colors");
    btns.forEach((b) => b.addEventListener("click", async () => {
      const is3d = /3D/i.test(b.textContent); setActive(b);
      mount.style.display = is3d ? "block" : "none";
      if (img) img.style.display = is3d ? "none" : "";
      mapHost.querySelectorAll(".absolute.flex.flex-col.items-center").forEach((m) => m.style.visibility = is3d ? "hidden" : "visible");
      if (is3d && !viewer3d) { try { viewer3d = await load3d(mount); } catch (e) { toast("3D failed: " + e.message, "error"); } }
    }));
    // zoom + locate
    els("button", mapHost).forEach((b) => {
      const ic = b.querySelector(".material-symbols-outlined"); if (!ic) return;
      const n = ic.textContent.trim();
      if (n === "add") b.addEventListener("click", () => applyZoom(img, mount, zoom = Math.min(3, zoom + 0.25)));
      if (n === "remove") b.addEventListener("click", () => applyZoom(img, mount, zoom = Math.max(0.5, zoom - 0.25)));
      if (n === "my_location") b.addEventListener("click", () => { applyZoom(img, mount, zoom = 1); viewer3d && viewer3d.reset(); });
    });
  }
  function applyZoom(img, mount, z) { if (img) img.style.transform = `scale(${z})`; }

  async function load3d(mount) {
    const loadScript = (s) => new Promise((res, rej) => { const el2 = document.createElement("script"); el2.src = s; el2.onload = res; el2.onerror = rej; document.head.appendChild(el2); });
    if (!window.THREE) { await loadScript("/static/js/vendor/three.min.js"); await loadScript("/static/js/vendor/OrbitControls.js"); }
    const THREE = window.THREE;
    const job = window.SP.getJob();
    const meta = await API.get(`/api/3d/${job}`);
    const buf = new Uint8Array(await (await fetch(`/api/3d/${job}/volume`)).arrayBuffer());
    const [d, h, w] = meta.dims;
    const scene = new THREE.Scene();
    const cam = new THREE.PerspectiveCamera(50, mount.clientWidth / mount.clientHeight, 0.1, 5000);
    const home = new THREE.Vector3(d, h, w * 1.4); cam.position.copy(home);
    const rend = new THREE.WebGLRenderer({ antialias: true, alpha: true });
    rend.setSize(mount.clientWidth, mount.clientHeight); rend.setPixelRatio(Math.min(2, devicePixelRatio));
    mount.appendChild(rend.domElement);
    const ctrl = new THREE.OrbitControls(cam, rend.domElement); ctrl.enableDamping = true; ctrl.target.set(0, 0, 0);
    scene.add(new THREE.LineSegments(new THREE.EdgesGeometry(new THREE.BoxGeometry(d, h, w)), new THREE.LineBasicMaterial({ color: 0x3b4a3d, transparent: true, opacity: 0.5 })));
    const pos = [];
    for (let i = 0; i < d; i++) for (let j = 0; j < h; j++) for (let k = 0; k < w; k++) if (buf[(i * h + j) * w + k] >= 128) pos.push(i - d / 2, j - h / 2, k - w / 2);
    const g = new THREE.BufferGeometry(); g.setAttribute("position", new THREE.Float32BufferAttribute(pos, 3));
    scene.add(new THREE.Points(g, new THREE.PointsMaterial({ color: 0xff5449, size: 1.7, transparent: true, opacity: 0.8, blending: THREE.AdditiveBlending, depthWrite: false })));
    (function loop() { ctrl.update(); rend.render(scene, cam); requestAnimationFrame(loop); })();
    return { reset: () => { cam.position.copy(home); ctrl.target.set(0, 0, 0); } };
  }

  document.readyState === "loading" ? document.addEventListener("DOMContentLoaded", ready) : ready();
})();
