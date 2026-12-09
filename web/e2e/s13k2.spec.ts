import { expect, test } from "@playwright/test";

import { signIn } from "./compte";

// S13k2: a statement that refers to a figure the document does not hold. The real (simulated)
// API, no fake fetch: the simulated reading flags « Figure N » as missing. The lesson waits on
// the card (nothing written), then starts with the figure sent, or without it.
const STATEMENT = "Exercice 1\nOn considère la machine dont le schéma est présenté sur la Figure 1. Donner la suite des micro-opérations de l'instruction ADD.";
// a 1 × 1 PNG: the simulated model does not look at it
const PNG = Buffer.from("iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mP8z8BQDwAEhQGAhKmMIQAAAABJRU5ErkJggg==", "base64");

/** What the lesson wrote on the board (none while the card waits). */
const written = (page: import("@playwright/test").Page) => page.locator(".lesson-frame [data-content]");

async function sendStatement(page: import("@playwright/test").Page): Promise<void> {
  await signIn(page); // B0e: no lesson without an account
  await page.goto("/lecon/nouvelle");
  const form = page.getByTestId("live-form");
  await form.locator('input[type="file"]').first().setInputFiles({ name: "enonce.txt", mimeType: "text/plain", buffer: Buffer.from(STATEMENT, "utf-8") });
  await form.locator('button[type="submit"]').click();
  await expect(page.getByTestId("figure-missing")).toBeVisible({ timeout: 60_000 });
}

test("a missing figure: the tutor says it and waits, then goes on without it", async ({ page }) => {
  await sendStatement(page);
  const card = page.getByTestId("figure-missing");
  await expect(card.getByTestId("figure-missing-message")).toContainText("« Figure 1 », que je n'ai pas");
  await expect(card.getByRole("button", { name: "Ajouter la figure" })).toBeVisible();
  // nothing of a lesson is written while the card waits (the greeting only)
  await expect(written(page)).toHaveCount(0);
  await card.getByRole("button", { name: "Continuer sans" }).click();
  await expect(page).toHaveURL(/figure=sans/);
  await expect(written(page).first()).toBeVisible({ timeout: 90_000 });
  await expect(page.getByTestId("figure-missing")).toHaveCount(0);
});

test("a missing figure: the photo sent is read alone and the lesson starts", async ({ page }) => {
  await sendStatement(page);
  const figure = page.waitForResponse((res) => /\/api\/entree\/[^/]+\/figure$/.test(new URL(res.url()).pathname));
  await page.getByTestId("figure-file").setInputFiles({ name: "figure.png", mimeType: "image/png", buffer: PNG });
  expect((await figure).status()).toBe(200);
  await expect(page).toHaveURL(/figure=ajoutee/);
  await expect(written(page).first()).toBeVisible({ timeout: 90_000 });
  await expect(page.getByTestId("figure-missing")).toHaveCount(0);
});
