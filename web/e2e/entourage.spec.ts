// S13f: a loop round a formula with a root and a fraction contains it entirely (corners
// included), and two loops on neighbouring formulas do not touch (S13g: nor get tighter). Capture in e2e/captures/.
import { readFileSync } from "node:fs";
import { join } from "node:path";

import { expect, test } from "@playwright/test";

const SCENARIO = readFileSync(join(__dirname, "fixtures", "entourage.json"), "utf-8");

for (const font of ["Caveat", "Lexend"]) {
  test(`loops round « t = √(2h/g) » contain it and do not touch · ${font}`, async ({ page }) => {
    await page.goto(`/dev/lecteur?vitesse=10&police=${font}`);
    await page.getByLabel("Scénario").fill(SCENARIO);
    await page.locator('[data-action="validate"]').click();
    await expect(page.locator('[data-report="ok"]')).toBeVisible({ timeout: 60_000 });
    const player = page.locator(".player");
    if ((await player.getAttribute("data-status")) === "paused") await page.locator('[data-action="play"]').click();
    await expect(player).toHaveAttribute("data-status", "ended", { timeout: 120_000 });
    const board = page.locator(".player svg.board");
    const loops = board.locator('[data-mark="circle"][data-mark-done]');
    await expect(loops).toHaveCount(2);
    // the browser check ran on the finished loops: no corner cut
    await expect(page.locator(".issues")).toHaveAttribute("data-checked", /[1-9]/);
    expect(await page.locator('.issues li[data-issue="mark"]').allInnerTexts()).toEqual([]);
    // each loop contains the rendered formula (screen boxes), and the two loops do not touch
    const boxes = await page.evaluate(() => {
      const r = (el: Element | null) => {
        const b = el!.getBoundingClientRect();
        return { x: b.x, y: b.y, w: b.width, h: b.height };
      };
      return ["f1", "f2"].map((id) => ({
        formula: r(document.querySelector(`[data-content="${id}"]`)),
        loop: r(document.querySelector(`[data-mark="circle"][data-mark-of="${id}"] path`)),
      }));
    });
    for (const { formula, loop } of boxes) {
      expect(loop.x).toBeLessThan(formula.x);
      expect(loop.y).toBeLessThan(formula.y);
      expect(loop.x + loop.w).toBeGreaterThan(formula.x + formula.w);
      expect(loop.y + loop.h).toBeGreaterThan(formula.y + formula.h);
    }
    expect(boxes[0].loop.y + boxes[0].loop.h).toBeLessThanOrEqual(boxes[1].loop.y + 0.5);
    // S13g: the second formula comes down just enough: both loops keep their roundest shape
    for (const id of ["f1", "f2"])
      expect(await board.locator(`[data-mark="circle"][data-mark-of="${id}"]`).getAttribute("data-loop-tighter")).toBe("[0]");
    await board.screenshot({ path: `e2e/captures/entourage-${font}.png` });
  });
}
