// End-to-end tests of the player, run locally only (`npm run e2e`), not in the light CI.
// Starts the API (uv) and the web dev server unless they already run.
import { defineConfig } from "@playwright/test";

export default defineConfig({
  testDir: "e2e",
  outputDir: "e2e/.results",
  timeout: 180_000,
  fullyParallel: false,
  workers: 1,
  reporter: [["list"]],
  // S13k2: the e2e never pay: an API already running with real providers stops the run
  globalSetup: "./e2e/global-setup.ts",
  use: {
    baseURL: "http://localhost:3000",
    viewport: { width: 1400, height: 1000 },
    // the installed Edge when Playwright's Chromium is not downloaded
    channel: process.env.PW_CHANNEL ?? "msedge",
  },
  webServer: [
    {
      command: "uv run uvicorn app.main:app --port 8000",
      cwd: "../api",
      // S11h: the e2e never depend on the local .env (a misspelled provider, a real key):
      // simulated lesson, fake voice and transcription, so they can never spend anything
      env: { LLM_PROVIDER: "simule", TTS_PROVIDER: "fake", STT_PROVIDER: "fake", LIVE_ENABLED: "false" },
      url: "http://localhost:8000/health",
      reuseExistingServer: true,
      timeout: 60_000,
    },
    {
      command: "npm run dev",
      url: "http://localhost:3000",
      reuseExistingServer: true,
      timeout: 120_000,
    },
  ],
});
