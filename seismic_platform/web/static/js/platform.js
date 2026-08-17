/* SeismicDetect AI — shared client runtime.
 * Rewires the approved Stitch navigation, provides the API client, and small
 * DOM helpers used by the per-page wiring scripts. Never alters page visuals —
 * only sets hrefs, fills placeholder values, and adds behaviour.
 */
(function () {
  "use strict";

  // ---- API client ---------------------------------------------------------
  const API = {
    async get(path) {
      const r = await fetch(path, { headers: { Accept: "application/json" } });
      if (!r.ok) throw new Error((await safeErr(r)) || r.statusText);
      return r.json();
    },
    async postForm(path, obj) {
      const fd = new FormData();
      Object.entries(obj || {}).forEach(([k, v]) => fd.append(k, v));
      const r = await fetch(path, { method: "POST", body: fd });
      if (!r.ok) throw new Error((await safeErr(r)) || r.statusText);
      return r.json();
    },
    upload(file, onProgress) {
      return new Promise((resolve, reject) => {
        const fd = new FormData();
        fd.append("file", file);
        const xhr = new XMLHttpRequest();
        xhr.open("POST", "/api/upload");
        xhr.upload.onprogress = (e) => {
          if (onProgress && e.lengthComputable) onProgress(e.loaded / e.total);
        };
        xhr.onload = () => {
          try {
            const j = JSON.parse(xhr.responseText);
            xhr.status >= 200 && xhr.status < 300 ? resolve(j) : reject(new Error(j.detail || xhr.statusText));
          } catch (e) { reject(e); }
        };
        xhr.onerror = () => reject(new Error("Network error during upload"));
        xhr.send(fd);
      });
    },
  };
  async function safeErr(r) { try { return (await r.json()).detail; } catch { return null; } }

  // ---- Navigation rewiring ------------------------------------------------
  // Seismic Intelligence OS navigation (labels + Material icon names).
  const ROUTES = {
    // primary screens
    inference: "/", precision_manufacturing: "/",
    prospecting: "/prospect", prospect: "/prospect", insights: "/prospect",
    reports: "/reports", description: "/reports",
    settings: "/settings",
    // dashboard / data / models now have real, distinct pages
    dashboard: "/dashboard", grid_view: "/dashboard", "mission control": "/dashboard",
    data: "/data", database: "/data", explorer: "/data", explore: "/data",
    models: "/models", layers: "/models", architecture: "/models",
    analytics: "/analytics", rocket_launch: "/dashboard",
  };

  function linkKey(a) {
    const label = a.querySelector(".text-label-caps, .font-label-caps");
    if (label && label.textContent.trim()) return label.textContent.trim().toLowerCase();
    const icon = a.querySelector(".material-symbols-outlined");
    if (icon && icon.textContent.trim()) return icon.textContent.trim().toLowerCase();
    return a.textContent.trim().toLowerCase();
  }

  function wireNav() {
    const here = location.pathname;
    // Sidebars appear as <nav> on some Stitch pages and <aside> on others.
    document.querySelectorAll("nav a, aside a").forEach((a) => {
      const key = linkKey(a);
      const route = ROUTES[key];
      if (!route) return;
      a.setAttribute("href", route);
      if (route === here) a.classList.add("nav-active-runtime");
    });
    // Brand/logo returns to landing (OS brand lives in <header>, not <nav>).
    document.querySelectorAll("header .text-headline-md, nav .text-headline-md, nav .text-headline-lg, header h1").forEach((el) => {
      if (/aether|seismic|strata/i.test(el.textContent)) {
        el.style.cursor = "pointer";
        el.addEventListener("click", () => (location.href = "/"));
      }
    });
    // Footer phase links -> sensible defaults.
    document.querySelectorAll("footer a").forEach((a) => {
      const t = a.textContent.trim().toLowerCase();
      if (t.includes("next")) a.setAttribute("href", nextPhase());
      else if (t.includes("previous")) a.setAttribute("href", prevPhase());
      else if (t.includes("cinema")) a.addEventListener("click", (e) => { e.preventDefault(); toggleFullscreen(); });
    });
  }

  const ORDER = ["/", "/mission-control", "/datasets", "/pipeline", "/model",
    "/inference", "/results", "/domain", "/reports", "/status"];
  function nextPhase() { const i = ORDER.indexOf(location.pathname); return ORDER[(i + 1) % ORDER.length] || "/"; }
  function prevPhase() { const i = ORDER.indexOf(location.pathname); return ORDER[(i - 1 + ORDER.length) % ORDER.length] || "/"; }
  function toggleFullscreen() {
    if (!document.fullscreenElement) document.documentElement.requestFullscreen?.();
    else document.exitFullscreen?.();
  }

  // ---- DOM helpers --------------------------------------------------------
  const el = (sel, root = document) => root.querySelector(sel);
  const els = (sel, root = document) => Array.from(root.querySelectorAll(sel));

  function fmtNum(n, d = 0) {
    if (n === null || n === undefined || Number.isNaN(n)) return "—";
    return Number(n).toLocaleString(undefined, { maximumFractionDigits: d, minimumFractionDigits: d });
  }
  const fmtPct = (x, d = 1) => (x === null || x === undefined ? "—" : (x * 100).toFixed(d) + "%");

  /* Replace metric-card values in place. `map` keys are lowercased label
     substrings; values are the real replacement strings. Cards are detected by
     a label span (.text-label-caps) + a value span (.font-mono-data / display). */
  function bindMetrics(map) {
    const wanted = Object.entries(map).map(([k, v]) => [k.toLowerCase(), v]);
    els(".glass-panel, .glass-popover").forEach((card) => {
      const label = card.querySelector(".text-label-caps, .font-label-caps");
      if (!label) return;
      const lt = label.textContent.trim().toLowerCase();
      const hit = wanted.find(([k]) => lt.includes(k));
      if (!hit) return;
      const val = card.querySelector(".text-display-lg, .text-headline-lg, .font-mono-data:not(.text-label-caps)");
      if (val) val.textContent = hit[1];
    });
  }

  // Replace any element whose exact text matches a placeholder (fallback tool).
  function replaceText(pairs) {
    const map = new Map(Object.entries(pairs));
    els("body *").forEach((node) => {
      if (node.children.length) return;
      const t = node.textContent.trim();
      if (map.has(t)) node.textContent = map.get(t);
    });
  }

  function toast(msg, type = "info") {
    let host = el("#sp-toast");
    if (!host) {
      host = document.createElement("div");
      host.id = "sp-toast";
      host.style.cssText = "position:fixed;bottom:88px;left:50%;transform:translateX(-50%);z-index:9999;display:flex;flex-direction:column;gap:8px;align-items:center;pointer-events:none";
      document.body.appendChild(host);
    }
    const color = type === "error" ? "#ffb4ab" : type === "success" ? "#00dbe7" : "#b9cacb";
    const t = document.createElement("div");
    t.textContent = msg;
    t.style.cssText = `background:rgba(20,20,20,.92);backdrop-filter:blur(20px);border:1px solid ${color}55;color:${color};padding:10px 18px;border-radius:8px;font:600 12px/1 Geist,monospace;letter-spacing:.08em;text-transform:uppercase;box-shadow:0 0 20px ${color}22`;
    host.appendChild(t);
    setTimeout(() => { t.style.transition = "opacity .4s"; t.style.opacity = "0"; setTimeout(() => t.remove(), 400); }, 3200);
  }

  async function waitForDemo(timeoutMs = 60000) {
    const t0 = Date.now();
    while (Date.now() - t0 < timeoutMs) {
      try { const h = await API.get("/api/health"); if (h.demo_ready) return true; } catch {}
      await new Promise((r) => setTimeout(r, 1000));
    }
    return false;
  }

  // ---- Active job (shared across pages via localStorage) ------------------
  // Full-page navigation drops in-memory state, so the "current volume" the
  // user just predicted is persisted here. Prospect / Analytics read it instead
  // of the hardcoded demo, so they follow the uploaded volume. Falls back to the
  // always-present demo result.
  const JOB_KEY = "sp:activejob";
  function getJob() { try { return localStorage.getItem(JOB_KEY) || "demo"; } catch { return "demo"; } }
  function setJob(id) { try { if (id) localStorage.setItem(JOB_KEY, String(id)); } catch {} }

  /* Mount a volume selector as the first child of `host`. Options are the
     completed jobs from /api/jobs plus the synthetic demo. Changing it persists
     the active job and reloads so every panel rebinds to that volume. */
  async function jobSelector(host) {
    if (!host || el("#sp-jobsel")) return;
    const cur = getJob();
    let jobs = [];
    try { jobs = (await API.get("/api/jobs")).jobs || []; } catch {}
    const done = jobs.filter((j) => j.status === "done" && j.id !== "demo");
    const opts = [{ id: "demo", label: "Demo · synthetic 128³" }]
      .concat(done.map((j) => ({ id: j.id, label: `${j.filename || "volume"} · ${String(j.id).slice(0, 6)}` })));
    if (!opts.some((o) => o.id === cur)) opts.push({ id: cur, label: `Active · ${String(cur).slice(0, 6)}` });

    const wrap = document.createElement("div");
    wrap.id = "sp-jobsel";
    wrap.className = "flex items-center gap-2 mb-3";
    wrap.innerHTML = `<span class="material-symbols-outlined text-[16px] text-on-surface-variant">database</span>
      <span class="font-label-caps text-[10px] tracking-widest text-on-surface-variant">ACTIVE VOLUME</span>`;
    const sel = document.createElement("select");
    sel.className = "font-code-sm text-code-sm rounded px-2 py-1 border";
    sel.style.cssText = "background:#0e1a12;color:#e6f0e8;border-color:#2b3b2f;outline:none;min-width:220px;cursor:pointer";
    sel.innerHTML = opts.map((o) => `<option value="${o.id}">${o.label}</option>`).join("");
    sel.value = cur;
    sel.addEventListener("change", () => { setJob(sel.value); location.reload(); });
    wrap.appendChild(sel);
    host.insertBefore(wrap, host.firstChild);
  }

  // ---- Header icons, health dot, rail collapse (applies to every page) ----
  function wireExtras() {
    // Top-bar icon buttons: settings gear -> /settings, bell -> toast.
    document.querySelectorAll("header button, nav button").forEach((b) => {
      const icon = b.querySelector(".material-symbols-outlined");
      if (!icon) return;
      const name = icon.textContent.trim();
      if (name === "settings" && !b.dataset.spWired) { b.dataset.spWired = "1"; b.addEventListener("click", () => (location.href = "/settings")); }
      if (name === "notifications" && !b.dataset.spWired) { b.dataset.spWired = "1"; b.addEventListener("click", () => toast("No new notifications", "info")); }
    });
    // Top-bar search: Enter -> Data explorer prefiltered.
    document.querySelectorAll('header input[type="text"], input[placeholder*="Search"]').forEach((inp) => {
      if (inp.dataset.spWired || inp.closest("aside")) return;
      inp.dataset.spWired = "1";
      inp.addEventListener("keydown", (e) => { if (e.key === "Enter" && inp.value.trim()) location.href = "/data?q=" + encodeURIComponent(inp.value.trim()); });
    });
    // Rail "Collapse" control -> icon-only rail.
    els("aside a, aside button").forEach((a) => {
      const lab = a.querySelector(".font-label-caps");
      if (lab && /collapse/i.test(lab.textContent) && !a.dataset.spWired) {
        a.dataset.spWired = "1";
        a.addEventListener("click", (e) => { e.preventDefault(); document.querySelector("aside")?.classList.toggle("sp-rail-collapsed"); });
      }
    });
    if (!document.getElementById("sp-rail-css")) {
      const s = document.createElement("style"); s.id = "sp-rail-css";
      s.textContent = "aside.sp-rail-collapsed .font-label-caps{display:none}aside.sp-rail-collapsed{width:64px}";
      document.head.appendChild(s);
    }
    // Live health dot (#sp-health present on the custom shells).
    const h = el("#sp-health");
    if (h) API.get("/api/health").then((d) => {
      const ok = d.model_loaded, warm = ok && d.demo_ready;
      h.innerHTML = `<span class="w-2 h-2 rounded-full ${warm ? "bg-primary-fixed" : "bg-tertiary-fixed-dim"}" style="box-shadow:0 0 8px currentColor"></span> ${warm ? "online" : ok ? "warming" : "loading"} · ${(d.device && d.device.device || "cpu").toUpperCase()}`;
    }).catch(() => { h.innerHTML = `<span class="w-2 h-2 rounded-full bg-secondary"></span> offline`; });
  }

  window.SP = { API, el, els, fmtNum, fmtPct, bindMetrics, replaceText, toast, waitForDemo, wireNav, getJob, setJob, jobSelector };

  function init() { wireNav(); wireExtras(); }
  document.addEventListener("DOMContentLoaded", init);
  if (document.readyState !== "loading") init();
})();
