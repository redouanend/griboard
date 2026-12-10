import { expect, test } from "@playwright/test";

// B0a: the account window on « Mes tableaux » and on paying. B0e: the account from the first
// click (no lesson without one) and the board on the server: e2e/b0e-legal.spec.ts.
test("B0a: without an account, « Mes tableaux » and paying ask one", async ({ page, context }) => {
  await context.clearCookies();
  await page.goto("/tableaux");
  await expect(page.getByTestId("keep-boards")).toContainText("dans ce navigateur seulement");
  await page.locator('[data-action="keep-boards"]').click();
  await expect(page.getByTestId("account-dialog")).toHaveAttribute("data-reason", "tableaux");
  await page.keyboard.press("Escape");
  await expect(page.getByTestId("account-dialog")).toHaveCount(0);
  await page.goto("/");
  await page.locator('[data-action="major-open"]').first().click();
  await page.getByTestId("major-dialog").locator('[data-offer="plus_mensuel"] button').click();
  await expect(page.getByTestId("account-dialog")).toHaveAttribute("data-reason", "payer");
});
