// The player on /dev/lecteur: the examples play to the end with no box issue in the browser.
// Captures (ignored by git): e2e/captures/.
import { expect, test, type Page } from "@playwright/test";

const FONTS = ["ShadowsIntoLightTwo", "Kalam", "Caveat", "Lexend"];
const THEMES = ["clair", "sombre"];
const EXAMPLES = ["cone", "pont", "gradient"];

/** Answer a waiting question: pick the first choice if any, then show the solution. */
async function answer(page: Page) {
  const choice = page.locator("[data-choice]").first();
  if (await choice.count()) await choice.click();
  await page.locator('[data-action="solution"]').click();
}

async function playToEnd(page: Page, onStepEnd?: (step: string) => Promise<void>) {
  const player = page.locator(".player");
  for (let guard = 0; guard < 200; guard++) {
    await expect(player).toHaveAttribute("data-status", /ended|waiting|step-end/, { timeout: 120_000 });
    const status = await player.getAttribute("data-status");
    if (status === "ended") break;
    if (status === "waiting") await answer(page);
    if (status === "step-end") {
      await onStepEnd?.((await player.getAttribute("data-step")) ?? "?");
      await page.locator('[data-action="resume"]').click();
    }
  }
  await expect(player).toHaveAttribute("data-status", "ended");
}

async function issues(page: Page): Promise<string[]> {
  // the check really ran: several texts and formulas were measured
  const checked = Number(await page.locator(".issues").getAttribute("data-checked"));
  expect(checked).toBeGreaterThan(5);
  const shifted = await page.locator('.issues li[data-issue="shifted"]').allInnerTexts();
  console.log(`  ${checked} measured, ${shifted.length} automatic shift(s)`, shifted.join(" | "));
  return page.locator('.issues li[data-issue="overflow"], .issues li[data-issue="overlap"]').allInnerTexts();
}

test("cone.json plays at the test speed, one capture per step, no issue", async ({ page }) => {
  await page.goto("/dev/lecteur?exemple=cone&vitesse=10&pause=1");
  await expect(page.locator(".player")).toBeVisible({ timeout: 60_000 });
  const board = page.locator(".player svg.board");
  await playToEnd(page, async (step) => {
    await board.screenshot({ path: `e2e/captures/cone-${step}.png` });
  });
  await board.screenshot({ path: "e2e/captures/cone-fin.png" });
  expect(await issues(page)).toEqual([]);
});

// T2: each font once per example, the two themes in turn (was every font × every theme: 24
// plays for the same check; the theme changes colours, not the boxes measured)
for (const example of EXAMPLES) {
  FONTS.forEach((font, i) => {
    const theme = THEMES[(i + EXAMPLES.indexOf(example)) % THEMES.length];
    test(`${example} · ${font} · ${theme}`, async ({ page }) => {
      await page.goto(`/dev/lecteur?exemple=${example}&vitesse=25&police=${font}&theme=${theme}`);
      await expect(page.locator(".player")).toBeVisible({ timeout: 60_000 });
      await playToEnd(page);
      await page.locator(".player svg.board").screenshot({ path: `e2e/captures/${example}-${font}-${theme}.png` });
      expect(await issues(page)).toEqual([]);
    });
  });
}

// The two S05c examples (probas, histoire), light and dark, one capture per step (T2: merged
// here from exemples-s05c.spec.ts, the same play and the same check)
for (const example of ["probas", "histoire"]) {
  for (const theme of THEMES) {
    test(`${example} · ${theme}`, async ({ page }) => {
      await page.goto(`/dev/lecteur?exemple=${example}&vitesse=10&pause=1&theme=${theme}`);
      await expect(page.locator(".player")).toBeVisible({ timeout: 60_000 });
      const board = page.locator(".player svg.board");
      await playToEnd(page, async (step) => {
        await board.screenshot({ path: `e2e/captures/${example}-${theme}-${step}.png` });
      });
      await board.screenshot({ path: `e2e/captures/${example}-${theme}-fin.png` });
      expect(await issues(page)).toEqual([]);
    });
  }
}
