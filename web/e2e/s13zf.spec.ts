import { expect, test, type Page } from "@playwright/test";

import { signIn } from "./compte";
import { begin, fakeFil, reservoir } from "./fil-fake";

// S13zf (trial of 08/12, evening). The card of a missing figure: its phrase is said by the
// lesson's voice player (one voice at a time, no wait phrase), and the greeting after
// « Continuer sans » is said (real simulated API, fake voice). A hidden tab no longer pauses
// the lesson (fake fil).
const STATEMENT = "Exercice 1\nOn considère la machine dont le schéma est présenté sur la Figure 1. Donner la suite des micro-opérations de l'instruction ADD.";
const frame = (page: Page) => page.locator(".lesson-frame");

type Heard = { type: string; src: string; t: number; n: number };

/** Every sound played by the page is noted (which <audio>, when it plays, pauses, ends). */
async function listenToAudio(page: Page): Promise<void> {
  await page.addInitScript(() => {
    const w = window as unknown as { __heard: Heard[] };
    w.__heard = [];
    const seen = new Map<HTMLMediaElement, number>();
    const play = HTMLMediaElement.prototype.play;
    HTMLMediaElement.prototype.play = function (this: HTMLMediaElement) {
      if (!seen.has(this)) {
        const n = seen.size;
        seen.set(this, n);
        for (const type of ["playing", "pause", "ended"]) {
          this.addEventListener(type, () => w.__heard.push({ type, src: new URL(this.currentSrc || this.src, location.href).pathname, t: performance.now(), n }));
        }
      }
      return play.call(this);
    };
    type Heard = { type: string; src: string; t: number; n: number };
  });
}
const heard = (page: Page) => page.evaluate(() => (window as unknown as { __heard: Heard[] }).__heard);

/** The most sounds playing at the same time. */
function together(events: Heard[]): number {
  const on = new Set<number>();
  let most = 0;
  for (const e of events) {
    if (e.type === "playing") on.add(e.n);
    else on.delete(e.n);
    most = Math.max(most, on.size);
  }
  return most;
}

test("the card of a missing figure: its phrase by the lesson's voice, no wait phrase; the greeting after « Continuer sans » is said", async ({ page }) => {
  await signIn(page); // B0e: a real (simulated) start: an account first
  await listenToAudio(page);
  const phrases: string[] = []; // the wait phrases asked (« Installe-toi… », situation `accueil`)
  page.on("request", (r) => {
    if (/\/api\/voix\/tuteurs\/[^/]+\/dire\/accueil/.test(r.url())) phrases.push(new URL(r.url()).pathname);
  });
  let cardVoice = "";
  page.on("response", async (res) => {
    if (!/\/api\/generation\/fil$/.test(new URL(res.url()).pathname) || cardVoice) return;
    const text = await res.text().catch(() => "");
    const line = text.split("\n").find((l) => l.includes('"type": "figure"') || l.includes('"type":"figure"'));
    if (line) cardVoice = new URL(((JSON.parse(line.replace(/^data:\s*/, "")) as { voice?: { url?: string } }).voice?.url ?? "/"), "http://x").pathname;
  });
  await page.goto("/lecon/nouvelle");
  const form = page.getByTestId("live-form");
  await form.locator('input[type="file"]').first().setInputFiles({ name: "enonce.txt", mimeType: "text/plain", buffer: Buffer.from(STATEMENT, "utf-8") });
  await form.locator('button[type="submit"]').click();
  const card = page.getByTestId("figure-missing");
  await expect(card).toBeVisible({ timeout: 60_000 });
  // the phrase of the card is said, after « Bonjour … ! », never over it
  await expect.poll(() => cardVoice, { timeout: 15_000 }).not.toBe("");
  await expect.poll(async () => (await heard(page)).filter((e) => e.type === "ended" && e.src === cardVoice).length, { timeout: 30_000 }).toBe(1);
  await page.waitForTimeout(2500); // longer than the delay of a wait phrase
  const first = await heard(page);
  expect(together(first)).toBe(1);
  expect(first.filter((e) => e.type === "playing" && e.src === cardVoice)).toHaveLength(1);
  expect(first.filter((e) => e.type === "playing").map((e) => e.src).indexOf(cardVoice)).toBeGreaterThan(0); // « Bonjour » first
  expect(phrases).toEqual([]); // no « Installe-toi, je prépare le tableau… » on a card

  // « Continuer sans »: the greeting shown in the subtitle is said
  const debut = page.waitForResponse((res) => /\/voix\/_debut$/.test(new URL(res.url()).pathname) && res.request().method() === "GET" && new URL(res.url()).pathname.includes("/fil/") && res.ok());
  await card.getByRole("button", { name: "Continuer sans" }).click();
  await expect(page).toHaveURL(/figure=sans/);
  const said = (await (await debut).json()) as { texts?: string[]; beats?: ({ url: string } | null)[] };
  expect(said.texts?.[0]).toContain("on continue sans la figure");
  const url = new URL(said.beats?.[0]?.url ?? "/", "http://x").pathname;
  expect(url).not.toBe("/");
  await expect.poll(async () => (await heard(page)).some((e) => e.type === "playing" && e.src === url), { timeout: 60_000 }).toBe(true);
  expect(together(await heard(page))).toBe(1);
});

test("another tab: the lesson goes on (no pause), and still plays on return", async ({ page }) => {
  const raw = await reservoir(page);
  await fakeFil(page, { raw });
  await page.goto("/lecon/nouvelle?enonce=cone");
  await expect(frame(page)).toBeVisible({ timeout: 60_000 });
  await begin(page);
  await expect(frame(page)).toHaveAttribute("data-step", "s1", { timeout: 60_000 });
  await expect(frame(page)).toHaveAttribute("data-status", "playing", { timeout: 30_000 });
  const visibility = (state: "hidden" | "visible") =>
    page.evaluate((state) => {
      Object.defineProperty(document, "visibilityState", { value: state, configurable: true });
      document.dispatchEvent(new Event("visibilitychange"));
    }, state);
  // hidden: the browser gives no animation frame (simulated: they are held back)
  await page.evaluate(() => {
    const w = window as unknown as { __raf: typeof requestAnimationFrame };
    w.__raf = window.requestAnimationFrame.bind(window);
    window.requestAnimationFrame = () => 0;
  });
  await visibility("hidden");
  const written = () => page.locator(".lesson-frame [data-content]").count();
  const before = await written();
  await expect(frame(page)).toHaveAttribute("data-status", "playing");
  // the lesson goes on while hidden: more is written, the step changes
  await expect(frame(page)).not.toHaveAttribute("data-step", "s1", { timeout: 120_000 });
  expect(await written()).toBeGreaterThan(before);
  await expect(page.getByTestId("pause-card")).toHaveCount(0);
  await page.evaluate(() => {
    window.requestAnimationFrame = (window as unknown as { __raf: typeof requestAnimationFrame }).__raf;
  });
  await visibility("visible");
  await expect(page.getByTestId("pause-card")).toHaveCount(0);
  await expect(frame(page)).not.toHaveAttribute("data-status", "paused");
});
