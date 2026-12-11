// R19: a simple order typed (« efface le tableau ») is carried out by the code, without any call
// to the tutor's decision (`/intervention`), confirmed, told to the API (`/ordre`), and undone by
// « remets »; the sentence said leaves the bar shortly after the action. Anything else still
// goes to the decision. Lesson « au fil » simulated (`fil-fake`): nothing paid.
// Run alone: `npx playwright test e2e/r19-ordres.spec.ts`.
import { expect, test, type Page } from "@playwright/test";

import { begin, calls, fakeFil, reservoir } from "./fil-fake";

const frame = (page: Page) => page.locator(".lesson-frame");

test.use({ viewport: { width: 1280, height: 720 } });

async function ask(page: Page, text: string) {
  await page.keyboard.press("c");
  const bar = page.getByTestId("answer-bar");
  await bar.getByLabel("Ta question").fill(text);
  await bar.getByRole("button", { name: "Envoyer" }).click();
}

test("R19: « efface le tableau » typed: erased without the model, then « remets »", async ({ page }) => {
  const raw = await reservoir(page);
  await fakeFil(page, { raw, hand: "Parce que le cône s'élargit." });
  await page.goto("/lecon/nouvelle?enonce=x&vitesse=4&deroule=expose");
  await expect(frame(page)).toBeVisible({ timeout: 60_000 });
  await begin(page);
  await expect(frame(page)).toHaveAttribute("data-step", "s2", { timeout: 120_000 });
  const ids = async () => page.locator("[data-el]:not([data-el^='g_prog'])").evaluateAll((els) => els.map((e) => e.getAttribute("data-el") ?? ""));
  const before = await ids();
  expect(before.length).toBeGreaterThan(0);
  const back = async () => (await ids()).filter((i) => before.includes(i)).length;
  const kinds = async () => (await calls(page)).map((c) => c.kind);

  await ask(page, "Efface le tableau");
  await expect(page.getByTestId("act-note")).toHaveText("Tableau effacé", { timeout: 5_000 });
  expect(await back()).toBe(0);
  // the sentence said is shown, then leaves the bar 1.5 s after the action
  await expect(page.getByTestId("heard")).toHaveCount(0, { timeout: 4_000 });
  await expect(page.getByTestId("hand-reply")).toHaveCount(0, { timeout: 10_000 });
  expect(await kinds()).not.toContain("intervention");
  const told = (await calls(page)).filter((c) => c.kind === "ordre");
  expect(told).toHaveLength(1);
  expect(told[0].texte).toBe("Efface le tableau");

  await ask(page, "remets");
  await expect.poll(back, { timeout: 10_000 }).toBe(before.length);
  await expect(page.getByTestId("hand-reply")).toHaveCount(0, { timeout: 10_000 });
  expect(await kinds()).not.toContain("intervention");
  const undo = (await calls(page)).filter((c) => c.kind === "ordre");
  expect(undo).toHaveLength(2);
  expect(undo[1].remis_apres_ordre).toBe(true); // « remets » within 10 s of a direct order

  // a question with an order's word in it goes to the tutor's decision, as before
  await ask(page, "Pourquoi tu as effacé le tableau ?");
  await expect.poll(async () => (await kinds()).filter((k) => k === "intervention").length, { timeout: 15_000 }).toBe(1);
  expect((await calls(page)).filter((c) => c.kind === "ordre")).toHaveLength(2);
});
