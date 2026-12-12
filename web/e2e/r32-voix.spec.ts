// R32 (trial of 12/12, 5 h 55): after a while, no voice during the steps any more (only the
// titles and Gribou's opening phrase were said; the subtitles shown). The steps' audio was good:
// the browser's queue of sound stopped. Here every sentence of a step must be played, also after
// a question of Gribou whose phrases have no sound (`url` null: « cache seul » missed), and the
// lesson never pauses by itself. Lesson « au fil » simulated (`fil-fake`), fake voice: nothing
// paid. Run alone: `npx playwright test e2e/r32-voix.spec.ts`.
import { expect, test, type Page } from "@playwright/test";

import { begin, fakeFil, reservoir, type Ev } from "./fil-fake";

const frame = (page: Page) => page.locator(".lesson-frame");
const bar = (page: Page) => page.getByTestId("answer-bar");

test.use({ viewport: { width: 1280, height: 720 } });

type Mark = { at: number; what: string; value: string; step: string; seg: string };

/** Records each sound played (a step's beat: `data:` audio; a phrase: /api/voix/…), each step. */
async function watch(page: Page) {
  await page.addInitScript(() => {
    const w = window as unknown as { __marks: Mark[] };
    w.__marks = [];
    const where = () => {
      const f = document.querySelector(".lesson-frame");
      return { step: f?.getAttribute("data-step") ?? "", seg: f?.getAttribute("data-seg") ?? "" };
    };
    const mark = (what: string, value: string) => w.__marks.push({ at: performance.now(), what, value, ...where() });
    const play = HTMLMediaElement.prototype.play;
    const pause = HTMLMediaElement.prototype.pause;
    const kind = (src: string) => (src.endsWith("#gribou") ? "gribou" : src.startsWith("data:") ? "etape" : src.replace(/^.*\/api\//, "").slice(0, 60));
    HTMLMediaElement.prototype.play = function () {
      mark("son", kind(this.src));
      // R32: Gribou's phrase paused from outside (by the browser, not by the lesson) once it plays
      if (kind(this.src) === "gribou" && (window as unknown as { __pauseGribou?: boolean }).__pauseGribou) {
        const el = this;
        window.setTimeout(() => pause.call(el), 300);
      }
      return play.call(this);
    };
    HTMLMediaElement.prototype.pause = function () {
      if (!this.paused) mark("coupe", kind(this.src));
      return pause.call(this);
    };
    let step = "";
    let status = "";
    const look = () => {
      const f = document.querySelector(".lesson-frame");
      const s = f?.getAttribute("data-step") ?? "";
      const st = f?.getAttribute("data-status") ?? "";
      if (s !== step) mark("etape", (step = s));
      if (st !== status) mark("statut", (status = st));
    };
    new MutationObserver(look).observe(document, { subtree: true, attributes: true, attributeFilter: ["data-step", "data-status"] });
  });
}

async function atQuestion(page: Page, verdicts: Ev[], gribou: boolean, gribouSound = 0) {
  await page.addInitScript((g) => localStorage.setItem("griboard.reglages", JSON.stringify({ gribou: g })), gribou);
  if (gribouSound) await page.addInitScript(() => ((window as unknown as { __pauseGribou: boolean }).__pauseGribou = true));
  await watch(page);
  const raw = await reservoir(page);
  await fakeFil(page, { raw, verdicts, voice: 1, gribouSound });
  await page.goto("/lecon/nouvelle?enonce=x&vitesse=6");
  await expect(frame(page)).toBeVisible({ timeout: 60_000 });
  await begin(page);
  await expect(frame(page)).toHaveAttribute("data-status", "waiting", { timeout: 150_000 });
  await expect(frame(page)).toHaveAttribute("data-step", "s3");
}

const marks = (page: Page) => page.evaluate(() => (window as unknown as { __marks: Mark[] }).__marks);

for (const [gribou, paused] of [[true, false], [false, false], [true, true]] as const) {
  const what = paused ? " (Gribou's phrase paused from outside)" : gribou ? " (Gribou asked, its reactions without sound)" : "";
  test(`R32: after « je sais pas » twice${what}, every beat of the next steps is said`, async ({ page }) => {
    test.setTimeout(300_000);
    await atQuestion(page, [
      { verdict: "faux", by: "code", missing: "", relance: "Regarde comment le rayon change quand la hauteur monte." },
      { verdict: "faux", by: "code", missing: "", relance: "La vitesse diminue : le cône s'élargit.", fin: true },
    ], gribou, paused ? 2 : 0);
    await page.waitForTimeout(gribou ? 2500 : 800);
    const t0 = await page.evaluate(() => performance.now());
    for (const text of ["je sais pas", "je sais pas"]) {
      await bar(page).locator("input").fill(text);
      await bar(page).locator('[data-action="send"]').click();
      await page.waitForTimeout(3000);
    }
    await expect(frame(page)).not.toHaveAttribute("data-step", "s3", { timeout: 90_000 });
    const next = await frame(page).getAttribute("data-step");
    // the next step plays to its end (or its question)
    await expect.poll(async () => (await frame(page).getAttribute("data-step")) !== next || (await frame(page).getAttribute("data-status")) === "waiting", { timeout: 120_000 }).toBe(true);
    const all = (await marks(page)).filter((m) => m.at >= t0).map((m) => ({ ...m, at: Math.round(m.at - t0) }));
    const log = JSON.stringify(all);
    console.log(`R32 ${gribou ? "gribou" : "tuteur"} : ${log}`);
    const beatsOf = (step: string) => all.filter((m) => m.what === "son" && m.value === "etape" && m.step === step);
    expect(beatsOf(next!).length, log).toBeGreaterThan(1);
    // never a pause of the player that nobody asked for
    expect(all.filter((m) => m.what === "statut" && m.value === "paused" && m.step === next).length, log).toBe(0);
  });
}

// R32 (point 8, R2 G4): « Tu as besoin d'autre chose ? » answered by something else, the tutor
// answers (no new plan): the question is asked once more, then the end card comes (before, the
// board stayed open without end)
test("R32: something else asked at the end: answered, asked again once, then the end card", async ({ page }) => {
  test.setTimeout(300_000);
  await fakeFil(page, { raw: await reservoir(page), decision: { reponse: "repondre", reprise: "auto" }, hand: "Le volume, c'est un tiers de B fois h." });
  await page.goto("/lecon/nouvelle?enonce=x&vitesse=10&deroule=expose");
  await expect(frame(page)).toBeVisible({ timeout: 60_000 });
  await begin(page);
  await expect(frame(page)).toHaveAttribute("data-status", "ended", { timeout: 240_000 });
  await page.waitForTimeout(1500); // « Tu as besoin d'autre chose ? » said (read without voice)
  await bar(page).locator("input").fill("redis-moi le volume du cône");
  await bar(page).locator('[data-action="send"]').click();
  // the answer, then the question again (5 s of silence each), then the end card
  await expect(page.getByTestId("end-stars")).toBeVisible({ timeout: 60_000 });
  const sent = await page.evaluate(() => ((window as unknown as { __fil: { url: string }[] }).__fil ?? []).filter((c) => /intervention/.test(c.url)).length);
  expect(sent).toBeGreaterThanOrEqual(1);
});
