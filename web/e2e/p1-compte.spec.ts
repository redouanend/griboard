// P1: « Mon compte » in cards (mock-up of 15/12) and « ← Retour » on the pages. Simulated API
// (fake Google, no payment); captures in docs/recette/p1/ (not committed).
import { expect, test, type Page } from "@playwright/test";

import { signIn } from "./compte";

const SHOTS = "../docs/recette/p1";

async function csrf(page: Page): Promise<string> {
  return (await page.context().cookies()).find((c) => c.name === "gb_csrf")?.value ?? "";
}

async function board(page: Page, id: string, title: string, minutesAgo: number): Promise<void> {
  const date = new Date(Date.now() - minutesAgo * 60_000).toISOString();
  const res = await page.request.put(`/api/tableaux/${id}`, {
    data: { id, title, mode: "exercise", subject: "maths", date, state: "terminee", query: `enonce=${encodeURIComponent(title)}` },
    headers: { "X-CSRF-Token": await csrf(page) },
  });
  expect(res.ok()).toBe(true);
}

test("P1: the cards, the way back to the previous page, the mode kept", async ({ page }) => {
  await signIn(page);
  await board(page, "p1a", "Chute libre", 30);
  await board(page, "p1b", "Circulation du sang", 20);
  await board(page, "p1c", "Le cône", 10);
  await board(page, "p1d", "Une vieille leçon", 600);
  await page.setViewportSize({ width: 1200, height: 1000 });
  await page.goto("/tableaux");
  await page.locator('[data-action="account-button"]').click();
  await page.locator('[data-action="account-settings"]').click();
  await page.waitForURL(/\/compte$/);
  const account = page.getByTestId("account-page");
  await expect(account).toHaveAttribute("data-connecte", "1", { timeout: 30_000 });
  await expect(account.locator("h1")).toHaveText("Salut Léa !");
  // the cards of the mock-up
  const minutes = page.getByTestId("account-minutes");
  await expect(minutes).toContainText("min");
  await expect(minutes).toContainText("non cumulables");
  await expect(minutes).not.toContainText("+10");
  await expect(minutes.locator('[role="progressbar"]')).toBeVisible();
  await expect(minutes.locator('[data-action="account-more"]')).toBeVisible();
  await expect(page.getByTestId("account-offer")).toContainText("Gratuite");
  await expect(page.locator('[data-action="account-major"]')).toBeVisible();
  await expect(page.locator('[data-action="account-offers"]')).toHaveAttribute("href", "/offres");
  await expect(page.getByTestId("account-tutor").locator(".cp-tutor b")).not.toBeEmpty();
  await expect(page.getByTestId("account-way")).toContainText("Écriture du tableau");
  const boards = page.getByTestId("account-boards").locator("[data-board]");
  await expect(boards).toHaveText(["Le cône", "Circulation du sang", "Chute libre"]);
  await expect(page.locator('[data-action="account-boards"]')).toHaveAttribute("href", "/tableaux");
  await expect(page.locator('[data-action="account-export"]')).toBeVisible();
  await expect(page.locator('[data-action="account-erase"]')).toBeVisible();
  await expect(page.locator('[data-action="account-signout"]')).toBeVisible();
  await page.screenshot({ path: `${SHOTS}/compte-ordinateur.png`, fullPage: true });
  // the way of learning: « J'écoute », kept with the lesson's settings
  await expect(page.locator('[data-mode="expose"]')).toBeDisabled();
  await page.locator('[data-action="account-way"]').click();
  await page.locator('button[data-mode="expose"]').click();
  await expect(page.getByTestId("account-way")).toHaveAttribute("data-mode", "expose");
  expect(await page.evaluate(() => JSON.parse(localStorage.getItem("griboard.reglages") ?? "{}").deroule)).toBe("expose");
  // the tutor: the existing choice
  await page.locator('[data-action="account-tutor"]').click();
  await expect(page.getByTestId("tutor-cards")).toBeVisible();
  // « ← Retour »: the previous page (« Mes tableaux »)
  const back = page.locator('[data-action="back"]:visible');
  await expect(back).toHaveAttribute("aria-label", "Retour à mes tableaux");
  await back.click();
  await page.waitForURL(/\/tableaux$/);
});

test("P1: reached directly, « Retour » goes home; readable at 360 px", async ({ page }) => {
  await signIn(page);
  await page.setViewportSize({ width: 360, height: 780 });
  await page.goto("/compte");
  await expect(page.getByTestId("account-page")).toHaveAttribute("data-connecte", "1", { timeout: 30_000 });
  const back = page.locator('[data-action="back"]:visible');
  await expect(back).toHaveAttribute("aria-label", "Retour à l'accueil");
  await expect(back).toHaveAttribute("href", "/");
  // one column, nothing wider than the screen
  const [a, b] = await Promise.all([page.getByTestId("account-minutes").boundingBox(), page.getByTestId("account-tutor").boundingBox()]);
  expect(a && b && Math.abs(a.x - b.x) < 2).toBe(true);
  expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBeLessThanOrEqual(360);
  await page.screenshot({ path: `${SHOTS}/compte-mobile.png`, fullPage: true });
  await back.click();
  await page.waitForURL((u) => u.pathname === "/");
});

test("P1: an admin sees « ∞ admin », no bar, no button", async ({ page }) => {
  await signIn(page, "admin-e2e@exemple.fr");
  await page.goto("/compte");
  const minutes = page.getByTestId("account-minutes");
  await expect(minutes).toHaveAttribute("data-admin", "1", { timeout: 30_000 });
  await expect(minutes).toContainText("∞");
  await expect(minutes).toContainText("admin");
  await expect(minutes.locator('[role="progressbar"]')).toHaveCount(0);
  await expect(page.locator('[data-action="account-more"]')).toHaveCount(0);
  await expect(page.locator('[data-action="account-major"]')).toHaveCount(0);
  await page.setViewportSize({ width: 1200, height: 900 });
  await page.screenshot({ path: `${SHOTS}/compte-admin.png`, fullPage: true });
});

test("P1: « ← Retour » on the other pages", async ({ page }) => {
  await page.goto("/cgu");
  await expect(page.locator('[data-action="back"]:visible')).toHaveAttribute("href", "/");
  // P2: the default link is already « / » before hydration: wait for the trail of /cgu
  await page.waitForFunction(() => (sessionStorage.getItem("griboard.trail") ?? "").includes("/cgu"));
  await page.goto("/offres");
  await expect(page.locator('[data-action="back"]:visible')).toHaveAttribute("aria-label", "Retour");
  await page.locator('[data-action="back"]:visible').click();
  await page.waitForURL(/\/cgu$/);
  for (const path of ["/tableaux", "/mentions-legales", "/cgv", "/confidentialite", "/examen", "/connexion"]) {
    await page.goto(path);
    await expect(page.locator('[data-action="back"]:visible'), path).toBeVisible();
  }
});
