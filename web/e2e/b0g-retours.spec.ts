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

const frame = (page: import("@playwright/test").Page) => page.locator(".lesson-frame");

// B0g (point 9): a board opened again from « Mes tableaux »: « Reprendre » (the default) or
// « Revoir depuis le début »; a finished board offers both too (before: it started again)
test("B0g: a finished board opened again: « Reprendre » shows it whole, or « Revoir depuis le début »", async ({ page }) => {
  await signIn(page);
  const raw = await reservoir(page);
  await fakeFil(page, { raw, state: raw.steps.length });
  await page.goto("/lecon/nouvelle?enonce=x&vitesse=10");
  await expect(frame(page)).toBeVisible({ timeout: 60_000 });
  await expect(page).toHaveURL(/session=t1/);
  await begin(page);
  await expect(frame(page)).toHaveAttribute("data-step", "s2", { timeout: 60_000 });
  await page.reload();
  const card = page.locator(".resume-card");
  await expect(card).toHaveAttribute("data-ended", "0", { timeout: 60_000 });
  await expect(card.locator('[data-action="restart-lesson"]')).toBeVisible();
  await expect(card.locator('[data-action="resume-lesson"]')).toBeFocused(); // the default
  await card.locator('[data-action="finish-lesson"]').click(); // the board is finished
  await expect(page.getByTestId("end-card")).toBeVisible({ timeout: 60_000 });
  await page.reload();
  await expect(card).toHaveAttribute("data-ended", "1", { timeout: 60_000 });
  await expect(card).toContainText("Tableau terminé");
  await card.locator('[data-action="resume-lesson"]').click();
  await expect(page.getByTestId("end-card")).toBeVisible({ timeout: 60_000 });
  const last = Number(await frame(page).getAttribute("data-seg"));
  await page.reload();
  await expect(card).toHaveAttribute("data-ended", "1", { timeout: 60_000 });
  await card.locator('[data-action="restart-lesson"]').click();
  await expect(card).toBeHidden();
  expect(Number(await frame(page).getAttribute("data-seg"))).toBeLessThan(last);
  await expect(frame(page)).toHaveAttribute("data-started", "1");
});

// B0g (point 19): the account lives on /compte only, no more in the lesson settings
test("B0g: no « Compte » section in the lesson settings", async ({ page }) => {
  await signIn(page);
  const raw = await reservoir(page);
  await fakeFil(page, { raw });
  await page.goto("/lecon/nouvelle?enonce=x&vitesse=10");
  await expect(frame(page)).toBeVisible({ timeout: 60_000 });
  await begin(page);
  await openMore(page);
  await page.locator('#lesson-more [aria-label="Réglages"]').click();
  await expect(page.locator("aside.settings")).toBeVisible();
  await expect(page.locator('aside.settings [data-testid="account-section"]')).toHaveCount(0);
  await expect(page.locator('aside.settings [data-action="account-export"]')).toHaveCount(0);
});

// B0g (point 20): step by step, a big arrow « Suivant » bottom right of the board, with → too
test("B0g: step by step, the arrow « Suivant » is bottom right, and → goes on", async ({ page }) => {
  await page.addInitScript(() => window.localStorage.setItem("griboard.reglages", JSON.stringify({ stepMode: true, v: 2 })));
  await signIn(page);
  const raw = await reservoir(page);
  await fakeFil(page, { raw });
  await page.goto("/lecon/nouvelle?enonce=x&vitesse=10");
  await expect(frame(page)).toBeVisible({ timeout: 60_000 });
  await begin(page);
  const next = page.locator('[data-action="step-next"]');
  await expect(next).toBeVisible({ timeout: 60_000 });
  const box = (await next.boundingBox())!;
  const view = page.viewportSize()!;
  expect(box.x + box.width).toBeGreaterThan(view.width * 0.8);
  expect(box.y + box.height).toBeGreaterThan(view.height * 0.7);
  const sub = page.locator(".subtitle").first();
  if ((await sub.count()) && (await sub.isVisible())) {
    const subtitle = (await sub.boundingBox())!;
    const apart = box.x >= subtitle.x + subtitle.width || box.y + box.height <= subtitle.y || box.y >= subtitle.y + subtitle.height;
    expect(apart, "the arrow is never on the subtitle").toBe(true);
  }
  await page.screenshot({ path: "e2e/captures/b0g-suivant.png" });
  const time = Number(await frame(page).getAttribute("data-time"));
  await page.keyboard.press("ArrowRight");
  await expect.poll(async () => Number(await frame(page).getAttribute("data-time")), { timeout: 30_000 }).toBeGreaterThan(time);
  await expect(next).toBeVisible({ timeout: 60_000 }); // the next beat waits again
});
