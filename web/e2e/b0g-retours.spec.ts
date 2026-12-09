import { expect, test } from "@playwright/test";

import { signIn } from "./compte";
import { begin, fakeFil, reservoir, type Raw } from "./fil-fake";
import { openMore } from "./more";

// B0g (test of 10/12, point 6): the menu « ⋯ » open goes over the pins of the right margin
// (« Ton énoncé », « Ta question », new words). Simulated lesson (fil-fake.ts), nothing paid.

test.use({ viewport: { width: 1280, height: 720 } });

test("B0g: the menu « ⋯ » is over the pins of the margin", async ({ page }) => {
  await signIn(page);
  const raw = await reservoir(page);
  const word = { term: "Débit", definition: "volume d'eau qui entre par seconde" };
  const steps = raw.steps.map((s, i) => (i === 0 ? { ...s, word } : s));
  await fakeFil(page, { raw: { ...raw, steps } as Raw });
  await page.goto("/lecon/nouvelle?enonce=x&vitesse=10");
  await expect(page.locator(".lesson-frame")).toBeVisible({ timeout: 60_000 });
  await begin(page);
  await expect(page.locator('[data-pin="word"]')).toBeVisible({ timeout: 120_000 });
  await openMore(page);
  const pins = (await page.locator(".pins").boundingBox())!;
  const items = page.locator("#lesson-more .more-item:visible");
  let over = 0;
  for (let i = 0; i < (await items.count()); i++) {
    const box = (await items.nth(i).boundingBox())!;
    const x = box.x + box.width / 2;
    const y = box.y + box.height / 2;
    if (x < pins.x || x > pins.x + pins.width || y < pins.y || y > pins.y + pins.height) continue;
    over++;
    const inMenu = await page.evaluate(([px, py]) => !!document.elementFromPoint(px, py)?.closest("#lesson-more"), [x, y]);
    expect(inMenu, `item ${i} of the menu under a pin`).toBe(true);
  }
  expect(over).toBeGreaterThan(0); // the test does look where the menu and the pins meet
  await page.screenshot({ path: "e2e/captures/b0g-menu-epingles.png" });
});
