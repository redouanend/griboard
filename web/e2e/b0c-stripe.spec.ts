import { expect, test, type Page } from "@playwright/test";

import { MONTH_MINUTES } from "../src/lib/offers/offers";

// B0c: « Passer à Major » -> the simulated Checkout (STRIPE_PROVIDER=fake: never a call to
// Stripe; its page sends the signed events of a real payment to the API's webhook) -> back on
// the site -> the minutes of the offer in the time pill. The account of the fake Google sign-in
// (eleve-e2e@exemple.fr) is erased first: the SQLite file of the e2e is kept between runs.

test.use({ viewport: { width: 1280, height: 720 } });

const csrf = (page: Page) => page.evaluate(() => decodeURIComponent(document.cookie.match(/(?:^|; )gb_csrf=([^;]*)/)?.[1] ?? ""));

async function eraseTheTestAccount(page: Page): Promise<void> {
  await page.goto("/api/auth/google?cgu=1&next=/");
  await page.waitForURL(/compte=ok/, { timeout: 30_000 });
  const token = await csrf(page);
  const erased = await page.evaluate(async (t) => (await fetch("/api/compte/effacer", { method: "POST", headers: { "X-CSRF-Token": t, "Content-Type": "application/json" }, body: JSON.stringify({ confirmer: true }) })).status, token);
  expect(erased).toBe(200);
  await page.context().clearCookies();
}

test("B0c: « Passer à Major » -> Checkout simulé -> retour -> minutes visibles", async ({ page }) => {
  await eraseTheTestAccount(page);
  await page.goto("/");
  await expect(page.getByTestId("time-pill").first()).toHaveAttribute("data-minutes", "30", { timeout: 30_000 }); // B0e: what an account gets
  // without an account: the account first
  await page.locator('[data-action="major-open"]').first().click();
  const major = page.getByTestId("major-dialog");
  await expect(major.getByTestId("major-vat")).toContainText("TVA non applicable, art. 293 B du CGI");
  await major.locator('[data-offer="plus_mensuel"] [data-action="major-choose"]').click();
  const account = page.getByTestId("account-dialog");
  await expect(account).toHaveAttribute("data-reason", "payer");
  await account.locator('[data-field="cgu"]').check(); // B0e
  await account.locator('[data-action="account-google"]').click();
  await page.waitForURL(/compte=ok/, { timeout: 30_000 });
  // B0g: a new account says its first name once (prefilled by Google)
  await page.getByTestId("first-name-dialog").locator('[data-action="first-name-save"]').click();
  await expect(page.getByTestId("first-name-dialog")).toHaveCount(0);
  await expect(page.getByTestId("time-pill").first()).toHaveAttribute("data-plan", "gratuit", { timeout: 30_000 });
  // signed in: « Passer à Major » goes to the Checkout, which comes back to the site
  await page.locator('[data-action="major-open"]').first().click();
  await page.getByTestId("major-dialog").locator('[data-action="major-cgv"]').check(); // B0e: the CGV box
  await page.getByTestId("major-dialog").locator('[data-offer="plus_mensuel"] [data-action="major-choose"]').click();
  await expect(page.getByTestId("payment-note")).toHaveText("Merci ! Ton offre Major est active.", { timeout: 30_000 });
  const pill = page.getByTestId("time-pill").first();
  await expect(pill).toHaveAttribute("data-plan", "abonne");
  await expect(pill).toHaveAttribute("data-minutes", String(MONTH_MINUTES)); // B0h: the grid
  await expect(pill).toContainText(`${MONTH_MINUTES} min de tableau`);
  await expect(page.locator('[data-action="major-open"]')).toHaveCount(0);
  await page.screenshot({ path: "e2e/captures/b0c-retour.png" });
  // the account says it (settings: « Gérer mon abonnement »)
  const me = await page.evaluate(async () => (await (await fetch("/api/auth/moi", { cache: "no-store" })).json()) as { paiement?: { offre: string; gerer: boolean } });
  expect(me.paiement).toMatchObject({ offre: "plus_mensuel", gerer: true });
  // a second subscription is refused (it is changed in the portal)
  const again = await page.evaluate(async (t) => (await fetch("/api/paiement/checkout", { method: "POST", headers: { "X-CSRF-Token": t, "Content-Type": "application/json" }, body: JSON.stringify({ offre: "plus_annuel", cgv: true }) })).status, await csrf(page));
  expect(again).toBe(409);
  await eraseTheTestAccount(page); // the next run starts clean
});
