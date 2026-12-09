// SN4: the student at the centre. Written in SN4, not run there (no browser): run it alone,
// `npx playwright test e2e/sn4-eleve.spec.ts`, with the API open and LLM_PROVIDER=simule (no
// paid call: the examples, the layout and a session that does not exist).
// 1. a lesson left in the middle opens again on its last state, with a one-sentence recall and
//    the next objective; 2. an example (no tutor behind) never shows the confidence scale;
// 3. a lesson the API no longer has is read again from the copy kept in the browser.
// The scale itself with a real tutor, the hints and the end of speech: ACTIONS_REDOUANE,
// « Après SN4 ».
import { expect, test } from "@playwright/test";

test("SN4: a board opened again: its last state, a recall, the next objective", async ({ page }) => {
  await page.addInitScript(() => {
    // the position is only kept (and taken up) in the « cahier » layout: its example, its key
    window.localStorage.setItem("griboard.reprise.cone-cahier", JSON.stringify({ seg: 8, shown: [], decided: [], at: Date.now(), step: "" }));
  });
  await page.goto("/lecon/cone-cahier");
  const card = page.getByRole("dialog", { name: "Petite pause" });
  await expect(card).toBeVisible({ timeout: 60_000 });
  await expect(card.getByTestId("revisit-recall")).toContainText("La dernière fois");
  await expect(card.getByTestId("revisit-next")).toContainText("Prochain objectif : «");
  await expect(card).toContainText("On s'y remet ?");
  // the board is already on what was written (not an empty board behind the card)
  await expect.poll(async () => page.locator(".lesson-frame svg text, .lesson-frame svg path").count()).toBeGreaterThan(5);
  await card.locator('[data-action="resume-lesson"]').click();
  await expect(card).toHaveCount(0);
});

test("SN4: an example has no tutor behind it: never the confidence scale", async ({ page }) => {
  await page.goto("/lecon/cone?vitesse=10");
  await expect(page.locator(".lesson-frame")).toBeVisible({ timeout: 60_000 });
  await expect(page.locator(".lesson-frame[data-started]")).toBeVisible({ timeout: 60_000 }); // starts by itself
  await page.waitForTimeout(3000);
  await expect(page.getByTestId("confidence")).toHaveCount(0);
});

test("SN4: a lesson the API no longer has is read again from the browser, nothing generated", async ({ page }) => {
  const asked: string[] = [];
  page.on("request", (r) => {
    if (r.url().includes("/api/generation/")) asked.push(`${r.method()} ${new URL(r.url()).pathname}`);
  });
  // the copy: the example « cone-cahier » (a lesson « au fil » is always a « cahier »), as a lesson « au fil » would have kept it
  await page.goto("/");
  await page.evaluate(async () => {
    const lesson = await (await fetch("/api/scenario/exemples/cone-cahier")).json();
    window.localStorage.setItem("griboard.lecon.sn4gone", JSON.stringify({ v: 1, header: lesson.header, steps: lesson.steps }));
    window.localStorage.setItem("griboard.lecons", JSON.stringify(["sn4gone"]));
    window.localStorage.setItem("griboard.reprise.fil-sn4gone", JSON.stringify({ seg: 9, shown: [], decided: [], at: Date.now(), step: lesson.steps[1].id }));
  });
  // the address « Mes tableaux » opens: the request of the lesson, then its session (without a
  // request, /lecon/nouvelle is the form)
  await page.goto("/lecon/nouvelle?enonce=x&session=sn4gone");
  await expect(page.getByTestId("reread-note")).toContainText("Relecture", { timeout: 60_000 });
  const card = page.getByRole("dialog", { name: "Petite pause" });
  await expect(card.getByTestId("revisit-recall")).toBeVisible();
  await card.locator('[data-action="resume-lesson"]').click();
  await expect(page.locator(".lesson-frame")).toBeVisible();
  // only the session was asked (404): no generation, no voice, no question to the tutor
  expect(asked).toEqual(["GET /api/generation/fil/sn4gone"]);
  // a session without a copy still says it is gone
  await page.goto("/lecon/nouvelle?enonce=x&session=sn4nocopy");
  await expect(page.getByTestId("live-error")).toContainText("n'est plus disponible", { timeout: 60_000 });
});
