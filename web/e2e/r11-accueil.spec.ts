import { expect, test } from "@playwright/test";

import { signIn } from "./compte";

// R11 (essai du 10/12 18 h 28): the home page. 76: the title is never cut, from 360 px to
// 1 440 px. 74: the first click on « Allons au tableau » goes to the lesson (never a field
// emptied while the page stays) and the board comes quickly; to run on a production build
// (`npm run build`, `npx next start -p 3100`, then PW_WEB_PORT=3100), with the simulated API.
const WIDTHS = [360, 390, 414, 480, 600, 720, 768, 900, 1024, 1199, 1200, 1280, 1366, 1399, 1400, 1440];

test("R11: the title of the home page is never cut, from 360 px to 1 440 px", async ({ page }) => {
  await page.emulateMedia({ reducedMotion: "reduce" }); // written at once
  for (const width of WIDTHS) {
    await page.setViewportSize({ width, height: 800 });
    await page.goto("/");
    const title = page.getByTestId("home-title");
    await expect(title).toHaveAttribute("data-written", "1", { timeout: 10_000 });
    // the rows as drawn on the screen: inside the window, never past its left or right edge
    const boxes = await title.locator("text").evaluateAll((els) => els.map((el) => {
      const r = el.getBoundingClientRect();
      return { left: r.left, right: r.right };
    }));
    expect(boxes.length, `${width} px`).toBeGreaterThan(0);
    for (const b of boxes) {
      expect(b.left, `${width} px: cut on the left`).toBeGreaterThanOrEqual(0);
      expect(b.right, `${width} px: cut on the right`).toBeLessThanOrEqual(width);
    }
  }
});

test("R11: the title stays whole when the window is narrowed after it was written", async ({ page }) => {
  await page.setViewportSize({ width: 1440, height: 800 });
  await page.goto("/");
  const title = page.getByTestId("home-title");
  await expect(title).toHaveAttribute("data-written", "1", { timeout: 15_000 });
  for (const width of [...WIDTHS].reverse()) {
    await page.setViewportSize({ width, height: 800 });
    await page.waitForTimeout(150); // the width observed, the rows laid out again
    const boxes = await title.locator("text").evaluateAll((els) => els.map((el) => {
      const r = el.getBoundingClientRect();
      return { left: r.left, right: r.right };
    }));
    for (const b of boxes) {
      expect(b.left, `${width} px: cut on the left`).toBeGreaterThanOrEqual(0);
      expect(b.right, `${width} px: cut on the right`).toBeLessThanOrEqual(width);
    }
  }
});

test("R11 (76): the shelf « Mes tableaux » kept open never covers the title of a narrow window", async ({ page }) => {
  const boards = [{ id: "t1", title: "Réservoir conique", subject: "maths", mode: "exercise", date: new Date().toISOString(), state: "en_cours", query: "enonce=x" }];
  await page.addInitScript((value) => {
    window.localStorage.setItem("griboard.tableaux", value);
    window.localStorage.setItem("griboard.etagere", "1"); // opened once on a large screen
  }, JSON.stringify({ v: 1, boards }));
  await page.emulateMedia({ reducedMotion: "reduce" });
  for (const width of [1440, 1280, 1199, 1100, 1024, 900, 768, 600, 1440]) {
    await page.setViewportSize({ width, height: 800 });
    await page.goto("/");
    const title = page.getByTestId("home-title");
    await expect(title).toHaveAttribute("data-written", "1", { timeout: 10_000 });
    await expect(page.getByTestId("shelf").or(page.getByTestId("shelf-icon")).first()).toBeVisible();
    // each row of the title is seen at its left end and at its right end: nothing over it
    const hidden = await title.locator("text").evaluateAll((els) => els.flatMap((el) => {
      const r = el.getBoundingClientRect();
      const y = r.top + r.height / 2;
      return [r.left + 2, r.right - 2].filter((x) => {
        const top = document.elementFromPoint(x, y);
        return !top || !top.closest("[data-testid=home-title]");
      }).map((x) => Math.round(x));
    }));
    expect(hidden, `${width} px: the title covered at x =`).toEqual([]);
  }
  // still open on a large screen (the choice kept), folded on a narrow one
  await expect(page.getByTestId("shelf")).toBeVisible();
});

test("R11 (74): one click goes to the lesson, the board comes quickly", async ({ page }) => {
  await signIn(page);
  await page.goto("/");
  const field = page.locator("#home-ask");
  await field.fill("C'est quoi une dérivée ?");
  const t0 = Date.now();
  await page.locator('[data-action="home-start"]').click();
  // the first click is enough: the page of the lesson, never the home page with an empty field
  await expect(page).toHaveURL(/\/lecon\/nouvelle\?/, { timeout: 5_000 });
  const url = Date.now() - t0;
  await page.locator('[data-action="tutor-go"]').click({ timeout: 30_000 });
  const start = page.locator('[data-action="start"]');
  await expect(start.or(page.locator(".lesson-frame[data-started]")).first()).toBeVisible({ timeout: 60_000 });
  if (await start.isVisible()) await start.click();
  await expect(page.locator(".lesson-frame")).toBeVisible({ timeout: 60_000 });
  const board = Date.now() - t0;
  console.log(`R11 74: page de la leçon ${url} ms, tableau ${board} ms après le clic`);
  expect(board).toBeLessThan(20_000);
});
