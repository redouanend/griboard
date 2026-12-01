// Lesson in "cahier" layout (S08e) on /lecon/cone-cahier: the camera follows the notebook, the
// student scrolls back and returns ("Suivez-moi"), the plan ticks itself, the struck text, the
// frame of a block on hover, "Je ne sais pas", pause and resume, a beat and a figure generated
// late. Captures in e2e/captures/cahier-*.png (ignored by git).
import { expect, test, type Page } from "@playwright/test";

const frame = (page: Page) => page.locator(".lesson-frame");
const board = (page: Page) => page.locator(".lesson-frame svg.board");

async function open(page: Page, url = "/lecon/cone-cahier?vitesse=10") {
  await page.goto(url);
  await expect(frame(page)).toBeVisible({ timeout: 60_000 });
  await expect(frame(page)).toHaveAttribute("data-layout", "cahier");
}

/** Top of the camera view (virtual px of the notebook). */
async function viewY(page: Page): Promise<number> {
  const vb = (await board(page).getAttribute("viewBox")) ?? "0 0 1600 900";
  return Number(vb.split(" ")[1]);
}

async function segOf(page: Page): Promise<number> {
  return Number(await frame(page).getAttribute("data-seg"));
}

/** Play until the status matches, answering a question by its solution on the way. */
async function playUntil(page: Page, until: (page: Page) => Promise<boolean>) {
  for (let guard = 0; guard < 80; guard++) {
    if (await until(page)) return;
    const status = await frame(page).getAttribute("data-status");
    if (status === "ended") return;
    if (status === "waiting") await page.locator('[data-action="solution"]').click();
    await page.waitForTimeout(200);
  }
}

test.use({ viewport: { width: 1280, height: 720 } });

test("the camera follows the notebook; captures start, middle, end and full height", async ({ page }) => {
  await open(page);
  await page.locator('[data-action="start"]').click();
  await expect(page.locator(".plan")).toHaveAttribute("data-open", "0"); // folded: a button of the top bar
  await page.locator(".plan-head").click();
  await expect(page.locator(".plan li[data-state='current']")).toHaveCount(1);
  await page.locator(".plan-head").click();
  await page.waitForTimeout(800);
  await page.screenshot({ path: "e2e/captures/cahier-debut.png" });
  const ys: number[] = [await viewY(page)];
  await playUntil(page, async (p) => (await segOf(p)) >= 10);
  await expect(page.locator(".plan-count")).not.toHaveText("0/7");
  await page.waitForTimeout(1600); // the camera move ends
  ys.push(await viewY(page));
  await page.screenshot({ path: "e2e/captures/cahier-milieu.png" });
  await playUntil(page, async (p) => (await frame(p).getAttribute("data-status")) === "ended");
  await page.waitForTimeout(1600);
  ys.push(await viewY(page));
  await page.screenshot({ path: "e2e/captures/cahier-fin.png" });
  expect(ys[1]).toBeGreaterThan(ys[0]);
  expect(ys[2]).toBeGreaterThan(ys[1]); // the notebook grew down, the camera followed
  // every step of the plan is ticked at the end
  await expect(page.locator(".plan-count")).toHaveText("7/7");
  await page.locator(".plan-head").click();
  await expect(page.locator(".plan li[data-state='done']")).toHaveCount(7);
  // the struck text stays, struck
  await page.evaluate(() => (window as unknown as { __cahier: { full: (on: boolean) => void } }).__cahier.full(true));
  const full = page.getByTestId("cahier-full");
  await expect(full.locator("[data-strike='t_guess'] path")).toHaveCount(1);
  await expect(full.locator("[data-el='t_guess']")).toBeVisible();
  const h = Math.ceil((await full.boundingBox())!.height);
  await page.setViewportSize({ width: 1600, height: Math.min(4000, h) });
  await full.screenshot({ path: "e2e/captures/cahier-plein.png" });
});

test("the student scrolls back up, then comes back to the live view", async ({ page }) => {
  await open(page);
  await page.locator('[data-action="start"]').click();
  await playUntil(page, async (p) => (await segOf(p)) >= 12);
  await page.locator('[data-action="play"]').click(); // pause
  await page.waitForTimeout(1600);
  const live = await viewY(page);
  expect(live).toBeGreaterThan(300);
  const f = (await frame(page).boundingBox())!;
  await page.mouse.move(f.x + f.width / 2, f.y + f.height / 2);
  await page.mouse.wheel(0, -600);
  await expect(frame(page)).toHaveAttribute("data-follow", "0");
  await expect.poll(() => viewY(page)).toBeLessThan(live);
  await expect(page.locator(".cahier-thumb")).toBeVisible();
  await page.locator('[data-action="follow"]').click();
  await expect(frame(page)).toHaveAttribute("data-follow", "1");
  await expect.poll(() => viewY(page), { timeout: 5_000 }).toBeCloseTo(live, 0);
});

test("a frame goes round a whole block on hover", async ({ page }) => {
  await open(page);
  await page.locator('[data-action="start"]').click();
  await playUntil(page, async (p) => (await segOf(p)) >= 3);
  await page.locator('[data-action="play"]').click();
  await page.waitForTimeout(1600);
  // back to the top of the notebook (the camera went down)
  const f = (await frame(page).boundingBox())!;
  await page.mouse.move(f.x + f.width / 2, f.y + f.height / 2);
  await page.mouse.wheel(0, -3000);
  await expect.poll(() => viewY(page)).toBe(0);
  const text = page.locator(".lesson-frame [data-content='t_cone']");
  const b = (await text.boundingBox())!;
  await page.mouse.move(b.x + b.width / 3, b.y + b.height / 2);
  await expect(page.locator("[data-block-frame='t_cone']")).toBeVisible();
  const fig = page.locator(".lesson-frame [data-el='rim']");
  const r = (await fig.boundingBox())!;
  await page.mouse.move(r.x + r.width / 2, r.y + r.height / 2);
  await expect(page.locator("[data-block-frame='cone'][data-block-kind='figure']")).toHaveCount(1);
  await page.screenshot({ path: "e2e/captures/cahier-cadre.png" });
});

test("« Je ne sais pas » shows the first hint, then the solution", async ({ page }) => {
  await open(page);
  await page.locator('[data-action="start"]').click();
  await expect(frame(page)).toHaveAttribute("data-status", "waiting", { timeout: 120_000 });
  await expect(frame(page)).toHaveAttribute("data-step", "s3");
  await page.locator('[data-action="dont-know"]').click();
  await expect(page.locator(".answer-bar .hint")).toBeVisible();
  await expect(frame(page)).toHaveAttribute("data-status", "waiting");
  await page.locator('[data-action="dont-know"]').click();
  await expect(frame(page)).not.toHaveAttribute("data-status", "waiting");
  await expect(page.locator(".lesson-frame [data-el='t_slower']")).toHaveCount(1, { timeout: 30_000 }); // the solution
});

test("a lesson in progress is kept: « Leçon en pause — Prêt à reprendre ? »", async ({ page }) => {
  await open(page);
  await page.locator('[data-action="start"]').click();
  await playUntil(page, async (p) => (await segOf(p)) >= 6);
  const seg = await segOf(page);
  await open(page);
  const card = page.getByRole("dialog", { name: "Leçon en pause" });
  await expect(card).toBeVisible();
  await expect(page.locator('[data-action="start"]')).toHaveCount(0);
  await card.locator('[data-action="resume-lesson"]').click();
  expect(await segOf(page)).toBeGreaterThanOrEqual(seg - 1);
  await expect(frame(page)).toHaveAttribute("data-status", /playing|waiting|loading/);
  // again, and this time the lesson is ended at once
  await open(page);
  await page.locator('[data-action="finish-lesson"]').click();
  await expect(frame(page)).toHaveAttribute("data-status", "ended");
  await open(page);
  await expect(page.locator('[data-action="start"]')).toBeVisible(); // nothing kept any more
});

test("a beat generated late: « Visualisation… », then the lesson goes on", async ({ page }) => {
  await open(page, "/lecon/cone-cahier?vitesse=10&retard=temps:4:4000");
  await page.locator('[data-action="start"]').click();
  await expect(page.getByTestId("visualizing")).toBeVisible({ timeout: 10_000 });
  await expect(frame(page)).toHaveAttribute("data-status", "loading", { timeout: 10_000 });
  expect(await segOf(page)).toBe(3);
  await page.screenshot({ path: "e2e/captures/cahier-visualisation.png" });
  await expect(frame(page)).toHaveAttribute("data-status", "playing", { timeout: 10_000 });
  await expect.poll(() => segOf(page)).toBeGreaterThanOrEqual(4);
  await expect(page.getByTestId("visualizing")).toHaveCount(0);
});

test("a figure generated late: its place is reserved, then it fades in", async ({ page }) => {
  await open(page, "/lecon/cone-cahier?vitesse=4&retard=figure:graphe:3000");
  await page.locator('[data-action="start"]').click();
  const pending = page.locator("[data-pending-figure='graphe']");
  await expect(pending).toBeVisible({ timeout: 60_000 });
  await expect(pending).toContainText("Je le dessine pour toi");
  await expect(page.locator(".lesson-frame [data-el='h_curve']")).toHaveCount(0);
  await page.screenshot({ path: "e2e/captures/cahier-figure-attente.png" });
  await expect(pending).toHaveCount(0, { timeout: 10_000 });
  await expect(page.locator(".lesson-frame [data-el='h_curve']")).toHaveCount(1);
  await expect(page.locator(".lesson-frame .figure-arrive").first()).toBeAttached();
});
