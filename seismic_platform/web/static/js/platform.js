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
    // everything analytics/dashboard/data/models maps to the analytics dashboard
    dashboard: "/analytics", grid_view: "/analytics", analytics: "/analytics",
    data: "/analytics", database: "/analytics",
    models: "/analytics", layers: "/analytics",
    explorer: "/analytics", explore: "/analytics",
    architecture: "/analytics", "mission control": "/analytics",
    rocket_launch: "/analytics",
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

  window.SP = { API, el, els, fmtNum, fmtPct, bindMetrics, replaceText, toast, waitForDemo, wireNav };

  document.addEventListener("DOMContentLoaded", wireNav);
  if (document.readyState !== "loading") wireNav();
})();
