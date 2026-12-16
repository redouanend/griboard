// X1 (DECISIONS 12/12 20 h 30): at the end of each board the tutor offers a practice exercise
// (« Oui » / « Non merci »). « Oui »: its steps are added to the plan of the same lesson
// (« Entraînement : … », the progress and the plan show them) and its statement is written on a
// blank zone under everything; at its end another one is offered. « Non merci »: « Tu as besoin
// d'autre chose ? » then the end card. Fake API in the browser (no model called); the layout by
// the real API of the e2e (simulated providers). X1b: « oui » in « J'écoute » turns the lesson to
// « Je participe »; « oui, mais plus difficile » is a yes, its wish sent with it. X1c: the tutor
// says it (cached `passe_participe`) before the statement.
import { expect, test, type Page } from "@playwright/test";

import { begin, calls, fakeFil, reservoir, type Step } from "./fil-fake";

const frame = (page: Page) => page.locator(".lesson-frame");
const quick = (page: Page) => page.getByTestId("quick-answers");

const practice = {
  plan: [
    { id: "x1e1", title: "Entraînement : l'énoncé", kind: "explain", dur: 10 },
    { id: "x1e2", title: "Entraînement : à retenir", kind: "explain", dur: 10 },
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
            { do: "draw", el: { type: "text", id: "x1enonce", text: "Un cône de hauteur 3 m se remplit à 2 m³/min : à quelle vitesse monte l'eau ?" } },
          ],
        },
      ],
    },
    {
      id: "x1e2",
      kind: "explain",
      beats: [{ say: "À retenir : on relie, on dérive, on remplace.", do: [{ do: "draw", el: { type: "text", id: "x1retenir", text: "On relie r et h, on dérive le volume, on remplace." } }] }],
    },
  ] as unknown as Step[],
};

/** The top of the practice's section is under every element drawn before it (a blank zone). */
async function underEverything(page: Page, section: string) {
  return page.evaluate((id) => {
    const els = [...document.querySelectorAll<SVGGElement>(".lesson-frame g[data-el]")];
    const sec = els.find((g) => g.getAttribute("data-el") === id);
    if (!sec) return "missing";
    const top = sec.getBoundingClientRect().top;
    const before = els.filter((g) => !/^x1|^sec_x1/.test(g.getAttribute("data-el") ?? "") && !g.contains(sec) && g.getBoundingClientRect().height > 0);
    const low = Math.max(...before.map((g) => g.getBoundingClientRect().bottom));
    return top >= low - 1 ? "ok" : `section ${top} above ${low}`;
  }, section);
}

test("X1: « Oui » adds the exercise on a blank zone, a second one, then « Non merci » and the end", async ({ page }) => {
  test.setTimeout(400_000);
  await fakeFil(page, { raw: await reservoir(page), practice, stamp: true }); // R48: revisions as the real API
  await page.goto("/lecon/nouvelle?enonce=x&vitesse=10&deroule=expose");
  await expect(frame(page)).toBeVisible({ timeout: 60_000 });
  await begin(page);
  await expect(frame(page)).toHaveAttribute("data-status", "ended", { timeout: 240_000 });
  await expect(page.locator('.fil-mode [data-mode="expose"]')).toHaveAttribute("aria-pressed", "true");
  // the offer: its quick answers, never the end card yet
  await expect(quick(page).getByRole("button", { name: "Oui" })).toBeVisible({ timeout: 15_000 });
  await expect(quick(page).getByRole("button", { name: "Non merci" })).toBeVisible();
  await expect(page.getByTestId("end-stars")).toHaveCount(0);
  await quick(page).getByRole("button", { name: "Oui" }).click();
  // the steps added to the same plan: the progress counts them, the plan lists them
  await expect(page.getByTestId("step-label")).toContainText("sur 9", { timeout: 30_000 });
  expect(await page.evaluate(() => (window as unknown as { __practice?: number }).__practice ?? 0)).toBe(1);
  // X1b (DECISIONS 12/12 23 h 25): « oui » in « J'écoute »: the lesson goes on in « Je participe »
  await expect(page.locator('.fil-mode [data-mode="interactif"]')).toHaveAttribute("aria-pressed", "true");
  await page.getByTestId("step-label").click();
  await expect(page.getByRole("list", { name: "Étapes du plan" })).toContainText("Entraînement : l'énoncé");
  await page.getByTestId("step-label").click();
  // the statement written on a blank zone, under everything written
  await expect(frame(page).locator('g[data-el="x1enonce_1"]')).toBeVisible({ timeout: 60_000 });
  // R48: polled (its title may be drawn a little after the statement shows)
  const sectionOf = () => page.evaluate(() => [...document.querySelectorAll(".lesson-frame g[data-el]")].map((g) => g.getAttribute("data-el") ?? "").find((id) => /x1e1_1/.test(id) && id !== "x1enonce_1") ?? "");
  await expect.poll(sectionOf, { timeout: 10_000 }).not.toBe("");
  const section = await sectionOf();
  expect(await underEverything(page, section)).toBe("ok");
  // its end: offered again (no fixed limit), a second exercise
  await expect(frame(page).locator('g[data-el="x1retenir_1"]')).toBeVisible({ timeout: 60_000 });
  await expect(quick(page).getByRole("button", { name: "Oui" })).toBeVisible({ timeout: 60_000 });
  await quick(page).getByRole("button", { name: "Oui" }).click();
  await expect(page.getByTestId("step-label")).toContainText("sur 11", { timeout: 30_000 });
  await expect(frame(page).locator('g[data-el="x1retenir_2"]')).toBeVisible({ timeout: 60_000 });
  // « Non merci »: « Tu as besoin d'autre chose ? » (5 s of silence), then the end card
  await expect(quick(page).getByRole("button", { name: "Non merci" })).toBeVisible({ timeout: 60_000 });
  await quick(page).getByRole("button", { name: "Non merci" }).click();
  await expect(page.getByTestId("end-stars")).toBeVisible({ timeout: 60_000 });
  const practiced = await page.evaluate(() => (window as unknown as { __practice?: number }).__practice ?? 0);
  expect(practiced).toBe(2);
});

test("X1: « Non merci » at once: « Tu as besoin d'autre chose ? », then the end card, no exercise", async ({ page }) => {
  test.setTimeout(300_000);
  await fakeFil(page, { raw: await reservoir(page), practice });
  await page.goto("/lecon/nouvelle?enonce=x&vitesse=10&deroule=expose");
  await expect(frame(page)).toBeVisible({ timeout: 60_000 });
  await begin(page);
  await expect(frame(page)).toHaveAttribute("data-status", "ended", { timeout: 240_000 });
  await expect(quick(page).getByRole("button", { name: "Non merci" })).toBeVisible({ timeout: 15_000 });
  await quick(page).getByRole("button", { name: "Non merci" }).click();
  await expect(quick(page)).toHaveCount(0);
  await expect(page.getByTestId("end-stars")).toBeVisible({ timeout: 60_000 });
  expect(await page.evaluate(() => (window as unknown as { __practice?: number }).__practice ?? 0)).toBe(0);
  await expect(page.getByTestId("step-label")).toContainText("sur 7");
});

test("X1: « Oui » typed in the answer box, the same as the button", async ({ page }) => {
  test.setTimeout(300_000);
  await fakeFil(page, { raw: await reservoir(page), practice });
  await page.goto("/lecon/nouvelle?enonce=x&vitesse=10&deroule=expose");
  await expect(frame(page)).toBeVisible({ timeout: 60_000 });
  await begin(page);
  await expect(frame(page)).toHaveAttribute("data-status", "ended", { timeout: 240_000 });
  await expect(quick(page)).toBeVisible({ timeout: 15_000 });
  await page.getByTestId("answer-bar").locator("input").fill("oui vas-y");
  await page.getByTestId("answer-bar").locator('[data-action="send"]').click();
  await expect(page.getByTestId("step-label")).toContainText("sur 9", { timeout: 30_000 });
  // read by the code: no call to the tutor's decision
  const sent = await calls(page);
  expect(sent.filter((c) => c.kind === "intervention").length).toBe(0);
});

test("X1b: « oui, mais plus difficile » typed: a yes, its wish sent with the exercise, « Je participe »", async ({ page }) => {
  test.setTimeout(300_000);
  // X1c: the tutor's phrase `passe_participe`, held 1.5 s: the statement waits for it
  const said: { key: string; statementDrawn: number }[] = [];
  await page.route("**/api/voix/tuteurs/*/dire/passe_participe.*", async (route) => {
    await new Promise((r) => setTimeout(r, 1_500));
    const statementDrawn = await frame(page).locator('g[data-el="x1enonce_1"]').count();
    said.push({ key: route.request().url().split("/dire/")[1], statementDrawn });
    await route.fulfill({ json: { text: "On passe en mode où tu participes.", url: null } });
  });
  const tutor = { id: "ines", name: "Inès", gender: "f", color: "#7a4", relances: { passe_participe: 3 } };
  await fakeFil(page, { raw: await reservoir(page), practice, tutor });
  await page.goto("/lecon/nouvelle?enonce=x&vitesse=10&deroule=expose");
  await expect(frame(page)).toBeVisible({ timeout: 60_000 });
  await begin(page);
  await expect(frame(page)).toHaveAttribute("data-status", "ended", { timeout: 240_000 });
  await expect(quick(page)).toBeVisible({ timeout: 15_000 });
  await page.getByTestId("answer-bar").locator("input").fill("Oui, mais plus difficile");
  await page.getByTestId("answer-bar").locator('[data-action="send"]').click();
  await expect(page.getByTestId("step-label")).toContainText("sur 9", { timeout: 30_000 });
  await expect(page.locator('.fil-mode [data-mode="interactif"]')).toHaveAttribute("aria-pressed", "true");
  const sent = await calls(page);
  // read by the code: no call to the tutor's decision; the wish goes with the exercise
  expect(sent.filter((c) => c.kind === "intervention").length).toBe(0);
  const asked = sent.filter((c) => c.kind === "entrainement");
  expect(asked.length).toBe(1);
  expect(asked[0].precision).toBe("plus difficile");
  // X1c: « On passe en mode où tu participes. » said once, before the statement is drawn
  await expect(frame(page).locator('g[data-el="x1enonce_1"]')).toBeVisible({ timeout: 60_000 });
  expect(said.length).toBe(1);
  expect(said[0].key).toMatch(/^passe_participe\.[0-2]$/);
  expect(said[0].statementDrawn).toBe(0);
});
