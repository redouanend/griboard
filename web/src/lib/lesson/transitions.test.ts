import { describe, expect, it } from "vitest";

import { cameraAt, cameraShots } from "@/lib/board/camera";
import type { Box, Cahier, Layout } from "@/lib/board/prepared";
import { asideMarks, stateAt } from "@/lib/board/state";
import { advance, beatDuration, buildLesson, MUTE_MAX, splitBeat, withWriting, WRITE_CPS, writeFloor, type Action, type Segment } from "@/lib/board/timing";
import type { Scenario } from "@/lib/scenario/types";

import { previewTutor } from "./TutorCards";
import { nextText, PASSAGE, planAhead, programmeView, TICK, TRANSITION_LEAD, TRANSITION_SILENT, TRANSITION_TAIL, transitionSteps, waitsOnPlan, withTransitions } from "./transitions";
import { stepSig, STEP_PAUSE, VOICE_PAUSE, withVoice, type StepVoice } from "./voice";

const programme = { do: "draw", el: { type: "list", id: "prog", items: ["Le problème", "Le calcul", "La conclusion"], aside: true } };
const scenario = {
  header: {
    version: 1, lang: "fr", layout: "cahier", title: "T", mode: "exercise",
    plan: [{ id: "s1", title: "Le problème" }, { id: "s2", title: "Le calcul" }, { id: "s3", title: "La conclusion" }],
  },
  steps: [
    { id: "s1", kind: "explain", beats: [{ say: "On commence.", do: [{ do: "section", title: "1. Le problème" }, programme] }, { say: "Voilà." }] },
    { id: "s2", kind: "explain", beats: [{ say: "On calcule.", do: [{ do: "section", title: "2. Le calcul" }] }, { say: "Fini." }] },
    { id: "s3", kind: "explain", beats: [{ say: "Conclusion.", do: [{ do: "section", title: "3. La conclusion" }] }] },
  ],
} as unknown as Scenario;

const s2 = scenario.steps[1] as unknown as Parameters<typeof stepSig>[0];
const announce = { url: "/api/voix/lecon/n.mp3", duration: 1.5, words: [{ word: "Étape", start: 0, end: 0.4 }] };
const voices = new Map<string, StepVoice>([
  ["s2", { sig: stepSig(s2), beats: [{ url: "/a.mp3", duration: 2, words: null }, { url: "/b.mp3", duration: 1, words: null }], solution: [], announce }],
]);

const VIEW_W = 1600;
const VIEW_H = 900;
const layout = {
  boards: [],
  els: { prog: { kind: "list", box: [1300, 1500, 250, 120], aside: [1290, 1490, 270, 140], px: 0 } },
  cahier: { height: 4000, columns: { text: [0, 1000], figures: [1000, 1250], full: [0, 1600] }, camera: [], blocks: [] },
} as unknown as Layout;

describe("pauses and writing (S11f)", () => {
  it("a said beat ends on 0.6 s, the last beat of a step on 1.2 s more", () => {
    const lesson = withVoice(buildLesson(scenario), voices);
    const [a, b] = lesson.filter((s) => s.stepId === "s2");
    expect(VOICE_PAUSE).toBe(0.6);
    expect(a.dur).toBeCloseTo(2 + VOICE_PAUSE);
    expect(b.dur).toBeCloseTo(1 + VOICE_PAUSE + STEP_PAUSE);
    // the drawings keep to the said part: the pause of the step stays silent
    expect(b.acts.every((t) => t.t1 <= 1 + VOICE_PAUSE + 1e-9)).toBe(true);
  });

  it("the hand writes at most 14 characters a second: a long text lengthens its beat", () => {
    const text = "x".repeat(70); // 5 s of writing
    const acts = [{ do: "draw", el: { type: "text", id: "t", text } }] as unknown as Action[];
    const floor = writeFloor(acts);
    const slot = splitBeat(acts, floor)[0];
    expect(text.length / (slot.t1 - slot.t0)).toBeCloseTo(WRITE_CPS);
    // without voice, and with a short voice: the beat lasts the writing
    const sc = { ...scenario, steps: [{ id: "s1", kind: "explain", beats: [{ say: "Oui.", do: acts }] }] } as unknown as Scenario;
    // S13n: but never more than MUTE_MAX of silent writing (the hand writes faster beyond)
    expect(buildLesson(sc)[0].dur).toBeCloseTo(beatDuration("Oui.") + MUTE_MAX);
    const v = new Map<string, StepVoice>([["s1", { sig: stepSig(sc.steps[0] as never), beats: [{ url: "/o.mp3", duration: 0.5, words: null }], solution: [] }]]);
    const said = withVoice(buildLesson(sc), v);
    expect(said[0].dur).toBeCloseTo(0.5 + VOICE_PAUSE + MUTE_MAX + STEP_PAUSE);
    expect(said[0].audio?.duration).toBe(0.5); // the tutor is silent while the hand finishes
  });

  it("S13n: a short writing longer than its voice still lengthens the beat (under MUTE_MAX)", () => {
    expect(withWriting(2, 2.8)).toBeCloseTo(2.8);
    expect(withWriting(2, 40)).toBeCloseTo(2 + MUTE_MAX); // a table: ≈ 40 s → 1.5 s of silence
    expect(withWriting(3, 1)).toBe(3);
  });
});

describe("passage through the plan (S11f)", () => {
  const base = withVoice(buildLesson(scenario), voices);

  it("comes before each section but the first, with the title of the plan", () => {
    expect(transitionSteps(scenario)).toEqual([1, 2]);
    const lesson = withTransitions(base, scenario, true, voices);
    const passages = lesson.filter((s) => s.kind === "transition");
    expect(passages.map((s) => s.stepId)).toEqual(["s2", "s3"]);
    expect(passages[0].say).toBe("Étape suivante : le calcul.");
    expect(nextText("ADN et gènes")).toBe("Étape suivante : ADN et gènes.");
    // said: the tick first, the voice after it, then the way back
    expect(passages[0].dur).toBeCloseTo(TRANSITION_LEAD + announce.duration + TRANSITION_TAIL);
    expect(passages[0].audio).toEqual({ url: announce.url, duration: announce.duration, at: TRANSITION_LEAD });
    expect(passages[0].words?.[0].start).toBeCloseTo(TRANSITION_LEAD);
    expect(passages[1].dur).toBe(TRANSITION_SILENT); // not said (no voice): shown only
  });

  it("camera to the plan, tick, announce, camera back", () => {
    const lesson = withTransitions(base, scenario, true, voices);
    const i = lesson.findIndex((s) => s.kind === "transition");
    const view = programmeView(scenario, layout, VIEW_W, VIEW_H)!;
    expect(view[1]).toBeCloseTo(1490 + 70 - VIEW_H / 2);
    const cahier = { ...(layout.cahier as Cahier), camera: [{ step: "s2", beat: "beats[0]", view: [0, 2000, 1600, 900] as Box }] } as unknown as Cahier;
    const shots = cameraShots(lesson, cahier, { view, back: TRANSITION_TAIL });
    const seg = lesson[i];
    expect(cameraAt(lesson, shots, i, 0.1)).toEqual(view); // 1. to the plan
    const at = (t: number) => stateAt(scenario, lesson, { seg: i, t }, new Set()).els.find((e) => e.id === "prog")!.aside!;
    expect(asideMarks(at(0.2), 3)).toEqual({ ticks: [], current: 0 }); // not yet
    const mid = asideMarks(at((TICK[0] + TICK[1]) / 2), 3); // 2. the tick traced, the next item highlighted
    expect(mid.current).toBe(1);
    expect(mid.ticks[0]).toBeCloseTo(0.5);
    expect(asideMarks(at(TICK[1]), 3)).toEqual({ ticks: [1], current: 1 });
    expect(seg.audio!.at).toBeGreaterThanOrEqual(TICK[1]); // 3. the announce after the tick
    expect(cameraAt(lesson, shots, i, seg.dur - 0.1)).toEqual([0, 2000, 1600, 900]); // 4. back
    // S13e: each part takes its time: way 0.8 s, pause 0.4 s, tick 0.5 s, the announce in full,
    // way back 0.8 s, pause 0.3 s: the next step begins only once the camera is back
    expect(TICK[0]).toBeCloseTo(PASSAGE.go + PASSAGE.hold);
    expect(TICK[1] - TICK[0]).toBeCloseTo(PASSAGE.tick);
    expect(seg.audio!.at).toBeCloseTo(TICK[1]);
    expect(seg.dur - (seg.audio!.at! + seg.audio!.duration)).toBeCloseTo(PASSAGE.back + PASSAGE.settle);
    expect(cameraAt(lesson, shots, i, seg.audio!.at! + seg.audio!.duration - 0.05)).toEqual(view); // on the plan to the last word
    expect(lesson[i + 1].stepId).toBe(seg.stepId); // then the step, from its first beat
    // the section title written next does not move the plan a second time
    const after = stateAt(scenario, lesson, { seg: i + 1, t: 5 }, new Set()).els.find((e) => e.id === "prog")!.aside!;
    expect(asideMarks(after, 3)).toEqual({ ticks: [1], current: 1 });
  });

  it("is absent without « Au programme »", () => {
    const bare = JSON.parse(JSON.stringify(scenario)) as Scenario;
    (bare.steps[0].beats[0].do as unknown[]).pop();
    expect(transitionSteps(bare)).toEqual([]);
    const lesson = buildLesson(bare);
    expect(withTransitions(lesson, bare, true)).toBe(lesson);
    expect(programmeView(bare, layout, VIEW_W, VIEW_H)).toBeNull();
  });

  it("is not played while the student moves freely (0 s, the tick made at once)", () => {
    const lesson = withTransitions(base, scenario, false, voices);
    const i = lesson.findIndex((s) => s.kind === "transition");
    expect(lesson[i].dur).toBe(0);
    expect(lesson[i].audio).toBeUndefined();
    const rules = { shown: new Set<string>(), decided: new Set<string>(), pauseAtBeatEnd: true };
    // step by step: no extra click on a passage not played
    const out = advance(lesson, { seg: i, t: 0 }, 0.01, rules);
    expect(out.pos.seg).toBe(i + 1);
    const cahier = layout.cahier as Cahier;
    const shots = cameraShots(lesson, cahier, { view: [0, 0, 1, 1], back: TRANSITION_TAIL });
    expect(shots[i].back).toBeUndefined();
  });

  it("step by step: one click, at its end", () => {
    const lesson = withTransitions(base, scenario, true, voices);
    const i = lesson.findIndex((s) => s.kind === "transition");
    const rules = { shown: new Set<string>(), decided: new Set<string>(), pauseAtBeatEnd: true };
    const out = advance(lesson, { seg: i, t: 0 }, 99, rules);
    expect(out).toEqual({ pos: { seg: i, t: lesson[i].dur }, stop: "beat" });
  });

  it("keeps the number of segments whether it plays or not (positions stay valid)", () => {
    const on = withTransitions(base, scenario, true, voices);
    const off = withTransitions(base, scenario, false, voices);
    expect(on.map((s: Segment) => s.kind)).toEqual(off.map((s: Segment) => s.kind));
  });
});

describe("tutor preview during a lesson (S11f)", () => {
  it("pauses the lesson first, then says the presentation (one voice at a time)", async () => {
    const calls: string[] = [];
    await previewTutor("lea", {
      stop: () => calls.push("stop"),
      pauseLesson: () => calls.push("pause"),
      fetchUrl: async (id) => (calls.push(`fetch ${id}`), "/x.mp3"),
      play: async (url) => calls.push(`play ${url}`),
    });
    expect(calls).toEqual(["stop", "pause", "fetch lea", "play /x.mp3"]);
  });
});

describe("S11g2: a step that opens two sections has two passages", () => {
  it("the second one before the beat that opens it, with the section's title", () => {
    const two = JSON.parse(JSON.stringify(scenario)) as Scenario;
    (two.steps[1].beats[1] as { do?: unknown[] }).do = [{ do: "section", title: "3. Vérifier" }];
    const lesson = withTransitions(buildLesson(two), two, true, voices);
    const kinds = lesson.filter((s) => s.step === 1).map((s) => `${s.kind}${s.kind === "beat" ? s.index : ""}`);
    expect(kinds).toEqual(["transition", "beat0", "transition", "beat1"]);
    const second = lesson.filter((s) => s.kind === "transition")[1];
    expect(second.say).toBe("Étape suivante : vérifier.");
    expect(second.dur).toBe(TRANSITION_SILENT);
    // without the camera, no time
    expect(withTransitions(buildLesson(two), two, false).filter((s) => s.kind === "transition").every((s) => s.dur === 0)).toBe(true);
  });
});

describe("S13g: waiting on the plan for the next step", () => {
  const upTo = (n: number, extraPlan: { id: string; title: string }[] = []) =>
    ({ ...scenario, header: { ...scenario.header, plan: [...scenario.header.plan, ...extraPlan] }, steps: scenario.steps.slice(0, n) }) as unknown as Scenario;

  it("waits on the « Au programme » when the missing step opens the next section", () => {
    expect(waitsOnPlan(upTo(1), "s1")).toBe("s2");
    expect(waitsOnPlan(upTo(2), "s2")).toBe("s3");
    // the view waited on is the plan's card
    expect(programmeView(upTo(1), layout, VIEW_W, VIEW_H)).toEqual([0, 1560 - VIEW_H / 2, VIEW_W, VIEW_H]);
  });

  it("not at the end of the plan, before a mini-step, nor when the step is already there", () => {
    expect(waitsOnPlan(scenario, "s3")).toBeNull();
    expect(waitsOnPlan(scenario, "s1")).toBeNull(); // s2 is written: no wait
    const withMini = { ...upTo(1), header: { ...scenario.header, plan: [scenario.header.plan[0], { id: "q1", title: "Ta question" }, ...scenario.header.plan.slice(1)] } } as unknown as Scenario;
    expect(waitsOnPlan(withMini, "s1")).toBeNull();
    const noProg = { ...upTo(1), steps: [{ id: "s1", kind: "explain", beats: [{ say: "x", do: [{ do: "section", title: "1. A" }] }] }] } as unknown as Scenario;
    expect(waitsOnPlan(noProg, "s1")).toBeNull();
  });

  it("the plan shows the next item highlighted, the finished one ticked, as after the passage's tick", () => {
    const sc = upTo(1);
    const lesson = withTransitions(buildLesson(sc), sc, true);
    const end = stateAt(sc, lesson, { seg: lesson.length - 1, t: lesson[lesson.length - 1].dur }, new Set());
    const before = end.els.find((e) => e.id === "prog")!.aside!;
    const ahead = planAhead(end).els.find((e) => e.id === "prog")!.aside!;
    expect(before.current).toBe(0);
    expect(asideMarks(ahead, 3)).toEqual({ ticks: [1], current: 1 });
    // once s2 comes, its passage ticks the same item: the state after the tick is the one shown while waiting
    const full = upTo(2);
    const l2 = withTransitions(buildLesson(full), full, true);
    const k = l2.findIndex((s) => s.kind === "transition");
    const afterTick = stateAt(full, l2, { seg: k, t: TICK[1] }, new Set()).els.find((e) => e.id === "prog")!.aside!;
    expect(asideMarks(afterTick, 3)).toEqual(asideMarks(ahead, 3));
  });
});
