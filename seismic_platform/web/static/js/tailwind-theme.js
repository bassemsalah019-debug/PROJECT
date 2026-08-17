/* Shared Tailwind (Play CDN) config for the on-brand custom pages.
 * Mirrors the SeismicDetect AI / AETHER design tokens exactly so custom pages
 * (Reports, Domain Adaptation) match the approved Stitch screens. */
window.tailwind = window.tailwind || {};
tailwind.config = {
  darkMode: "class",
  theme: {
    extend: {
      colors: {
        secondary: "#adc6ff", error: "#ffb4ab", "primary-fixed-dim": "#00dbe7",
        "inverse-primary": "#00696f", "tertiary-container": "#d8d7ff",
        "surface-container-lowest": "#0e0e0e", "secondary-container": "#0566d9",
        "on-surface-variant": "#b9cacb", outline: "#849495", "on-error-container": "#ffdad6",
        primary: "#e1fdff", "on-background": "#e2e2e2", "on-primary-fixed": "#002022",
        "surface-container-low": "#1b1b1b", "tertiary-fixed": "#e1e0ff",
        "on-tertiary-container": "#4a4cd7", "inverse-on-surface": "#303030",
        "on-tertiary-fixed": "#07006c", "secondary-fixed-dim": "#adc6ff", background: "#131313",
        "surface-dim": "#131313", "surface-container-high": "#2a2a2a",
        "on-secondary-fixed-variant": "#004395", "on-secondary-container": "#e6ecff",
        "surface-bright": "#393939", "surface-container-highest": "#353535",
        "surface-container": "#1f1f1f", "on-error": "#690005", "on-secondary": "#002e6a",
        "outline-variant": "#3a494b", "secondary-fixed": "#d8e2ff",
        "on-tertiary-fixed-variant": "#2f2ebe", "on-primary-fixed-variant": "#004f54",
        "on-secondary-fixed": "#001a42", "inverse-surface": "#e2e2e2",
        "tertiary-fixed-dim": "#c0c1ff", "error-container": "#93000a", "on-tertiary": "#1000a9",
        "primary-fixed": "#74f5ff", surface: "#131313", "surface-variant": "#353535",
        "surface-tint": "#00dbe7", "on-primary": "#00363a", "on-surface": "#e2e2e2",
        "on-primary-container": "#006a71", "primary-container": "#00f2ff", tertiary: "#f9f5ff",
      },
      borderRadius: { DEFAULT: "0.25rem", lg: "0.5rem", xl: "0.75rem", full: "9999px" },
      spacing: { "container-margin": "32px", "panel-padding": "24px", unit: "4px", gutter: "16px" },
      fontFamily: {
        "headline-lg": ["Inter"], "mono-data": ["Geist"], "headline-md": ["Inter"],
        "body-lg": ["Inter"], "display-lg": ["Inter"], "label-caps": ["Geist"], "body-md": ["Inter"],
      },
      fontSize: {
        "headline-lg": ["32px", { lineHeight: "1.2", letterSpacing: "0.01em", fontWeight: "500" }],
        "mono-data": ["13px", { lineHeight: "1.4", letterSpacing: "0em", fontWeight: "400" }],
        "headline-md": ["24px", { lineHeight: "1.3", letterSpacing: "0.01em", fontWeight: "500" }],
        "body-lg": ["16px", { lineHeight: "1.6", letterSpacing: "0em", fontWeight: "400" }],
        "display-lg": ["48px", { lineHeight: "1.1", letterSpacing: "0.02em", fontWeight: "600" }],
        "label-caps": ["12px", { lineHeight: "1", letterSpacing: "0.1em", fontWeight: "600" }],
        "body-md": ["14px", { lineHeight: "1.5", letterSpacing: "0em", fontWeight: "400" }],
      },
    },
  },
};
