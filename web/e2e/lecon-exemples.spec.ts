// The 5 examples play to the end on /lecon/<example> (every solution shown), light on a
// computer and dark on a phone in landscape. Capture of the end: e2e/captures/lecon-fin-*.png.
import { expect, test, type Page } from "@playwright/test";

import { EXAMPLES } from "../src/lib/lesson/examples";

async function playToEnd(page: Page) {
  const frame = page.locator(".lesson-frame");
  await page.locator('[data-action="start"]').click();
  for (let guard = 0; guard < 60; guard++) {
    await expect(frame).toHaveAttribute("data-status", /ended|waiting/, { timeout: 120_000 });
    if ((await frame.getAttribute("data-status")) === "ended") return;
    const choice = page.locator("[data-choice]").first();
    if (await choice.count()) await choice.click();
    await page.locator('[data-action="solution"]').click();
  }
}

for (const example of EXAMPLES) {
  test(`${example} · ordinateur clair`, async ({ page }) => {
    await page.setViewportSize({ width: 1280, height: 720 });
    await page.goto(`/lecon/${example}?vitesse=25`);
    await expect(page.locator(".lesson-frame")).toBeVisible({ timeout: 60_000 });
    await playToEnd(page);
    await expect(page.locator(".lesson-frame")).toHaveAttribute("data-status", "ended");
    await page.screenshot({ path: `e2e/captures/lecon-fin-${example}-clair.png` });
  });

  test(`${example} · téléphone paysage sombre`, async ({ page }) => {
    await page.setViewportSize({ width: 844, height: 390 });
    await page.emulateMedia({ colorScheme: "dark" });
    await page.goto(`/lecon/${example}?vitesse=25`);
    await expect(page.locator(".lesson-frame")).toBeVisible({ timeout: 60_000 });
    await playToEnd(page);
    await expect(page.locator(".lesson-frame")).toHaveAttribute("data-status", "ended");
    await page.screenshot({ path: `e2e/captures/lecon-fin-${example}-telephone-sombre.png` });
  });
}
