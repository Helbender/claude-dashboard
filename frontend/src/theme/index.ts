import { createSystem, defaultConfig, defineConfig } from "@chakra-ui/react";

// The project's design tokens. Components use semantic tokens
// (brand.solid, bg.panel, fg.muted), never raw palette steps.
const config = defineConfig({
  theme: {
    tokens: {
      colors: {
        brand: {
          50: { value: "#eef6ff" },
          100: { value: "#d9eaff" },
          200: { value: "#bcdbff" },
          300: { value: "#8ec4ff" },
          400: { value: "#59a3ff" },
          500: { value: "#3380fc" },
          600: { value: "#1d61f1" },
          700: { value: "#154cde" },
          800: { value: "#183fb4" },
          900: { value: "#1a3a8e" },
          950: { value: "#152556" },
        },
      },
      fonts: {
        heading: { value: "system-ui, sans-serif" },
        body: { value: "system-ui, sans-serif" },
      },
    },
    semanticTokens: {
      colors: {
        // The shape colorPalette="brand" expects
        brand: {
          solid: { value: "{colors.brand.600}" },
          contrast: { value: "white" },
          fg: {
            value: {
              _light: "{colors.brand.700}",
              _dark: "{colors.brand.300}",
            },
          },
          muted: {
            value: {
              _light: "{colors.brand.100}",
              _dark: "{colors.brand.900}",
            },
          },
          subtle: {
            value: { _light: "{colors.brand.50}", _dark: "{colors.brand.950}" },
          },
          emphasized: {
            value: {
              _light: "{colors.brand.200}",
              _dark: "{colors.brand.800}",
            },
          },
          focusRing: { value: "{colors.brand.500}" },
          border: {
            value: {
              _light: "{colors.brand.500}",
              _dark: "{colors.brand.400}",
            },
          },
        },
      },
    },
  },
});

export const system = createSystem(defaultConfig, config);
