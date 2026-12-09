import { expect, test, type Page } from "@playwright/test";

import { fakeFil, reservoir } from "./fil-fake";

// S14e: « Mes tableaux ». The lessons made are kept in the browser (no account before B0): the
// shelf of the home page (one notebook per lesson, colour by subject, folds into one icon) and
// the big page (by date, filters by subject and by mode, search). A click opens the lesson
// again (S11g: `?session=`); a lesson the API no longer has says « plus disponible ».
// Fake fil, simulated API: no model, no voice paid.
const BOARDS_KEY = "griboard.tableaux";
const SHELF_KEY = "griboard.etagere";
const day = (ago: number, hour = 10) => {
  const d = new Date();
  d.setDate(d.getDate() - ago);
  d.setHours(hour, 0, 0, 0);
  return d.toISOString();
};
const board = (id: string, title: string, subject: string, mode: string, date: string, state = "en_cours") => ({
  id, title, subject, mode, date, state, query: `enonce=${encodeURIComponent(title)}&mode=${mode}`,
});
const BOARDS = () => [
  board("t1", "Réservoir conique", "maths", "exercise", day(0, 9)),
  board("h1", "La montée du nazisme", "histoire", "notion", day(0, 8)),
  board("p1", "Théorème de Pythagore", "maths", "notion", day(1)),
  board("c1", "Les CNN", "informatique", "notion", day(40), "terminee"),
];
const shelf = (page: Page) => page.getByTestId("shelf");
const kept = (page: Page) =>
  page.evaluate((key) => (JSON.parse(window.localStorage.getItem(key) ?? "{}") as { boards?: Record<string, string>[] }).boards ?? [], BOARDS_KEY);
const filUrls = (page: Page) => page.evaluate(() => (window as unknown as { __fil: { url: string }[] }).__fil.map((c) => c.url));

/** Boards already kept, put once (a later load of the page keeps what the page wrote). */
async function seed(page: Page, boards: unknown[]): Promise<void> {
  await page.addInitScript(([key, value]) => {
    if (window.localStorage.getItem(key) === null) window.localStorage.setItem(key, value);
  }, [BOARDS_KEY, JSON.stringify({ v: 1, boards })] as const);
}

test("S14e: no lesson yet: no shelf on the home page, an empty page « Mes tableaux »", async ({ page }) => {
  await page.goto("/");
  await expect(page.locator("#home-ask")).toBeVisible();
  await expect(shelf(page)).toHaveCount(0);
  await expect(page.getByTestId("shelf-icon")).toHaveCount(0);
  await page.goto("/tableaux");
  await expect(page.getByRole("heading", { name: "Mes tableaux" })).toBeVisible();
  await expect(page.getByTestId("boards-empty")).toContainText("pas encore de tableau");
});

test("S14e: the shelf: one notebook per lesson, colour by subject, folds into an icon, opens the lesson again", async ({ page }) => {
  await seed(page, BOARDS());
  await fakeFil(page, { raw: await reservoir(page), state: 2 });
  await page.goto("/");
  await expect(shelf(page)).toBeVisible();
  const books = shelf(page).locator(".shelf-book");
  await expect(books).toHaveText(["Réservoir conique", "La montée du nazisme", "Théorème de Pythagore", "Les CNN"]); // most recent first
  await expect(books.nth(0)).toHaveAttribute("data-subject", "maths");
  await expect(books.nth(1)).toHaveAttribute("data-subject", "histoire");
  // a fixed colour per subject (the spine), a handwritten title
  await expect(books.nth(0)).toHaveCSS("border-left-color", "rgb(107, 91, 184)");
  await expect(books.nth(1)).toHaveCSS("border-left-color", "rgb(216, 90, 48)");
  await expect(books.nth(0)).toHaveCSS("font-family", /Caveat/);
  // floating, away from the edge, and never over the field
  const box = await shelf(page).boundingBox();
  const field = await page.locator(".home-card").boundingBox();
  // 18 px from the edge; the shelf is zoomed 1.15 on a wide window (merge `home-zoom`, 09/12):
  // its left edge is then at 18 × 1.15
  const zoom = Number(await shelf(page).evaluate((el) => getComputedStyle(el).zoom)) || 1;
  expect(box!.x).toBeCloseTo(18 * zoom, 0);
  expect((box?.x ?? 0) + (box?.width ?? 0)).toBeLessThan(field?.x ?? 0);
  await page.screenshot({ path: "e2e/captures/s14e-etagere.png" });
  // folded: one icon, kept when the page is loaded again
  await page.locator('[data-action="shelf-fold"]').click();
  await expect(shelf(page)).toHaveCount(0);
  await expect(page.getByTestId("shelf-icon")).toBeVisible();
  expect(await page.evaluate((key) => window.localStorage.getItem(key), SHELF_KEY)).toBe("0");
  await page.reload();
  await expect(page.getByTestId("shelf-icon")).toBeVisible();
  await expect(shelf(page)).toHaveCount(0);
  await page.getByTestId("shelf-icon").click();
  await expect(shelf(page)).toBeVisible();
  // a click opens the lesson again: the session in the address, never a new lesson (S11g)
  await books.nth(0).click();
  await expect(page).toHaveURL(/\/lecon\/nouvelle\?.*session=t1/);
  await expect(page.locator(".lesson-frame")).toBeVisible({ timeout: 60_000 });
  const urls = await filUrls(page);
  expect(urls.some((u) => u.endsWith("/api/generation/fil/t1"))).toBe(true);
  expect(urls.some((u) => u.endsWith("/api/generation/fil"))).toBe(false);
});

test("S14e: a lesson asked is kept (title, mode, subject, date, session), then shown on the shelf", async ({ page }) => {
  const raw = await reservoir(page);
  await fakeFil(page, { raw });
  await page.goto("/lecon/nouvelle?enonce=" + encodeURIComponent("Un réservoir conique se remplit à 2 m³/min.") + "&mode=exercise&vitesse=10");
  await expect(page.locator(".lesson-frame")).toBeVisible({ timeout: 60_000 });
  await expect.poll(async () => (await kept(page)).length).toBe(1);
  const [one] = await kept(page);
  expect(one.id).toBe("t1");
  expect(one.title).toBe(raw.header.title);
  expect(one.state).toBe("en_cours");
  expect(one.query).not.toContain("session");
  expect(one.query).not.toContain("vitesse");
  expect(Date.now() - Date.parse(one.date)).toBeLessThan(120_000);
  await page.goto("/");
  await expect(shelf(page).locator(".shelf-book")).toHaveText([raw.header.title]);
  await expect(shelf(page).locator('[data-action="shelf-all"]')).toHaveAttribute("href", "/tableaux");
});

test("S14e: a lesson expired on the API says « plus disponible » and is no longer a link", async ({ page }) => {
  await seed(page, BOARDS());
  await fakeFil(page, { raw: await reservoir(page), gone: true });
  await page.goto("/");
  await shelf(page).locator('.shelf-book[data-board="t1"]').click();
  await expect(page.getByTestId("live-error")).toContainText("n'est plus disponible", { timeout: 60_000 });
  expect((await filUrls(page)).some((u) => u.endsWith("/api/generation/fil"))).toBe(false); // nothing starts by itself
  await page.goto("/");
  const gone = shelf(page).locator('.shelf-book[data-board="t1"]');
  await expect(gone).toHaveAttribute("data-state", "expiree");
  await expect(gone).toContainText("plus disponible");
  expect(await gone.evaluate((el) => el.tagName)).toBe("DIV");
  await page.goto("/tableaux");
  await expect(page.locator('.boards-card[data-board="t1"]')).toContainText("Cette leçon n'est plus disponible");
});

test("S14e: the big page: by date, filters by subject and by mode, search in the titles", async ({ page }) => {
  await seed(page, BOARDS());
  await page.goto("/");
  await shelf(page).locator('[data-action="shelf-all"]').click();
  await expect(page).toHaveURL(/\/tableaux$/);
  await expect(page.getByRole("heading", { name: "Mes tableaux" })).toBeVisible();
  const cards = page.locator(".boards-card");
  const titles = () => cards.locator(".boards-cover");
  await expect(titles()).toHaveText(["Réservoir conique", "La montée du nazisme", "Théorème de Pythagore", "Les CNN"]);
  await expect(page.getByTestId("boards-count")).toContainText("Les plus récents d'abord");
  await expect(cards.nth(0)).toContainText("Maths · Un exercice");
  await expect(cards.nth(0)).toContainText("Aujourd'hui");
  await expect(cards.nth(2)).toContainText("Hier");
  // C2: no line « En cours / Terminée » under a card (mock-up)
  await expect(cards.filter({ hasText: /En cours|Terminée/ })).toHaveCount(0);
  await expect(page.locator(".boards-state")).toHaveCount(0);
  await expect(cards.nth(1).locator(".boards-cover")).toHaveCSS("background-color", "rgb(247, 227, 212)");
  // only the subjects the student has
  await expect(page.locator("[data-subject-filter]")).toHaveText(["Toutes les matières", "Maths", "Histoire", "Informatique"]);
  await page.screenshot({ path: "e2e/captures/s14e-tableaux.png" });
  await page.locator('[data-subject-filter="maths"]').click();
  await expect(page.locator('[data-subject-filter="maths"]')).toHaveAttribute("aria-pressed", "true");
  await expect(titles()).toHaveText(["Réservoir conique", "Théorème de Pythagore"]);
  // C2: the modes behind one chip « Tous les modes », on the row of the subjects
  const modeChip = page.locator('[data-action="mode-filter"]');
  await expect(modeChip).toHaveText("Tous les modes");
  await expect(page.locator("[data-mode-filter]")).toHaveCount(0);
  const [chipBox, subjectBox] = [await modeChip.boundingBox(), await page.locator('[data-subject-filter=""]').boundingBox()];
  expect(Math.abs(chipBox!.y - subjectBox!.y)).toBeLessThan(4);
  await modeChip.click();
  await expect(page.locator("[data-mode-filter]")).toHaveText(["Tous les modes", "Une notion", "Un exercice", "Un examen"]);
  await page.locator('[data-mode-filter="notion"]').click();
  await expect(modeChip).toHaveText("Une notion");
  await expect(modeChip).toHaveAttribute("aria-pressed", "true");
  await expect(titles()).toHaveText(["Théorème de Pythagore"]);
  await page.locator('[data-subject-filter=""]').click();
  await expect(titles()).toHaveText(["La montée du nazisme", "Théorème de Pythagore", "Les CNN"]);
  await modeChip.click();
  await page.locator('[data-mode-filter=""]').click();
  await expect(modeChip).toHaveText("Tous les modes");
  // the search: no accents nor capitals needed
  await page.locator("#boards-search").fill("theoreme");
  await expect(titles()).toHaveText(["Théorème de Pythagore"]);
  await page.locator("#boards-search").fill("zzz");
  await expect(cards).toHaveCount(0);
  await expect(page.getByTestId("boards-count")).toContainText("Aucun tableau ne correspond");
  await page.locator("#boards-search").fill("");
  // a card opens its lesson again
  await expect(cards.nth(0)).toHaveAttribute("href", /\/lecon\/nouvelle\?.*session=t1/);
  // the logo goes back to the home page
  await page.getByRole("link", { name: /Griboard/ }).click();
  await expect(page.locator("#home-ask")).toBeVisible();
});
