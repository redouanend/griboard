// T1 (simulated acceptance test): the notion of the trial of 15/12, « La circulation du sang
// (5e) » in « Je participe », played by the reader from the final scenario the API made with a
// scripted model that returned the defects of the trial (`api/tests/test_t1_recette.py` writes
// `src/lib/lesson/__fixtures__/t1-circulation-sang.json`). The API of the lesson « au fil » is
// simulated in the browser (fil-fake.ts) with a real delay for each step; the layout and the
// camera come from the real API (`/scenario/preparer`). No model called.
// Production build, one file: `PW_PROD=1 npx playwright test e2e/t1-recette.spec.ts`.
// Checked (points 3, 11 and 2 of `docs/retours/essai-1512/RETOURS-CLAUDE.md`):
// - the stamp of the verdict on the card after each typed answer, read before the lesson goes on;
// - the camera never leaves a text of the step cut by the side of the screen;
// - no wait « Je prépare la suite » over 1 s between two steps.
import { readFileSync } from "node:fs";
import { join } from "node:path";

import { expect, test, type Page } from "@playwright/test";

import { begin, calls, fakeFil, type Raw } from "./fil-fake";

type Fixture = { enonce: string; reponses: Record<string, string>; scenario: Raw };
const fixture = JSON.parse(readFileSync(join(__dirname, "../src/lib/lesson/__fixtures__/t1-circulation-sang.json"), "utf8")) as Fixture;
const STEP_DELAY_MS = Number(process.env.T1_DELAI_MS) || 5000; // a step written by the model
const WAIT_MAX_MS = 1000;
const CUT_MAX_MS = 1500; // a camera move (0.8 s) may cross a text; a text cut longer is a framing

const frame = (page: Page) => page.locator(".lesson-frame");
const bar = (page: Page) => page.getByTestId("answer-bar");
type Tick = { t: number; step: string; status: string };
type Cut = { t: number; step: string; id: string; side: "left" | "right" };

/** The texts of each step written outside its figures (the blocks of the left column). */
function textsByStep(raw: Raw): Record<string, string[]> {
  const out: Record<string, string[]> = {};
  for (const step of raw.steps as unknown as { id: string; beats: { do?: { do: string; el?: { type: string; id: string; in?: string } }[] }[] }[]) {
    out[step.id] = step.beats.flatMap((b) => (b.do ?? []).filter((a) => a.do === "draw" && a.el && ["text", "math"].includes(a.el.type) && !a.el.in).map((a) => a.el!.id));
  }
  return out;
}

/** Records, every 100 ms: the step played and the status (the waits), and each text of the step
 * played that the board shows cut by its left or right side. */
async function watch(page: Page, texts: Record<string, string[]>): Promise<void> {
  await page.addInitScript((texts: Record<string, string[]>) => {
    const w = window as unknown as { __ticks: Tick[]; __cuts: Cut[]; __seen: Record<string, number> };
    w.__ticks = [];
    w.__cuts = [];
    w.__seen = {}; // step -> samples with one of its texts on screen (the proof that the check looks)
    let last = "";
    setInterval(() => {
      const f = document.querySelector(".lesson-frame");
      if (!f) return;
      const step = f.getAttribute("data-step") ?? "";
      const status = f.getAttribute("data-status") ?? "";
      const t = Math.round(performance.now());
      if (`${step}|${status}` !== last) {
        last = `${step}|${status}`;
        w.__ticks.push({ t, step, status });
      }
      const board = f.querySelector("svg.board")?.getBoundingClientRect();
      if (!board || status !== "playing") return;
      for (const id of texts[step] ?? []) {
        const el = f.querySelector(`svg.board [data-el="${CSS.escape(id)}"]`);
        const box = el?.getBoundingClientRect();
        if (!box || box.width < 4) continue;
        const inside = box.right > board.left + 4 && box.left < board.right - 4 && box.bottom > board.top + 4 && box.top < board.bottom - 4;
        if (!inside) continue; // not on screen at all: not cut
        w.__seen[step] = (w.__seen[step] ?? 0) + 1;
        if (box.left < board.left - 2) w.__cuts.push({ t, step, id, side: "left" });
        else if (box.right > board.right + 2) w.__cuts.push({ t, step, id, side: "right" });
      }
    }, 100);
  }, texts);
}

/** The waits of the student between two steps: each run of « loading » once step 1 plays. */
function waits(ticks: Tick[]): { before: string; ms: number }[] {
  const out: { before: string; ms: number }[] = [];
  const s1 = ticks.findIndex((k) => k.step === "s1" && k.status === "playing");
  let from: number | null = null;
  for (const k of ticks.slice(Math.max(s1, 0))) {
    if (k.status === "loading" && from === null) from = k.t;
    if (k.status !== "loading" && from !== null) {
      out.push({ before: k.step, ms: k.t - from });
      from = null;
    }
  }
  return out;
}

/** The longest time each text stayed cut (runs of samples 100 ms apart). */
function longestCuts(cuts: Cut[]): { id: string; step: string; side: string; ms: number }[] {
  const out: Record<string, { id: string; step: string; side: string; ms: number; from: number; last: number }> = {};
  for (const c of cuts) {
    const run = out[c.id];
    if (run && c.t - run.last < 350) {
      run.last = c.t;
      run.ms = Math.max(run.ms, c.t - run.from);
    } else out[c.id] = { id: c.id, step: c.step, side: c.side, ms: run?.ms ?? 0, from: c.t, last: c.t };
  }
  return Object.values(out).map(({ id, step, side, ms }) => ({ id, step, side, ms }));
}

test("T1: the notion of the trial: a stamp after each typed answer, no text cut by the camera, no wait between steps", async ({ page }) => {
  test.setTimeout(420_000);
  const raw = fixture.scenario;
  const asked = (raw.steps as { id: string; question?: unknown }[]).filter((s) => s.question).map((s) => s.id);
  expect(asked).toEqual(["s2", "s3", "s4"]); // Q12: a question from step 2
  await watch(page, textsByStep(raw));
  await fakeFil(page, { raw, planDelay: 1500, stepDelay: STEP_DELAY_MS });
  await page.goto("/lecon/nouvelle?enonce=" + encodeURIComponent(fixture.enonce) + "&vitesse=1");
  await expect(frame(page)).toBeVisible({ timeout: 60_000 });
  await begin(page);

  for (const id of asked) {
    // the question of the step: the student thinks, types the right answer
    await expect(frame(page)).toHaveAttribute("data-step", id, { timeout: 180_000 });
    await expect(frame(page)).toHaveAttribute("data-status", "waiting", { timeout: 180_000 });
    await page.waitForTimeout(1500);
    await bar(page).locator("input").fill(fixture.reponses[id]);
    await bar(page).locator('[data-action="send"]').click();
    // R43: the stamp on the card, with the expected value, still there 1 s later
    const mark = frame(page).locator('[data-answer-mark="juste"]').last();
    await expect(mark, `stamp after the answer at ${id}`).toBeVisible({ timeout: 10_000 });
    await expect(mark).toContainText("Bonne réponse");
    await page.waitForTimeout(1000);
    await expect(frame(page)).toHaveAttribute("data-step", id);
    await page.screenshot({ path: `e2e/captures/t1-verdict-${id}.png` });
  }
  // the last step (« À retenir ») plays to its end
  await expect(frame(page)).toHaveAttribute("data-step", "s5", { timeout: 180_000 });
  await expect(frame(page)).not.toHaveAttribute("data-status", "playing", { timeout: 180_000 });

  const ticks = await page.evaluate(() => (window as unknown as { __ticks: Tick[] }).__ticks);
  const cuts = longestCuts(await page.evaluate(() => (window as unknown as { __cuts: Cut[] }).__cuts));
  const seen = await page.evaluate(() => (window as unknown as { __seen: Record<string, number> }).__seen);
  const gaps = waits(ticks);
  const judged = (await calls(page)).filter((c) => c.kind === "reponse");
  console.log(`T1 attentes ${JSON.stringify(gaps)}`);
  console.log(`T1 textes coupés ${JSON.stringify(cuts)}`);
  console.log(`T1 suivi ${ticks.map((k) => `${k.t}:${k.step}:${k.status}`).join(" ")}`);

  expect(judged.map((c) => c.step)).toEqual(asked); // each question answered once, judged
  // R42: no « Je prépare la suite » over 1 s (the next step is written while a step plays)
  for (const g of gaps) expect(g.ms, `wait before ${g.before}`).toBeLessThan(WAIT_MAX_MS);
  // the texts of the steps 3 and 4 (point 11 of the trial) were on screen while they played
  for (const id of ["s3", "s4"]) expect(seen[id] ?? 0, `texts of ${id} watched`).toBeGreaterThan(20);
  // M5: the camera never rests on a view that cuts a text of the step by the side
  for (const c of cuts) expect(c.ms, `« ${c.id} » (${c.step}) cut on the ${c.side}`).toBeLessThan(CUT_MAX_MS);
});
