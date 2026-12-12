// R27 (test of 12/12): « Retourne à l'étape N » keeps the title, the programme and the answer
// zones; step N is played as first written (the mini-steps skipped), its question waits again.
import { describe, expect, it } from "vitest";

import type { BoardState, ElState } from "@/lib/board/state";
import { isPlayed } from "@/lib/board/timing";

import { carryOnBack, isAnswerStep, NO_CARRIED, skipKey, stepsFrom, withCarried, withoutSteps, zoneElements } from "./retour";

const el = (id: string, seg: number, more: Partial<ElState> = {}): ElState =>
  ({ id, el: { type: "text", id, text: id }, isAsk: false, board: 0, order: seg, seg, draw: 1, fade: false, erase: 0, hl: null, strike: 0, ...more }) as ElState;
// segments: 0 accueil, 1 programme, 2 s1, 3 s1, 4 q1 (an answer), 5 q1t (the rest of s1), 6 s2, 7 q2 (an example), 8 s3
const STEPS = ["accueil", "programme", "s1", "s1", "q1", "q1t", "s2", "q2", "s3"];
const lesson = STEPS.map((stepId) => ({ stepId }));
const stepOf = (k: number) => STEPS[k] ?? "";
const board = (els: ElState[]): BoardState => ({ board: 0, seg: 0, say: "", time: 0, values: {}, env: {}, moving: false, els, marks: [] });

describe("going back to a step", () => {
  const now = [
    el("g_titre", 1), el("g_prog", 1, { erase: 1 }), el("g_prog2", 6),
    el("s1_a", 2), el("q1_t", 4), el("s1_b", 5), el("s2_a", 6), el("q2_t", 7, { draw: 0.4 }), el("s3_a", 8),
  ];
  it("keeps the title, the programme as it is and what the interventions wrote", () => {
    const kept = carryOnBack(now, stepOf, 2, []);
    expect(kept.els.map((e) => e.id).sort()).toEqual(["g_prog", "g_prog2", "g_titre", "q1_t", "q2_t"]);
    expect(kept.els.every((e) => e.seg === -1)).toBe(true);
    expect(kept.els.find((e) => e.id === "q2_t")?.draw).toBe(1); // written whole
    expect(kept.els.find((e) => e.id === "g_prog")?.erase).toBe(1); // the old programme stays erased
    expect(kept.from).toEqual({ q1_t: "q1", q2_t: "q2" });
  });
  it("never an element the student erased", () => {
    expect(carryOnBack(now, stepOf, 2, ["q1_t"]).els.map((e) => e.id)).not.toContain("q1_t");
  });
  it("a second going back keeps what the first carried", () => {
    const first = carryOnBack(now, stepOf, 2, []);
    const shown = [...first.els, el("s1_a", 2)];
    const again = carryOnBack(shown, stepOf, 2, [], first);
    expect(again.from).toEqual({ q1_t: "q1", q2_t: "q2" });
  });
  it("the steps played again and the mini-steps skipped (the rest of a cut step is played)", () => {
    const { again, skip } = stepsFrom(lesson, 2);
    expect([...again]).toEqual(["s1", "q1", "q1t", "s2", "q2", "s3"]);
    expect(skip).toEqual(["q1", "q2"]);
    expect(isAnswerStep("q1t")).toBe(false);
    const shown = new Set([skipKey("q1")]);
    expect(isPlayed({ stepId: "q1", kind: "beat" } as never, shown)).toBe(false);
    expect(isPlayed({ stepId: "q1t", kind: "beat" } as never, shown)).toBe(true);
  });
  it("the board shows the carried elements over the lesson's own, the programme's ticks from the lesson", () => {
    const kept = carryOnBack(now, stepOf, 2, []);
    const lessonNow = board([el("g_titre", 1), el("g_prog", 1, { aside: { current: 0, p: 1, ended: false } }), el("s1_a", 2, { draw: 0.2 })]);
    const out = withCarried(lessonNow, kept);
    const ids = out.els.map((e) => e.id);
    expect(ids.filter((i) => i === "g_prog")).toHaveLength(1);
    expect(ids).toEqual(expect.arrayContaining(["s1_a", "q1_t", "q2_t", "g_prog2"]));
    const prog = out.els.find((e) => e.id === "g_prog")!;
    expect(prog.erase).toBe(1);
    expect(prog.aside?.current).toBe(0);
    expect(withCarried(lessonNow, NO_CARRIED)).toBe(lessonNow);
  });
  it("the cross of a zone: its elements, drawn or carried", () => {
    const kept = carryOnBack(now, stepOf, 2, []);
    expect(zoneElements([...kept.els, el("s1_a", 2)], stepOf, kept, ["q1"])).toEqual(["q1_t"]);
    expect(zoneElements(now, stepOf, NO_CARRIED, ["q2"])).toEqual(["q2_t"]);
  });
  it("the copy kept loses the mini-steps taken away", () => {
    const copy = { header: { title: "t", plan: [{ id: "s1" }, { id: "q1" }, { id: "s2" }] }, steps: [{ id: "s1" }, { id: "q1" }, { id: "s2" }] };
    const out = withoutSteps(copy, new Set(["q1"]));
    expect(out.steps.map((s) => s.id)).toEqual(["s1", "s2"]);
    expect(out.header.plan.map((s) => s.id)).toEqual(["s1", "s2"]);
    expect(out.header.title).toBe("t");
  });
});
