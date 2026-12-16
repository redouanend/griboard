// A2: the one-click unsubscribe page of the reminders (/rappels?jeton=…) and the switch
// « Recevoir des rappels » of « Mon compte ». Simulated API (fake Google, fake e-mails: the
// token is signed with the development key of `app/emails/rappels.py`). Captures in
// docs/recette/mails/ (ignored by git).
import { createHmac } from "node:crypto";

import { expect, test, type Page } from "@playwright/test";

import { signIn } from "./compte";

const SHOTS = "../docs/recette/mails";
const DEV_KEY = "griboard-rappels-dev"; // EMAIL_PROVIDER=fake only (rappels.DEV_KEY)

function tokenOf(id: string): string {
  const signature = createHmac("sha256", DEV_KEY).update(`griboard-rappels-v1:${id}`).digest("hex").slice(0, 32);
  return `${id}.${signature}`;
}

async function me(page: Page): Promise<{ id: string; rappels?: boolean }> {
  const body = (await (await page.request.get("/api/auth/moi")).json()) as { eleve: { id: string; rappels?: boolean } };
  return body.eleve;
}

test("A2: the one-click link unsubscribes, « Annuler » takes it back, a forged link is refused", async ({ page }) => {
  await signIn(page);
  const { id, rappels } = await me(page);
  expect(rappels).toBe(true); // on by default
  // the link of the e-mail opened in a browser without the account's cookies
  await page.context().clearCookies();
  await page.setViewportSize({ width: 1000, height: 800 });
  await page.goto(`/rappels?jeton=${encodeURIComponent(tokenOf(id))}`);
  const card = page.getByTestId("reminders-page");
  await expect(card).toHaveAttribute("data-state", "off", { timeout: 30_000 });
  await expect(card.locator("h1")).toHaveText("Tu ne recevras plus de rappels");
  await expect(card).toContainText("connexion et de paiement arrivent toujours");
  await page.screenshot({ path: `${SHOTS}/a2-desinscription.png`, fullPage: true });
  // « Annuler »: the reminders come back
  await card.locator('[data-action="reminders-cancel"]').click();
  await expect(card).toHaveAttribute("data-state", "on");
  await page.screenshot({ path: `${SHOTS}/a2-annuler.png`, fullPage: true });
  // a forged token: refused, nothing changed
  await page.goto(`/rappels?jeton=${encodeURIComponent(`${id}.0000000000000000ffffffffffffffff`)}`);
  await expect(card).toHaveAttribute("data-state", "error", { timeout: 30_000 });
  await expect(card.locator("h1")).toHaveText("Lien non valide");
  await page.screenshot({ path: `${SHOTS}/a2-lien-invalide.png`, fullPage: true });
  // the RFC 8058 POST (as Gmail sends it: no cookie, the form body) also unsubscribes
  const post = await page.request.post(`/api/rappels/desinscription?jeton=${encodeURIComponent(tokenOf(id))}`, {
    form: { "List-Unsubscribe": "One-Click" },
    headers: { Cookie: "" },
  });
  expect(post.ok()).toBe(true);
  expect(await post.json()).toEqual({ rappels: false });
});

test("A2: the switch « Recevoir des rappels » of « Mon compte »", async ({ page }) => {
  await signIn(page);
  await page.setViewportSize({ width: 1200, height: 1000 });
  await page.goto("/compte");
  await expect(page.getByTestId("account-page")).toHaveAttribute("data-connecte", "1", { timeout: 30_000 });
  const card = page.getByTestId("account-reminders");
  const box = card.locator('[data-action="account-reminders"]');
  await expect(card).toContainText("Recevoir des rappels");
  await expect(box).toBeChecked();
  await card.scrollIntoViewIfNeeded();
  await card.screenshot({ path: `${SHOTS}/a2-compte-interrupteur.png` });
  await card.locator(".cp-switch").click();
  await expect(box).not.toBeChecked();
  await expect(box).toBeEnabled();
  expect((await me(page)).rappels).toBe(false);
  // kept after a reload
  await page.reload();
  await expect(page.getByTestId("account-page")).toHaveAttribute("data-connecte", "1", { timeout: 30_000 });
  await expect(page.locator('[data-action="account-reminders"]')).not.toBeChecked();
  await card.locator(".cp-switch").click();
  await expect(box).toBeChecked();
  await expect(box).toBeEnabled();
  expect((await me(page)).rappels).toBe(true);
  // the privacy policy says it
  await page.goto("/confidentialite#rappels");
  await expect(page.getByTestId("legal-reminders")).toContainText("Au plus un rappel tous les 3 jours");
});
