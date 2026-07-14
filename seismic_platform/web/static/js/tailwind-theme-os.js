/* Shared Tailwind (Play CDN) config for the OS custom pages (Settings).
 * Mirrors the Aether Seismic OS design tokens (green primary #00e676). */
window.tailwind = window.tailwind || {};
tailwind.config = {
  darkMode: "class",
  theme: {
    extend: {
      colors: {
        "on-primary": "#003918", "on-secondary-container": "#ffd2cc",
        "surface-container-highest": "#2e372e", "surface-container-low": "#151e16",
        "primary-fixed": "#62ff96", "on-error-container": "#ffdad6", "on-background": "#dbe5d9",
        "secondary-container": "#c5020b", "surface-tint": "#00e475", error: "#ffb4ab",
        "inverse-primary": "#006d35", "surface-bright": "#323c33",
        "on-secondary-fixed-variant": "#930005", surface: "#0d150e", "outline-variant": "#3b4a3d",
        "on-secondary-fixed": "#410001", "on-tertiary": "#4b2800", "on-primary-fixed": "#00210b",
        "inverse-surface": "#dbe5d9", "on-surface": "#dbe5d9", "error-container": "#93000a",
        "on-surface-variant": "#bacbb9", "tertiary-container": "#ffba79",
        "secondary-fixed-dim": "#ffb4aa", "surface-container-lowest": "#081009",
        background: "#0d150e", "on-primary-fixed-variant": "#005226", "on-secondary": "#690003",
        "surface-container": "#19221a", "on-error": "#690005", tertiary: "#ffdec4",
        "inverse-on-surface": "#29332a", secondary: "#ffb4aa", "secondary-fixed": "#ffdad5",
        "tertiary-fixed": "#ffdcbf", "on-tertiary-fixed": "#2d1600",
        "surface-container-high": "#232c24", "primary-container": "#00e676",
        "on-tertiary-container": "#794810", outline: "#859585", "on-primary-container": "#00612e",
        "on-tertiary-fixed-variant": "#6a3c03", "surface-dim": "#0d150e", primary: "#75ff9e",
        "surface-variant": "#2e372e", "primary-fixed-dim": "#00e475", "tertiary-fixed-dim": "#fdb878",
      },
      borderRadius: { DEFAULT: "0.125rem", lg: "0.25rem", xl: "0.5rem", full: "0.75rem" },
      spacing: { "component-gap": "16px", "grid-margin": "32px", "panel-width-side": "320px", "container-padding": "24px", unit: "4px" },
      fontFamily: {
        "label-caps": ["JetBrains Mono"], "headline-lg": ["Geist"], "body-md": ["Inter"],
        "code-sm": ["JetBrains Mono"], "display-xl": ["Geist"], "headline-md": ["Geist"],
      },
      fontSize: {
        "label-caps": ["11px", { lineHeight: "1.2", letterSpacing: "0.1em", fontWeight: "700" }],
        "headline-lg": ["24px", { lineHeight: "1.2", letterSpacing: "-0.02em", fontWeight: "600" }],
        "body-md": ["14px", { lineHeight: "1.6", fontWeight: "400" }],
        "code-sm": ["12px", { lineHeight: "1.4", letterSpacing: "0.05em", fontWeight: "400" }],
        "display-xl": ["48px", { lineHeight: "1.1", letterSpacing: "-0.04em", fontWeight: "700" }],
        "headline-md": ["20px", { lineHeight: "1.3", fontWeight: "500" }],
      },
    },
  },
};
