// SG2: the guided tour by Gribou. At the end of the first board, Gribou offers it (« Vas-y » /
// « Pas la peine, t'inquiète »); « Vas-y »: it walks from one element to the next (found by
// `data-visite`), with « Suivant » and « Arrêter ». The second board: no offer; the menu « ⋯ »
// starts it again. Simulated lesson (fil-fake.ts); the phrases come from the API in simulated
// mode (fake voice): nothing paid.
import { expect, test, type Page } from "@playwright/test";

import { begin, fakeFil, reservoir, type Raw } from "./fil-fake";

const frame = (page: Page) => page.locator(".lesson-frame");

test.use({ viewport: { width: 1280, height: 720 } });

async function finished(page: Page, settle = 0): Promise<void> {
  await page.goto("/lecon/nouvelle?enonce=x&vitesse=10");
  await expect(frame(page)).toBeVisible({ timeout: 60_000 });
  await begin(page);
  if (settle) await page.waitForTimeout(settle);
  await page.locator('[data-action="end-lesson"]').click();
  // A3: « Terminer » asks first (a short lesson may also end by itself meanwhile)
  const confirm = page.locator('[data-action="end-lesson-confirm"]');
  await expect(confirm.or(page.getByTestId("end-card")).first()).toBeVisible({ timeout: 30_000 });
  if (await confirm.isVisible()) await confirm.click({ timeout: 5_000 }).catch(() => undefined);
  await expect(page.getByTestId("end-card")).toBeVisible({ timeout: 30_000 });
}

test("the first board offers the tour; « Vas-y », three steps, « Arrêter »; the second board does not", async ({ page }) => {
  await fakeFil(page, { raw: await reservoir(page) });
  await finished(page);
  const offer = page.getByTestId("visite-offer");
  await expect(offer).toBeVisible({ timeout: 15_000 });
  await expect(offer).toContainText("premier tableau");
  await offer.locator('[data-action="visite-yes"]').click();
  await expect(page.getByTestId("end-card")).toHaveCount(0); // the board is shown

  const tour = page.getByTestId("visite");
  const bubble = page.getByTestId("visite-bubble");
  const seen: string[] = [];
  for (let n = 0; n < 3; n++) {
    await expect(bubble).toBeVisible({ timeout: 15_000 });
    // Gribou stands by the element it shows, the element is found by its attribute. R21: the
    // step and its element read together (the tour goes on by itself once its phrase is said:
    // read apart, the step could be over, its element closed, when the element is looked at)
    let id = "";
    await expect.poll(async () => {
      id = await page.evaluate(() => {
        const at = document.querySelector('[data-testid="visite"]')?.getAttribute("data-etape") ?? "";
        const shown = [...document.querySelectorAll<HTMLElement>(`[data-visite="${CSS.escape(at)}"]`)].some((el) => {
          const r = el.getBoundingClientRect();
          return r.width > 0 && r.height > 0 && getComputedStyle(el).visibility !== "hidden";
        });
        return at && shown ? at : "";
      });
      return id;
    }, { timeout: 5_000 }).not.toBe("");
    await expect(page.getByTestId("visite-gribou")).toHaveAttribute("data-placed", "1");
    if (!seen.includes(id)) seen.push(id);
    if (n < 2) {
      await bubble.locator('[data-action="visite-next"]').click();
      await expect(tour).not.toHaveAttribute("data-etape", id, { timeout: 10_000 });
    }
  }
  expect(seen.length).toBe(3);
  expect(seen[0]).toBe("question");
  await bubble.locator('[data-action="visite-stop"]').click();
  await expect(tour).toHaveCount(0);
  await expect(page.locator('[data-testid="more-menu"]')).toBeHidden(); // nothing left open

  // the second board: no offer
  await finished(page);
  await page.waitForTimeout(1500);
  await expect(page.getByTestId("visite-offer")).toHaveCount(0);
  // the menu « ⋯ » starts it again; Escape stops it
  await page.getByTestId("end-card").locator('[data-action="end-close"]').click();
  await page.locator('[data-action="more"]').click();
  await page.locator('[data-action="visite"]').click();
  await expect(page.getByTestId("visite-bubble")).toBeVisible({ timeout: 15_000 });
  await page.keyboard.press("Escape");
  await expect(tour).toHaveCount(0);
});

test("« Pas la peine, t'inquiète »: the offer goes, the end card stays", async ({ page }) => {
  await fakeFil(page, { raw: await reservoir(page) });
  await finished(page);
  const offer = page.getByTestId("visite-offer");
  await expect(offer).toBeVisible({ timeout: 15_000 });
  await offer.locator('[data-action="visite-no"]').click();
  await expect(offer).toHaveCount(0);
  await expect(page.getByTestId("end-card")).toBeVisible();
  await expect(page.getByTestId("visite")).toHaveCount(0);
});

/** The lesson of two steps: all written when « Terminer » is clicked (more steps arriving after
 * the end would play them again, S13zc). */
async function short(page: Page): Promise<Raw> {
  const raw = await reservoir(page);
  const steps = raw.steps.slice(0, 2);
  const ids = new Set(steps.map((s) => s.id));
  return { ...raw, header: { ...raw.header, plan: raw.header.plan.filter((s) => ids.has(s.id)) }, steps };
}

test("after the steps of a finished lesson, the tour goes on on the home page", async ({ page }) => {
  await fakeFil(page, { raw: await short(page) });
  await finished(page, 6000); // every step arrived before « Terminer »
  await expect(page.locator('[data-action="end-lesson"]')).toHaveCount(0);
  await page.getByTestId("visite-offer").locator('[data-action="visite-yes"]').click();
  const tour = page.getByTestId("visite");
  const bubble = page.getByTestId("visite-bubble");
  const shots = !!process.env.SG2_CAPTURES;
  for (let n = 0; n < 12 && !/:\d+\/$/.test(page.url()); n++) {
    await expect(bubble.or(page.locator(".home-page")).first()).toBeVisible({ timeout: 15_000 });
    if (/:\d+\/$/.test(page.url())) break;
    const id = (await tour.getAttribute("data-etape").catch(() => null)) ?? "";
    if (shots && id === "menu") await page.screenshot({ path: "../docs/retours/SG2/lecon-menu.png" });
    if (shots && id === "question") await page.screenshot({ path: "../docs/retours/SG2/lecon-question.png" });
    await bubble.locator('[data-action="visite-next"]').click({ timeout: 5_000 }).catch(() => undefined);
    await page.waitForTimeout(400);
  }
  await expect(page).toHaveURL(/:\d+\/$/, { timeout: 15_000 });
  await expect(bubble).toBeVisible({ timeout: 15_000 });
  expect(["modes", "fichier", "lien", "tableaux", "major"]).toContain(await tour.getAttribute("data-etape"));
  if ((await tour.getAttribute("data-etape")) === "modes") {
    // B0g (test of 10/12): the frame around the three bubbles themselves, not the title's line
    const ring = (await page.locator(".visite-ring").boundingBox())!;
    const modes = (await page.locator('[data-visite="modes"]').boundingBox())!;
    expect(Math.abs(ring.y + 6 - modes.y)).toBeLessThan(3);
    expect(Math.abs(ring.height - 12 - modes.height)).toBeLessThan(3);
  }
  await expect(page.getByTestId("visite-gribou")).toHaveAttribute("data-placed", "1");
  if (shots) await page.screenshot({ path: "../docs/retours/SG2/accueil-modes.png" });
  await bubble.locator('[data-action="visite-stop"]').click();
  await expect(tour).toHaveCount(0);
});
