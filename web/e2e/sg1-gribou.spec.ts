// SG1: Gribou animated (G2: small at rest in its corner, big for a peek, medium while waiting). it peeks from an edge between two
// sentences, walks to an element the tutor points at, jumps for joy on a right answer, takes a
// pose while the next step is prepared. Never on the text, the subtitle, the bar nor the pills.
// Simulated lesson (fil-fake.ts), nothing paid. SG1_CAPTURES=1 also saves docs/retours/SG1/*.png.
import { expect, test, type Locator, type Page } from "@playwright/test";

import { begin, fakeFil, release, reservoir, type Fake } from "./fil-fake";

const frame = (page: Page) => page.locator(".lesson-frame");
const gribou = (page: Page) => page.getByTestId("gribou");
const OWN = ["peek", "walk", "circle"];

test.use({ viewport: { width: 1280, height: 720 } });

async function lesson(page: Page, speed: number, fake: Partial<Fake> = {}) {
  const raw = await reservoir(page);
  await fakeFil(page, { raw, verdicts: [{ verdict: "juste", by: "code", missing: "", relance: "" }], ...fake });
  await page.goto("/lecon/nouvelle?enonce=" + encodeURIComponent("Un réservoir conique se remplit…") + `&vitesse=${speed}`);
  await expect(frame(page)).toBeVisible({ timeout: 60_000 });
  await begin(page);
  // every act of its own, as it comes
  await gribou(page).evaluate((el) => {
    const w = window as unknown as { __acts: string[] };
    w.__acts = [];
    new MutationObserver(() => {
      const act = el.getAttribute("data-act");
      if (act && w.__acts[w.__acts.length - 1] !== act) w.__acts.push(act);
    }).observe(el, { attributes: true, attributeFilter: ["data-act"] });
  });
}

const acts = (page: Page) => page.evaluate(() => (window as unknown as { __acts: string[] }).__acts);

/** The part of Gribou on screen covers no control, no subtitle and (`ink`) nothing written. */
async function clear(page: Page, g: Locator, ink: boolean): Promise<string[]> {
  const box = (await g.boundingBox())!;
  return page.evaluate(([box, ink]) => {
    const seen = { l: Math.max(0, box.x), t: Math.max(0, box.y), r: Math.min(innerWidth, box.x + box.width), b: Math.min(innerHeight, box.y + box.height) };
    const sels = [".chrome-pill", ".subtitle .pill", ".answer-bar", /* G2: the pills of the subtitles (their rows span the width) */ ...(ink ? ["[data-el] text", "[data-el] svg"] : [])];
    return sels.filter((sel) => [...document.querySelectorAll(sel)].some((e) => {
      const r = e.getBoundingClientRect();
      return r.width > 0 && r.height > 0 && seen.l < r.right && r.left < seen.r && seen.t < r.bottom && r.top < seen.b;
    }));
  }, [box, ink] as const);
}

async function capture(page: Page, name: string) {
  if (process.env.SG1_CAPTURES) await page.screenshot({ path: `../docs/retours/SG1/${name}.png` });
  if (process.env.G2_CAPTURES) await page.screenshot({ path: `../docs/retours/G2/taille-${name}.png` });
}

/** G2: at rest, small in its corner (bottom left), on nothing. */
async function small(page: Page) {
  await expect(gribou(page)).toHaveAttribute("data-out", "1", { timeout: 15_000 });
  await expect(gribou(page)).toHaveAttribute("data-size", "petit");
  await expect(gribou(page)).toBeVisible();
  await page.waitForTimeout(400); // its scale settles
  const box = (await gribou(page).boundingBox())!;
  expect(box.width).toBeLessThan(52);
  expect(box.x).toBeLessThan(40);
  expect(box.y + box.height).toBeGreaterThan(720 - 40);
}

test("SG1/G2: small at rest; a big peek from an edge, a walk to the element shown, a jump for joy", async ({ page }) => {
  test.setTimeout(240_000);
  await lesson(page, 3);
  await small(page); // G2: small in its corner (SG1: hidden)
  await capture(page, "0-petit-au-repos");
  // 1. the peek: its head past an edge, the rest out of the screen, on nothing
  const peek = page.locator('.gribou[data-act="peek"]');
  await expect(peek).toBeVisible({ timeout: 90_000 });
  expect((await frame(page).getAttribute("data-status"))).toBe("playing");
  await page.waitForTimeout(800); // leant in
  const box = (await peek.boundingBox())!;
  // G2: big, rising from the bottom edge (else a side edge): only its head and eyes show
  await expect(peek).toHaveAttribute("data-size", "gros");
  expect(box.width).toBeGreaterThan(120);
  const out = Math.max(0 - box.x, box.x + box.width - 1280, box.y + box.height - 720);
  expect(out).toBeGreaterThan(box.width * 0.15); // a part of it stays out
  expect(out).toBeLessThan(box.width * 0.5); // its head and eyes show
  expect(await clear(page, peek, true)).toEqual([]);
  await capture(page, "1-coup-d-oeil");
  await small(page); // then it leaves: back small in its corner
  // 2. the tutor points at the curve: Gribou walks to beside it, points, walks away
  const point = page.locator('.gribou[data-pose="point"]');
  await expect(point).toBeVisible({ timeout: 120_000 });
  expect(await acts(page)).toContain("walk");
  expect(await clear(page, point, true)).toEqual([]);
  await capture(page, "2-marche-et-montre");
  await expect(gribou(page)).toHaveAttribute("data-out", "1", { timeout: 8_000 });
  // 3. its question (S12b, unchanged), then a right answer: it jumps for joy by the box
  await expect(frame(page)).toHaveAttribute("data-status", "waiting", { timeout: 120_000 });
  await expect(page.locator('.gribou[data-mood="ask"][data-away="1"]')).toBeVisible();
  await page.getByTestId("answer-bar").locator("input").fill("elle diminue");
  await page.getByTestId("answer-bar").locator('[data-action="send"]').click();
  const happy = page.locator('.gribou[data-mood="happy"]');
  await expect(happy).toBeVisible({ timeout: 10_000 });
  expect(await happy.locator("svg").evaluate((el) => getComputedStyle(el).animationName)).toBe("gribou-joy");
  expect(await clear(page, happy, false)).toEqual([]);
  await capture(page, "3-reaction-saut-de-joie");
  await expect(gribou(page)).toHaveAttribute("data-out", "1", { timeout: 15_000 }); // the tutor resumes: it leaves
});

test("SG1/G2: while the next step is prepared, Gribou, medium, scratches its head in its corner, then is small again", async ({ page }) => {
  await lesson(page, 10, { holdAfter: "s1" });
  await expect(page.getByTestId("visualizing")).toBeVisible({ timeout: 120_000 });
  const wait = page.locator('.gribou[data-act="wait"]');
  await expect(wait).toBeVisible({ timeout: 10_000 });
  await expect(wait).toHaveAttribute("data-pose", "scratch");
  await expect(wait).toHaveAttribute("data-size", "moyen");
  await page.waitForTimeout(400); // its scale settles
  const box = (await wait.boundingBox())!;
  expect(box.width).toBeGreaterThan(70);
  expect(box.x).toBeLessThan(40); // bottom left
  expect(box.y + box.height).toBeGreaterThan(720 - 40);
  await page.waitForTimeout(400);
  await capture(page, "4-attente");
  expect(await clear(page, wait, true)).toEqual([]);
  await release(page);
  await expect(page.getByTestId("visualizing")).toBeHidden({ timeout: 30_000 });
  await expect(gribou(page)).not.toHaveAttribute("data-act", "wait", { timeout: 10_000 });
  await small(page);
});

test("SG1: reduced motion: no peek, no walk, no traced loop; it still comes for its question, without animation", async ({ page }) => {
  await page.emulateMedia({ reducedMotion: "reduce" });
  await lesson(page, 10);
  await expect(frame(page)).toHaveAttribute("data-status", "waiting", { timeout: 120_000 });
  await expect(frame(page)).toHaveAttribute("data-step", "s3");
  expect((await acts(page)).filter((a) => OWN.includes(a))).toEqual([]);
  const ask = page.locator('.gribou[data-mood="ask"]');
  await expect(ask).toBeVisible();
  expect(await ask.locator("svg").evaluate((el) => getComputedStyle(el).animationName)).toBe("none");
});

test("SG1: setting « Gribou » on « Caché »: never on screen, its question is still asked", async ({ page }) => {
  await page.addInitScript(() => localStorage.setItem("griboard.reglages", JSON.stringify({ gribouVue: "cache" })));
  await lesson(page, 10);
  await expect(frame(page)).toHaveAttribute("data-status", "waiting", { timeout: 120_000 });
  await expect(page.getByTestId("gribou-subtitle")).toContainText("Gribou");
  await expect(gribou(page)).toBeHidden();
  expect(await acts(page)).toEqual([]);
  // the setting is in the panel
  await page.locator('[data-action="more"]').click();
  await page.getByRole("button", { name: "Réglages" }).click();
  await expect(page.locator('[data-setting="gribouVue"]')).toHaveValue("cache");
  await page.locator('[data-setting="gribouVue"]').selectOption("anime");
  await expect(page.locator('.gribou[data-mood="ask"]')).toBeVisible();
});
