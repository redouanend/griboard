// R42 (test of 15/12): the step after any step is asked as soon as it starts, so that it is
// written (12-15 s at the model) while the step plays, never in the last 15 s of it.
import { describe, expect, it } from "vitest";

import { AHEAD_AT_START, askNextAtStart, askNextNow, leftInStep } from "./ahead";

describe("R42: the next step written while a step plays", () => {
  it("is on by default; every step of the lesson asks its next one at its start", () => {
    expect(AHEAD_AT_START).toBe(true);
    for (const id of ["s1", "s2", "s3", "q1"]) expect(askNextAtStart(["s1", "s2", "s3", "q1"], id)).toBe(true);
    expect(askNextAtStart(["s1", "s2"], "programme")).toBe(false); // the opening asks nothing
  });

  it("chronology: the writing of N+1 starts before the end of N, with a margin of the step's length", () => {
    // steps of 35 s, a step written in 15 s: asked at the start of each step (R42) or 15 s before
    // its end (S13e); the margin is what a refusal or a slow voice may take before a wait
    const lesson = ["s1", "s2", "s3", "s4"].map((stepId) => ({ stepId, dur: 35 }));
    const WRITE = 15;
    const margins = (r42: boolean) =>
      lesson.slice(0, -1).map((seg, i) => {
        const start = i * 35;
        let asked = start;
        if (!r42 && !askNextAtStart(lesson.map((s) => s.stepId), seg.stepId, false)) {
          for (let t = 0; t <= 35; t += 0.5) if (askNextNow(leftInStep(lesson, i, t), 1)) { asked = start + t; break; }
        }
        return start + 35 - (asked + WRITE); // > 0: ready before the end of the step
      });
    expect(margins(true).every((m) => m === 20)).toBe(true);
    expect(margins(false).slice(1).every((m) => m === 0)).toBe(true); // just in time, at best
  });
});
