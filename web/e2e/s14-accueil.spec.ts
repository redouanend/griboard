import { expect, test, type Page } from "@playwright/test";

import { signIn } from "./compte";
import { dataTransfer, dragOver, dropOn } from "./drop";
import { begin, fakeFil, reservoir } from "./fil-fake";

// S14: the home page. The title is written with the felt pen, the mode is guessed while the
// student types (its bubble lights up, a click changes it), « Allons au tableau » starts the
// lesson straight on the board (fake fil: no model, nothing paid), the watermark plays example
// lessons with the real player and is cut for « prefers-reduced-motion »; the page holds on a
// phone held upright.
const title = (page: Page) => page.getByTestId("home-title");
const modes = (page: Page) => page.locator(".home-modes");
const bubble = (page: Page, mode: string) => page.locator(`.home-bubble[data-mode="${mode}"]`);
const field = (page: Page) => page.locator("#home-ask");

test("S14: arrival: the logo, the title written with the felt pen then underlined, the pills", async ({ page }) => {
  await page.goto("/");
  await expect(page.getByTestId("home-logo")).toContainText("Griboard");
  await expect(title(page)).toHaveAttribute("aria-label", "Qu'est-ce que tu veux apprendre ?");
  // being written: a part of the text only, no underline yet
  await expect.poll(async () => Number(await title(page).getAttribute("data-share")), { timeout: 10_000 }).toBeGreaterThan(0);
  await expect(title(page)).toHaveAttribute("data-written", "0");
  await expect(page.getByTestId("home-title-underline")).toHaveCount(0);
  // written: the whole text, in Caveat, and the turquoise underline
  await expect(title(page)).toHaveAttribute("data-written", "1", { timeout: 10_000 });
  await expect(title(page)).toHaveAttribute("data-share", "1.00");
  await expect(title(page).locator("text").first()).toHaveAttribute("font-family", /Caveat/);
  await expect(page.getByTestId("home-title-underline")).toHaveAttribute("stroke", "#0E8C96");
  // S14d: the time pill is there; B0e: the account button works (a window without an account)
  await expect(page.getByTestId("time-pill")).toBeVisible();
  await expect(page.locator(".home-account")).toBeEnabled();
  // nothing of the old form here
  await expect(page.getByText("Je participe")).toHaveCount(0);
  await expect(page.getByText("J'écoute")).toHaveCount(0);
  // A3 (12/12 18 h 29): no line under the field, the lit bubble says the mode
  await expect(page.getByText("s'allume tout seul")).toHaveCount(0);
  await expect(page.locator('[data-action="home-start"]')).toBeDisabled();
  await page.screenshot({ path: "e2e/captures/s14-accueil.png" });
});

test("S14: the mode is guessed while typing or when a file is picked; a click changes it", async ({ page }) => {
  await page.goto("/");
  await expect(modes(page)).toHaveAttribute("data-mode", "notion");
  await field(page).fill("la dérivée d'une fonction composée");
  await expect(bubble(page, "notion")).toHaveAttribute("aria-pressed", "true");
  await field(page).fill("Un skieur quitte un tremplin horizontal à 25 m/s, à 40 m au-dessus de la piste");
  await expect(bubble(page, "exercise")).toHaveAttribute("aria-pressed", "true");
  await expect(bubble(page, "notion")).toHaveAttribute("aria-pressed", "false");
  await field(page).fill("J'ai un partiel de thermodynamique demain");
  await expect(bubble(page, "exam")).toHaveAttribute("aria-pressed", "true");
  // a click: the mode chosen by hand stays while the student goes on typing
  await bubble(page, "notion").click();
  await expect(modes(page)).toHaveAttribute("data-guessed", "0");
  await field(page).fill("J'ai un partiel de thermodynamique demain matin");
  await expect(bubble(page, "notion")).toHaveAttribute("aria-pressed", "true");
  // emptied: guessed again
  await field(page).fill("");
  await expect(modes(page)).toHaveAttribute("data-guessed", "1");
  // a file: its name says the mode
  await page.locator('[data-action="file-pick"]').setInputFiles({ name: "Partiel_2024.pdf", mimeType: "application/pdf", buffer: Buffer.from("%PDF-1.4") });
  await expect(page.getByTestId("home-file")).toContainText("Partiel_2024.pdf");
  await expect(bubble(page, "exam")).toHaveAttribute("aria-pressed", "true");
  await page.locator('[data-action="file-clear"]').click();
  await page.locator('[data-action="file-pick"]').setInputFiles({ name: "IMG_2041.png", mimeType: "image/png", buffer: Buffer.from("x") });
  await expect(bubble(page, "exercise")).toHaveAttribute("aria-pressed", "true");
  await expect(page.locator('[data-action="home-start"]')).toBeEnabled();
  // R22 (B3): a course of several pages opens « Un cours », a short one stays « Une notion »
  const pdf = (n: number) => Buffer.from(`%PDF-1.4\n${"<< /Type /Page >>\n".repeat(n)}%%EOF`);
  await page.locator('[data-action="file-clear"]').click();
  await page.locator('[data-action="file-pick"]').setInputFiles({ name: "Cours chapitre 2.pdf", mimeType: "application/pdf", buffer: pdf(6) });
  await expect(bubble(page, "exam")).toHaveAttribute("aria-pressed", "true");
  await page.locator('[data-action="file-clear"]').click();
  await page.locator('[data-action="file-pick"]').setInputFiles({ name: "Cours chapitre 3.pdf", mimeType: "application/pdf", buffer: pdf(2) });
  await expect(bubble(page, "notion")).toHaveAttribute("aria-pressed", "true");
});

test("S14: « Allons au tableau » starts the lesson straight on the board, with the guessed mode", async ({ page }) => {
  await fakeFil(page, { raw: await reservoir(page) });
  await signIn(page); // B0e: an account from the first click
  await page.goto("/");
  await field(page).fill("Un réservoir conique se remplit à 2 m³/min. À quelle vitesse monte l'eau ?");
  await expect(bubble(page, "exercise")).toHaveAttribute("aria-pressed", "true");
  await page.locator('[data-action="home-start"]').click();
  await expect(page).toHaveURL(/\/lecon\/nouvelle\?enonce=.*mode=exercise/);
  // no form, no « Ton tableau est prêt »: the board
  await expect(page.getByTestId("live-form")).toHaveCount(0);
  // S14d: the card of the tutors holds the start; « C'est parti » starts the lesson
  await page.locator('[data-action="tutor-go"]').click();
  await begin(page);
  await expect(page.locator(".lesson-frame")).toBeVisible({ timeout: 60_000 });
  // the request sent to the (fake) start of the lesson
  const start = await page.evaluate(() => {
    const log = (window as unknown as { __fil: { url: string; body: Record<string, unknown> }[] }).__fil;
    return log.find((c) => c.url.endsWith("/api/generation/fil"))?.body;
  });
  expect(start?.mode).toBe("exercise");
  expect(String(start?.statement)).toContain("réservoir conique");
});

test("S14: the Enter key starts too, with the mode chosen by a click", async ({ page }) => {
  await fakeFil(page, { raw: await reservoir(page) });
  await signIn(page); // B0e: an account from the first click
  await page.goto("/");
  await field(page).fill("les suites géométriques");
  await bubble(page, "exercise").click(); // E1: « Un examen » opens the page « Mon examen » now
  await field(page).press("Enter");
  await expect(page).toHaveURL(/mode=exercise/);
  await page.locator('[data-action="tutor-go"]').click(); // S14d: the card of the tutors
  await begin(page);
  await expect(page.locator(".lesson-frame")).toBeVisible({ timeout: 60_000 });
});

test("S14: the watermark: example lessons played by the real player, very light, in the upper half", async ({ page }) => {
  await page.goto("/");
  const mark = page.getByTestId("home-watermark");
  await expect(mark).toBeVisible({ timeout: 30_000 });
  await expect(mark.locator("svg.board")).toBeVisible({ timeout: 30_000 });
  await expect(mark).toHaveAttribute("data-scene", "cone");
  await expect.poll(async () => Number(await mark.evaluate((el) => getComputedStyle(el).opacity)), { timeout: 10_000 }).toBeCloseTo(0.18, 2);
  const box = await mark.boundingBox();
  const view = page.viewportSize()!;
  // C3: much larger: under the line of the logo and of the pills, down to the middle of the
  // screen, more than half of its width; never under the logo or the pills
  const logo = (await page.getByTestId("home-logo").boundingBox())!;
  const pills = (await page.locator(".home-pills").boundingBox())!;
  expect(box!.y).toBeGreaterThanOrEqual(Math.max(logo.y + logo.height, pills.y + pills.height));
  expect(box!.y + box!.height).toBeLessThanOrEqual(view.height * 0.5 + 1);
  expect(box!.height).toBeGreaterThanOrEqual(view.height * 0.3);
  expect(box!.width).toBeGreaterThanOrEqual(view.width * 0.55);
  // it never takes a click from the field
  await field(page).click();
  await expect(field(page)).toBeFocused();
  await page.screenshot({ path: "e2e/captures/s14-filigrane.png" });
  // another subject takes its turn after about 7 s
  await expect(mark).not.toHaveAttribute("data-scene", "cone", { timeout: 20_000 });
});

test("S14: fewer animations asked: the title is there at once, no watermark", async ({ page }) => {
  await page.emulateMedia({ reducedMotion: "reduce" });
  await page.goto("/");
  await expect(title(page)).toHaveAttribute("data-written", "1", { timeout: 5_000 });
  await page.waitForTimeout(5_000);
  await expect(page.getByTestId("home-watermark")).toHaveCount(0);
});

test("S14: a phone held upright: everything fits in the width, the field and the button on screen", async ({ page }) => {
  await page.setViewportSize({ width: 390, height: 844 });
  await page.goto("/");
  await expect(title(page)).toHaveAttribute("data-written", "1", { timeout: 10_000 });
  expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBeLessThanOrEqual(390);
  for (const target of [page.getByTestId("home-logo"), title(page), modes(page), field(page), page.locator('[data-action="home-start"]')]) {
    const box = await target.boundingBox();
    expect(box!.x).toBeGreaterThanOrEqual(0);
    expect(box!.x + box!.width).toBeLessThanOrEqual(390);
    expect(box!.y + box!.height).toBeLessThanOrEqual(844);
  }
  await page.screenshot({ path: "e2e/captures/s14-telephone.png" });
});

test("R6 (point 50): back on the home page, the bar is empty and no document stays attached", async ({ page }) => {
  await fakeFil(page, { raw: await reservoir(page) });
  await signIn(page);
  // the document is « read » by a fake API (nothing paid)
  await page.route("**/api/entree/lire", (route) => route.fulfill({ json: { id: "lecturefaus1", status: "en_cours", notion: "bagging" } }));
  await page.route("**/api/entree/lecturefaus1**", (route) => route.fulfill({ json: { id: "lecturefaus1", status: "en_cours", notion: "bagging" } }));
  await page.goto("/");
  await page.locator('[data-action="file-pick"]').setInputFiles({ name: "CM3.pdf", mimeType: "application/pdf", buffer: Buffer.from("%PDF-1.4") });
  await field(page).fill("C'est quoi le bagging ?");
  await expect(page.getByTestId("home-file")).toContainText("CM3.pdf");
  await page.locator('[data-action="home-start"]').click();
  await expect(page).toHaveURL(/\/lecon\/nouvelle\?.*lecture=lecturefaus1/);
  // the browser's back button
  await page.goBack();
  await expect(page).toHaveURL(/\/$|\/\?/);
  await expect(field(page)).toHaveValue("");
  await expect(page.getByTestId("home-file")).toHaveCount(0);
  await expect(page.locator('[data-action="home-start"]')).toBeDisabled();
  // the same through a link of the site (client navigation): still empty
  await field(page).fill("les suites géométriques");
  await page.locator('[data-action="home-start"]').click();
  await expect(page).toHaveURL(/\/lecon\/nouvelle/);
  await page.goto("/");
  await expect(field(page)).toHaveValue("");
  await expect(page.getByTestId("home-file")).toHaveCount(0);
  expect(await page.evaluate(() => Object.keys(sessionStorage).filter((k) => /demande|request|enonce/i.test(k)))).toEqual([]);
});

test("A3: a document dragged anywhere on the page: the veil, then the request ready (as with « Fichier »)", async ({ page }) => {
  await page.goto("/");
  const veil = page.getByTestId("home-drop-veil");
  const pdf = { name: "Cours chapitre 2.pdf", mimeType: "application/pdf", buffer: Buffer.from(`%PDF-1.4\n${"<< /Type /Page >>\n".repeat(6)}%%EOF`) };
  // a text dragged (not a file): no veil
  const text = await dataTransfer(page, null, "la dérivée");
  await dragOver(title(page), text);
  await expect(veil).toHaveCount(0);
  // a file over the title: the veil, the dotted frame, the line said
  const dt = await dataTransfer(page, pdf);
  await dragOver(title(page), dt);
  await expect(veil).toBeVisible();
  await expect(veil).toHaveAttribute("role", "presentation");
  await expect(veil).toContainText("Dépose ton document ici");
  await expect(page.getByTestId("home-drop-said")).toHaveText("Dépose ton document ici");
  await page.screenshot({ path: "e2e/captures/a3-glisser.png" });
  // moving over another element: the veil holds (the count of enters and leaves)
  await page.getByTestId("home-logo").dispatchEvent("dragenter", { dataTransfer: dt, bubbles: true });
  await title(page).dispatchEvent("dragleave", { dataTransfer: dt, bubbles: true });
  await expect(veil).toBeVisible();
  // Escape: the veil goes
  await page.keyboard.press("Escape");
  await expect(veil).toHaveCount(0);
  await expect(page.getByTestId("home-drop-said")).toHaveText("");
  // out of the window (as many leaves as enters): the veil goes
  await dragOver(title(page), dt);
  await expect(veil).toBeVisible();
  await title(page).dispatchEvent("dragleave", { dataTransfer: dt, bubbles: true });
  await expect(veil).toHaveCount(0);
  // dropped on the title: the request is ready, the mode guessed from the file (« Un cours »)
  await dropOn(page, title(page), pdf);
  await expect(veil).toHaveCount(0);
  await expect(page.getByTestId("home-file")).toContainText("Cours chapitre 2.pdf");
  await expect(bubble(page, "exam")).toHaveAttribute("aria-pressed", "true");
  await expect(page.locator('[data-action="home-start"]')).toBeEnabled();
  // a second file replaces the first
  await dropOn(page, page.getByTestId("home-gribou"), { name: "IMG_2041.png", mimeType: "image/png", buffer: Buffer.from("x") });
  await expect(page.getByTestId("home-file")).toHaveCount(1);
  await expect(page.getByTestId("home-file")).toContainText("IMG_2041.png");
  await expect(bubble(page, "exercise")).toHaveAttribute("aria-pressed", "true");
});

test("P2: the time pill opens its small window (click, Enter), closed by Escape, a click elsewhere, a navigation", async ({ page }) => {
  await signIn(page);
  await page.goto("/");
  const open = page.locator('[data-action="time-window-open"]');
  const win = page.getByTestId("time-window");
  await expect(open).toHaveAttribute("aria-expanded", "false");
  await open.click();
  await expect(win).toBeVisible();
  await expect(open).toHaveAttribute("aria-expanded", "true");
  await expect(win).toHaveAttribute("role", "dialog");
  await expect(win).toContainText("environ");
  await expect(win).toContainText("min de tableau par semaine");
  await expect(win.locator('[data-action="time-window-offres"]')).toBeFocused();
  // a light focus trap: Tab twice comes back to the first button
  await page.keyboard.press("Tab");
  await expect(win.locator('[data-action="time-window-compte"]')).toBeFocused();
  await page.keyboard.press("Tab");
  await expect(win.locator('[data-action="time-window-offres"]')).toBeFocused();
  await page.keyboard.press("Escape");
  await expect(win).toHaveCount(0);
  await expect(open).toBeFocused();
  await page.keyboard.press("Enter");
  await expect(win).toBeVisible();
  await page.mouse.click(700, 760);
  await expect(win).toHaveCount(0);
  await open.press(" ");
  await expect(win).toBeVisible();
  await win.locator('[data-action="time-window-offres"]').click();
  await expect(page).toHaveURL(/\/offres$/);
  await expect(page.getByTestId("time-window")).toHaveCount(0);
});
