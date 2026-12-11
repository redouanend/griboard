// T4 (docs/recherche/tableau-design.md, sections 2 and 4): the board in four named zones
// (`fil`, `visuel`, `programme`, `aparte`), a step that no longer fits opens a blank zone and the
// camera glides there; the pen at the end of the stroke being written, the karaoke subtitle,
// the wrong choice circled in red and the right one in green; no frame longer than 200 ms.
// A capture of each zone. Lesson « au fil » simulated (no model, no voice).
// Run alone: `npx playwright test e2e/t4-zones.spec.ts`.
import { expect, test, type Page } from "@playwright/test";

import { begin, fakeFil, type Raw } from "./fil-fake";

const frame = (page: Page) => page.locator(".lesson-frame");
const board = ".lesson-frame > svg.board";

test.use({ viewport: { width: 1280, height: 720 }, colorScheme: "light" });

const LONG = "Une ligne assez longue pour occuper une bonne part de la colonne de gauche du tableau.";
const say = (s: string, ...acts: unknown[]) => ({ say: s, do: acts });
const draw = (el: Record<string, unknown>) => ({ do: "draw", el });
const text = (id: string, t: string, more: Record<string, unknown> = {}) => draw({ type: "text", id, text: t, ...more });

function lesson(): Raw {
  const plan = [
    { id: "s1", title: "Les quatre zones", kind: "explain", dur: 30 },
    { id: "s2", title: "Une étape longue", kind: "explain", dur: 40 },
    { id: "s3", title: "À toi", kind: "question", dur: 30 },
  ];
  const header = { version: 1, lang: "fr", layout: "cahier", title: "Le tableau en zones", mode: "notion", quatre_zones: true, plan };
  const s1 = {
    id: "s1",
    kind: "explain",
    beats: [
      say("On commence par l'idée clé, écrite à gauche, dans le fil de la leçon.", { do: "section", title: "1. Les quatre zones" }, text("t_fil", "**Idée clé :** le fil de la leçon s'écrit à gauche.")),
      say("Et au centre, le dessin qui va avec.", draw({ type: "figure", id: "f_vis", w: 400, h: 280, with: "t_fil", items: [
        { type: "axes", id: "ax", x: 50, y: 20, w: 320, h: 220, xr: [0, 4], yr: [0, 4], xlabel: "temps", ylabel: "distance" },
        { type: "circle", id: "pt", cx: 210, cy: 130, r: 10 },
      ] })),
      say("Une remarque à garder sous les yeux, à droite.", text("t_ap", "Rappel : vitesse = distance / temps.", { zone: "aparte" })),
    ],
  };
  const s2 = {
    id: "s2",
    kind: "explain",
    beats: [
      say("Une étape longue, qui ne tient plus sur l'écran.", { do: "section", title: "2. Une étape longue" }, text("t_l0", LONG), text("t_l1", LONG)),
      say("Elle continue encore un peu.", text("t_l2", LONG), text("t_l3", LONG)),
      say("Et encore.", text("t_l4", LONG), text("t_l5", LONG)),
    ],
  };
  const s3 = {
    id: "s3",
    kind: "question",
    beats: [say("À toi maintenant.", { do: "section", title: "3. À toi" }, text("t_q", "Une voiture fait 100 km en 2 h."))],
    question: {
      ask: "Quelle est sa vitesse moyenne ?",
      answer: { type: "choice", index: 1 },
      choices: ["200 km/h", "50 km/h", "102 km/h"],
      hints: ["Distance divisée par le temps."],
      solution: [say("Cent divisé par deux : cinquante.", text("t_sol", "100 / 2 = 50 km/h"))],
    },
  };
  return { header, steps: [s1, s2, s3] } as unknown as Raw;
}

/** Records the gap between frames while the lesson plays (the longest is the longest freeze). */
async function watchFrames(page: Page) {
  await page.addInitScript(() => {
    const frames: number[] = [];
    const w = window as unknown as { __frames: number[]; __pen: number; __said: number };
    w.__frames = frames;
    w.__pen = 0; // frames where the pen shows, at the end of a stroke being written
    w.__said = 0; // frames where the subtitle has words said and words still to say
    let last = -1;
    const tick = (t: number) => {
      // a gap counts while the lesson plays, outside the test's own captures (they stop frames)
      const playing = document.querySelector(".lesson-frame")?.getAttribute("data-status") === "playing";
      const shooting = (window as unknown as { __shooting?: boolean }).__shooting;
      if (playing && !shooting && last >= 0) frames.push(t - last);
      last = playing && !shooting ? t : -1;
      if (frames.length > 20_000) frames.splice(0, 10_000);
      const pen = document.querySelector(".lesson-frame > svg.board [data-pen]");
      if (pen?.getAttribute("visibility") === "visible" && document.querySelector(".lesson-frame > svg.board [data-tip]")) w.__pen++;
      const sub = document.querySelector('[data-testid="subtitle"]');
      if (sub && sub.querySelector(".w.said") && sub.querySelector(".w:not(.said)")) w.__said++;
      requestAnimationFrame(tick);
    };
    requestAnimationFrame(tick);
  });
}

/** A capture: the frames it stops are not counted as a freeze of the lesson. */
async function shoot(page: Page, take: () => Promise<unknown>) {
  await page.evaluate(() => ((window as unknown as { __shooting: boolean }).__shooting = true));
  await take();
  await page.evaluate(() => ((window as unknown as { __shooting: boolean }).__shooting = false));
}

test("T4: four zones, a blank zone, the pen, the karaoke, red and green, no freeze", async ({ page }, info) => {
  await watchFrames(page);
  await fakeFil(page, { raw: lesson(), voice: 1, verdicts: [{ verdict: "faux", by: "code", missing: "", relance: "" }] });
  await page.goto("/lecon/nouvelle?enonce=x&vitesse=2");
  await expect(frame(page)).toBeVisible({ timeout: 60_000 });
  await begin(page);
  await expect(frame(page)).toHaveAttribute("data-step", "s1", { timeout: 60_000 });

  // the four zones, from the header
  const zones = await page.evaluate(() => (window as unknown as { __cahier: { zones: () => Record<string, number[]> | null } }).__cahier.zones());
  expect(zones && Object.keys(zones)).toEqual(["fil", "visuel", "programme", "aparte"]);
  const [fx, , fw] = zones!.fil;
  expect(fw / 1600).toBeGreaterThan(0.33);
  expect(zones!.visuel[0]).toBeGreaterThan(fx + fw);
  expect(zones!.aparte[1]).toBeGreaterThanOrEqual(zones!.programme[1] + zones!.programme[3]);

  // each zone written, then captured
  const shots: [string, string][] = [["fil", "t_fil"], ["visuel", "f_vis"], ["programme", "g_prog"], ["aparte", "t_ap"]];
  for (const [zone, id] of shots) {
    // a figure: its drawings (in its own frame); its place: the blocks laid out by the API
    const el = page.locator(`${board} ${id === "f_vis" ? '[data-in="f_vis"]' : `[data-el="${id}"]`}`).first();
    await expect(el).toBeVisible({ timeout: 60_000 });
    const b = await page.evaluate(([id, sel]) => {
      const blocks = (window as unknown as { __cahier: { blocks: () => { id: string; box: number[] }[] } }).__cahier.blocks();
      const k = blocks.find((x) => x.id === id);
      if (k) return { x: k.box[0], width: k.box[2] };
      const r = (document.querySelector(sel) as SVGGraphicsElement).getBBox();
      return { x: r.x, width: r.width };
    }, [id, `${board} [data-el="${id}"]`] as const);
    const [zx, , zw] = zones![zone];
    expect(b.x).toBeGreaterThanOrEqual(zx - 1);
    expect(b.x + b.width).toBeLessThanOrEqual(zx + zw + 40); // a card's own padding
    await shoot(page, () => el.screenshot({ path: info.outputPath(`zone-${zone}.png`) }));
  }

  // a step that no longer fits: a blank zone, the camera glides to its top
  const blanks = await page.evaluate(() => (window as unknown as { __cahier: { vierges: () => { step: string; y: number }[] } }).__cahier.vierges());
  expect(blanks.length).toBeGreaterThan(0);
  const top = blanks[0].y;
  await expect(frame(page)).toHaveAttribute("data-step", blanks[0].step, { timeout: 60_000 });
  await expect.poll(async () => {
    const vb = await page.evaluate((s) => document.querySelector(s)?.getAttribute("viewBox") ?? "", board);
    return Number(vb.split(" ")[1]);
  }, { timeout: 10_000 }).toBeGreaterThan(top - 200);
  await shoot(page, () => page.screenshot({ path: info.outputPath("zone-vierge.png") }));

  // the choice question: a wrong choice, circled in red; the right one in green
  await expect(frame(page)).toHaveAttribute("data-step", "s3", { timeout: 60_000 });
  const chip = page.locator(`${board} [data-choice="0"]`);
  await expect(chip).toBeVisible({ timeout: 60_000 });
  await expect(frame(page)).toHaveAttribute("data-status", "waiting", { timeout: 30_000 });
  await chip.click();
  const red = page.locator(`${board} [data-verdict="faux"][data-verdict-choice="0"]`);
  const green = page.locator(`${board} [data-verdict="juste"][data-verdict-choice="1"]`);
  await expect(red).toHaveCount(1, { timeout: 10_000 });
  await expect(green).toHaveCount(1);
  expect(await red.getAttribute("stroke")).toBe("#D2553F");
  expect(await green.getAttribute("stroke")).toBe("#2E9E5B");
  await page.locator(`${board} [data-el]`).filter({ has: page.locator("[data-choice]") }).first().screenshot({ path: info.outputPath("choix.png") });

  // the pen showed at the end of the strokes; the subtitle had words said and words to say
  const seen = await page.evaluate(() => {
    const w = window as unknown as { __frames: number[]; __pen: number; __said: number };
    const gaps = w.__frames;
    return { pen: w.__pen, said: w.__said, worst: Math.max(...gaps), n: gaps.length };
  });
  expect(seen.pen).toBeGreaterThan(0);
  expect(seen.said).toBeGreaterThan(0);
  console.log(`T4 frames: ${seen.n}, longest ${seen.worst.toFixed(0)} ms`);
  expect(seen.worst).toBeLessThan(200);
});

test("T4: the karaoke subtitle: the words said in black, the rest in grey", async ({ page }) => {
  await fakeFil(page, { raw: lesson(), voice: 2 });
  await page.goto("/lecon/nouvelle?enonce=x&vitesse=1");
  await expect(frame(page)).toBeVisible({ timeout: 60_000 });
  await begin(page);
  const sub = page.getByTestId("subtitle");
  await expect(sub.locator(".w.said").first()).toBeVisible({ timeout: 60_000 });
  await expect(sub.locator(".w:not(.said)").first()).toBeVisible({ timeout: 10_000 });
  const [said, next] = await Promise.all([
    sub.locator(".w.said").first().evaluate((n) => getComputedStyle(n).color),
    sub.locator(".w:not(.said)").first().evaluate((n) => getComputedStyle(n).color),
  ]);
  const lum = (c: string) => {
    const [r, g, b] = (c.match(/\d+/g) ?? []).map(Number);
    return 0.2126 * r + 0.7152 * g + 0.0722 * b;
  };
  expect(lum(said)).toBeLessThan(60); // near black
  expect(lum(next)).toBeGreaterThan(lum(said) + 40); // grey
});
