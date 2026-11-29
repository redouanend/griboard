// The two S05c examples (probas, histoire) play to the end on /dev/lecteur with no box issue,
// one capture per step (e2e/captures/<example>-<step>.png, ignored by git).
import { expect, test, type Page } from "@playwright/test";

async function playToEnd(page: Page, onStepEnd: (step: string) => Promise<void>) {
  const player = page.locator(".player");
  for (let guard = 0; guard < 200; guard++) {
    await expect(player).toHaveAttribute("data-status", /ended|waiting|step-end/, { timeout: 120_000 });
    const status = await player.getAttribute("data-status");
    if (status === "ended") break;
    if (status === "waiting") {
      const choice = page.locator("[data-choice]").first();
      if (await choice.count()) await choice.click();
      await page.locator('[data-action="solution"]').click();
    }
    if (status === "step-end") {
      await onStepEnd((await player.getAttribute("data-step")) ?? "?");
      await page.locator('[data-action="resume"]').click();
    }
  }
  await expect(player).toHaveAttribute("data-status", "ended");
}

for (const example of ["probas", "histoire"]) {
  for (const theme of ["clair", "sombre"]) {
    test(`${example} · ${theme}`, async ({ page }) => {
      await page.goto(`/dev/lecteur?exemple=${example}&vitesse=10&pause=1&theme=${theme}`);
      await expect(page.locator(".player")).toBeVisible({ timeout: 60_000 });
      const board = page.locator(".player svg.board");
      await playToEnd(page, async (step) => {
        await board.screenshot({ path: `e2e/captures/${example}-${theme}-${step}.png` });
      });
      await board.screenshot({ path: `e2e/captures/${example}-${theme}-fin.png` });
      const checked = Number(await page.locator(".issues").getAttribute("data-checked"));
      expect(checked).toBeGreaterThan(5);
      const bad = await page.locator('.issues li[data-issue="overflow"], .issues li[data-issue="overlap"]').allInnerTexts();
      expect(bad, bad.join("\n")).toEqual([]);
    });
  }
}
