// S14f: the lesson screen. Focus mode (one button hides every pill, Escape or the same button
// brings them back), the end card (only what exists), the pins of the right margin (a new
// word, the post-it « Ta question »; hidden on a narrow screen). The calls to the API that
// writes the lesson are simulated in the browser (fil-fake.ts): no model called.
import { expect, test, type Page } from "@playwright/test";

import { begin, fakeFil, reservoir, type Raw } from "./fil-fake";

const frame = (page: Page) => page.locator(".lesson-frame");
const WORD = { term: "Débit", definition: "volume d'eau qui entre par seconde" };

async function open(page: Page, word = false): Promise<void> {
  const raw = await reservoir(page);
  const steps = raw.steps.map((s, i) => (word && i === 0 ? { ...s, word: WORD } : s));
  await fakeFil(page, { raw: { ...raw, steps } as Raw });
  await page.goto("/lecon/nouvelle?enonce=x&vitesse=10");
  await expect(frame(page)).toBeVisible({ timeout: 60_000 });
  await begin(page);
}

test.describe("wide screen", () => {
  test.use({ viewport: { width: 1280, height: 720 } });

  test("the new labels, the focus mode and the end card", async ({ page }) => {
    await open(page);
    const lesson = page.locator(".lesson");
    await expect(page.locator('.fil-mode [data-mode="interactif"]')).toHaveText("Je participe");
    await expect(page.locator('.fil-mode [data-mode="expose"]')).toHaveText("J'écoute");
    // focus: every pill gone, the board and the subtitle stay
    await page.locator('.chrome-pill [data-action="focus"]').click();
    await expect(lesson).toHaveAttribute("data-focus", "1");
    await expect(page.locator(".chrome-pill.top-right")).toBeHidden();
    await expect(page.locator(".chrome-pill.top-left")).toBeHidden();
    await expect(frame(page)).toBeVisible();
    // Escape brings them back; the same button too
    await page.keyboard.press("Escape");
    await expect(lesson).toHaveAttribute("data-focus", "0");
    await expect(page.locator(".chrome-pill.top-right")).toBeVisible();
    await page.locator('.chrome-pill [data-action="focus"]').click();
    await expect(lesson).toHaveAttribute("data-focus", "1");
    await page.locator(".focus-exit").click();
    await expect(lesson).toHaveAttribute("data-focus", "0");
    // no progress bar of the steps
    await expect(page.locator("nav.progress")).toHaveCount(0);

    // the end card: only what exists (one exercise here: no « Exercice suivant »)
    await page.locator('[data-action="end-lesson"]').click();
    await page.locator('[data-action="end-lesson-confirm"]').click(); // A3: « Terminer » asks first
    const card = page.getByTestId("end-card");
    await expect(card).toBeVisible({ timeout: 30_000 });
    // A3: the big buttons, then the rest of the old card
    await expect(card.locator('[data-action="end-continue"]')).toHaveText(/On continue/);
    await expect(card.locator('[data-action="end-replay"]')).toHaveText(/Revoir le tableau/);
    await expect(card.locator('[data-action="end-share"]')).toHaveCount(0); // no link to share
    await expect(card.locator('[data-action="end-new"]')).toHaveText("Nouvelle leçon");
    await expect(card.locator('[data-action="end-new"]')).toHaveAttribute("href", "/");
    await expect(card.locator('[data-action="end-boards"]')).toHaveAttribute("href", "/tableaux");
    await expect(card.locator('[data-action="next-exercise"]')).toHaveCount(0);
    await card.locator('[data-action="end-close"]').click();
    await expect(card).toHaveCount(0);
    await expect(frame(page)).toBeVisible();
  });

  test("C2: the end card simply closes: the cross « × » or Escape, the final board stays", async ({ page }) => {
    await open(page);
    const card = page.getByTestId("end-card");
    await page.locator('[data-action="end-lesson"]').click();
    await page.locator('[data-action="end-lesson-confirm"]').click(); // A3: « Terminer » asks first
    await expect(card).toBeVisible({ timeout: 30_000 });
    const cross = card.getByRole("button", { name: "Fermer" });
    await expect(cross).toHaveText("×");
    // at the top right of the card
    const [c, x] = [await card.boundingBox(), await cross.boundingBox()];
    expect(x!.x + x!.width).toBeGreaterThan(c!.x + c!.width - 40);
    expect(x!.y).toBeLessThan(c!.y + 40);
    await cross.click();
    await expect(card).toHaveCount(0);
    await expect(page.locator(".end-veil")).toHaveCount(0);
    await expect(frame(page)).toBeVisible();
    // Escape does the same
    await open(page);
    await page.locator('[data-action="end-lesson"]').click();
    await page.locator('[data-action="end-lesson-confirm"]').click(); // A3: « Terminer » asks first
    await expect(card).toBeVisible({ timeout: 30_000 });
    await page.keyboard.press("Escape");
    await expect(card).toHaveCount(0);
    await expect(frame(page)).toBeVisible();
  });

  test("a new word is pinned in the right margin once it is free; a click goes back to its step", async ({ page }) => {
    await open(page, true);
    const pin = page.locator('[data-pin="word"]');
    // « Au programme » is in the margin at first: the pin waits until the camera went down
    await expect(pin).toBeVisible({ timeout: 120_000 });
    await expect(pin).toContainText("Débit");
    await expect(pin).toContainText("volume d'eau qui entre par seconde");
    expect(await page.locator(".pins .pin").count()).toBeLessThanOrEqual(3);
    await page.screenshot({ path: "e2e/captures/s14f-epingles.png" });
    await pin.click();
    await expect(frame(page)).toHaveAttribute("data-step", "s1");
  });
});

test.describe("narrow screen", () => {
  test.use({ viewport: { width: 900, height: 700 } });

  test("no pin", async ({ page }) => {
    await open(page, true);
    await expect(frame(page)).not.toHaveAttribute("data-step", "s1", { timeout: 120_000 });
    await expect(page.getByTestId("pins")).toHaveCount(0);
  });
});
