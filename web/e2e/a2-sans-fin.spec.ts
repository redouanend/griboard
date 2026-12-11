// A2 (DECISIONS 11/12 03 h 05, « tableau sans fin »): no more page over the notebook. An answer
// on the board is written on the lesson's board, in a zone right of the notebook level with what
// it explains; the camera glides there (0.6 s) and back, with no long frame. Zoom − / + (40 to
// 100 %), « Vue d'ensemble », a drag anywhere: the student's own view, never taken back by force
// (« Revenir à la leçon »). The end of a zone: straight back to the lesson, or « C'est plus clair ? »
// when the answer asks it (the answer goes to the tutor's decision). Lesson « au fil » simulated.
// Run alone: `npx playwright test e2e/a2-sans-fin.spec.ts`.
import { expect, test, type Page } from "@playwright/test";

import { begin, calls, fakeFil, reservoir, type Fake } from "./fil-fake";

const frame = (page: Page) => page.locator(".lesson-frame");
const ZONE_X = 1600 + 160; // ANNEX_X0 (api/app/scenario/layout.py, web camera.ts)

test.use({ viewport: { width: 1280, height: 720 } });

async function ask(page: Page, text: string) {
  await page.keyboard.press("c");
  const bar = page.getByTestId("answer-bar");
  await bar.getByLabel("Ta question").fill(text);
  await bar.getByRole("button", { name: "Envoyer" }).click();
}

/** The live board's view (its viewBox). */
const view = (page: Page) =>
  page.evaluate(() => (document.querySelector(".lesson-frame > svg.board")?.getAttribute("viewBox") ?? "0 0 0 0").split(" ").map(Number));
const centreX = async (page: Page) => {
  const [x, , w] = await view(page);
  return x + w / 2;
};
/** Where an element is written on the board (its own coordinates). */
const box = (page: Page, id: string) =>
  page.evaluate((id) => {
    const b = (document.querySelector(`.lesson-frame > svg.board [data-el="${id}"]`) as SVGGraphicsElement | null)?.getBBox();
    return b ? [b.x, b.y, b.width, b.height] : null;
  }, id);
const interventions = async (page: Page) => (await calls(page)).filter((c) => c.kind === "intervention");

/** Records every frame: its time and the board's view (the glides are measured on it). */
async function watchFrames(page: Page) {
  await page.addInitScript(() => {
    const frames: [number, string][] = [];
    (window as unknown as { __frames: typeof frames }).__frames = frames;
    const tick = (t: number) => {
      frames.push([t, document.querySelector(".lesson-frame > svg.board")?.getAttribute("viewBox") ?? ""]);
      if (frames.length > 20_000) frames.splice(0, 10_000);
      requestAnimationFrame(tick);
    };
    requestAnimationFrame(tick);
  });
}

async function open(page: Page, fake: Partial<Fake>, speed = 3) {
  const raw = await reservoir(page);
  await fakeFil(page, { raw, forme: "tableau", cutForBoard: true, hand: "Je te le montre au tableau.", ...fake });
  await page.goto(`/lecon/nouvelle?enonce=x&vitesse=${speed}&deroule=expose`);
  await expect(frame(page)).toBeVisible({ timeout: 60_000 });
  await begin(page);
  await expect(frame(page)).toHaveAttribute("data-step", "s1", { timeout: 60_000 });
  await expect(frame(page)).toHaveAttribute("data-status", "playing", { timeout: 20_000 });
}

test("A2: an answer is written beside the notebook, the camera glides there and back, no long frame", async ({ page }) => {
  await watchFrames(page);
  await open(page, { ancre: "t_enonce", miniBeats: 2, voice: 1 }, 1);
  await page.waitForTimeout(600);
  await ask(page, "montre-moi le calcul au tableau");
  await expect(frame(page)).toHaveAttribute("data-annex", "1", { timeout: 60_000 });
  // on the lesson's board, right of the notebook: no window, no cross, no « On reprend ? »
  await expect(page.locator('[data-el="q1_t"]').first()).toBeVisible({ timeout: 60_000 });
  const q1 = await box(page, "q1_t");
  expect(q1 && q1[0]).toBeGreaterThanOrEqual(ZONE_X);
  await expect(page.locator('.lesson-frame > svg.board g[data-annex="q1"][data-zone="1"]')).toHaveCount(1);
  await expect.poll(() => centreX(page), { timeout: 5_000 }).toBeGreaterThan(ZONE_X);
  await expect(page.getByTestId("annex-backdrop")).toHaveCount(0);
  await expect(page.locator('[data-action="close-annex"]')).toHaveCount(0);
  await expect(page.getByTestId("resume-ask")).toHaveCount(0);
  // the notebook is still there, beside it (never covered, never moved)
  const notebook = await box(page, "t_enonce");
  expect(notebook && notebook[0] + notebook[2]).toBeLessThanOrEqual(1600);
  // level with what it explains (the zone's top near the element's)
  const zoneTop = await page.evaluate(() => Number(document.querySelector('.lesson-frame > svg.board g[data-annex="q1"] rect')?.getAttribute("y") ?? NaN));
  expect(Math.abs(zoneTop - (notebook?.[1] ?? 0))).toBeLessThan(260);
  await page.screenshot({ path: "e2e/captures/a2-zone.png" });
  // the zone is over: back to where the lesson was, which goes on by itself
  await expect(frame(page)).toHaveAttribute("data-annex", "0", { timeout: 60_000 });
  await expect.poll(() => centreX(page), { timeout: 5_000 }).toBeLessThan(1600);
  await expect(frame(page)).toHaveAttribute("data-step", /^(q1t|s2)$/, { timeout: 60_000 });
  await expect(page.locator('[data-el="q1_t"]').first()).toBeAttached(); // the answer stays on the board
  // no long frame (> 200 ms) while the camera glided (to the zone and back)
  const worst = await page.evaluate(() => {
    const f = (window as unknown as { __frames: [number, string][] }).__frames;
    const x = (v: string) => Number(v.split(" ")[0]);
    let gliding = 0;
    let worst = 0;
    for (let i = 1; i < f.length; i++) {
      const crosses = Math.abs(x(f[i][1]) - x(f[i - 1][1])) > 0.5 && (x(f[i][1]) > 800 || x(f[i - 1][1]) > 800);
      if (crosses) {
        gliding++;
        worst = Math.max(worst, f[i][0] - f[i - 1][0]);
      }
    }
    return { gliding, worst };
  });
  console.log(`A2 glide frames: ${worst.gliding}, longest frame: ${Math.round(worst.worst)} ms`);
  expect(worst.gliding).toBeGreaterThan(5); // a glide, not a cut
  expect(worst.worst).toBeLessThan(200);
});

test("A2: zoom − / +, « Vue d'ensemble » and a drag: never taken back by force, « Revenir à la leçon »", async ({ page }) => {
  await open(page, {}, 1);
  await page.waitForTimeout(800);
  const w0 = (await view(page))[2];
  await expect(frame(page)).toHaveAttribute("data-follow", "1");
  await page.locator('[data-action="zoom-out"]').click();
  await expect.poll(async () => (await view(page))[2], { timeout: 3_000 }).toBeGreaterThan(w0 * 1.15);
  await expect(frame(page)).toHaveAttribute("data-follow", "0");
  const follow = page.locator('[data-action="follow"]');
  await expect(follow).toHaveText(/Revenir à la leçon/);
  // the lesson goes on, the student's view stays where he put it
  await page.waitForTimeout(800); // the short zoom move is over
  const kept = await view(page);
  const t0 = Number(await frame(page).getAttribute("data-time"));
  await expect.poll(async () => Number(await frame(page).getAttribute("data-time")), { timeout: 20_000 }).toBeGreaterThan(t0 + 1);
  expect(await view(page)).toEqual(kept);
  // down to 40 % at most
  for (let i = 0; i < 8; i++) await page.locator('[data-action="zoom-out"]').click();
  await page.waitForTimeout(500);
  const [, , wMin] = await view(page);
  expect(wMin / w0).toBeGreaterThan(2.2); // ≈ 40 % of the lesson's zoom…
  expect(wMin / w0).toBeLessThan(3); // (the lesson's view may be a little closer than 100 %)
  await page.locator('[data-action="zoom-out"]').click(); // …and never further with the buttons
  await page.waitForTimeout(400);
  expect((await view(page))[2]).toBeCloseTo(wMin, 0);
  await page.locator('[data-action="zoom-in"]').click();
  await expect.poll(async () => (await view(page))[2], { timeout: 3_000 }).toBeLessThan(wMin);
  // the whole board
  await page.locator('[data-action="overview"]').click();
  await expect.poll(async () => (await view(page))[2], { timeout: 3_000 }).toBeGreaterThanOrEqual(1600);
  await page.screenshot({ path: "e2e/captures/a2-ensemble.png" });
  await follow.click();
  await expect(frame(page)).toHaveAttribute("data-follow", "1");
  // a plain click on the board stays a click (no move); a drag anywhere moves the board
  const r = (await page.locator(".lesson-frame > svg.board").boundingBox())!;
  await page.mouse.click(r.x + r.width * 0.3, r.y + r.height * 0.5);
  await expect(frame(page)).toHaveAttribute("data-follow", "1");
  await page.mouse.move(r.x + r.width * 0.5, r.y + r.height * 0.5);
  await page.mouse.down();
  await page.mouse.move(r.x + r.width * 0.5 - 60, r.y + r.height * 0.5 - 120, { steps: 8 });
  await page.mouse.up();
  await expect(frame(page)).toHaveAttribute("data-follow", "0");
  await expect(follow).toBeVisible();
});

test("A2: an answer that ends on « C'est plus clair ? » waits for the student; a new question goes in the same zone", async ({ page }) => {
  await open(page, {
    miniCheck: "C'est plus clair ?",
    pages: true,
    formes: ["tableau", "tableau", "orale"],
    decisions: [{}, {}, { reponse: "taire", reprise: "auto", intentions: ["acquiescement"] }],
  });
  await page.waitForTimeout(400);
  await ask(page, "Pourquoi un cône ?");
  await expect(frame(page)).toHaveAttribute("data-annex", "1", { timeout: 60_000 });
  // the end of the zone: the check, no countdown
  await expect(page.getByTestId("hand-check")).toBeVisible({ timeout: 60_000 });
  await expect(page.getByTestId("resume-ask")).toHaveCount(0);
  const input = page.getByTestId("answer-bar").getByLabel("Ta question");
  await input.fill("et la pente ?");
  await input.press("Enter");
  // the answer goes to the tutor's decision, with the zone and the question it answers
  await expect.poll(async () => (await interventions(page)).length, { timeout: 15_000 }).toBe(2);
  const second = (await interventions(page))[1] as { etat?: { page?: string; question?: string } };
  expect(second.etat?.question).toBe("C'est plus clair ?");
  expect(second.etat?.page).toBe("q1");
  // written in the same zone, under the first answer
  await expect(frame(page)).toHaveAttribute("data-step", "q2", { timeout: 60_000 });
  await expect(page.locator('[data-el="q2_t"]').first()).toBeVisible({ timeout: 60_000 });
  const zones = await page.evaluate(() => [...new Set([...document.querySelectorAll(".lesson-frame > svg.board g[data-annex]")].map((g) => g.getAttribute("data-annex")))]);
  expect(zones).toEqual(["q1"]);
  const [a, b] = [await box(page, "q1_t"), await box(page, "q2_t")];
  expect(b![1]).toBeGreaterThan(a![1]);
  expect(b![0]).toBeGreaterThanOrEqual(ZONE_X);
  // the second answer does not ask anything: straight back to the lesson
  await expect(frame(page)).toHaveAttribute("data-annex", "0", { timeout: 60_000 });
  await expect(frame(page)).toHaveAttribute("data-step", /^(q1t|s2)$/, { timeout: 60_000 });
});
