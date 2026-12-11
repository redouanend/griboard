// S13q, point 1 (A2, « tableau sans fin »): the answer page was a window over the notebook that
// the cross, Escape or a click outside closed, kept in « Tes questions ». A2: no window any more:
// the answer is written on the lesson's board beside the notebook, the board keeps its size,
// nothing is dimmed, nothing to close, and the answer stays on the board (no stack).
import { expect, test, type Page } from "@playwright/test";

import { begin, fakeFil, reservoir } from "./fil-fake";

const frame = (page: Page) => page.locator(".lesson-frame");

test.use({ viewport: { width: 1280, height: 720 } });

test("S13q (A2): no window over the notebook; the answer stays on the board, the lesson goes on", async ({ page }) => {
  const raw = await reservoir(page);
  await fakeFil(page, { raw, forme: "tableau", voice: 1, miniBeats: 3 });
  await page.goto("/lecon/nouvelle?enonce=x&vitesse=3&deroule=expose");
  await expect(frame(page)).toBeVisible({ timeout: 60_000 });
  await begin(page);
  await expect(frame(page)).toHaveAttribute("data-step", "s1", { timeout: 30_000 });
  await page.keyboard.press("c");
  const bar = page.getByTestId("answer-bar");
  await bar.getByLabel("Ta question").fill("Pourquoi un cône ?");
  await bar.getByRole("button", { name: "Envoyer" }).click();
  await expect(frame(page)).toHaveAttribute("data-step", "q1", { timeout: 60_000 });
  await expect(frame(page)).toHaveAttribute("data-annex", "1");
  // the board keeps its full size: no window, nothing dimmed, no cross
  const board = await frame(page).locator(":scope > svg.board").boundingBox();
  const all = await frame(page).boundingBox();
  expect(board!.width / all!.width).toBeGreaterThan(0.98);
  await expect(page.getByTestId("annex-backdrop")).toHaveCount(0);
  await expect(page.getByTestId("annex-dim")).toHaveCount(0);
  await expect(page.locator('[data-action="close-annex"]')).toHaveCount(0);
  // Escape does not cut the answer
  await page.keyboard.press("Escape");
  await page.waitForTimeout(300);
  await expect(frame(page)).toHaveAttribute("data-step", "q1");
  // the lesson goes on after it; the answer stays where it was written (no « Tes questions »)
  await expect(frame(page)).toHaveAttribute("data-step", "s2", { timeout: 120_000 });
  await expect(page.locator('[data-el="q1_t"]').first()).toBeAttached();
  await expect(page.getByTestId("annex-stack")).toHaveCount(0);
  await expect(page.getByTestId("live-stop")).toHaveCount(0);
});
