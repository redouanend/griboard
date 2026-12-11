// R17 (trial of 10/12, feedback 90), then A1 (DECISIONS 11/12 03 h 05): the « Pas à pas »
// button is gone from the top bar (« Je participe » stops at each question); « Chaque phrase
// attend Suivant » stays a setting, with the notice of the other settings. The calls to the
// API that writes the lesson are simulated in the browser (fil-fake.ts).
import { expect, test, type Page } from "@playwright/test";

import { begin, fakeFil, reservoir } from "./fil-fake";
import { openMore } from "./more";

test.use({ viewport: { width: 1280, height: 720 } });
const frame = (page: Page) => page.locator(".lesson-frame");

test("no « Pas à pas » in the top bar; « Chaque phrase attend Suivant » in the settings", async ({ page }) => {
  await fakeFil(page, { raw: await reservoir(page) });
  await page.goto("/lecon/nouvelle?enonce=x&vitesse=10");
  await expect(frame(page)).toBeVisible({ timeout: 60_000 });
  await begin(page);
  const bar = page.locator(".chrome-pill.top-right");
  await expect(bar.locator(".fil-mode")).toBeVisible();
  await expect(bar.locator('[data-action="step-mode"]')).toHaveCount(0);
  await openMore(page);
  await page.locator('#lesson-more [aria-label="Réglages"]').click();
  const box = page.locator("aside.panel.settings label.check", { hasText: "Chaque phrase attend « Suivant »" }).locator("input");
  await expect(box).not.toBeChecked();
  await box.check();
  await expect(page.getByTestId("setting-notice")).toHaveText("Chaque phrase attend « Suivant » : dès le prochain temps");
  await box.uncheck();
  await expect(page.getByTestId("setting-notice")).toHaveText("Lecture continue : dès maintenant");
});
