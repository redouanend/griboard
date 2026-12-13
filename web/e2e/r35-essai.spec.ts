// R35 (essai réel du 13/12 vers 19 h, `docs/retours/essai-1312/RETOURS-19h.md`): the bugs.
// - point 7: « Recommence » then « va à l'étape 2 »: the steps before step 2 are on the board;
// - point 6: with the voice on, a question of Gribou is always said (never only written);
// - point 5: after an oral answer to a cut during the question, the board comes back.
// Lesson « au fil » simulated (`fil-fake`), the layout by the local API: nothing paid.
// Run alone: `npx playwright test e2e/r35-essai.spec.ts`.
import { expect, test, type Page } from "@playwright/test";

import { begin, calls, fakeFil, reservoir, type Fake } from "./fil-fake";

const frame = (page: Page) => page.locator(".lesson-frame");
const bar = (page: Page) => page.getByTestId("answer-bar");

test.use({ viewport: { width: 1280, height: 720 } });

async function open(page: Page, fake: Partial<Fake>, speed = 10) {
  const raw = await reservoir(page);
  (raw.header as Record<string, unknown>).quatre_zones = true;
  await fakeFil(page, { raw, ...fake });
  await page.goto(`/lecon/nouvelle?enonce=x&vitesse=${speed}`);
  await expect(frame(page)).toBeVisible({ timeout: 60_000 });
  await begin(page);
}

async function ask(page: Page, text: string) {
  await page.keyboard.press("c");
  await bar(page).getByLabel("Ta question").fill(text);
  await bar(page).getByRole("button", { name: "Envoyer" }).click();
}

const drawnIds = (page: Page) =>
  page.locator(".lesson-frame > svg.board [data-el]").evaluateAll((els) => [...new Set(els.map((e) => e.getAttribute("data-el") ?? ""))]);

// the elements of step 1 (s1) and step 2 (s2) of the reservoir
const STEP1 = ["t_enonce", "dim_h"];
const STEP2 = ["h_val", "t_graph"];

test("R35 (7): « Recommence » then « va à l'étape 2 »: step 1 is on the board", async ({ page }) => {
  const errors: string[] = [];
  page.on("pageerror", (e) => errors.push(e.message));
  await open(page, {}, 6);
  await expect(frame(page)).toHaveAttribute("data-step", "s2", { timeout: 120_000 });
  await expect.poll(async () => (await drawnIds(page)).filter((id) => STEP1.includes(id)).length, { timeout: 30_000 }).toBe(STEP1.length);
  await ask(page, "Recommence");
  await expect.poll(async () => (await calls(page)).filter((c) => c.kind === "ordre").length, { timeout: 15_000 }).toBe(1);
  await page.waitForTimeout(2500);
  await ask(page, "va à l'étape 2");
  await expect.poll(async () => (await calls(page)).filter((c) => c.kind === "ordre").length, { timeout: 15_000 }).toBe(2);
  await expect(frame(page)).toHaveAttribute("data-step", "s2", { timeout: 20_000 });
  await page.waitForTimeout(1500);
  await page.screenshot({ path: "e2e/captures/r35-recommence-etape2.png" });
  const ids = await drawnIds(page);
  expect(ids).toEqual(expect.arrayContaining(STEP1));
  expect(errors).toEqual([]);
});

test("R35 (7): at step 4, « Recommence » then « va à l'étape 2 »: step 1 is on the board, step 2 plays again", async ({ page }) => {
  await open(page, { verdicts: [{ verdict: "juste", by: "code", missing: "", relance: "Bien vu !" }] as never }, 10);
  await expect(frame(page)).toHaveAttribute("data-status", "waiting", { timeout: 120_000 });
  await bar(page).locator("input").fill("elle diminue");
  await bar(page).locator('[data-action="send"]').click();
  await expect(frame(page)).toHaveAttribute("data-step", "s4", { timeout: 60_000 });
  await ask(page, "Recommence");
  await expect.poll(async () => (await calls(page)).filter((c) => c.kind === "ordre").length, { timeout: 15_000 }).toBe(1);
  await page.waitForTimeout(2500);
  await ask(page, "va à l'étape 2");
  await expect(frame(page)).toHaveAttribute("data-step", "s2", { timeout: 20_000 });
  await page.waitForTimeout(1500);
  await page.screenshot({ path: "e2e/captures/r35-recommence-etape2-s4.png" });
  expect(await drawnIds(page)).toEqual(expect.arrayContaining(STEP1));
  await expect.poll(async () => (await drawnIds(page)).filter((id) => STEP2.includes(id)).length, { timeout: 30_000 }).toBe(STEP2.length);
});
