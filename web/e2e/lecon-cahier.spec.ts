// Lesson in "cahier" layout (S08e) on /lecon/cone-cahier: the camera follows the notebook, the
// student moves the notebook like a map (S08j: drag, wheel, zoom, keys, fingers) and returns
// ("Suivez-moi"), the plan ticks itself, the struck text, the
// frame of a block on hover, "Je ne sais pas", pause and resume, a beat and a figure generated
// late. Captures in e2e/captures/cahier-*.png (ignored by git).
import { expect, test, type Page } from "@playwright/test";

import { ZOOM_MIN } from "../src/lib/board/camera";

import { begin, fakeFil, reservoir } from "./fil-fake";
import { openMore } from "./more";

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
  await expect(page.locator(".lesson-frame[data-started]")).toBeVisible({ timeout: 60_000 }); // starts by itself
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

/** The camera view (virtual px of the notebook): x, y, width, height. */
async function viewBox(page: Page): Promise<number[]> {
  return ((await board(page).getAttribute("viewBox")) ?? "0 0 1600 900").split(" ").map(Number);
}

test("the student moves the notebook like a map (drag, wheel, zoom), then « Suivez-moi » (S08j)", async ({ page }) => {
  await open(page);
  await expect(page.locator(".lesson-frame[data-started]")).toBeVisible({ timeout: 60_000 }); // starts by itself
  await playUntil(page, async (p) => (await segOf(p)) >= 12);
  await page.locator('[data-action="play"]').click(); // pause
  await page.waitForTimeout(1600);
  const live = await viewBox(page);
  expect(live[1]).toBeGreaterThan(300);
  await expect(page.locator(".cahier-scroll, .cahier-thumb")).toHaveCount(0); // no scroll bar
  await expect(frame(page)).toHaveCSS("cursor", "grab");
  const f = (await frame(page).boundingBox())!;
  const cx = f.x + f.width / 2;
  const cy = f.y + f.height * 0.25; // S11h: above the pause card in the middle
  // drag down with the mouse: the notebook follows the hand, the view goes up
  await page.mouse.move(cx, cy);
  await page.mouse.down();
  await page.mouse.move(cx, cy + 60, { steps: 4 });
  await expect(frame(page)).toHaveAttribute("data-grabbing", "1");
  await page.mouse.move(cx, cy + 200, { steps: 6 });
  await page.waitForTimeout(150); // the hand stops: no coast
  await page.mouse.up();
  await expect(frame(page)).toHaveAttribute("data-follow", "0");
  await expect(page.locator('[data-action="follow"]')).toBeVisible();
  const dragged = await viewBox(page);
  expect(dragged[1]).toBeLessThan(live[1] - 150);
  // the wheel moves it down again
  await page.mouse.wheel(0, 300);
  await expect.poll(async () => (await viewBox(page))[1]).toBeGreaterThan(dragged[1] + 100);
  // Ctrl + wheel zooms in around the pointer (the point under it stays in place)
  const before = await viewBox(page);
  const px = before[0] + ((cx - f.x) / f.width) * before[2];
  await page.keyboard.down("Control");
  await page.mouse.wheel(0, -200);
  await page.keyboard.up("Control");
  const zoomed = await viewBox(page);
  expect(zoomed[2]).toBeLessThan(before[2] * 0.9);
  expect(Math.abs(zoomed[0] + ((cx - f.x) / f.width) * zoomed[2] - px)).toBeLessThan(40);
  await page.screenshot({ path: "e2e/captures/navigation-zoom.png" });
  // zoomed in, Shift + wheel moves across
  await page.keyboard.down("Shift");
  await page.mouse.wheel(0, 200);
  await page.keyboard.up("Shift");
  await expect.poll(async () => (await viewBox(page))[0]).toBeGreaterThan(zoomed[0] + 50);
  // never wider than ZOOM_MIN (A2: ×0.3, the whole board with its answer zones): a big zoom out
  // stops there, centred on the notebook
  await page.keyboard.down("Control");
  for (let i = 0; i < 8; i++) await page.mouse.wheel(0, 300);
  await page.keyboard.up("Control");
  const wide = await viewBox(page);
  expect(wide[2]).toBeCloseTo(1600 / ZOOM_MIN, 0);
  expect(wide[0] + wide[2] / 2).toBeCloseTo(800, 0);
  await page.screenshot({ path: "e2e/captures/navigation-large.png" });
  // a drag that starts on « Suivez-moi » does not click it
  const btn = (await page.locator('[data-action="follow"]').boundingBox())!;
  await page.mouse.move(btn.x + btn.width / 2, btn.y + btn.height / 2);
  await page.mouse.down();
  await page.mouse.move(btn.x + btn.width / 2 + 10, btn.y - 120, { steps: 6 });
  await page.mouse.up();
  await page.waitForTimeout(300);
  await expect(frame(page)).toHaveAttribute("data-follow", "0");
  // a click on it comes back to the live view, softly
  await page.locator('[data-action="follow"]').click();
  await expect(frame(page)).toHaveAttribute("data-follow", "1");
  await expect.poll(async () => (await viewBox(page))[1], { timeout: 5_000 }).toBeCloseTo(live[1], 0);
  // the zoom comes back softly too: it may settle a few frames after the position
  await expect.poll(async () => (await viewBox(page))[2], { timeout: 5_000 }).toBeCloseTo(live[2], 0);
});

test("a QCM choice is still clicked; the keys move and zoom the notebook (S08j)", async ({ page }) => {
  await open(page);
  await expect(page.locator(".lesson-frame[data-started]")).toBeVisible({ timeout: 60_000 }); // starts by itself
  await expect(frame(page)).toHaveAttribute("data-status", "waiting", { timeout: 120_000 });
  await page.waitForTimeout(1600);
  // a press that moves a little (under the drag threshold) is still a click
  const chip = page.locator(".lesson-frame [data-choice='0']");
  const c = (await chip.boundingBox())!;
  await page.mouse.move(c.x + c.width / 2, c.y + c.height / 2);
  await page.mouse.down();
  await page.mouse.move(c.x + c.width / 2 + 2, c.y + c.height / 2 + 1);
  await page.mouse.up();
  await expect(page.locator(".answer-bar [role='status']")).toBeVisible();
  await expect(frame(page)).toHaveAttribute("data-follow", "1");
  // keys: + zooms in, arrows move, PageUp moves up
  const v0 = await viewBox(page);
  await page.keyboard.press("+");
  await expect.poll(async () => (await viewBox(page))[2]).toBeLessThan(v0[2] * 0.9);
  // S11h: the full-screen view is wider than the notebook at zoom 1: once more to move across
  // (R23: twice more while a question waits: the room of Gribou's bubble above the bar)
  for (let i = 0; i < 2 && (await viewBox(page))[2] >= 1500; i++) {
    const w = (await viewBox(page))[2];
    await page.keyboard.press("+");
    await expect.poll(async () => (await viewBox(page))[2]).toBeLessThan(w * 0.9);
  }
  await expect.poll(async () => (await viewBox(page))[2]).toBeLessThan(1500);
  await expect(frame(page)).toHaveAttribute("data-follow", "0");
  const v1 = await viewBox(page);
  await page.keyboard.press("Shift+ArrowRight");
  await expect.poll(async () => (await viewBox(page))[0]).toBeGreaterThan(v1[0] + 20);
  await page.keyboard.press("-");
  await expect.poll(async () => (await viewBox(page))[2]).toBeGreaterThan(v1[2] * 1.1);
});

test("a finger drags the notebook, two fingers pinch to zoom (S08j)", async ({ page, browserName }) => {
  test.skip(browserName !== "chromium", "touch through the Chrome protocol");
  await open(page);
  await expect(page.locator(".lesson-frame[data-started]")).toBeVisible({ timeout: 60_000 }); // starts by itself
  await playUntil(page, async (p) => (await segOf(p)) >= 12);
  await page.locator('[data-action="play"]').click();
  await page.waitForTimeout(1600);
  const cdp = await page.context().newCDPSession(page);
  const touch = (type: "touchStart" | "touchMove" | "touchEnd", pts: [number, number][]) =>
    cdp.send("Input.dispatchTouchEvent", { type, touchPoints: pts.map(([x, y], id) => ({ x, y, id })) });
  const f = (await frame(page).boundingBox())!;
  const cx = f.x + f.width / 2;
  const cy = f.y + f.height * 0.25; // S11h: above the pause card in the middle
  const live = await viewBox(page);
  await touch("touchStart", [[cx, cy]]);
  for (let k = 1; k <= 8; k++) await touch("touchMove", [[cx, cy + k * 25]]);
  await page.waitForTimeout(150);
  await touch("touchEnd", []);
  await expect(frame(page)).toHaveAttribute("data-follow", "0");
  expect((await viewBox(page))[1]).toBeLessThan(live[1] - 100);
  // pinch: the fingers part, the view gets smaller (zoom in)
  const w0 = (await viewBox(page))[2];
  await touch("touchStart", [[cx - 40, cy], [cx + 40, cy]]);
  for (let k = 1; k <= 8; k++) await touch("touchMove", [[cx - 40 - k * 15, cy], [cx + 40 + k * 15, cy]]);
  await touch("touchEnd", []);
  await expect.poll(async () => (await viewBox(page))[2]).toBeLessThan(w0 * 0.7);
});

test("a frame goes round a whole block on hover", async ({ page }) => {
  await open(page);
  await expect(page.locator(".lesson-frame[data-started]")).toBeVisible({ timeout: 60_000 }); // starts by itself
  await playUntil(page, async (p) => (await segOf(p)) >= 3);
  await page.locator('[data-action="play"]').click();
  await page.waitForTimeout(1600);
  // back to the top of the notebook (the camera went down)
  const f = (await frame(page).boundingBox())!;
  await page.mouse.move(f.x + f.width / 2, f.y + f.height * 0.25); // S11h: off the pause card
  await page.mouse.wheel(0, -3000);
  // S11h: the top of the notebook comes just below the top pills
  await expect.poll(() => viewY(page)).toBeLessThan(0);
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
  await expect(page.locator(".lesson-frame[data-started]")).toBeVisible({ timeout: 60_000 }); // starts by itself
  await expect(frame(page)).toHaveAttribute("data-status", "waiting", { timeout: 120_000 });
  await expect(frame(page)).toHaveAttribute("data-step", "s3");
  await page.locator('[data-action="dont-know"]').click();
  await expect(page.locator(".answer-bar .hint")).toBeVisible();
  await expect(frame(page)).toHaveAttribute("data-status", "waiting");
  await page.locator('[data-action="dont-know"]').click();
  await expect(frame(page)).not.toHaveAttribute("data-status", "waiting");
  await expect(page.locator(".lesson-frame [data-el='t_slower']")).toHaveCount(1, { timeout: 30_000 }); // the solution
});

test("a lesson in progress is kept: « Petite pause — On s'y remet ? »", async ({ page }) => {
  await open(page);
  await expect(page.locator(".lesson-frame[data-started]")).toBeVisible({ timeout: 60_000 }); // starts by itself
  await playUntil(page, async (p) => (await segOf(p)) >= 6);
  const seg = await segOf(page);
  await open(page);
  const card = page.getByRole("dialog", { name: "Petite pause" });
  await expect(card).toBeVisible();
  await expect(frame(page)).not.toHaveAttribute("data-started", "1"); // held behind the card
  await card.locator('[data-action="resume-lesson"]').click();
  expect(await segOf(page)).toBeGreaterThanOrEqual(seg - 1);
  await expect(frame(page)).toHaveAttribute("data-status", /playing|waiting|loading/);
  // again, and this time the lesson is ended at once
  await open(page);
  await page.locator('[data-action="finish-lesson"]').click();
  await expect(frame(page)).toHaveAttribute("data-status", "ended");
  // B0g (test of 10/12, point 9): a finished board opened again offers « Reprendre » (the
  // whole board) or « Revoir depuis le début » (before: it started again by itself)
  await open(page);
  const ended = page.getByRole("dialog", { name: "Tableau terminé" });
  await expect(ended).toBeVisible();
  await ended.locator('[data-action="restart-lesson"]').click();
  await expect(frame(page)).toHaveAttribute("data-started", "1");
  expect(await segOf(page)).toBeLessThan(seg);
});

test("a beat generated late: « Visualisation… », then the lesson goes on", async ({ page }) => {
  await open(page, "/lecon/cone-cahier?vitesse=10&retard=temps:4:4000");
  await expect(page.locator(".lesson-frame[data-started]")).toBeVisible({ timeout: 60_000 }); // starts by itself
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
  await expect(page.locator(".lesson-frame[data-started]")).toBeVisible({ timeout: 60_000 }); // starts by itself
  const pending = page.locator("[data-pending-figure='graphe']");
  await expect(pending).toBeVisible({ timeout: 60_000 });
  await expect(pending).toContainText("Gribou dessine");
  await expect(page.locator(".lesson-frame [data-el='h_curve']")).toHaveCount(0);
  await page.screenshot({ path: "e2e/captures/cahier-figure-attente.png" });
  await expect(pending).toHaveCount(0, { timeout: 10_000 });
  await expect(page.locator(".lesson-frame [data-el='h_curve']")).toHaveCount(1);
  await expect(page.locator(".lesson-frame .figure-arrive").first()).toBeAttached();
});

type Cam = { step: string; beat: string; view: number[]; block?: string; figures?: string[]; overview?: number[] };
type Seg = { step: string; kind: string; index: number; start: number; dur: number };
const label = (s: Seg) => (s.kind === "ask" ? "question" : s.kind === "solution" ? `solution[${s.index}]` : `beats[${s.index}]`);

/** Boxes (screen px) of the block written and of the drawings of each figure, and the visible
 * part of the board above the subtitle band. */
async function framed(page: Page, block: string | undefined, figures: string[]) {
  return page.evaluate(({ block, figures }) => {
    const svg = document.querySelector(".lesson-frame svg.board")!;
    const r = svg.getBoundingClientRect();
    // S11h: the notebook fills the screen; the text in progress never goes under a floating
    // control: below the top pills, above the bottom ones and the subtitle band over them
    const tops = [...document.querySelectorAll(".chrome-pill.top-left, .chrome-pill.top-right")].map((e) => e.getBoundingClientRect().bottom);
    const lows = [...document.querySelectorAll(".chrome-pill.bottom-right, .gribou:not([data-out]), .answer-bar")].map((e) => e.getBoundingClientRect().top);
    const SUBTITLE = 44;
    const view = { left: r.left, right: r.right, top: Math.max(r.top, ...tops), bottom: Math.min(r.bottom, ...lows) - SUBTITLE };
    const union = (els: Element[]) => {
      const rs = els.map((e) => e.getBoundingClientRect()).filter((b) => b.width > 0 || b.height > 0);
      if (!rs.length) return null;
      return { left: Math.min(...rs.map((b) => b.left)), right: Math.max(...rs.map((b) => b.right)),
        top: Math.min(...rs.map((b) => b.top)), bottom: Math.max(...rs.map((b) => b.bottom)) };
    };
    const boxes: Record<string, ReturnType<typeof union>> = {};
    if (block) boxes[block] = union([...svg.querySelectorAll(`[data-el="${block}"], [data-in="${block}"]`)]); // a figure: its drawings
    for (const f of figures) boxes[f] = union([...svg.querySelectorAll(`[data-in="${f}"]`)]);
    return { view, boxes };
  }, { block, figures });
}

test("each beat: the figure looked at, or the block written and the figures that evolve with it, are whole in the view", async ({ page }) => {
  test.setTimeout(180_000);
  await open(page);
  await expect(page.locator(".lesson-frame[data-started]")).toBeVisible({ timeout: 60_000 }); // starts by itself
  const cams: Cam[] = await page.evaluate(() => (window as unknown as { __cahier: { camera: () => Cam[] } }).__cahier.camera());
  const segs: Seg[] = await page.evaluate(() => (window as unknown as { __player: { segments: () => Seg[] } }).__player.segments());
  const by = new Map(cams.map((c) => [`${c.step}|${c.beat}`, c]));
  let checked = 0;
  let width = 0; // the view's width on a beat (the step back is wider)
  for (const s of segs) {
    const cam = by.get(`${s.step}|${label(s)}`);
    if (!cam || Number.isNaN(s.start) || s.start === null || (!cam.block && !cam.figures)) continue;
    // its actions are done, before the pause at its end (where the camera moves on)
    await page.evaluate((t) => (window as unknown as { __player: { seekTime: (t: number) => void } }).__player.seekTime(t), s.start + 0.84 * s.dur);
    await page.waitForTimeout(1500); // the camera move and the glides end
    const { view, boxes } = await framed(page, cam.block, cam.figures ?? []);
    for (const [id, b] of Object.entries(boxes)) {
      expect(b, `${s.step} ${label(s)}: ${id} drawn`).not.toBeNull();
      const where = `${s.step} ${label(s)}: ${id} ${JSON.stringify(b)} in ${JSON.stringify(view)}`;
      expect(b!.left, where).toBeGreaterThanOrEqual(view.left - 2);
      expect(b!.right, where).toBeLessThanOrEqual(view.right + 2);
      expect(b!.top, where).toBeGreaterThanOrEqual(view.top - 2);
      expect(b!.bottom, where).toBeLessThanOrEqual(view.bottom + 2);
    }
    checked++;
    width ||= Number(((await board(page).getAttribute("viewBox")) ?? "").split(" ")[2]);
    // S08f2 captures: "Ouvrons le robinet", "Regarde bien" (the row), the conclusion
    if (s.step === "s2" && s.kind === "beat" && s.index === 0) await page.screenshot({ path: "e2e/captures/prof-robinet.png" });
    if (s.step === "s2" && s.kind === "beat" && s.index === 2) await page.screenshot({ path: "e2e/captures/prof-regarde.png" });
    if (s.step === "s7" && s.kind === "beat" && s.index === 1) await page.screenshot({ path: "e2e/captures/prof-conclusion.png" });
  }
  await expect(frame(page)).toHaveAttribute("data-follow", "1"); // no "Suivez-moi" without a gesture
  expect(checked).toBeGreaterThan(15);
  // S13n: no more step back at the end of a section (only at the end of the lesson)
  const end = segs.find((s) => by.get(`${s.step}|${label(s)}`)?.overview && s !== segs[segs.length - 1])!;
  await page.evaluate((t) => (window as unknown as { __player: { seekTime: (t: number) => void } }).__player.seekTime(t), end.start + end.dur - 0.05);
  await page.waitForTimeout(1500);
  const vb = ((await board(page).getAttribute("viewBox")) ?? "").split(" ").map(Number);
  expect(vb[2]).toBeLessThanOrEqual(width + 1); // the same zoom
  await page.screenshot({ path: "e2e/captures/suit-fin-section.png" });
});

test("the start: the first block is in view at once, no « Suivez-moi » without a gesture", async ({ page }) => {
  await open(page, "/lecon/cone-cahier");
  await expect(frame(page)).toHaveAttribute("data-follow", "1");
  await expect(page.locator(".lesson-frame[data-started]")).toBeVisible({ timeout: 60_000 }); // starts by itself
  await page.waitForTimeout(1200);
  // the camera did not move away from the first block: the section title is being written in view
  const title = page.locator('[data-el="section:s1:0"]');
  await expect(title).toBeAttached();
  const { view, box } = await page.evaluate(() => {
    const svg = document.querySelector(".lesson-frame svg.board")!;
    const r = svg.getBoundingClientRect();
    const b = document.querySelector('[data-el="section:s1:0"]')!.getBoundingClientRect();
    return { view: { top: r.top, bottom: r.bottom }, box: { top: b.top, bottom: b.bottom } };
  });
  expect(box.top).toBeGreaterThanOrEqual(view.top);
  expect(box.bottom).toBeLessThanOrEqual(view.bottom);
  await page.screenshot({ path: "e2e/captures/prof-depart.png" });
  // the mouse over the board, a click on the board, the lesson moving on: still live
  await page.mouse.move(400, 300);
  await page.mouse.move(700, 500, { steps: 8 });
  await page.waitForTimeout(1500);
  await expect(frame(page)).toHaveAttribute("data-follow", "1");
  await expect(page.locator('[data-action="follow"]')).toHaveCount(0);
  // a gesture of the student (Page down) leaves the live view
  await page.keyboard.press("PageDown");
  await expect(page.locator('[data-action="follow"]')).toBeVisible();
});

test("notebook style (S08g): light paper even on a dark device, Caveat, bold, felt-pen marks", async ({ page }) => {
  await page.emulateMedia({ colorScheme: "dark" });
  await open(page);
  await expect(page.locator(".lesson")).toHaveAttribute("data-theme", "light"); // C3: the interface stays light too
  await expect(page.locator(".lesson-frame[data-started]")).toBeVisible({ timeout: 60_000 }); // starts by itself
  // the paper (first rect of the notebook; around it, S08j, a deeper tone shows where it ends)
  const paper = await board(page).evaluate((el) => el.querySelector("g > rect")?.getAttribute("fill"));
  expect(paper?.toUpperCase()).toBe("#FBF8F1"); // the board stays cream paper (S08i)
  const around = await board(page).evaluate((el) => getComputedStyle(el).backgroundColor);
  expect(around).toBe("rgb(233, 228, 216)"); // #E9E4D8, light even on a dark device
  await expect(board(page).locator('text[font-family*="Caveat"]').first()).toBeVisible();
  // the circle round dh/dt is traced with its beat, after the bold "Cherché"
  await expect(board(page).locator('[data-mark="circle"][data-mark-of="t_goal"] path')).toHaveCount(1, { timeout: 30_000 });
  await expect(board(page).locator('text[data-bold="1"]').first()).toBeVisible();
  const bold = await board(page).locator('text[data-bold="1"]').first().evaluate((el) => getComputedStyle(el).fontWeight);
  expect(Number(bold)).toBe(700); // Caveat has a real bold
  await page.waitForTimeout(1200);
  // the circle goes round the formula: its ink box contains the piece of text
  const ring = await board(page).locator('[data-mark="circle"] path').first().boundingBox();
  expect(ring!.width).toBeGreaterThan(20);
  await page.screenshot({ path: "e2e/captures/style-entoure.png" });
  await playUntil(page, async (p) => (await p.locator('[data-mark="mark"] rect').count()) > 0);
  await page.waitForTimeout(1500);
  await page.screenshot({ path: "e2e/captures/style-fluo.png" });
  await playUntil(page, async (p) => (await p.locator('[data-mark="box"] path').count()) > 0);
  await page.waitForTimeout(1500);
  await page.screenshot({ path: "e2e/captures/style-encadre.png" });
  await playUntil(page, async (p) => (await frame(p).getAttribute("data-status")) === "ended");
  // the marks stay (those near the end are rendered: the board draws ± one screen round the view)
  await expect(board(page).locator('[data-mark="box"] path')).toHaveCount(1);
});

test("handwritten formulas and cream paper (S08i, reservoir)", async ({ page }) => {
  // S11g2: « Au programme » is written by the player for the lessons « au fil » only (the
  // example `reservoir` has none any more): its ticks are checked by the unit tests
  await open(page, "/lecon/reservoir?vitesse=10");
  await expect(page.locator(".lesson-frame[data-started]")).toBeVisible({ timeout: 60_000 }); // starts by itself
  // formulas: handwriting glyphs, fraction bars drawn with the felt pen
  await playUntil(page, async (p) => (await p.locator("svg.board path[data-hand]").count()) > 2);
  await page.waitForTimeout(1500);
  await page.screenshot({ path: "e2e/captures/manuscrit-formules.png" });
  await playUntil(page, async (p) => (await frame(p).getAttribute("data-status")) === "ended");
  await page.waitForTimeout(1600);
  await page.screenshot({ path: "e2e/captures/manuscrit-fin.png" });
  await page.evaluate(() => (window as unknown as { __cahier: { full: (on: boolean) => void } }).__cahier.full(true));
  const full = page.getByTestId("cahier-full");
  const h = Math.ceil((await full.boundingBox())!.height);
  await page.setViewportSize({ width: 1600, height: Math.min(4000, h) });
  await full.screenshot({ path: "e2e/captures/manuscrit-plein.png" });
});

test("lesson « au fil » (S08k2): no hole after « À toi » and after a solution not shown", async ({ page }) => {
  const raw = await reservoir(page);
  await fakeFil(page, { raw });
  await open(page, "/lecon/nouvelle?enonce=x&vitesse=10");
  await begin(page);
  await expect(frame(page)).toHaveAttribute("data-status", "waiting", { timeout: 120_000 });
  await expect(frame(page)).toHaveAttribute("data-step", "s3");
  await page.locator('[data-action="continue"]').click(); // no solution
  await expect(frame(page)).toHaveAttribute("data-step", "s4", { timeout: 60_000 });
  type Block = { id: string; box: number[] };
  const blocks = async () =>
    (await page.evaluate(() => (window as unknown as { __cahier: { blocks: () => unknown } }).__cahier.blocks())) as Block[];
  await expect.poll(async () => (await blocks()).some((b) => b.id === "section:s4:0"), { timeout: 30_000 }).toBe(true);
  const at = Object.fromEntries((await blocks()).map((b) => [b.id, b.box]));
  // the next section goes where the erased box was (its own gap only), above the place the
  // solution would have taken
  expect(at["section:s4:0"][1] - at["ask:s3"][1]).toBeLessThan(40);
  expect(at["section:s4:0"][1]).toBeLessThan(at["t_slower"]?.[1] ?? Infinity);
  await page.screenshot({ path: "e2e/captures/cahier-fil-sans-trou.png" });
});

test("the notebook is laid out with the student's font, again when it changes (S08n)", async ({ page }) => {
  const asked: string[] = [];
  page.on("request", (r) => {
    if (r.url().includes("/api/scenario/preparer")) asked.push(new URL(r.url()).searchParams.get("police") ?? "");
  });
  await open(page, "/lecon/reservoir?vitesse=10");
  expect([...new Set(asked)]).toEqual(["Caveat"]); // the default font (twice in dev: React runs effects twice)
  const lines = async () => page.evaluate(() => document.querySelectorAll("[data-el='t_enonce'] text").length);
  const before = await lines();
  await openMore(page); // C1: the settings sit in the menu « ⋯ »
  await page.getByRole("button", { name: "Réglages" }).click();
  const relaid = page.waitForResponse((r) => r.url().includes("police=Lexend"));
  await page.locator('input[data-writing="imprimee"]').check(); // B1: « Imprimée » is Lexend
  await relaid;
  await expect.poll(lines).toBeGreaterThanOrEqual(before); // Lexend is wider: as many lines or more
  expect([...new Set(asked)]).toEqual(["Caveat", "Lexend"]);
});

test("S11h: the notebook fills the window, the controls float in pills, a pause shows its card", async ({ page }) => {
  await open(page, "/lecon/cone-cahier?vitesse=3"); // S13n: shorter beats, still playing after 4 s
  // edge to edge: no bars, no 16:9 frame; the view has the window's proportions
  const box = (await frame(page).boundingBox())!;
  expect(box).toMatchObject({ x: 0, y: 0, width: 1280, height: 720 });
  const vb = ((await board(page).getAttribute("viewBox")) ?? "").split(" ").map(Number);
  expect(vb[2] / vb[3]).toBeCloseTo(1280 / 720, 2);
  await expect(page.locator(".lesson")).toHaveAttribute("data-layout", "plein");
  await expect(page.locator(".lesson-frame[data-started]")).toBeVisible({ timeout: 60_000 }); // starts by itself
  // the pills: back, title and step at the top left; speed, voice, settings… at the top right
  const left = page.locator(".chrome-pill.top-left");
  const right = page.locator(".chrome-pill.top-right");
  await expect(left.getByRole("link", { name: "Retour à l'accueil" })).toBeVisible();
  await expect(right.getByLabel("Vitesse")).toBeVisible();
  // C1: the voice and the settings are in the menu « ⋯ » of the same pill; Escape closes it
  await expect(right.locator('[data-action="voice"]')).toBeHidden();
  await openMore(page);
  await expect(right.locator('[data-action="voice"]')).toBeVisible();
  await expect(right.getByRole("button", { name: "Réglages" })).toBeVisible();
  await page.keyboard.press("Escape");
  await expect(page.getByTestId("more-menu")).toBeHidden();
  await expect(right.locator('[data-action="more"]')).toBeFocused();
  await expect(right.locator('[data-action="end-lesson"]')).toBeVisible();
  await expect(page.locator(".gribou")).toHaveCount(1); // SG1: there; G2: small at rest in its corner
  await expect(page.locator('.gribou[data-out="1"][data-size="petit"]')).toBeVisible();
  const play = (await page.locator(".chrome-pill.bottom-right").boundingBox())!;
  expect(play.x + play.width).toBeGreaterThan(1200); // bottom right
  expect(play.y + play.height).toBeGreaterThan(680);
  // a pause: the card in the middle, « Reprendre » plays on
  await playUntil(page, async (p) => (await frame(p).getAttribute("data-status")) === "playing");
  await page.locator('[data-action="play"]').click();
  const card = page.getByTestId("pause-card");
  await expect(card).toBeVisible();
  await expect(card).toContainText("On s'y remet ?");
  await page.screenshot({ path: "e2e/captures/plein-pause.png" });
  await card.locator('[data-action="resume-pause"]').click();
  await expect(card).toHaveCount(0);
  await expect(frame(page)).toHaveAttribute("data-status", /playing|waiting|loading/);
  // after a few seconds without a gesture the pills grow quieter, never gone
  await page.mouse.move(640, 300);
  await playUntil(page, async (p) => (await p.locator(".lesson").getAttribute("data-chrome")) === "quiet");
  await expect(page.locator(".lesson")).toHaveAttribute("data-chrome", "quiet");
  await expect(left).toBeVisible();
  await page.mouse.move(600, 320); // awake again for the capture
  await playUntil(page, async (p) => (await segOf(p)) >= 4);
  await page.waitForTimeout(800);
  await page.screenshot({ path: "../docs/retours/S11h/ordinateur.png" });
  // « Terminer la leçon »
  await right.locator('[data-action="end-lesson"]').click();
  await expect(frame(page)).toHaveAttribute("data-status", "ended");
});

test("S11h: a phone in landscape: compact pills, the secondary commands in the settings", async ({ browser }) => {
  const context = await browser.newContext({ viewport: { width: 844, height: 390 }, hasTouch: true, isMobile: true, deviceScaleFactor: 2 });
  const page = await context.newPage();
  await open(page);
  expect((await frame(page).boundingBox())!).toMatchObject({ width: 844, height: 390 });
  await expect(page.locator(".lesson-frame[data-started]")).toBeVisible({ timeout: 60_000 }); // starts by itself
  await playUntil(page, async (p) => (await segOf(p)) >= 4);
  await page.locator(".lesson").tap({ position: { x: 420, y: 200 } }); // the pills awake
  await page.waitForTimeout(800);
  await page.screenshot({ path: "../docs/retours/S11h/telephone.png" });
  await expect(page.getByRole("button", { name: "Historique" })).toBeHidden();
  await openMore(page);
  await page.getByRole("button", { name: "Réglages" }).click();
  await page.locator('[data-action="open-history"]').click();
  await expect(page.locator(".panel.history")).toBeVisible();
  await context.close();
});
