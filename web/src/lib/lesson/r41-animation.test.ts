// R41 (test of 15/12 12:00, the cone live, tutor Hugo or Samuel): « Quand l'eau augmente, il doit
// montrer le cône avant de continuer. Là, il enchaîne direct : on n'a même pas le temps de voir. »
// An animation (`animate` / `clock` on `t`) went on under the next beats: the next beat started
// while it ran, and the camera left for its view (a lower text, the question's box).
import { readdirSync, readFileSync } from "node:fs";
import { join } from "node:path";

import { describe, expect, it } from "vitest";

import { cameraAt, cameraShots, type Shot } from "@/lib/board/camera";
import type { Box, Cahier } from "@/lib/board/prepared";
import { stopPoint } from "@/lib/lesson/interrupt";
import { wordTimingsOf } from "@/lib/lesson/words";
import { advance, buildLesson, nextSegment, type Segment } from "@/lib/board/timing";
import { ANIM_MIN, ANIM_PAUSE, ANIM_WAIT_MAX, buildTracks, holdMotions, type Tracks } from "@/lib/board/vars";
import type { Scenario } from "@/lib/scenario/types";

import cameras from "./__fixtures__/r41-camera.json";
import { programmeView, TRANSITION_TAIL, withTransitions } from "./transitions";

const root = join(__dirname, "../../../..");
const read = (path: string): Scenario => {
  const raw = JSON.parse(readFileSync(join(root, path), "utf8"));
  return (raw.scenario ?? raw) as Scenario;
};
const HAND = read("api/app/scenario/exemples/cone-cahier.json");
const HAIKU = read("docs/recette/contenu/archives/visuel-2026-12-14/haiku-q10/visuel-cone.scenario.json");
const ALL = new Set<string>(); // no solution shown: the lesson as the student goes on

// the API's camera of each lesson (prepare_scenario, api layout: the views of the beats, the
// animated figures glided side by side and framed whole: `focus`)
const cahierOf = (name: keyof typeof cameras) =>
  ({ height: 8000, columns: { text: [24, 624], figures: [672, 560], full: [24, 1552] }, blocks: [], camera: cameras[name] }) as unknown as Cahier;

interface Seen {
  seg: number; // the segment starting the motion
  end: number; // lesson time the motion ends
  nextStart: number; // lesson time the next played segment starts
  onView: number; // s the camera stays on the animated beat's view while the motion runs
  view: Box;
}

/** Each motion of the lesson: when it ends, when the next beat starts, how long it is filmed. */
function measure(lesson: Segment[], tracks: Tracks, shots: Shot[]): Seen[] {
  const out: Seen[] = [];
  for (const m of tracks.motions) {
    const seg = tracks.starts.findLastIndex((s) => !Number.isNaN(s) && s <= m.t0 + 1e-9);
    const view = shots[seg].view;
    const nxt = nextSegment(lesson, seg, ALL);
    const nextStart = nxt < 0 ? tracks.end : tracks.starts[nxt];
    let onView = 0;
    const dt = 0.05;
    for (let t = m.t0; t < m.t1; t += dt) {
      const j = tracks.starts.findLastIndex((s) => !Number.isNaN(s) && s <= t + 1e-9);
      const v = cameraAt(lesson, shots, j, t - tracks.starts[j]);
      if (v.every((x, k) => Math.abs(x - view[k]) < 0.5)) onView += dt;
      else break;
    }
    out.push({ seg, end: m.t1, nextStart, onView, view });
  }
  return out;
}

const contains = (v: Box, b: Box) => b[0] >= v[0] - 0.5 && b[1] >= v[1] - 0.5 && b[0] + b[2] <= v[0] + v[2] + 0.5 && b[1] + b[3] <= v[1] + v[3] + 0.5;

function play(scenario: Scenario, name: keyof typeof cameras, held: boolean) {
  const base = buildLesson(scenario);
  const lesson = held ? holdMotions(base, scenario.header) : base;
  const tracks = buildTracks(scenario, lesson, ALL);
  const shots = cameraShots(lesson, cahierOf(name));
  return { lesson, tracks, shots, seen: measure(lesson, tracks, shots) };
}

describe("R41: the cone of Haiku (bench of 14/12, haiku-q10): the case reproduced", () => {
  it("before: the next beat starts 6 s before the end of the filling, the camera leaves", () => {
    const { lesson, seen } = play(HAIKU, "haiku-q10-cone", false);
    const fill = seen.find((s) => lesson[s.seg].stepId === "s2")!;
    expect(fill.end - lesson[fill.seg].dur - (fill.nextStart - lesson[fill.seg].dur)).toBeGreaterThan(5); // 12 s in a beat of ≈ 6.3 s
    expect(fill.end - fill.onView - fill.nextStart + lesson[fill.seg].dur).toBeGreaterThan(0);
    expect(fill.onView).toBeLessThan(fill.end - (fill.nextStart - lesson[fill.seg].dur) - 1); // not filmed to its end
  });

  it("after: the next beat waits for the end of the filling plus a short pause, filmed whole", () => {
    const { lesson, seen } = play(HAIKU, "haiku-q10-cone", true);
    const fill = seen.find((s) => lesson[s.seg].stepId === "s2")!;
    // R44: the wait is capped at 10 s (ANIM_WAIT_MAX): the filling of 12 s ends 1.4 s into the
    // next beat (2 s less the pause), filmed 10 s on its view (5.7 s before R41)
    const start = fill.nextStart - lesson[fill.seg].dur;
    expect(fill.end - start).toBeCloseTo(12, 5);
    expect(fill.nextStart).toBeCloseTo(start + ANIM_WAIT_MAX + ANIM_PAUSE, 5);
    expect(fill.end - fill.nextStart).toBeCloseTo(12 - ANIM_WAIT_MAX - ANIM_PAUSE, 5);
    expect(lesson[fill.seg].hold).toBeCloseTo(ANIM_WAIT_MAX, 5);
    expect(fill.onView).toBeGreaterThanOrEqual(ANIM_WAIT_MAX - 0.06);
    // the view frames the cone and its curve (one figure here, glided next to the text)
    const entry = cameras["haiku-q10-cone"].find((c) => c.step === "s2" && c.beat === "beats[3]")!;
    expect(entry.figures).toEqual(["scene"]);
    expect(contains(fill.view, entry.focus as Box)).toBe(true);
  });
});

describe("R41: the cone made by hand (cone-cahier) stays the same or better", () => {
  it("before: its clock (12.5 s) runs on under the next beat, then a `set` of step 3 cuts it", () => {
    const { lesson, seen } = play(HAND, "cone-cahier", false);
    const clock = seen.find((s) => lesson[s.seg].stepId === "s2")!;
    expect(clock.nextStart).toBeLessThan(clock.end - 7);
  });

  it("after: every motion is filmed whole, on a view framing the cone and the curve, then the pause", () => {
    const { lesson, seen } = play(HAND, "cone-cahier", true);
    for (const s of seen) {
      // R44: waited for to its end, or 10 s when longer (the clock of 12.5 s: see the next test)
      const start = s.nextStart - lesson[s.seg].dur;
      const waited = Math.min(s.end - start, ANIM_WAIT_MAX);
      expect(s.nextStart).toBeGreaterThanOrEqual(start + waited + ANIM_PAUSE - 1e-6);
      expect(s.onView).toBeGreaterThanOrEqual(waited - 0.06);
      const entry = cameras["cone-cahier"].find((c) => c.step === lesson[s.seg].stepId && c.beat === `beats[${lesson[s.seg].index}]`)!;
      expect(entry.figures).toEqual(["cone", "graphe"]); // the animated figure and its linked curve
      expect(contains(s.view, entry.focus as Box)).toBe(true);
    }
    // the durations of the example are kept (3 s and 6 s, its clock 12.5 s): only the waits grow
    const durs = lesson.flatMap((sg) => sg.acts.map((a) => a.act)).filter((a) => a.do === "animate").map((a) => (a as { dur: number }).dur);
    expect(durs).toEqual([3, 6]);
    expect(seen.map((s) => Math.round((s.end - s.nextStart + lesson[s.seg].dur) * 10) / 10)).toEqual([12.5, 3, 6]);
  });

  it("R44: its clock (12.5 s) is waited for 10 s, then ends 1.9 s into the next beat", () => {
    const { lesson, seen } = play(HAND, "cone-cahier", true);
    const clock = seen.find((s) => lesson[s.seg].stepId === "s2")!;
    const start = clock.nextStart - lesson[clock.seg].dur;
    expect(clock.end - start).toBeCloseTo(12.5, 5);
    expect(lesson[clock.seg].dur).toBeCloseTo(ANIM_WAIT_MAX + ANIM_PAUSE, 5);
    expect(clock.onView).toBeGreaterThanOrEqual(ANIM_WAIT_MAX - 0.06);
    const under = clock.end - clock.nextStart;
    expect(under).toBeCloseTo(12.5 - ANIM_WAIT_MAX - ANIM_PAUSE, 5); // 1.9 s
    // the next beat (« La courbe s'aplatit… ») keeps the same view: the clock is filmed to its end
    expect(clock.onView).toBeGreaterThanOrEqual(12.5 - 0.06);
  });

  it("a beat whose sentence is longer than its animation is unchanged", () => {
    const base = buildLesson(HAND);
    const held = holdMotions(base, HAND.header);
    held.forEach((sg, i) => {
      if (!sg.hold) expect(sg).toBe(base[i]);
      else expect(sg.dur).toBe(Math.max(base[i].dur, sg.hold + ANIM_PAUSE));
    });
  });
});

describe("R41: the rule", () => {
  const header = { version: 1, lang: "fr", layout: "cahier", title: "T", mode: "exercise", plan: [], vars: [{ name: "t", init: 0, min: 0, max: 50 }] };
  const make = (act: object): Scenario =>
    ({ header, steps: [{ id: "s1", kind: "explain", beats: [{ say: "Regarde.", do: [act] }, { say: "Ensuite, on écrit." }] }] }) as unknown as Scenario;

  it("an animation too short to be seen lasts ANIM_MIN (3 s, the shortest of the hand-made cone)", () => {
    const sc = make({ do: "animate", var: "t", to: 10, dur: 1 });
    const lesson = holdMotions(buildLesson(sc), sc.header);
    expect((lesson[0].acts[0].act as { dur: number }).dur).toBe(ANIM_MIN);
    expect(lesson[0].hold).toBeCloseTo(ANIM_MIN);
    expect(lesson[0].dur).toBeCloseTo(ANIM_MIN + ANIM_PAUSE);
    expect(buildTracks(sc, lesson, ALL).motions[0]).toMatchObject({ t0: 0, t1: ANIM_MIN });
  });

  it("a clock is waited for until its bound; a very slow one at most ANIM_WAIT_MAX", () => {
    const sc = make({ do: "clock", var: "t", rate: 5 });
    expect(holdMotions(buildLesson(sc), sc.header)[0].dur).toBeCloseTo(10 + ANIM_PAUSE);
    const slow = make({ do: "clock", var: "t", rate: 0.5 });
    expect(holdMotions(buildLesson(slow), slow.header)[0].dur).toBeCloseTo(ANIM_WAIT_MAX + ANIM_PAUSE);
  });

  it("R44: the wait is capped at 10 s, for an `animate` as for a clock; under it, nothing changes", () => {
    expect(ANIM_WAIT_MAX).toBe(10);
    const long = make({ do: "animate", var: "t", to: 50, dur: 12 });
    const held = holdMotions(buildLesson(long), long.header);
    expect(held[0].hold).toBe(10);
    expect(held[0].dur).toBeCloseTo(10.6);
    expect((held[0].acts[0].act as { dur: number }).dur).toBe(12); // it goes on under the next beat
    expect(buildTracks(long, held, ALL).motions[0]).toMatchObject({ t0: 0, t1: 12 });
    const under = make({ do: "animate", var: "t", to: 50, dur: 9.5 });
    expect(holdMotions(buildLesson(under), under.header)[0].dur).toBeCloseTo(9.5 + ANIM_PAUSE);
  });

  it("R44: a clock reaching its bound in less than 3 s is slowed to last 3 s", () => {
    // 0 -> 50 at 25 /s: 2 s
    const fast = make({ do: "clock", var: "t", rate: 25 });
    const lesson = holdMotions(buildLesson(fast), fast.header);
    expect((lesson[0].acts[0].act as { rate: number }).rate).toBeCloseTo(50 / ANIM_MIN);
    expect(lesson[0].hold).toBeCloseTo(ANIM_MIN);
    expect(lesson[0].dur).toBeCloseTo(ANIM_MIN + ANIM_PAUSE);
    const tracks = buildTracks(fast, lesson, ALL);
    expect(tracks.motions[0].t1 - tracks.motions[0].t0).toBeCloseTo(ANIM_MIN);
    // the start value counts: after `set t 44`, a rate of 5 runs 1.2 s -> slowed to 2 /s
    const late = make({ do: "clock", var: "t", rate: 5 });
    (late.steps[0].beats[0].do as object[]).unshift({ do: "set", var: "t", value: 44 });
    const got = holdMotions(buildLesson(late), late.header)[0];
    expect((got.acts.find((a) => a.act.do === "clock")!.act as { rate: number }).rate).toBeCloseTo(2);
    expect(got.hold).toBeCloseTo(ANIM_MIN);
    // downwards (towards min), from the value an earlier beat left: 50 -> 0 at -50 /s
    const down = make({ do: "set", var: "t", value: 50 });
    (down.steps[0].beats[1] as { do?: object[] }).do = [{ do: "clock", var: "t", rate: -50 }];
    const back = holdMotions(buildLesson(down), down.header)[1];
    expect((back.acts[0].act as { rate: number }).rate).toBeCloseTo(-50 / ANIM_MIN);
    expect(back.hold).toBeCloseTo(ANIM_MIN);
  });

  it("R44: a slow clock, a stopped one and a clock already at its bound are unchanged", () => {
    for (const rate of [5, 50 / 3, 0.5]) {
      const sc = make({ do: "clock", var: "t", rate }); // 10 s, exactly 3 s, 100 s
      const base = buildLesson(sc);
      const lesson = holdMotions(base, sc.header);
      expect(lesson[0].acts).toBe(base[0].acts);
      expect(lesson[0].hold).toBeCloseTo(Math.min(50 / rate, ANIM_WAIT_MAX));
    }
    const stop = make({ do: "clock", var: "t", rate: 0 });
    const still = buildLesson(stop);
    expect(holdMotions(still, stop.header)[0]).toBe(still[0]);
    const there = make({ do: "clock", var: "t", rate: 100 });
    (there.steps[0].beats[0].do as object[]).unshift({ do: "set", var: "t", value: 50 });
    const got = holdMotions(buildLesson(there), there.header)[0];
    expect((got.acts.find((a) => a.act.do === "clock")!.act as { rate: number }).rate).toBe(100);
    expect(got.hold).toBeUndefined();
  });

  it("R44: the examples made by hand have no clock shorter than 3 s (none is slowed)", () => {
    const dirs = ["api/app/scenario/exemples", "docs/recette/scenarios", "web/public/filigrane"];
    let clocks = 0;
    for (const dir of dirs)
      for (const file of readdirSync(join(root, dir)).filter((f) => f.endsWith(".json"))) {
        const sc = read(join(dir, file));
        if (!sc.header?.vars?.length) continue;
        const base = buildLesson(sc);
        const held = holdMotions(base, sc.header);
        held.forEach((sg, i) => sg.acts.forEach((a, k) => {
          if (a.act.do !== "clock") return;
          clocks += 1;
          expect(a.act.rate, `${file} ${sg.stepId}`).toBe((base[i].acts[k].act as { rate: number }).rate);
        }));
      }
    expect(clocks).toBeGreaterThan(10);
  });

  it("a lesson without variables is unchanged", () => {
    const sc = { ...make({ do: "point", id: "x" }), header: { ...header, vars: [] } } as unknown as Scenario;
    const base = buildLesson(sc);
    expect(holdMotions(base, sc.header)).toBe(base);
  });

  it("a gesture of the student cuts the wait: « Temps suivant » or a word", () => {
    const sc = make({ do: "animate", var: "t", to: 50, dur: 8 });
    const lesson = holdMotions(buildLesson(sc), sc.header);
    const rules = { shown: ALL, decided: ALL };
    // played on its own, the beat waits for the animation (the voice long over)
    const mid = advance(lesson, { seg: 0, t: 0 }, 5, rules);
    expect(mid.pos.seg).toBe(0);
    // the student speaks during the wait: the tutor's sentence is over, the hand opens at once
    expect(wordTimingsOf(lesson[0]).at(-1)!.end).toBeLessThan(2); // « Regarde. » keeps its pace
    expect(stopPoint(wordTimingsOf(lesson[0]), 5).kind).toBe("silence");
    // « Temps suivant » (player.next: goTo the next segment) is a jump, never delayed
    expect(nextSegment(lesson, 0, ALL)).toBe(1);
  });
});

describe("R41: R39 still holds: the passage between two steps shows « Au programme »", () => {
  it("after a step ending on an animation, the passage waits for its end, then shows the plan", () => {
    const programme = { do: "draw", el: { type: "list", id: "prog", items: ["La situation", "La suite"], aside: true } };
    const sc = {
      header: { version: 1, lang: "fr", layout: "cahier", title: "T", mode: "exercise", vars: [{ name: "t", init: 0, min: 0, max: 50 }],
        plan: [{ id: "s1", title: "La situation" }, { id: "s2", title: "La suite" }] },
      steps: [
        { id: "s1", kind: "explain", beats: [{ say: "On commence.", do: [{ do: "section", title: "1. La situation" }, programme] }, { say: "Regarde l'eau monter.", do: [{ do: "animate", var: "t", to: 50, dur: 10 }] }] },
        { id: "s2", kind: "explain", beats: [{ say: "On reprend.", do: [{ do: "section", title: "2. La suite" }] }] },
      ],
    } as unknown as Scenario;
    const card: Box = [1256, 40, 320, 200];
    const layout = {
      boards: [],
      els: { prog: { kind: "list", box: [1272, 56, 288, 168], aside: card, px: 0 } },
      cahier: { height: 4000, columns: { text: [24, 624], figures: [672, 560], full: [24, 1552] }, camera: [], blocks: [] },
    } as unknown as Parameters<typeof programmeView>[1];
    const zoomed: Box = [672 + 280 - 1600 / 1.4 / 2, 0, 1600 / 1.4, 900 / 1.4];
    const cahier = { ...(layout!.cahier as Cahier), camera: [
      { step: "s1", beat: "beats[0]", view: [0, 0, 1600, 900] },
      { step: "s1", beat: "beats[1]", view: zoomed },
      { step: "s2", beat: "beats[0]", view: [0, 700, 1600, 900] },
    ] } as unknown as Cahier;
    const plan = programmeView(sc, layout, 1600, 900)!;
    const lesson = withTransitions(holdMotions(buildLesson(sc), sc.header), sc, true);
    const shots = cameraShots(lesson, cahier, { view: plan, back: TRANSITION_TAIL });
    const anim = lesson.findIndex((s) => s.hold !== undefined);
    expect(lesson[anim].dur).toBeCloseTo(10 + ANIM_PAUSE);
    for (const t of [0, 5, 9.9]) expect(cameraAt(lesson, shots, anim, t)).toEqual(zoomed); // the animation filmed
    const i = lesson.findIndex((s) => s.kind === "transition");
    expect(i).toBe(anim + 1);
    expect(contains(cameraAt(lesson, shots, i, 0.5), card)).toBe(true);
    expect(cameraAt(lesson, shots, i, 0.5)).toEqual(plan);
  });
});
