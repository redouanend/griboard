// R6: the lesson's top bar (points 52 and 53 of the test of 10/12). Run alone,
// `npx playwright test e2e/r6.spec.ts` (API simulated: nothing paid). The example « cone-cahier »
// has the layout of a lesson « au fil » (the « cahier » and its top bar).
import { expect, test } from "@playwright/test";

test("R6 (53): full screen is in the top bar, not hidden in « … »", async ({ page }) => {
  await page.goto("/lecon/cone-cahier");
  await expect(page.locator(".lesson-frame")).toBeVisible({ timeout: 60_000 });
  const fs = page.locator('header [data-action="fullscreen"]');
  await expect(fs).toBeVisible();
  await expect(fs).toHaveAttribute("aria-label", "Plein écran");
  await expect(page.getByTestId("more-menu").getByText("Plein écran")).toHaveCount(0);
});

test("R6 (52): a speed kept without the student's choice gives a lesson at 1×; his choice stays", async ({ page }) => {
  await page.addInitScript(() => {
    if (sessionStorage.getItem("r6-set")) return;
    sessionStorage.setItem("r6-set", "1");
    // before R6, « ralentir » said aloud was saved like this
    window.localStorage.setItem("griboard.reglages", JSON.stringify({ v: 2, speed: 0.75 }));
  });
  await page.goto("/lecon/cone-cahier");
  const speed = page.locator('[data-action="speed"]');
  await expect(speed).toHaveText("1×", { timeout: 60_000 });
  await speed.click(); // the student's own choice: kept for the next lesson
  await expect(speed).toHaveText("1,25×");
  await page.reload();
  await expect(page.locator('[data-action="speed"]')).toHaveText("1,25×", { timeout: 60_000 });
});
