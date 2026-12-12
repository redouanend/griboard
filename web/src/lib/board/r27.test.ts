// R27 (test of 12/12, feedback 9): a change of programme cuts the step being played under the
// player: its place is kept on what is left of that step, never past the lesson (the crash).
import { describe, expect, it } from "vitest";

import { keptPosition } from "./timing";

const seg = (stepId: string, dur = 2) => ({ stepId, dur });
const before = [seg("s1"), seg("s2"), seg("s2"), seg("s2"), seg("s3")];

describe("keptPosition", () => {
  it("a lesson shorter than the place: the end of the step cut (was: lesson[seg] undefined)", () => {
    const cut = [seg("s1"), seg("s2", 3)];
    expect(keptPosition(before, cut, { seg: 3, t: 1 })).toEqual({ seg: 1, t: 3 });
  });
  it("the new programme already there: the player goes to the end of the step cut, the new one plays from its start", () => {
    const cut = [seg("s1"), seg("s2"), seg("s8"), seg("s8"), seg("s9")];
    expect(keptPosition(before, cut, { seg: 3, t: 0.5 })).toEqual({ seg: 1, t: 2 });
  });
  it("the question awaited gone with the cut: the end of the step", () => {
    const old = [seg("s1"), seg("s3"), { stepId: "s3", dur: 0 }];
    const cut = [seg("s1"), seg("s3"), seg("s8")];
    expect(keptPosition(old, cut, { seg: 2, t: 0 })).toEqual({ seg: 1, t: 2 });
  });
  it("a lesson only longer (a step added, a voice): the place is the same object", () => {
    const pos = { seg: 2, t: 1 };
    expect(keptPosition(before, [...before, seg("s4")], pos)).toBe(pos);
  });
  it("nothing left of the step: the last segment", () => {
    expect(keptPosition(before, [seg("s1")], { seg: 4, t: 1 })).toEqual({ seg: 0, t: 2 });
  });
});
