// R18 (DECISIONS 10/12 23 h 15): the answer page is a rough sheet. A question asked while it is
// open is written on that page, under what is there (never a second page); the student's words
// to « On reprend ? » go through the tutor's decision: a question, « non » (the page stays),
// « oui » (the lesson goes on).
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

/** Typed in the bar while « On reprend ? » is shown. */
async function answerResume(page: Page, text: string) {
  await expect(page.getByTestId("resume-ask")).toBeVisible({ timeout: 60_000 });
  const input = page.getByTestId("answer-bar").getByLabel("Ta question");
  await input.fill(text);
  await input.press("Enter");
}

const interventions = async (page: Page) => (await calls(page)).filter((c) => c.kind === "intervention");
// the pages drawn (the board is drawn more than once: the window and the dimmed notebook behind)
const pages = (page: Page) => page.evaluate(() => [...new Set([...document.querySelectorAll("g[data-annex]")].map((g) => g.getAttribute("data-annex")))]);
// where an element is written on the paper (the live board, its own coordinates)
const y = (page: Page, id: string) => page.evaluate((id) => (document.querySelector(`.lesson-frame > svg.board [data-el="${id}"]`) as SVGGraphicsElement | null)?.getBBox().y ?? NaN, id);

test("R18: three questions on the same answer page, then « non » keeps it open and « oui » closes it", async ({ page }) => {
  const raw = await reservoir(page);
  await fakeFil(page, {
    raw,
    pages: true,
    hand: "Je te montre au tableau.",
    formes: ["tableau", "tableau", "tableau", "orale", "orale"],
    decisions: [{}, {}, {}, { reponse: "taire", reprise: "attendre", intentions: ["demande_action"] }, { reponse: "taire", reprise: "auto", intentions: ["acquiescement"] }],
    extras: [{}, { reprendre: "question" }, { reprendre: "question" }, { reprendre: "non" }, { reprendre: "oui" }],
  });
  await page.goto("/lecon/nouvelle?enonce=x&vitesse=1&deroule=expose");
  await expect(frame(page)).toBeVisible({ timeout: 60_000 });
  await begin(page);
  await expect(frame(page)).toHaveAttribute("data-step", "s1", { timeout: 30_000 });
  await ask(page, "Pourquoi un cône ?");
  await expect(frame(page)).toHaveAttribute("data-annex", "1", { timeout: 60_000 });
  await expect(page.locator('[data-el="q1_t"]').first()).toBeVisible({ timeout: 60_000 });

  // 2nd question, typed to « On reprend ? »: the tutor's decision says it is a question; its
  // answer is written on the same page, under the first one
  await answerResume(page, "attends, encore une chose : et la pente ?");
  await expect.poll(async () => (await interventions(page)).length, { timeout: 15_000 }).toBe(2);
  const second = (await interventions(page))[1] as { etat?: { page?: string; question?: string } };
  expect(second.etat?.page).toBe("q1");
  expect(second.etat?.question).toBe("On reprend ?");
  await expect(frame(page)).toHaveAttribute("data-step", "q2", { timeout: 60_000 });
  await expect(page.locator('[data-el="q2_t"]').first()).toBeVisible({ timeout: 60_000 });
  await expect(frame(page)).toHaveAttribute("data-annex", "1");
  expect(await pages(page)).toEqual(["q1"]); // never a second page
  expect(await y(page, "q2_t")).toBeGreaterThan(await y(page, "q1_t"));
  // the layout was asked with the page of q2
  const prepared = await page.evaluate(() => (window as unknown as { __prep: { fil?: { pages?: Record<string, string> } }[] }).__prep);
  expect(prepared.some((b) => b.fil?.pages?.q2 === "q1")).toBe(true);

  // 3rd question: on the same page again
  await answerResume(page, "attends, encore une chose : et le volume ?");
  await expect(frame(page)).toHaveAttribute("data-step", "q3", { timeout: 60_000 });
  await expect(page.locator('[data-el="q3_t"]').first()).toBeVisible({ timeout: 60_000 });
  expect(await pages(page)).toEqual(["q1"]);
  await expect(page.locator('[data-el="q1_t"]').first()).toBeVisible(); // what was written stays
  await page.screenshot({ path: "e2e/captures/r18-brouillon.png" });

  // « non »: the page stays open, no countdown
  await answerResume(page, "non, je veux revoir");
  await expect.poll(async () => (await interventions(page)).length, { timeout: 15_000 }).toBe(4);
  await expect(page.getByTestId("resume-ask")).toBeVisible({ timeout: 15_000 });
  await page.waitForTimeout(6_500);
  await expect(frame(page)).toHaveAttribute("data-annex", "1");
  await expect(page.getByTestId("resume-ask")).not.toContainText(/\d s/);

  // « oui »: the page closes, the lesson goes on in the notebook
  await answerResume(page, "oui vas-y");
  await expect.poll(async () => (await interventions(page)).length, { timeout: 15_000 }).toBe(5);
  await expect(frame(page)).toHaveAttribute("data-annex", "0", { timeout: 30_000 });
  await expect(frame(page)).toHaveAttribute("data-step", "s2", { timeout: 120_000 });
});
