// R42 (essai du 15/12, points 1 and 2): the delays of a live lesson, measured with the real
// delays of the model replayed by the fake API (no model called): the plan and step 1 after 4 s,
// each next step 15 s after it is asked (R42_DELAI_MS: 12-15 s measured, more with a refusal or
// a slow voice), the take-up of a wrong answer 3 s more; the student thinks 8 s.
// Production build, one tab in front: `PW_PROD=1 npx playwright test e2e/r42-delais.spec.ts`.
// The figures are printed (`R42 délais`), then checked:
// - click → first word (programme), click → first word of step 1 (as the API logs them);
// - each wait between two steps (« Je prépare la suite… »), after an answer too;
// - the next step is asked as soon as a step starts (written while it plays).
import { expect, test, type Page } from "@playwright/test";

import { begin, calls, fakeFil, reservoir } from "./fil-fake";

const frame = (page: Page) => page.locator(".lesson-frame");
type Tick = { t: number; step: string; status: string };

/** Each change of the step played or of the player's status, with its time (ms since the page
 * was opened: the click on the launch page). */
async function watch(page: Page): Promise<void> {
  await page.addInitScript(() => {
    const w = window as unknown as { __ticks: Tick[] };
    w.__ticks = [];
    let last = "";
    setInterval(() => {
      const f = document.querySelector(".lesson-frame");
      if (!f) return;
      const step = f.getAttribute("data-step") ?? "";
      const status = f.getAttribute("data-status") ?? "";
      if (`${step}|${status}` === last) return;
      last = `${step}|${status}`;
      w.__ticks.push({ t: Math.round(performance.now()), step, status });
    }, 50);
    // the long frames (Chrome): when, how long, and the longest script in them
    const frames: { t: number; ms: number; by: string }[] = [];
    (window as unknown as { __long: typeof frames }).__long = frames;
    try {
      new PerformanceObserver((list) => {
        for (const e of list.getEntries() as (PerformanceEntry & { scripts?: { duration: number; invoker?: string; sourceURL?: string }[] })[]) {
          if (e.duration < 200) continue;
          const top = [...(e.scripts ?? [])].sort((a, b) => b.duration - a.duration)[0];
          frames.push({ t: Math.round(e.startTime), ms: Math.round(e.duration), by: top ? `${top.invoker ?? ""} ${Math.round(top.duration)}` : "" });
        }
      }).observe({ type: "long-animation-frame", buffered: true });
    } catch {
      // not Chrome
    }
  });
}

/** The waits of the student between two steps: each run of « loading » after step 1 started,
 * named by the step that ends before it. */
function waits(ticks: Tick[]): { after: string; ms: number }[] {
  const out: { after: string; ms: number }[] = [];
  const s1 = ticks.findIndex((k) => k.step === "s1" && k.status === "playing");
  let from: number | null = null;
  for (const k of ticks.slice(Math.max(s1, 0))) {
    if (k.status === "loading" && from === null) from = k.t;
    if (k.status !== "loading" && from !== null) {
      out.push({ after: k.step, ms: k.t - from });
      from = null;
    }
  }
  return out;
}

test("R42: the next step is written while a step plays; no long wait between steps", async ({ page }) => {
  test.setTimeout(400_000);
  await watch(page);
  const delay = Number(process.env.R42_DELAI_MS) || 15_000;
  await fakeFil(page, { raw: await reservoir(page), planDelay: 4000, stepDelay: delay, suiteAgain: 3000 });
  await page.goto("/lecon/nouvelle?enonce=" + encodeURIComponent("Un réservoir conique se remplit…") + "&vitesse=1");
  await expect(frame(page)).toBeVisible({ timeout: 60_000 });
  await begin(page);
  // the question of s3: a wrong choice (the prepared step is kept, the take-up added: 3 s)
  await expect(frame(page)).toHaveAttribute("data-status", "waiting", { timeout: 240_000 });
  await expect(frame(page)).toHaveAttribute("data-step", "s3");
  await page.waitForTimeout(8000); // the student thinks
  const answeredAt = await page.evaluate(() => performance.now());
  await page.locator(".lesson-frame [data-choice='0']").click();
  await expect(frame(page)).toHaveAttribute("data-step", "s4", { timeout: 120_000 });
  await expect(frame(page)).toHaveAttribute("data-status", "playing", { timeout: 60_000 });

  const ticks = await page.evaluate(() => (window as unknown as { __ticks: Tick[] }).__ticks);
  const all = await calls(page);
  const seen = Object.fromEntries(all.filter((c) => c.kind === "start" && typeof c.quoi === "string").map((c) => [c.quoi, c.depuis_ms]));
  const startOf = (id: string) => ticks.find((k) => k.step === id && k.status === "playing")?.t ?? NaN;
  const suiteAt = await page.evaluate(() => (window as unknown as { __suiteAt?: Record<string, number> }).__suiteAt ?? {});
  const gaps = waits(ticks);
  const s4 = startOf("s4");
  const figures = {
    mot_ms: seen.mot,
    etape1_ms: seen.etape1,
    attentes: gaps,
    reponse_vers_s4_ms: Math.round(s4 - answeredAt),
    demande_apres_debut_ms: Object.fromEntries(["s1", "s2", "s3"].map((id) => [id, Math.round((suiteAt[id] ?? NaN) - startOf(id))])),
    // the margin: how long the next step was ready before it was needed (what a refusal, a slow
    // voice or a busy provider can take before the student waits)
    marge_ms: Object.fromEntries(["s1", "s2"].map((id, i) => [id, Math.round(startOf(["s2", "s3"][i]) - ((suiteAt[id] ?? NaN) + delay))])),
  };
  console.log(`R42 délais ${JSON.stringify(figures)}`);
  const long = await page.evaluate(() => (window as unknown as { __long: unknown[] }).__long);
  console.log(`R42 images longues ${JSON.stringify(long)}`);
  console.log(`R42 suivi ${ticks.map((k) => `${k.t}:${k.step}:${k.status}`).join(" ")}`);

  // the next step asked as soon as a step starts (S13e asked it 15 s before its end)
  for (const id of ["s1", "s2", "s3"]) expect(figures.demande_apres_debut_ms[id]).toBeLessThan(3000);
  // no « Je prépare la suite » of 15 s: every wait between two steps under 2.5 s
  for (const g of gaps) expect(g.ms, `wait after ${g.after}`).toBeLessThan(2500);
  // click → first word under 8 s
  expect(seen.mot).toBeLessThan(8000);
});
