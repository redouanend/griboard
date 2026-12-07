// S13y: the simulated recognition shared by the microphone e2e (`__say` gives a transcript to
// the recognition that listens; once ended, a recognition hears nothing more).
import { expect, type Page } from "@playwright/test";

export type W = {
  __media: { ev: string; t: number }[];
  __saidAt: number;
  __recognitions?: number;
  __say: (t: string) => boolean;
};

export async function fakeMic(page: Page) {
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
        // S13y: once ended, a recognition hears nothing more (the test spoke into a dead one)
        setTimeout(() => {
          if (w.__rec === this) w.__rec = null;
          this.onend?.();
        }, 10);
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


export const listens = (page: Page) => page.evaluate(() => !!(window as unknown as { __rec?: unknown }).__rec);

/** One transcript given to the recognition that listens (waits for one). */
export async function say(page: Page, text: string): Promise<void> {
  await expect.poll(() => listens(page), { timeout: 10_000 }).toBe(true);
  expect(await page.evaluate((t) => (window as unknown as W).__say(t), text), text).toBe(true);
}

/** The student says `words` one after the other (a growing transcript every 250 ms), after `before`. */
export async function speak(page: Page, words: string[], before = ""): Promise<string> {
  let said = before;
  for (const word of words) {
    said = said ? `${said} ${word}` : word;
    await say(page, said);
    await page.waitForTimeout(250);
  }
  return said;
}

export type Mark = { gen: number; phase: string; t: number };
export const flowLog = (page: Page) => page.evaluate(() => (window as unknown as { __griboardFlow?: Mark[] }).__griboardFlow ?? []);
export const barge = (page: Page) => page.evaluate(() => ((window as unknown as { __griboardBarge?: { what: string }[] }).__griboardBarge ?? []).map((l) => l.what));
export const status = (page: Page) => page.evaluate(() => (document.querySelector(".lesson-frame") as HTMLElement).dataset.status);
