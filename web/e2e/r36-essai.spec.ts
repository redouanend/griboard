// R36 (reste de R35, `docs/sessions/R36.md`).
// - point 3: « J'écoute » chosen in the middle of the lesson, the step after the one played
//   already prepared: the API refused the mode (« 's1' is not the step being played ») and the
//   card « Gribou n'a pas pu finir ce tableau » stopped the lesson. A mode refused never stops it.
// Lesson « au fil » simulated (`fil-fake`), the layout by the local API: nothing paid.
// Run alone: `npx playwright test e2e/r36-essai.spec.ts`.
import { expect, test, type Page } from "@playwright/test";

import { begin, calls, fakeFil, reservoir, type Fake } from "./fil-fake";

const frame = (page: Page) => page.locator(".lesson-frame");

test.use({ viewport: { width: 1280, height: 720 } });

async function open(page: Page, fake: Partial<Fake>, speed = 6) {
  const raw = await reservoir(page);
  (raw.header as Record<string, unknown>).quatre_zones = true;
  await fakeFil(page, { raw, ...fake });
  await page.goto(`/lecon/nouvelle?enonce=x&vitesse=${speed}`);
  await expect(frame(page)).toBeVisible({ timeout: 60_000 });
  await begin(page);
}

test("R36 (3): « J'écoute » during a step whose next is prepared: the mode refused never stops the lesson", async ({ page }) => {
  const warnings: string[] = [];
  page.on("console", (m) => m.type() === "warning" && warnings.push(m.text()));
  await open(page, { modeRefused: true });
  await expect(frame(page)).toHaveAttribute("data-step", "s2", { timeout: 120_000 });
  // the step after s2 is asked as soon as s2 plays (prepared ahead)
  await expect.poll(async () => (await calls(page)).filter((c) => c.kind === "suite" && c.after === "s2").length, { timeout: 30_000 }).toBeGreaterThan(0);
  await page.locator('.fil-mode [data-mode="expose"]').click();
  await expect.poll(async () => (await calls(page)).filter((c) => c.kind === "suite" && c.mode === "expose").length, { timeout: 15_000 }).toBe(1);
  await page.waitForTimeout(1500);
  await expect(page.getByText("n'a pas pu finir")).toHaveCount(0);
  expect(warnings.some((w) => w.includes("changement de mode"))).toBe(true);
  // the lesson goes on in the new mode
  await expect(frame(page)).toHaveAttribute("data-step", "s3", { timeout: 120_000 });
  await expect(page.getByText("n'a pas pu finir")).toHaveCount(0);
});

// - point 4: « Bonjour Redouane, je prépare ton tableau » said on the loading screen; the
//   opening's « Bonjour » is then only written (one « Bonjour » per lesson); late: nothing said.
const voiced = (page: Page) => page.evaluate(() => (window as unknown as { __voix?: string[] }).__voix ?? []);
const helloAsked = (page: Page) => page.evaluate(() => (window as unknown as { __hello?: string[] }).__hello ?? []);

test("R36 (4): the greeting is said on the loading screen, the opening's « Bonjour » only written", async ({ page }) => {
  await page.addInitScript(() => localStorage.setItem("griboard.reglages", JSON.stringify({ name: "Redouane" })));
  await open(page, { voice: 1, hello: { seconds: 1 } }, 10);
  await expect(frame(page)).toHaveAttribute("data-step", "s1", { timeout: 120_000 });
  expect(await helloAsked(page)).toEqual(["Redouane"]);
  expect(await voiced(page)).not.toContain("_debut");
  expect(await voiced(page)).toContain("_plan");
});

test("R36 (4): a greeting not there in 1.5 s is never said: the opening's « Bonjour » is", async ({ page }) => {
  await page.addInitScript(() => localStorage.setItem("griboard.reglages", JSON.stringify({ name: "Redouane" })));
  await open(page, { voice: 1, hello: { seconds: 1, delay: 3000 } }, 10);
  await expect(frame(page)).toHaveAttribute("data-step", "s1", { timeout: 120_000 });
  expect(await helloAsked(page)).toEqual(["Redouane"]);
  expect(await voiced(page)).toContain("_debut");
});
