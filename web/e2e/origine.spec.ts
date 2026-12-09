// S08o: a figure whose drawings go out at the left or the top has its local origin moved by
// the API (`shift`, layout `origin`): its drawings and their felt-pen marks are drawn inside its
// frame. The lesson is e2e/fixtures/origine/01-repere-decale.json (axes at x = 20: the ticks and
// the y name go out of the figure), served as /lecon/recette-01 when the API reads that folder:
//   $env:RECETTE_DIR = "$PWD\e2e\fixtures\origine"; npx playwright test e2e/origine.spec.ts
// (no API already running on port 8000: the one started by Playwright gets the variable).
import { expect, test } from "@playwright/test";

const frame = (page: import("@playwright/test").Page) => page.locator(".lesson-frame");

type Fig = { box: number[]; origin?: number[]; final?: number[]; scale?: number };

test("drawings of a figure with a moved origin stay inside its frame", async ({ page, request }) => {
  test.setTimeout(180_000);
  const res = await request.get("/api/scenario/recette/01");
  const scenario = res.ok() ? await res.json() : null;
  test.skip(!scenario?.header?.title?.includes("S08o"), "RECETTE_DIR must be e2e/fixtures/origine");
  const prepared = await (await request.post("/api/scenario/preparer", { data: scenario })).json();
  const f = prepared.layout.els.f as Fig;
  expect(f.origin?.[0]).toBeGreaterThan(f.box[0]); // the API moved the origin
  await page.setViewportSize({ width: 1600, height: 1000 });
  await page.goto("/lecon/recette-01?vitesse=10");
  await expect(frame(page)).toHaveAttribute("data-layout", "cahier", { timeout: 60_000 });
  await expect(page.locator(".lesson-frame[data-started]")).toBeVisible({ timeout: 60_000 }); // starts by itself
  await expect(frame(page)).toHaveAttribute("data-status", "ended", { timeout: 120_000 });
  await page.waitForTimeout(1500);
  // board coordinates from the screen: the paper rect is drawn at (0, 0), 1600 wide
  const paper = (await page.locator('svg rect[width="1600"]').first().boundingBox())!;
  const k = paper.width / 1600;
  const [fx, fy] = f.final ?? f.box;
  const s = f.scale ?? 1;
  const [fw, fh] = [f.box[2] * s, f.box[3] * s];
  for (const id of ["ax", "dem"]) {
    const r = (await page.locator(`[data-el="${id}"]`).first().boundingBox())!;
    const [x, y] = [(r.x - paper.x) / k, (r.y - paper.y) / k];
    const [w, h] = [r.width / k, r.height / k];
    expect(x, `${id} left`).toBeGreaterThanOrEqual(fx - 3);
    expect(y, `${id} top`).toBeGreaterThanOrEqual(fy - 3);
    expect(x + w, `${id} right`).toBeLessThanOrEqual(fx + fw + 3);
    expect(y + h, `${id} bottom`).toBeLessThanOrEqual(fy + fh + 3);
  }
  // the circle around the curve is drawn around it (same origin as the drawing)
  const curve = (await page.locator('[data-el="dem"]').first().boundingBox())!;
  const m = (await page.locator('[data-mark-of="dem"]').first().boundingBox())!;
  expect(Math.abs(m.x + m.width / 2 - (curve.x + curve.width / 2))).toBeLessThan(30);
  expect(Math.abs(m.y + m.height / 2 - (curve.y + curve.height / 2))).toBeLessThan(30);
  await frame(page).screenshot({ path: "e2e/captures/origine/repere-decale.png" });
});
