// D3 (DECISIONS 11/12 02 h 15): the CGU version 3 everywhere. An account that has not accepted
// them sees « Les CGU ont changé » on a lesson opened by a direct link too; the API refuses the
// start (409 `cgu`, simulated here once: the account of the e2e accepted them at sign-in), the
// site keeps the window, then tries again after « J'accepte ». Same for « Mon examen ».
import { expect, test, type Page } from "@playwright/test";

import { signIn } from "./compte";
import { begin, calls, fakeFil, reservoir } from "./fil-fake";

test.use({ viewport: { width: 1280, height: 800 } });

/** The account says it has the CGU to accept until « J'accepte »; `refused` (a POST path)
 * answers 409 `cgu` the first time. Counts the POST of that path. */
async function oldTerms(page: Page, refused: RegExp) {
  await page.addInitScript((source: string) => {
    const w = window as unknown as { __refused: number; __posted: number; __accepted: boolean };
    const path = new RegExp(source);
    w.__refused = 0;
    w.__posted = 0;
    w.__accepted = false;
    const orig = window.fetch.bind(window);
    window.fetch = async (input: RequestInfo | URL, init?: RequestInit) => {
      const url = typeof input === "string" ? input : input instanceof URL ? input.href : input.url;
      const post = (init?.method ?? "GET").toUpperCase() === "POST";
      if (post && /\/api\/compte\/cgu$/.test(url)) w.__accepted = true;
      if (post && path.test(url)) {
        w.__posted++;
        if (!w.__accepted) {
          w.__refused++;
          return new Response(JSON.stringify({ code: "cgu", detail: "Les CGU ont changé : accepte-les pour continuer." }), { status: 409, headers: { "content-type": "application/json" } });
        }
      }
      const res = await orig(input, init);
      if (/\/api\/auth\/moi$/.test(url) && !w.__accepted) {
        const me = await res.clone().json();
        if (me?.eleve) me.eleve.cgu_a_accepter = true;
        return new Response(JSON.stringify(me), { status: res.status, headers: { "content-type": "application/json" } });
      }
      return res;
    };
  }, refused.source);
}

const counts = (page: Page) => page.evaluate(() => {
  const w = window as unknown as { __refused: number; __posted: number };
  return { refused: w.__refused, posted: w.__posted };
});

test("a lesson opened by a direct link: the window, then the start tried again after « J'accepte »", async ({ page }) => {
  await signIn(page);
  const raw = await reservoir(page);
  await fakeFil(page, { raw });
  await oldTerms(page, /\/api\/generation\/fil$/);
  await page.goto("/lecon/nouvelle?enonce=x&vitesse=10");
  const dialog = page.getByTestId("terms-dialog");
  await expect(dialog).toBeVisible({ timeout: 60_000 });
  await expect(dialog.getByRole("heading")).toHaveText("Les CGU ont changé");
  // the start was refused meanwhile, nothing started behind the window
  await expect.poll(async () => (await counts(page)).refused, { timeout: 30_000 }).toBe(1);
  expect((await calls(page)).filter((c) => c.kind === "start" && "statement" in c)).toHaveLength(0);
  await page.screenshot({ path: "e2e/captures/d3-cgu-lecon.png" });
  await dialog.locator('[data-action="terms-accept"]').click();
  await expect(dialog).toHaveCount(0);
  await expect.poll(async () => (await counts(page)).posted, { timeout: 30_000 }).toBe(2);
  await begin(page);
  await expect(page.locator(".lesson-frame")).toHaveAttribute("data-step", "s1", { timeout: 60_000 });
  expect((await calls(page)).filter((c) => c.kind === "start" && "statement" in c)).toHaveLength(1);
});

test("« Mon examen »: the page refused for the CGU opens the window, then is made after « J'accepte »", async ({ page }) => {
  await signIn(page);
  await oldTerms(page, /\/api\/examen$/);
  await page.goto("/examen?demande=" + encodeURIComponent("mon examen de maths sur les dérivées"));
  const dialog = page.getByTestId("terms-dialog");
  await expect(dialog).toBeVisible({ timeout: 30_000 });
  await expect.poll(async () => (await counts(page)).refused, { timeout: 30_000 }).toBe(1);
  await expect(dialog).toHaveCount(1); // one window, never two
  await dialog.locator('[data-action="terms-accept"]').click();
  await expect(dialog).toHaveCount(0);
  await expect(page.getByTestId("exam-notion")).toHaveCount(5, { timeout: 30_000 });
  expect((await counts(page)).posted).toBe(2);
});
