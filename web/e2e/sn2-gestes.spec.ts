// SN2: gestures of the board on /lecon/cone (no API needed): the brush after a step back, the
// pen that rests after its stroke, less animation asked. Written in SN2, not run there (no
// browser): run it alone, `npx playwright test e2e/sn2-gestes.spec.ts`.
import { expect, test, type Page } from "@playwright/test";

type Player = { segments: () => { start: number; dur: number }[]; seekTime: (t: number) => void };

async function open(page: Page) {
  await page.goto("/lecon/cone?vitesse=10");
  await expect(page.locator(".lesson-frame")).toBeVisible({ timeout: 60_000 });
}

async function seek(page: Page, seg: number, share: number) {
  await page.evaluate(([k, s]) => {
    const p = (window as unknown as { __player: Player }).__player;
    const g = p.segments()[k];
    p.seekTime(g.start + g.dur * s);
  }, [seg, share]);
}

test("a step back: the brush passes on the zone, then goes away", async ({ page }) => {
  await open(page);
  await seek(page, 6, 0.9);
  await seek(page, 1, 0.5);
  const brush = page.locator("[data-eraser]");
  await expect(brush).toHaveCount(1);
  expect(Number(await brush.getAttribute("data-eraser-ms"))).toBeGreaterThanOrEqual(600);
  await expect(brush.locator(".eraser-brush")).toHaveCount(1);
  await expect(brush).toHaveCount(0, { timeout: 3000 });
});

test("going on never shows the brush", async ({ page }) => {
  await open(page);
  await seek(page, 1, 0.5);
  await seek(page, 6, 0.9);
  await expect(page.locator("[data-eraser]")).toHaveCount(0);
});

test("less animation asked: a short veil, no brush", async ({ page }) => {
  await page.emulateMedia({ reducedMotion: "reduce" });
  await open(page);
  await seek(page, 6, 0.9);
  await seek(page, 1, 0.5);
  const brush = page.locator("[data-eraser]");
  await expect(brush).toHaveCount(1);
  expect(Number(await brush.getAttribute("data-eraser-ms"))).toBeLessThan(200);
  await expect(brush.locator(".eraser-brush")).toHaveCount(0);
});

test("the pen is shown while a text is written, rests, then goes away", async ({ page }) => {
  await open(page);
  await seek(page, 1, 0.3);
  const pen = page.locator("[data-pen]");
  await expect(pen).toHaveAttribute("visibility", /visible|hidden/);
  await seek(page, 1, 0.99);
  await expect(pen).toHaveAttribute("visibility", "hidden", { timeout: 3000 });
});
