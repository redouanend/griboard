// S13v: oral first, showing the board; the immediate reaction to a typed question, a raised
// hand and an action on a block. The API of the lesson « au fil » is simulated (fil-fake.ts).
import { expect, test, type Page } from "@playwright/test";

import { begin, calls, fakeFil, reservoir, type Fake } from "./fil-fake";

const frame = (page: Page) => page.locator(".lesson-frame");
const bar = (page: Page) => page.getByTestId("answer-bar");

test.use({ viewport: { width: 1280, height: 720 } });

async function lesson(page: Page, extra: Partial<Fake> = {}) {
  const raw = await reservoir(page);
  await fakeFil(page, { raw, ...extra });
  await page.goto("/lecon/nouvelle?enonce=" + encodeURIComponent("Un réservoir conique se remplit…") + "&vitesse=10");
  await expect(frame(page)).toBeVisible({ timeout: 60_000 });
  await begin(page);
}

test("S13v: a question on a formula already written: said aloud, the camera on it, no annex page", async ({ page }) => {
  await lesson(page, { show: true, hand: "dh/dt, c'est la vitesse à laquelle l'eau monte." });
  await expect(frame(page)).toHaveAttribute("data-step", "s2", { timeout: 120_000 });
  await page.keyboard.press("c");
  await expect(bar(page)).toBeVisible({ timeout: 5_000 });
  await bar(page).locator("input").fill("C'est quoi ce dh/dt ?");
  await bar(page).locator('[data-action="send"]').click();
  const pointed = page.locator("[data-pointed]");
  await expect(pointed).toHaveCount(1, { timeout: 10_000 });
  await expect(frame(page)).toHaveAttribute("data-follow", "0"); // the camera went on it
  const sent = (await calls(page)).filter((c) => c.kind === "intervention");
  const board = sent[0].tableau as { id: string; type: string; texte: string }[];
  expect(board.some((b) => b.type === "figure" && b.texte.includes("4 m"))).toBe(true); // its labels
  const id = board.find((b) => b.texte.includes("$"))!.id; // a formula written in a text
  expect(id).toBe("t_goal");
  await expect(pointed).toHaveAttribute("data-pointed", id);
  await expect(frame(page)).toHaveAttribute("data-annex", "0");
  // the answer over: nothing pointed, the camera back on the lesson, no mini-step asked
  await expect(pointed).toHaveCount(0, { timeout: 10_000 });
  await expect(frame(page)).toHaveAttribute("data-follow", "1");
  await expect(frame(page)).toHaveAttribute("data-status", "playing", { timeout: 10_000 });
  expect((await calls(page)).some((c) => c.kind === "etape")).toBe(false);
});
