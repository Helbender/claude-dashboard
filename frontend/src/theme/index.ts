import { createSystem, defaultConfig, defineConfig } from "@chakra-ui/react";

// The project's design tokens. Components use semantic tokens
// (brand.solid, bg.panel, fg.muted), never raw palette steps.
const config = defineConfig({
  theme: {
    tokens: {
      colors: {
        brand: {
          50: { value: "#fff7ed" },
          100: { value: "#ffedd5" },
          200: { value: "#fed7aa" },
          300: { value: "#fdba74" },
          400: { value: "#fb923c" },
          500: { value: "#f97316" },
          600: { value: "#ea580c" },
          700: { value: "#c2410c" },
          800: { value: "#9a3412" },
          900: { value: "#7c2d12" },
          950: { value: "#431407" },
        },
      },
      fonts: {
        // Ships with Windows 11; system-ui there is still the older Segoe UI
        heading: {
          value: "'Segoe UI Variable Display', system-ui, sans-serif",
        },
        body: { value: "'Segoe UI Variable Text', system-ui, sans-serif" },
        // The terminal's font (TerminalView)
        mono: { value: "Cascadia Mono, Menlo, Consolas, monospace" },
      },
    },
    semanticTokens: {
      // One value each: the app is always dark (index.html sets the class)
      colors: {
        bg: {
          DEFAULT: { value: "#141311" },
          panel: { value: "#1c1a18" },
          // Behind everything: the frame around the page and the terminal
          subtle: { value: "#0b0a09" },
          muted: { value: "#242220" },
          emphasized: { value: "#36322e" },
        },
        fg: {
          DEFAULT: { value: "#f3f0ec" },
          muted: { value: "#aca69e" },
          subtle: { value: "#948d84" },
        },
        border: {
          DEFAULT: { value: "#2b2825" },
        },
        // The shape colorPalette="brand" expects
        brand: {
          solid: { value: "{colors.brand.500}" },
          // Dark text: white on this orange has only 2.8:1 contrast
          contrast: { value: "#141311" },
          fg: { value: "{colors.brand.400}" },
          muted: { value: "{colors.brand.900}" },
          subtle: { value: "{colors.brand.950}" },
          emphasized: { value: "{colors.brand.800}" },
          focusRing: { value: "{colors.brand.500}" },
          border: { value: "{colors.brand.700}" },
        },
        // Chart marks: a step darker than brand.solid, so large bars do not glare
        chart: { value: "{colors.brand.600}" },
      },
    },
  },
  globalCss: {
    html: { colorPalette: "brand", colorScheme: "dark" },
    "*": {
      scrollbarColor: "{colors.bg.emphasized} transparent",
      scrollbarWidth: "thin",
    },
    "::selection": { bg: "brand.muted", color: "fg" },
    ":focus-visible": { outlineColor: "brand.focusRing" },
    "*, *::before, *::after": {
      _motionReduce: {
        animationDuration: "0.01ms !important",
        transitionDuration: "0.01ms !important",
      },
    },
  },
});

export const system = createSystem(defaultConfig, config);
