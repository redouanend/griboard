import { expect, test } from "@playwright/test";

import { signIn } from "./compte";
import { begin } from "./fil-fake";

// S13z: one click on « Lancer » = one lesson. The real (simulated) API, no fake fetch: the
// POSTs are counted on the network, whatever mounts or renders twice in the page.
test("one click on the form: one POST /generation/fil, one lesson, the greeting played once", async ({ page }) => {
  const posts: string[] = [];
  const states: string[] = [];
  page.on("request", (r) => {
    const path = new URL(r.url()).pathname;
    if (r.method() === "POST" && path === "/api/generation/fil") posts.push(r.url());
    if (r.method() === "GET" && /^\/api\/generation\/fil\/[^/]+$/.test(path)) states.push(path); // a lesson taken up again
  });
  await signIn(page); // B0e: no lesson without an account
  await page.goto("/lecon/nouvelle");
  const form = page.getByTestId("live-form");
  await form.locator("textarea").first().fill("Résoudre 2x + 3 = 7");
  await form.locator('button[type="submit"]').click();
  const frame = page.locator(".lesson-frame");
  await expect(frame).toBeVisible({ timeout: 90_000 });
  await begin(page);
  // the steps played, in order: the greeting never comes back once left
  const seen: string[] = [];
  const t0 = Date.now();
  while (Date.now() - t0 < 25_000) {
    const step = await frame.getAttribute("data-step").catch(() => null);
    if (step && seen.at(-1) !== step) seen.push(step);
    await page.waitForTimeout(150);
  }
  expect(posts).toHaveLength(1);
  expect(states).toHaveLength(0); // never loaded again as a resumed lesson
  expect(seen.filter((s) => s === "accueil").length).toBeLessThanOrEqual(1);
  expect(new URL(page.url()).searchParams.get("session")).toBeTruthy();
});
