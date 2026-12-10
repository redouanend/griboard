// R11 (essai du 10/12 18 h 28): the page « Ta question » at once (72), the answer of /suite
// after the step the API says (the mini-step never thrown away).
import { describe, expect, it } from "vitest";

import { annexJump, newestMini } from "./annex-hold";
import { FIL_START, filAnswer, filReducer, type FilAction } from "./fil";

const seg = (step: string, start = 0) => ({ step, start, dur: 1 });

describe("R11: the page « Ta question » plays at once", () => {
  it("jumps to the newest mini-step when nothing of the lesson is left before it", () => {
    const segments = [seg("s1"), seg("s2"), seg("s2"), seg("q1"), seg("q1t"), seg("s3")];
    expect(newestMini(segments)).toBe(3);
    expect(annexJump(segments, 2)).toBe(3);
    expect(annexJump(segments, 3)).toBe(3); // the position already on it (the step was cut)
  });

  it("waits while the mini-step is not prepared, comes later when the lesson goes on before it", () => {
    expect(annexJump([seg("s1"), seg("s2")], 1)).toBe("wait");
    expect(annexJump([seg("q1"), seg("s2"), seg("s3")], 1)).toBe("wait"); // an old one, played
    expect(annexJump([seg("s2"), seg("s2"), seg("s2"), seg("q2")], 0)).toBe("later");
    expect(annexJump([seg("s2"), seg("s2", NaN), seg("q2")], 0)).toBe(2); // a solution not shown
  });
});

describe("R11: /suite answered after the mini-step inserted meanwhile", () => {
  const beat = (say: string) => ({ say, do: [] });
  const step = (id: string) => ({ id, kind: "explain", beats: [beat(id)] }) as never;
  const header = { version: 1, lang: "fr", layout: "cahier", title: "T", mode: "notion", plan: [{ id: "s1", title: "Un", kind: "explain", dur: 30 }, { id: "s2", title: "Deux", kind: "explain", dur: 30 }] } as never;

  it("keeps the mini-step and puts the next step after it", () => {
    const run = (...a: FilAction[]) => a.reduce(filReducer, FIL_START);
    const s = run({ type: "header", header }, { type: "step", step: step("s1") }, { type: "next", after: "s1", step: step("q1"), hold: false });
    const action = filAnswer("suite", "s1", { type: "step", step: step("s2"), apres: "q1" });
    expect(action).toMatchObject({ type: "next", after: "q1" });
    expect(filReducer(s, action).steps.map((x) => x.id)).toEqual(["s1", "q1", "s2"]);
    // without `apres`: as before
    expect(filAnswer("suite", "s1", { type: "step", step: step("s2") })).toMatchObject({ after: "s1" });
  });
});
