import path from "node:path";

import { expect, test, type Page } from "@playwright/test";

import { begin, calls, fakeFil, reservoir } from "./fil-fake";

const frame = (page: Page) => page.locator(".lesson-frame");

// S13ze, point 1 (order): the student cuts the tutor in the middle of a sentence and the answer
// goes on the board. The annex page plays at once; the sentence cut is said again after the
// page, never before it; then the rest of the step. The recognition is simulated (`__say`), as
// in s13u.spec.ts.
test.use({
  viewport: { width: 1280, height: 720 },
  permissions: ["microphone"],
  launchOptions: {
    args: ["--use-fake-ui-for-media-stream", "--use-fake-device-for-media-stream", `--use-file-for-fake-audio-capture=${path.resolve(__dirname, "fixtures", "voix-simulee.wav")}`],
  },
});

type W = { __steps: string[]; __recognitions?: number; __rec?: unknown; __say: (t: string) => boolean };

async function fakeMic(page: Page) {
  await page.addInitScript(() => {
    const w = window as unknown as Record<string, unknown>;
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
      rec?.onresult?.({ resultIndex: 0, results: [{ isFinal: false, 0: { transcript: text } }] });
      return !!rec;
    };
    // the steps played, in turn (a step played again is listed again)
    const seen: string[] = [];
    w.__steps = seen;
    setInterval(() => {
      const id = document.querySelector(".lesson-frame")?.getAttribute("data-step");
      if (id && seen[seen.length - 1] !== id) seen.push(id);
    }, 20);
  });
}

const steps = (page: Page) => page.evaluate(() => (window as unknown as W).__steps.filter((s) => s !== "accueil" && s !== "programme"));

test("an answer on the board: the annex page at once, the sentence cut after it, then the rest", async ({ page }) => {
  await fakeMic(page);
  const raw = await reservoir(page);
  await fakeFil(page, { raw, forme: "tableau", voice: 3, cutForBoard: true });
  await page.goto("/lecon/nouvelle?enonce=x&vitesse=1&deroule=expose&dev=1");
  await expect(frame(page)).toBeVisible({ timeout: 60_000 });
  await begin(page);
  await expect(frame(page)).toHaveAttribute("data-step", "s1", { timeout: 60_000 });
  await expect.poll(() => page.evaluate(() => (window as unknown as W).__recognitions ?? 0), { timeout: 10_000 }).toBeGreaterThan(0);
  await expect(frame(page)).toHaveAttribute("data-status", "playing", { timeout: 20_000 });
  await page.waitForTimeout(600); // in the middle of the first sentence of s1
  let said = "";
  for (const word of ["Attends,", "montre-moi", "le", "calcul", "au", "tableau"]) {
    said = said ? `${said} ${word}` : word;
    expect(await page.evaluate((t) => (window as unknown as W).__say(t), said), said).toBe(true);
    await page.waitForTimeout(250);
  }
  await expect.poll(async () => (await calls(page)).filter((c) => c.kind === "intervention" && !c.aborted).length, { timeout: 15_000 }).toBe(1);
  const asked = (await calls(page)).find((c) => c.kind === "intervention" && !c.aborted);
  expect([0, 1], "cut before the last beat of s1").toContain(asked?.beat);
  // the annex page at once: s1 is not said again before it
  await expect(frame(page)).toHaveAttribute("data-step", "q1", { timeout: 30_000 });
  await expect(frame(page)).toHaveAttribute("data-annex", "1");
  expect(await steps(page)).toEqual(["s1", "q1"]);
  // « On reprend ? » at the end of the page, then the sentence cut (s1 again), then what follows
  await expect(page.getByTestId("resume-ask")).toBeVisible({ timeout: 60_000 });
  await expect.poll(() => steps(page), { timeout: 60_000 }).toEqual(["s1", "q1", "s1"]);
  await expect(frame(page)).toHaveAttribute("data-annex", "0");
  await expect.poll(async () => (await steps(page)).slice(0, 4), { timeout: 60_000 }).toEqual(["s1", "q1", "s1", "q1t"]);
  // the page is not played a second time, the lesson goes on
  await expect.poll(async () => (await steps(page)).slice(0, 5), { timeout: 120_000 }).toEqual(["s1", "q1", "s1", "q1t", "s2"]);
  await expect(page.getByTestId("live-stop")).toHaveCount(0);
});
