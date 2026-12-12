// R33 (trial of 12/12 17 h 45): an order to move cut before its step (« Retourne à l'étape »)
// is asked « Quelle étape ? » (never sent to the tutor, never the « Petite pause » card), and
// the reply completes it; the lesson never pauses unless the student asks it: a decision that
// says « hold » for a question, or no decision at all (a failure), resumes. Lesson « au fil »
// simulated (`fil-fake`): nothing paid. Run alone: `npx playwright test e2e/r33-ordres.spec.ts`.
import { expect, test, type Page } from "@playwright/test";

import { begin, calls, fakeFil, reservoir, type FakeDecision } from "./fil-fake";

const frame = (page: Page) => page.locator(".lesson-frame");
const clock = async (page: Page) => Number((await frame(page).getAttribute("data-time")) ?? "0");

test.use({ viewport: { width: 1280, height: 720 } });

async function ask(page: Page, text: string) {
  await page.keyboard.press("c");
  const bar = page.getByTestId("answer-bar");
  await bar.getByLabel("Ta question").fill(text);
  await bar.getByRole("button", { name: "Envoyer" }).click();
}

async function open(page: Page, decisions?: (FakeDecision | null)[]) {
  const raw = await reservoir(page);
  await fakeFil(page, { raw, hand: "La pente, c'est la vitesse de la hauteur.", decisions });
  await page.goto("/lecon/nouvelle?enonce=x&vitesse=3");
  await expect(frame(page)).toBeVisible({ timeout: 60_000 });
  await begin(page);
  await expect(frame(page)).toHaveAttribute("data-step", "s1", { timeout: 60_000 });
  await expect(frame(page)).toHaveAttribute("data-status", "playing", { timeout: 20_000 });
}

/** The lesson moves again by itself, the « Petite pause » card never shown. */
async function goesOn(page: Page) {
  await expect(page.getByTestId("hand-reply")).toHaveCount(0, { timeout: 30_000 });
  const t0 = await clock(page);
  await expect.poll(() => clock(page), { timeout: 20_000 }).toBeGreaterThan(t0 + 0.3);
  await expect(page.getByTestId("pause-card")).toHaveCount(0);
}

test("R33: « Retourne à l'étape » alone: « Quelle étape ? », then « 1 »: back to step 1", async ({ page }) => {
  await open(page);
  await page.locator(".lesson-frame[data-step='s2']").waitFor({ timeout: 120_000 });
  await page.waitForTimeout(500);
  await ask(page, "Retourne à l'étape");
  await expect(page.getByTestId("hand-reply")).toContainText("étape ?", { timeout: 10_000 });
  await expect(page.getByTestId("pause-card")).toHaveCount(0);
  // the box waits for the reply: nothing sent to the tutor, nothing told to the API yet
  const bar = page.getByTestId("answer-bar");
  await expect(bar).toBeVisible({ timeout: 10_000 });
  await page.waitForTimeout(1500);
  const kinds = async () => (await calls(page)).map((c) => c.kind);
  expect(await kinds()).not.toContain("intervention");
  expect(await kinds()).not.toContain("ordre");
  await expect(page.getByTestId("pause-card")).toHaveCount(0);
  const box = bar.getByRole("textbox").first();
  await box.fill("1");
  await bar.getByRole("button", { name: "Envoyer" }).click();
  await expect(frame(page)).toHaveAttribute("data-step", "s1", { timeout: 20_000 });
  const told = (await calls(page)).filter((c) => c.kind === "ordre");
  expect(told.map((c) => c.texte)).toEqual(["Retourne à l'étape 1"]);
  expect(await kinds()).not.toContain("intervention");
  await goesOn(page);
});

test("R33: a question decided « hold » (no pause asked) resumes, without the card", async ({ page }) => {
  await open(page, [{ reprise: "hold", actions: ["pause"] }]);
  await page.waitForTimeout(400);
  await ask(page, "c'est quoi la pente ?");
  await expect.poll(async () => (await calls(page)).filter((c) => c.kind === "intervention").length, { timeout: 15_000 }).toBe(1);
  await goesOn(page);
});

test("R33: no decision at all (a failure): the fault is said, the lesson resumes, no card", async ({ page }) => {
  await open(page, [null]);
  await page.waitForTimeout(400);
  await ask(page, "c'est quoi la pente ?");
  await expect.poll(async () => (await calls(page)).filter((c) => c.kind === "intervention").length, { timeout: 15_000 }).toBe(1);
  await goesOn(page);
});

test("R33: « attends » asked: the lesson stays paused (the one pause wanted)", async ({ page }) => {
  await open(page);
  await page.waitForTimeout(400);
  await ask(page, "attends");
  await expect(page.getByTestId("pause-card")).toBeVisible({ timeout: 15_000 });
  const t0 = await clock(page);
  await page.waitForTimeout(2500);
  expect(await clock(page)).toBeLessThan(t0 + 0.05);
});

test("R33: « Je ne sais pas » (button) at Gribou's question: /reponse, Gribou neutral, never « pas tout à fait »", async ({ page }) => {
  const raw = await reservoir(page);
  await fakeFil(page, { raw, verdicts: [{ verdict: "faux", sais_pas: true, by: "code", missing: "", relance: "Regarde comment la hauteur change." }] });
  await page.goto("/lecon/nouvelle?enonce=x&vitesse=10");
  await expect(frame(page)).toBeVisible({ timeout: 60_000 });
  await begin(page);
  await expect(frame(page)).toHaveAttribute("data-status", "waiting", { timeout: 120_000 });
  const quick = page.getByTestId("answer-bar").getByTestId("quick-answers");
  await expect(quick.locator("[data-quick='ne-sais-pas']")).toBeVisible({ timeout: 20_000 });
  // Gribou's question said (its bubble), then « Je ne sais pas »
  await page.waitForTimeout(1500);
  const said: string[] = [];
  const watch = setInterval(() => {
    void page.getByTestId("gribou-subtitle").textContent({ timeout: 100 }).then((t) => t && said.push(t), () => undefined);
  }, 100);
  await quick.locator("[data-quick='ne-sais-pas']").click();
  await expect.poll(async () => (await calls(page)).filter((c) => c.kind === "reponse").map((c) => c.text), { timeout: 15_000 }).toEqual(["Je ne sais pas."]);
  await page.waitForTimeout(3000);
  clearInterval(watch);
  const after = said.join(" | ");
  expect(after).not.toMatch(/pas tout à fait|presque|pas encore|oups|raté/i);
  expect(after).toMatch(/Pas de souci|T'inquiète|Pas de panique|Ça arrive|on y va doucement/);
});
