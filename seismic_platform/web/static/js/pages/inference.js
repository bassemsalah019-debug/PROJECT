/* 3D Fault Viewer + Live Inference Engine — the interactive centerpiece.
 * Adds an upload/predict panel, a real Three.js fault cloud, and 2D slice
 * navigation, wiring the existing Stitch slice/opacity controls to real data.
 */
(function () {
  const { API, el, els, toast } = window.SP;
  const CYAN = 0x00dbe7;
  let STATE = { jobId: null, dims: null, shape: null, threshold: 0.5, opacity: 0.75, plane: "inline", index: 0, playing: false };

  // ---- lazy vendor loader -------------------------------------------------
  function loadScript(src) {
    return new Promise((res, rej) => {
      const s = document.createElement("script");
      s.src = src; s.onload = res; s.onerror = () => rej(new Error("load " + src));
      document.head.appendChild(s);
    });
  }

  // ---- 3D viewer ----------------------------------------------------------
  const Viewer = {
    ready: false, raw: null, dims: null,
    init(container) {
      if (this.ready) return;
      const THREE = window.THREE;
      this.THREE = THREE;
      this.scene = new THREE.Scene();
      const w = container.clientWidth || 800, h = container.clientHeight || 600;
      this.camera = new THREE.PerspectiveCamera(50, w / h, 0.1, 5000);
      this.camera.position.set(120, 90, 160);
      this.renderer = new THREE.WebGLRenderer({ antialias: true, alpha: true });
      this.renderer.setSize(w, h); this.renderer.setPixelRatio(Math.min(2, devicePixelRatio));
      this.renderer.domElement.style.cssText = "position:absolute;inset:0;width:100%;height:100%";
      container.appendChild(this.renderer.domElement);
      this.controls = new THREE.OrbitControls(this.camera, this.renderer.domElement);
      this.controls.enableDamping = true; this.controls.dampingFactor = 0.08;
      this.scene.add(new THREE.AmbientLight(0xffffff, 0.9));
      this.home = this.camera.position.clone();
      window.addEventListener("resize", () => this.resize(container));
      const loop = () => { this.controls.update(); this.renderer.render(this.scene, this.camera); requestAnimationFrame(loop); };
      loop();
      this.ready = true;
    },
    resize(c) {
      if (!this.ready) return;
      const w = c.clientWidth, h = c.clientHeight;
      this.camera.aspect = w / h; this.camera.updateProjectionMatrix(); this.renderer.setSize(w, h);
    },
    async load(jobId) {
      const meta = await API.get(`/api/3d/${jobId}`);
      const buf = await (await fetch(`/api/3d/${jobId}/volume`)).arrayBuffer();
      this.raw = new Uint8Array(buf); this.dims = meta.dims;
      this.addBox();
      this.rebuild(STATE.threshold, STATE.opacity);
      this.frame();
    },
    addBox() {
      const THREE = this.THREE;
      if (this.box) this.scene.remove(this.box);
      const [d, h, w] = this.dims;
      const geo = new THREE.BoxGeometry(d, h, w);
      this.box = new THREE.LineSegments(new THREE.EdgesGeometry(geo),
        new THREE.LineBasicMaterial({ color: CYAN, transparent: true, opacity: 0.25 }));
      this.box.position.set(0, 0, 0);
      this.scene.add(this.box);
    },
    rebuild(threshold, opacity) {
      if (!this.raw) return;
      const THREE = this.THREE, [d, h, w] = this.dims, thr = threshold * 255;
      const pos = [], col = [];
      const c0 = new THREE.Color(CYAN), c1 = new THREE.Color(0xffffff);
      for (let i = 0; i < d; i++) for (let j = 0; j < h; j++) for (let k = 0; k < w; k++) {
        const v = this.raw[(i * h + j) * w + k];
        if (v < thr) continue;
        pos.push(i - d / 2, j - h / 2, k - w / 2);
        const t = (v / 255 - threshold) / (1 - threshold + 1e-6);
        const c = c0.clone().lerp(c1, Math.min(1, Math.max(0, t)) * 0.5);
        col.push(c.r, c.g, c.b);
      }
      if (this.points) this.scene.remove(this.points);
      const g = new THREE.BufferGeometry();
      g.setAttribute("position", new THREE.Float32BufferAttribute(pos, 3));
      g.setAttribute("color", new THREE.Float32BufferAttribute(col, 3));
      this.points = new THREE.Points(g, new THREE.PointsMaterial({
        size: 1.6, vertexColors: true, transparent: true, opacity: opacity,
        sizeAttenuation: true, depthWrite: false, blending: THREE.AdditiveBlending,
      }));
      this.scene.add(this.points);
      return pos.length / 3;
    },
    setOpacity(o) { if (this.points) this.points.material.opacity = o; },
    reset() { if (this.ready) { this.camera.position.copy(this.home); this.controls.target.set(0, 0, 0); } },
    frame() { this.reset(); },
  };

  // ---- 2D slice -----------------------------------------------------------
  let sliceTimer = null;
  function updateSlice() {
    const img = el("#sp-slice2d-img");
    if (!img || !STATE.jobId) return;
    clearTimeout(sliceTimer);
    sliceTimer = setTimeout(() => {
      img.src = `/api/slices/${STATE.jobId}?plane=${STATE.plane}&index=${STATE.index}` +
        `&kind=overlay&threshold=${STATE.threshold}&opacity=${STATE.opacity}&_=${Date.now()}`;
    }, 60);
  }

  // ---- load a result into the whole page ----------------------------------
  async function loadResult(jobId) {
    STATE.jobId = jobId;
    const r = await API.get(`/api/result/${jobId}`);
    STATE.shape = r.shape; STATE.threshold = r.threshold || 0.5;
    STATE.index = r.planes.inline.default; STATE.plane = "inline";
    wireControlsToShape(r.planes);
    updateFloatingMetrics(r);
    updateSlice();
    try { await Viewer.load(jobId); } catch (e) { toast("3D unavailable: " + e.message, "error"); }
    const n = Viewer.points ? Viewer.points.geometry.attributes.position.count : 0;
    setStat("#sp-pointcount", n.toLocaleString() + " voxels");
    toast(`Loaded ${r.is_demo ? "demo" : "prediction"} · ${r.shape.join("×")}`, "success");
  }

  function updateFloatingMetrics(r) {
    // COHERENT FRACTION floating card -> real fault fraction / gt F1.
    els(".glass-popover .text-display-lg").forEach((n) => {
      const gt = r.stats?.ground_truth_f1;
      n.textContent = gt != null ? gt.toFixed(3) : (r.stats?.fault_voxel_fraction ?? 0).toFixed(4);
      const card = n.closest(".glass-popover");
      const lab = card && card.querySelector(".text-label-caps");
      if (lab && gt != null) lab.textContent = "GROUND-TRUTH F1";
      // Shift the card clear of the injected Live-Inference panel (which is
      // pinned top-left) so nothing overlaps.
      if (card && /left-1\/4/.test(card.className)) { card.classList.remove("left-1/4"); card.style.left = "480px"; }
    });
    els(".glass-popover .font-mono-data").forEach((n) => {
      if (/model:/i.test(n.textContent)) n.textContent = "Model: 3D U-Net · epoch 207";
    });
  }

  function setStat(sel, txt) { const e = el(sel); if (e) e.textContent = txt; }

  // ---- wire the existing Stitch controls ----------------------------------
  function wireControlsToShape(planes) {
    const ranges = els("aside input[type=range]");
    // order in the Stitch markup: inline, crossline, timeslice, opacity
    const cfg = [
      { plane: "inline", max: planes.inline.max, val: planes.inline.default },
      { plane: "crossline", max: planes.crossline.max, val: planes.crossline.default },
      { plane: "timeslice", max: planes.timeslice.max, val: planes.timeslice.default },
    ];
    ranges.forEach((rng, i) => {
      if (i < 3) {
        rng.max = cfg[i].max; rng.min = 0; rng.value = cfg[i].val;
        const disp = valueSpanFor(rng);
        if (disp) disp.textContent = cfg[i].val;
        rng.addEventListener("input", () => {
          STATE.plane = cfg[i].plane; STATE.index = +rng.value;
          if (disp) disp.textContent = rng.value;
          updateSlice();
        });
      } else if (i === 3) { // opacity
        rng.value = Math.round(STATE.opacity * 100);
        rng.addEventListener("input", () => {
          STATE.opacity = +rng.value / 100; Viewer.setOpacity(STATE.opacity); updateSlice();
        });
      }
    });
    // Playback: play_arrow animates the active inline slice.
    els("aside button").forEach((b) => {
      const icon = b.querySelector(".material-symbols-outlined");
      if (!icon) return;
      const name = icon.textContent.trim();
      if (name === "play_arrow") b.addEventListener("click", () => togglePlay(b, ranges[0], cfg[0]));
      if (name === "skip_next") b.addEventListener("click", () => step(ranges[0], cfg[0], +1));
      if (name === "skip_previous") b.addEventListener("click", () => step(ranges[0], cfg[0], -1));
    });
  }
  function valueSpanFor(rng) {
    const row = rng.closest(".space-y-2") || rng.parentElement;
    return row ? row.querySelector(".font-mono-data.text-primary-fixed-dim") : null;
  }
  function step(rng, cfg, dir) {
    let v = Math.min(cfg.max, Math.max(0, +rng.value + dir * Math.ceil(cfg.max / 40)));
    rng.value = v; STATE.plane = cfg.plane; STATE.index = v;
    const d = valueSpanFor(rng); if (d) d.textContent = v; updateSlice();
  }
  function togglePlay(btn, rng, cfg) {
    STATE.playing = !STATE.playing;
    const icon = btn.querySelector(".material-symbols-outlined");
    icon.textContent = STATE.playing ? "pause" : "play_arrow";
    const tick = () => {
      if (!STATE.playing) return;
      let v = (+rng.value + Math.ceil(cfg.max / 60)); if (v > cfg.max) v = 0;
      rng.value = v; STATE.plane = cfg.plane; STATE.index = v;
      const d = valueSpanFor(rng); if (d) d.textContent = v; updateSlice();
      setTimeout(tick, 140);
    };
    tick();
  }

  // ---- injected UI: upload panel, 2D PiP, threshold, actions --------------
  function injectUI() {
    const main = el("main");
    // Mount 3D into the background container.
    const bg = el("main .absolute.inset-0.z-0") || main;
    const inner = bg.querySelector("div"); if (inner) { inner.style.backgroundImage = "none"; }
    const mount = document.createElement("div");
    mount.id = "sp-3d"; mount.style.cssText = "position:absolute;inset:0;z-index:1";
    bg.appendChild(mount);

    // Upload / control panel (top-left, on-brand glass).
    const panel = document.createElement("div");
    panel.className = "glass-panel rounded-xl z-30";
    panel.style.cssText = "position:absolute;left:100px;top:96px;width:320px;padding:20px;display:flex;flex-direction:column;gap:14px";
    panel.innerHTML = `
      <div class="flex items-center justify-between">
        <h2 class="text-headline-md font-headline-md text-on-surface">Live Inference</h2>
        <span id="sp-pointcount" class="text-mono-data font-mono-data text-primary-fixed-dim">—</span>
      </div>
      <div id="sp-drop" class="rounded-lg border border-dashed border-primary-fixed-dim/40 p-4 text-center cursor-pointer hover:bg-primary-fixed-dim/5 transition-colors">
        <span class="material-symbols-outlined text-primary-fixed-dim">upload_file</span>
        <div class="text-mono-data font-mono-data text-on-surface-variant/80 mt-1">Drop SEG-Y / NPY / NPZ<br/>or click to browse</div>
        <input id="sp-file" type="file" accept=".npy,.npz,.segy,.sgy,.dat" class="hidden"/>
      </div>
      <div id="sp-meta" class="text-mono-data font-mono-data text-on-surface-variant/70" style="display:none"></div>
      <div class="flex items-center gap-2">
        <label class="text-label-caps font-label-caps text-on-surface-variant">THRESHOLD</label>
        <span id="sp-thr-val" class="text-mono-data font-mono-data text-primary-fixed-dim ml-auto">0.50</span>
      </div>
      <input id="sp-thr" type="range" min="5" max="95" value="50"/>
      <div class="flex gap-2">
        <button id="sp-run" class="flex-1 btn-primary rounded py-2 text-label-caps font-label-caps" style="opacity:.5" disabled>RUN PREDICTION</button>
        <button id="sp-demo" class="btn-ghost rounded py-2 px-3 text-label-caps font-label-caps">DEMO</button>
      </div>
      <div id="sp-prog" class="h-1 w-full bg-white/10 rounded overflow-hidden" style="display:none">
        <div id="sp-prog-bar" class="h-full bg-primary-fixed-dim" style="width:0%"></div>
      </div>
      <div id="sp-status" class="text-mono-data font-mono-data text-on-surface-variant/60"></div>
      <div class="flex gap-2 flex-wrap">
        <button id="sp-reset" class="btn-ghost rounded py-1.5 px-3 text-label-caps font-label-caps">RESET VIEW</button>
        <button id="sp-full" class="btn-ghost rounded py-1.5 px-3 text-label-caps font-label-caps">FULLSCREEN</button>
        <button id="sp-dl" class="btn-ghost rounded py-1.5 px-3 text-label-caps font-label-caps">DOWNLOADS</button>
      </div>`;
    main.appendChild(panel);

    // 2D slice picture-in-picture (bottom-right, above the aside on small screens).
    const pip = document.createElement("div");
    pip.className = "glass-panel rounded-xl z-30 hidden xl:block";
    pip.style.cssText = "position:absolute;right:360px;bottom:96px;width:260px;padding:10px";
    pip.innerHTML = `<div class="text-label-caps font-label-caps text-on-surface-variant mb-2">2D SLICE · OVERLAY</div>
      <img id="sp-slice2d-img" alt="slice" style="width:100%;border-radius:8px;background:#0e0e0e;min-height:120px"/>`;
    main.appendChild(pip);

    wireInjected();
  }

  function wireInjected() {
    const fileInput = el("#sp-file"), drop = el("#sp-drop"), runBtn = el("#sp-run");
    let uploadId = null;
    drop.addEventListener("click", () => fileInput.click());
    ["dragover", "dragenter"].forEach((ev) => drop.addEventListener(ev, (e) => { e.preventDefault(); drop.classList.add("bg-primary-fixed-dim/10"); }));
    ["dragleave", "drop"].forEach((ev) => drop.addEventListener(ev, (e) => { e.preventDefault(); drop.classList.remove("bg-primary-fixed-dim/10"); }));
    drop.addEventListener("drop", (e) => { if (e.dataTransfer.files[0]) handleFile(e.dataTransfer.files[0]); });
    fileInput.addEventListener("change", () => { if (fileInput.files[0]) handleFile(fileInput.files[0]); });

    async function handleFile(file) {
      setStatus(`Uploading ${file.name}…`);
      showProgress(0);
      try {
        const up = await API.upload(file, (f) => showProgress(f * 40));
        uploadId = up.upload_id;
        const m = up.metadata;
        const meta = el("#sp-meta"); meta.style.display = "block";
        meta.innerHTML = `<b class="text-on-surface">${up.filename}</b><br/>` +
          `shape ${m.shape.join("×")} · ${m.dtype}<br/>${up.size_mb} MB · ~${up.estimated_runtime_s}s`;
        runBtn.disabled = false; runBtn.style.opacity = "1";
        setStatus("Ready to run."); showProgress(0, true);
        toast("Volume validated", "success");
      } catch (e) { setStatus("Upload failed: " + e.message); toast(e.message, "error"); showProgress(0, true); }
    }

    runBtn.addEventListener("click", async () => {
      if (!uploadId) return;
      runBtn.disabled = true; runBtn.style.opacity = ".5";
      setStatus("Queued…"); showProgress(45);
      try {
        const { job_id } = await API.postForm("/api/predict", { upload_id: uploadId, threshold: STATE.threshold });
        streamJob(job_id, runBtn);
      } catch (e) { setStatus("Predict failed: " + e.message); runBtn.disabled = false; runBtn.style.opacity = "1"; }
    });

    el("#sp-demo").addEventListener("click", () => loadResult("demo"));
    el("#sp-reset").addEventListener("click", () => Viewer.reset());
    el("#sp-full").addEventListener("click", () => {
      const t = el("main"); if (!document.fullscreenElement) t.requestFullscreen?.(); else document.exitFullscreen?.();
    });
    el("#sp-dl").addEventListener("click", () => downloadsMenu());

    const thr = el("#sp-thr");
    thr.addEventListener("input", () => {
      STATE.threshold = +thr.value / 100;
      el("#sp-thr-val").textContent = STATE.threshold.toFixed(2);
      Viewer.rebuild(STATE.threshold, STATE.opacity);
      const n = Viewer.points ? Viewer.points.geometry.attributes.position.count : 0;
      setStat("#sp-pointcount", n.toLocaleString() + " voxels");
      updateSlice();
    });
  }

  function streamJob(jobId, runBtn) {
    const es = new EventSource(`/api/jobs/${jobId}/events`);
    es.onmessage = (e) => {
      const d = JSON.parse(e.data);
      setStatus(d.message || d.status);
      if (typeof d.progress === "number") showProgress(45 + d.progress * 0.55);
      if (d.status === "done") { es.close(); showProgress(100); loadResult(jobId); runBtn.disabled = false; runBtn.style.opacity = "1"; }
      if (d.status === "error") { es.close(); setStatus("Error: " + d.message); toast(d.message, "error"); runBtn.disabled = false; runBtn.style.opacity = "1"; }
    };
    es.onerror = () => { es.close(); setStatus("Progress stream closed"); };
  }

  function downloadsMenu() {
    if (!STATE.jobId) return toast("Run or load a prediction first", "info");
    const base = `/api/download/${STATE.jobId}`;
    const items = [
      ["Probability .npy", `${base}/prob.npy`], ["Mask .npy", `${base}/mask.npy`],
      ["Overlay .png", `${base}/overlay.png?plane=${STATE.plane}&index=${STATE.index}&threshold=${STATE.threshold}&opacity=${STATE.opacity}`],
      ["Stats .json", `${base}/stats.json`], ["Stats .csv", `${base}/stats.csv`], ["Report .pdf", `${base}/report.pdf`],
    ];
    let menu = el("#sp-dlmenu");
    if (menu) { menu.remove(); return; }
    menu = document.createElement("div");
    menu.id = "sp-dlmenu"; menu.className = "glass-popover rounded-lg z-40";
    menu.style.cssText = "position:absolute;left:100px;bottom:120px;width:260px;padding:10px;display:flex;flex-direction:column;gap:6px";
    menu.innerHTML = items.map(([t, u]) =>
      `<a href="${u}" class="text-mono-data font-mono-data text-on-surface hover:text-primary-fixed-dim py-1.5 px-2 rounded hover:bg-white/5">${t}</a>`).join("");
    el("main").appendChild(menu);
  }

  function setStatus(t) { const e = el("#sp-status"); if (e) e.textContent = t; }
  function showProgress(pct, hide) {
    const wrap = el("#sp-prog"), bar = el("#sp-prog-bar");
    if (!wrap) return; wrap.style.display = hide ? "none" : "block";
    if (bar) bar.style.width = Math.max(0, Math.min(100, pct)) + "%";
  }

  async function ready() {
    injectUI();
    try {
      await loadScript("/static/js/vendor/three.min.js");
      await loadScript("/static/js/vendor/OrbitControls.js");
      Viewer.init(el("#sp-3d"));
    } catch (e) { toast("3D engine failed to load", "error"); }
    await window.SP.waitForDemo(90000);
    loadResult("demo").catch((e) => setStatus("Demo not ready: " + e.message));
  }
  document.readyState === "loading" ? document.addEventListener("DOMContentLoaded", ready) : ready();
})();
