/* Reports page — list the project's markdown docs and render them (marked.js). */
(function () {
  const { API, el, toast } = window.SP;

  function loadScript(src) {
    return new Promise((res, rej) => { const s = document.createElement("script"); s.src = src; s.onload = res; s.onerror = rej; document.head.appendChild(s); });
  }

  async function render(id, title) {
    const view = el("#report-view");
    view.innerHTML = `<div class="text-mono-data font-mono-data text-on-surface-variant/60">Loading ${title}…</div>`;
    try {
      const r = await API.get(`/api/reports/${id}`);
      const html = window.marked ? window.marked.parse(r.markdown) : `<pre>${r.markdown.replace(/</g, "&lt;")}</pre>`;
      view.innerHTML = `<div class="flex justify-between items-center mb-4 pb-4 border-b border-white/10">
          <h2 class="text-headline-lg font-headline-lg text-on-surface">${r.title}</h2>
          <a href="/api/reports/${id}" target="_blank" class="btn-ghost rounded px-3 py-1.5 text-label-caps font-label-caps">RAW</a>
        </div><article class="md-body">${html}</article>`;
      view.scrollTop = 0;
    } catch (e) { view.innerHTML = `<div class="text-error">Failed to load: ${e.message}</div>`; }
  }

  async function ready() {
    try { await loadScript("/static/js/vendor/marked.min.js"); } catch { /* fallback to <pre> */ }
    let reports;
    try { reports = (await API.get("/api/reports")).reports; } catch (e) { toast("Reports unavailable", "error"); return; }
    const list = el("#report-list");
    list.innerHTML = "";
    let current = null;
    reports.forEach((r, i) => {
      const a = document.createElement("button");
      a.className = "flex items-center gap-3 px-3 py-2.5 rounded-lg text-left text-on-surface-variant/70 hover:bg-white/5 hover:text-white transition-colors";
      a.innerHTML = `<span class="material-symbols-outlined text-primary-fixed-dim/70 text-[18px]">${r.icon}</span>
        <span class="flex-1"><span class="text-body-md font-body-md block">${r.title}</span>
        <span class="text-mono-data font-mono-data text-on-surface-variant/40 text-[11px]">${r.category} · ${r.size_kb} KB</span></span>`;
      a.addEventListener("click", () => {
        if (current) current.classList.remove("bg-primary-fixed-dim/10", "text-primary-fixed-dim");
        a.classList.add("bg-primary-fixed-dim/10", "text-primary-fixed-dim"); current = a;
        render(r.id, r.title);
      });
      list.appendChild(a);
      if (i === 0) a.click();
    });
  }
  document.readyState === "loading" ? document.addEventListener("DOMContentLoaded", ready) : ready();
})();
