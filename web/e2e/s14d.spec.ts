import { expect, test, type Page } from "@playwright/test";

import { billingOf, COMPARISON, DEFAULT_GRID, euros, INCLUDED, PERIODES, PHRASES, type OffreKey } from "../src/lib/offers/offers";

import { signIn } from "./compte";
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
  await signIn(page); // B0e: an account from the first click
  await page.goto("/");
  await page.locator("#home-ask").fill("Un réservoir conique se remplit à 2 m³/min. À quelle vitesse monte l'eau ?");
  await page.locator('[data-action="home-start"]').click();
  await expect(page).toHaveURL(/\/lecon\/nouvelle\?.*carte=1/);
}

/** C2: the voices of the card, without sound: each `play` and `pause` of an audio element kept
 * (`play:lea`, `pause`), the preview of a tutor answered here (no voice asked to the API). */
async function spyVoices(page: Page): Promise<() => Promise<string[]>> {
  await page.route("**/api/voix/tuteurs/*/dire/apercu", (route) => {
    const id = route.request().url().match(/tuteurs\/([^/]+)\/dire/)![1];
    return route.fulfill({ json: { url: `/voix-test/${id}.wav`, text: "" } });
  });
  await page.addInitScript(() => {
    const w = window as unknown as { __voices: string[] };
    w.__voices = [];
    HTMLMediaElement.prototype.play = function (this: HTMLMediaElement) {
      const m = this.src.match(/voix-test\/([a-z]+)\.wav/);
      if (m) w.__voices.push(`play:${m[1]}`);
      return Promise.resolve();
    };
    HTMLMediaElement.prototype.pause = function (this: HTMLMediaElement) {
      if (/voix-test\//.test(this.src)) w.__voices.push("pause");
    };
  });
  return () => page.evaluate(() => (window as unknown as { __voices: string[] }).__voices);
}

test("S14d: first lesson: the four tutors with portrait, a click chooses and plays the voice, the lesson waits for the choice", async ({ page }) => {
  const voices = await spyVoices(page);
  await fakeFil(page, { raw: await reservoir(page), tutor: TUTOR("samuel", "Samuel") });
  await ask(page);
  await expect(card(page)).toHaveAttribute("data-mode", "first");
  await expect(card(page).getByRole("heading", { name: "Avec qui tu veux travailler ?" })).toBeVisible();
  for (const [id, name] of [["lea", "Léa"], ["hugo", "Hugo"], ["ines", "Inès"], ["samuel", "Samuel"]]) {
    const one = card(page).locator(`[data-tutor="${id}"]`);
    await expect(one).toContainText(name);
    await expect(one.locator("img")).toHaveAttribute("src", `/tuteurs/${id}.svg`);
  }
  // C2: no « Écouter » button any more
  await expect(card(page).getByRole("button", { name: /Écouter/ })).toHaveCount(0);
  await expect(card(page).locator('[data-action="tutor-listen"]')).toHaveCount(0);
  // the default tutor is preselected; the lesson is written behind but not started
  await expect(card(page).locator('[data-tutor="samuel"] .tutor-choice-pick')).toHaveAttribute("aria-pressed", "true");
  await expect(page.locator('[data-action="tutor-go"]')).toHaveText("C'est parti avec Samuel");
  await expect(page.locator(".lesson-frame")).toBeVisible({ timeout: 60_000 });
  await expect(page.locator(".lesson-frame[data-started]")).toHaveCount(0);
  // C2: until the tutor is chosen, only the paper and the card: no pill, no bottom bar, no
  // subtitle, no Gribou, nothing on the board
  await expect(page.locator(".lesson")).toHaveAttribute("data-bare", "1");
  for (const hidden of [".lesson-top", ".chrome-pill.top-left", ".chrome-pill.top-right", ".lesson-controls", ".ask-input", ".lesson-frame svg.board"]) {
    await expect(page.locator(hidden).first()).toBeHidden();
  }
  await expect(page.getByText("Le tuteur prépare ta leçon")).toHaveCount(0);
  expect(await voices()).toEqual([]); // nothing is heard before a click
  // C2: a click on a tutor chooses it and plays its voice at once, the card stays
  await card(page).locator('[data-tutor="hugo"] .tutor-choice-pick').click();
  await expect(card(page).locator('[data-tutor="hugo"] .tutor-choice-pick')).toHaveAttribute("aria-pressed", "true");
  await expect(page.locator('[data-action="tutor-go"]')).toHaveText("C'est parti avec Hugo");
  await expect.poll(voices).toContain("play:hugo");
  await expect(card(page)).toBeVisible();
  // a click on another one cuts the first voice and plays the second
  // Léa is chosen: kept in the browser, the lesson changes tutor, then starts
  await card(page).locator('[data-tutor="lea"] .tutor-choice-pick').click();
  await expect(page.locator('[data-action="tutor-go"]')).toHaveText("C'est parti avec Léa");
  await expect.poll(voices).toContain("play:lea");
  const heard = await voices();
  expect(heard.filter((v) => v.startsWith("play:"))).toEqual(["play:hugo", "play:lea"]);
  expect(heard.slice(heard.indexOf("play:hugo") + 1, heard.indexOf("play:lea"))).toContain("pause");
  await page.screenshot({ path: "e2e/captures/s14d-tuteurs.png" });
  await page.locator('[data-action="tutor-go"]').click();
  await expect(card(page)).toHaveCount(0);
  await expect(page.locator(".lesson-frame[data-started]")).toBeVisible({ timeout: 60_000 });
  // the card gone: the voice of the card is cut, the pills and the bottom bar are back
  expect((await voices()).at(-1)).toBe("pause");
  await expect(page.locator(".lesson")).not.toHaveAttribute("data-bare", "1");
  await expect(page.locator(".chrome-pill.top-right")).toBeVisible();
  await expect(page.locator(".ask-input")).toBeVisible();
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

test("S14d: a free student: « N min », « Voir les offres » (P2), and Gribou at the bottom left", async ({ page }) => {
  await page.goto("/");
  await expect(pill(page)).toHaveAttribute("data-plan", "gratuit");
  await expect(pill(page)).toContainText(/\d+ min/); // B0b: the real balance of the API
  await expect(pill(page).getByRole("button", { name: "Voir les offres" })).toBeVisible();
  const gribou = await page.getByTestId("home-gribou").boundingBox();
  const view = page.viewportSize()!;
  expect(gribou!.x).toBeLessThan(40);
  expect(gribou!.y + gribou!.height).toBeGreaterThan(view.height - 40);
});

test("S14d: a subscriber (developer setting) sees only the minutes left", async ({ page }) => {
  await page.goto("/?offre=abonne");
  await expect(pill(page)).toHaveAttribute("data-plan", "abonne");
  await expect(pill(page)).toHaveText(/^\d+ min de tableau$/);
  await expect(page.locator('[data-action="major-open"]')).toHaveCount(0);
  // kept in the browser, until the setting says otherwise
  await page.goto("/");
  await expect(pill(page)).toHaveAttribute("data-plan", "abonne");
  await page.goto("/?offre=gratuit");
  await expect(pill(page)).toHaveAttribute("data-plan", "gratuit");
});

test("T1: the window « Passer à Major »: Mensuel / Trimestriel / Annuel, three cards, the Pass apart", async ({ page }) => {
  // B0a: paying asks an account first (e2e/b0a-comptes.spec.ts): here a student signed in
  await page.route("**/api/auth/moi", (r) => r.fulfill({ json: { comptes: true, connecte: true, eleve: { id: "s14d", email: "eleve@exemple.fr", nom: null, age: 17 } } }));
  // B0c: « Choisir » asks the API for a Checkout; here it answers that the offer is not
  // available (the payment itself: e2e/b0c-stripe.spec.ts)
  const asked: unknown[] = [];
  await page.route("**/api/paiement/checkout", (r) => {
    asked.push(r.request().postDataJSON());
    return r.fulfill({ status: 503, json: { detail: "Cette offre n'est pas disponible pour l'instant." } });
  });
  const outside: string[] = [];
  page.on("request", (r) => {
    if (!/^(http:\/\/(localhost|127\.0\.0\.1)|data:|blob:)/.test(r.url())) outside.push(r.url());
  });
  await page.goto("/");
  await page.locator('[data-action="major-open"]').click();
  await expect(dialog(page).getByRole("dialog", { name: "Les offres Griboard" })).toBeVisible();
  // T1: the switch, then three cards per period (values of the default copy of api/app/grille.py)
  const offer = (id: string) => DEFAULT_GRID.offres.find((o) => o.id === id)!;
  const switches = dialog(page).locator('[data-action="major-period"]');
  await expect(switches).toHaveText(PERIODES.map((p) => p.label));
  await expect(switches.first()).toHaveAttribute("aria-pressed", "true");
  const cards = dialog(page).locator(".major-grid > li");
  for (const { id: periode, label } of PERIODES) {
    await dialog(page).getByRole("button", { name: label, exact: true }).click();
    await expect(dialog(page).locator(`[data-period="${periode}"]`)).toHaveAttribute("aria-pressed", "true");
    await expect(cards).toHaveCount(3);
    for (const [i, offre] of (["essentiel", "plus", "intensif"] as OffreKey[]).entries()) {
      const o = offer(`${offre}_${periode}`);
      const one = cards.nth(i);
      await expect(one).toHaveAttribute("data-offer", o.id);
      await expect(one.locator(".major-icon svg")).toHaveCount(1);
      await expect(one.locator(".major-name")).toHaveText(o.nom);
      await expect(one.locator(".major-minutes")).toHaveText(`${o.minutes} min de tableau par mois`);
      await expect(one.locator(".major-phrase")).toHaveText(PHRASES[offre]);
      await expect(one.locator(".major-ticks li")).toHaveText([...INCLUDED]);
      await expect(one.locator(".major-price")).toHaveText(`${euros(o.cents)} /mois`);
      await expect(one.locator(".major-billing")).toHaveText(billingOf(o));
    }
    // Plus framed, the only one
    await expect(dialog(page).locator(".major-grid > li.featured")).toHaveCount(1);
    await expect(cards.nth(1)).toHaveClass(/featured/);
    await expect(cards.nth(1)).toHaveCSS("border-top-width", "2px");
  }
  // the three cards on one row
  const [c1, c3] = [await cards.nth(0).boundingBox(), await cards.nth(2).boundingBox()];
  expect(Math.abs(c1!.y - c3!.y)).toBeLessThan(2);
  // the Pass révision apart, under the cards
  const pass = dialog(page).getByTestId("major-pass");
  await expect(pass.locator(".major-name")).toHaveText(offer("pass").nom);
  await expect(pass).toContainText(`${offer("pass").minutes} min de tableau pendant ${offer("pass").jours} jours`);
  await expect(pass.locator(".major-price")).toHaveText(euros(offer("pass").cents));
  expect((await pass.boundingBox())!.y).toBeGreaterThan(c1!.y + c1!.height);
  // no student offer any more, no « packs », none of the words of the avenant, minutes never in hours
  await expect(dialog(page).locator('[data-offer="etudiant"], [data-action="major-student"]')).toHaveCount(0);
  const words = (await dialog(page).innerText()).toLowerCase();
  for (const w of ["pack", "étudiant", "parcours", "programme", "carnet", "fiche de révision", "dossier de révision"]) expect(words, w).not.toContain(w);
  await expect(dialog(page).locator(".major-grid")).not.toContainText(/\d\s?h\b|heure/);
  await expect(dialog(page).getByTestId("major-compare")).toContainText(`Prof particulier ≈ 30 €/h · Griboard ≈ ${COMPARISON.major} €/h`);
  await expect(dialog(page).locator(".major-asset")).toHaveCount(2);
  // B0e: the CGV box first (nothing asked to the API without it)
  await dialog(page).getByRole("button", { name: "Annuel", exact: true }).click();
  const choose = cards.nth(1).getByRole("button", { name: "Choisir" });
  await expect(dialog(page).getByTestId("major-note")).toHaveText("");
  await choose.click();
  await expect(dialog(page).getByTestId("major-note")).toContainText("CGV");
  expect(asked).toEqual([]);
  await dialog(page).locator('[data-action="major-cgv"]').check();
  await choose.click();
  await expect(dialog(page).getByTestId("major-note")).toContainText("pas disponible");
  expect(asked[0]).toEqual({ offre: "plus_annuel", suite: "/", cgv: true });
  await expect(dialog(page).getByTestId("major-vat")).toContainText("TVA non applicable, art. 293 B du CGI");
  await page.screenshot({ path: "e2e/captures/t1-offres.png" });
  await pass.getByRole("button", { name: "Choisir" }).click();
  await expect.poll(() => asked.length).toBe(2);
  expect(asked[1]).toMatchObject({ offre: "pass" });
  // « Envoyer à mes parents » does nothing yet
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
  await expect(page.locator(".time-pill.at-lesson")).toContainText(/\d+ min/); // B0b: the real balance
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
