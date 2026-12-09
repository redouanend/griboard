// The 5 examples play to the end on /lecon/<example> (every solution shown), light on a
// computer and dark on a phone in landscape. Capture of the end: e2e/captures/lecon-fin-*.png.
import { expect, test, type Page } from "@playwright/test";

import { EXAMPLES } from "../src/lib/lesson/examples";

async function playToEnd(page: Page) {
  const frame = page.locator(".lesson-frame");
  await expect(page.locator(".lesson-frame[data-started]")).toBeVisible({ timeout: 60_000 }); // starts by itself
  for (let guard = 0; guard < 60; guard++) {
    await expect(frame).toHaveAttribute("data-status", /ended|waiting/, { timeout: 120_000 });
    if ((await frame.getAttribute("data-status")) === "ended") return expectCleanEnd(page);
    const choice = page.locator("[data-choice]").first();
    if (await choice.count()) await choice.click();
    await page.locator('[data-action="solution"]').click();
  }
}

/** End of the lesson (S07c): no "À toi" box left (the last step is over, as the validator
 * replays it) and every sticky note folded. */
async function expectCleanEnd(page: Page) {
  await expect(page.locator('[data-el^="ask:"]')).toHaveCount(0);
  await expect(page.locator("[data-note-open]")).toHaveCount(0);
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
