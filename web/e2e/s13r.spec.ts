import path from "node:path";

import { expect, test, type Page } from "@playwright/test";

import { begin, calls, fakeFil, reservoir } from "./fil-fake";

const frame = (page: Page) => page.locator(".lesson-frame");

// S13r, point 1 (after S13q, point 2): the recognition listens during the whole lesson (the browser's one handles the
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

test("S13r: the tutor's own voice, misheard, never stops it nor restarts the sentence", async ({ page }) => {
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
  // the microphone hears the tutor's own sentence, misheard (« l'effet » → « les fêtes »)
  const said = (await page.locator(".subtitle").innerText()).trim();
  expect(said.length).toBeGreaterThan(10);
  const misheard = said
    .toLowerCase()
    .replace(/[.,;:!?«»]/g, "")
    .replace(/l'/g, "les ")
    .replace(/é/g, "e")
    .split(/\s+/)
    .slice(0, 8)
    .join(" ");
  const seg = await frame(page).getAttribute("data-seg");
  await page.evaluate(() => ((window as unknown as { __t0: number }).__t0 = performance.now()));
  expect(await page.evaluate((t) => (window as unknown as { __say: (t: string) => boolean }).__say(t), misheard)).toBe(true);
  await page.waitForTimeout(1500);
  // never cut: no pause of the voice, still playing, no bar opened
  const paused = await page.evaluate(() => {
    const w = window as unknown as { __media: { ev: string; t: number }[]; __t0: number };
    return w.__media.filter((m) => m.ev === "pause" && m.t >= w.__t0).length;
  });
  expect(paused).toBe(0);
  await expect(frame(page)).toHaveAttribute("data-status", "playing");
  expect(Number(await frame(page).getAttribute("data-seg"))).toBeGreaterThanOrEqual(Number(seg));
  expect(calls).toBeDefined();
});
