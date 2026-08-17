/* Geological Report Viewer — list real project reports, render markdown, and
   generate Executive / Technical documents in md / html / pdf / pptx. */
(function () {
  const { API, el, els, toast } = window.SP;

  function loadScript(src) { return new Promise((r) => { const s = document.createElement("script"); s.src = src; s.onload = r; s.onerror = r; document.head.appendChild(s); }); }

  function ensureStyles() {
    if (!document.querySelector('link[href="/static/css/theme-os.css"]')) {
      const l = document.createElement("link"); l.rel = "stylesheet"; l.href = "/static/css/theme-os.css"; document.head.appendChild(l);
    }
  }

  async function render(id, title) {
    const article = el("section article");
    if (!article) return;
    article.innerHTML = `<div class="text-on-surface-variant font-code-sm">Loading ${title}…</div>`;
    try {
      const r = await API.get(`/api/reports/${id}`);
      const html = window.marked ? window.marked.parse(r.markdown) : `<pre>${r.markdown.replace(/</g, "&lt;")}</pre>`;
      article.innerHTML = `<header class="border-b border-outline-variant/30 pb-6 mb-6">
          <span class="px-3 py-1 rounded-full bg-primary/10 border border-primary/30 text-xs text-primary-fixed font-bold uppercase font-label-caps">Project Report</span>
          <h1 class="font-headline-lg text-3xl text-on-surface font-bold mt-4">${r.title}</h1>
        </header><div class="md-body">${html}</div>`;
      article.scrollTop = 0;
    } catch (e) { article.innerHTML = `<div class="text-error">Failed: ${e.message}</div>`; }
  }

  function genRow(doc) {
    const fmts = [["md", "Markdown"], ["html", "HTML"], ["pdf", "PDF"], ["pptx", "PPTX"]];
    return `<div class="flex flex-col gap-1">
      <div class="font-label-caps text-label-caps text-on-surface-variant">${doc === "executive" ? "Executive Summary" : "Technical Report"}</div>
      <div class="flex flex-wrap gap-1">${fmts.map(([f, l]) =>
        `<a href="/api/generate/${doc}/${f}?job_id=demo" target="_blank" class="text-[11px] font-code-sm px-2 py-1 rounded bg-surface-container-high border border-outline-variant/30 text-on-surface hover:text-primary-fixed hover:border-primary-fixed/40 transition-colors">${l}</a>`).join("")}</div>
    </div>`;
  }

  async function ready() {
    ensureStyles();
    await loadScript("/static/js/vendor/marked.min.js");
    let reports;
    try { reports = (await API.get("/api/reports")).reports; } catch (e) { toast("Reports unavailable", "error"); return; }

    const listWrap = el("aside .overflow-y-auto");
    if (listWrap) {
      listWrap.innerHTML = "";
      // Generate panel
      const gen = document.createElement("div");
      gen.className = "glass-panel rounded-xl p-3 mb-3 flex flex-col gap-3 border border-primary-fixed/20";
      gen.innerHTML = `<div class="font-headline-md text-sm font-semibold text-primary-fixed flex items-center gap-2"><span class="material-symbols-outlined text-[18px]">auto_awesome</span> Generate</div>${genRow("executive")}${genRow("technical")}`;
      listWrap.appendChild(gen);

      let active = null;
      reports.forEach((rp, i) => {
        const btn = document.createElement("button");
        btn.className = "w-full text-left p-4 rounded-xl bg-surface border border-outline-variant/10 hover:border-outline-variant/30 hover:bg-surface-container transition-all flex flex-col gap-2 group";
        btn.innerHTML = `<div class="flex justify-between items-start w-full"><span class="font-label-caps text-label-caps text-on-surface-variant">${rp.category}</span><span class="text-[10px] text-on-surface-variant/70 font-code-sm">${rp.size_kb} KB</span></div>
          <h3 class="font-body-md font-medium text-on-surface line-clamp-2">${rp.title}</h3>`;
        btn.addEventListener("click", () => {
          if (active) { active.classList.remove("bg-surface-container-high", "border-primary-fixed/30"); active.classList.add("bg-surface"); }
          btn.classList.add("bg-surface-container-high", "border-primary-fixed/30"); btn.classList.remove("bg-surface"); active = btn;
          render(rp.id, rp.title);
        });
        btn.dataset.title = (rp.title + " " + rp.category).toLowerCase();
        listWrap.appendChild(btn);
        if (i === 0) btn.click();
      });
    }

    // B5: reports sidebar search filters the list client-side.
    const search = el('aside input[type="text"], input[placeholder*="Search reports"]');
    if (search) search.addEventListener("input", () => {
      const q = search.value.trim().toLowerCase();
      listWrap.querySelectorAll("button").forEach((b) => {
        b.style.display = !q || (b.dataset.title || "").includes(q) ? "" : "none";
      });
    });

    // action bar: Export -> technical PDF
    els("button[title]").forEach((b) => {
      const t = b.getAttribute("title");
      if (/export/i.test(t)) b.addEventListener("click", () => window.open("/api/generate/technical/pdf?job_id=demo", "_blank"));
      if (/share/i.test(t)) b.addEventListener("click", () => { navigator.clipboard?.writeText(location.href); toast("Link copied", "success"); });
      if (/annotate/i.test(t)) b.addEventListener("click", () => toast("Annotation is a planned feature", "info"));
    });
  }
  document.readyState === "loading" ? document.addEventListener("DOMContentLoaded", ready) : ready();
})();
