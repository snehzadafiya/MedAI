import { defineConfig } from "vitest/config";
import react from "@vitejs/plugin-react";
import tailwindcss from "@tailwindcss/vite";
export default defineConfig({
  plugins: [react(), tailwindcss()],
  server: {
    proxy: {
      "/api": {
        target: process.env.API_ORIGIN || "http://127.0.0.1:8000",
        timeout: 180000,
      },
    },
  },
  test: { environment: "jsdom", include: ["tests/**/*.test.tsx"] },
});
