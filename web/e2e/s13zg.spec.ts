import { expect, test, type Page } from "@playwright/test";

import { begin, fakeFil, reservoir } from "./fil-fake";

// S13zg (trial of 08/12, evening), fake fil (no API, nothing paid). While a document is read,
// the board and « Bonjour » are there at once (D2: without the sign « Je lis ton document… »,
// the 1st notch of the start bar says it); `?dev=1`
// is kept after the card of the exercises found and the card of a missing figure; the window
// of an annex page opens on its paper and the real page takes it over (never a window without
// paper, never a second opening).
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

/** Watches each image: a window of an annex page (being written, or there) always shows paper:
 * the waiting page with its title, or the board's view inside the paper of an annex page (never
 * the notebook, never outside the paper); the dimming never without a window; the real page
 * never opens a second time over the waiting one. */
async function watchWindow(page: Page) {
  await page.evaluate(() => {
    const w = window as unknown as { __bad: string[]; __seen: { pending: number; page: number } };
    w.__bad = [];
    w.__seen = { pending: 0, page: 0 };
    let wasPending = false;
    const tick = () => {
      const frame = document.querySelector(".lesson-frame");
      const pending = document.querySelector<HTMLElement>('[data-testid="annex-pending"]');
      const open = frame?.getAttribute("data-annex") === "1";
      const dim = !!document.querySelector('[data-testid="annex-dim"], [data-testid="annex-backdrop"]');
      if (dim && !pending && !open) w.__bad.push("dimmed without a window");
      if (pending) {
        w.__seen.pending++;
        const bg = getComputedStyle(pending).backgroundColor;
        if (bg === "transparent" || bg === "rgba(0, 0, 0, 0)" || bg === "rgb(0, 0, 0)") w.__bad.push(`waiting page without paper (${bg})`);
        if (!pending.textContent?.trim()) w.__bad.push("waiting page without title");
      }
      if (open) {
        w.__seen.page++;
        const svg = frame!.querySelector<SVGSVGElement>(":scope > svg.board");
        const [, y, , h] = (svg?.getAttribute("viewBox") ?? "").split(" ").map(Number);
        const mid = y + h / 2;
        const onPaper = [...(svg?.querySelectorAll("g[data-annex]") ?? [])].some((g) => {
          const paper = g.querySelectorAll("rect")[2];
          const top = Number(paper?.getAttribute("y"));
          return mid >= top && mid <= top + Number(paper?.getAttribute("height"));
        });
        if (!onPaper) w.__bad.push(`window without paper (view ${Math.round(y)})`);
        if (svg && Number(getComputedStyle(svg).opacity) < 0.99) w.__bad.push("window faded");
        if (wasPending && frame!.getAttribute("data-annex-move") === "open") w.__bad.push("opened a second time over the waiting page");
      }
      if (pending || open) wasPending = !!pending;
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

test("S13zg: a question answered on the board: the window opens on its paper, the real page takes it over, no image without paper", async ({ page }) => {
  const raw = await reservoir(page);
  await fakeFil(page, { raw, forme: "tableau", hand: "Parce que la pente change.", voice: 1, miniHold: false });
  await page.goto("/lecon/nouvelle?enonce=x&vitesse=1&deroule=expose");
  await expect(frame(page)).toBeVisible({ timeout: 60_000 });
  await begin(page);
  await expect(frame(page)).toHaveAttribute("data-step", "s1", { timeout: 30_000 });
  await watchWindow(page);
  await ask(page, "Explique-moi dans un tableau pourquoi un cône.");
  await expect(frame(page)).toHaveAttribute("data-annex", "1", { timeout: 60_000 });
  await expect(frame(page)).not.toHaveAttribute("data-annex-move", "open");
  await page.waitForTimeout(1_500);
  await page.screenshot({ path: "e2e/captures/s13zg-annexe.png" });
  const watched = await page.evaluate(() => {
    const w = window as unknown as { __bad: string[]; __seen: { pending: number; page: number } };
    return { bad: [...new Set(w.__bad)], seen: w.__seen };
  });
  expect(watched.seen.page).toBeGreaterThan(0);
  expect(watched.bad).toEqual([]);
});
