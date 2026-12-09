// C3: the lesson screen and the card of the tutors stay light like the mock-up whatever the
// theme of the device; « Tableau sombre » turns the paper and the interface dark together. No
// band at the top (the board itself shows behind the pills) and the « Au programme » is not
// left as a strip behind the top right pill when the camera goes down to step 1. The calls to
// the API that writes the lesson are simulated in the browser (fil-fake.ts): no model called.
import { expect, test, type Page } from "@playwright/test";

import { signIn } from "./compte";
import { begin, fakeFil, reservoir } from "./fil-fake";

const SETTINGS_KEY = "griboard.reglages";
const WHITE = "rgb(255, 255, 255)";
const PAPER = "rgb(251, 248, 241)"; // #FBF8F1
const TUTOR = { id: "samuel", name: "Samuel", gender: "", color: "#3B5B8C", summary: "", voice: "x", relances: {} };
const frame = (page: Page) => page.locator(".lesson-frame");
const bg = (page: Page, selector: string) => page.locator(selector).first().evaluate((el) => getComputedStyle(el).backgroundColor);
const paper = (page: Page) => frame(page).locator("svg.board").first().evaluate((el) => el.querySelector("g > rect")?.getAttribute("fill")?.toUpperCase());

async function open(page: Page, speed = 10): Promise<void> {
  await fakeFil(page, { raw: await reservoir(page) });
  await page.goto(`/lecon/nouvelle?enonce=x&vitesse=${speed}`);
  await expect(frame(page)).toBeVisible({ timeout: 60_000 });
  await begin(page);
}

test.use({ viewport: { width: 1280, height: 720 }, colorScheme: "dark" });

test("C3: a dark device: the lesson stays light (pills, bottom bar, menu, paper), no band at the top", async ({ page }) => {
  await open(page);
  await expect(page.locator(".lesson")).toHaveAttribute("data-theme", "light");
  expect(await bg(page, ".chrome-pill.top-left")).toBe(WHITE);
  expect(await bg(page, ".chrome-pill.top-right")).toBe(WHITE);
  expect(await bg(page, ".answer-bar")).toBe(WHITE);
  expect(await paper(page)).toBe("#FBF8F1");
  // no band and no veil behind the pills: the board itself
  const band = await page.locator(".lesson-top").evaluate((el) => {
    const before = getComputedStyle(el, "::before");
    return { content: before.content, own: getComputedStyle(el).backgroundColor, image: getComputedStyle(el).backgroundImage };
  });
  expect(band).toEqual({ content: "none", own: "rgba(0, 0, 0, 0)", image: "none" });
  // the paper goes on above the first line: the pixel behind the pills is paper
  const top = await frame(page).locator("svg.board").first().evaluate((svg) => {
    const rect = svg.querySelector("g > rect")!.getBoundingClientRect();
    return rect.top;
  });
  expect(top).toBeLessThanOrEqual(0);
  // the menu « ⋯ » is light too
  await page.locator('[data-action="more"]').click();
  await expect(page.locator(".more-menu")).toBeVisible();
  expect(await bg(page, ".more-menu")).toBe(WHITE);
});

test("C3: « Tableau sombre »: the paper and the interface turn dark together", async ({ page }) => {
  await page.addInitScript((key) => window.localStorage.setItem(key, JSON.stringify({ darkBoard: true })), SETTINGS_KEY);
  await open(page);
  await expect(page.locator(".lesson")).toHaveAttribute("data-theme", "dark");
  expect(await bg(page, ".chrome-pill.top-right")).toBe("rgb(38, 44, 53)"); // #262C35
  expect(await paper(page)).not.toBe("#FBF8F1");
});

test("C3: the card of the tutors on a dark device: the paper behind it, the logo at the top left", async ({ page }) => {
  await fakeFil(page, { raw: await reservoir(page), tutor: TUTOR });
  await signIn(page); // B0e: an account from the first click
  await page.goto("/");
  await page.locator("#home-ask").fill("Un réservoir conique se remplit à 2 m³/min. À quelle vitesse monte l'eau ?");
  await page.locator('[data-action="home-start"]').click();
  const card = page.getByTestId("tutor-choice");
  await expect(card).toBeVisible();
  expect(await bg(page, '[data-testid="tutor-choice"]')).toBe(PAPER);
  expect(await bg(page, ".tutor-choice-card")).toBe(PAPER);
  const logo = page.getByTestId("tutor-choice-logo");
  await expect(logo).toContainText("Griboard");
  await expect(logo).toHaveAttribute("href", "/");
  const box = (await logo.boundingBox())!;
  expect(box.x).toBeLessThan(40);
  expect(box.y).toBeLessThan(40);
  const sheet = (await page.locator(".tutor-choice-card").boundingBox())!;
  expect(box.y + box.height).toBeLessThanOrEqual(sheet.y); // never over the card
  await logo.click();
  await expect(page).toHaveURL(/\/$/);
});

test("C3: « Au programme » is whole under the pills while it is written, then not left as a strip behind them", async ({ page }) => {
  await open(page, 1);
  await expect(frame(page)).toHaveAttribute("data-step", "programme", { timeout: 60_000 });
  const note = frame(page).locator('svg.board [data-aside="g_prog_t"]').first();
  await expect(note).toBeVisible({ timeout: 30_000 });
  const pills = (await page.locator(".chrome-pill.top-right").boundingBox())!;
  expect((await note.boundingBox())!.y).toBeGreaterThanOrEqual(pills.y + pills.height);
  await expect(frame(page)).not.toHaveAttribute("data-plan-tucked", "1");
  // step 1: the camera goes down; the end of the card would lie behind the top right pill
  await expect(frame(page)).toHaveAttribute("data-step", "s1", { timeout: 60_000 });
  await expect(frame(page)).toHaveAttribute("data-plan-tucked", "1", { timeout: 15_000 });
  for (const id of ["g_prog_t", "g_prog"]) {
    await expect.poll(() => frame(page).locator(`svg.board [data-el="${id}"]`).first().evaluate((el) => getComputedStyle(el).opacity), { timeout: 5_000 }).toBe("0");
  }
});
