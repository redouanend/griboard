// R18 (DECISIONS 10/12 23 h 15): the answer is a rough sheet. A question asked while it is
// written is written there, under what is there (never a second zone). A2: the zone is on the
// lesson's board beside the notebook; no more « On reprend ? » (its answer by the decision is now
// the answer to « C'est plus clair ? », see a2-sans-fin).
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

const interventions = async (page: Page) => (await calls(page)).filter((c) => c.kind === "intervention");
// the answer zones drawn on the board
const pages = (page: Page) => page.evaluate(() => [...new Set([...document.querySelectorAll(".lesson-frame > svg.board g[data-annex]")].map((g) => g.getAttribute("data-annex")))]);
// where an element is written on the board (its own coordinates)
const y = (page: Page, id: string) => page.evaluate((id) => (document.querySelector(`.lesson-frame > svg.board [data-el="${id}"]`) as SVGGraphicsElement | null)?.getBBox().y ?? NaN, id);

test("R18 (A2): questions asked while an answer is written go in the same zone, under it; then the lesson goes on", async ({ page }) => {
  const raw = await reservoir(page);
  await fakeFil(page, { raw, pages: true, hand: "Je te montre au tableau.", formes: ["tableau", "tableau", "tableau"], miniBeats: 6, voice: 1 });
  await page.goto("/lecon/nouvelle?enonce=x&vitesse=1&deroule=expose");
  await expect(frame(page)).toBeVisible({ timeout: 60_000 });
  await begin(page);
  await expect(frame(page)).toHaveAttribute("data-step", "s1", { timeout: 30_000 });
  await ask(page, "Pourquoi un cône ?");
  await expect(frame(page)).toHaveAttribute("data-annex", "1", { timeout: 60_000 });
  await expect(page.locator('[data-el="q1_t"]').first()).toBeVisible({ timeout: 60_000 });

  // 2nd question while the answer is written: in the same zone, under it
  await ask(page, "et la pente ?");
  await expect.poll(async () => (await interventions(page)).length, { timeout: 15_000 }).toBe(2);
  const second = (await interventions(page))[1] as { etat?: { page?: string } };
  expect(second.etat?.page).toBe("q1");
  await expect(frame(page)).toHaveAttribute("data-step", "q2", { timeout: 60_000 });
  await expect(page.locator('[data-el="q2_t"]').first()).toBeVisible({ timeout: 60_000 });
  await expect(frame(page)).toHaveAttribute("data-annex", "1");
  expect(await pages(page)).toEqual(["q1"]); // never a second zone
  expect(await y(page, "q2_t")).toBeGreaterThan(await y(page, "q1_t"));
  // the layout was asked with the zone of q2
  const prepared = await page.evaluate(() => (window as unknown as { __prep: { fil?: { pages?: Record<string, string> } }[] }).__prep);
  expect(prepared.some((b) => b.fil?.pages?.q2 === "q1")).toBe(true);

  // 3rd question: in the same zone again
  await ask(page, "et le volume ?");
  await expect(frame(page)).toHaveAttribute("data-step", "q3", { timeout: 60_000 });
  await expect(page.locator('[data-el="q3_t"]').first()).toBeVisible({ timeout: 60_000 });
  expect(await pages(page)).toEqual(["q1"]);
  await expect(page.locator('[data-el="q1_t"]').first()).toBeVisible(); // what was written stays
  await page.screenshot({ path: "e2e/captures/r18-brouillon.png" });

  // the answers do not ask anything: back to the lesson by itself, which goes on
  await expect(frame(page)).toHaveAttribute("data-annex", "0", { timeout: 60_000 });
  await expect(frame(page)).toHaveAttribute("data-step", "s2", { timeout: 120_000 });
  await expect(page.locator('[data-el="q3_t"]').first()).toBeAttached(); // kept on the board
});
