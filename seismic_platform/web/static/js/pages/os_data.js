/* Data (Dataset Explorer) — real datasets + upload history from existing APIs. */
(function () {
  const { API, el, toast } = window.SP;

  function card(d) {
    const fig = d.figure ? `<img src="${d.figure}" alt="${d.name}" style="width:100%;height:150px;object-fit:cover;border-radius:8px;background:#081009"/>` :
      `<div style="height:150px" class="rounded-lg bg-surface-container-lowest flex items-center justify-center text-on-surface-variant/40"><span class="material-symbols-outlined text-4xl">landscape</span></div>`;
    return `<div class="glass-panel rounded-xl p-container-padding flex flex-col gap-3">
      <div class="flex justify-between items-start"><h2 class="font-headline-md text-[18px] text-on-surface font-semibold">${d.name}</h2>
      <span class="text-[10px] font-label-caps px-2 py-0.5 rounded-full bg-primary/10 border border-primary/20 text-primary-fixed">${d.role}</span></div>
      ${fig}
      <div class="grid grid-cols-2 gap-3 font-code-sm text-code-sm mt-1">
        <div><div class="text-on-surface-variant/50 text-[10px] uppercase">Shape</div><div class="text-on-surface">${(d.shape || []).join(" × ") || "—"}</div></div>
        <div><div class="text-on-surface-variant/50 text-[10px] uppercase">${d.headline.label}</div><div class="text-primary-fixed">${d.headline.value}</div></div>
      </div>
      <p class="text-xs text-on-surface-variant/70">${d.note || ""}</p>
      ${d.id === "synthetic" ? '<a href="/" class="text-code-sm text-primary-fixed hover:underline">Run inference →</a>' : (d.figure ? `<a href="${d.figure}" target="_blank" class="text-code-sm text-primary-fixed hover:underline">View figure →</a>` : "")}
    </div>`;
  }

  function thebeCard() {
    return `<div class="glass-panel rounded-xl p-container-padding flex flex-col gap-3 opacity-70">
      <div class="flex justify-between items-start"><h2 class="font-headline-md text-[18px] text-on-surface font-semibold">Thebe (Australia)</h2>
      <span class="text-[10px] font-label-caps px-2 py-0.5 rounded-full bg-surface-container-highest border border-outline-variant/30 text-on-surface-variant">Referenced</span></div>
      <div style="height:150px" class="rounded-lg bg-surface-container-lowest flex items-center justify-center text-on-surface-variant/40"><span class="material-symbols-outlined text-4xl">help</span></div>
      <div class="grid grid-cols-2 gap-3 font-code-sm text-code-sm mt-1">
        <div><div class="text-on-surface-variant/50 text-[10px] uppercase">Status</div><div class="text-on-surface">No local evaluation</div></div>
        <div><div class="text-on-surface-variant/50 text-[10px] uppercase">Availability</div><div class="text-on-surface">—</div></div>
      </div>
      <p class="text-xs text-on-surface-variant/70">Referenced in the design but not evaluated in this build. Drop Thebe documents into the <code>knowledge/</code> folder and rebuild the index to make them Copilot-answerable.</p>
    </div>`;
  }

  async function ready() {
    const [ds, jobs] = await Promise.all([
      API.get("/api/datasets").catch(() => ({ datasets: [] })),
      API.get("/api/jobs").catch(() => ({ jobs: [] })),
    ]);
    el("#data-cards").innerHTML = (ds.datasets || []).map(card).join("") + thebeCard();

    const rows = (jobs.jobs || []).map((j) => {
      const col = j.status === "done" ? "text-primary-fixed" : j.status === "error" ? "text-secondary" : "text-tertiary-fixed-dim";
      const when = j.created_at ? new Date(j.created_at * 1000).toLocaleString() : "";
      return `<div class="flex justify-between items-center bg-surface-container/40 border border-outline-variant/20 rounded p-2.5">
        <span class="text-on-surface truncate max-w-[50%]"><span class="material-symbols-outlined text-primary-fixed/70 text-[15px] align-middle">description</span> ${j.filename || j.id}</span>
        <span class="text-on-surface-variant/60">${when}</span>
        <span class="${col} uppercase">${j.status}</span></div>`;
    });
    el("#data-uploads").innerHTML = rows.join("") ||
      `<div class="text-on-surface-variant p-3">No uploads yet — <a href="/" class="text-primary-fixed">ingest a volume</a> (SEG-Y / NPY / NPZ).</div>`;

    // top-bar / prefilter support (B5): highlight if ?q= present
    const q = new URLSearchParams(location.search).get("q");
    if (q) toast(`Filtered by "${q}"`, "info");
  }
  document.readyState === "loading" ? document.addEventListener("DOMContentLoaded", ready) : ready();
})();
