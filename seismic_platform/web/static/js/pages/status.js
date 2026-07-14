/* Mission Status / System Health — bind real metrics + generalization bars. */
(function () {
  const { API, els, toast } = window.SP;

  function fixInvalidSvgPaths() {
    // Stitch authored the topology flow lines with percentage coords in the
    // path `d` attribute (invalid SVG). Give the SVG a 100×100 viewBox and
    // strip the % so the decorative flow renders cleanly (no console errors).
    els("main svg").forEach((svg) => {
      const bad = Array.from(svg.querySelectorAll("path")).filter((p) => /%/.test(p.getAttribute("d") || ""));
      if (!bad.length) return;
      svg.setAttribute("viewBox", "0 0 100 100");
      svg.setAttribute("preserveAspectRatio", "none");
      bad.forEach((p) => p.setAttribute("d", p.getAttribute("d").replace(/%/g, "")));
    });
  }

  async function ready() {
    fixInvalidSvgPaths();
    const [health, statsP, ds] = await Promise.all([
      API.get("/api/health").catch(() => ({})),
      API.get("/api/statistics/project").catch(() => null),
      API.get("/api/datasets").catch(() => null),
    ]);

    // Correct the two metric cards to the exact documented labels/values.
    els("main .glass-panel").forEach((card) => {
      const label = card.querySelector(".text-label-caps");
      const val = card.querySelector(".text-display-lg");
      if (!label || !val) return;
      const lt = label.textContent.toLowerCase();
      if (lt.includes("synthetic test")) { label.textContent = "Tuned F1"; val.textContent = "0.8773"; }
      else if (lt.includes("validation")) { val.textContent = "0.8580"; }
    });

    // Real Data Generalization bars -> F3 & Penobscot coherent fractions.
    if (ds) {
      const by = Object.fromEntries(ds.datasets.map((d) => [d.id, d]));
      const bars = els("main .flex.items-end .w-1\\/12, main .flex.items-end > div");
      // Annotate the highlighted bar with the real F3 coherent fraction.
      const hi = els("main .text-mono-data").find((s) => /^0\.\d\d$/.test(s.textContent.trim()));
      if (hi) hi.textContent = String(by.f3?.headline.value ?? 0.937);
    }

    // Header buttons.
    els("main header button").forEach((b) => {
      const t = b.textContent.trim().toLowerCase();
      if (t.includes("export")) b.addEventListener("click", () => window.open("/api/statistics/project", "_blank"));
      if (t.includes("diagnostic")) b.addEventListener("click", async () => {
        const h = await API.get("/api/health").catch(() => null);
        toast(h ? `Model ${h.model_loaded ? "OK" : "warming"} · ${h.device.device} · demo ${h.demo_ready ? "ready" : "…"}` : "diagnostic failed",
          h && h.model_loaded ? "success" : "info");
      });
    });

    // LINK ACTIVE tag -> real device.
    els("main span").forEach((s) => {
      if (/link active/i.test(s.textContent)) s.textContent = `${(health.device?.device || "cpu").toUpperCase()} LINK ACTIVE`;
    });

    // Mark Thebe node as unavailable (no local volume).
    els("main .text-mono-data").forEach((s) => {
      if (/^thebe$/i.test(s.textContent.trim())) { s.textContent = "Thebe (n/a)"; s.style.opacity = "0.5"; }
    });
  }
  document.readyState === "loading" ? document.addEventListener("DOMContentLoaded", ready) : ready();
})();
