// R10: the lesson goes on by itself after the tutor's answer to the student (feedback 65), for
// each form of the answer and each mode; it waits only for a pause asked or a question to the
// student (the answer box open). « Recommence à l'étape 1 » goes back at once (66), « efface le
// tableau » erases everything shown (67). Lesson « au fil » simulated (`fil-fake`): nothing paid.
// Run alone, one file at a time: `npx playwright test e2e/r10-reprise.spec.ts`.
import { expect, test, type Page } from "@playwright/test";

import { begin, calls, fakeFil, reservoir, type Ev, type FakeDecision, type Step } from "./fil-fake";

const frame = (page: Page) => page.locator(".lesson-frame");
const clock = async (page: Page) => Number((await frame(page).getAttribute("data-time")) ?? "0");

test.use({ viewport: { width: 1280, height: 720 } });

async function ask(page: Page, text: string) {
  await page.keyboard.press("c");
  const bar = page.getByTestId("answer-bar");
  await bar.getByLabel("Ta question").fill(text);
  await bar.getByRole("button", { name: "Envoyer" }).click();
}

type Mode = "participe" | "ecoute" | "pas-a-pas";
const MODES: Mode[] = ["participe", "ecoute", "pas-a-pas"];

async function open(page: Page, mode: Mode, fake: { forme?: "orale" | "tableau" | "autrement"; decision?: FakeDecision; check?: string; hand?: string; extra?: Ev; cutForBoard?: boolean; replan?: boolean }) {
  if (mode === "pas-a-pas") {
    await page.addInitScript(() => window.localStorage.setItem("griboard.reglages", JSON.stringify({ v: 2, stepMode: true })));
  }
  const raw = await reservoir(page);
  const replan = fake.replan
    ? { plan: [{ id: "s2", title: "Une autre suite", kind: "explain", dur: 30 }], steps: [{ id: "s2", kind: "explain", beats: [{ say: "Voici la nouvelle suite du programme, pas à pas.", do: [{ do: "draw", el: { type: "text", id: "s2_new", text: "Autre méthode" } }] }, { say: "Et on continue tranquillement.", do: [{ do: "draw", el: { type: "text", id: "s2_go", text: "On continue" } }] }] } as unknown as Step] }
    : undefined;
  await fakeFil(page, { raw, forme: fake.forme as "orale" | "tableau" | undefined, decision: fake.decision, check: fake.check, hand: fake.hand, extra: fake.extra, cutForBoard: fake.cutForBoard, replan });
  await page.goto(`/lecon/nouvelle?enonce=x&vitesse=3${mode === "ecoute" ? "&deroule=expose" : ""}`); // T2: 3× (was 1×)
  await expect(frame(page)).toBeVisible({ timeout: 60_000 });
  await begin(page);
  if (mode === "pas-a-pas") {
    // each beat waits for « Suivant »: on to the first beat of step 1
    await expect
      .poll(
        async () => {
          if ((await frame(page).getAttribute("data-status")) === "beat-end") await page.locator('[data-action="resume"]').click();
          return `${await frame(page).getAttribute("data-step")}:${await frame(page).getAttribute("data-status")}`;
        },
        { timeout: 90_000, intervals: [300] },
      )
      .toBe("s1:playing");
  }
  await expect(frame(page)).toHaveAttribute("data-step", "s1", { timeout: 60_000 });
  await expect(frame(page)).toHaveAttribute("data-status", "playing", { timeout: 20_000 });
  await page.waitForTimeout(mode === "pas-a-pas" ? 100 : 400);
}

/** After the answer, the board's clock moves again without any click. */
async function goesOn(page: Page) {
  await expect.poll(async () => (await calls(page)).filter((c) => c.kind === "intervention").length, { timeout: 15_000 }).toBeGreaterThan(0);
  await expect(page.getByTestId("hand-reply")).toHaveCount(0, { timeout: 30_000 });
  const t0 = await clock(page);
  await expect.poll(() => clock(page), { timeout: 20_000 }).toBeGreaterThan(t0 + 0.3);
}

for (const mode of MODES) {
  test(`R10 (65) ${mode}: an oral answer, the model said « attendre » with no question: the lesson goes on`, async ({ page }) => {
    await open(page, mode, { decision: { reprise: "attendre" } });
    await ask(page, "pourquoi le cône ?");
    await goesOn(page);
  });
}

test("R10 (65): an oral answer « auto »: the lesson goes on", async ({ page }) => {
  await open(page, "participe", {});
  await ask(page, "pourquoi le cône ?");
  await goesOn(page);
});

test("R10 (65), A2: on the board (a zone beside the notebook): the lesson goes on by itself after it", async ({ page }) => {
  await open(page, "participe", { forme: "tableau", cutForBoard: true, hand: "Je te montre le calcul au tableau." });
  await ask(page, "montre-moi le calcul au tableau");
  await expect(frame(page)).toHaveAttribute("data-annex", "1", { timeout: 30_000 });
  // A2: no « On reprend ? » any more: the answer does not end on a question, straight back
  await expect(frame(page)).toHaveAttribute("data-annex", "0", { timeout: 60_000 });
  await expect(page.getByTestId("resume-ask")).toHaveCount(0);
  const t0 = await clock(page);
  await expect.poll(() => clock(page), { timeout: 20_000 }).toBeGreaterThan(t0 + 0.3);
});

test("R10 (65), A2: « autrement » (a zone beside the notebook): the lesson goes on after it", async ({ page }) => {
  await open(page, "participe", { forme: "autrement", cutForBoard: true, hand: "Je te le montre autrement." });
  await ask(page, "je comprends pas");
  await expect(frame(page)).toHaveAttribute("data-annex", "1", { timeout: 30_000 });
  await expect(frame(page)).toHaveAttribute("data-annex", "0", { timeout: 60_000 });
  await expect(page.getByTestId("resume-ask")).toHaveCount(0);
  const t0 = await clock(page);
  await expect.poll(() => clock(page), { timeout: 20_000 }).toBeGreaterThan(t0 + 0.3);
});

test("R10 (65): the plan rewritten (« reecrire »): the lesson goes on with the new step", async ({ page }) => {
  await open(page, "participe", { replan: true, hand: "D'accord, je change la suite du programme." });
  await ask(page, "non, je veux une autre méthode");
  await expect(frame(page)).toHaveAttribute("data-step", "s2", { timeout: 120_000 });
  const t0 = await clock(page);
  await expect.poll(() => clock(page), { timeout: 20_000 }).toBeGreaterThan(t0 + 0.3);
});

test("R10 (65): the answer ends on a question: paused, the answer box open", async ({ page }) => {
  await open(page, "participe", { decision: { reprise: "attendre" }, hand: "C'est la dérivée du volume. Tu vois pourquoi ?" });
  await ask(page, "pourquoi le cône ?");
  await expect(page.getByTestId("hand-reply")).toContainText("Tu vois pourquoi", { timeout: 15_000 });
  await expect(page.getByTestId("answer-bar")).toBeVisible({ timeout: 15_000 });
  const t0 = await clock(page);
  await page.waitForTimeout(3000);
  expect(await clock(page)).toBeLessThan(t0 + 0.05);
  await expect(page.getByTestId("answer-bar")).toBeVisible();
});

test("R10 (65): a pause asked: the lesson stays paused", async ({ page }) => {
  await open(page, "participe", { decision: { reponse: "taire", reprise: "hold", actions: ["pause"], intentions: ["demande_action"] } });
  await ask(page, "attends, je note");
  await page.waitForTimeout(2500);
  const t0 = await clock(page);
  await page.waitForTimeout(3000);
  expect(await clock(page)).toBeLessThan(t0 + 0.05);
});

test("R10 (66): « recommence à l'étape 1 » during step 2: back to step 1 at once, from its start", async ({ page }) => {
  await open(page, "ecoute", { hand: "D'accord, on reprend au début.", extra: { revenir: "s1" } });
  await expect(frame(page)).toHaveAttribute("data-step", "s2", { timeout: 120_000 });
  await page.waitForTimeout(500);
  await ask(page, "recommence à l'étape 1");
  await expect(frame(page)).toHaveAttribute("data-step", "s1", { timeout: 20_000 });
  const t0 = await clock(page);
  await expect.poll(() => clock(page), { timeout: 20_000 }).toBeGreaterThan(t0 + 0.3);
  expect((await calls(page)).filter((c) => c.kind === "question" && c.after === "s2").length).toBe(0);
});

test("R10 (67): « efface le tableau »: everything shown erased, the programme kept, the lesson goes on", async ({ page }) => {
  await open(page, "ecoute", { hand: "J'efface tout le tableau.", extra: { actions_tableau: [{ nom: "effacer_tout" }] } });
  await expect(frame(page)).toHaveAttribute("data-step", "s2", { timeout: 120_000 });
  const before = await page.locator("[data-el]:not([data-el^='g_prog'])").count();
  expect(before).toBeGreaterThan(0);
  await ask(page, "efface le tableau");
  await expect(page.getByTestId("hand-reply")).toHaveCount(0, { timeout: 30_000 });
  const shown = await page.locator("[data-el]:not([data-el^='g_prog'])").evaluateAll((els) => els.map((e) => e.getAttribute("data-el")));
  // only what the lesson writes after the erasing may be there
  expect(shown.length).toBeLessThan(before);
  const t0 = await clock(page);
  await expect.poll(() => clock(page), { timeout: 20_000 }).toBeGreaterThan(t0 + 0.3);
});
