import { readFileSync } from "node:fs";
import { join } from "node:path";

import { describe, expect, it } from "vitest";

import type { Question, Scenario } from "@/lib/scenario/types";

import { fitShift, overflowBy } from "./check";
import { checkChoice } from "./qcm";
import { partProgress, shapeParts, type Part } from "./shapes";
import { stateAt } from "./state";
import { buildTracks } from "./vars";
import { FONTS, fitTitle } from "./text";
import {
  ACTIVE,
  MIN_BEAT,
  READING_CPS,
  actionWeight,
  beatDuration,
  buildLesson,
  nextSegment,
  splitBeat,
  type Action,
} from "./timing";

const examples = join(__dirname, "..", "..", "..", "..", "api", "app", "scenario", "exemples");
const load = (name: string): Scenario => JSON.parse(readFileSync(join(examples, `${name}.json`), "utf8"));

describe("rhythm", () => {
  it("a beat lasts as long as its sentence takes to read, never less than the minimum", () => {
    const say = "x".repeat(READING_CPS * 4);
    expect(beatDuration(say)).toBeCloseTo(4);
    expect(beatDuration("Oui.")).toBe(MIN_BEAT);
    expect(beatDuration("  a   b  ")).toBe(MIN_BEAT);
    expect(beatDuration(say, READING_CPS * 2)).toBeCloseTo(2);
  });

  it("actions share the beat in order, by weight; instant actions take no time", () => {
    const acts: Action[] = [
      { do: "draw", el: { type: "line", id: "a", x1: 0, y1: 0, x2: 10, y2: 0 } },
      { do: "set", var: "t", value: 2 },
      { do: "draw", fade: true, el: { type: "circle", id: "c", cx: 0, cy: 0, r: 5 } },
      { do: "erase", ids: ["a"] },
    ];
    const timed = splitBeat(acts, 10);
    const weights = acts.map(actionWeight);
    expect(weights).toEqual([1, 0, 0.5, 0.4]);
    expect(timed[0].t0).toBe(0);
    for (let i = 1; i < timed.length; i++) expect(timed[i].t0).toBeCloseTo(timed[i - 1].t1);
    expect(timed[1].t1 - timed[1].t0).toBe(0);
    expect(timed[3].t1).toBeCloseTo(10 * ACTIVE);
    expect((timed[0].t1 - timed[0].t0) / (timed[2].t1 - timed[2].t0)).toBeCloseTo(2);
  });

  it("a long text weighs more than a short one", () => {
    const text = (s: string): Action => ({ do: "draw", el: { type: "text", id: "t", text: s, at: { zone: "left" } } });
    expect(actionWeight(text("court"))).toBe(1);
    expect(actionWeight(text("x".repeat(96)))).toBe(4);
  });

  it("builds the lesson: beats, then the 'À toi' box, then the solution", () => {
    const cone = load("cone");
    const lesson = buildLesson(cone);
    const q = cone.steps.findIndex((s) => s.question);
    const kinds = lesson.filter((s) => s.step === q).map((s) => s.kind);
    expect(kinds).toEqual([
      ...cone.steps[q].beats.map(() => "beat"),
      "ask",
      ...cone.steps[q].question!.solution.map(() => "solution"),
    ]);
    const ask = lesson.findIndex((s) => s.kind === "ask");
    // without the solution asked, the next beat skips it
    expect(lesson[nextSegment(lesson, ask, new Set())].kind).toBe("beat");
    expect(lesson[nextSegment(lesson, ask, new Set([lesson[ask].stepId]))].kind).toBe("solution");
  });
});

describe("board state", () => {
  const cone = load("cone");
  const lesson = buildLesson(cone);

  it("reveals elements progressively, then fully", () => {
    const first = lesson[0];
    const mid = stateAt(cone, lesson, { seg: 0, t: first.acts[0].t1 / 2 }, new Set());
    expect(mid.els[0].draw).toBeCloseTo(0.5);
    const end = stateAt(cone, lesson, { seg: 0, t: first.dur }, new Set());
    expect(end.els.every((e) => e.draw === 1)).toBe(true);
    expect(end.say).toBe(first.say);
  });

  it("removes the 'À toi' box at the end of its step and keeps solution elements", () => {
    const ask = lesson.findIndex((s) => s.kind === "ask");
    const stepId = lesson[ask].stepId;
    const at = stateAt(cone, lesson, { seg: ask, t: 1 }, new Set());
    expect(at.els.some((e) => e.id === `ask:${stepId}`)).toBe(true);
    const after = nextSegment(lesson, ask, new Set());
    const later = stateAt(cone, lesson, { seg: after, t: 0 }, new Set());
    expect(later.els.some((e) => e.isAsk)).toBe(false);
  });

  it("removes the 'À toi' box of the last step once the lesson has ended", () => {
    const last = lesson.map((s) => s.kind).lastIndexOf("ask");
    const stepId = lesson[last].stepId;
    const end = { seg: last, t: lesson[last].dur };
    const waiting = stateAt(cone, lesson, end, new Set());
    expect(waiting.els.some((e) => e.id === `ask:${stepId}`)).toBe(true);
    const tracks = buildTracks(cone, lesson, new Set());
    const ended = stateAt(cone, lesson, end, new Set(), tracks, true);
    expect(ended.els.some((e) => e.isAsk)).toBe(false);
    expect(ended.els.length).toBe(waiting.els.length - 1);
  });

  it("draws a filled area of a plot under the plot's lines and curves", () => {
    const pont = structuredClone(load("pont"));
    const beat = pont.steps.flatMap((s) => s.beats).find((b) => b.do?.some((a) => a.do === "draw" && a.el.id === "m_tri"))!;
    const k = beat.do!.findIndex((a) => a.do === "draw" && a.el.id === "m_tri");
    beat.do!.splice(k, 0, { do: "draw", el: { type: "line", id: "zz", on: "ax_m", x1: 0, y1: 0, x2: 1, y2: 1 } });
    const lesson2 = buildLesson(pont);
    const shown = new Set(pont.steps.map((s) => s.id));
    const i = lesson2.findIndex((s) => s.acts.some((a) => a.act.do === "draw" && a.act.el.id === "m_tri"));
    const ids = stateAt(pont, lesson2, { seg: i, t: lesson2[i].dur }, shown).els.map((e) => e.id);
    expect(ids.indexOf("m_tri")).toBeGreaterThan(ids.indexOf("ax_m")); // above its axes
    expect(ids.indexOf("m_tri")).toBeLessThan(ids.indexOf("zz")); // under a line drawn before it
  });

  it("keeps a highlight band until the end of its step, not into the next one", () => {
    const shown = new Set(cone.steps.map((s) => s.id)); // solutions played too
    const i = lesson.findIndex((s) => s.acts.some((a) => a.act.do === "highlight"));
    const id = (lesson[i].acts.find((a) => a.act.do === "highlight")!.act as { id: string }).id;
    const step = lesson[i].step;
    const last = lesson.map((s) => s.step).lastIndexOf(step);
    const band = (seg: number, t: number, ended = false) =>
      stateAt(cone, lesson, { seg, t }, shown, buildTracks(cone, lesson, shown), ended).els.find(
        (e) => e.id === id,
      )?.hl;
    expect(band(i, lesson[i].dur)).not.toBeNull();
    expect(band(last, lesson[last].dur)).not.toBeNull(); // still there in the end-of-step pause
    if (last + 1 < lesson.length) expect(band(last + 1, 0)).toBeNull(); // next step: gone
    const final = lesson.length - 1; // the lesson's last band goes away when it ends
    const lastHl = lesson.findLastIndex((s) => s.acts.some((a) => a.act.do === "highlight"));
    if (lesson[lastHl].step === lesson[final].step) {
      const lastId = (lesson[lastHl].acts.findLast((a) => a.act.do === "highlight")!.act as { id: string }).id;
      const at = (ended: boolean) =>
        stateAt(cone, lesson, { seg: final, t: lesson[final].dur }, shown, undefined, ended).els.find(
          (e) => e.id === lastId,
        )?.hl;
      expect(at(false)).not.toBeNull();
      expect(at(true)).toBeNull();
    }
  });

  it("applies `set` to the variables, from their initial values", () => {
    const s3 = lesson.findIndex((s) => s.acts.some((a) => a.act.do === "set"));
    const set = lesson[s3].acts.find((a) => a.act.do === "set")!.act as { var: string; value: number };
    const before = stateAt(cone, lesson, { seg: 0, t: 0 }, new Set());
    expect(before.env[set.var]).toBe(cone.header.vars!.find((v) => v.name === set.var)!.init);
    const after = stateAt(cone, lesson, { seg: s3, t: lesson[s3].dur }, new Set());
    expect(after.env[set.var]).toBe(set.value);
  });

  it("shows the next board only, after a board change", () => {
    const pont = load("pont");
    const lesson2 = buildLesson(pont);
    const second = lesson2.findIndex((s, i) => i > 0 && pont.steps[s.step].board && s.index === 0 && s.kind === "beat");
    const st = stateAt(pont, lesson2, { seg: second, t: lesson2[second].dur }, new Set());
    expect(st.board).toBe(1);
    expect(st.els.every((e) => e.board === 1)).toBe(true);
  });
});

describe("drawings", () => {
  it("traces outlines first, then fills", () => {
    const parts = shapeParts({ type: "circle", id: "c", cx: 10, cy: 10, r: 5, fill: "#AED6F1" }, {}, () => undefined);
    expect(parts.map((p) => (p.fill ? "fill" : "stroke"))).toEqual(["stroke", "fill"]);
    expect(partProgress(parts, 0.4, false)).toEqual([0.5, 0]);
    expect(partProgress(parts, 1, false)).toEqual([1, 1]);
    expect(partProgress(parts, 0.3, true)).toEqual([0.3, 0.3]);
  });

  it("shares the tracing between parts by length", () => {
    const part = (len: number): Part => ({ d: "", len, stroke: "a", fill: null, width: 3, dash: false, fillOpacity: 1 });
    expect(partProgress([part(100), part(300)], 0.25, false)).toEqual([1, 0]);
    expect(partProgress([part(100), part(300)], 0.625, false)[1]).toBeCloseTo(0.5);
  });

  it("binds coordinates to expressions and to an axes", () => {
    const parts = shapeParts({ type: "line", id: "l", x1: "2 * a", y1: 0, x2: 10, y2: 0 }, { a: 3 }, () => undefined);
    expect(parts[0].d).toBe("M6 0L10 0");
    const ax = { type: "axes" as const, id: "ax", x: 100, y: 100, w: 200, h: 100, xr: [0, 10] as [number, number], yr: [0, 5] as [number, number] };
    const pt = shapeParts({ type: "point", id: "p", x: 5, y: 5, on: "ax" }, {}, () => ax);
    expect(pt[0].d.startsWith("M205 100")).toBe(true);
  });

  it("draws a dashed line or a line on a plot straight (no wobble), a sketch line hand-drawn", () => {
    const ax = { type: "axes" as const, id: "ax", x: 100, y: 100, w: 200, h: 100, xr: [0, 10] as [number, number], yr: [0, 5] as [number, number] };
    const get = () => ax;
    const tangent = shapeParts({ type: "line", id: "t", on: "ax", x1: 0, y1: 0, x2: 10, y2: 5 }, {}, get);
    const dashed = shapeParts({ type: "line", id: "d", x1: 0, y1: 0, x2: 10, y2: 0, dash: true }, {}, get);
    const sketch = shapeParts({ type: "line", id: "s", x1: 0, y1: 0, x2: 10, y2: 0 }, {}, get);
    expect(tangent[0].pts).toBeUndefined();
    expect(dashed[0].pts).toBeUndefined();
    expect(dashed[0].dash).toBe(true);
    expect(sketch[0].pts).toBeDefined();
  });
});

describe("questions", () => {
  const q: Question = {
    ask: "?",
    at: { zone: "left" },
    answer: { type: "choice", index: 1 },
    choices: ["a", "b", "c"],
    hints: ["h"],
    solution: [{ say: "s" }],
  };

  it("corrects a choice locally", () => {
    expect(checkChoice(q, 1)).toBe(true);
    expect(checkChoice(q, 0)).toBe(false);
    expect(checkChoice(q, 7)).toBe(false);
    expect(checkChoice({ ...q, answer: { type: "number", value: 2 }, choices: undefined }, 0)).toBeNull();
  });
});

describe("browser check of the boxes", () => {
  it("shifts a small overflow back into the planned box, reports a large one", () => {
    expect(fitShift({ x: 96, y: 10, w: 50, h: 20 }, [100, 0, 60, 40])).toEqual([4, 0]);
    expect(fitShift({ x: 100, y: 25, w: 50, h: 20 }, [100, 0, 60, 40])).toEqual([0, -5]);
    expect(fitShift({ x: 100, y: 0, w: 70, h: 20 }, [100, 0, 60, 40])).toBeNull();
    expect(overflowBy({ x: 100, y: 0, w: 70, h: 20 }, [100, 0, 60, 40])).toBe(10);
  });
});

describe("folded note title", () => {
  // without a canvas, textWidth counts half an em per character
  const font = FONTS[0];
  it("keeps a short title, shrinks a slightly long one, cuts a long one after a word", () => {
    expect(fitTitle("Formules", 152, 24, 19, font)).toEqual({ text: "Formules", px: 24 });
    const shrunk = fitTitle("Demi-équivalence", 152, 24, 19, font);
    expect(shrunk.text).toBe("Demi-équivalence");
    expect(shrunk.px).toBeGreaterThanOrEqual(19);
    expect(shrunk.px).toBeLessThan(24);
    expect(fitTitle("Données (choisies)", 152, 24, 19, font)).toEqual({ text: "Données…", px: 19 });
    expect(fitTitle("Anticonstitutionnellement", 152, 24, 19, font).text).toMatch(/^Anticonstitut.*…$/);
  });
});
