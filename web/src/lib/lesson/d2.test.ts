import { describe, expect, it } from "vitest";

import { JUMP_BACK_LABEL, JUMP_BACK_MS, jumpFrom, jumpOffered } from "./jump-back";

const SEGMENTS = [
  { step: "s1", start: 0 },
  { step: "s1", start: 4 },
  { step: "s2", start: 9 },
  { step: "s3", start: 15 },
];

describe("D2: « Revenir où j'étais » after a jump on the progress bar", () => {
  it("keeps the step and the time of before, for 5 s", () => {
    const jump = jumpFrom(SEGMENTS, 1, 2.5, "s3", true, 1000);
    expect(jump).toEqual({ at: 6.5, stepId: "s1", playing: true, until: 1000 + JUMP_BACK_MS });
    expect(JUMP_BACK_MS).toBe(5000);
    expect(JUMP_BACK_LABEL).toBe("Revenir où j'étais");
    expect(jumpOffered(jump, 1000 + 4999)).toBe(true);
    expect(jumpOffered(jump, 1000 + 5000)).toBe(false);
    expect(jumpOffered(null, 0)).toBe(false);
  });

  it("offers nothing for a click on the step being played, or a place unknown", () => {
    expect(jumpFrom(SEGMENTS, 2, 1, "s2", false, 0)).toBeNull();
    expect(jumpFrom(SEGMENTS, 9, 0, "s1", false, 0)).toBeNull();
    expect(jumpFrom(SEGMENTS, 0, -3, "s2", false, 0)?.at).toBe(0);
  });
});
