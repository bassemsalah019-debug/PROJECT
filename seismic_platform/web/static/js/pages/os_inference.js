/* Live Inference workbench (Seismic Intelligence OS).
 * Wires upload/predict/demo, custom sliders, result tabs (Ground Truth /
 * Prediction / Overlay / Difference), a 2D slice inset, real Three.js clouds
 * (prediction red, ground-truth green, confusion), and downloads.
 * Color semantics come from /api/colors. Copilot panel is wired in os_copilot.js.
 */
(function () {
  const { API, el, els, toast } = window.SP;
  let COLORS = { gt: "#00e676", pred: "#ff5449", overlap: "#ffd600" };
  const STATE = { jobId: null, shape: null, threshold: 0.5, opacity: 0.75,
    plane: "inline", index: 0, kind: "prediction", hasGt: false, uploadId: null };
  const SLIDERS = {};

  function loadScript(src) {
    return new Promise((res, rej) => { const s = document.createElement("script"); s.src = src; s.onload = res; s.onerror = () => rej(new Error(src)); document.head.appendChild(s); });
  }
  const hex = (h) => parseInt(h.replace("#", ""), 16);

  // ---------------- 3D viewer ----------------
  const Viewer = {
    ready: false, prob: null, gt: null, dims: null, _layers: [],
    init(container) {
      const THREE = window.THREE; this.THREE = THREE;
      const w = container.clientWidth || 800, h = container.clientHeight || 600;
      this.scene = new THREE.Scene();
      this.camera = new THREE.PerspectiveCamera(50, w / h, 0.1, 6000);
      this.camera.position.set(120, 95, 165);
      this.renderer = new THREE.WebGLRenderer({ antialias: true, alpha: true });
      this.renderer.setSize(w, h); this.renderer.setPixelRatio(Math.min(2, devicePixelRatio));
      this.renderer.domElement.style.cssText = "width:100%;height:100%;display:block";
      container.appendChild(this.renderer.domElement);
      this.controls = new THREE.OrbitControls(this.camera, this.renderer.domElement);
      this.controls.enableDamping = true; this.controls.dampingFactor = 0.08;
      this.scene.add(new THREE.AmbientLight(0xffffff, 0.9));
      this.home = this.camera.position.clone();
      const loop = () => { this.controls.update(); this.renderer.render(this.scene, this.camera); requestAnimationFrame(loop); };
      loop();
      new ResizeObserver(() => {
        const W = container.clientWidth, H = container.clientHeight;
        if (W && H) { this.camera.aspect = W / H; this.camera.updateProjectionMatrix(); this.renderer.setSize(W, H); }
      }).observe(container);
      this.ready = true;
    },
    async load(jobId, hasGt) {
      const meta = await API.get(`/api/3d/${jobId}`);
      this.dims = meta.dims;
      this.prob = new Uint8Array(await (await fetch(`/api/3d/${jobId}/volume`)).arrayBuffer());
      this.gt = null;
      if (hasGt) { try { this.gt = new Uint8Array(await (await fetch(`/api/3d/${jobId}/gt`)).arrayBuffer()); } catch {} }
      this.addBox(); this.rebuild(); this.reset();
    },
    addBox() {
      const THREE = this.THREE; if (this.box) this.scene.remove(this.box);
      const [d, h, w] = this.dims;
      this.box = new THREE.LineSegments(new THREE.EdgesGeometry(new THREE.BoxGeometry(d, h, w)),
        new THREE.LineBasicMaterial({ color: 0x3b4a3d, transparent: true, opacity: 0.5 }));
      this.scene.add(this.box);
    },
    _cloud(coords, color, opacity) {
      const THREE = this.THREE;
      const g = new THREE.BufferGeometry();
      g.setAttribute("position", new THREE.Float32BufferAttribute(coords, 3));
      return new THREE.Points(g, new THREE.PointsMaterial({ color, size: 1.7, transparent: true,
        opacity, sizeAttenuation: true, depthWrite: false, blending: THREE.AdditiveBlending }));
    },
    rebuild() {
      if (!this.prob) return;
      const [d, h, w] = this.dims, thr = STATE.threshold * 255, op = STATE.opacity;
      this._layers.forEach((p) => this.scene.remove(p)); this._layers = [];
      const pred = [], gtOnly = [], tp = [], fp = [], gtCloud = [];
      for (let i = 0; i < d; i++) for (let j = 0; j < h; j++) for (let k = 0; k < w; k++) {
        const idx = (i * h + j) * w + k;
        const isPred = this.prob[idx] >= thr;
        const isGt = this.gt ? this.gt[idx] > 0 : false;
        if (!isPred && !isGt) continue;
        const x = i - d / 2, y = j - h / 2, z = k - w / 2;
        if (STATE.kind === "difference" && this.gt) {
          if (isPred && isGt) tp.push(x, y, z); else if (isPred) fp.push(x, y, z); else if (isGt) gtOnly.push(x, y, z);
        } else if (STATE.kind === "groundtruth") { if (isGt) gtCloud.push(x, y, z); }
        else if (STATE.kind === "overlay") { if (isPred) pred.push(x, y, z); if (isGt) gtCloud.push(x, y, z); }
        else { if (isPred) pred.push(x, y, z); }
      }
      const add = (arr, c, o) => { if (arr.length) { const p = this._cloud(arr, c, o); this._layers.push(p); this.scene.add(p); } };
      add(pred, hex(COLORS.pred), op);
      add(gtCloud, hex(COLORS.gt), op * 0.9);
      add(tp, hex(COLORS.overlap), op);
      add(fp, hex(COLORS.pred), op);
      add(gtOnly, hex(COLORS.gt), op);
      const n = (pred.length + gtCloud.length + tp.length + fp.length + gtOnly.length) / 3;
      const stat = el("#os-voxelcount"); if (stat) stat.textContent = Math.round(n).toLocaleString() + " voxels";
    },
    setGrid(v) { if (this.box) this.box.visible = v; },
    reset() { if (this.ready) { this.camera.position.copy(this.home); this.controls.target.set(0, 0, 0); } },
  };

  // ---------------- 2D slice inset ----------------
  let sliceTimer = null;
  function updateSlice() {
    const img = el("#os-slice2d"); if (!img || !STATE.jobId) return;
    clearTimeout(sliceTimer);
    sliceTimer = setTimeout(() => {
      img.src = `/api/slices/${STATE.jobId}?plane=${STATE.plane}&index=${STATE.index}` +
        `&kind=${STATE.kind}&threshold=${STATE.threshold}&opacity=${STATE.opacity}&_=${Date.now()}`;
    }, 55);
  }

  // ---------------- custom slider binding ----------------
  function bindSlider(labelRe, opts) {
    const label = els(".font-label-caps").find((s) => labelRe.test(s.textContent));
    if (!label) return null;
    const group = label.closest(".flex.flex-col") || label.parentElement.parentElement;
    const track = group.querySelector(".relative.h-1") || group.querySelector(".relative");
    if (!track) return null;
    const fill = track.querySelector("div");
    const handle = track.children[1] || fill;
    const valSpan = group.querySelector(".text-primary-fixed") || group.querySelector(".font-code-sm");
    const input = document.createElement("input");
    input.type = "range"; input.min = opts.min; input.max = opts.max; input.value = opts.value; input.step = opts.step || 1;
    input.style.cssText = "position:absolute;left:0;top:-9px;width:100%;height:20px;margin:0;opacity:0;cursor:pointer;z-index:5";
    track.style.position = "relative"; track.appendChild(input);
    const apply = (v) => {
      const pct = ((v - opts.min) / (opts.max - opts.min)) * 100;
      if (fill) fill.style.width = pct + "%";
      if (handle && handle !== fill) handle.style.left = pct + "%";
      if (valSpan) valSpan.textContent = opts.fmt(v);
    };
    input.addEventListener("input", () => { const v = +input.value; apply(v); opts.onChange(v); });
    apply(opts.value);  // sync visual fill + label to the real initial value
    return { set: (v) => { input.value = v; apply(v); }, setMax: (m) => { input.max = m; } };
  }

  // ---------------- result tabs ----------------
  function wireTabs() {
    const tabs = els("button").filter((b) => /^(Ground Truth|Prediction|Overlay|Difference)$/.test(b.textContent.trim()));
    const kindOf = { "Ground Truth": "groundtruth", "Prediction": "prediction", "Overlay": "overlay", "Difference": "difference" };
    tabs.forEach((b) => b.addEventListener("click", () => {
      const t = b.textContent.trim();
      if ((t === "Ground Truth" || t === "Difference") && !STATE.hasGt) { toast("No ground truth for this volume", "info"); return; }
      tabs.forEach((x) => { x.className = "px-4 py-1.5 rounded-full text-code-sm font-code-sm font-semibold text-on-surface hover:bg-surface-container-high transition-colors"; });
      b.className = "px-4 py-1.5 rounded-full text-code-sm font-code-sm font-semibold bg-primary-fixed/20 text-primary-fixed border border-primary-fixed/30";
      STATE.kind = kindOf[t]; Viewer.rebuild(); updateSlice();
    }));
  }

  // ---------------- load a result ----------------
  async function loadResult(jobId, makeActive = false) {
    STATE.jobId = jobId;
    // Persist as the shared "active volume" so Prospect / Analytics follow it.
    // Skipped on the page's warm-up auto-load so it never clobbers a real job.
    if (makeActive) window.SP.setJob(jobId);
    const r = await API.get(`/api/result/${jobId}`);
    STATE.shape = r.shape; STATE.hasGt = r.has_gt;
    STATE.index = Math.floor(r.shape[0] / 2); STATE.plane = "inline";
    if (SLIDERS.inline) { SLIDERS.inline.setMax(r.shape[0] - 1); SLIDERS.inline.set(STATE.index); }
    if (SLIDERS.crossline) SLIDERS.crossline.setMax(r.shape[1] - 1);
    if (SLIDERS.timeslice) SLIDERS.timeslice.setMax(r.shape[2] - 1);
    const gt = r.stats && r.stats.ground_truth_f1;
    const f1card = els(".glass-panel").find((c) => /GROUND-TRUTH F1/i.test(c.textContent));
    if (f1card) { const v = f1card.querySelector(".font-display-xl") || f1card.querySelector('[class*="text-["]'); if (v) v.textContent = gt != null ? gt.toFixed(3) : "N/A"; }
    wireProductFiles();
    updateSlice();
    try { await Viewer.load(jobId, r.has_gt); } catch (e) { toast("3D unavailable: " + e.message, "error"); }
    toast(`Loaded ${r.is_demo ? "demo" : "prediction"} · ${r.shape.join("×")}`, "success");
    window.dispatchEvent(new CustomEvent("os:result", { detail: { jobId, result: r } }));
  }

  function wireProductFiles() {
    const map = { "probability.npy": "prob.npy", "mask.npy": "mask.npy", "overlay.png": "overlay.png", "stats.json": "stats.json" };
    els(".glass-panel span").forEach((s) => {
      const key = s.textContent.trim().toLowerCase();
      if (!map[key]) return;
      const row = s.closest(".flex.items-center.justify-between");
      if (!row || row.dataset.wired) return;
      row.dataset.wired = "1"; row.style.cursor = "pointer";
      // Build the URL at click time so it always reflects the live threshold/plane.
      row.addEventListener("click", () => {
        if (!STATE.jobId) { toast("Run or load a prediction first", "info"); return; }
        const q = key === "overlay.png"
          ? `?plane=${STATE.plane}&index=${STATE.index}&threshold=${STATE.threshold}&opacity=${STATE.opacity}` : "";
        window.open(`/api/download/${STATE.jobId}/${map[key]}${q}`, "_blank");
      });
    });
  }

  // ---------------- upload / predict / demo ----------------
  function wireControls() {
    SLIDERS.threshold = bindSlider(/PROBABILITY THRESHOLD/i, { min: 5, max: 95, value: 50,
      fmt: (v) => (v / 100).toFixed(2), onChange: (v) => { STATE.threshold = v / 100; Viewer.rebuild(); updateSlice(); } });
    SLIDERS.inline = bindSlider(/^INLINE$/i, { min: 0, max: 127, value: 64, fmt: (v) => v,
      onChange: (v) => { STATE.plane = "inline"; STATE.index = v; updateSlice(); } });
    SLIDERS.crossline = bindSlider(/^CROSSLINE$/i, { min: 0, max: 127, value: 32, fmt: (v) => v,
      onChange: (v) => { STATE.plane = "crossline"; STATE.index = v; updateSlice(); } });
    SLIDERS.timeslice = bindSlider(/TIME SLICE/i, { min: 0, max: 127, value: 64, fmt: (v) => v,
      onChange: (v) => { STATE.plane = "timeslice"; STATE.index = v; updateSlice(); } });
    SLIDERS.opacity = bindSlider(/HEATMAP OPACITY/i, { min: 0, max: 100, value: 75, fmt: (v) => v + "%",
      onChange: (v) => { STATE.opacity = v / 100; Viewer.rebuild(); updateSlice(); } });

    const drop = els(".border-dashed").find((d) => /Drop SEG-Y/i.test(d.textContent));
    if (drop) {
      const input = document.createElement("input"); input.type = "file"; input.accept = ".npy,.npz,.segy,.sgy,.dat"; input.style.display = "none";
      drop.appendChild(input);
      drop.addEventListener("click", () => input.click());
      ["dragover", "dragenter"].forEach((e) => drop.addEventListener(e, (ev) => { ev.preventDefault(); drop.classList.add("border-primary"); }));
      ["dragleave", "drop"].forEach((e) => drop.addEventListener(e, (ev) => { ev.preventDefault(); drop.classList.remove("border-primary"); }));
      drop.addEventListener("drop", (ev) => { if (ev.dataTransfer.files[0]) handleFile(ev.dataTransfer.files[0]); });
      input.addEventListener("change", () => { if (input.files[0]) handleFile(input.files[0]); });
    }
    const runBtn = els("button").find((b) => /RUN PREDICTION/i.test(b.textContent));
    const demoBtn = els("button").find((b) => /DEMO MODE/i.test(b.textContent));
    if (demoBtn) demoBtn.addEventListener("click", () => loadResult("demo", true));
    if (runBtn) runBtn.addEventListener("click", async () => {
      if (!STATE.uploadId) { toast("Upload a volume first", "info"); return; }
      setRunEnabled(false); setStatus("Queued…");
      try { const { job_id } = await API.postForm("/api/predict", { upload_id: STATE.uploadId, threshold: STATE.threshold }); streamJob(job_id); }
      catch (e) { setRunEnabled(true); setStatus("Predict failed"); toast(e.message, "error"); }
    });
    els("button[title]").forEach((b) => {
      const t = b.getAttribute("title");
      if (/reset/i.test(t)) b.addEventListener("click", () => Viewer.reset());
      if (/grid/i.test(t)) b.addEventListener("click", () => { Viewer._grid = !Viewer._grid; Viewer.setGrid(Viewer._grid); });
      if (/fullscreen/i.test(t)) b.addEventListener("click", () => { const c = el("#threejs-container-ANIMATION_4"); const host = c && c.parentElement; if (host) { if (!document.fullscreenElement) host.requestFullscreen?.(); else document.exitFullscreen?.(); } });
    });
    Viewer._grid = true;
  }

  async function handleFile(file) {
    setStatus(`Uploading ${file.name}…`);
    try {
      const up = await API.upload(file, () => {});
      STATE.uploadId = up.upload_id;
      // Match any uploaded format on first use, then keep a stable id (B3).
      const info = el("#sp-fileinfo") ||
        els(".glass-panel .font-semibold").find((s) => /\.(npy|npz|segy|sgy|dat)$/i.test(s.textContent.trim()));
      if (info) {
        info.id = "sp-fileinfo";
        info.textContent = up.filename;
        const lines = info.parentElement.querySelectorAll(".font-code-sm");
        if (lines[0]) lines[0].textContent = `Shape ${up.metadata.shape.join("×")} · ${up.metadata.dtype}`;
        if (lines[1]) lines[1].textContent = `${up.size_mb} MB · ~${up.estimated_runtime_s}s`;
      }
      setStatus("Loaded — ready to run.");
      toast("Volume validated", "success");
    } catch (e) { setStatus("Upload failed"); toast(e.message, "error"); }
  }

  function streamJob(jobId) {
    setStatus("Running inference…");
    const es = new EventSource(`/api/jobs/${jobId}/events`);
    es.onmessage = (e) => {
      const d = JSON.parse(e.data);
      setStatus(d.message || d.status);
      if (d.status === "done") { es.close(); setRunEnabled(true); loadResult(jobId, true); }
      if (d.status === "error") { es.close(); setRunEnabled(true); setStatus("Error: " + (d.message || "failed")); toast(d.message || "Inference failed", "error"); }
    };
    es.onerror = () => { es.close(); setRunEnabled(true); setStatus("Connection lost"); toast("Progress stream closed — check job status", "error"); };
  }

  // B11: gate the RUN/DEMO buttons on the model being warm.
  function setRunEnabled(on) {
    els("button").forEach((b) => {
      if (/RUN PREDICTION|DEMO MODE/i.test(b.textContent)) {
        b.disabled = !on; b.style.opacity = on ? "1" : "0.5"; b.style.cursor = on ? "" : "not-allowed";
      }
    });
  }

  function setStatus(t) {
    const s = els(".glass-panel .text-primary").find((n) => /Status:/i.test(n.textContent));
    if (s) s.innerHTML = `<span class="material-symbols-outlined text-[16px]">bolt</span> ${t}`;
  }

  // ---------------- Seismic Copilot ----------------
  function wireCopilot() {
    const panel = els(".glass-panel").find((c) => /Seismic Copilot/i.test(c.textContent));
    if (!panel) return;
    const input = panel.querySelector('input[type="text"], input');
    const sendBtn = input && (input.parentElement.querySelector("button") || panel.querySelector("button"));
    const chat = panel.querySelector(".overflow-y-auto") || input.closest(".flex.flex-col")?.querySelector(".flex-1");
    if (!input || !chat) return;
    chat.innerHTML = "";
    const add = (role, html) => {
      const d = document.createElement("div");
      d.className = role === "user"
        ? "self-end max-w-[85%] bg-primary-fixed/10 border border-primary-fixed/20 px-3 py-2 rounded-lg rounded-tr-none text-on-surface"
        : "self-start max-w-[90%] bg-surface-container px-3 py-2 rounded-lg rounded-tl-none border border-outline-variant/20 text-on-surface-variant copilot-md";
      d.innerHTML = html; chat.appendChild(d); chat.scrollTop = chat.scrollHeight; return d;
    };
    add("bot", "Ask me about this prediction, the reports, datasets, domain gap, or metrics. I answer only from the project's indexed documents.");

    // quick-action chips
    const chips = document.createElement("div");
    chips.className = "flex flex-wrap gap-1 px-4 pb-2";
    const QA = ["Explain this prediction", "Explain the domain gap", "Why coherent fraction on real data?", "Summarize the validation report", "Explain to a manager"];
    QA.forEach((q) => { const c = document.createElement("button"); c.className = "text-[10px] font-code-sm px-2 py-1 rounded-full bg-surface-container-high border border-outline-variant/30 text-on-surface-variant hover:text-primary-fixed hover:border-primary-fixed/40 transition-colors"; c.textContent = q; c.addEventListener("click", () => send(q)); chips.appendChild(c); });
    const inputWrap = input.closest(".p-3, .border-t") || input.parentElement.parentElement;
    inputWrap.parentElement.insertBefore(chips, inputWrap);

    let busy = false;
    async function send(q) {
      if (busy || !q.trim()) return;
      busy = true; input.value = "";
      add("user", q.replace(/</g, "&lt;"));
      const bot = add("bot", '<span class="opacity-60">…</span>');
      let text = "", citations = [];
      const es = new EventSource(`/api/copilot/stream?query=${encodeURIComponent(q)}&job_id=${STATE.jobId || "demo"}`);
      es.onmessage = (e) => {
        const d = JSON.parse(e.data);
        if (d.error) { bot.innerHTML = "⚠️ " + d.error; es.close(); busy = false; return; }
        if (d.meta) { citations = d.meta.citations || []; bot.dataset.provider = d.meta.provider; }
        if (d.delta) { text += d.delta; bot.innerHTML = window.marked ? window.marked.parse(text) : text.replace(/</g, "&lt;"); chat.scrollTop = chat.scrollHeight; }
        if (d.done) {
          es.close(); busy = false;
          if (citations.length) {
            const uniq = [...new Set(citations.map((c) => c.source))].slice(0, 5);
            bot.innerHTML += `<div class="mt-2 pt-2 border-t border-outline-variant/20 text-[10px] text-on-surface-variant/60 font-code-sm">Sources: ${uniq.join(" · ")} <span class="opacity-50">(${bot.dataset.provider})</span></div>`;
          }
          chat.scrollTop = chat.scrollHeight;
        }
      };
      es.onerror = () => { es.close(); busy = false; if (text === "") bot.innerHTML = "⚠️ Copilot stream closed."; };
    }
    if (sendBtn) sendBtn.addEventListener("click", () => send(input.value));
    input.addEventListener("keydown", (e) => { if (e.key === "Enter") send(input.value); });
    loadScript("/static/js/vendor/marked.min.js").catch(() => {});
  }

  async function ready() {
    try { COLORS = await API.get("/api/colors"); } catch {}
    wireControls(); wireTabs(); wireCopilot();
    const container = el("#threejs-container-ANIMATION_4");
    if (container) {
      try { await loadScript("/static/js/vendor/three.min.js"); await loadScript("/static/js/vendor/OrbitControls.js"); Viewer.init(container); }
      catch (e) { toast("3D engine failed", "error"); }
      const inset = document.createElement("div");
      inset.className = "glass-panel rounded-lg absolute bottom-4 right-4 p-2 hidden xl:block";
      inset.style.cssText = "width:220px;z-index:20";
      inset.innerHTML = `<div class="font-label-caps text-label-caps text-on-surface-variant mb-1">2D SLICE</div><img id="os-slice2d" style="width:100%;border-radius:6px;background:#081009;min-height:110px"/>`;
      (container.parentElement || container).appendChild(inset);
      const chip = els(".text-primary-fixed").find((s) => /voxels/i.test(s.textContent));
      if (chip) chip.id = "os-voxelcount";
    }
    // B11: keep RUN/DEMO disabled while the model warms up.
    setRunEnabled(false); setStatus("Warming up model…");
    const ok = await window.SP.waitForDemo(90000);
    setRunEnabled(true);
    if (ok) loadResult("demo").catch(() => setStatus("Demo not ready"));
    else setStatus("Model still loading — try again shortly");
  }
  document.readyState === "loading" ? document.addEventListener("DOMContentLoaded", ready) : ready();
})();
