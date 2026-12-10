// G2: the start screen. Gribou big in the middle of the board, drawing, and the bar of the
// real stages of the server: each notch ticked only once its stage is over, in order; as soon
// as the programme is written, Gribou fades away. Simulated start (fil-fake.ts), nothing paid.
// G2_CAPTURES=1 also saves docs/retours/G2/*.png.
import { expect, test, type Page } from "@playwright/test";

import { fakeFil, reservoir } from "./fil-fake";

test.use({ viewport: { width: 1280, height: 720 } });

const start = (page: Page) => page.getByTestId("gribou-start");
const notch = (page: Page, key: string) => start(page).locator(`[data-notch="${key}"]`);

async function capture(page: Page, name: string) {
  if (process.env.G2_CAPTURES) await page.screenshot({ path: `../docs/retours/G2/${name}.png` });
}

/** Records the notches in the order they are ticked, and when the start screen fades. */
async function watch(page: Page) {
  await page.addInitScript(() => {
    const w = window as unknown as { __ticked: string[]; __goneAtStep: string | null };
    w.__ticked = [];
    w.__goneAtStep = null;
    new MutationObserver(() => {
      for (const li of document.querySelectorAll<HTMLElement>(".gribou-start-bar li[data-done]")) {
        const key = li.dataset.notch!;
        if (!w.__ticked.includes(key)) w.__ticked.push(key);
      }
      if (w.__goneAtStep === null && document.querySelector('.gribou-start[data-gone="1"]')) {
        w.__goneAtStep = document.querySelector(".lesson-frame")?.getAttribute("data-step") ?? "";
      }
    }).observe(document, { subtree: true, childList: true, attributes: true, attributeFilter: ["data-done", "data-gone"] });
  });
}

test("G2: a document read, then the plan: the notches ticked in order, Gribou gone when the programme is written", async ({ page }) => {
  const raw = await reservoir(page);
  await watch(page);
  await fakeFil(page, { raw, reading: 4_000, progress: [3, 4], planAfterRead: 3_000 });
  await page.goto("/lecon/nouvelle?lecture=abc123&mode=exercise&arrets=guide&vitesse=1");
  await expect(start(page)).toBeVisible({ timeout: 30_000 });
  // big, in the middle of the board, drawing (an SVG drawing, not a spinner)
  const figure = start(page).locator(".gribou-start-figure");
  const box = (await figure.boundingBox())!;
  expect(box.width).toBeGreaterThan(110);
  expect(Math.abs(box.x + box.width / 2 - 640)).toBeLessThan(80);
  expect(await figure.locator(".arm-pen").evaluate((el) => getComputedStyle(el).animationName)).toBe("g2-scribble");
  await expect(start(page).locator("[data-notch]")).toHaveCount(4);
  await expect(notch(page, "lecture")).toContainText("Je lis ton document (pages 3 et 4)");
  await expect(notch(page, "lecture")).toHaveAttribute("data-current", "1");
  await expect(start(page)).not.toContainText("%");
  await expect(page.locator(".lesson .gribou")).toBeHidden(); // one Gribou at a time
  await capture(page, "1-depart-lecture");
  // read: the first notch only; the plan still being written
  await expect(notch(page, "lecture")).toHaveAttribute("data-done", "1", { timeout: 15_000 });
  await expect(notch(page, "plan")).not.toHaveAttribute("data-done", "1");
  await expect(notch(page, "plan")).toHaveAttribute("data-current", "1");
  await capture(page, "2-depart-plan");
  // the plan comes: the programme is written, Gribou fades away
  await expect(start(page)).toHaveCount(0, { timeout: 30_000 });
  const seen = await page.evaluate(() => {
    const w = window as unknown as { __ticked: string[]; __goneAtStep: string };
    return { __ticked: w.__ticked, __goneAtStep: w.__goneAtStep };
  });
  expect(seen.__ticked).toEqual(["lecture", "plan", "tableau", "voix"]);
  expect(seen.__goneAtStep).toBe("programme");
  await expect(page.locator(".lesson-frame")).toHaveAttribute("data-step", /programme|s1/);
});

test("G2: no document, reduced motion: three notches, a still Gribou, gone with the programme", async ({ page }) => {
  await page.emulateMedia({ reducedMotion: "reduce" });
  const raw = await reservoir(page);
  await watch(page);
  await fakeFil(page, { raw, planDelay: 2_500 });
  await page.goto("/lecon/nouvelle?enonce=" + encodeURIComponent("Un réservoir conique se remplit…") + "&vitesse=1");
  await expect(start(page)).toBeVisible({ timeout: 30_000 });
  await expect(start(page).locator("[data-notch]")).toHaveCount(3);
  await expect(notch(page, "plan")).toHaveAttribute("data-current", "1");
  expect(await start(page).locator(".arm-pen").evaluate((el) => getComputedStyle(el).animationName)).toBe("none");
  await expect(start(page)).toHaveCount(0, { timeout: 30_000 });
  const seen = await page.evaluate(() => (window as unknown as { __ticked: string[] }).__ticked);
  expect(seen).toEqual(["plan", "tableau", "voix"]);
});
