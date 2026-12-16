import { expect, test, type Page } from "@playwright/test";

import { eraseAccount, signIn } from "./compte";
import { begin, calls, fakeFil, reservoir, type Raw } from "./fil-fake";
import { openMore } from "./more";

// B0e: the legal pages (linked from the foot of the home page and from the offers), the account
// from the first click (the request kept during the simulated Google sign-in, the lesson starts
// at the return), the box of the CGU, /connexion without a link, the « Compte » button,
// « Signaler un problème » (sent, listed on /admin) and the check after a slow start.
// Simulated API with a SQLite file (Google, e-mails, Stripe simulated), fake fil.

test.use({ viewport: { width: 1280, height: 720 } });

const STATEMENT = "Un réservoir conique se remplit à 2 m³/min. À quelle vitesse monte l'eau ?";
const BOARDS_KEY = "griboard.tableaux";

/** The lesson of two steps (to reach the end card quickly). */
async function short(page: Page): Promise<Raw> {
  const raw = await reservoir(page);
  const steps = raw.steps.slice(0, 2);
  const ids = new Set(steps.map((s) => s.id));
  return { ...raw, header: { ...raw.header, plan: raw.header.plan.filter((s) => ids.has(s.id)) }, steps };
}

test("B0e: the legal pages, linked from the home page and the offers; the draft banner in developer mode", async ({ page }) => {
  await page.goto("/");
  const foot = page.getByTestId("legal-footer");
  for (const [doc, title] of [["mentions-legales", "Mentions légales"], ["cgu", "Conditions générales d'utilisation"], ["cgv", "Conditions générales de vente"], ["confidentialite", "Politique de confidentialité"]]) {
    await page.goto("/");
    await foot.locator(`[data-legal="${doc}"]`).click();
    await expect(page).toHaveURL(new RegExp(`/${doc}$`));
    await expect(page.getByTestId("legal-page")).toHaveAttribute("data-doc", doc);
    await expect(page.getByRole("heading", { level: 1 })).toContainText(title);
    await expect(page.getByTestId("legal-draft")).toHaveCount(0); // never for the students
  }
  await page.goto("/mentions-legales?dev=1");
  await expect(page.getByTestId("legal-draft")).toContainText("Brouillon à faire relire");
  await expect(page.locator("main")).toContainText("SIREN 131 805 814"); // the facts of the API
  await page.goto("/confidentialite");
  await expect(page.getByTestId("legal-processors")).toContainText("Mistral AI");
  await expect(page.getByTestId("legal-cookies")).toContainText("gb_session");
  await page.screenshot({ path: "e2e/captures/b0e-confidentialite.png", fullPage: true });
  // the offers: CGV and privacy policy, the CGV box
  await page.goto("/");
  await page.locator('[data-action="major-open"]').first().click();
  const major = page.getByTestId("major-dialog");
  await expect(major.locator('a[data-legal="cgv"]')).toHaveAttribute("href", "/cgv");
  await expect(major.locator('a[data-legal="confidentialite"]')).toHaveAttribute("href", "/confidentialite");
  await expect(major.getByTestId("major-terms")).toContainText("15 ans ou plus");
});

test("B0e: « Allons au tableau » without an account: the account first, the lesson at the return", async ({ page, context }) => {
  await context.clearCookies();
  await eraseAccount(page, "eleve-e2e@exemple.fr"); // B0g: a first sign-in (the first name asked)
  const raw = await reservoir(page);
  await fakeFil(page, { raw });
  await page.goto("/");
  await expect(page.getByTestId("time-pill").first()).toContainText("30 min de tableau offertes", { timeout: 30_000 });
  await page.locator("#home-ask").fill(STATEMENT);
  await page.locator('[data-action="home-start"]').click();
  const dialog = page.getByTestId("account-dialog");
  await expect(dialog).toHaveAttribute("data-reason", "depart");
  await expect(dialog.getByRole("heading")).toHaveText("Crée ton compte pour aller au tableau");
  await expect(page).toHaveURL(/\/$/); // no lesson yet
  // Google first; the CGU box is required (B0g: no age any more)
  const google = dialog.locator('[data-action="account-google"]');
  await expect(google).toHaveText("Continuer avec Google");
  await google.click();
  await expect(dialog.getByTestId("account-note")).toContainText("conditions d'utilisation");
  await dialog.locator('[data-field="cgu"]').check();
  await page.screenshot({ path: "e2e/captures/b0e-compte-depart.png" });
  await expect(dialog.locator('[data-field="age"]')).toHaveCount(0); // B0g: the box alone
  await google.click();
  // B0g: back from Google, the first name first (prefilled with Google's), then the lesson
  const named = page.getByTestId("first-name-dialog");
  await expect(named.locator('[data-field="prenom"]')).toHaveValue("Léa", { timeout: 30_000 });
  await expect(page).toHaveURL(/\/(\?.*)?$/); // the lesson waits for it
  await named.locator('[data-field="prenom"]').fill("Noé");
  await named.locator('[data-action="first-name-save"]').click();
  // back from the (simulated) Google: the request kept, the lesson starts on its own
  await page.waitForURL(/\/lecon\/nouvelle\?.*enonce=/, { timeout: 30_000 });
  expect(new URL(page.url()).searchParams.get("enonce")).toBe(STATEMENT);
  await page.locator('[data-action="tutor-go"]').click();
  await expect.poll(async () => (await calls(page)).find((c) => c.kind === "start")?.prenom).toBe("Noé"); // « Bonjour Noé ! »
  await begin(page);
  await expect(page.locator(".lesson-frame")).toBeVisible({ timeout: 60_000 });
  // no account window in the lesson any more (B0a's 10 minutes are gone)
  await page.waitForTimeout(1500);
  await expect(dialog).toHaveCount(0);
  // the board is on the server (the browser's copy erased)
  await page.goto("/tableaux");
  await expect(page.getByTestId("keep-boards")).toHaveAttribute("data-connecte", "1");
  await page.evaluate((k) => window.localStorage.removeItem(k), BOARDS_KEY);
  await page.reload();
  await expect(page.locator('.boards-card[data-board="t1"]')).toContainText(raw.header.title);
  // the « Compte » button: the e-mail, the settings, « Se déconnecter »
  const button = page.locator('[data-action="account-button"]');
  await expect(button).toHaveAttribute("data-connecte", "1");
  await button.click();
  await expect(page.getByTestId("account-menu-email")).toContainText("@exemple.fr");
  await expect(page.locator('[data-action="account-settings"]')).toHaveAttribute("href", "/compte");
  await expect(page.getByTestId("time-pill").first()).not.toContainText("offertes");
  await page.locator('[data-action="account-menu-signout"]').click();
  await expect(button).toHaveAttribute("data-connecte", "0");
  // B0g (test of 10/12): the time pill reads the balance again at once
  await expect(page.getByTestId("time-pill").first()).toContainText("30 min de tableau offertes");
  await button.click();
  await expect(page.getByTestId("account-dialog")).toHaveAttribute("data-reason", "reglages");
});

test("B0e: a dropped file is kept during the sign-in", async ({ page, context }) => {
  await context.clearCookies();
  await page.goto("/");
  await page.locator('[data-action="file-pick"]').setInputFiles({ name: "exercice.png", mimeType: "image/png", buffer: Buffer.from("x") });
  await page.locator('[data-action="home-start"]').click();
  await expect(page.getByTestId("account-dialog")).toHaveAttribute("data-reason", "depart");
  // a return without an account (e.g. Google cancelled): the request is back in the form
  await page.goto("/?reprendre=1&compte=annule");
  await expect(page.getByTestId("home-file")).toContainText("exercice.png");
  await expect(page.getByTestId("home-error")).toContainText("Connexion annulée");
  await expect(page).toHaveURL(/\/$/);
});

test("B0e: no lesson started without an account, even by its address", async ({ page, context }) => {
  await context.clearCookies();
  await page.goto("/lecon/nouvelle?enonce=x");
  await expect(page.getByTestId("live-guard")).toHaveAttribute("data-guard", "compte", { timeout: 30_000 });
  await expect(page.getByTestId("account-dialog")).toHaveAttribute("data-reason", "depart");
});

test("B0e: /connexion without a link offers Google and the e-mail", async ({ page, context }) => {
  await context.clearCookies();
  await page.goto("/connexion");
  const form = page.getByTestId("connexion-form");
  await expect(form.locator('[data-action="account-google"]')).toBeVisible();
  await expect(form.locator('[data-action="account-email"]')).toBeVisible();
  await expect(page.getByTestId("magic-link")).toHaveCount(0);
  await page.screenshot({ path: "e2e/captures/b0e-connexion.png" });
  await page.goto("/connexion?jeton=x");
  await expect(page.locator('[data-action="magic-link"]')).toHaveText("Me connecter");
});

test("B0e: « Signaler un problème » from the menu and the end card, listed on /admin", async ({ page, context }) => {
  await context.clearCookies();
  const email = await signIn(page);
  await fakeFil(page, { raw: await short(page), id: `b0e${Date.now()}` });
  await page.goto("/lecon/nouvelle?enonce=x&vitesse=10");
  await expect(page.locator(".lesson-frame")).toBeVisible({ timeout: 60_000 });
  await begin(page);
  await openMore(page);
  await page.locator('[data-action="more-report"]').click();
  const panel = page.getByTestId("report-panel");
  await panel.locator('[data-report="choquant"]').check();
  await panel.locator('[data-field="report-text"]').fill("Une phrase déplacée à l'étape 1.");
  await panel.locator('[data-action="report-send"]').click();
  await expect(panel.getByTestId("report-sent")).toContainText("Merci");
  await panel.getByRole("button", { name: "Fermer" }).click();
  // the end card has it too
  await expect(page.getByTestId("end-card")).toBeVisible({ timeout: 90_000 });
  await page.locator('[data-action="end-report"]').click();
  const second = page.getByTestId("report-panel");
  await second.locator('[data-report="bug"]').check();
  await second.locator('[data-field="report-text"]').fill("Le dessin déborde.");
  await second.locator('[data-action="report-send"]').click();
  await expect(second.getByTestId("report-sent")).toBeVisible();
  await page.screenshot({ path: "e2e/captures/b0e-signalement.png" });
  // /admin: the reports, with the lesson, its board and its step
  await context.clearCookies();
  await signIn(page, "admin-e2e@exemple.fr");
  await page.goto("/admin");
  const list = page.getByTestId("admin-reports");
  await expect(list).toContainText("Une phrase déplacée à l'étape 1.");
  await expect(list).toContainText("Le dessin déborde.");
  await expect(list).toContainText(email);
  await expect(list.locator('[data-report="choquant"]').first()).toContainText("Contenu choquant");
});

test("B0e: a slow database at the start: no minutes left, the lesson stops with the usual card", async ({ page, context }) => {
  await context.clearCookies();
  await signIn(page);
  await fakeFil(page, { raw: await reservoir(page), id: `b0elent${Date.now()}`, session: { controle: "differe" } });
  let asked = 0;
  await page.route(/\/api\/temps\/lecon\/[^/]+\/controle$/, (route) => {
    asked += 1;
    return route.fulfill({ json: asked < 2 ? { pret: false, arret: null } : { pret: true, arret: { code: "solde", detail: "Tu as utilisé tes minutes de leçon." } } });
  });
  await page.goto("/lecon/nouvelle?enonce=x");
  await expect(page.getByTestId("live-guard")).toHaveAttribute("data-guard", "solde", { timeout: 30_000 });
  await expect(page.getByTestId("major-dialog")).toBeVisible();
  await expect(page.locator(".lesson-frame")).toHaveCount(0);
});
