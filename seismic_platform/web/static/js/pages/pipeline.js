/* Neural Data Pipeline — complete the stage flow and link stages to real pages. */
(function () {
  const { API, el, toast } = window.SP;

  const NODE = (icon, title, body, shift, href) => `
    <div class="glass-panel w-full max-w-md rounded-xl p-panel-padding flex items-start gap-4 relative z-10 cursor-pointer hover:border-primary-fixed-dim/50 transition-all duration-300 group hover:shadow-[0_0_20px_rgba(0,219,231,0.1)] ${shift}" data-href="${href}">
      <div class="w-12 h-12 rounded-lg bg-surface-container flex items-center justify-center border border-white/10 group-hover:border-primary-fixed-dim/30 transition-colors">
        <span class="material-symbols-outlined text-on-surface-variant group-hover:text-primary-fixed-dim">${icon}</span>
      </div>
      <div>
        <h3 class="text-headline-md font-headline-md text-on-surface mb-1 group-hover:text-primary-fixed-dim transition-colors">${title}</h3>
        <p class="text-body-md font-body-md text-on-surface-variant/70">${body}</p>
      </div>
    </div>`;

  async function ready() {
    const container = el("#pipeline-container");
    if (!container) return;
    const extra = [
      NODE("biotech", "Inference", "3D U-Net sliding-window prediction (128³ patches, Gaussian blend) producing a per-voxel fault probability volume.", "translate-x-12", "/inference"),
      NODE("hub", "Post-processing", "Thresholding, morphological cleaning, and 3D connected-component analysis into coherent fault surfaces.", "-translate-x-12", "/results"),
      NODE("view_in_ar", "3D Reconstruction", "Interactive WebGL fault cloud and slice navigation for structural interpretation.", "", "/inference"),
    ];
    extra.forEach((html) => container.insertAdjacentHTML("beforeend", html));

    container.querySelectorAll("[data-href]").forEach((n) => {
      n.addEventListener("click", () => (location.href = n.getAttribute("data-href")));
    });
    // Existing static nodes -> route the first three to sensible pages.
    const map = ["/datasets", "/datasets", "/results"];
    Array.from(container.querySelectorAll(".glass-panel")).slice(0, 3).forEach((n, i) => {
      if (n.hasAttribute("data-href")) return;
      n.style.cursor = "pointer";
      n.addEventListener("click", () => (location.href = map[i] || "/inference"));
    });

    const h = await API.get("/api/health").catch(() => null);
    if (h) toast(`Pipeline online · model ${h.model_loaded ? "loaded" : "warming"}`, "info");
  }
  document.readyState === "loading" ? document.addEventListener("DOMContentLoaded", ready) : ready();
})();
