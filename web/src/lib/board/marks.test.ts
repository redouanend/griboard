// Notebook style and felt-pen marks (S08g): bold runs, marks geometry and state, rhythm, theme.
import { readFileSync } from "node:fs";
import { join } from "node:path";

import { describe, expect, it } from "vitest";

import { DEFAULT_SETTINGS, SETTINGS_KEY, loadSettings, saveSettings } from "@/lib/lesson/settings";
import type { Scenario } from "@/lib/scenario/types";

import { BOLD_FAKE, DEFAULT_FONT, FONTS, INK, textWidth } from "./fonts";
import { cornersOutside } from "./check";
import { texToSvg } from "./math";
import { LOOPS, PAD, TICK_MAX, annotationArrow, ellipsePath, fitLoops, fluoBand, loopExtent, loopStart, nearEdge, shares, tickBox, underlinePath, unionBox } from "./marks";
import { markKey, stateAt } from "./state";
import { beatWeights, buildLesson, type Action } from "./timing";
import { layoutRuns, plainText, prefixWidth, splitRuns } from "./text";

const examples = join(__dirname, "../../../../api/app/scenario/exemples");
const load = (name: string): Scenario => JSON.parse(readFileSync(join(examples, `${name}.json`), "utf8"));

describe("bold", () => {
  it("cuts a line at its bold marks, never inside a formula or a live value", () => {
    const runs = splitRuns("Le **volume** du $a**b$ et {{h}}", { h: 2 }, "fr");
    expect(runs.map((r) => [r.kind, r.text, r.bold])).toEqual([
      ["text", "Le ", false],
      ["text", "volume", true],
      ["text", " du ", false],
      ["tex", "a**b", false],
      ["text", " et 2", false],
    ]);
    expect(plainText("Le **volume** du $a**b$")).toBe("Le volume du $a**b$");
  });

  it("writes a whole element in bold, and a font without bold 4 % wider", () => {
    expect(splitRuns("un mot", {}, "fr", true)).toEqual([{ kind: "text", text: "un mot", bold: true }]);
    const shadows = FONTS.find((f) => !f.bold)!;
    expect(textWidth("mot", 32, shadows, true)).toBeCloseTo(textWidth("mot", 32, shadows) * BOLD_FAKE);
    const caveat = FONTS.find((f) => f.key === "Caveat")!;
    expect(textWidth("mot", 32, caveat, true)).toBeGreaterThan(textWidth("mot", 32, caveat));
  });

  it("measures where a piece of a line starts, bold marks left out", () => {
    const line = "Le **butane** et le butane.";
    const w = prefixWidth(line, 16, 32, DEFAULT_FONT, {}, "fr");
    expect(w).toBeCloseTo(layoutRuns("Le **butane** et le ", 32, DEFAULT_FONT, {}, "fr").w);
  });
});

describe("marks geometry", () => {
  const piece: [number, number, number, number] = [100, 200, 300, 50];

  it("draws an ellipse round the piece that does not quite close", () => {
    const d = ellipsePath(piece, 7);
    const pts = d.slice(1).split(" L").map((p) => p.split(" ").map(Number));
    const [first, last] = [pts[0], pts[pts.length - 1]];
    expect(Math.hypot(first[0] - last[0], first[1] - last[1])).toBeGreaterThan(4); // not closed
    const xs = pts.map((p) => p[0]);
    expect(Math.min(...xs)).toBeLessThan(100); // around the piece, a little beyond it
    const ext = loopExtent(piece, loopStart(piece));
    expect(Math.max(...xs)).toBeLessThan(ext[0] + ext[2]);
    expect(ellipsePath(piece, 7)).toBe(d); // the same mark is drawn the same way
  });

  it("underlines under the letters, rising a little", () => {
    const [m, q] = underlinePath(piece, 3).slice(1).split(" Q");
    const [, y0] = m.split(" ").map(Number);
    const y1 = Number(q.split(" ").pop());
    expect(y0).toBeGreaterThan(200 + 25);
    expect(y0).toBeLessThan(250);
    expect(y1).toBeLessThan(y0);
  });

  it("puts the fluo under the letters and the tick at the end of the last line", () => {
    const [x, y, w, h] = fluoBand(piece);
    expect([x, w]).toEqual([100 - PAD.mark[0], 300 + 2 * PAD.mark[0]]);
    expect(y).toBeGreaterThan(200);
    expect(y + h).toBeLessThan(250);
    const t = tickBox([piece, [100, 260, 120, 50]]);
    expect(t[0]).toBeGreaterThan(220);
    expect(t[2]).toBe(Math.min(TICK_MAX, 40));
    expect(unionBox([piece, [100, 260, 120, 50]])).toEqual([100, 200, 300, 110]);
  });

  it("traces several strokes one after the other", () => {
    expect(shares([100, 300], 0.5)).toEqual([1, 1 / 3]);
    expect(shares([100, 300], 0)).toEqual([0, 0]);
  });
});

describe("marks in the lesson", () => {
  const scenario = load("cone-cahier");
  const lesson = buildLesson(scenario);
  const all = new Set(scenario.steps.filter((s) => s.question).map((s) => s.id));
  const end = stateAt(scenario, lesson, { seg: lesson.length - 1, t: 1e6 }, all, undefined, true);

  it("keeps every mark of cone-cahier to the end, traced", () => {
    expect(end.marks.map((m) => m.act.do).sort()).toEqual(["box", "circle", "mark", "tick", "underline"]);
    expect(end.marks.every((m) => m.p === 1)).toBe(true);
    expect(end.marks.find((m) => m.act.do === "circle")!.key).toBe("circle|t_goal|$\\frac{dh}{dt}$|1");
  });

  it("a mark goes with its target", () => {
    const sc = {
      header: { ...scenario.header, plan: [{ id: "s1", title: "T", kind: "explain", dur: 10 }] },
      steps: [{
        id: "s1", kind: "explain",
        beats: [
          { say: "Un mot.", do: [{ do: "draw", el: { type: "text", id: "t", text: "Le butane." } }, { do: "circle", id: "t", text: "butane" }] },
          { say: "On l'efface.", do: [{ do: "erase", ids: ["t"] }] },
        ],
      }],
    } as unknown as Scenario;
    const ls = buildLesson(sc);
    const first = stateAt(sc, ls, { seg: 0, t: 99 }, new Set());
    expect(first.marks.map((m) => m.key)).toEqual([markKey({ do: "circle", id: "t", text: "butane" })]);
    expect(stateAt(sc, ls, { seg: 1, t: 99 }, new Set()).marks).toEqual([]);
  });

  it("gives each mark its time in the beat (as clock.py)", () => {
    const acts = ["circle", "underline", "mark", "box", "tick"].map((k) => ({ do: k, id: "t" }) as Action);
    expect(beatWeights(acts)).toEqual([0.6, 0.5, 0.6, 0.7, 0.3]);
  });
});

describe("notebook style", () => {
  it("writes in Caveat with a dark ink by default", () => {
    expect(DEFAULT_FONT.key).toBe("Caveat");
    expect(INK.light).toBe("#2B2B2B");
  });

  it("keeps the board light unless « Tableau sombre », and moves the old default font to Caveat", () => {
    const store = new Map<string, string>();
    const s = { getItem: (k: string) => store.get(k) ?? null, setItem: (k: string, v: string) => void store.set(k, v) };
    expect(DEFAULT_SETTINGS.darkBoard).toBe(false);
    store.set(SETTINGS_KEY, JSON.stringify({ font: "ShadowsIntoLightTwo", darkBoard: true }));
    expect(loadSettings(s)).toMatchObject({ font: "Caveat", darkBoard: true });
    saveSettings(s, { ...DEFAULT_SETTINGS, font: "ShadowsIntoLightTwo" });
    expect(loadSettings(s).font).toBe("ShadowsIntoLightTwo"); // chosen after S08g: kept
  });
});

describe("S13f: loops round their whole box", () => {
  const poly = (d: string) => d.slice(1).split(" L").map((p) => p.split(" ").map(Number) as [number, number]);
  const boxes: [number, number, number, number][] = [
    [100, 200, 40, 40], // a word
    [100, 200, 90, 30],
    [100, 200, 300, 50],
    [100, 200, 620, 90], // « h = ½ g t² donc t = √(2h/g) »
    [100, 200, 900, 40],
  ];

  it("contains the four corners at every level and every seed, close to the box", () => {
    for (const b of boxes)
      for (let level = 0; level < LOOPS.length; level++)
        for (const seed of [1, 7, 42, 999, 5000]) {
          const pts = poly(ellipsePath(b, seed, level)).slice(0, -3); // one turn
          expect(cornersOutside(b, pts), `${b} level ${level} seed ${seed}`).toEqual([]);
          const xs = pts.map((p) => p[0]);
          const ys = pts.map((p) => p[1]);
          const [ex, ey, ew, eh] = loopExtent(b, level);
          expect(Math.min(...xs)).toBeGreaterThanOrEqual(ex);
          expect(Math.max(...xs)).toBeLessThanOrEqual(ex + ew);
          expect(Math.min(...ys)).toBeGreaterThanOrEqual(ey);
          expect(Math.max(...ys)).toBeLessThanOrEqual(ey + eh);
        }
  });

  it("is a true ellipse with half-axes ≥ √2·w/2 on a short piece, a rounder one on a long formula", () => {
    expect(loopStart([0, 0, 40, 30])).toBe(0);
    const [, , ew, eh] = loopExtent([0, 0, 40, 30], 0);
    expect(ew).toBeGreaterThanOrEqual(40 * Math.SQRT2);
    expect(eh).toBeGreaterThanOrEqual(30 * Math.SQRT2);
    expect(loopStart([0, 0, 620, 90])).toBe(1);
    const wide = loopExtent([0, 0, 620, 90], 1);
    expect(wide[2] - 620).toBeLessThan(80); // ≈ 30 px each side, not 130 like a √2 ellipse
  });

  it("tightens two loops on neighbouring lines so that they do not touch", () => {
    const a: [number, number, number, number] = [100, 200, 620, 90];
    const b: [number, number, number, number] = [100, 330, 500, 60];
    const levels = fitLoops([a, b]);
    const [p, q] = [loopExtent(a, levels[0]), loopExtent(b, levels[1])];
    expect(p[1] + p[3]).toBeLessThanOrEqual(q[1]);
    expect(Math.max(...levels)).toBeGreaterThan(1);
    expect(fitLoops([a, [100, 800, 300, 50]])).toEqual([1, 1]); // far apart: unchanged
    // at the top of the paper, a loop tightens rather than leave it
    const top: [number, number, number, number] = [28, 28, 600, 110];
    const [lv] = fitLoops([top], [0, 0, 1600, Infinity]);
    expect(lv).toBeGreaterThan(1);
    expect(loopExtent(top, lv)[1]).toBeGreaterThanOrEqual(0);
  });

  it("measures the ink of a hand-drawn root, not only MathJax's box", () => {
    const svg = texToSvg("h = \frac{1}{2} g t^2 \text{ donc } t = \sqrt{\frac{2h}{g}}", true, "Caveat");
    expect(svg.ink).toBeDefined();
    const [x, y, w, h] = svg.ink!;
    expect(x).toBeLessThanOrEqual(0);
    expect(y).toBeLessThanOrEqual(0);
    expect(x + w).toBeGreaterThanOrEqual(svg.w - 1e-6);
    expect(y + h).toBeGreaterThanOrEqual(svg.h - 1e-6);
    expect(w).toBeLessThan(svg.w * 1.3);
  });
});

describe("M4: the arrow of a label moved away from a drawing", () => {
  it("ends on the side of the anchor that the label faces", () => {
    const box: [number, number, number, number] = [100, 200, 60, 20];
    expect(nearEdge(box, "below", 50)).toEqual([100, 149, 60, 1]);
    expect(nearEdge(box, "above", 50)).toEqual([100, 270, 60, 1]);
    expect(nearEdge(box, "right", 50)).toEqual([49, 200, 1, 20]);
    expect(nearEdge(box, "left", 50)).toEqual([210, 200, 1, 20]);
    const arrow = annotationArrow(box, nearEdge(box, "above", 60), 1);
    expect(arrow).not.toBeNull();
  });
});
