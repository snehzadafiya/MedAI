import { defineConfig } from "@playwright/test";
export default defineConfig({
  testDir: "tests",
  testMatch: "**/*.spec.ts",
  timeout: 90000,
  workers: 1,
  use: {
    baseURL: process.env.E2E_ORIGIN || "http://localhost:5173",
    browserName: "chromium",
    actionTimeout: 12000,
  },
  webServer: process.env.E2E_ORIGIN
    ? undefined
    : {
        command: "npm run dev -- --host 127.0.0.1",
        url: "http://127.0.0.1:5173",
        reuseExistingServer: true,
        timeout: 90000,
      },
});
