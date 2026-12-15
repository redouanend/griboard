import { expect, test, type Page } from "@playwright/test";

import { billingOf, DEFAULT_GRID, euros } from "../src/lib/offers/offers";

import { signIn } from "./compte";

// B0h: the grid read from the API (« Passer à Major », the CGV), the simulated customer portal
// (STRIPE_PROVIDER=fake: cancel at the end of the period, reactivate, the bills; never a call
// to Stripe) and the full /admin page (reserved to ADMIN_EMAILS, sort and search).

test.use({ viewport: { width: 1280, height: 800 } });

const csrf = async (page: Page) => (await page.context().cookies()).find((c) => c.name === "gb_csrf")?.value ?? "";

/** Buys `offer` through the simulated Checkout (the signed events of a real payment). */
async function buy(page: Page, offer: string): Promise<void> {
  const res = await page.request.post("/api/paiement/checkout", { data: { offre: offer, cgv: true, suite: "/compte" }, headers: { "X-CSRF-Token": await csrf(page) } });
  expect(res.ok()).toBe(true);
  const url = new URL(((await res.json()) as { url: string }).url);
  const paid = await page.request.get(url.pathname, { maxRedirects: 0 });
  expect(paid.status()).toBe(303);
}

test("B0h: the grid of the API in « Passer à Major » and the CGV", async ({ page }) => {
  await page.goto("/");
  await page.locator('[data-action="major-open"]').first().click();
  const major = page.getByTestId("major-dialog");
  const offer = (id: string) => DEFAULT_GRID.offres.find((o) => o.id === id)!;
  await expect(major.locator('[data-offer="plus_mensuel"] .major-price')).toHaveText(`${euros(offer("plus_mensuel").cents)} /mois`);
  await expect(major.locator('[data-offer="plus_mensuel"] .major-billing')).toHaveText(billingOf(offer("plus_mensuel")));
  await expect(major.locator('[data-offer="pass"] .major-price')).toHaveText(euros(offer("pass").cents));
  await page.goto("/cgv");
  const body = page.getByTestId("legal-page");
  await expect(body).toContainText(`Plus : ${offer("plus_mensuel").minutes} minutes par mois`);
  await expect(body).toContainText(`${offer("essentiel_mensuel").minutes} minutes par mois`);
});

test("B0h: the simulated portal, then /admin", async ({ page, context }) => {
  await context.clearCookies();
  const email = await signIn(page);
  await buy(page, "plus_mensuel");
  // « Gérer mon abonnement » opens the simulated portal (feedback 27)
  await page.goto("/compte");
  await expect(page.getByTestId("account-offer")).toContainText("payée jusqu'au", { timeout: 30_000 });
  await page.locator('[data-action="account-portal"]').click();
  await page.waitForURL(/\/api\/paiement\/portail-simule\//, { timeout: 30_000 });
  const state = page.getByTestId("portail-etat");
  await expect(state).toContainText("se renouvelle le");
  await expect(page.getByTestId("portail-factures")).toContainText("12,99 €");
  await page.locator('[data-action="portail-resilier"]').click();
  await expect(state).toContainText("prend fin le");
  await page.screenshot({ path: "e2e/captures/b0h-portail.png" });
  await page.locator('[data-action="portail-retour"]').click();
  await page.waitForURL(/\/compte/);
  await expect(page.getByTestId("account-offer")).toContainText("résiliée, prend fin le", { timeout: 30_000 });

  // a student never sees /admin
  await page.goto("/admin");
  await expect(page.getByTestId("admin-refused")).toHaveText("Page réservée.");

  // the admin: the student, its offer, its cancellation, the revenue
  await context.clearCookies();
  await signIn(page, "admin-e2e@exemple.fr");
  // A1: an admin's minutes are not limited: « ∞ admin », never « Passer à Major »
  await page.goto("/");
  const pill = page.getByTestId("time-pill").first();
  await expect(pill).toContainText("∞ admin", { timeout: 30_000 });
  await expect(pill).toHaveAttribute("data-admin", "1");
  await expect(pill.locator('[data-action="major-open"]')).toHaveCount(0);
  await page.goto("/admin");
  const board = page.getByTestId("admin-board");
  await expect(board).toBeVisible({ timeout: 30_000 });
  // T2: the e2e base keeps the payments of other runs and files (b0c): a revenue, never 0
  await expect(page.getByTestId("admin-revenue")).toHaveText(/net(?!0,00)\d+,\d\d €/);
  await expect(page.getByTestId("admin-per-minute")).toContainText("Coût par minute décomptée");
  // R22: nothing while all is well; a provider out of credit (simulated answer): its tile
  await expect(page.getByTestId("admin-credit")).toHaveCount(0);
  await page.route("**/admin/tableau", async (route) => {
    const answer = await route.fetch();
    const body = await answer.json();
    await route.fulfill({ response: answer, json: { ...body, credit_epuise: [{ fournisseur: "gemini", refus: "2026-12-11T13:32:00+00:00" }] } });
  });
  await page.reload();
  await expect(page.getByTestId("admin-credit")).toContainText("Crédit épuisé chez gemini · refus à 14:32");
  await page.unroute("**/admin/tableau");
  // P1: the costs followed, today and over 7 days (read from the journals)
  const follow = page.getByTestId("admin-follow");
  await expect(follow).toContainText("7 derniers jours");
  await expect(follow.locator('[data-row="escalade"]')).toContainText("Étapes passées à Sonnet");
  await expect(follow.locator('[data-row="cache"]')).toContainText("servies par le cache");
  await expect(follow.locator('[data-row="minute"]')).toContainText("minute de leçon");
  // A1: the admin's row is marked « admin »
  await page.getByTestId("admin-search").fill("admin-e2e@exemple.fr");
  await expect(page.getByTestId("admin-students").locator('[data-field="admin"]').first()).toHaveText(/admin/);
  await page.getByTestId("admin-search").fill(email);
  const rows = page.getByTestId("admin-students").locator("tbody tr");
  await expect(rows).toHaveCount(1);
  await expect(rows.first().locator('[data-field="offre"]')).toContainText("Plus mensuel");
  await expect(rows.first().locator('[data-field="resiliation"]')).toContainText("résiliation prévue");
  await expect(rows.first().locator('[data-field="ca"]')).toHaveText("12,99 €");
  // sort: the click on a column turns the order
  await page.getByTestId("admin-search").fill("");
  await page.locator('[data-sort="email"]').click();
  await expect(page.locator('th[aria-sort="ascending"] [data-sort="email"]')).toHaveCount(1);
  await page.screenshot({ path: "e2e/captures/b0h-admin.png", fullPage: true });
  // the portal again: reactivated, the admin sees it
  await context.clearCookies();
  await signIn(page, email, false);
  const portal = await page.request.post("/api/paiement/portail", { data: { suite: "/compte" }, headers: { "X-CSRF-Token": await csrf(page) } });
  await page.goto(new URL(((await portal.json()) as { url: string }).url).pathname);
  await page.locator('[data-action="portail-reactiver"]').click();
  await expect(page.getByTestId("portail-etat")).toContainText("se renouvelle le");
  // the test account erased (the SQLite file of the e2e is kept between runs)
  const erased = await page.request.post("/api/compte/effacer", { data: { confirmer: true }, headers: { "X-CSRF-Token": await csrf(page) } });
  expect(erased.ok()).toBe(true);
});
