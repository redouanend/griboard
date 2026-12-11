// C2: the board actions of the register carried out by the code at the end of the sentence said:
// « efface le tableau », then « annule » and « rétablis » on several levels (one transaction per
// request, the history said to the API), and the writing size kept for the rest of the lesson
// (the camera keeps following). Lesson « au fil » simulated (`fil-fake`): nothing paid.
// Run alone: `npx playwright test e2e/c2-actions.spec.ts`.
import { expect, test, type Page } from "@playwright/test";

import { begin, calls, fakeFil, reservoir, type Ev } from "./fil-fake";

const frame = (page: Page) => page.locator(".lesson-frame");
const clock = async (page: Page) => Number((await frame(page).getAttribute("data-time")) ?? "0");

test.use({ viewport: { width: 1280, height: 720 } });

async function ask(page: Page, text: string) {
  await page.keyboard.press("c");
  const bar = page.getByTestId("answer-bar");
  await bar.getByLabel("Ta question").fill(text);
  await bar.getByRole("button", { name: "Envoyer" }).click();
  await expect(page.getByTestId("hand-reply")).toHaveCount(0, { timeout: 30_000 });
}

async function open(page: Page, extras: Ev[]) {
  const raw = await reservoir(page);
  await fakeFil(page, { raw, hand: "D'accord.", extras });
  await page.goto("/lecon/nouvelle?enonce=x&vitesse=4&deroule=expose"); // T2: 4× (was 1×: 2 min 15)
  await expect(frame(page)).toBeVisible({ timeout: 60_000 });
  await begin(page);
  await expect(frame(page)).toHaveAttribute("data-step", "s2", { timeout: 120_000 });
}

test("C2: erase the board, undo, redo, undo again: the board each time as it was", async ({ page }) => {
  const wipe = { actions_tableau: [{ nom: "effacer_tout" }] };
  const undo = { actions_tableau: [{ nom: "annuler" }] };
  const redo = { actions_tableau: [{ nom: "retablir" }] };
  await open(page, [wipe, undo, redo, undo, { actions_tableau: [], impossible: "Il n'y a rien à rétablir." }]);
  const ids = async () => page.locator("[data-el]:not([data-el^='g_prog'])").evaluateAll((els) => els.map((e) => e.getAttribute("data-el") ?? ""));
  const before = await ids();
  expect(before.length).toBeGreaterThan(0);
  const back = async () => (await ids()).filter((i) => before.includes(i)).length;
  // R19: phrased so that the tutor's decision is asked (a simple order is carried out without it)
  await ask(page, "tu peux effacer tout ce qui est au tableau pour qu'on y voie clair");
  await expect(page.getByTestId("act-note")).toHaveText("Tableau effacé");
  expect(await back()).toBe(0);
  await ask(page, "non annule ce que tu viens de faire au tableau"); // T12: exact restoration
  await expect.poll(back, { timeout: 10_000 }).toBe(before.length);
  await ask(page, "finalement rétablis");
  await expect.poll(back, { timeout: 10_000 }).toBe(0);
  await ask(page, "annule encore ce que tu viens de faire au tableau");
  await expect.poll(back, { timeout: 10_000 }).toBe(before.length);
  // the history is told to the API with each request (the actions offered to the tutor)
  const sent = (await calls(page)).filter((c) => c.kind === "intervention").map((c) => c.etat as Ev);
  expect(sent[0].annulable ?? false).toBe(false);
  expect(sent[1].annulable).toBe(true);
  expect(sent[2].retablissable).toBe(true);
  await ask(page, "rétablis encore");
  // an impossible action is said, never shown as done
  expect((await calls(page)).filter((c) => c.kind === "intervention").length).toBe(5);
});

test("C2: « écris plus gros »: the view narrows and the camera keeps following the lesson", async ({ page }) => {
  await open(page, [{ actions_tableau: [{ nom: "ecriture", valeur: "plus" }] }]);
  const svg = page.locator("svg.board").first();
  const width = async () => Number(((await svg.getAttribute("viewBox")) ?? "0 0 0 0").split(" ")[2]);
  await page.waitForTimeout(800);
  const w0 = await width();
  await ask(page, "écris plus gros");
  await expect(page.getByTestId("act-note")).toHaveText("Écriture plus grande");
  await expect.poll(width, { timeout: 10_000 }).toBeLessThan(w0 * 0.9);
  // still following: no « Revenir au direct » button, the lesson goes on
  await expect(page.locator('[data-action="follow"]')).toHaveCount(0);
  const t0 = await clock(page);
  await expect.poll(() => clock(page), { timeout: 20_000 }).toBeGreaterThan(t0 + 0.3);
  // kept for the next steps
  await expect(frame(page)).toHaveAttribute("data-step", "s3", { timeout: 120_000 });
  expect(await width()).toBeLessThan(w0 * 0.9);
});
