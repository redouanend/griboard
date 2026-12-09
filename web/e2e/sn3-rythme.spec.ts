// SN3: rhythm and listening on /lecon/cone (no API needed): an older lesson plays as before (no
// annotation arrow, no « Je t'écoute… » without a voice heard), and a hidden tab does not stop
// it. Written in SN3, not run there (no browser): run it alone,
// `npx playwright test e2e/sn3-rythme.spec.ts`. The microphone itself (cut while the tab is
// hidden, opened again after) needs a real microphone: see ACTIONS_REDOUANE, « Après SN3 ».
import { expect, test, type Page } from "@playwright/test";

type Player = { segments: () => { start: number; dur: number }[]; seekTime: (t: number) => void };

async function open(page: Page) {
  await page.goto("/lecon/cone?vitesse=10");
  await expect(page.locator(".lesson-frame")).toBeVisible({ timeout: 60_000 });
}

test("an older lesson: no annotation arrow, no listening chip without a voice", async ({ page }) => {
  await open(page);
  await page.evaluate(() => {
    const p = (window as unknown as { __player: Player }).__player;
    const g = p.segments()[6];
    p.seekTime(g.start + g.dur * 0.9);
  });
  await expect(page.locator("[data-annotation-arrow]")).toHaveCount(0);
  await expect(page.getByTestId("ear-chip")).toHaveCount(0);
});

test("a hidden tab: the lesson goes on, and is still there when the tab is back", async ({ page }) => {
  await open(page);
  const frame = page.locator(".lesson-frame");
  const hide = (hidden: boolean) =>
    page.evaluate((h) => {
      Object.defineProperty(document, "visibilityState", { configurable: true, get: () => (h ? "hidden" : "visible") });
      document.dispatchEvent(new Event("visibilitychange"));
    }, hidden);
  await hide(true);
  const before = Number(await frame.getAttribute("data-time"));
  await page.waitForTimeout(1500);
  await hide(false);
  await expect.poll(async () => Number(await frame.getAttribute("data-time"))).toBeGreaterThanOrEqual(before);
  await expect(page.getByTestId("ear-chip")).toHaveCount(0);
});
