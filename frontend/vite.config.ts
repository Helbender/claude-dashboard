import { tanstackRouter } from "@tanstack/router-plugin/vite";
import react from "@vitejs/plugin-react";
import path from "node:path";
import { defineConfig } from "vite";

export default defineConfig({
  // The router plugin must come before react()
  plugins: [
    tanstackRouter({ target: "react", autoCodeSplitting: true }),
    react(),
  ],
  resolve: {
    alias: { "@": path.resolve(import.meta.dirname, "./src") },
  },
  server: {
    // In docker-compose.dev.yml the API is another container: API_PROXY_TARGET=http://backend:5000
    proxy: { "/api": process.env.API_PROXY_TARGET ?? "http://localhost:5000" },
  },
});
