// S13q, point 1: the annex page is a window over the notebook (dimmed behind it); the cross,
// Escape or a click outside closes it: the page stops at once, its mini-step still written is
// cancelled, the lesson goes on; the page stays in « Tes questions ».
import { expect, test, type Page } from "@playwright/test";

import { begin, calls, fakeFil, reservoir } from "./fil-fake";

const frame = (page: Page) => page.locator(".lesson-frame");

test.use({ viewport: { width: 1280, height: 720 } });

async function ask(page: Page) {
  await expect(frame(page)).toHaveAttribute("data-step", "s1", { timeout: 30_000 });
  await page.keyboard.press("c");
  const bar = page.getByTestId("answer-bar");
  await bar.getByLabel("Ta question").fill("Pourquoi un cône ?");
  await bar.getByRole("button", { name: "Envoyer" }).click();
}

test("S13q: the annex page is a window; Escape stops it at once and the lesson goes on", async ({ page }) => {
  const raw = await reservoir(page);
  await fakeFil(page, { raw, forme: "tableau", voice: 1, miniBeats: 8 });
  await page.goto("/lecon/nouvelle?enonce=x&vitesse=1&deroule=expose");
  await expect(frame(page)).toBeVisible({ timeout: 60_000 });
  await begin(page);
  await ask(page);
  await expect(frame(page)).toHaveAttribute("data-step", "q1", { timeout: 60_000 });
  await expect(frame(page)).toHaveAttribute("data-annex", "1");
  // a window over the notebook, dimmed behind it
  await expect(page.getByTestId("annex-backdrop")).toBeVisible();
  const win = await frame(page).locator(":scope > svg.board").boundingBox();
  const all = await frame(page).boundingBox();
  expect(win!.width / all!.width).toBeGreaterThan(0.8); // S13zc: ≈ 85 %
  expect(win!.width / all!.width).toBeLessThan(0.9);
  await page.screenshot({ path: "e2e/captures/s13q-annexe-fenetre.png" });
  await expect(page.locator('[data-action="close-annex"]')).toBeVisible();
  const t0 = Date.now();
  await page.keyboard.press("Escape");
  await expect(frame(page)).toHaveAttribute("data-annex", "0", { timeout: 1_000 });
  await expect(frame(page)).not.toHaveAttribute("data-step", "q1", { timeout: 1_000 });
  console.log(`page closed in ${Date.now() - t0} ms`);
  await expect(page.getByTestId("annex-backdrop")).toHaveCount(0);
  // the page is kept in « Tes questions »
  await expect(page.getByTestId("annex-stack")).toContainText("Tes questions (1)");
  await expect(page.getByTestId("live-stop")).toHaveCount(0);
});

test("S13q: the cross closes a page still written: its mini-step is cancelled, the lesson goes on", async ({ page }) => {
  const raw = await reservoir(page);
  await fakeFil(page, { raw, forme: "tableau", voice: 1, miniHold: true });
  await page.goto("/lecon/nouvelle?enonce=x&vitesse=10&deroule=expose");
  await expect(frame(page)).toBeVisible({ timeout: 60_000 });
  await begin(page);
  await ask(page);
  await expect(page.getByTestId("annex-pending")).toBeVisible({ timeout: 30_000 });
  await page.locator('[data-action="close-annex"]').click();
  await expect(page.getByTestId("annex-pending")).toHaveCount(0, { timeout: 1_000 });
  await expect.poll(async () => (await calls(page)).some((c) => c.kind === "annuler"), { timeout: 5_000 }).toBe(true);
  await expect(frame(page)).toHaveAttribute("data-step", "s2", { timeout: 120_000 });
  await expect(page.getByTestId("live-stop")).toHaveCount(0);
});
