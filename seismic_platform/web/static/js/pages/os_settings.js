/* Settings — LLM provider/key, RAG index, color legend, system info. */
(function () {
  const { API, el, toast } = window.SP;
  let selected = "offline";
  const DEFAULT_MODELS = { openai: "gpt-4o-mini", anthropic: "claude-sonnet-4-6", gemini: "gemini-1.5-flash", offline: "template" };
  const LABELS = { offline: "Offline", openai: "OpenAI", anthropic: "Claude", gemini: "Gemini" };

  function renderProviders(active) {
    const grid = el("#provider-grid");
    grid.innerHTML = "";
    ["offline", "openai", "anthropic", "gemini"].forEach((p) => {
      const b = document.createElement("button");
      const on = p === active;
      b.className = "rounded-lg px-3 py-3 text-sm font-semibold border transition-colors " +
        (on ? "bg-primary-container/20 text-primary-fixed border-primary-fixed/40" : "bg-surface-container-high border-outline-variant/30 text-on-surface hover:border-primary-fixed/30");
      b.textContent = LABELS[p];
      b.addEventListener("click", () => { selected = p; renderProviders(p); if (!el("#model-input").value || el("#model-input").dataset.auto) { el("#model-input").value = DEFAULT_MODELS[p]; el("#model-input").dataset.auto = "1"; } });
      grid.appendChild(b);
    });
  }

  async function refresh() {
    const s = await API.get("/api/settings");
    selected = s.llm.provider;
    renderProviders(selected);
    const mi = el("#model-input"); mi.value = s.llm.model || DEFAULT_MODELS[selected]; mi.dataset.auto = "1";
    el("#key-state").textContent = s.llm.has_key ? "· key set ✓" : (selected === "offline" ? "· no key needed" : "· no key");
    ragStatus(s.rag);
    // color legend
    const legend = el("#color-legend");
    const names = { gt: "Ground Truth", pred: "Prediction", overlap: "Correct Overlap (TP)", prob_high: "Probability (high)", prob_low: "Probability (low)" };
    legend.innerHTML = Object.entries(names).map(([k, label]) =>
      `<div class="flex items-center gap-2"><span style="width:16px;height:16px;border-radius:4px;background:${s.colors[k]};display:inline-block;border:1px solid rgba(255,255,255,.2)"></span><span class="text-code-sm text-on-surface-variant">${label}</span></div>`).join("");
    // system
    const sys = s.system;
    el("#system-info").innerHTML = [
      ["Device", (sys.device || "cpu").toUpperCase()], ["Model", sys.model || "3D U-Net"],
      ["Epoch", sys.epoch || 207], ["Params", (sys.params_million || 6.47) + "M"],
      ["Torch", sys.torch_version || "—"], ["CUDA", sys.cuda_available ? "yes" : "no"],
    ].map(([k, v]) => `<div class="bg-surface-container/50 border border-outline-variant/30 rounded p-2"><div class="text-on-surface-variant/60 uppercase text-[10px]">${k}</div><div class="text-on-surface">${v}</div></div>`).join("");
  }

  function ragStatus(r) {
    el("#rag-status").innerHTML = r.building ? "⏳ Building index…"
      : r.built ? `✅ Indexed <span class="text-primary-fixed">${r.chunks}</span> chunks from <span class="text-primary-fixed">${r.documents}</span> documents.`
        : "Not built yet.";
  }

  async function ready() {
    try { await refresh(); } catch (e) { toast("Settings unavailable", "error"); return; }
    el("#save-btn").addEventListener("click", async () => {
      el("#save-status").textContent = "Saving…";
      try {
        await API.postForm("/api/settings", { provider: selected, model: el("#model-input").value, key: el("#key-input").value });
        el("#key-input").value = ""; el("#save-status").textContent = "Saved ✓";
        toast("Copilot settings saved", "success"); await refresh();
      } catch (e) { el("#save-status").textContent = "Error"; toast(e.message, "error"); }
    });
    el("#test-btn").addEventListener("click", async () => {
      el("#save-status").textContent = "Testing…";
      try {
        const r = await API.postForm("/api/settings/test", { provider: selected, model: el("#model-input").value, key: el("#key-input").value });
        el("#save-status").textContent = r.message; toast(r.ok ? "Provider OK" : "Test failed", r.ok ? "success" : "error");
      } catch (e) { el("#save-status").textContent = e.message; }
    });
    el("#reindex-btn").addEventListener("click", async () => {
      el("#rag-status").innerHTML = "⏳ Rebuilding…";
      try { ragStatus(await API.postForm("/api/rag/reindex", {})); toast("Knowledge index rebuilt", "success"); }
      catch (e) { toast(e.message, "error"); }
    });
  }
  document.readyState === "loading" ? document.addEventListener("DOMContentLoaded", ready) : ready();
})();
