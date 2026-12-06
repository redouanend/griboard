// S13t: /dev/live, Gribou answers live. Fake microphone (Chromium), and the WebSocket of the
// API is simulated (routeWebSocket): no Gemini call, no cost.
import path from "node:path";

import { expect, test } from "@playwright/test";

const WAV = path.resolve(__dirname, "fixtures", "voix-simulee.wav");

test.use({
  viewport: { width: 1280, height: 720 },
  permissions: ["microphone"],
  launchOptions: {
    args: ["--use-fake-ui-for-media-stream", "--use-fake-device-for-media-stream", `--use-file-for-fake-audio-capture=${WAV}`],
  },
});

test("/dev/live: tone, Gribou near the board, answer, delay and cost", async ({ page }) => {
  const starts: Record<string, unknown>[] = [];
  await page.routeWebSocket(/\/live\/ws$/, (ws) => {
    ws.onMessage((m) => {
      if (typeof m !== "string") return; // microphone frames (headless Chromium barely renders audio)
      const msg = JSON.parse(m);
      if (msg.type === "start") {
        starts.push(msg);
        ws.send(JSON.stringify({ type: "ready" }));
      }
      if (msg.type === "end") {
        ws.send(JSON.stringify({ type: "heard", texte: "pourquoi 2x ?" }));
        ws.send(Buffer.alloc(24_000 * 2 * 0.6)); // 0.6 s of silence at 24 kHz
        ws.send(JSON.stringify({ type: "said", texte: "Parce que la pente double ! Je laisse Inès continuer !" }));
        ws.send(JSON.stringify({ type: "done", audio_entree_s: 1.5, audio_sortie_s: 0.6, cout: 0.0003 }));
      }
    });
  });
  await page.goto("/dev/live");
  await expect(page.getByTestId("live-estimate")).toContainText("Gemini Live");
  await page.getByTestId("ton-prof").check();
  await expect(async () => {
    await page.getByTestId("live-speak").click({ timeout: 2_000 });
    await expect(page.getByTestId("live-end")).toBeVisible({ timeout: 2_000 });
  }).toPass({ timeout: 30_000 });
  await expect(page.getByTestId("gribou-live")).toHaveAttribute("data-near", "1");
  await expect(page.getByTestId("tutor-state")).toContainText("en pause");
  await page.waitForTimeout(600); // some speech
  await page.getByTestId("live-end").click();
  await expect(page.getByTestId("live-rows")).toContainText("Je laisse Inès continuer !");
  await expect(page.getByTestId("live-rows")).toContainText(/\d+ ms/);
  await expect(page.getByTestId("live-rows")).toContainText("0.0003 $");
  await expect(page.getByTestId("gribou-live")).toHaveAttribute("data-near", "0", { timeout: 5_000 });
  expect(starts[0]).toMatchObject({ type: "start", ton: "prof", tuteur: "Inès" });
});
