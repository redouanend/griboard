import { describe, expect, it } from "vitest";

import { askNextNow, leftInStep } from "./ahead";

const seg = (stepId: string, dur: number) => ({ stepId, dur });

describe("one step ahead, asked 15 s before the end (S13e)", () => {
  const lesson = [seg("s1", 10), seg("s1", 12), seg("s1", 8), seg("s2", 5)];

  it("counts what is left in the step being played", () => {
    expect(leftInStep(lesson, 0, 0)).toBe(30);
    expect(leftInStep(lesson, 1, 4)).toBe(16);
    expect(leftInStep(lesson, 2, 8)).toBe(0);
    expect(leftInStep(lesson, 3, 1)).toBe(4);
    expect(leftInStep(lesson, 9, 0)).toBe(0);
  });

  it("asks only within the lead, at once for a short step, sooner at a higher speed", () => {
    expect(askNextNow(30, 1)).toBe(false);
    expect(askNextNow(16, 1)).toBe(false);
    expect(askNextNow(15, 1)).toBe(true);
    expect(askNextNow(5, 1)).toBe(true); // a short step: at once
    expect(askNextNow(28, 2)).toBe(true); // 14 s at 2x
    expect(askNextNow(20, 1, 25)).toBe(true); // the lead is a setting
  });

  it("a lesson of short steps stopped halfway: at most one step written and not played", () => {
    // steps of 6 s, each asked when it is near its end (at once): the steps written are the
    // ones played plus the one asked by the step being played
    const steps = ["s1", "s2", "s3", "s4", "s5", "s6"];
    const short = steps.flatMap((id) => [seg(id, 3), seg(id, 3)]);
    const written = new Set(["s1"]);
    const stopAt = 5; // the student stops in s3
    for (let i = 0; i <= stopAt; i++) {
      const id = short[i].stepId;
      if (askNextNow(leftInStep(short, i, 0), 1)) written.add(steps[steps.indexOf(id) + 1]);
    }
    const played = new Set(short.slice(0, stopAt + 1).map((s) => s.stepId));
    expect([...written].filter((id) => !played.has(id))).toHaveLength(1);
  });
});
