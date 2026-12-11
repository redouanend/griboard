// R17 (trial of 10/12, feedback 90): the step-by-step mode, visible: a « Pas à pas » button in
// the top bar beside « Je participe / J'écoute », pressed while the mode is on; it and the box
// of the settings follow each other (one value), with the notice of the other settings. The
// calls to the API that writes the lesson are simulated in the browser (fil-fake.ts).
import { expect, test, type Page } from "@playwright/test";

import { begin, fakeFil, reservoir } from "./fil-fake";
import { openMore } from "./more";

test.use({ viewport: { width: 1280, height: 720 } });
const frame = (page: Page) => page.locator(".lesson-frame");

test("« Pas à pas » in the top bar, pressed with the mode, the same as the settings' box", async ({ page }) => {
  await fakeFil(page, { raw: await reservoir(page) });
  await page.goto("/lecon/nouvelle?enonce=x&vitesse=10");
  await expect(frame(page)).toBeVisible({ timeout: 60_000 });
  await begin(page);
  const bar = page.locator(".chrome-pill.top-right");
  await expect(bar.locator(".fil-mode")).toBeVisible();
  const button = bar.locator('[data-action="step-mode"]');
  await expect(button).toHaveText("Pas à pas");
  await expect(button).toHaveAttribute("aria-pressed", "false");
  // on: pressed, the notice of the settings
  await button.click();
  await expect(button).toHaveAttribute("aria-pressed", "true");
  await expect(page.getByTestId("setting-notice")).toHaveText("Pas à pas : dès le prochain temps");
  // the box of the settings follows
  await openMore(page);
  await page.locator('#lesson-more [aria-label="Réglages"]').click();
  const box = page.locator("aside.panel.settings label.check", { hasText: "Pas à pas" }).locator("input");
  await expect(box).toBeChecked();
  // the box changed: the button follows
  await box.uncheck();
  await expect(button).toHaveAttribute("aria-pressed", "false");
  await expect(page.getByTestId("setting-notice")).toHaveText("Lecture continue : dès maintenant");
  await box.check();
  await expect(button).toHaveAttribute("aria-pressed", "true");
  await button.click();
  await expect(box).not.toBeChecked();
});
