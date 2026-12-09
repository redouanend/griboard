// Acceptance run of the prompt (S07): plays /lecon/recette-NN (docs/recette/scenarios/NN-*.json)
// and takes 3 captures of the board in the light theme: end of the first step (debut), end of
// the middle step (milieu), end of the lesson with every solution shown (fin; au fil: as played), in
// e2e/captures/recette/recette-NN-<moment>.png, answer bar closed except during a question (as the
// student sees it: the bar sits under the shrunk board). Scenarios: RECETTE="01,05" (default "01").
// Cahier layout (S08e): the same three captures show the camera's view (taken once the camera
// stopped moving), plus the whole notebook at the end, full height (recette-NN-plein.png).
// Lessons played « au fil » (S08m, `comparer --fil`: fil.json next to them): the API serves them
// with `fil.sans_solution` (the questions whose solution the simulated student did not ask for):
// no room for those solutions, « Continuer » there instead of « Voir la solution », as played.
// Run by scripts/recette.ps1 one scenario at a time.
import { expect, test, type Page } from "@playwright/test";

const NUMS = (process.env.RECETTE ?? "01").split(",").map((n) => n.trim().padStart(2, "0")).filter(Boolean);
// RECETTE_CAPTURES: another folder (scripts/recette.ps1 -Dossier, one folder per compared model)
const DIR = process.env.RECETTE_CAPTURES ?? "e2e/captures/recette";

type Seg = { step: string; kind: string; index: number; start: number; dur: number };

const frame = (page: Page) => page.locator(".lesson-frame");

async function segments(page: Page): Promise<Seg[]> {
  return page.evaluate(() => (window as unknown as { __player: { segments: () => Seg[] } }).__player.segments());
}

/** Pause at the end of step `stepId` (its last beat, or its "À toi" box). */
async function seekEndOfStep(page: Page, segs: Seg[], stepId: string) {
  const own = segs
    .map((s, i) => ({ ...s, i }))
    .filter((s) => s.step === stepId && s.kind !== "solution" && Number.isFinite(s.start));
  const last = own[own.length - 1];
  // the exact end of the beat: a sticky note drawn by it is folded again (S07c)
  await page.evaluate((i) => {
    (window as unknown as { __player: { seekEnd: (i: number) => void } }).__player.seekEnd(i);
  }, last.i);
  await expect(frame(page)).toHaveAttribute("data-step", stepId);
  await closeBar(page);
  await settle(page);
}

/** MathJax and the last strokes; in cahier, the end of the camera move too. */
async function settle(page: Page) {
  const cahier = (await frame(page).getAttribute("data-layout")) === "cahier";
  await page.waitForTimeout(cahier ? 1700 : 800);
}

/** Outside a question, the captures are taken with the answer bar closed (full-size board). */
async function closeBar(page: Page) {
  if ((await frame(page).getAttribute("data-status")) === "waiting") return;
  const close = page.locator('[data-action="close-bar"]');
  if (await close.count()) await close.click();
  await expect(page.getByTestId("answer-bar")).toHaveCount(0);
}

async function playToEnd(page: Page, hidden: string[]) {
  for (let guard = 0; guard < 60; guard++) {
    await expect(frame(page)).toHaveAttribute("data-status", /ended|waiting/, { timeout: 120_000 });
    if ((await frame(page).getAttribute("data-status")) === "ended") return;
    const choice = page.locator("[data-choice]").first();
    if (await choice.count()) await choice.click();
    const step = (await frame(page).getAttribute("data-step")) ?? "";
    await page.locator(`[data-action="${hidden.includes(step) ? "continue" : "solution"}"]`).click();
  }
}

for (const num of NUMS) {
  test(`recette ${num} · début, milieu, fin`, async ({ page }) => {
    await page.setViewportSize({ width: 1600, height: 1000 });
    await page.emulateMedia({ colorScheme: "light", reducedMotion: "no-preference" });
    await page.goto(`/lecon/recette-${num}?vitesse=25`);
    const alert = page.locator(".lesson-loading[role=alert]");
    await expect(frame(page).or(alert)).toBeVisible({ timeout: 90_000 });
    if (await alert.isVisible()) {
      await page.screenshot({ path: `${DIR}/recette-${num}-erreur.png` });
      throw new Error(`recette ${num} did not load: ${await alert.innerText()}`);
    }
    // S08m: a lesson played « au fil »: its solutions not shown (served by the API)
    const served = await (await page.request.get(`/api/scenario/recette/${num}`)).json();
    const hidden: string[] = served?.fil?.sans_solution ?? [];
    await expect(page.locator(".lesson-frame[data-started]")).toBeVisible({ timeout: 60_000 }); // starts by itself
    const segs = await segments(page);
    const steps = [...new Set(segs.map((s) => s.step))];
    expect(steps.length).toBeGreaterThan(0);

    await seekEndOfStep(page, segs, steps[0]);
    await frame(page).screenshot({ path: `${DIR}/recette-${num}-debut.png` });
    await seekEndOfStep(page, segs, steps[Math.floor((steps.length - 1) / 2)]);
    await frame(page).screenshot({ path: `${DIR}/recette-${num}-milieu.png` });

    await page.evaluate(() => (window as unknown as { __player: { play: () => void } }).__player.play());
    await playToEnd(page, hidden);
    await expect(frame(page)).toHaveAttribute("data-status", "ended");
    await closeBar(page);
    await settle(page);
    await frame(page).screenshot({ path: `${DIR}/recette-${num}-fin.png` });
    if ((await frame(page).getAttribute("data-layout")) === "cahier") {
      await page.evaluate(() => (window as unknown as { __cahier: { full: (on: boolean) => void } }).__cahier.full(true));
      const full = page.getByTestId("cahier-full");
      await expect(full).toBeVisible();
      await page.waitForTimeout(800);
      const h = Math.ceil((await full.boundingBox())!.height);
      await page.setViewportSize({ width: 1600, height: Math.min(8000, h) });
      await full.screenshot({ path: `${DIR}/recette-${num}-plein.png` });
    }
  });
}

test("recette absente · message d'erreur", async ({ page }) => {
  await page.goto("/lecon/recette-99");
  await expect(page.locator(".lesson-loading[role=alert]")).toContainText("no acceptance scenario 99", { timeout: 90_000 });
});
