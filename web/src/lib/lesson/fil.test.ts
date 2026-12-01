import { describe, expect, it } from "vitest";

import { FIL_START, filAnswer, filDone, filReducer, filScenario, playable, type FilAction, type FilState } from "./fil";

type S = FilState["steps"][number];
const step = (id: string) => ({ id, beats: [] }) as unknown as S;
const header = { title: "T", plan: ["s1", "s2", "s3"].map((id) => ({ id, title: id })) } as unknown as NonNullable<FilState["header"]>;
const run = (actions: FilAction[], from: FilState = FIL_START) => actions.reduce(filReducer, from);

const begun = run([
  { type: "session", id: "abc", mode: "interactif" },
  { type: "header", header },
  { type: "step", step: step("s1") },
  { type: "end", status: "valide" },
]);

describe("lesson « au fil » (S08k2)", () => {
  it("starts with the header and step 1", () => {
    expect(begun.id).toBe("abc");
    expect(begun.steps.map((s) => s.id)).toEqual(["s1"]);
    expect(begun.started && begun.status === "valide").toBe(true);
    expect(filScenario(begun)).toMatchObject({ header, fil: { sans_solution: [] } });
  });

  it("adds the next step, one ahead, and replaces it when it comes back rewritten", () => {
    let s = run([{ type: "ask", at: "s1", hold: false }], begun);
    expect(s.busy).toBe(1);
    expect(playable(s, 1, s.rev)).toBe(1); // a step ahead being written does not hold the lesson
    s = run([filAnswer("suite", "s1", { type: "step", step: step("s2") })], s);
    expect(s.steps.map((x) => x.id)).toEqual(["s1", "s2"]);
    // the student answered s1: the call holds the lesson at s1 until the answer is prepared
    s = run([{ type: "ask", at: "s1", hold: true }], s);
    expect(playable(s, 2, s.rev)).toBe(1);
    const rewritten = { ...step("s2"), beats: [{ say: "autre" }] } as unknown as S;
    s = run([filAnswer("suite", "s1", { type: "step", step: rewritten, rewritten: true }, true)], s);
    expect(s.steps[1]).toBe(rewritten);
    expect(playable(s, 2, s.rev - 1)).toBe(1); // the old preparation: still held
    expect(playable(s, 2, s.rev)).toBe(2);
  });

  it("inserts a mini-step after the step being played; the step ahead is dropped", () => {
    let s = run([filAnswer("suite", "s1", { type: "step", step: step("s2") })], begun);
    s = run([{ type: "ask", at: "s1", hold: true }, filAnswer("question", "s1", { type: "step", step: step("q1"), plan: [] }, true)], s);
    expect(s.steps.map((x) => x.id)).toEqual(["s1", "q1"]);
    // an older answer about s1 (out of date) changes nothing
    const before = s;
    s = run([{ type: "ask", at: "s1", hold: false }, filAnswer("suite", "s1", { type: "step", step: step("s2") }, false, true)], s);
    expect(s.steps).toEqual(before.steps);
    expect(s.busy).toBe(0);
    expect(filAnswer("suite", "s1", { type: "stale" })).toEqual({ type: "dropped", hold: false });
  });

  it("updates the plan, keeps the solutions not shown, ends after the last step", () => {
    const plan = [...header.plan, { id: "s4", title: "s4" }];
    let s = run([filAnswer("suite", "s1", { type: "step", step: step("s2"), plan })], begun);
    expect(s.header?.plan.map((p) => p.id)).toEqual(["s1", "s2", "s3", "s4"]);
    s = run([{ type: "decided", step: "s1", shown: false }, { type: "decided", step: "s2", shown: true }], s);
    expect(filScenario(s)?.fil.sans_solution).toEqual(["s1"]);
    expect(filDone(s, 2, s.rev)).toBe(false);
    s = run([{ type: "ask", at: "s2", hold: false }, filAnswer("suite", "s2", { type: "end" })], s);
    expect(s.last).toBe(true);
    expect(filDone(s, 2, s.rev - 1)).toBe(false); // waits for the last preparation
    expect(filDone(s, 2, s.rev)).toBe(true);
  });

  it("a step that could not be written: an error to retry", () => {
    const s = run([{ type: "ask", at: "s1", hold: true }, filAnswer("suite", "s1", { type: "error", reason: "refused" }, true)], begun);
    expect(s.error).toBe("refused");
    expect(s.holding).toBe(0);
    expect(run([{ type: "ask", at: "s1", hold: true }], s).error).toBe("");
  });
});
