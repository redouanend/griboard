// R15 (retours 85, 86, 87): the voice of a tutor clicked on the card « Avec qui tu veux
// travailler ? » is always heard, nothing of the lesson speaks while the card is open; one
// « Bonjour » only. Real simulated API (LLM_PROVIDER=simule, TTS_PROVIDER=fake): no paid call.
import { expect, test, type Page } from "@playwright/test";

import { signIn } from "./compte";

type Ev = { t: number; what: string; src: string };

/** Every `play()` call and every `playing` / `pause` / `ended` event of the media elements of
 * the page, with the end of their source; the real methods still run (the sound is played). */
async function spyMedia(page: Page): Promise<() => Promise<Ev[]>> {
  await page.addInitScript(() => {
    type Ev = { t: number; what: string; src: string };
    const w = window as unknown as { __media: Ev[] };
    w.__media = [];
    const tag = (el: HTMLMediaElement) => {
      const s = el.currentSrc || el.src || "";
      return s.startsWith("data:") ? "data" : s.replace(/^.*\/api\//, "");
    };
    // media events do not bubble and `new Audio()` is outside the document: watched on the element
    const seen = new WeakSet<HTMLMediaElement>();
    const watch = (el: HTMLMediaElement) => {
      if (seen.has(el)) return;
      seen.add(el);
      for (const what of ["playing", "pause", "ended", "error"]) {
        el.addEventListener(what, () => w.__media.push({ t: Date.now(), what, src: tag(el) }));
      }
    };
    const play = HTMLMediaElement.prototype.play;
    HTMLMediaElement.prototype.play = function (this: HTMLMediaElement) {
      w.__media.push({ t: Date.now(), what: "play()", src: tag(this) });
      watch(this);
      const out = play.call(this);
      const src = tag(this);
      out.catch((e: unknown) => w.__media.push({ t: Date.now(), what: `refused:${(e as Error)?.name}`, src }));
      return out;
    };
    const pause = HTMLMediaElement.prototype.pause;
    HTMLMediaElement.prototype.pause = function (this: HTMLMediaElement) {
      if (!this.paused) w.__media.push({ t: Date.now(), what: "pause()", src: tag(this) });
      return pause.call(this);
    };
  });
  return () => page.evaluate(() => (window as unknown as { __media: Ev[] }).__media);
}

const card = (page: Page) => page.getByTestId("tutor-choice");

async function ask(page: Page): Promise<void> {
  await signIn(page);
  await page.goto("/");
  await page.locator("#home-ask").fill("C'est quoi une dérivée ?");
  await page.locator('[data-action="home-start"]').click();
  await expect(page).toHaveURL(/\/lecon\/nouvelle\?.*carte=1/);
  await expect(card(page)).toHaveAttribute("data-mode", "first");
}

/** The preview URLs answered by the API (`/voix/tuteurs/<id>/dire/apercu`), by tutor. */
function previews(page: Page): Map<string, string> {
  const got = new Map<string, string>();
  page.on("response", async (res) => {
    const m = res.url().match(/\/voix\/tuteurs\/([^/]+)\/dire\/apercu/);
    if (!m) return;
    const body = (await res.json().catch(() => null)) as { url?: string } | null;
    if (body?.url) got.set(m[1], body.url.replace(/^.*\/api\//, ""));
  });
  return got;
}

test("R15 (85): a click on a tutor always plays its preview to the end; nothing of the lesson speaks while the card is open", async ({ page }) => {
  const media = await spyMedia(page);
  const urls = previews(page);
  // as with the real voice (said when asked, ≈ 2 s): the preview comes while the board is laid out
  await page.route("**/api/voix/tuteurs/*/dire/apercu", async (route) => {
    await new Promise((r) => setTimeout(r, 2500));
    await route.continue();
  });
  await ask(page);
  // the lesson is written behind the card (its welcome voice asked), the student clicks at once
  await card(page).locator('[data-tutor="ines"] .tutor-choice-pick').click();
  await expect.poll(() => urls.get("ines") ?? "", { timeout: 20_000 }).not.toBe("");
  const ines = urls.get("ines")!;
  // Inès speaks to the end of her phrase: never paused by the lesson (welcome, Gribou, programme)
  await expect.poll(async () => (await media()).some((e) => e.what === "ended" && e.src === ines), { timeout: 30_000 }).toBe(true);
  // the board is prepared meanwhile: the lesson is still held, the card open
  await expect(page.locator(".lesson-frame")).toBeVisible({ timeout: 60_000 });
  await page.waitForTimeout(1500);
  const before = await media();
  const started = before.find((e) => e.what === "playing" && e.src === ines)!;
  const cut = before.find((e) => e.what === "pause" && e.src === ines && e.t >= started.t);
  const ended = before.find((e) => e.what === "ended" && e.src === ines)!;
  expect(cut === undefined || cut.t >= ended.t, "la voix d'Inès n'est jamais coupée").toBe(true);
  // nothing else was played while the card is open (only the previews)
  const others = before.filter((e) => e.what === "play()" && e.src !== ines);
  expect(others).toEqual([]);
  // another tutor: its own phrase, from its start
  await card(page).locator('[data-tutor="samuel"] .tutor-choice-pick').click();
  await expect.poll(() => urls.get("samuel") ?? "", { timeout: 20_000 }).not.toBe("");
  const samuel = urls.get("samuel")!;
  await expect.poll(async () => (await media()).some((e) => e.what === "playing" && e.src === samuel), { timeout: 20_000 }).toBe(true);
  // the card leaves: the lesson's sound starts only now (the welcome first)
  const closedAt = Date.now();
  await page.locator('[data-action="tutor-go"]').click();
  await expect(card(page)).toHaveCount(0);
  await expect(page.locator(".lesson-frame[data-started]")).toBeVisible({ timeout: 60_000 });
  await expect.poll(async () => (await media()).some((e) => e.what === "playing" && e.t >= closedAt && e.src !== samuel && e.src !== ines), { timeout: 30_000 }).toBe(true);
  const lessonBefore = (await media()).filter((e) => e.what === "playing" && e.t < closedAt && e.src !== samuel && e.src !== ines);
  expect(lessonBefore).toEqual([]);
});
