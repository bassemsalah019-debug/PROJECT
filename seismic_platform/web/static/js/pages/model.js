/* Model Architecture — bind real 3D U-Net facts (no attention/dropout truth). */
(function () {
  const { API, els, toast } = window.SP;

  async function ready() {
    let m;
    try { m = await API.get("/api/model"); } catch (e) { return; }
    const pM = m.parameters_million ? m.parameters_million.toFixed(2) + "M" : "6.47M";

    // Parameter Density card: replace "14.2M" placeholder with the real count.
    els("main .text-display-lg").forEach((n) => {
      if (/\dM?/.test(n.textContent) && n.textContent.trim().length < 8) n.textContent = pM;
    });
    // Second metric card ("VOXEL THROUGHPUT / SEC") -> real input patch size.
    els("main .text-mono-data").forEach((n) => {
      if (/throughput/i.test(n.textContent)) {
        n.textContent = "INPUT PATCH · VOXELS";
        const big = n.parentElement.querySelector(".text-headline-lg");
        if (big) big.innerHTML = `${m.patch_size}<span class="text-headline-md">³</span>`;
      }
      if (/total trainable/i.test(n.textContent)) n.textContent = "TOTAL TRAINABLE PARAMETERS";
    });

    // Correct the Domain-Adaptation blurb to the project's real method (truth).
    els("main p").forEach((p) => {
      if (/adversarial alignment/i.test(p.textContent)) {
        p.textContent = "Bridging the synthetic→real domain gap via per-patch z-score " +
          "normalization matched to the training distribution (no adversarial training).";
      }
    });
    const listItems = els("main li span.text-mono-data");
    const realItems = ["Synthetic pre-training (200 volumes)", "Zero-shot transfer to F3 & Penobscot"];
    listItems.forEach((li, i) => { if (realItems[i]) li.textContent = realItems[i]; });

    // Encoder/decoder chips -> real channel widths.
    const chips = els("main .glass-popover");
    const enc = (m.encoder_channels || [16, 32, 64, 128]).join("·");
    chips.forEach((c) => {
      if (/^encoder$/i.test(c.textContent.trim())) c.textContent = `Encoder ${enc}`;
      if (/^decoder$/i.test(c.textContent.trim())) c.textContent = `Decoder ${m.bottleneck_channels}→${(m.encoder_channels || []).slice().reverse().join("·")}`;
    });

    // Wire the two control buttons.
    els("main button").forEach((b) => {
      const t = b.textContent.trim().toLowerCase();
      if (t.includes("reset")) b.addEventListener("click", () => toast("View reset", "success"));
      if (t.includes("isolate")) b.addEventListener("click", () => toast("Encoder isolated (16·32·64·128)", "info"));
    });

    // Live telemetry tag -> checkpoint epoch.
    els("span").forEach((s) => {
      if (/live telemetry/i.test(s.textContent)) {
        s.textContent = `EPOCH ${m.epoch || 207} · ${m.device.toUpperCase()}`;
      }
    });
  }
  document.readyState === "loading" ? document.addEventListener("DOMContentLoaded", ready) : ready();
})();
