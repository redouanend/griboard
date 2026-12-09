// Captures of the notebook in width (S08n, three zones): for each lesson, the camera's view in
// the middle of the lesson (end of its middle step) and the whole notebook at the end, in
// e2e/captures/<ZONES_OUT>/<lesson>-milieu.png and -plein.png (ignored by git).
// ZONES="reservoir,recette-02" (lessons of /lecon/…; recette-NN reads RECETTE_DIR on the API).
// Run once per state to compare (before / after), one file at a time (limited memory).
import { expect, test, type Page } from "@playwright/test";

const LESSONS = (process.env.ZONES ?? "reservoir").split(",").map((s) => s.trim()).filter(Boolean);
const OUT = `e2e/captures/${process.env.ZONES_OUT ?? "zones"}`;

type Seg = { step: string; kind: string; start: number };
const frame = (page: Page) => page.locator(".lesson-frame");

async function playToEnd(page: Page) {
  for (let guard = 0; guard < 80; guard++) {
    await expect(frame(page)).toHaveAttribute("data-status", /ended|waiting/, { timeout: 120_000 });
    if ((await frame(page).getAttribute("data-status")) === "ended") return;
    const choice = page.locator("[data-choice]").first();
    if (await choice.count()) await choice.click();
    await page.locator('[data-action="solution"]').click();
  }
}

for (const name of LESSONS) {
  test(`notebook in width: ${name}`, async ({ page }) => {
    test.setTimeout(300_000);
    await page.setViewportSize({ width: 1600, height: 1000 });
    await page.goto(`/lecon/${name}?vitesse=10`);
    await expect(frame(page)).toHaveAttribute("data-layout", "cahier", { timeout: 60_000 });
    await expect(page.locator(".lesson-frame[data-started]")).toBeVisible({ timeout: 60_000 }); // starts by itself
    // the middle of the lesson: the end of its middle step, the camera at rest
    const segs: Seg[] = await page.evaluate(() => (window as unknown as { __player: { segments: () => Seg[] } }).__player.segments());
    const steps = [...new Set(segs.map((s) => s.step))];
    const mid = steps[Math.floor(steps.length / 2)];
    const last = segs.map((s, i) => ({ ...s, i })).filter((s) => s.step === mid && s.kind !== "solution" && Number.isFinite(s.start)).pop()!;
    await page.evaluate((i) => (window as unknown as { __player: { seekEnd: (i: number) => void } }).__player.seekEnd(i), last.i);
    const close = page.locator('[data-action="close-bar"]');
    if (await close.count()) await close.click();
    await page.waitForTimeout(2000);
    await frame(page).screenshot({ path: `${OUT}/${name}-milieu.png` });
    await page.evaluate(() => (window as unknown as { __player: { play: () => void } }).__player.play());
    await playToEnd(page);
    await page.waitForTimeout(1600);
    await page.evaluate(() => (window as unknown as { __cahier: { full: (on: boolean) => void } }).__cahier.full(true));
    const full = page.getByTestId("cahier-full");
    const h = Math.ceil((await full.boundingBox())!.height);
    await page.setViewportSize({ width: 1600, height: Math.min(9000, h) });
    await page.waitForTimeout(800);
    await full.screenshot({ path: `${OUT}/${name}-plein.png` });
  });
}
