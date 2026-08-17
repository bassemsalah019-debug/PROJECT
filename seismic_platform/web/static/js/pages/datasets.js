/* Dataset Explorer — bind real F3 / Penobscot / Synthetic data to the cards. */
(function () {
  const { API, els, toast } = window.SP;

  function cardByTitle(re) {
    return els("main .glass-panel").find((c) => {
      const h = c.querySelector("h2");
      return h && re.test(h.textContent);
    });
  }

  function setStat(card, idx, label, value) {
    const cells = Array.from(card.querySelectorAll(".grid.grid-cols-2 > div"));
    const cell = cells[idx];
    if (!cell) return;
    const l = cell.querySelector(".text-label-caps");
    const v = cell.querySelector(".text-mono-data");
    if (l) l.textContent = label;
    if (v) v.textContent = value;
  }

  function bindCard(card, d) {
    if (!card) return;
    if (d.figure) {
      const img = card.querySelector("img");
      if (img) { img.src = d.figure; img.classList.remove("mix-blend-screen"); img.style.opacity = "1"; }
    }
    setStat(card, 0, "ROLE", d.role.toUpperCase());
    setStat(card, 1, "SHAPE", (d.shape || []).join(" × "));
    setStat(card, 2, d.headline.label.toUpperCase(), String(d.headline.value));
    const btn = card.querySelector("button");
    if (btn) btn.addEventListener("click", () => {
      if (d.id === "synthetic") location.href = "/inference";
      else if (d.figure) window.open(d.figure, "_blank");
    });
    // Rich tooltip with the honest note.
    card.title = d.note || "";
  }

  async function ready() {
    let data;
    try { data = (await API.get("/api/datasets")).datasets; } catch (e) { toast("Datasets unavailable", "error"); return; }
    const by = Object.fromEntries(data.map((d) => [d.id, d]));
    bindCard(cardByTitle(/synthetic/i), by.synthetic);
    bindCard(cardByTitle(/f3/i), by.f3);
    bindCard(cardByTitle(/penobscot/i), by.penobscot);

    // Thebe: no local volume in this build — mark honestly rather than fake it.
    const thebe = cardByTitle(/thebe/i);
    if (thebe) {
      setStat(thebe, 0, "ROLE", "REFERENCED");
      setStat(thebe, 1, "STATUS", "NO LOCAL VOLUME");
      setStat(thebe, 2, "AVAILABILITY", "—");
      thebe.style.opacity = "0.55";
      const b = thebe.querySelector("button");
      if (b) { b.textContent = "UNAVAILABLE"; b.disabled = true; b.style.cursor = "not-allowed"; }
    }

    // Header buttons.
    els("main header button").forEach((b) => {
      const t = b.textContent.trim().toLowerCase();
      if (t.includes("ingestion")) b.addEventListener("click", () => (location.href = "/inference"));
      if (t.includes("filter")) b.addEventListener("click", () => toast("F3 · Penobscot · Synthetic loaded", "info"));
    });
  }
  document.readyState === "loading" ? document.addEventListener("DOMContentLoaded", ready) : ready();
})();
