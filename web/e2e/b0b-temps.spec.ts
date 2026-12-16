import { expect, test, type Page } from "@playwright/test";

import { signIn } from "./compte";
import { begin, fakeFil, reservoir, type Raw } from "./fil-fake";

// B0b: the minutes of lesson counted by the API (a SQLite file, simulated lesson « au fil »).
// (1) the balance goes down while a lesson plays (sent when the page leaves); (2) a start refused
// for want of minutes shows the card « Passer à Major », Gribou resting says so; (3) a lesson
// already started always goes to its end, even with a balance at 0.

test.use({ viewport: { width: 1280, height: 720 } });

const minutes = (page: Page) =>
  page.evaluate(async () => ((await (await fetch("/api/temps", { cache: "no-store" })).json()) as { minutes: number }).minutes);

/** The lesson of two steps. */
async function short(page: Page): Promise<Raw> {
  const raw = await reservoir(page);
  const steps = raw.steps.slice(0, 2);
  const ids = new Set(steps.map((s) => s.id));
  return { ...raw, header: { ...raw.header, plan: raw.header.plan.filter((s) => ids.has(s.id)) }, steps };
}

test("B0b: the balance goes down while the lesson plays", async ({ page, context }) => {
  await context.clearCookies();
  await signIn(page); // B0e: an account from the first click: 30 minutes offered
  await page.goto("/");
  const pill = page.getByTestId("time-pill").first();
  await expect(pill).toHaveAttribute("data-minutes", "30", { timeout: 30_000 });
  await expect(page.getByTestId("time-pill-lessons").first()).toContainText("il te reste environ");
  await fakeFil(page, { raw: await reservoir(page), id: `b0b${Date.now()}` });
  await page.goto("/lecon/nouvelle?enonce=x&vitesse=2");
  await expect(page.locator(".lesson-frame")).toBeVisible({ timeout: 60_000 });
  await begin(page);
  await page.waitForTimeout(8000);
  await page.goto("/"); // the lesson leaves: its time is sent
  await expect.poll(() => minutes(page), { timeout: 15_000 }).toBeLessThan(30);
  expect(await minutes(page)).toBeGreaterThan(29); // ≈ 8 s × 2 at most, bounded by the API
  await page.reload();
  await expect(page.getByTestId("time-pill").first()).toHaveAttribute("data-minutes", "29");
});

test("B0b: no minutes left: the card « Passer à Major »; Gribou resting says so", async ({ page }) => {
  await fakeFil(page, { raw: await reservoir(page), startStatus: 402, startBody: { code: "solde", detail: "Tu as utilisé tes minutes de leçon." } });
  await page.goto("/lecon/nouvelle?enonce=x");
  await expect(page.getByTestId("live-guard")).toHaveAttribute("data-guard", "solde", { timeout: 30_000 });
  await expect(page.getByTestId("major-dialog")).toBeVisible();
  await page.getByTestId("major-dialog").locator('[data-action="major-close"]').click();
  await expect(page.getByTestId("live-guard")).toContainText("choisis une offre");

  const other = await page.context().newPage();
  await fakeFil(other, { raw: await reservoir(other), startStatus: 503, startBody: { code: "repos", detail: "Gribou se repose, reviens demain." } });
  await other.goto("/lecon/nouvelle?enonce=x");
  await expect(other.getByTestId("live-guard")).toContainText("Gribou se repose, reviens demain.", { timeout: 30_000 });
});

test("B0b: a lesson started goes to its end with a balance at 0", async ({ page }) => {
  const empty = { comptes: true, connecte: true, offre: "gratuit", abonne: false, minutes: 0, lecons: 0, periode: "semaine", bonus: null, repos: false };
  await page.route(/\/api\/temps(\/lecon\/.*)?$/, (route) => route.fulfill({ json: empty }));
  await fakeFil(page, { raw: await short(page) });
  await page.goto("/lecon/nouvelle?enonce=x&vitesse=10");
  await expect(page.locator(".lesson-frame")).toBeVisible({ timeout: 60_000 });
  await begin(page);
  await expect(page.getByTestId("time-pill").first()).toHaveAttribute("data-minutes", "0");
  // nothing stops it: played to its end, no window over it
  await expect(page.getByTestId("end-card")).toBeVisible({ timeout: 90_000 });
  await expect(page.getByTestId("major-dialog")).toHaveCount(0);
});

test("B0b: the sign-in page: the card centred on the paper of the site", async ({ page }) => {
  await page.goto("/connexion?jeton=x");
  const card = page.getByTestId("connexion-card");
  await expect(card).toBeVisible();
  const box = (await card.boundingBox())!;
  const view = page.viewportSize()!;
  expect(Math.abs(box.x + box.width / 2 - view.width / 2)).toBeLessThan(4);
  expect(box.y).toBeGreaterThan(80);
  await expect(page.locator(".home-logo")).toBeVisible();
  await page.screenshot({ path: "e2e/captures/b0b-connexion.png" });
});
