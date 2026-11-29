// Animated variables (S05): the clock of the variables, its cross-check with Python
// (api/app/scenario/clock.py, fixtures from `uv run python -m app.scenario.fixtures`), the
// curves whose domain grows and the texts that follow a moving element.
import { readFileSync } from "node:fs";
import { join } from "node:path";

import { describe, expect, it } from "vitest";

import { fillLive } from "@/lib/scenario/expr";
import type { Scenario } from "@/lib/scenario/types";

import fixtures from "../scenario/__fixtures__/vars.json";
import { movesOf, indexElements } from "./Board";
import type { Layout } from "./prepared";
import { curveSamples, shapeParts } from "./shapes";
import { headerEnv, stateAt } from "./state";
import { advance, buildLesson, type Segment } from "./timing";
import { buildTracks, ease, isMoving, lessonTime, probeTimes, valuesAt, type Tracks, type VarEvent } from "./vars";

const examples = join(__dirname, "..", "..", "..", "..", "api", "app", "scenario", "exemples");
const load = (name: string): Scenario => JSON.parse(readFileSync(join(examples, `${name}.json`), "utf8"));

/** Tracks from hand-written events (one variable `x` in [0, 10] unless given). */
function tracks(events: VarEvent[], vars = [{ name: "x", init: 0, min: 0, max: 10 }]): Tracks {
  return { vars, events, starts: [0], end: 100, motions: [] };
}

describe("animate", () => {
  it("goes from the current value to `to` in `dur` seconds, smooth by default", () => {
    const tr = tracks([{ t: 1, var: "x", kind: "animate", to: 8, dur: 2, ease: "smooth" }]);
    expect(valuesAt(tr, 0.5).x).toBe(0); // not started
    expect(valuesAt(tr, 1).x).toBe(0); // start
    expect(valuesAt(tr, 2).x).toBeCloseTo(4); // half way: smoothstep(1/2) = 1/2
    expect(valuesAt(tr, 1.5).x).toBeCloseTo(8 * ease(0.25, "smooth")); // slow start
    expect(ease(0.25, "smooth")).toBeCloseTo(0.15625);
    expect(valuesAt(tr, 3).x).toBe(8); // end
    expect(valuesAt(tr, 50).x).toBe(8); // and stays
  });

  it("linear: constant speed", () => {
    const tr = tracks([{ t: 0, var: "x", kind: "animate", to: 10, dur: 4, ease: "linear" }]);
    expect(valuesAt(tr, 0).x).toBe(0);
    expect(valuesAt(tr, 1).x).toBeCloseTo(2.5);
    expect(valuesAt(tr, 2).x).toBeCloseTo(5);
    expect(valuesAt(tr, 4).x).toBe(10);
  });

  it("starts from where the variable is when a new action interrupts it", () => {
    const tr = tracks([
      { t: 0, var: "x", kind: "animate", to: 10, dur: 10, ease: "linear" },
      { t: 4, var: "x", kind: "animate", to: 0, dur: 2, ease: "linear" },
    ]);
    expect(valuesAt(tr, 4).x).toBeCloseTo(4);
    expect(valuesAt(tr, 5).x).toBeCloseTo(2);
    expect(valuesAt(tr, 6).x).toBe(0);
  });

  it("`set` gives a value at once and stops a motion", () => {
    const tr = tracks([
      { t: 0, var: "x", kind: "animate", to: 10, dur: 10, ease: "linear" },
      { t: 3, var: "x", kind: "set", value: 7 },
    ]);
    expect(valuesAt(tr, 2.999).x).toBeCloseTo(2.999);
    expect(valuesAt(tr, 3).x).toBe(7);
    expect(valuesAt(tr, 9).x).toBe(7);
  });
});

describe("clock", () => {
  it("runs at `rate` units per second and stops at its bound", () => {
    const tr = tracks([{ t: 2, var: "x", kind: "clock", rate: 4 }]);
    expect(valuesAt(tr, 2).x).toBe(0);
    expect(valuesAt(tr, 3).x).toBe(4);
    expect(valuesAt(tr, 4.5).x).toBe(10); // max
    expect(valuesAt(tr, 99).x).toBe(10);
  });

  it("runs down to the min with a negative rate", () => {
    const tr = tracks([
      { t: 0, var: "x", kind: "set", value: 6 },
      { t: 0, var: "x", kind: "clock", rate: -2 },
    ]);
    expect(valuesAt(tr, 1).x).toBe(4);
    expect(valuesAt(tr, 10).x).toBe(0);
  });

  it("`rate: 0` stops it where it is", () => {
    const tr = tracks([
      { t: 0, var: "x", kind: "clock", rate: 2 },
      { t: 1.5, var: "x", kind: "clock", rate: 0 },
    ]);
    expect(valuesAt(tr, 1.5).x).toBe(3);
    expect(valuesAt(tr, 20).x).toBe(3);
  });
});

describe("several variables", () => {
  it("move at the same time, each on its own", () => {
    const vars = [
      { name: "a", init: 0, min: 0, max: 20 },
      { name: "b", init: 1, min: 0, max: 5 },
    ];
    const tr = tracks(
      [
        { t: 0, var: "a", kind: "animate", to: 20, dur: 4, ease: "linear" },
        { t: 0, var: "b", kind: "clock", rate: 1 },
      ],
      vars,
    );
    expect(valuesAt(tr, 2)).toEqual({ a: 10, b: 3 });
    expect(valuesAt(tr, 10)).toEqual({ a: 20, b: 5 });
  });
});

describe("the lesson's clock", () => {
  const cone = load("cone");
  const lesson = buildLesson(cone);
  const none = new Set<string>();
  const tr = buildTracks(cone, lesson, none);
  const clockSeg = lesson.findIndex((s) => s.acts.some((a) => a.act.do === "clock"));
  const motion = tr.motions[0];

  it("places the actions of each beat on one time line", () => {
    expect(motion.var).toBe("t");
    const act = lesson[clockSeg].acts.find((a) => a.act.do === "clock")!;
    expect(motion.t0).toBeCloseTo(tr.starts[clockSeg] + act.t0);
    expect(lessonTime(tr, { seg: clockSeg, t: 1 })).toBeCloseTo(tr.starts[clockSeg] + 1);
    expect(isMoving(tr, motion.t0 + 0.1)).toBe(true);
    expect(isMoving(tr, motion.t0 - 0.1)).toBe(false);
  });

  it("goes on into the next beat, until the next action on the variable", () => {
    const next = clockSeg + 1;
    const values = valuesAt(tr, tr.starts[next] + 0.5);
    expect(values.t).toBeCloseTo(4 * (tr.starts[next] + 0.5 - motion.t0));
    expect(motion.t1).toBeGreaterThan(tr.starts[next]);
  });

  it("probes each motion at its start, middle and end", () => {
    const probes = probeTimes(tr);
    const mid = (motion.t0 + motion.t1) / 2;
    for (const t of [motion.t0, mid, motion.t1]) expect(probes.some((p) => Math.abs(p - t) < 1e-3)).toBe(true);
  });

  it("is deterministic: going back gives the state of a straight play", () => {
    const at = { seg: clockSeg + 1, t: 0.7 };
    const straight = stateAt(cone, lesson, at, none, tr);
    stateAt(cone, lesson, { seg: clockSeg + 3, t: 1 }, none, tr); // further on
    const back = stateAt(cone, lesson, at, none, tr);
    expect(back.env).toEqual(straight.env);
    expect(back.els.map((e) => [e.id, e.draw])).toEqual(straight.els.map((e) => [e.id, e.draw]));
    expect(stateAt(cone, lesson, at, none).env).toEqual(straight.env); // tracks rebuilt
  });

  it("follows the speed: 1 s at 2x is 2 s at 1x, however the frames fall", () => {
    const rules = { shown: none, decided: none };
    const start = { seg: clockSeg, t: 0 };
    let p = start;
    for (let k = 0; k < 60; k++) p = advance(lesson, p, (1 / 60) * 2, rules).pos; // 60 frames, 2x
    const once = advance(lesson, start, 2, rules).pos; // one step of 2 s
    expect(lessonTime(tr, p)).toBeCloseTo(lessonTime(tr, once), 9);
    expect(valuesAt(tr, lessonTime(tr, p)).t).toBeCloseTo(valuesAt(tr, lessonTime(tr, start) + 2).t, 9);
  });

  it("restarting gives the initial values back", () => {
    const later = stateAt(cone, lesson, { seg: clockSeg + 2, t: 0 }, none, tr);
    expect(later.values.t).toBeGreaterThan(0);
    expect(stateAt(cone, lesson, { seg: 0, t: 0 }, none, tr).values).toEqual({ t: 0 });
  });

  it("shows a formatted live value", () => {
    const env = headerEnv(cone.header, valuesAt(tr, motion.t0 + 1)); // t = 4 min
    expect(env.h).toBeCloseTo(Math.cbrt((75 * 4) / (2 * Math.PI)));
    expect(fillLive("h = {{h:1}} ft", env, "fr")).toBe("h = 3,6 ft");
  });

  it("stops at a question until it is answered, and at the end after the last motion", () => {
    const pont = load("pont");
    const pl = buildLesson(pont);
    const ask = pl.findIndex((s) => s.kind === "ask");
    const r = advance(pl, { seg: ask, t: 0 }, 5, { shown: none, decided: none });
    expect(r).toEqual({ pos: { seg: ask, t: pl[ask].dur }, stop: "ask" });
    const last = pl.length - 1;
    const end = advance(pl, { seg: last, t: 0 }, pl[last].dur + 1, { shown: none, decided: none, overtime: 3 });
    expect(end.stop).toBeNull();
    expect(advance(pl, end.pos, 5, { shown: none, decided: none, overtime: 3 }).stop).toBe("end");
  });
});

describe("same values as Python (clock.py)", () => {
  type Run = { shown: string[]; end: number; samples: { t: number; env: Record<string, number> }[] };
  for (const [name, runs] of Object.entries(fixtures as Record<string, Run[]>)) {
    for (const run of runs) {
      it(`${name}, solutions ${run.shown.length ? "shown" : "not shown"}`, () => {
        const scenario = load(name);
        const lesson: Segment[] = buildLesson(scenario);
        const tr = buildTracks(scenario, lesson, new Set(run.shown));
        expect(tr.end).toBeCloseTo(run.end, 9);
        for (const s of run.samples) {
          const env = headerEnv(scenario.header, valuesAt(tr, s.t));
          for (const [k, v] of Object.entries(s.env))
            expect(Math.abs(env[k] - v), `${k} at ${s.t}`).toBeLessThanOrEqual(1e-9 * Math.max(1, Math.abs(v)));
        }
      });
    }
  }
});

describe("bound geometry", () => {
  it("a growing curve keeps the points already traced; only its end moves", () => {
    const ax = { type: "axes", id: "ax", x: 0, y: 0, w: 800, h: 400, xr: [0, 80], yr: [0, 10] } as const;
    const a = curveSamples(0, 10, [0, "t"], ax as never);
    const b = curveSamples(0, 10.4, [0, "t"], ax as never);
    expect(b.slice(0, a.length - 1)).toEqual(a.slice(0, -1));
    expect(b[b.length - 1]).toBe(10.4);
    const fixed = curveSamples(0, 10, [0, 10], ax as never);
    expect(fixed).toHaveLength(129);
  });

  it("the water polygon follows h", () => {
    const cone = load("cone");
    const byId = indexElements(cone);
    const water = byId.get("water")!;
    const at = (t: number) => shapeParts(water, headerEnv(cone.header, { t }), () => undefined)[0].d;
    expect(at(10)).not.toBe(at(20));
  });

  it("a text placed near the force on the truck moves with it", () => {
    const pont = load("pont");
    const byId = indexElements(pont);
    const layout = {
      boards: [],
      els: { lbl_p: { near: { id: "p_arrow", side: "above", gap: 16, vars: { a: 4 } } } },
    } as unknown as Layout;
    const els = [{ id: "lbl_p", isAsk: false }] as never;
    const env = headerEnv(pont.header, { a: 9 });
    const moves = movesOf(els, layout, byId, pont.header, env, () => undefined, new Map());
    expect(moves.lbl_p[0]).toBeCloseTo(60 * 5); // x = 120 + 60 * a
    expect(moves.lbl_p[1]).toBeCloseTo(0);
  });
});
