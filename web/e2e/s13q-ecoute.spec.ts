import path from "node:path";

import { expect, test, type Page } from "@playwright/test";

import { begin, calls, fakeFil, reservoir } from "./fil-fake";

const frame = (page: Page) => page.locator(".lesson-frame");

// S13q, point 2: the recognition listens during the whole lesson (the browser's one handles the
// echo); the student speaks over the tutor: the tutor stops within 0.5 s of the first words.
// Chromium's fake microphone reads a voice-like tone in a loop (our detector only lowers the
// tutor's voice); the recognition is simulated (no service): `__say` gives it the words.
test.use({
  viewport: { width: 1280, height: 720 },
  permissions: ["microphone"],
  launchOptions: {
    args: ["--use-fake-ui-for-media-stream", "--use-fake-device-for-media-stream", `--use-file-for-fake-audio-capture=${path.resolve(__dirname, "fixtures", "voix-simulee.wav")}`],
  },
});

test("the tutor stops within 0.5 s of the first words heard while it speaks", async ({ page }) => {
  await page.addInitScript(() => {
    const w = window as unknown as Record<string, unknown>;
    const media: { ev: string; t: number }[] = [];
    w.__media = media;
    const play = HTMLMediaElement.prototype.play;
    HTMLMediaElement.prototype.play = function () {
      media.push({ ev: "play", t: performance.now() });
      return play.call(this);
    };
    const pause = HTMLMediaElement.prototype.pause;
    HTMLMediaElement.prototype.pause = function () {
      media.push({ ev: "pause", t: performance.now() });
      return pause.call(this);
    };
    class FakeRecognition {
      lang = "";
      continuous = false;
      interimResults = false;
      onresult: ((e: unknown) => void) | null = null;
      onerror: ((e: unknown) => void) | null = null;
      onend: (() => void) | null = null;
      start() {
        w.__recognitions = ((w.__recognitions as number | undefined) ?? 0) + 1;
        w.__rec = this;
      }
      stop() {
        setTimeout(() => this.onend?.(), 10);
      }
      abort() {
        if (w.__rec === this) w.__rec = null;
        this.onend?.();
      }
    }
    w.SpeechRecognition = FakeRecognition;
    w.__say = (text: string) => {
      const rec = w.__rec as FakeRecognition | null;
      w.__saidAt = performance.now();
      rec?.onresult?.({ resultIndex: 0, results: [{ isFinal: false, 0: { transcript: text } }] });
      return !!rec;
    };
  });
  const raw = await reservoir(page);
  await fakeFil(page, { raw, voice: 1 });
  await page.goto("/lecon/nouvelle?enonce=x&vitesse=1&deroule=expose");
  await expect(frame(page)).toBeVisible({ timeout: 60_000 });
  await begin(page);
  await expect(frame(page)).toHaveAttribute("data-step", "s1", { timeout: 60_000 });
  // the recognition already listens, before any voice was detected
  await expect.poll(() => page.evaluate(() => (window as unknown as { __recognitions?: number }).__recognitions ?? 0), { timeout: 10_000 }).toBeGreaterThan(0);
  // the tutor is speaking
  await expect.poll(() => page.evaluate(() => {
    const m = (window as unknown as { __media: { ev: string }[] }).__media;
    return m[m.length - 1]?.ev;
  }), { timeout: 20_000 }).toBe("play");
  expect(await page.evaluate(() => (window as unknown as { __say: (t: string) => boolean }).__say("Attends, pourquoi le cône ?"))).toBe(true);
  const delay = await page.waitForFunction(() => {
    const w = window as unknown as { __media: { ev: string; t: number }[]; __saidAt: number };
    const p = w.__media.find((m) => m.ev === "pause" && m.t >= w.__saidAt);
    return p ? p.t - w.__saidAt : null;
  }, undefined, { timeout: 5_000 });
  const ms = (await delay.jsonValue()) as number;
  console.log(`tutor stopped ${Math.round(ms)} ms after the first words`);
  expect(ms).toBeLessThan(500);
  await expect.poll(async () => (await calls(page)).find((c) => c.kind === "intervention"), { timeout: 30_000 }).toMatchObject({ text: "Attends, pourquoi le cône ?" });
});
