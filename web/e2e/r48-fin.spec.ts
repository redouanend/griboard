// R48 (trials of 15/12, decisions of Redouane): the end of the board and the exercise asked.
// (A) Before the exercise is offered, the tutor goes to the « Au programme » (the camera on
// it), says the board is finished (`programme_fini`) and ticks the last line; only then
// `propose_exo`. (B) The bug of the 2nd trial: after « oui », the exercise was never played
// (the board loaded for ever): every answer of the fake API carries its plan revision, as the
// real one does (`stamp`). (C) « donne-moi un exercice supplémentaire »: the statement alone,
// on a blank zone under everything, the camera on it; the student searches; two buttons under
// it, « Corriger une question » and « Tout corriger »; each correction written under the
// statement. Fake API in the browser (no model called); the layout by the real API of the e2e.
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
    { id: "x1e1", kind: "explain", beats: [{ say: "Voici un exercice du même type.", do: [{ do: "section", title: "Entraînement : à toi de jouer", blank: true }, { do: "draw", el: { type: "text", id: "x1enonce", text: "Un cône de hauteur 3 m se remplit à 2 m³/min : à quelle vitesse monte l'eau ?" } }] }] },
    { id: "x1e2", kind: "explain", beats: [{ say: "À retenir : on relie, on dérive, on remplace.", do: [{ do: "draw", el: { type: "text", id: "x1retenir", text: "On relie r et h, on dérive le volume, on remplace." } }] }] },
  ] as unknown as Step[],
};

// the statement alone (`FilGenerator.practice(alone=True)`): two numbered questions
const alone = {
  plan: [{ id: "x1s", title: "Entraînement : à toi de chercher", kind: "explain", dur: 10 }],
  steps: [
    {
      id: "x1s",
      kind: "explain",
      beats: [
        {
          say: "Voici un nouvel exercice. Cherche, et demande-moi la correction quand tu veux.",
          do: [
            { do: "section", title: "Entraînement : à toi de chercher", blank: true },
            { do: "draw", el: { type: "text", id: "x1enonce", text: "Une cuve cylindrique de rayon 1 m se remplit à 3 m³/min. 1) Exprime V en fonction de h. 2) À quelle vitesse monte l'eau ?" } },
          ],
        },
      ],
    },
  ] as unknown as Step[],
};

const corrections = [
  {
    plan: { id: "x1c", title: "Entraînement : correction de la question 1", kind: "explain", dur: 10 },
    step: { id: "x1c", kind: "explain", beats: [{ say: "Question 1 : le volume d'un cylindre.", do: [{ do: "draw", el: { type: "text", id: "x1corr", text: "1) V = π × 1² × h = π h" } }] }] } as unknown as Step,
  },
  {
    plan: { id: "x1c", title: "Entraînement : correction", kind: "explain", dur: 10 },
    step: { id: "x1c", kind: "explain", beats: [{ say: "Question 2 : on dérive.", do: [{ do: "draw", el: { type: "text", id: "x1corr", text: "2) dh/dt = 3/π ≈ 0,95 m/min" } }] }] } as unknown as Step,
  },
];

const tutor = { id: "ines", name: "Inès", gender: "f", color: "#7a4", relances: { programme_fini: 3, propose_exo: 3 } };

/** Each cached phrase of the tutor asked, in order, with what the board shows at that moment:
 * the ticks of the « Au programme », and how much of it the camera shows (0 to 1). */
async function watchPhrases(page: Page) {
  const said: { key: string; ticks: number; onPlan: number; current: number }[] = [];
  await page.route("**/api/voix/tuteurs/*/dire/*", async (route) => {
    const key = route.request().url().split("/dire/")[1].split(".")[0];
    said.push({ key, ...(await planShown(page)) });
    await route.fulfill({ json: { text: key, url: null } });
  });
  return said;
}

/** The ticks of the « Au programme » card and the share of it inside the frame. */
async function planShown(page: Page) {
  return page.evaluate(() => {
    const plan = document.querySelector(".lesson-frame g[data-aside]");
    const box = document.querySelector(".lesson-frame")?.getBoundingClientRect();
    if (!plan || !box) return { ticks: -1, onPlan: 0, current: -1 };
    const lit = document.querySelector(".lesson-frame [data-aside-current]")?.getAttribute("data-aside-current");
    const r = plan.getBoundingClientRect();
    const w = Math.max(0, Math.min(r.right, box.right) - Math.max(r.left, box.left));
    const h = Math.max(0, Math.min(r.bottom, box.bottom) - Math.max(r.top, box.top));
    return { ticks: document.querySelectorAll(".lesson-frame [data-aside-tick]").length, current: lit == null ? -1 : Number(lit), onPlan: r.width * r.height > 0 ? (w * h) / (r.width * r.height) : 0 };
  });
}

/** The element `id` is drawn under every element drawn before the exercise (a blank zone)
 * and inside the frame (the camera went there). */
async function blankZone(page: Page, id: string) {
  return page.evaluate((id) => {
    const els = [...document.querySelectorAll<SVGGElement>(".lesson-frame g[data-el]")];
    const el = els.find((g) => g.getAttribute("data-el") === id);
    const box = document.querySelector(".lesson-frame")?.getBoundingClientRect();
    if (!el || !box) return "missing";
    const r = el.getBoundingClientRect();
    const before = els.filter((g) => !/x1/.test(g.getAttribute("data-el") ?? "") && !g.contains(el) && g.getBoundingClientRect().height > 0);
    const low = Math.max(...before.map((g) => g.getBoundingClientRect().bottom));
    if (r.top < low - 1) return `under nothing: ${r.top} above ${low}`;
    if (r.top < box.top - 1 || r.bottom > box.bottom + 1) return `out of the frame: ${r.top}-${r.bottom} / ${box.top}-${box.bottom}`;
    return "ok";
  }, id);
}

test("R48 A and B: the programme finished and ticked before the offer; « Oui »: the exercise is played", async ({ page }) => {
  test.setTimeout(400_000);
  const said = await watchPhrases(page);
  await fakeFil(page, { raw: await reservoir(page), practice, tutor, stamp: true });
  await page.goto("/lecon/nouvelle?enonce=x&vitesse=10&deroule=expose");
  await expect(frame(page)).toBeVisible({ timeout: 60_000 });
  await begin(page);
  await expect(frame(page)).toHaveAttribute("data-status", "ended", { timeout: 240_000 });
  // A: the camera goes to the « Au programme »: its last line still in progress, not ticked
  await expect.poll(async () => (await planShown(page)).onPlan, { timeout: 10_000, intervals: [50] }).toBeGreaterThan(0.5);
  const atEnd = await planShown(page);
  expect(atEnd.current).toBe(atEnd.ticks); // the line after the ticked ones is highlighted
  await expect(quick(page).getByRole("button", { name: "Oui" })).toBeVisible({ timeout: 20_000 });
  const keys = said.map((s) => s.key);
  expect(keys.indexOf("programme_fini")).toBeGreaterThanOrEqual(0);
  expect(keys.indexOf("programme_fini")).toBeLessThan(keys.indexOf("propose_exo"));
  const fini = said.find((s) => s.key === "programme_fini")!;
  expect(fini.onPlan).toBeGreaterThan(0.9); // the camera on the « Au programme »
  expect(fini.ticks).toBe(atEnd.ticks + 1); // its last line ticked before « on a fini »
  expect(fini.current).toBe(-1); // nothing in progress any more
  // B: « Oui »: its steps added, the statement played (before: « Je prépare la suite » for ever)
  await quick(page).getByRole("button", { name: "Oui" }).click();
  await expect(page.getByTestId("step-label")).toContainText("sur 9", { timeout: 30_000 });
  await expect(frame(page).locator('g[data-el="x1enonce_1"]')).toBeVisible({ timeout: 60_000 });
  await expect(frame(page).locator('g[data-el="x1retenir_1"]')).toBeVisible({ timeout: 60_000 });
  // its end: offered again, never the programme again (an exercise is no line of it)
  await expect(quick(page).getByRole("button", { name: "Oui" })).toBeVisible({ timeout: 60_000 });
  expect(said.filter((s) => s.key === "programme_fini").length).toBe(1);
});

test("R48 C: « donne-moi un exercice supplémentaire »: the statement alone, then « Corriger une question », « Tout corriger »", async ({ page }) => {
  test.setTimeout(400_000);
  await watchPhrases(page);
  await fakeFil(page, { raw: await reservoir(page), practice, alone, corrections, tutor, stamp: true });
  await page.goto("/lecon/nouvelle?enonce=x&vitesse=10&deroule=expose");
  await expect(frame(page)).toBeVisible({ timeout: 60_000 });
  await begin(page);
  await expect(frame(page)).toHaveAttribute("data-status", "ended", { timeout: 240_000 });
  await expect(quick(page).getByRole("button", { name: "Oui" })).toBeVisible({ timeout: 20_000 });
  await page.getByTestId("answer-bar").locator("input").fill("donne-moi un exercice supplémentaire");
  await page.getByTestId("answer-bar").locator('[data-action="send"]').click();
  // read by the code: the statement alone asked, one step
  await expect(page.getByTestId("step-label")).toContainText("sur 8", { timeout: 30_000 });
  let sent = await calls(page);
  expect(sent.filter((c) => c.kind === "intervention").length).toBe(0);
  const asked = sent.filter((c) => c.kind === "entrainement");
  expect(asked.length).toBe(1);
  expect(asked[0].seul).toBe(true);
  // the statement written on a blank zone, the camera on it; the student searches
  await expect(frame(page).locator('g[data-el="x1enonce_1"]')).toBeVisible({ timeout: 60_000 });
  await expect(quick(page).getByRole("button", { name: "Tout corriger" })).toBeVisible({ timeout: 60_000 });
  expect(await blankZone(page, "x1enonce_1")).toBe("ok");
  await expect(quick(page).getByRole("button", { name: "Corriger une question" })).toBeVisible();
  // « Corriger une question »: which one (2 questions), then its correction under the statement
  await quick(page).getByRole("button", { name: "Corriger une question" }).click();
  await expect(quick(page).getByRole("button", { name: "Question 2" })).toBeVisible({ timeout: 10_000 });
  await quick(page).getByRole("button", { name: "Question 1" }).click();
  await expect(frame(page).locator('g[data-el="x1corr_1"]')).toBeVisible({ timeout: 60_000 });
  const under = async (id: string, above: string) => page.evaluate(([a, b]) => {
    const box = (x: string) => document.querySelector(`.lesson-frame g[data-el="${x}"]`)?.getBoundingClientRect();
    return (box(a)?.top ?? 0) >= (box(b)?.bottom ?? Infinity) - 1;
  }, [id, above]);
  expect(await under("x1corr_1", "x1enonce_1")).toBe(true);
  // the search goes on (a question left): « Tout corriger »
  await expect(quick(page).getByRole("button", { name: "Tout corriger" })).toBeVisible({ timeout: 60_000 });
  await quick(page).getByRole("button", { name: "Tout corriger" }).click();
  await expect(frame(page).locator('g[data-el="x1corr_2"]')).toBeVisible({ timeout: 60_000 });
  expect(await under("x1corr_2", "x1corr_1")).toBe(true);
  sent = await calls(page);
  expect(sent.filter((c) => c.kind === "correction").map((c) => c.question)).toEqual([1, 0]);
  expect(await page.evaluate(() => (window as unknown as { __corrections?: number[] }).__corrections)).toEqual([1, 0]);
  // all corrected: the end of the board again (the offer), never the search
  await expect(quick(page).getByRole("button", { name: "Non merci" })).toBeVisible({ timeout: 60_000 });
  await expect(quick(page).getByRole("button", { name: "Tout corriger" })).toHaveCount(0);
});

test("R48 C: « corrige la question 2 » typed while he searches", async ({ page }) => {
  test.setTimeout(400_000);
  await fakeFil(page, { raw: await reservoir(page), practice, alone, corrections: [{ ...corrections[0], plan: { ...corrections[0].plan, title: "Entraînement : correction de la question 2" } }], stamp: true });
  await page.goto("/lecon/nouvelle?enonce=x&vitesse=10&deroule=expose");
  await expect(frame(page)).toBeVisible({ timeout: 60_000 });
  await begin(page);
  await expect(frame(page)).toHaveAttribute("data-status", "ended", { timeout: 240_000 });
  await expect(quick(page)).toBeVisible({ timeout: 20_000 });
  await page.getByTestId("answer-bar").locator("input").fill("un autre exercice");
  await page.getByTestId("answer-bar").locator('[data-action="send"]').click();
  await expect(quick(page).getByRole("button", { name: "Tout corriger" })).toBeVisible({ timeout: 60_000 });
  await page.getByTestId("answer-bar").locator("input").fill("corrige la question 2");
  await page.getByTestId("answer-bar").locator('[data-action="send"]').click();
  await expect(frame(page).locator('g[data-el="x1corr_1"]')).toBeVisible({ timeout: 60_000 });
  const sent = await calls(page);
  expect(sent.filter((c) => c.kind === "correction").map((c) => c.question)).toEqual([2]);
  expect(sent.filter((c) => c.kind === "intervention").length).toBe(0);
});
