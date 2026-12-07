import path from "node:path";

import { expect, test, type Page } from "@playwright/test";

import { begin, calls, fakeFil, reservoir } from "./fil-fake";

const frame = (page: Page) => page.locator(".lesson-frame");

// S13u, point 0 bis: the student speaks three times (during a step, during the answer, during
// the step again): each time every voice stops, and no voice plays while the student speaks.
// The recognition is simulated (`__say`), as in s13q-ecoute.spec.ts.
test.use({
  viewport: { width: 1280, height: 720 },
  permissions: ["microphone"],
  launchOptions: {
    args: ["--use-fake-ui-for-media-stream", "--use-fake-device-for-media-stream", `--use-file-for-fake-audio-capture=${path.resolve(__dirname, "fixtures", "voix-simulee.wav")}`],
  },
});

type W = {
  __media: { ev: string; t: number }[];
  __saidAt: number;
  __recognitions?: number;
  __say: (t: string) => boolean;
};

async function fakeMic(page: Page) {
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
      w.__saidAt ??= performance.now();
      rec?.onresult?.({ resultIndex: 0, results: [{ isFinal: false, 0: { transcript: text } }] });
      return !!rec;
    };
  });
}

/** The student speaks for ≈ 1.5 s (a growing transcript every 250 ms); returns when he spoke. */
async function speak(page: Page, words: string[]): Promise<{ from: number; to: number }> {
  const from = await page.evaluate(() => {
    (window as unknown as { __saidAt?: number }).__saidAt = undefined;
    return performance.now();
  });
  let said = "";
  for (const word of words) {
    said = said ? `${said} ${word}` : word;
    expect(await page.evaluate((t) => (window as unknown as W).__say(t), said), said).toBe(true);
    await page.waitForTimeout(250);
  }
  const to = await page.evaluate(() => performance.now());
  return { from, to };
}

const plays = (page: Page, from: number, to: number) =>
  page.evaluate(([a, b]) => (window as unknown as W).__media.filter((m) => m.ev === "play" && m.t > a && m.t < b).length, [from, to]);

const pausedAfter = (page: Page, t: number) =>
  page.evaluate((from) => (window as unknown as W).__media.some((m) => m.ev === "pause" && m.t >= from), t);

const recognitions = (page: Page) => page.evaluate(() => (window as unknown as W).__recognitions ?? 0);

test("three times the student speaks: three stops, never a voice over him", async ({ page }) => {
  await fakeMic(page);
  const raw = await reservoir(page);
  await fakeFil(page, { raw, voice: 2 });
  await page.goto("/lecon/nouvelle?enonce=x&vitesse=1&deroule=expose&dev=1");
  await expect(frame(page)).toBeVisible({ timeout: 60_000 });
  await begin(page);
  await expect(frame(page)).toHaveAttribute("data-step", "s1", { timeout: 60_000 });
  await expect.poll(() => recognitions(page), { timeout: 10_000 }).toBeGreaterThan(0);
  const lastIsPlay = () => page.evaluate(() => (window as unknown as W).__media.at(-1)?.ev);
  await expect.poll(lastIsPlay, { timeout: 20_000 }).toBe("play");

  // 1. during the step
  const one = await speak(page, ["Attends,", "pourquoi", "le", "cône", "?"]);
  expect(await pausedAfter(page, one.from)).toBe(true);
  expect(await plays(page, one.from + 200, one.to)).toBe(0);
  await expect.poll(async () => (await calls(page)).filter((c) => c.kind === "intervention" && !c.aborted).length, { timeout: 15_000 }).toBe(1);

  // 2. during the answer (read 2.5 s, no voice in the fake): the sentinel listens again, the
  // answer is cut
  await expect(page.getByTestId("hand-reply")).toContainText("s'élargit", { timeout: 10_000 });
  await expect.poll(() => page.evaluate(() => !!(window as unknown as { __rec?: unknown }).__rec), { timeout: 2_000 }).toBe(true);
  const two = await speak(page, ["Non,", "attends,", "je", "voulais", "dire", "le", "rayon"]);
  expect(await plays(page, two.from + 200, two.to)).toBe(0);
  await expect.poll(async () => (await calls(page)).filter((c) => c.kind === "intervention" && !c.aborted).length, { timeout: 15_000 }).toBe(2);
  const log = await page.evaluate(() => (window as unknown as { __griboardBarge?: { what: string }[] }).__griboardBarge ?? []);
  expect(log.some((l) => l.what === "cut answer")).toBe(true);

  // 3. the lesson goes on, the student speaks during the step again
  await expect.poll(lastIsPlay, { timeout: 30_000 }).toBe("play");
  await expect.poll(() => page.evaluate(() => !!(window as unknown as { __rec?: unknown }).__rec), { timeout: 10_000 }).toBe(true);
  const three = await speak(page, ["Et", "la", "hauteur", "?"]);
  expect(await pausedAfter(page, three.from)).toBe(true);
  expect(await plays(page, three.from + 200, three.to)).toBe(0);
  await expect.poll(async () => (await calls(page)).filter((c) => c.kind === "intervention" && !c.aborted).length, { timeout: 15_000 }).toBe(3);
});
