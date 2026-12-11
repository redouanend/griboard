// R20 (feedback 91): a lesson survives a restart of the API. The real (simulated) API: its
// memory of the lessons is emptied between two steps (`POST /generation/essai/redemarrage`, on
// with ESSAI_REDEMARRAGE of the e2e only), the lesson goes on, and a page loaded again takes it
// up; « elle a expiré » only for a lesson really gone, with « Reprendre ce tableau » (the board
// kept in the browser, replayed without any call) beside « Nouvelle leçon ».
// Run alone: `npx playwright test e2e/r20-redemarrage.spec.ts`.
import { expect, test, type Page } from "@playwright/test";

import { signIn } from "./compte";
import { begin } from "./fil-fake";

const STATEMENT = encodeURIComponent("Un réservoir conique se remplit.");
const frame = (page: Page) => page.locator(".lesson-frame");
const stepNumber = async (page: Page) => Number((await frame(page).getAttribute("data-step").catch(() => ""))?.match(/^s(\d+)$/)?.[1] ?? 0);

async function lessonAtStep2(page: Page): Promise<string> {
  await signIn(page); // B0e: no lesson without an account
  await page.goto(`/lecon/nouvelle?enonce=${STATEMENT}&vitesse=4&deroule=expose`);
  await expect(frame(page)).toBeVisible({ timeout: 90_000 });
  await begin(page);
  await expect.poll(() => stepNumber(page), { timeout: 120_000 }).toBeGreaterThanOrEqual(2);
  const id = new URL(page.url()).searchParams.get("session") ?? "";
  expect(id).toBeTruthy();
  return id;
}

test("R20: the API restarts between two steps: the lesson goes on, a page loaded again takes it up", async ({ page }) => {
  const id = await lessonAtStep2(page);
  const answers: number[] = [];
  page.on("response", (r) => {
    if (new URL(r.url()).pathname.startsWith(`/api/generation/fil/${id}`)) answers.push(r.status());
  });
  const at = await stepNumber(page);
  const restarted = await page.request.post("/api/generation/essai/redemarrage");
  expect(restarted.status()).toBe(204);
  // the next step is asked of an API that forgot the lesson: reloaded, then given
  await expect.poll(() => stepNumber(page), { timeout: 120_000 }).toBeGreaterThan(at);
  await expect(page.getByTestId("live-error")).toHaveCount(0);
  expect(answers.length).toBeGreaterThan(0);
  expect(answers.filter((s) => s === 404)).toEqual([]);

  // restarted again, then the page loaded again: the lesson written so far, never « expiré »
  expect((await page.request.post("/api/generation/essai/redemarrage")).status()).toBe(204);
  const state = await page.request.get(`/api/generation/fil/${id}`);
  expect(state.status()).toBe(200);
  const steps = ((await state.json()) as { steps: { id: string }[] }).steps.map((s) => s.id);
  expect(new Set(steps).size).toBe(steps.length); // no step twice
  await page.reload();
  await expect(frame(page)).toBeVisible({ timeout: 90_000 });
  await expect(page.getByTestId("live-error")).toHaveCount(0);
});

test("R20: a lesson really gone says so, and offers « Reprendre ce tableau » beside « Nouvelle leçon »", async ({ page }) => {
  const id = await lessonAtStep2(page);
  // the API does not know the lesson any more (gone for good: idle for more than a day)
  await page.route(`**/api/generation/fil/${id}/**`, (route) => route.fulfill({ status: 404, json: { detail: "Leçon inconnue ou expirée." } }));
  await page.route(`**/api/generation/fil/${id}`, (route) => route.fulfill({ status: 404, json: { detail: "Leçon inconnue ou expirée." } }));
  const error = page.getByTestId("live-error");
  await expect(error).toContainText("elle a expiré", { timeout: 120_000 });
  await expect(error.locator('[data-action="new-lesson"]')).toHaveText("Nouvelle leçon");
  const resume = error.locator('[data-action="resume-board"]');
  await expect(resume).toHaveText("Reprendre ce tableau");
  const asked: string[] = [];
  page.on("request", (r) => {
    if (r.url().includes("/api/generation/")) asked.push(`${r.method()} ${new URL(r.url()).pathname}`);
  });
  await resume.click();
  // the board kept in this browser, replayed: only the session asked (404), nothing generated
  await expect(page.getByTestId("reread-note")).toContainText("Relecture", { timeout: 60_000 });
  expect(asked).toEqual([`GET /api/generation/fil/${id}`]);
});
