// S13b: « Explique-moi autrement » and the actions on a block: the step cut between two beats,
// its voice split, the bar hidden during « À toi », the long press.
import { describe, expect, it } from "vitest";

import { blockBarOn, pressMoved } from "./blocks";
import { FIL_START, filAnswer, filReducer, firstDrawn, splitVoice, type FilState } from "./fil";
import { openingScenario } from "./opening";

const beat = (say: string, id?: string) => ({ say, do: id ? [{ do: "draw", el: { type: "text", id, text: say } }] : [] });
const step = (id: string, n: number) => ({ id, kind: "explain", beats: Array.from({ length: n }, (_, i) => beat(`${id} temps ${i}.`, `${id}_${i}`)) });
const plan = (ids: string[]) => ids.map((id) => ({ id, title: id, kind: "explain", dur: 10 }));

function started(): FilState {
  let s = filReducer(FIL_START, { type: "session", id: "x" });
  s = filReducer(s, { type: "header", header: { version: 1, lang: "fr", layout: "cahier", title: "T", mode: "notion", plan: plan(["s1", "s2"]) } as never });
  return filReducer(s, { type: "step", step: step("s1", 3) as never });
}

describe("S13b, a mini-step played at once", () => {
  it("cuts the step being played between two beats: head, mini-step, rest", () => {
    const s = filReducer(started(), { type: "ask", at: "s1", hold: true });
    const body = {
      type: "step", step: step("q1", 2), plan: plan(["s1", "q1", "q1t", "s2"]),
      split: { head: { ...step("s1", 3), beats: step("s1", 3).beats.slice(0, 1) }, tail: { ...step("s1", 3), id: "q1t", beats: step("s1", 3).beats.slice(1) }, beat: 0 },
    };
    const out = filReducer(s, filAnswer("question", "s1", body, true));
    expect(out.steps.map((st) => [st.id, st.beats.length])).toEqual([["s1", 1], ["q1", 2], ["q1t", 2]]);
    expect(out.holding).toBe(0);
    expect(out.header?.plan.map((p) => p.id)).toEqual(["s1", "q1", "q1t", "s2"]);
  });

  it("without a cut, the mini-step comes after the step (S13)", () => {
    const out = filReducer(started(), filAnswer("question", "s1", { type: "step", step: step("q1", 1) }, true));
    expect(out.steps.map((st) => st.id)).toEqual(["s1", "q1"]);
  });

  it("hides the rest of a cut step from the plan in the margin, like a mini-step", () => {
    const s = filReducer(started(), filAnswer("question", "s1", {
      type: "step", step: step("q1", 2), plan: plan(["s1", "q1", "q1t", "s2"]),
      split: { head: step("s1", 1), tail: { ...step("s1", 2), id: "q1t" }, beat: 0 },
    }, true));
    const sc = openingScenario(s, { greeting: "Bonjour !", today: "Aujourd'hui", title: "T", plan: "Au programme" } as never, { mode: "notion" });
    const programme = JSON.stringify(sc?.steps.find((st) => st.id === "programme") ?? {});
    expect(programme).not.toContain("q1t");
  });

  it("splits the voice of the cut step at the same beat", () => {
    const v = { sig: "old", beats: ["a", "b", "c"], solution: ["z"], announce: "n" };
    const parts = splitVoice(v, { head: step("s1", 1) as never, tail: step("q1t", 2) as never, beat: 0 }, { head: "h", tail: "t" });
    expect(parts?.head).toMatchObject({ sig: "h", beats: ["a"], solution: [], announce: "n" });
    expect(parts?.tail).toMatchObject({ sig: "t", beats: ["b", "c"], solution: ["z"], announce: null });
    expect(splitVoice("none", { head: step("s1", 1) as never, tail: step("q1t", 2) as never, beat: 0 }, { head: "h", tail: "t" })).toBeNull();
  });

  it("finds the first element a mini-step draws (the line to its block starts there)", () => {
    expect(firstDrawn(step("q1", 2) as never)).toBe("q1_0");
    expect(firstDrawn({ id: "q2", kind: "explain", beats: [beat("rien")] } as never)).toBeNull();
  });
});

describe("S13b, the bar of actions on a block", () => {
  const base = { live: true, started: true, waiting: false, hand: "", cutting: false };
  it("shows during the lesson, never during « À toi », an intervention or « Autrement »", () => {
    expect(blockBarOn(base)).toBe(true);
    expect(blockBarOn({ ...base, waiting: true })).toBe(false);
    expect(blockBarOn({ ...base, hand: "open" })).toBe(false);
    expect(blockBarOn({ ...base, cutting: true })).toBe(false);
    expect(blockBarOn({ ...base, live: false })).toBe(false);
  });
  it("a long press is cancelled by a pan, not by a trembling finger", () => {
    expect(pressMoved({ x: 0, y: 0 }, { x: 4, y: 5 })).toBe(false);
    expect(pressMoved({ x: 0, y: 0 }, { x: 12, y: 0 })).toBe(true);
  });
});
