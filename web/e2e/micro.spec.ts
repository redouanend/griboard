// S13d: the continuous listening with a fake microphone (Chromium's fake capture device reads
// e2e/fixtures/voix-simulee.wav in a loop: 1.2 s of silence, 1.5 s of a voice-like tone, 1.3 s
// of silence). The speech recognition stays simulated (no real microphone, no service).
import path from "node:path";

import { expect, test, type Page } from "@playwright/test";

import { begin, calls, fakeFil, reservoir } from "./fil-fake";

const WAV = path.resolve(__dirname, "fixtures", "voix-simulee.wav");

test.use({
  viewport: { width: 1280, height: 720 },
  permissions: ["microphone"],
  launchOptions: {
    args: ["--use-fake-ui-for-media-stream", "--use-fake-device-for-media-stream", `--use-file-for-fake-audio-capture=${WAV}`],
  },
});

test("/dev/micro: the level, the threshold and « voix détectée » with a fake microphone", async ({ page }) => {
  await page.goto("/dev/micro");
  // the page may not be hydrated yet (dev server compiling): click until the microphone starts
  await expect(async () => {
    if (await page.getByTestId("start").isVisible()) await page.getByTestId("start").click();
    await expect(page.getByRole("button", { name: "Arrêter" })).toBeVisible({ timeout: 2_000 });
  }).toPass({ timeout: 30_000 });
  await expect(page.getByTestId("context")).toHaveText(/^running/, { timeout: 10_000 });
  await expect(page.getByTestId("detections")).not.toHaveText("pas encore", { timeout: 15_000 });
  const threshold = Number(await page.getByTestId("threshold").innerText());
  expect(threshold).toBeCloseTo(0.02);
});

/** A recognition that hears « Pourquoi le cône ? » (the fake microphone gave the voice). */
async function fakeRecognition(page: Page) {
  await page.addInitScript(() => {
    class FakeRecognition {
      lang = "";
      continuous = false;
      interimResults = false;
      onresult: ((e: unknown) => void) | null = null;
      onerror: ((e: unknown) => void) | null = null;
      onend: (() => void) | null = null;
      start() {
        const w = window as unknown as { __recognitions?: number };
        w.__recognitions = (w.__recognitions ?? 0) + 1;
        // S13q: the recognition listens all along: the student speaks once (not at each start)
        if (w.__recognitions > 1) return;
        setTimeout(() => this.onresult?.({ resultIndex: 0, results: [{ isFinal: true, 0: { transcript: "Pourquoi le cône ?" } }] }), 200);
      }
      stop() {
        setTimeout(() => this.onend?.(), 10);
      }
      abort() {
        this.onend?.();
      }
    }
    (window as unknown as { SpeechRecognition: unknown }).SpeechRecognition = FakeRecognition;
  });
}

test("in a lesson, the student's voice stops the tutor: the recognition starts and the tutor answers", async ({ page }) => {
  await fakeRecognition(page);
  const raw = await reservoir(page);
  await fakeFil(page, { raw, verdicts: [] });
  await page.goto("/lecon/nouvelle?enonce=" + encodeURIComponent("Un réservoir conique se remplit…") + "&vitesse=10");
  await expect(page.locator(".lesson-frame")).toBeVisible({ timeout: 60_000 });
  await begin(page);
  // the levels are readable in the console (window.__griboardMic): the context runs
  await expect.poll(() => page.evaluate(() => JSON.stringify((window as unknown as { __griboardMic?: unknown }).__griboardMic ?? null)), { timeout: 30_000 })
    .toContain('"context":"running"');
  // the fake voice (every 4 s) is detected: the recognition starts, what it heard is answered
  await expect(page.getByTestId("hand-reply")).toBeVisible({ timeout: 30_000 });
  expect(await page.evaluate(() => (window as unknown as { __recognitions?: number }).__recognitions)).toBeGreaterThan(0);
  // once the lesson is in its steps, the question goes to the tutor (during the opening: kept)
  await expect.poll(async () => (await calls(page)).filter((c) => c.kind === "intervention").length, { timeout: 120_000 }).toBeGreaterThan(0);
  expect((await calls(page)).find((c) => c.kind === "intervention")).toMatchObject({ text: "Pourquoi le cône ?" });
});
