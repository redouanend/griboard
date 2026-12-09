// No « Lancer la leçon » button any more: a lesson opened by its address, without any click
// before, starts by itself. The browser holds the sound until a first gesture: the board goes on
// (silent beats, their estimated durations) and a small pill « Touche l'écran pour le son » is
// shown; the first click anywhere takes it away and the voice plays again from the next
// sentence. The calls to the API that writes the lesson are simulated (fil-fake.ts).
import { expect, test, type Page } from "@playwright/test";

import { fakeFil, reservoir } from "./fil-fake";

const frame = (page: Page) => page.locator(".lesson-frame");
const pill = (page: Page) => page.getByTestId("sound-pill");
const segOf = async (page: Page) => Number(await frame(page).getAttribute("data-seg"));

/** Playwright's own scripts count as a gesture (`userActivation` is true at once): the rule of a
 * real browser is put back, only a real click or key of the student activates the page. */
async function noGestureYet(page: Page): Promise<void> {
  await page.addInitScript(() => {
    const state = { hasBeenActive: false, isActive: false };
    const on = (e: Event) => {
      if (e.isTrusted) state.hasBeenActive = true;
    };
    window.addEventListener("pointerdown", on, true);
    window.addEventListener("keydown", on, true);
    Object.defineProperty(navigator, "userActivation", { get: () => state, configurable: true });
  });
}

test("an example opened by its address starts by itself; the sound pill leaves at the first click", async ({ page }) => {
  await noGestureYet(page);
  await page.goto("/lecon/cone");
  await expect(page.locator(".lesson-frame[data-started]")).toBeVisible({ timeout: 60_000 });
  await expect(page.locator('[data-action="start"]')).toHaveCount(0);
  await expect(pill(page)).toBeVisible();
  await expect(pill(page)).toContainText("Touche l'écran pour le son");
  await expect(frame(page)).toHaveAttribute("data-status", /playing|waiting/);
  await page.mouse.click(700, 500); // anywhere on the board
  await expect(pill(page)).toHaveCount(0);
});

test("a voice the browser refuses (NotAllowedError) never holds the lesson; it plays after the first click", async ({ page }) => {
  await noGestureYet(page);
  // the autoplay rule of a real browser: every play() is refused until a gesture was made
  await page.addInitScript(() => {
    const w = window as unknown as { __refused: number; __played: number };
    w.__refused = 0;
    w.__played = 0;
    const real = HTMLMediaElement.prototype.play;
    HTMLMediaElement.prototype.play = function play(this: HTMLMediaElement) {
      if (!navigator.userActivation.hasBeenActive) {
        w.__refused += 1;
        return Promise.reject(new DOMException("play() failed because the user didn't interact with the document first.", "NotAllowedError"));
      }
      w.__played += 1;
      return real.call(this);
    };
  });
  await fakeFil(page, { raw: await reservoir(page), voice: 0.4 });
  await page.goto("/lecon/nouvelle?enonce=x&carte=0");
  await expect(page.locator(".lesson-frame[data-started]")).toBeVisible({ timeout: 60_000 });
  await expect(pill(page)).toBeVisible();
  // the board goes on, beat after beat, although no voice can play
  const from = await segOf(page);
  await expect.poll(() => segOf(page), { timeout: 60_000 }).toBeGreaterThanOrEqual(from + 3);
  const counts = () => page.evaluate(() => {
    const w = window as unknown as { __refused: number; __played: number };
    return { refused: w.__refused, played: w.__played };
  });
  expect((await counts()).refused).toBeGreaterThan(0);
  expect((await counts()).played).toBe(0);
  await expect(pill(page)).toBeVisible();
  // the first key anywhere: the pill leaves, the next sentences are said
  await page.keyboard.press("Shift");
  await expect(pill(page)).toHaveCount(0);
  await expect.poll(async () => (await counts()).played, { timeout: 60_000 }).toBeGreaterThan(0);
});
