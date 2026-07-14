/* Opening experience — wire the three hero CTAs + live core-link telemetry. */
(function () {
  const { API } = window.SP;
  function ready() {
    const btns = Array.from(document.querySelectorAll("main button"));
    const go = (label, href) => {
      const b = btns.find((x) => x.textContent.trim().toLowerCase().includes(label));
      if (b) b.addEventListener("click", () => (location.href = href));
    };
    go("launch", "/mission-control");
    go("watch", "/inference");
    go("explore", "/results");

    // Make the CORE-LINK indicator reflect the real backend health.
    API.get("/api/health").then((h) => {
      const tag = Array.from(document.querySelectorAll("span")).find((s) =>
        /core-link active/i.test(s.textContent));
      if (tag) tag.textContent = h.model_loaded ? "CORE-LINK ACTIVE" : "CORE-LINK BOOTING";
      const sys = Array.from(document.querySelectorAll("span")).find((s) => /sys\.init/i.test(s.textContent));
      if (sys) sys.textContent = h.model_loaded ? "SYS.INIT.OK" : "SYS.INIT.WARMUP";
    }).catch(() => {});
  }
  document.readyState === "loading" ? document.addEventListener("DOMContentLoaded", ready) : ready();
})();
