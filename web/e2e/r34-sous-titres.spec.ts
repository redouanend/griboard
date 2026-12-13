// R34 (essai du 13/12, point 3): the karaoke subtitle of the lesson (« Sous-titres » on, the
// default) under every beat the tutor says, not only at Gribou's questions. Fake API in the
// browser (no model called), each beat said 2 s.
import { expect, test, type Page } from "@playwright/test";

import { begin, fakeFil, reservoir } from "./fil-fake";

const frame = (page: Page) => page.locator(".lesson-frame");

test("R34: the subtitle shows the tutor's beats of the lesson", async ({ page }) => {
  test.setTimeout(240_000);
  await fakeFil(page, { raw: await reservoir(page), voice: 2 });
  await page.goto("/lecon/nouvelle?enonce=x&deroule=expose");
  await expect(frame(page)).toBeVisible({ timeout: 60_000 });
  await begin(page);
  // step 1 (an explanation, no question): its beats with their subtitle
  await expect(page.getByTestId("step-label")).toContainText("1", { timeout: 60_000 });
  await expect(page.getByTestId("subtitle")).toBeVisible({ timeout: 30_000 });
});

test("R34: the subtitle of the lesson in the « parole » path, mode « Je participe »", async ({ page }) => {
  test.setTimeout(240_000);
  await fakeFil(page, { raw: await reservoir(page), voice: 2, session: { intervention: "parole" } });
  await page.goto("/lecon/nouvelle?enonce=x");
  await expect(frame(page)).toBeVisible({ timeout: 60_000 });
  await begin(page);
  await expect(page.getByTestId("step-label")).toContainText("1", { timeout: 60_000 });
  await expect(page.getByTestId("subtitle")).toBeVisible({ timeout: 30_000 });
  const box = await page.getByTestId("subtitle").boundingBox();
  expect(box && box.height > 0).toBe(true);
  // after the first question (Gribou's bubble), the tutor's beats have their subtitle again
  await expect(page.locator('[data-testid="answer-bar"]')).toBeVisible({ timeout: 120_000 });
  await page.getByTestId("answer-bar").locator("input").fill("je sais pas");
  await page.getByTestId("answer-bar").locator('[data-action="send"]').click();
  await expect(page.getByTestId("subtitle")).toBeVisible({ timeout: 60_000 });
});
