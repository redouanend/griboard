// R34 (essai du 13/12, point 5): the practice exercise stopped after its statement (« la suite
// n'est pas arrivée à temps (après s7) — délai dépassé : 45 s ») although the API had written the
// next step. Fake API in the browser (no model called): the step after the statement comes after
// a realistic delay (20 s), as a real step written by the model; the lesson must go on with it.
import { expect, test, type Page } from "@playwright/test";

import { begin, fakeFil, reservoir, type Step } from "./fil-fake";

const frame = (page: Page) => page.locator(".lesson-frame");
const quick = (page: Page) => page.getByTestId("quick-answers");

const practice = {
  plan: [
    { id: "x1e1", title: "Entraînement : l'énoncé", kind: "explain", dur: 10 },
    { id: "x1e2", title: "Entraînement : on fait quoi ?", kind: "question", dur: 10 },
    { id: "x1e3", title: "Entraînement : à retenir", kind: "explain", dur: 10 },
  ],
  steps: [
    {
      id: "x1e1",
      kind: "explain",
      beats: [
        {
          say: "Voici un exercice du même type.",
          do: [
            { do: "section", title: "8. Entraînement : à toi de jouer", blank: true },
            { do: "draw", el: { type: "text", id: "x1enonce", text: "Un train passe de 36 à 108 km/h en 20 s : quelle distance parcourt-il ?" } },
          ],
        },
      ],
    },
    {
      id: "x1e2",
      kind: "question",
      beats: [{ say: "Avant de calculer : on fait quoi ?", do: [{ do: "draw", el: { type: "text", id: "x1q", text: "On fait quoi ?" } }] }],
      question: {
        ask: "Pour trouver la distance, on…",
        choices: ["prend la vitesse moyenne", "prend la vitesse finale"],
        answer: { type: "choice", index: 0 },
        hints: ["La vitesse change pendant les 20 s."],
        solution: [{ say: "On prend la vitesse moyenne.", do: [{ do: "draw", el: { type: "text", id: "x1sol", text: "Vitesse moyenne." } }] }],
      },
    },
    {
      id: "x1e3",
      kind: "explain",
      beats: [{ say: "À retenir : la distance, c'est la vitesse moyenne fois la durée.", do: [{ do: "draw", el: { type: "text", id: "x1retenir", text: "d = v moyenne × durée" } }] }],
    },
  ] as unknown as Step[],
};

test("R34: the step after the practice statement comes 20 s later: the lesson waits and goes on", async ({ page }) => {
  test.setTimeout(400_000);
  await fakeFil(page, { raw: await reservoir(page), practice, suiteDelay: { x1e1_1: 20_000 } });
  await page.goto("/lecon/nouvelle?enonce=x&vitesse=10&deroule=expose");
  await expect(frame(page)).toBeVisible({ timeout: 60_000 });
  await begin(page);
  await expect(frame(page)).toHaveAttribute("data-status", "ended", { timeout: 240_000 });
  await expect(quick(page).getByRole("button", { name: "Oui" })).toBeVisible({ timeout: 15_000 });
  await quick(page).getByRole("button", { name: "Oui" }).click();
  await expect(frame(page).locator('g[data-el="x1enonce_1"]')).toBeVisible({ timeout: 60_000 });
  // the question of method comes (never the card « Gribou n'a pas pu finir ce tableau »)
  await expect(frame(page).locator('g[data-el="x1q_1"]')).toBeVisible({ timeout: 40_000 });
  await expect(page.getByText("n'a pas pu finir")).toHaveCount(0);
});

test("R34: the voice of the step after the statement never comes: the step plays without it, no stop card", async ({ page }) => {
  test.setTimeout(400_000);
  await fakeFil(page, { raw: await reservoir(page), practice, voice: 1, voiceHang: ["x1e2_1"], suiteDelay: { x1e1_1: 5_000 } });
  await page.goto("/lecon/nouvelle?enonce=x&vitesse=10&deroule=expose");
  await expect(frame(page)).toBeVisible({ timeout: 60_000 });
  await begin(page);
  await expect(frame(page)).toHaveAttribute("data-status", "ended", { timeout: 300_000 });
  await expect(quick(page).getByRole("button", { name: "Oui" })).toBeVisible({ timeout: 15_000 });
  await quick(page).getByRole("button", { name: "Oui" }).click();
  await expect(frame(page).locator('g[data-el="x1enonce_1"]')).toBeVisible({ timeout: 60_000 });
  // before R34: the board waited for that voice, then « délai dépassé : 45 s »
  await expect(frame(page).locator('g[data-el="x1q_1"]')).toBeVisible({ timeout: 40_000 });
  await expect(page.getByText("n'a pas pu finir")).toHaveCount(0);
});
