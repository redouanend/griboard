// A3: the end of a lesson. « Terminer » asks first; the notebook zooms out whole above a band
// with the big buttons and the stars (sent once); « Revoir le tableau » plays it again without a
// call; « On continue » asks the tutor for more; the recap page (waiting screen, the
// essential, the quiz with a missed question asked again, the cards), kept: a second visit
// makes no call. The lesson is simulated in the browser (fil-fake.ts), /api/fin by routes.
import { expect, test, type Page } from "@playwright/test";

import { begin, calls, fakeFil, reservoir } from "./fil-fake";

test.use({ viewport: { width: 1280, height: 800 } });

const RECAP = {
  essentiel: ["Point un.", "Point deux.", "Point trois.", "Point quatre."],
  quiz: [
    { question: "Que mesure un débit ?", choix: ["Une longueur", "Un volume par seconde", "Une masse", "Une vitesse"], bonne: 1, explication: "Un volume qui passe chaque seconde." },
    { question: "Volume d'un cône ?", choix: ["Bh", "Bh/2", "Bh/3", "3Bh"], bonne: 2, explication: "Le tiers du cylindre." },
    { question: "Dernier réflexe ?", choix: ["L'unité", "Effacer", "Changer", "Ajouter 1"], bonne: 0, explication: "L'unité dit si c'est juste." },
  ],
  cartes: [1, 2, 3, 4, 5].map((n) => ({ recto: `Recto ${n}`, verso: `Verso ${n}` })),
};

interface FinLog { notes: unknown[]; posts: number; gets: number }

async function fakeFin(page: Page): Promise<FinLog> {
  const log: FinLog = { notes: [], posts: 0, gets: 0 };
  let kept = false;
  await page.route("**/api/fin/**", async (route) => {
    const req = route.request();
    const url = req.url();
    if (url.endsWith("/note")) {
      log.notes.push(req.postDataJSON());
      return route.fulfill({ json: { note: req.postDataJSON() } });
    }
    if (url.endsWith("/recap")) {
      if (req.method() === "GET") {
        log.gets += 1;
        return kept ? route.fulfill({ json: { titre: "Le réservoir", recap: RECAP } }) : route.fulfill({ status: 404, json: { detail: "Pas encore" } });
      }
      log.posts += 1;
      await new Promise((r) => setTimeout(r, 1500)); // the call takes a while: the waiting screen
      kept = true;
      return route.fulfill({ json: { titre: "Le réservoir", recap: RECAP, nouveau: true } });
    }
    return route.fulfill({ json: { note: null, recap: kept } });
  });
  return log;
}

async function open(page: Page): Promise<FinLog> {
  const log = await fakeFin(page);
  await fakeFil(page, { raw: await reservoir(page) });
  await page.goto("/lecon/nouvelle?enonce=x&vitesse=10");
  await expect(page.locator(".lesson-frame")).toBeVisible({ timeout: 60_000 });
  await begin(page);
  return log;
}

const viewBox = async (page: Page) =>
  ((await page.locator(".lesson-frame svg").first().getAttribute("viewBox")) ?? "").split(" ").map(Number);

async function finish(page: Page) {
  await page.locator('[data-action="end-lesson"]').click();
  const ask = page.getByTestId("finish-confirm");
  await expect(ask).toContainText("Tu auras un récap et un quiz");
  await ask.locator('[data-action="end-lesson-confirm"]').click();
  await expect(page.getByTestId("end-card")).toBeVisible({ timeout: 30_000 });
}

test("the end: confirmation, the board whole, the big buttons, the stars once, « Revoir » without a call", async ({ page }) => {
  const log = await open(page);
  // « Pas encore » on the confirmation keeps the lesson going
  await page.locator('[data-action="end-lesson"]').click();
  await page.locator('[data-action="end-lesson-cancel"]').click();
  await expect(page.getByTestId("finish-confirm")).toHaveCount(0);
  await expect(page.getByTestId("end-card")).toHaveCount(0);
  await page.waitForTimeout(500);
  const before = await viewBox(page);

  await finish(page);
  const end = page.getByTestId("end-card");
  // the notebook zooms out: a wider view than the lesson's, above the band
  await expect.poll(async () => (await viewBox(page))[2], { timeout: 10_000 }).toBeGreaterThan(before[2] * 1.2);
  const band = (await end.boundingBox())!;
  expect(band.y + band.height).toBeGreaterThan(700); // at the bottom
  const big = end.getByTestId("end-big");
  await expect(big.locator("[data-action]")).toHaveCount(5); // B1: « Télécharger » too
  await expect(big.locator('[data-action="download"]')).toHaveText(/Télécharger/);
  await expect(big.locator('[data-action="end-continue"]')).toHaveClass(/primary/);
  await expect(big.locator('[data-action="end-recap"]')).toHaveText(/Ton récap/);
  await expect(big.locator('[data-action="end-replay"]')).toHaveText(/Revoir le tableau/);
  await expect(big.locator('[data-action="end-continue"]')).toHaveText(/On continue/);
  await expect(big.locator('[data-action="end-quit"]')).toHaveAttribute("href", "/");
  await expect(big.locator('[data-action="end-share"]')).toHaveCount(0); // no link to share
  await expect(end.locator('[data-action="end-boards"]')).toBeVisible(); // the old card, below
  await page.screenshot({ path: "e2e/captures/a3-fin.png" });

  // the stars: 4, a comment, sent once
  const stars = end.getByTestId("end-stars");
  await expect(stars).toContainText("Il t'a plu, ce tableau ?");
  await stars.locator('[data-star="4"]').click();
  await stars.getByTestId("end-stars-comment").fill("Très clair");
  await stars.locator('[data-action="rate"]').click();
  await expect(end.getByTestId("end-stars-thanks")).toBeVisible();
  expect(log.notes).toEqual([{ etoiles: 4, commentaire: "Très clair" }]);

  // « Revoir le tableau »: from the start, nothing asked to the API
  const asked = (await calls(page)).length;
  await big.locator('[data-action="end-replay"]').click();
  await expect(end).toHaveCount(0);
  await expect(page.locator(".lesson-frame")).not.toHaveAttribute("data-status", "ended");
  await page.waitForTimeout(1500);
  expect((await calls(page)).length).toBe(asked);

  // ended again: the band comes back, the stars are not asked a second time
  await finish(page);
  await expect(page.getByTestId("end-stars")).toHaveCount(0);
});

// R23: the post-it of the stars and every button seen whole inside the card, without scrolling,
// on a 1280 × 800 and a 1280 × 720 screen
for (const height of [800, 720]) {
  test(`R23: the whole end card fits a 1280 × ${height} screen, the stars' post-it included`, async ({ page }) => {
    await page.setViewportSize({ width: 1280, height });
    await open(page);
    await finish(page);
    const end = page.getByTestId("end-card");
    await expect(end.getByTestId("end-stars")).toBeVisible();
    await page.waitForTimeout(600);
    const card = (await end.boundingBox())!;
    expect(card.y).toBeGreaterThanOrEqual(0);
    expect(card.y + card.height).toBeLessThanOrEqual(height);
    const inside = async (sel: string) => {
      for (const one of await end.locator(sel).all()) {
        const r = (await one.boundingBox())!;
        expect(r.y, `${sel} cut at the top`).toBeGreaterThanOrEqual(card.y);
        expect(r.y + r.height, `${sel} cut at the bottom`).toBeLessThanOrEqual(card.y + card.height);
        expect(r.x + r.width).toBeLessThanOrEqual(card.x + card.width);
      }
    };
    await inside("[data-testid='end-stars']");
    await inside("[data-star]");
    await inside("[data-testid='end-big'] [data-action]");
    await inside("[data-testid='visite-offer']");
    await inside("[data-action='end-boards']");
    expect(await end.evaluate((el) => el.scrollHeight - el.clientHeight), "the card scrolls").toBeLessThanOrEqual(1);
    await page.screenshot({ path: `e2e/captures/r23-3-fin-${height}-apres.png` });
  });
}

test("« On continue » asks the tutor to go further", async ({ page }) => {
  await open(page);
  await finish(page);
  await page.locator('[data-action="end-continue"]').click();
  await expect(page.getByTestId("end-card")).toHaveCount(0);
  await expect.poll(async () => (await calls(page)).some((c) => /plus loin/.test(JSON.stringify(c))), { timeout: 15_000 }).toBe(true);
});

test("the recap: waiting screen, the essential, the quiz, the cards; kept: no second call", async ({ page }) => {
  const log = await open(page);
  await finish(page);
  const link = page.locator('[data-action="end-recap"]');
  const href = (await link.getAttribute("href"))!;
  expect(href).toMatch(/^\/lecon\/[^/]+\/recap$/);
  await link.click();
  await expect(page.getByTestId("recap-wait")).toBeVisible({ timeout: 30_000 });
  await expect(page.getByTestId("recap-wait")).toContainText("Je relis ton tableau");
  await expect(page.getByTestId("recap-essentiel").locator("li")).toHaveCount(4, { timeout: 15_000 });
  expect(log.posts).toBe(1);

  // the quiz: a wrong answer corrected at once, asked again at the end
  const quiz = page.getByTestId("quiz");
  await quiz.locator('[data-choice="0"]').click();
  await expect(quiz.getByTestId("quiz-feedback")).toHaveAttribute("data-good", "0");
  await expect(quiz.getByTestId("quiz-feedback")).toContainText("Un volume qui passe chaque seconde.");
  await expect(quiz.locator('[data-choice="1"]')).toHaveAttribute("data-state", "right");
  await quiz.locator('[data-action="quiz-next"]').click();
  await quiz.locator('[data-choice="2"]').click();
  await expect(quiz.getByTestId("quiz-feedback")).toHaveAttribute("data-good", "1");
  await quiz.locator('[data-action="quiz-next"]').click();
  await quiz.locator('[data-choice="0"]').click();
  await quiz.locator('[data-action="quiz-next"]').click();
  await expect(quiz.getByTestId("quiz-retry")).toBeVisible();
  await quiz.locator('[data-choice="1"]').click();
  await quiz.locator('[data-action="quiz-next"]').click();
  await expect(page.getByTestId("quiz-score")).toContainText("2 sur 3");

  // the cards: turned, shuffled
  const cards = page.getByTestId("cards");
  await expect(cards.locator(".memory-card")).toHaveCount(5);
  const first = cards.locator('[data-card="0"]');
  await first.click();
  await expect(first).toHaveAttribute("data-side", "verso");
  await expect(first).toContainText("Verso 1");
  const order = async () => cards.locator(".memory-card").evaluateAll((els) => els.map((e) => e.getAttribute("data-card")).join(""));
  const was = await order();
  await cards.locator('[data-action="cards-shuffle"]').click();
  expect(await order()).not.toBe(was);
  await page.screenshot({ path: "e2e/captures/a3-recap.png", fullPage: true });

  // a second visit: the recap kept, no second call
  await page.reload();
  await expect(page.getByTestId("recap-essentiel").locator("li")).toHaveCount(4, { timeout: 30_000 });
  expect(log.posts).toBe(1);
});
