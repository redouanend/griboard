import { expect, test, type Page } from "@playwright/test";

import { begin, fakeFil, reservoir } from "./fil-fake";
import { openMore } from "./more";

// S14d: the tutors and the offers. The card « Avec qui tu veux travailler ? » holds the start
// of a lesson asked on the home page (first lesson: the four tutors; later: the tutor kept,
// 3 s with « Changer »); the time pill and the window « Passer à Major » show the grid of the
// beta in minutes. Fake fil, simulated API: no model, no voice paid, NO payment.
const SETTINGS_KEY = "griboard.reglages";
const TUTOR = (id: string, name: string) => ({ id, name, gender: "", color: "#3B5B8C", summary: "", voice: "x", relances: {} });
const card = (page: Page) => page.getByTestId("tutor-choice");
const pill = (page: Page) => page.getByTestId("time-pill");
const dialog = (page: Page) => page.getByTestId("major-dialog");
const filCalls = (page: Page) =>
  page.evaluate(() => (window as unknown as { __fil: { url: string; body: Record<string, unknown> }[] }).__fil.map((c) => ({ url: c.url, body: c.body })));
const keptTutor = (page: Page) =>
  page.evaluate((key) => (JSON.parse(window.localStorage.getItem(key) ?? "{}") as { tutor?: string }).tutor ?? "", SETTINGS_KEY);

async function ask(page: Page): Promise<void> {
  await page.goto("/");
  await page.locator("#home-ask").fill("Un réservoir conique se remplit à 2 m³/min. À quelle vitesse monte l'eau ?");
  await page.locator('[data-action="home-start"]').click();
  await expect(page).toHaveURL(/\/lecon\/nouvelle\?.*carte=1/);
}

test("S14d: first lesson: the four tutors with portrait and preview, the lesson waits for the choice", async ({ page }) => {
  await fakeFil(page, { raw: await reservoir(page), tutor: TUTOR("samuel", "Samuel") });
  await ask(page);
  await expect(card(page)).toHaveAttribute("data-mode", "first");
  await expect(card(page).getByRole("heading", { name: "Avec qui tu veux travailler ?" })).toBeVisible();
  for (const [id, name] of [["lea", "Léa"], ["hugo", "Hugo"], ["ines", "Inès"], ["samuel", "Samuel"]]) {
    const one = card(page).locator(`[data-tutor="${id}"]`);
    await expect(one).toContainText(name);
    await expect(one.locator("img")).toHaveAttribute("src", `/tuteurs/${id}.svg`);
    await expect(one.getByRole("button", { name: `Écouter ${name}` })).toBeVisible();
  }
  // the default tutor is preselected; the lesson is written behind but not started
  await expect(card(page).locator('[data-tutor="samuel"] .tutor-choice-pick')).toHaveAttribute("aria-pressed", "true");
  await expect(page.locator('[data-action="tutor-go"]')).toHaveText("C'est parti avec Samuel");
  await expect(page.locator(".lesson-frame")).toBeVisible({ timeout: 60_000 });
  await expect(page.locator(".lesson-frame[data-started]")).toHaveCount(0);
  // a preview of the voice (simulated API: a silent sound or none), the card stays
  await card(page).getByRole("button", { name: "Écouter Léa" }).click();
  await expect(card(page)).toBeVisible();
  // Léa is chosen: kept in the browser, the lesson changes tutor, then starts
  await card(page).locator('[data-tutor="lea"] .tutor-choice-pick').click();
  await expect(page.locator('[data-action="tutor-go"]')).toHaveText("C'est parti avec Léa");
  await page.screenshot({ path: "e2e/captures/s14d-tuteurs.png" });
  await page.locator('[data-action="tutor-go"]').click();
  await expect(card(page)).toHaveCount(0);
  await expect(page.locator(".lesson-frame[data-started]")).toBeVisible({ timeout: 60_000 });
  expect(await keptTutor(page)).toBe("lea");
  const changes = (await filCalls(page)).filter((c) => c.url.endsWith("/tuteur"));
  expect(changes.map((c) => c.body.tuteur)).toEqual(["lea"]);
});

test("S14d: later lessons: the tutor kept, a short card with « Changer », then the lesson starts", async ({ page }) => {
  await page.addInitScript((key) => window.localStorage.setItem(key, JSON.stringify({ v: 2, tutor: "lea" })), SETTINGS_KEY);
  await fakeFil(page, { raw: await reservoir(page), tutor: TUTOR("lea", "Léa") });
  await ask(page);
  await expect(card(page)).toHaveAttribute("data-mode", "known");
  await expect(card(page)).toContainText("Tu travailles avec Léa");
  await expect(page.locator('[data-action="tutor-change"]')).toBeVisible();
  // ≈ 5 s later the card leaves by itself and the lesson starts (the click of the home page was the gesture)
  await expect(card(page)).toHaveCount(0, { timeout: 8_000 });
  await begin(page);
  await expect(page.locator(".lesson-frame[data-started]")).toBeVisible({ timeout: 60_000 });
  const start = (await filCalls(page)).find((c) => c.url.endsWith("/api/generation/fil"));
  expect(start?.body.tuteur).toBe("lea");
  expect((await filCalls(page)).filter((c) => c.url.endsWith("/tuteur"))).toHaveLength(0);
});

test("S14d: « Changer » opens the four tutors and stops the timer", async ({ page }) => {
  await page.addInitScript((key) => window.localStorage.setItem(key, JSON.stringify({ v: 2, tutor: "lea" })), SETTINGS_KEY);
  await fakeFil(page, { raw: await reservoir(page), tutor: TUTOR("lea", "Léa") });
  await ask(page);
  await page.locator('[data-action="tutor-change"]').click();
  await expect(card(page)).toHaveAttribute("data-mode", "first");
  await expect(card(page).locator('[data-tutor="lea"] .tutor-choice-pick')).toHaveAttribute("aria-pressed", "true");
  await page.waitForTimeout(3500); // the card no longer leaves by itself
  await expect(card(page)).toBeVisible();
  await card(page).locator('[data-tutor="hugo"] .tutor-choice-pick').click();
  await page.locator('[data-action="tutor-go"]').click();
  await expect(card(page)).toHaveCount(0);
  expect(await keptTutor(page)).toBe("hugo");
  await expect(page.locator(".lesson-frame[data-started]")).toBeVisible({ timeout: 60_000 });
});

test("S14d: a lesson opened without the home page has no card", async ({ page }) => {
  await fakeFil(page, { raw: await reservoir(page) });
  await page.goto("/lecon/nouvelle?enonce=Un%20r%C3%A9servoir%20conique&mode=exercise");
  await begin(page);
  await expect(page.locator(".lesson-frame")).toBeVisible({ timeout: 60_000 });
  await expect(card(page)).toHaveCount(0);
});

test("S14d: a free student: « 18 min cette semaine », « Passer à Major », and Gribou at the bottom left", async ({ page }) => {
  await page.goto("/");
  await expect(pill(page)).toHaveAttribute("data-plan", "gratuit");
  await expect(pill(page)).toContainText("18 min cette semaine");
  await expect(pill(page).getByRole("button", { name: "Passer à Major" })).toBeVisible();
  const gribou = await page.getByTestId("home-gribou").boundingBox();
  const view = page.viewportSize()!;
  expect(gribou!.x).toBeLessThan(40);
  expect(gribou!.y + gribou!.height).toBeGreaterThan(view.height - 40);
});

test("S14d: a subscriber (developer setting) sees only the minutes left", async ({ page }) => {
  await page.goto("/?offre=abonne");
  await expect(pill(page)).toHaveAttribute("data-plan", "abonne");
  await expect(pill(page)).toHaveText(/^\d+ min restantes$/);
  await expect(page.locator('[data-action="major-open"]')).toHaveCount(0);
  // kept in the browser, until the setting says otherwise
  await page.goto("/");
  await expect(pill(page)).toHaveAttribute("data-plan", "abonne");
  await page.goto("/?offre=gratuit");
  await expect(pill(page)).toHaveAttribute("data-plan", "gratuit");
});

test("S14d: the window « Passer à Major »: four cards in minutes, the monthly one put forward, no payment", async ({ page }) => {
  const outside: string[] = [];
  page.on("request", (r) => {
    if (!/^(http:\/\/(localhost|127\.0\.0\.1)|data:|blob:)/.test(r.url())) outside.push(r.url());
  });
  await page.goto("/");
  await page.locator('[data-action="major-open"]').click();
  await expect(dialog(page).getByRole("dialog", { name: "Griboard Major" })).toBeVisible();
  const cards = dialog(page).locator("[data-offer]");
  await expect(cards).toHaveCount(4);
  const expected: [string, string, string, string][] = [
    ["pass", "Pass révision", "9,99 €", "7 jours · 360 minutes"],
    ["mensuel", "Mensuel", "14,99 € /mois", "420 min par mois"],
    ["trimestriel", "Trimestriel", "12,99 € /mois", "420 min par mois · 38,97 € tous les 3 mois"],
    ["annuel", "Annuel", "9,99 € /mois", "420 min par mois · 119,88 € par an"],
  ];
  for (const [id, name, price, detail] of expected) {
    const one = dialog(page).locator(`[data-offer="${id}"]`);
    await expect(one.locator(".major-name")).toHaveText(name);
    await expect(one.locator(".major-price")).toHaveText(price);
    await expect(one.locator(".major-detail")).toContainText(detail);
  }
  await expect(dialog(page).locator("li.featured")).toHaveCount(1);
  await expect(dialog(page).locator('[data-offer="mensuel"]')).toHaveClass(/featured/);
  await expect(dialog(page).locator('[data-offer="mensuel"]')).toContainText("Le plus choisi");
  // time in minutes everywhere, never in hours (the comparison line is a price per hour)
  await expect(dialog(page).locator(".major-grid")).not.toContainText(/\d\s?h\b|heure/);
  await expect(dialog(page).getByTestId("major-compare")).toContainText("Prof particulier ≈ 30 €/h · Major ≈ 2 €/h");
  await expect(dialog(page).locator(".major-asset")).toHaveCount(2);
  // « Je suis étudiant »: a discreet link, its offer behind it
  await expect(dialog(page).getByTestId("major-student-line")).toHaveCount(0);
  await dialog(page).locator('[data-action="major-student"]').click();
  await expect(dialog(page).getByTestId("major-student-line")).toContainText("9,99 €/mois · 240 min");
  await page.screenshot({ path: "e2e/captures/s14d-major.png" });
  // no payment: a choice only says that it comes later; « Envoyer à mes parents » does nothing yet
  await dialog(page).locator('[data-offer="mensuel"] button').click();
  await expect(dialog(page).getByTestId("major-note")).toContainText("rien n'est débité");
  await dialog(page).getByRole("button", { name: "Envoyer à mes parents" }).click();
  await expect(page).toHaveURL(/\/$/);
  expect(outside).toEqual([]);
  // Escape closes, the focus goes back to the button
  await page.keyboard.press("Escape");
  await expect(dialog(page)).toHaveCount(0);
  await expect(page.locator('[data-action="major-open"]')).toBeFocused();
});

test("S14d: the pill is in the lesson too, and the page still holds on a phone", async ({ page }) => {
  await fakeFil(page, { raw: await reservoir(page) });
  await page.goto("/lecon/nouvelle?enonce=Un%20r%C3%A9servoir%20conique&mode=exercise");
  await begin(page);
  await expect(page.locator(".lesson-frame")).toBeVisible({ timeout: 60_000 });
  await expect(page.locator(".time-pill.at-lesson")).toContainText("18 min cette semaine");
  await openMore(page); // C1: in a lesson, the time and « Passer à Major » sit in the menu « ⋯ »
  await expect(page.locator(".time-pill.at-lesson")).toBeVisible();
  await page.locator('.time-pill.at-lesson [data-action="major-open"]').click();
  await expect(dialog(page)).toBeVisible();
  await page.locator('[data-action="major-close"]').click();
  await expect(dialog(page)).toHaveCount(0);
  // a phone held upright: the home page does not scroll sideways, the window fits
  await page.setViewportSize({ width: 390, height: 844 });
  await page.goto("/");
  await expect(pill(page)).toBeVisible();
  expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBeLessThanOrEqual(390);
  await page.locator('[data-action="major-open"]').click();
  const box = await dialog(page).locator(".major").boundingBox();
  expect(box!.x).toBeGreaterThanOrEqual(0);
  expect(box!.x + box!.width).toBeLessThanOrEqual(390);
});
