// End-to-end tests. T2: `npm run e2e` runs the short set (the essential paths, also run by the
// CI), `npm run e2e:tout` every file (by hand or at night); see CLAUDE.md for which file a page
// needs.
// Starts the API (uv) and the web dev server unless they already run.
import { defineConfig } from "@playwright/test";

// B0g: other ports when 3000 / 8000 are taken (another session): PW_WEB_PORT, PW_API_PORT
const WEB = Number(process.env.PW_WEB_PORT ?? 3000);
const API = Number(process.env.PW_API_PORT ?? 8000);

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
    baseURL: `http://localhost:${WEB}`,
    viewport: { width: 1400, height: 1000 },
    // the installed Edge when Playwright's Chromium is not downloaded
    channel: process.env.PW_CHANNEL ?? "msedge",
  },
  webServer: [
    {
      command: `uv run uvicorn app.main:app --port ${API}`,
      cwd: "../api",
      // S11h: the e2e never depend on the local .env (a misspelled provider, a real key):
      // simulated lesson, fake voice and transcription, so they can never spend anything
      // B0a: accounts on a SQLite file of the e2e (tables made at startup), Google and the
      // e-mails simulated (never a call to Google nor to Resend)
      env: {
        LLM_PROVIDER: "simule", TTS_PROVIDER: "fake", STT_PROVIDER: "fake", LIVE_ENABLED: "false",
        EMAIL_PROVIDER: "fake", GOOGLE_OAUTH_PROVIDER: "fake", GOOGLE_FAKE_EMAIL: "eleve-e2e@exemple.fr",
        DATABASE_URL: "sqlite+aiosqlite:///./var/comptes-e2e.db", DB_CREATE_ALL: "true",
        PUBLIC_URL: `http://localhost:${WEB}`,
        // B0c: never a call to Stripe (a simulated Checkout on the API)
        STRIPE_PROVIDER: "fake", STRIPE_SECRET_KEY: "", STRIPE_WEBHOOK_SECRET: "",
        // B0e: an account from the first click (no minutes without one); the admin of /admin
        TEMPS_SANS_COMPTE_MIN: "0", ADMIN_EMAILS: "admin-e2e@exemple.fr",
        // R20: a restart of the API simulated by the e2e (`r20-redemarrage`)
        ESSAI_REDEMARRAGE: "true",
      },
      url: `http://localhost:${API}/health`,
      reuseExistingServer: true,
      timeout: 60_000,
    },
    {
      // T2: PW_PROD=1 serves the production build (`npm run build` first): what the CI does,
      // quicker and steadier than the dev server (no compilation during the tests)
      command: process.env.PW_PROD === "1" ? `npx next start -p ${WEB}` : WEB === 3000 ? "npm run dev" : `npx next dev -p ${WEB}`,
      env: { API_INTERNAL_URL: `http://localhost:${API}` },
      url: `http://localhost:${WEB}`,
      reuseExistingServer: true,
      timeout: 120_000,
    },
  ],
});
