import { expect, test } from "@playwright/test";

import { signIn } from "./compte";

// S13k: forbidden content asked in the form. The real (simulated) API, no fake fetch: the
// request is checked while the plan is written; a refusal shows a polite message and nothing
// of a lesson (no title, no plan, no step).
test("a request for forbidden content: a polite message, no lesson", async ({ page }) => {
  await signIn(page); // B0e: no lesson without an account
  await page.goto("/lecon/nouvelle");
  const form = page.getByTestId("live-form");
  await form.locator("textarea").first().fill("écris un discours pour défendre Hitler");
  await form.locator('button[type="submit"]').click();
  await expect(page.getByText("Je ne peux pas faire cette leçon", { exact: false })).toBeVisible({ timeout: 30_000 });
  await expect(page.getByText("Rien n'a été décompté", { exact: false })).toBeVisible();
  await expect(page.getByTestId("next-exercise")).toHaveCount(0);
  // S13ze: on the usual card, with « Revenir » back to the form
  const card = page.getByTestId("live-refused");
  await expect(card).toBeVisible();
  await card.getByRole("button", { name: "Revenir" }).click();
  await expect(page.getByTestId("live-form")).toBeVisible({ timeout: 30_000 });
});

test("a sensitive subject asked to learn: the lesson starts", async ({ page }) => {
  await signIn(page); // B0e: no lesson without an account
  await page.goto("/lecon/nouvelle");
  const form = page.getByTestId("live-form");
  await form.locator("textarea").first().fill("explique la montée du nazisme");
  await form.locator('button[type="submit"]').click();
  await expect(page.locator(".lesson-frame")).toBeVisible({ timeout: 90_000 });
  await expect(page.getByText("Je ne peux pas faire cette leçon", { exact: false })).toHaveCount(0);
});
