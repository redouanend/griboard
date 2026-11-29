// /dev/moteurs (S05c): every engine with several data sets, no box issue in the browser, in
// both themes. Captures (ignored by git): e2e/captures/moteurs-*.png.
import { expect, test } from "@playwright/test";

// cases kept as captures: variation table, weighted tree, timeline, icon array
const SHOTS: Record<string, string> = { s1: "variation", s6: "arbre", s14: "frise", s19: "icon-array" };

for (const theme of ["clair", "sombre"]) {
  test(`moteurs · ${theme}`, async ({ page }) => {
    await page.goto(`/dev/moteurs?theme=${theme}`);
    const count = page.locator("[data-cases]");
    await expect(count).toBeVisible({ timeout: 90_000 });
    const n = Number(await count.getAttribute("data-cases"));
    expect(n).toBeGreaterThanOrEqual(19);
    // every board was checked (data-issues >= 0) and none has an issue
    await expect(page.locator('figure[data-case][data-issues="-1"]')).toHaveCount(0, { timeout: 90_000 });
    const bad = await page.locator('figure[data-case]:not([data-issues="0"]) figcaption').allInnerTexts();
    expect(bad, bad.join("\n")).toEqual([]);
    for (const [id, name] of Object.entries(SHOTS)) {
      await page.locator(`figure[data-case="${id}"] svg.board`).screenshot({ path: `e2e/captures/moteurs-${name}-${theme}.png` });
    }
  });
}
