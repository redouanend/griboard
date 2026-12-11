import { expect, test, type Page } from "@playwright/test";

import { begin, fakeFil, reservoir } from "./fil-fake";

// S13zg (trial of 08/12, evening), fake fil (no API, nothing paid). While a document is read,
// the board and « Bonjour » are there at once (D2: without the sign « Je lis ton document… »,
// the 1st notch of the start bar says it); `?dev=1`
// is kept after the card of the exercises found and the card of a missing figure; A2: an
// answer on the board is written in its zone, never in a window over the notebook.
const frame = (page: Page) => page.locator(".lesson-frame");
const LOADING = "Le tuteur prépare ta leçon";

test("S13zg: a document being read: the board and « Bonjour » at once, never the sign « Je lis ton document… » (D2)", async ({ page }) => {
  const raw = await reservoir(page);
  await fakeFil(page, { raw, reading: 12_000 });
  await page.goto("/lecon/nouvelle?lecture=abc123&mode=exercise&arrets=guide&vitesse=1");
  // the board long before the reading ends (12 s): never the bare waiting line meanwhile
  await expect(frame(page)).toBeVisible({ timeout: 4_000 });
  const sign = page.getByTestId("reading-sign");
  await expect(sign).toHaveCount(0); // D2: the start bar says it (its 1st notch)
  await expect(page.getByText(LOADING)).toHaveCount(0);
  await begin(page);
  // « Bonjour » is the opening step `accueil` (its subtitle is not text of the frame)
  await expect(frame(page)).toHaveAttribute("data-step", "accueil", { timeout: 6_000 });
  await expect(sign).toHaveCount(0); // still read while the tutor says hello, without the sign
  await page.screenshot({ path: "e2e/captures/s13zg-lecture.png" });
  // read: the title of the document and the lesson come
  // (the fake reading sends no thumbnail nor name: no card « Ton document » here)
  await expect(frame(page)).toHaveAttribute("data-step", "s1", { timeout: 60_000 });
});

test("S13zg: `?dev=1` is kept after the card of the exercises found, then after the card of a missing figure", async ({ page }) => {
  const raw = await reservoir(page);
  const found = [
    { index: 0, title: "Exercice 1", start: "Un réservoir conique…" },
    { index: 1, title: "Exercice 2", start: "On considère la machine…" },
  ];
  await fakeFil(page, { raw, reading: 300, found, missing: "Ton énoncé parle de la « Figure 1 », que je n'ai pas." });
  await page.goto("/lecon/nouvelle?lecture=abc123&mode=exercise&arrets=guide&vitesse=1&dev=1");
  const choice = page.getByTestId("exercise-choice");
  await expect(choice).toBeVisible({ timeout: 60_000 });
  await expect(page.getByTestId("reading-sign")).toHaveCount(0); // read: the card says so
  await choice.locator('[data-action="pick-exercise"]').click();
  await expect(page).toHaveURL(/exercice=\d/);
  await expect(page).toHaveURL(/[?&]dev=1(&|$)/);
  const card = page.getByTestId("figure-missing");
  await expect(card).toBeVisible({ timeout: 60_000 });
  await card.locator('[data-action="without-figure"]').click();
  await expect(page).toHaveURL(/figure=sans/);
  await expect(page).toHaveURL(/[?&]dev=1(&|$)/);
  await expect(frame(page)).toBeVisible({ timeout: 60_000 });
});

/** A2: watches each image while a question is answered on the board: never a window over the
 * notebook (no dimming, no frozen board behind, no opening animation), the note « being
 * written » small and readable, and the answer, once there, in its zone of the board. */
async function watchWindow(page: Page) {
  await page.evaluate(() => {
    const w = window as unknown as { __bad: string[]; __seen: { pending: number; page: number } };
    w.__bad = [];
    w.__seen = { pending: 0, page: 0 };
    const tick = () => {
      const frame = document.querySelector(".lesson-frame");
      const pending = document.querySelector<HTMLElement>('[data-testid="annex-pending"]');
      const open = frame?.getAttribute("data-annex") === "1";
      if (document.querySelector('[data-testid="annex-dim"], [data-testid="annex-backdrop"]')) w.__bad.push("a window over the notebook");
      if (frame?.hasAttribute("data-annex-move")) w.__bad.push("a page opening");
      if (pending) {
        w.__seen.pending++;
        if (!pending.textContent?.trim()) w.__bad.push("note without title");
      }
      if (open) {
        w.__seen.page++;
        const svg = frame!.querySelector<SVGSVGElement>(":scope > svg.board");
        if (!svg?.querySelector('g[data-annex][data-zone="1"]')) w.__bad.push("an answer without its zone");
        if (svg && Number(getComputedStyle(svg).opacity) < 0.99) w.__bad.push("board faded");
      }
      requestAnimationFrame(tick);
    };
    requestAnimationFrame(tick);
  });
}

async function ask(page: Page, text: string) {
  await page.keyboard.press("c");
  const bar = page.getByTestId("answer-bar");
  await bar.getByLabel("Ta question").fill(text);
  await bar.getByRole("button", { name: "Envoyer" }).click();
}

test("S13zg, A2: a question answered on the board: written in its zone, never a window over the notebook", async ({ page }) => {
  const raw = await reservoir(page);
  await fakeFil(page, { raw, forme: "tableau", hand: "Parce que la pente change.", voice: 1, miniHold: false });
  await page.goto("/lecon/nouvelle?enonce=x&vitesse=1&deroule=expose");
  await expect(frame(page)).toBeVisible({ timeout: 60_000 });
  await begin(page);
  await expect(frame(page)).toHaveAttribute("data-step", "s1", { timeout: 30_000 });
  await watchWindow(page);
  await ask(page, "Explique-moi dans un tableau pourquoi un cône.");
  await expect(frame(page)).toHaveAttribute("data-annex", "1", { timeout: 60_000 });
  await page.waitForTimeout(1_500);
  await page.screenshot({ path: "e2e/captures/s13zg-annexe.png" });
  const watched = await page.evaluate(() => {
    const w = window as unknown as { __bad: string[]; __seen: { pending: number; page: number } };
    return { bad: [...new Set(w.__bad)], seen: w.__seen };
  });
  expect(watched.seen.page).toBeGreaterThan(0);
  expect(watched.bad).toEqual([]);
});
