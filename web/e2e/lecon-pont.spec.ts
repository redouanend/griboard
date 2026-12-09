// Lesson screen (S06) on /lecon/pont: the first board shrinks into the corner when the second
// opens; the stack unrolls, a thumbnail reopens its board over the current one, the cross
// folds it back; thumbnails can be hidden. Captures in e2e/captures/lecon-pont-*.png.
import { expect, test, type Page } from "@playwright/test";

const frame = (page: Page) => page.locator(".lesson-frame");

test.use({ viewport: { width: 1280, height: 720 } });

async function seekToSecondBoard(page: Page) {
  // the last segment of the first board, near its end: the next one opens the second board
  const start = await page.evaluate(() => {
    const p = (window as unknown as { __player: { segments: () => { kind: string; start: number; dur: number }[] } }).__player;
    return p.segments().map((s) => ({ start: s.start, dur: s.dur, kind: s.kind }));
  });
  for (let i = 0; i < start.length; i++) {
    if (Number.isNaN(start[i].start)) continue;
    await page.evaluate((t) => (window as unknown as { __player: { seekTime: (t: number) => void } }).__player.seekTime(t), start[i].start + 0.01);
    if ((await frame(page).getAttribute("data-board")) === "1") return i;
  }
  throw new Error("no second board");
}

test("board change, stack, reopen, cross, hide", async ({ page }) => {
  await page.goto("/lecon/pont?vitesse=10");
  await expect(frame(page)).toBeVisible({ timeout: 60_000 });
  await expect(page.locator(".lesson-frame[data-started]")).toBeVisible({ timeout: 60_000 }); // starts by itself
  await page.locator('[data-action="play"]').click(); // pause
  await seekToSecondBoard(page);

  // the old board shrinks into the corner, then the stack is there
  await expect(page.locator(".board-shrink")).toHaveCount(0, { timeout: 5_000 });
  const top = page.locator(".stack-top");
  await expect(top).toBeVisible();
  const fb = (await frame(page).boundingBox())!;
  const tb = (await top.boundingBox())!;
  // inside the reserved corner (320 x 180 of the 1600 x 900 board)
  expect(tb.x - fb.x).toBeLessThan(fb.width * 0.02);
  expect(tb.width).toBeLessThanOrEqual(fb.width * 0.2);
  expect(tb.y + tb.height - fb.y).toBeLessThanOrEqual(fb.height * 0.2 + 2);
  await frame(page).screenshot({ path: "e2e/captures/lecon-pont-pile.png" });

  // unroll, open, close
  await top.click();
  await expect(frame(page)).toHaveAttribute("data-stack", "unrolled");
  await expect(page.locator("[data-thumb]")).toHaveCount(1);
  await page.waitForTimeout(400); // end of the unrolling
  await page.screenshot({ path: "e2e/captures/lecon-pont-pile-depliee.png" });
  await page.locator('[data-thumb="0"]').click();
  await expect(frame(page)).toHaveAttribute("data-stack", "opened");
  await expect(page.locator(".board-opened")).toBeVisible();
  await page.waitForTimeout(400);
  await page.screenshot({ path: "e2e/captures/lecon-pont-rouvert.png" });
  await page.getByRole("button", { name: "Rétracter le tableau" }).click();
  await expect(page.locator(".board-opened")).toHaveCount(0);
  await expect(frame(page)).toHaveAttribute("data-stack", "rolled");

  // hide the thumbnails, show them again
  await page.getByRole("button", { name: "Masquer les miniatures" }).click();
  await expect(top).toHaveCount(0);
  await page.getByRole("button", { name: "Afficher les miniatures" }).click();
  await expect(page.locator(".stack-top")).toBeVisible();

  // back on the first board: no stack
  await page.locator(".progress-step").first().click();
  await expect(frame(page)).toHaveAttribute("data-board", "0");
  await expect(page.locator(".stack")).toHaveCount(0);
});

test("dark theme, second board", async ({ page }) => {
  await page.emulateMedia({ colorScheme: "dark" });
  await page.goto("/lecon/pont?vitesse=10");
  await expect(frame(page)).toBeVisible({ timeout: 60_000 });
  await expect(page.locator(".lesson-frame[data-started]")).toBeVisible({ timeout: 60_000 }); // starts by itself
  await page.locator('[data-action="play"]').click();
  await seekToSecondBoard(page);
  await expect(page.locator(".stack-top")).toBeVisible({ timeout: 5_000 });
  await page.locator(".stack-top").click();
  await page.screenshot({ path: "e2e/captures/lecon-pont-sombre.png" });
});
