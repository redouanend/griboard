// D2 (DECISIONS 10/12 21 h 50): after a jump by a click on the progress bar, « Revenir où
// j'étais » shows for 5 s and brings back the step and the time of before (/lecon/pont: a fixed
// lesson, no API, nothing asked of a model).
import { expect, test, type Page } from "@playwright/test";

const frame = (page: Page) => page.locator(".lesson-frame");

test.use({ viewport: { width: 1280, height: 720 } });

type Player = { segments: () => { start: number }[]; seekTime: (t: number) => void };

async function seekToSecondBoard(page: Page): Promise<void> {
  const starts = await page.evaluate(() => (window as unknown as { __player: Player }).__player.segments().map((s) => s.start));
  for (const start of starts) {
    if (Number.isNaN(start)) continue;
    await page.evaluate((t) => (window as unknown as { __player: Player }).__player.seekTime(t), start + 0.01);
    if ((await frame(page).getAttribute("data-board")) === "1") return;
  }
  throw new Error("no second board");
}

test("D2: a jump on the progress bar, then « Revenir où j'étais » for 5 s", async ({ page }) => {
  await page.goto("/lecon/pont?vitesse=10");
  await expect(page.locator(".lesson-frame[data-started]")).toBeVisible({ timeout: 60_000 });
  await page.locator('[data-action="play"]').click(); // pause
  await seekToSecondBoard(page);
  const step = await frame(page).getAttribute("data-step");
  const back = page.getByTestId("jump-back");
  await expect(back).toHaveCount(0);

  // the jump: the first step, the button shows
  await page.locator(".progress-step").first().click();
  await expect(frame(page)).toHaveAttribute("data-board", "0");
  await expect(back).toBeVisible();
  await expect(back).toContainText("Revenir où j'étais");
  await page.screenshot({ path: "e2e/captures/d2-saut.png" });

  // back where it was: the same step, the second board
  await back.click();
  await expect(back).toHaveCount(0);
  await expect(frame(page)).toHaveAttribute("data-board", "1");
  await expect(frame(page)).toHaveAttribute("data-step", step ?? "");

  // another jump: the button goes by itself after 5 s
  await page.locator(".progress-step").first().click();
  await expect(back).toBeVisible();
  await page.waitForTimeout(5_300);
  await expect(back).toHaveCount(0);
  await expect(frame(page)).toHaveAttribute("data-board", "0");
});
