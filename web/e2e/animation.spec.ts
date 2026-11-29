// Animated variables (S05): each example is paused at several instants of a motion; the
// scene has moved, the live value shown has changed, and the browser check (run again at
// each instant) reports nothing. Captures (ignored by git): e2e/captures/anim-*.png.
import { expect, test, type Page } from "@playwright/test";

interface Motion {
  var: string;
  t0: number;
  t1: number;
}

type Hook = {
  seekTime: (t: number) => void;
  motions: () => Motion[];
  play: () => void;
};

async function open(page: Page, example: string) {
  await page.goto(`/dev/lecteur?exemple=${example}&vitesse=1`);
  await expect(page.locator(".player")).toBeVisible({ timeout: 60_000 });
  await page.waitForFunction(() => {
    const p = (window as unknown as { __player?: Hook }).__player;
    return !!p && p.motions().length > 0;
  });
}

async function seek(page: Page, t: number) {
  await page.evaluate((time) => (window as unknown as { __player: Hook }).__player.seekTime(time), t);
  await expect(page.locator(".player")).toHaveAttribute("data-time", t.toFixed(3));
  await page.waitForTimeout(150); // fonts, MathJax and the check settle
}

const SCENES = [
  { example: "cone", motion: 0, live: "h_val", what: "eau" },
  { example: "pont", motion: 0, live: "lbl_r1", what: "camion" },
  { example: "gradient", motion: 0, live: "slope", what: "bille" },
  { example: "pont", motion: 2, live: "lbl_m", what: "diagramme" },
];

for (const scene of SCENES) {
  test(`${scene.example}: the ${scene.what} moves, its value changes, no issue`, async ({ page }) => {
    await open(page, scene.example);
    const motions = await page.evaluate(() => (window as unknown as { __player: Hook }).__player.motions());
    const m = motions[scene.motion];
    const end = Number.isFinite(m.t1) ? m.t1 : m.t0 + 5;
    const board = page.locator(".player svg.board");
    const values: string[] = [];
    for (const [k, f] of [0.15, 0.5, 0.95].entries()) {
      await seek(page, m.t0 + (end - m.t0) * f);
      values.push((await page.locator(`[data-el="${scene.live}"]`).textContent()) ?? "");
      await board.screenshot({ path: `e2e/captures/anim-${scene.example}-m${scene.motion}-${k + 1}.png` });
    }
    console.log(`  ${scene.example} (${m.var}, ${m.t0.toFixed(2)}–${end.toFixed(2)} s):`, values.join(" | "));
    expect(new Set(values).size).toBe(3);
    const flagged = await page.locator('.issues li[data-issue="overflow"], .issues li[data-issue="overlap"]').allInnerTexts();
    expect(flagged).toEqual([]);
  });
}

// Frames per second during the first motion of each example, at 1x, then with the CPU slowed
// down 4 times (a mid-range phone). Numbers logged; only the plain run is asserted.
for (const example of ["cone", "pont", "gradient"]) {
  test(`${example}: frames per second at 1x (plain, then CPU x4)`, async ({ page }) => {
    await open(page, example);
    await page.getByLabel("Mode développeur").uncheck(); // off by default since S05b
    const motions = await page.evaluate(() => (window as unknown as { __player: Hook }).__player.motions());
    const out: string[] = [];
    for (const rate of [1, 4]) {
      const cdp = await page.context().newCDPSession(page);
      await cdp.send("Emulation.setCPUThrottlingRate", { rate });
      await seek(page, motions[0].t0);
      await page.evaluate(() => (window as unknown as { __player: Hook }).__player.play());
      await page.waitForTimeout(2500);
      const fps = Number(await page.locator(".perf").getAttribute("data-fps"));
      out.push(`CPU x${rate}: ${await page.locator(".perf").innerText()}`);
      if (rate === 1) expect(fps).toBeGreaterThan(40);
      await cdp.send("Emulation.setCPUThrottlingRate", { rate: 1 });
    }
    console.log(`  ${example}: ${out.join(" / ")}`);
  });
}
