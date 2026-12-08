// Cahier layout in the player (S08e): rhythm, state (sections, strike, figures), camera, plan,
// pause and resume, generation delays.
import { readFileSync } from "node:fs";
import { join } from "node:path";

import { describe, expect, it } from "vitest";

import { clearResume, loadResume, parseDelay, planStates, saveResume } from "@/lib/lesson/cahier";
import type { Scenario } from "@/lib/scenario/types";

import {
  beatLabel, cameraAt, cameraShots, cameraTargets, figureGlides, figureMoves, LEAD, LOOK_LEAD, movedBox, moveOffset, leadsInto, mixView, moveDuration, placeOf, renderRange,
  STEP_BACK,
} from "./camera";
import type { Box, Cahier, Layout } from "./prepared";
import { stateAt } from "./state";
import { advance, beatWeights, buildLesson, splitBeat, type Action } from "./timing";

const examples = join(__dirname, "../../../../api/app/scenario/exemples");
const load = (name: string): Scenario => JSON.parse(readFileSync(join(examples, `${name}.json`), "utf8"));

const draw = (el: Record<string, unknown>, fade = false): Action => ({ do: "draw", el, ...(fade ? { fade } : {}) }) as unknown as Action;

describe("rhythm of a notebook beat", () => {
  it("shows a figure at once: its drawings share one fade", () => {
    const acts: Action[] = [
      draw({ type: "text", id: "t", text: "Un texte de vingt-quatre." }),
      draw({ type: "figure", id: "f", w: 300, h: 200 }),
      draw({ type: "circle", id: "c", cx: 10, cy: 10, r: 5, in: "f" }, true),
      draw({ type: "line", id: "l", x1: 0, y1: 0, x2: 9, y2: 9, in: "f" }, true),
      draw({ type: "text", id: "lb", text: "r", in: "f", at: { center: [5, 5] } }, true),
      { do: "strike", ids: ["t"] } as Action,
    ];
    expect(beatWeights(acts)).toEqual([1.0416666666666667, 0, 0.5, 0, 0, 0.5]);
    // SN2: without the staged build (less animation asked): one fade for the whole figure
    const [, frame, c, l, lb, strike] = splitBeat(acts, 10, false);
    expect(frame.t1).toBe(frame.t0);
    expect([l.t0, l.t1]).toEqual([c.t0, c.t1]);
    expect([lb.t0, lb.t1]).toEqual([c.t0, c.t1]);
    expect(strike.t0).toBeCloseTo(c.t1);
    // SN2: staged: the shapes first, then the label; the other actions keep their slots
    const staged = splitBeat(acts, 10);
    expect([staged[3].t0, staged[3].t1]).toEqual([staged[2].t0, staged[2].t1]);
    expect(staged[4].t0).toBeCloseTo(staged[2].t1);
    expect(staged[2].t0).toBe(c.t0);
    expect(staged[5]).toEqual(strike);
    expect(staged[0]).toEqual(splitBeat(acts, 10, false)[0]);
  });

  it("writes a section title like a text and a whole figure weighs one fade", () => {
    expect(beatWeights([{ do: "section", title: "1. Le réservoir" } as Action])).toEqual([1]);
    expect(beatWeights([draw({ type: "figure", id: "f", w: 9, h: 9, items: [{ type: "circle", id: "c" }] })])).toEqual([0.5]);
  });
});

describe("state of the notebook", () => {
  const scenario = load("cone-cahier");
  const lesson = buildLesson(scenario);
  const all = new Set(scenario.steps.filter((s) => s.question).map((s) => s.id));
  const end = stateAt(scenario, lesson, { seg: lesson.length - 1, t: 1e6 }, all, undefined, true);
  const ids = new Set(end.els.map((e) => e.id));

  it("writes the section titles as texts section:<step>:<k>", () => {
    const first = end.els.find((e) => e.id === "section:s1:0");
    expect(first?.el).toMatchObject({ type: "text", text: "1. Le réservoir", size: "l" });
    expect([...ids].filter((x) => x.startsWith("section:")).length).toBe(5);
  });

  it("keeps the struck text in place, struck", () => {
    const struck = end.els.filter((e) => e.strike > 0);
    expect(struck.length).toBeGreaterThan(0);
    expect(struck.every((e) => e.strike === 1)).toBe(true);
  });

  it("erasing a figure erases what is drawn in it", () => {
    const sc: Scenario = {
      header: { ...scenario.header, plan: [{ id: "s1", title: "T", kind: "explain", dur: 10 }] },
      steps: [{
        id: "s1", kind: "explain",
        beats: [
          { say: "Une figure.", do: [draw({ type: "figure", id: "f", w: 300, h: 200 }), draw({ type: "circle", id: "c", cx: 9, cy: 9, r: 5, in: "f" }, true)] },
          { say: "On l'efface.", do: [{ do: "erase", ids: ["f"] } as Action] },
        ],
      }],
    } as Scenario;
    const ls = buildLesson(sc);
    expect(stateAt(sc, ls, { seg: 0, t: 99 }, new Set()).els.map((e) => e.id)).toEqual(["f", "c"]);
    expect(stateAt(sc, ls, { seg: 1, t: 99 }, new Set()).els).toEqual([]);
  });
});

describe("camera", () => {
  const scenario = load("cone-cahier");
  const lesson = buildLesson(scenario);
  const cahier: Cahier = {
    height: 3000,
    columns: { text: [24, 920], figures: [976, 600], full: [24, 1552] },
    camera: [
      { step: "s1", beat: "beats[0]", focus: [24, 24, 900, 60], view: [0, 0, 1600, 900] },
      { step: "s2", beat: "beats[0]", focus: [24, 900, 900, 60], view: [0, 300, 1600, 900] },
      { step: "s3", beat: "question", focus: [24, 1200, 900, 200], view: [0, 600, 1600, 900] },
    ],
    blocks: [],
  };

  it("gives each segment the view of its beat, or keeps the previous one", () => {
    const t = cameraTargets(lesson, cahier);
    expect(t[0]).toEqual([0, 0, 1600, 900]);
    const s2 = lesson.findIndex((s) => s.stepId === "s2");
    expect(t[s2]).toEqual([0, 300, 1600, 900]);
    expect(t[s2 + 1]).toEqual([0, 300, 1600, 900]); // touches nothing new here: same view
    const ask = lesson.findIndex((s) => s.kind === "ask" && s.stepId === "s3");
    expect(beatLabel(lesson[ask])).toBe("question");
    expect(t[ask]).toEqual([0, 600, 1600, 900]);
  });

  it("moves softly, longer for a longer way, never a jump", () => {
    expect(moveDuration([0, 0, 1600, 900], [0, 0, 1600, 900])).toBe(0);
    const short = moveDuration([0, 0, 1600, 900], [0, 100, 1600, 900]);
    const long = moveDuration([0, 0, 1600, 900], [0, 2000, 1600, 900]);
    expect(short).toBeGreaterThan(0.5);
    expect(long).toBeGreaterThan(short);
    expect(long).toBeLessThanOrEqual(1.4);
    expect(mixView([0, 0, 1600, 900], [0, 1000, 1600, 900], 0.5)).toEqual([0, 500, 1600, 900]);
    expect(mixView([0, 0, 1600, 900], [0, 1000, 1600, 900], 0.1)[1]).toBeLessThan(100); // eased
  });

  it("renders a band around the view", () => {
    const [y0, y1] = renderRange([0, 1000, 1600, 900]);
    expect(y0).toBeLessThanOrEqual(100);
    expect(y1).toBeGreaterThanOrEqual(2800);
    expect(renderRange([0, 1010, 1600, 900])).toEqual(renderRange([0, 1000, 1600, 900])); // steps
  });
});

describe("livelier camera and figures that follow (S08f)", () => {
  const scenario = load("cone-cahier");
  const lesson = buildLesson(scenario);
  const v = (y: number): Box => [0, y, 1600, 900];
  const at = (step: string, beat: string) => lesson.findIndex((s) => s.stepId === step && beatLabel(s) === beat);
  const i1 = at("s1", "beats[1]");
  const i2 = at("s1", "beats[2]");
  const cahier = {
    height: 3000, columns: { text: [24, 920], figures: [976, 600], full: [24, 1552] }, blocks: [],
    camera: [
      { step: "s1", beat: "beats[0]", focus: v(0), view: v(0) },
      { step: "s1", beat: "beats[1]", focus: v(0), view: v(100) },
      { step: "s1", beat: "beats[2]", focus: v(0), view: v(200), overview: [-89, 0, 1778, 1000] },
    ],
  } as unknown as Cahier;
  const shots = cameraShots(lesson, cahier);

  it("moves to the next beat in the pause at the end of this one, after its actions", () => {
    const d = lesson[i1 - 1].dur;
    expect(leadsInto(lesson, i1 - 1)).toBe(true);
    expect(cameraAt(lesson, shots, i1 - 1, 0.5 * d)).toEqual(v(0));
    expect(cameraAt(lesson, shots, i1 - 1, d - LEAD / 2)).toEqual(v(100));
    expect(cameraAt(lesson, shots, i1 - 1, 0.84 * d)).toEqual(v(0)); // never before its actions end
    expect(placeOf(lesson, shots, i1 - 1, d)).toBe(i1);
  });

  it("S13n: no step back at the end of a section (only the final view of the lesson)", () => {
    const d = lesson[i2].dur;
    expect(cameraAt(lesson, shots, i2, 0.5 * d)).toEqual(v(200));
    expect(cameraAt(lesson, shots, i2, d - STEP_BACK / 2)).not.toEqual([-89, 0, 1778, 1000]);
    expect(leadsInto(lesson, at("s3", "question"))).toBe(false); // a question waits for the student
  });

  it("moves a figure from the beat that brings it, never before; in a row, reduced", () => {
    const layout = {
      boards: [], els: {
        cone: { kind: "figure", box: [976, 118, 600, 560], large: false, with: null,
          glides: [{ step: "s1", beat: "beats[2]", x: 24, y: 900, scale: 0.8 }], final: [24, 900, 480, 448], scale: 0.8 },
      },
    } as unknown as Layout;
    const g = figureGlides(lesson, layout);
    expect(figureMoves(g, i1)).toEqual({});
    const m = figureMoves(g, i2).cone;
    expect(m).toEqual({ x: 24, y: 900, s: 0.8 });
    expect(figureMoves(g, lesson.length - 1)).toEqual({ cone: m });
    expect(movedBox([976, 118, 600, 560], m)).toEqual([24, 900, 480, 448]);
    // the local frame is reduced from the figure's first place: its top-left corner lands on (x, y)
    const [tx, ty, sc] = moveOffset([976, 118, 600, 560], m);
    expect(tx + sc * 976).toBeCloseTo(24);
    expect(ty + sc * 118).toBeCloseTo(900);
  });
});

describe("the camera goes to see a far figure first (S08f2)", () => {
  const scenario = load("cone-cahier");
  const lesson = buildLesson(scenario);
  const v = (y: number): Box => [0, y, 1600, 900];
  const at = (step: string, beat: string) => lesson.findIndex((s) => s.stepId === step && beatLabel(s) === beat);
  const look: Box = [400, 0, 1143, 643];
  const mk = (beat: string) =>
    cameraShots(lesson, {
      height: 3000, columns: { text: [24, 920], figures: [976, 600], full: [24, 1552] }, blocks: [],
      camera: [
        { step: "s1", beat: "beats[0]", focus: v(0), view: v(0) },
        { step: "s1", beat, focus: v(0), view: v(300), look },
      ],
    } as unknown as Cahier);

  it("drawings in the figure before the text: the look holds until it is time to come down", () => {
    const i = at("s1", "beats[2]"); // draws in the cone, then writes t_goal
    const shots = mk("beats[2]");
    const until = shots[i].lookUntil!;
    expect(until).toBeGreaterThan(0);
    expect(cameraAt(lesson, shots, i, 0)).toEqual(look);
    expect(cameraAt(lesson, shots, i, until + 0.01)).toEqual(v(300));
    const write = lesson[i].acts.find((a) => a.act.do === "draw" && a.act.el.id === "t_goal")!.t0;
    expect(until + moveDuration(look, v(300))).toBeCloseTo(write); // on the text when it starts
  });

  it("the text comes first: the look is shown at the end of the beat before, then it comes down", () => {
    const i = at("s1", "beats[1]"); // writes t_dims first
    const shots = mk("beats[1]");
    expect(shots[i].lookUntil).toBe(0);
    const d = lesson[i - 1].dur;
    const back = moveDuration(look, v(300));
    expect(cameraAt(lesson, shots, i - 1, 0.5 * d)).toEqual(v(0));
    expect(cameraAt(lesson, shots, i - 1, d - back - 0.05)).toEqual(look);
    expect(cameraAt(lesson, shots, i - 1, d - back / 2)).toEqual(v(300));
    expect(cameraAt(lesson, shots, i, 0)).toEqual(v(300));
    expect(LOOK_LEAD).toBeGreaterThan(LEAD);
  });
});

describe("plan, pause and resume, delays", () => {
  const scenario = load("cone-cahier");
  const lesson = buildLesson(scenario);

  it("marks the current step and ticks the steps done", () => {
    const s3 = lesson.findIndex((s) => s.stepId === "s3");
    const states = planStates(scenario, lesson, s3, false);
    expect(states.slice(0, 4)).toEqual(["done", "done", "current", "todo"]);
    expect(planStates(scenario, lesson, lesson.length - 1, true).every((x) => x === "done")).toBe(true);
  });

  it("keeps the lesson for a later visit, and forgets a bad one", () => {
    const mem = new Map<string, string>();
    const storage = {
      getItem: (k: string) => mem.get(k) ?? null,
      setItem: (k: string, v: string) => void mem.set(k, v),
      removeItem: (k: string) => void mem.delete(k),
    };
    expect(loadResume(storage, "cone-cahier", lesson.length)).toBeNull();
    saveResume(storage, "cone-cahier", { seg: 5, shown: ["s3"], decided: ["s3"], at: 1 });
    expect(loadResume(storage, "cone-cahier", lesson.length)).toEqual({ seg: 5, shown: ["s3"], decided: ["s3"], at: 1 });
    expect(loadResume(storage, "cone-cahier", 4)).toBeNull(); // out of the lesson
    clearResume(storage, "cone-cahier");
    expect(loadResume(storage, "cone-cahier", lesson.length)).toBeNull();
    mem.set("griboard.reprise.x", "{oops");
    expect(loadResume(storage, "x", 10)).toBeNull();
    const refusing = { setItem: () => { throw new Error("quota"); } };
    expect(() => saveResume(refusing, "x", { seg: 1, shown: [], decided: [], at: 0 })).not.toThrow();
  });

  it("reads the simulated delays", () => {
    expect(parseDelay("temps:6:3000")).toEqual({ kind: "temps", from: 6, ms: 3000 });
    expect(parseDelay("figure:graphe:2500")).toEqual({ kind: "figure", id: "graphe", ms: 2500 });
    expect(parseDelay("temps:0:10")).toBeNull();
    expect(parseDelay("autre")).toBeNull();
    expect(parseDelay(null)).toBeNull();
  });

  it("waits at the end of the last beat generated, then goes on", () => {
    const rules = { shown: new Set<string>(), decided: new Set<string>(), ready: 2 };
    const a = advance(lesson, { seg: 1, t: 0 }, 1e3, rules);
    expect(a.stop).toBe("gen");
    expect(a.pos).toEqual({ seg: 1, t: lesson[1].dur });
    const b = advance(lesson, a.pos, 0.1, { ...rules, ready: lesson.length });
    expect(b.stop).toBeNull();
    expect(b.pos.seg).toBe(2);
  });

  it("live generation: the last segment received waits for the next step, the end ends", () => {
    const rules = { shown: new Set<string>(), decided: new Set<string>(), ready: lesson.length };
    const last = lesson.length - 1;
    const a = advance(lesson, { seg: last, t: 0 }, 1e3, rules);
    expect(a.stop).toBe("gen");
    expect(a.pos).toEqual({ seg: last, t: lesson[last].dur });
    expect(advance(lesson, a.pos, 0.1, { ...rules, ready: undefined }).stop).toBe("end");
  });

  it("S13zc: the end of an annex page waits for « On reprend ? », even before the next step or after the end", () => {
    const last = lesson.length - 1;
    const page = lesson[last].stepId;
    const rules = { shown: new Set<string>(), decided: new Set<string>(), pauseAtStepEnd: (id: string) => id === page };
    const end = advance(lesson, { seg: last, t: 0 }, 1e3, rules);
    expect(end.stop).toBe("step");
    expect(end.pos).toEqual({ seg: last, t: lesson[last].dur });
    expect(advance(lesson, { seg: last, t: 0 }, 1e3, { ...rules, ready: lesson.length }).stop).toBe("step");
    // the page closed (« On reprend »): the lesson ends; step by step (true) never pauses at the end
    expect(advance(lesson, end.pos, 0.1, { ...rules, pauseAtStepEnd: () => false }).stop).toBe("end");
    expect(advance(lesson, end.pos, 0.1, { ...rules, pauseAtStepEnd: true }).stop).toBe("end");
  });
});
